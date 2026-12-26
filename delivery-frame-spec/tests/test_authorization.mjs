import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { fileURLToPath } from "node:url";
import { checkRedaction } from "../scripts/authorization.mjs";
import { hashChange } from "../scripts/hash_change_artifacts.mjs";
import { emptyGateBlock, parseGateRecord } from "../scripts/gate_record.mjs";
import { buildHandoff } from "../scripts/delivery_scaffold.mjs";
import { validate } from "../scripts/validate_handoff.mjs";

const root = mkdtempSync(join(tmpdir(), "delivery-auth-"));
const change = join(root, "openspec", "changes", "notes");
const cli = fileURLToPath(new URL("../scripts/delivery_scaffold.mjs", import.meta.url));
const validator = fileURLToPath(
  new URL("../../delivery-execute-verify/scripts/validate_delivery_change.mjs", import.meta.url),
);
const read = (name) => readFileSync(join(change, name), "utf8");
const write = (name, text) => writeFileSync(join(change, name), text);
const run = (...args) => spawnSync(process.execPath, args, { encoding: "utf8" });
const record = (...args) => run(cli, "record-gate", "--change-dir", change, ...args);
const preflight = () => run(validator, change, "--preflight");
const verified = () => run(validator, change, "--claim-verified");
const issue = ["--gate", "impl", "--from-delegation"];
const request = ["--gate", "impl", "--basis", "request", "--request", "修复笔记导出"];
const gates = () => parseGateRecord(read("proposal.md"));
const ok = (result) => assert.equal(result.status, 0, result.stderr);
function refuse(label, args = issue) {
  const original = read("proposal.md");
  const result = record(...args);
  assert.notEqual(result.status, 0, label);
  assert.equal(read("proposal.md"), original, "modified proposal on rejection: " + label);
  console.log("blocked:", label);
}
const task =
  "- [ ] notes\n  - 对应需求/场景：Filter\n  - 目标文件/符号：src/list.js\n" +
  "  - 失败测试或已批准替代验证：test filters\n  - 验证命令/动作：node --test\n  - 预期结果：pass\n";
