import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { emptyGateBlock, upsertGateLine } from "../scripts/gate_record.mjs";
import { hashChange } from "../scripts/hash_change_artifacts.mjs";
import { buildHandoff } from "../scripts/delivery_scaffold.mjs";
import { deriveRepoRoot, validate } from "../scripts/validate_handoff.mjs";

/** @param {string} name */
function clone(name) {
  return JSON.parse(readFileSync(new URL(`./fixtures/${name}`, import.meta.url), "utf8"));
}

const HEX = "ab".repeat(32);
const plan = clone("pass-plan-transition.json");
plan.source_revision.artifact_revision = `sha256:${HEX}`;
plan.gate_status.binds_to_revision = HEX.toUpperCase();
assert.deepEqual(validate(plan, "hard"), []);

plan.stage_payload.quality_profiles = { visual: "required" };
plan.stage_payload.visual_validation_plan = [];
assert.ok(validate(plan, "hard").some((error) => error.includes("visual_validation_plan")));

const blockedPlan = clone("pass-plan-transition.json");
blockedPlan.stage_payload.readiness_result.blockers = ["G8 active change path overlap"];
assert.ok(validate(blockedPlan, "hard").some((error) => error.includes("readiness_result.blockers")));
blockedPlan.stage_payload.readiness_result.blockers = [];
blockedPlan.stage_payload.plan_decisions.remaining_blockers = ["awaiting schema decision"];
assert.ok(validate(blockedPlan, "hard").some((error) => error.includes("plan_decisions.remaining_blockers")));
blockedPlan.next_skill = null;
blockedPlan.stop_condition = "blocked on schema decision";
assert.deepEqual(validate(blockedPlan, "hard"), []);

const exec = clone("pass-execute-verified.json");
assert.deepEqual(validate(exec, "hard"), []);
exec.source_revision.revision_algo = 2;
assert.ok(validate(exec, "hard").some((error) => error.includes("implementation_gate")));
exec.stage_payload.implementation_gate = {
  approved_by: "user",
  approved_at: "2026-11-24T10:00:00+08:00",
  binds_to_revision: "sha256:" + "cd".repeat(32),
};
assert.ok(validate(exec, "hard").some((error) => error.includes("stale")));
exec.stage_payload.visual_evidence = {
  required: true,
  report: "r.md",
  source_artifact_revision: null,
  g9: "not_required",
};
assert.ok(validate(exec, "hard").some((error) => error.includes("g9")));

exec.source_revision.artifact_revision = "sha256:" + HEX;
exec.stage_payload.implementation_gate.binds_to_revision = HEX;
exec.stage_payload.visual_evidence.g9 = "pass";
exec.stage_payload.visual_evidence.source_artifact_revision = "cd".repeat(32);
assert.ok(validate(exec, "hard").some((error) => error.includes("visual evidence revision")));
exec.stage_payload.visual_evidence.source_artifact_revision = HEX.toUpperCase();
assert.deepEqual(validate(exec, "hard").filter((error) => error.includes("visual evidence revision")), []);

