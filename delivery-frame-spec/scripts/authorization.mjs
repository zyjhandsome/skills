// Formal authority comes from the change. A Plan snapshot binds the reviewed design
// to the full revision without putting a self-referential digest into design.md.
import { createHash } from "node:crypto";
import { existsSync, lstatSync, readFileSync, readdirSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { parseGateRecord, stripGateRecord } from "./gate_record.mjs";
import { hashChange, normalizeRevision } from "./hash_change_artifacts.mjs";

function requireThat(ok, reason) {
  if (!ok) throw new Error(reason);
}
const read = (dir, file) => readFileSync(join(dir, file), "utf8").replace(/\r\n?/g, "\n");
const empty = (list) => Array.isArray(list) && !list.length;
const concrete = (text) =>
  typeof text === "string" &&
  text.trim() &&
  !/^(?:<.*>|none|null|n\/a|unknown|todo|tbd|待定|未指定|无|待填写)$/i.test(text.trim());
const timestamp = (text) =>
  /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)$/i.test(text) &&
  Number.isFinite(Date.parse(text));

export function checkRedaction(...fields) {
  for (const field of fields) {
    if (
      field &&
      /(?:[\w.+-]+@[\w.-]+\.[a-z]{2,}|\b(?:sk-|ghp_|AKIA)[\w-]{8,}|(?:bearer|password|api[_-]?key|密钥|token)\s*[:=： ]\s*[a-z0-9_\-]{6,}|(?:^|\D)1[3-9]\d{9}(?:\D|$))/i.test(
        field,
      )
    ) {
      throw new Error("sensitive input: redact before invoking the CLI");
    }
  }
}

function field(text, label) {
  const values = [...text.matchAll(new RegExp("^- " + label + "[：:][ \\t]*(.*)$", "gm"))];
  requireThat(values.length === 1, "missing or duplicate " + label);
  return values[0][1].trim();
}

function policy(dir, risk) {
  const proposal = stripGateRecord(read(dir, "proposal.md"));
  const route = field(proposal, "建议车道/风险");
  const low = risk === "low";
  requireThat(
    (low ? /^(Quick|Debug-Low)\s*\/\s*low$/i : /^(Standard|Debug-Medium)\s*\/\s*medium$/i).test(route),
    "ineligible route or risk",
  );
  requireThat(field(proposal, "停点覆盖") === "none", "caller override");
  for (const file of ["proposal.md", "design.md", "tasks.md"]) {
    if (!existsSync(join(dir, file))) continue;
    const text = file === "proposal.md" ? proposal : read(dir, file);
    requireThat(!/逐闸门确认|会话停点覆盖|建档停点覆盖|固定\s*High/i.test(text), "caller override");
    for (const [, level] of text.matchAll(
      /^[ \t]*-[ \t]*(?:风险等级|建议车道\/风险|风险\/闸门|delivery_risk)[ \t]*[:：][ \t]*(.+)$/gim,
    )) {
      const ratings = level.match(/\b(?:low|medium|high|standard|quick)\b|[低中高]风险/gi) ?? [];
      requireThat(
        ratings.length &&
          ratings.every((r) => (low ? /^(low|quick|低风险)$/i : /^(medium|standard|中风险)$/i).test(r)),
        "conflicting risk markers",
      );
    }
  }
  return proposal;
}

// Legacy contracts without a route field still use their original review protocol.
// For newly framed Medium/High work a live implementation decision cannot replace scope approval.
export function requireLiveScope(dir) {
  const proposal = read(dir, "proposal.md");
  const body = stripGateRecord(proposal);
  if (!/^- 建议车道\/风险[：:]/m.test(body)) return;
  const route = field(body, "建议车道/风险");
  if (/^(Quick|Debug-Low)\s*\/\s*low$/i.test(route)) return;
  const { spec } = parseGateRecord(proposal);
  const { scopeRevision, revision } = hashChange(dir);
  requireThat(
    spec?.status === "approved" &&
      spec.basis === "live" &&
      concrete(spec.approvedBy) &&
      timestamp(spec.approvedAt) &&
      (spec.scopeRevision
        ? spec.scopeRevision === scopeRevision
        : normalizeRevision(spec.revision) === revision),
    "live implementation requires approved current scope",
  );
}