const spec = ["--gate", "spec", "--approved-by", "owner"];
const decisions = ["cost", "migration", "compatibility", "rollback", "security", "irreversible"];
function setup(route = "Standard / medium", overlay = "none") {
  rmSync(change, { recursive: true, force: true });
  mkdirSync(join(change, "specs", "notes"), { recursive: true });
  write(".openspec.yaml", "schema: spec-driven\n");
  write("specs/notes/spec.md", "### Requirement: Filter\nMUST filter notes.\n");
  write(
    "proposal.md",
    "- 建议车道/风险：" +
      route +
      "\n- 停点覆盖：" +
      overlay +
      "\n- 原始请求：修复笔记导出\n" +
      (route.endsWith("low") ? emptyGateBlock().replace("待批准", "不适用（Quick 车道）") : emptyGateBlock()),
  );
  write("tasks.md", task);
}
function review(overrides = {}, planOverrides = {}) {
  const evidence = {
    status: "pass",
    blockers: [],
    warnings: [],
    scope: "matched",
    scope_evidence: "Filter → task 1, no API changes",
    decisions: Object.fromEntries(
      decisions.map((k) => [k, { status: "resolved", evidence: k + " unchanged per src/list.js" }]),
    ),
    ...overrides,
  };
  write(
    "design.md",
    "# Local filter\nUse a set.\n## 实现就绪审查\n~~~delivery-readiness\n" +
      JSON.stringify(evidence) +
      "\n~~~\n",
  );
  const h = buildHandoff("delivery-plan-tasks", change, null);
  h.stage_payload.risk = "medium";
  h.stage_payload.readiness_result = {
    status: "pass",
    blockers: [],
    warnings: [],
    binds_to_revision: hashChange(change).revision,
    ...planOverrides,
  };
  write("handoff.json", JSON.stringify(h));
  return h;
}
function delegated() {
  setup();
  ok(record(...spec, "--delegate-impl"));
  review();
}
try {
  // Runtime-only synthetic data: never pass unredacted values into argv, fixtures or logs.
  for (const sample of ["sk-" + "x".repeat(20), "test" + "@" + "example.invalid", "138" + "0".repeat(8)]) {
    assert.throws(() => checkRedaction(sample), /^Error: sensitive input: redact before invoking the CLI$/);
  }
  checkRedaction("[密钥] [邮箱] [手机号]");
  const legacy = parseGateRecord(
    emptyGateBlock().replace(
      "实现闸门：待批准",
      "实现闸门：已批准 | owner | 2025-01-01T00:00:00Z | sha256:" +
        "a".repeat(64) +
        " | 接受警告：无 | 备注：旧记录 | 范围",
    ),
  );
  assert.equal(legacy.impl.basis, "live");
  assert.equal(legacy.impl.note, "旧记录 | 范围");
  const live = ["--gate", "impl", "--approved-by", "owner"];
  for (const route of ["Standard / medium", "Debug-High / high", "High / high"]) {
    setup(route);
    refuse("missing live scope " + route, live);
    ok(record(...spec));
    ok(record(...live));
    ok(preflight());
    write("specs/notes/spec.md", read("specs/notes/spec.md") + "changed\n");
    refuse("stale live scope " + route, live);
  }
  setup();
  const base = hashChange(change);
  assert.match(base.scopeRevision ?? "", /^sha256:[a-f0-9]{64}$/);
  ok(record(...spec));
  review();
  refuse("scope only");
  refuse("request on Medium", request);
  refuse("arbitrary basis", ["--gate", "impl", "--basis", "delegated", "--approved-by", "owner"]);
  for (const overlay of ["逐闸门确认", "会话停点覆盖", "建档停点覆盖", "unknown", "固定 High"]) {
    setup(undefined, overlay);
    refuse(overlay, [...spec, "--delegate-impl"]);
  }
  for (const route of ["High / high", "Quick / low", "High / medium", "Standard / high"]) {
    setup(route);
    refuse(route, [...spec, "--delegate-impl"]);
  }
  for (const file of [".openspec.yaml", "proposal.md", "specs/notes/spec.md"]) {
    delegated();
    write(file, read(file) + "\nchanged\n");
    review();
    assert.notEqual(hashChange(change).scopeRevision, base.scopeRevision);
    refuse("stale scope " + file);
  }
  for (const file of ["design.md", "tasks.md", "handoff.json"]) {
    delegated();
    rmSync(join(change, file));
    refuse("missing " + file);
  }
  delegated();
  for (const value of [
    { warnings: ["W"] },
    { blockers: ["B"] },
    { scope: "changed" },
    { scope_evidence: "" },
    { decisions: {} },
    { status: "warn" },
  ]) {
    review(value);
    refuse("review " + Object.keys(value)[0]);
  }
  for (const key of decisions) {
    review({
      decisions: Object.fromEntries(
        decisions.map((k) => [k, { status: k === key ? "pending" : "resolved", evidence: "clear" }]),
      ),
    });
    refuse("pending " + key);
  }
  for (const value of [{ warnings: ["W"] }, { binds_to_revision: base.revision }, { status: "warn" }]) {
    review({}, value);
    refuse("stale or warning snapshot");
  }
  for (const [key, value] of [
    ["risk", "high"],
    ["stop_override", "逐闸门确认"],
  ]) {
    const changed = review();
    changed.stage_payload[key] = value;
    write("handoff.json", JSON.stringify(changed));
    refuse("new Plan signal " + key);
  }
  review();
  write("tasks.md", task + "extra\n");
  refuse("stale reviewed tasks");
  delegated();
  write("tasks.md", task + "- 风险等级：high\n");
  review();
  refuse("risk escalation");
  delegated();
  assert.equal(hashChange(change).scopeRevision, base.scopeRevision);
  const other = join(change, "..", "other");
  mkdirSync(other);
  write("../other/tasks.md", task.replace("src/list.js", "SRC\\list.js"));
  refuse("active G8 path conflict");
  write("../other/tasks.md", task.replace("src/list.js", "src/other.js"));
  ok(record(...issue));
  const { spec: s, impl: i } = gates();
  assert.equal(i.basis, "delegated");
  assert.equal(i.approvedBy, s.approvedBy);
  assert.equal(i.approvedAt, s.approvedAt);
  assert.ok(Date.parse(i.recordedAt) >= Date.parse(s.recordedAt));
  assert.notEqual(i.revision, s.revision);
  ok(preflight());
  const revisedSnapshot = JSON.parse(read("handoff.json"));
  rmSync(join(change, "handoff.json"));
  assert.notEqual(preflight().status, 0, "cannot silently ignore lost review binding");
  write("handoff.json", JSON.stringify(revisedSnapshot));
  revisedSnapshot.stage_payload.readiness_result.warnings.push("W2");
  write("handoff.json", JSON.stringify(revisedSnapshot));
  assert.notEqual(preflight().status, 0, "new warning after mint");
  review();
  write("../other/tasks.md", task);
  assert.notEqual(preflight().status, 0, "G8 changed after mint");
  rmSync(other, { recursive: true });
  write("design.md", read("design.md") + "\nnew algorithm\n");
  assert.notEqual(preflight().status, 0, "stale minted approval");
  refuse("no reissue on old review");
  review();
  write("tasks.md", task.replace("[ ]", "[x]"));
  ok(record(...issue));
  write("verification.md", "- 命令：node --test\n- 时间：" + s.approvedAt + "\n- 结果：pass\n");
  assert.match(verified().stderr, /predates implementation approval/);
  write("verification.md", "- 命令：node --test\n- 时间：2099-01-01T00:00:00Z\n- 结果：pass\n");
  assert.match(verified().stderr, /future/);
  const proof = run(cli, "worktree-revision", "--change-dir", change);
  ok(proof);
  write(
    "verification.md",
    "- 工作区修订：" +
      proof.stdout.trim() +
      "\n- 命令：node --test\n- 时间：" +
      new Date().toISOString() +
      "\n- 结果：pass\n",
  );
  ok(verified());
  const close = () =>
    run(cli, "close-out", "--change-dir", change, "--review-status", "pass", "--reviewer", "independent");
  ok(close());
  const sealed = JSON.parse(read("handoff.json"));
  assert.equal(sealed.stage_payload.implementation_gate.approval_mode, "delegated");
  assert.match(sealed.stop_condition, /^S1:/);
  assert.deepEqual(validate(sealed, "hard", { changeDir: change }), []);
  const spoof = structuredClone(sealed);
  spoof.stage_payload.implementation_gate.approved_by = "someone-else";
  assert.notEqual(validate(spoof, "hard", { changeDir: change }).length, 0);
  mkdirSync(join(root, "src"));
  write("../../../src/list.js", "changed");
  assert.notEqual(verified().status, 0, "implementation moved after verification");
  assert.notEqual(close().status, 0, "close-out may not reuse stale evidence");
  for (const route of ["Quick / low", "Debug-Low / low"]) {
    setup(route);
    refuse("different request", [...request.slice(0, -1), "扩展范围"]);
    ok(record(...request));
    assert.equal(gates().impl.basis, "request");
    ok(preflight());
    write("proposal.md", read("proposal.md").replace("不适用（Quick 车道）", "待批准"));
    assert.notEqual(preflight().status, 0);
    refuse("missing n/a", request);
  }
  setup("Quick / low");
  refuse("gate metadata injection", [...live, "--note", "ok | 依据：delegated"]);
  setup("Debug-Medium / medium");
  ok(record(...spec, "--delegate-impl"));
  const plan = review();
  ok(record(...issue));
  ok(preflight());
  for (const [mode, risk, status, valid] of [
    ["delegated", "medium", "pass", true],
    ["delegated", "high", "pass", false],
    ["delegated", "medium", "warn", false],
    ["request", "high", "pass", false],
    ["request", "medium", "pass", false],
    ["request", "low", "pass", true],
    ["unknown", "medium", "pass", false],
    ["live", "high", "pass", true],
    ["harness", "high", "pass", true],
  ]) {
    const h = structuredClone(plan);
    h.stage_payload.risk = risk;
    Object.assign(h.gate_status, {
      approval_mode: mode,
      status,
      approved_by: "owner",
      approved_at: gates().impl.approvedAt,
      binds_to_revision: hashChange(change).revision,
    });
    assert.equal(validate(h).length === 0, valid, mode + " " + risk + " " + status);
  }
  console.log("PASS: scoped delegation, request, reissue, G8, approval modes and freshness");
} finally {
  rmSync(root, { recursive: true, force: true });
}