const root = mkdtempSync(join(tmpdir(), "handoff-root-"));
try {
  assert.equal(deriveRepoRoot(join(root, "openspec", "changes", "x", "handoff.json"), "Z:/elsewhere"), root);
  assert.equal(deriveRepoRoot(null, root), root);

  // Low-risk self_fresh_context + low_accepted requires approved Low artifacts + explicit user acceptance.
  const lowChange = join(root, "openspec", "changes", "low-self");
  mkdirSync(lowChange, { recursive: true });
  writeFileSync(join(lowChange, "tasks.md"), "# 清单\n- 风险/闸门：Quick / low\n- [x] 任务 1：小改\n", "utf8");
  const baseProposal = "## Why\n小改\n\n### 状态源与工件位置\n" + emptyGateBlock();
  writeFileSync(join(lowChange, "proposal.md"), baseProposal, "utf8");
  const lowRev = hashChange(lowChange).revision;
  writeFileSync(
    join(lowChange, "proposal.md"),
    upsertGateLine(baseProposal, "impl", {
      status: "approved",
      approvedBy: "user",
      approvedAt: "2026-11-24T10:00:00+08:00",
      revision: lowRev,
      acceptedWarnings: [],
      note: null,
    }),
    "utf8"
  );

  const selfExec = clone("pass-execute-verified.json");
  selfExec.state_source.anchor = "openspec/changes/low-self";
  selfExec.source_revision.artifact_revision = lowRev;
  selfExec.source_revision.revision_algo = 2;
  selfExec.gate_status.binds_to_revision = lowRev;
  selfExec.stage_payload.implementation_gate = {
    approved_by: "user",
    approved_at: "2026-11-24T10:00:00+08:00",
    binds_to_revision: lowRev,
  };
  selfExec.stage_payload.code_review = {
    status: "pass",
    mode: "self_fresh_context",
    independent_review: "low_accepted",
    reviewer: null,
    accepted_by: "user",
    binds_to_revision: lowRev,
    findings: [],
  };
  assert.deepEqual(validate(selfExec, "hard", { repoRoot: root }), []);

  // Missing explicit accepted_by must fail.
  const noUserAccept = structuredClone(selfExec);
  noUserAccept.stage_payload.code_review.accepted_by = "<user>";
  assert.ok(validate(noUserAccept, "hard", { repoRoot: root }).some((e) => e.includes("self_fresh_context")));

  // Medium/High risk change cannot close with self_fresh_context + low_accepted.
  writeFileSync(join(lowChange, "tasks.md"), "# 清单\n- 风险/闸门：Standard / medium\n- [x] 任务 1：中风险\n", "utf8");
  const medRev = hashChange(lowChange).revision;
  writeFileSync(
    join(lowChange, "proposal.md"),
    upsertGateLine(baseProposal, "impl", {
      status: "approved",
      approvedBy: "user",
      approvedAt: "2026-11-24T10:05:00+08:00",
      revision: medRev,
      acceptedWarnings: [],
      note: null,
    }),
    "utf8"
  );
  const medSelfExec = structuredClone(selfExec);
  medSelfExec.source_revision.artifact_revision = medRev;
  medSelfExec.gate_status.binds_to_revision = medRev;
  medSelfExec.stage_payload.implementation_gate.binds_to_revision = medRev;
  medSelfExec.stage_payload.code_review.binds_to_revision = medRev;
  assert.ok(validate(medSelfExec, "hard", { repoRoot: root }).some((e) => e.includes("self_fresh_context")));
} finally {
  rmSync(root, { recursive: true, force: true });
}

/** @returns {Record<string, any>} */
function selectedExplore() {
  const handoff = buildHandoff("delivery-explore", null, null);
  handoff.stage_payload.direction_alignment = "selected";
  handoff.stage_payload.chosen_direction = "导出笔记为纯文本";
  handoff.stage_payload.code_anchors = ["src/export.py"];
  handoff.stage_payload.risk_signal = "standard-likely";
  handoff.next_skill = "delivery-frame-spec";
  handoff.stop_condition = "";
  handoff.presentation.to_task = "定框·路由与需求边界";
  handoff.presentation.continue_prompt = "请使用 delivery-frame-spec";
  return handoff;
}

const exploreSkeleton = buildHandoff("delivery-explore", null, null);
assert.equal(exploreSkeleton.next_skill, null);
assert.equal(exploreSkeleton.next_action, null);
assert.equal(exploreSkeleton.stage_payload.direction_alignment, "needs_choice");
assert.equal(exploreSkeleton.presentation.continue_prompt, "end");
assert.equal(exploreSkeleton.gate_status.status, "n/a");
assert.deepEqual(validate(exploreSkeleton, "hard"), []);

assert.deepEqual(validate(selectedExplore(), "hard"), []);