export function allowDelegation(dir) {
  policy(dir, "medium");
}
export function allowRequest(dir, request) {
  const proposal = policy(dir, "low");
  const { spec } = parseGateRecord(read(dir, "proposal.md"));
  requireThat(
    spec?.status === "n/a" && concrete(request) && request === field(proposal, "原始请求"),
    "Low request must match the redacted contract and n/a spec gate",
  );
  checkRedaction(request);
}

function targets(dir) {
  const text = read(dir, "tasks.md");
  const blocks = text.split(/^- \[[^\]]\] .+$/m).slice(1);
  requireThat(blocks.length, "G8: missing task ownership");
  const paths = new Set();
  for (const block of blocks) {
    const fields = [
      ...block.matchAll(
        /^[ \t]+-[ \t]+(目标文件\/符号|文件\/符号|Exact files\/symbols|Target files\/symbols|允许修改|Allowed changes|Allowed paths)[ \t]*[:：][ \t]*(.*)$/gim,
      ),
    ];
    requireThat(fields.length, "G8: unknown task paths");
    for (const [, , value] of fields) {
      for (const item of value.split(/[,，、;；]/)) {
        const path = item
          .trim()
          .replaceAll(String.fromCharCode(96), "")
          .replaceAll("\\", "/")
          .replace(/^\.\//, "")
          .replace(/\/$/, "")
          .split(/::|#/)[0];
        requireThat(
          concrete(path) &&
            !/[:*?"<>|\s]/.test(path) &&
            path.split("/").every((p) => p && p !== ".." && p !== "."),
          "G8: use explicit repository-relative paths",
        );
        paths.add(path);
      }
    }
  }
  return [...paths].sort();
}

// Do not accept a CLI assertion of no conflicts. Re-enumerate sibling changes,
// including new ones, normalize Windows aliases, and reject ambiguous ownership.
function checkG8(dir) {
  const parent = dirname(resolve(dir));
  requireThat(basename(parent) === "changes", "G8: cannot identify active changes root");
  const own = targets(dir).map((p) => p.toLowerCase());
  for (const entry of readdirSync(parent, { withFileTypes: true })) {
    if (entry.name === "archive" || entry.name === basename(dir)) continue;
    requireThat(!entry.isSymbolicLink(), "G8: unresolved linked change");
    if (!entry.isDirectory()) continue;
    const other = join(parent, entry.name);
    requireThat(existsSync(join(other, "tasks.md")), "G8: unknown active change paths");
    for (const target of targets(other)) {
      const p = target.toLowerCase();
      requireThat(
        !own.some((o) => o === p || o.startsWith(p + "/") || p.startsWith(o + "/")),
        "G8: active change overlaps task paths",
      );
    }
  }
}

// Hash the actual bytes of each approved target (including absence after a deletion).
export function worktreeRevision(dir, repoRoot) {
  requireThat(repoRoot, "unknown repository root");
  const hash = createHash("sha256");
  for (const file of targets(dir)) {
    let path = resolve(repoRoot);
    for (const part of file.split("/")) {
      path = join(path, part);
      requireThat(!existsSync(path) || !lstatSync(path).isSymbolicLink(), "unresolved target symlink");
    }
    hash.update(file).update("\0");
    if (existsSync(path)) {
      requireThat(lstatSync(path).isFile(), "verification requires concrete files");
      hash.update(createHash("sha256").update(readFileSync(path)).digest("hex"));
    } else hash.update("absent");
    hash.update("\0");
  }
  return "sha256:" + hash.digest("hex");
}

function checkReadiness(dir, revision, mint) {
  const design = read(dir, "design.md");
  const records = [
    ...design.matchAll(/^## 实现就绪审查[ \t]*\n+~~~delivery-readiness\n([\s\S]+?)\n~~~[ \t]*$/gm),
  ];
  requireThat(
    records.length === 1 && concrete(design.slice(0, records[0].index).replace(/^#.*$/gm, "").trim()),
    "missing technical design or readiness review",
  );
  let review;
  try {
    review = JSON.parse(records[0][1]);
  } catch {
    throw new Error("invalid readiness record");
  }
  requireThat(
    review?.status === "pass" &&
      empty(review.blockers) &&
      empty(review.warnings) &&
      review.scope === "matched" &&
      concrete(review.scope_evidence),
    "missing or unresolved scope/readiness checks",
  );
  for (const key of ["cost", "migration", "compatibility", "rollback", "security", "irreversible"]) {
    const choice = review.decisions?.[key];
    requireThat(choice?.status === "resolved" && concrete(choice.evidence), "unresolved decision: " + key);
  }
  let h;
  try {
    h = JSON.parse(read(dir, "handoff.json"));
  } catch {
    throw new Error("missing or invalid review binding");
  }
  const payload = h.stage_payload;
  requireThat(
    payload?.risk === "medium" &&
      (!payload.route || ["Standard", "Debug-Medium"].includes(payload.route)) &&
      (!payload.stop_override || payload.stop_override === "none"),
    "Plan risk or caller constraints changed",
  );
  const anchor = h.state_source?.anchor?.replaceAll("\\", "/");
  requireThat(
    anchor === "openspec/changes/" + basename(dir) || anchor === resolve(dir).replaceAll("\\", "/"),
    "review refers to another change",
  );
  requireThat(
    h.source_revision?.revision_algo === 2 && h.source_revision.artifact_revision === revision,
    "missing or stale full review revision",
  );
  if (!mint && h.stage === "delivery-execute-verify") {
    const signed = parseGateRecord(read(dir, "proposal.md")).impl;
    const projected = payload.implementation_gate;
    requireThat(
      projected?.approval_mode === "delegated" &&
        projected.binds_to_revision === revision &&
        projected.recorded_at === signed.recordedAt &&
        projected.approved_at === signed.approvedAt &&
        projected.approved_by === signed.approvedBy,
      "Execute lost the reviewed implementation binding",
    );
    return;
  }
  requireThat(!["warn", "block"].includes(h.gate_status?.status), "new unresolved review findings");
  const r = h.stage_payload?.readiness_result;
  requireThat(
    h.stage === "delivery-plan-tasks" &&
      r?.binds_to_revision === revision &&
      r.status === "pass" &&
      empty(r.blockers) &&
      empty(r.warnings) &&
      empty(h.stage_payload.plan_decisions?.remaining_blockers),
    "missing or stale reviewed Plan revision",
  );
}

export function delegation(dir, mint = true) {
  allowDelegation(dir);
  const { spec } = parseGateRecord(read(dir, "proposal.md"));
  const { revision, scopeRevision, entries } = hashChange(dir);
  requireThat(
    spec?.status === "approved" &&
      spec.basis === "live" &&
      spec.delegateImpl === true &&
      spec.scopeRevision === scopeRevision &&
      normalizeRevision(spec.revision) &&
      concrete(spec.approvedBy) &&
      timestamp(spec.approvedAt) &&
      timestamp(spec.recordedAt) &&
      Date.parse(spec.approvedAt) <= Date.parse(spec.recordedAt) &&
      Date.parse(spec.recordedAt) <= Date.now(),
    "missing delegation or stale scope",
  );
  requireThat(
    entries.some((e) => e.path.startsWith("specs/")) ||
      /^skip_specs:[ \t]*true[ \t]*$/m.test(read(dir, ".openspec.yaml")),
    "missing approved specs",
  );
  checkReadiness(dir, revision, mint);
  checkG8(dir);
  return spec;
}

export function checkImplementation(dir) {
  const { impl } = parseGateRecord(read(dir, "proposal.md"));
  requireThat(
    impl?.status === "approved" &&
      normalizeRevision(impl.revision) === hashChange(dir).revision &&
      concrete(impl.approvedBy) &&
      timestamp(impl.approvedAt),
    "implementation gate missing or stale",
  );
  if (impl.recordedAt) {
    requireThat(
      timestamp(impl.recordedAt) &&
        Date.parse(impl.recordedAt) >= Date.parse(impl.approvedAt) &&
        Date.parse(impl.recordedAt) <= Date.now(),
      "invalid implementation recording time",
    );
  }
  if (impl.basis === "delegated") {
    const spec = delegation(dir, false);
    requireThat(
      impl.approvedBy === spec.approvedBy &&
        impl.approvedAt === spec.approvedAt &&
        Date.parse(impl.recordedAt) >= Date.parse(spec.recordedAt),
      "delegation superseded",
    );
  } else if (impl.basis === "request") allowRequest(dir, impl.note);
  else if (impl.recordedAt) requireLiveScope(dir);
  return impl;
}