const emptyDirection = selectedExplore();
emptyDirection.stage_payload.chosen_direction = "  ";
assert.ok(validate(emptyDirection, "hard").some((error) => error.includes("chosen_direction")));

const emptyAnchors = selectedExplore();
emptyAnchors.stage_payload.code_anchors = [];
assert.ok(validate(emptyAnchors, "hard").some((error) => error.includes("code_anchors")));

const badRisk = selectedExplore();
badRisk.stage_payload.risk_signal = "INVALID_SIGNAL";
assert.ok(validate(badRisk, "hard").some((error) => error.includes("risk_signal")));

const badSignals = selectedExplore();
badSignals.stage_payload.quality_signals = "not-an-array";
assert.ok(validate(badSignals, "hard").some((error) => error.includes("quality_signals")));

const missingSignals = selectedExplore();
delete missingSignals.stage_payload.quality_signals;
assert.ok(validate(missingSignals, "hard").some((error) => error.includes("quality_signals")));

const fakeGate = selectedExplore();
fakeGate.gate_status.status = "pass";
assert.ok(validate(fakeGate, "hard").some((error) => error.includes("n/a")));

const noFramePrompt = selectedExplore();
noFramePrompt.presentation.continue_prompt = "end";
assert.ok(validate(noFramePrompt, "hard").some((error) => error.includes("continue_prompt")));

const advice = selectedExplore();
advice.next_skill = null;
advice.stop_condition = "用户只要建议，今天不立项";
advice.presentation.continue_prompt = "end";
assert.deepEqual(validate(advice, "hard"), []);

const adviceStillPrompts = structuredClone(advice);
adviceStillPrompts.presentation.continue_prompt = "请使用 delivery-frame-spec";
assert.ok(validate(adviceStillPrompts, "hard").some((error) => error.includes("continue_prompt")));

const adviceNoAnchor = structuredClone(advice);
adviceNoAnchor.stage_payload.code_anchors = [];
assert.ok(validate(adviceNoAnchor, "hard").some((error) => error.includes("code_anchors")));

const uninitialized = selectedExplore();
uninitialized.capability_snapshot.openspec = "cli-only";
uninitialized.next_skill = null;
uninitialized.stop_condition = "OpenSpec 未初始化，本次只读结束";
uninitialized.presentation.continue_prompt = "恢复 OpenSpec 后再定框";
assert.deepEqual(validate(uninitialized, "hard"), []);

const uninitializedTransition = selectedExplore();
uninitializedTransition.capability_snapshot.openspec = "cli-only";
assert.ok(
  validate(uninitializedTransition, "hard").some(
    (error) => error.includes("non-nominal") && error.includes("openspec")
  )
);

const waiting = buildHandoff("delivery-explore", null, null);
waiting.next_action = "继续澄清导出格式";
assert.ok(validate(waiting, "hard").some((error) => error.includes("next_action")));

const placeholderStop = buildHandoff("delivery-explore", null, null);
placeholderStop.stop_condition = "<草稿：填写当前真实停止条件>";
assert.ok(validate(placeholderStop, "hard").some((error) => error.includes("stop_condition")));

const needsChoiceTransition = clone("neg-explore-needs-choice-transition.json");
assert.deepEqual(validate(needsChoiceTransition, "hard"), ["needs_choice Explore state cannot transition"]);

console.log("PASS: additive handoff checks enforce blockers, risk-bound review, visual, gate links, and explore exits");

const alternative = clone("neg-hard-nonnominal-transition.json");
alternative.capability_bindings.memory.equivalent = {
  source: "local source inspection", permission: "project allows direct inspection",
  verified: true, evidence: ["src/export.py::export_notes", "tests/test_export.py"],
};
assert.deepEqual(validate(alternative,"hard"),[]);
alternative.capability_bindings.memory.equivalent.evidence=[];
assert.ok(validate(alternative,"hard").some(e => e.includes("non-nominal")));
