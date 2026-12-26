#!/usr/bin/env node
// @ts-check
/**
 * Validate a Delivery Family handoff JSON object. Zero dependencies (Node >= 18).
 *
 * Usage:
 *   node validate_handoff.mjs <handoff.json>        # file
 *   node validate_handoff.mjs -                     # stdin
 *   node validate_handoff.mjs <file> --profile legacy
 *   node validate_handoff.mjs <file> --repo-root <dir>
 */

import { createHash } from "node:crypto";
import { existsSync, readFileSync, realpathSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, isAbsolute, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import process from "node:process";
import { checkImplementation } from "./authorization.mjs";
import { hashChange, normalizeRevision } from "./hash_change_artifacts.mjs";
import { parseGateRecord, stripGateRecord } from "./gate_record.mjs";

// Compatibility is major-based: any delivery-family/<SUPPORTED_FAMILY_MAJOR>.x is accepted
// so additive minor bumps do not require editing this validator. CURRENT_FAMILY_VERSION is
// the version the templates currently emit; it is informational only.
export const SUPPORTED_FAMILY_MAJOR = 1;
export const CURRENT_FAMILY_VERSION = "delivery-family/1.7";
const SCHEMA_VERSION = "delivery-handoff/v1";
const SHA256 = /^sha256:[0-9a-f]{64}$/i;
const STAGES = new Set([
  "delivery-explore",
  "delivery-frame-spec",
  "delivery-plan-tasks",
  "delivery-execute-verify",
]);
const TOP_LEVEL = new Set([
  "schema_version",
  "family_version",
  "type",
  "handoff_id",
  "generated_at",
  "stage",
  "source_revision",
  "state_source",
  "capability_snapshot",
  "capability_bindings",
  "presentation_capability",
  "gate_status",
  "evidence_mode",
  "next_skill",
  "next_action",
  "required_inputs",
  "stop_condition",
  "stage_payload",
  "presentation",
]);
// Optional additive keys (additive v1 schema): accepted when present, never required.
const OPTIONAL_TOP_LEVEL = new Set(["previous_handoff_id"]);
// Formal transitions require OpenSpec and full evidence (Memory or an evidenced equivalent).
// Superpowers is soft (loaded|missing|inline|
// partial(...)) and never alone blocks transition. Degraded evidence does not exist.
// Use --profile legacy to validate pre-1.2 handoffs.
const NOMINAL_SNAPSHOT = { memory: "ok", openspec: "initialized" };
const STAGE_PAYLOAD_KEYS = {
  "delivery-explore": new Set([
    "direction_alignment",
    "chosen_direction",
    "non_goals",
    "code_anchors",
    "risk_signal",
    "quality_signals",
    "unknowns",
  ]),
  "delivery-frame-spec": new Set([
    "route",
    "risk",
    "confirmed_artifacts",
    "forbidden_scope",
    "open_questions",
  ]),
  "delivery-plan-tasks": new Set([
    "plan_tasks",
    "plan_decisions",
    "traceability",
    "readiness_result",
    "validation_plan",
    "risk_gates",
    "parallel_ownership",
  ]),
  "delivery-execute-verify": new Set([
    "overall_status",
    "task_status",
    "current_failures_or_blocks",
    "artifact_backflow",
    "alignment_backflow",
    "fresh_verification_evidence",
    "spec_coherence",
    "code_review",
    "archive",
    "asset_writeback",
  ]),
};

/** @param {unknown} value */
function isPlainObject(value) {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/** @param {unknown} value @returns {number | null} */
export function familyMajor(value) {
  if (typeof value !== "string" || !value.startsWith("delivery-family/")) return null;
  const tail = value.split("/", 2)[1];
  const major = tail.split(".", 1)[0];
  if (!/^\d+$/.test(major)) return null;
  return Number.parseInt(major, 10);
}

// Mirrors Python datetime.fromisoformat (with Z -> +00:00): ISO date, optional time,
// optional fractional seconds, optional UTC offset.
const RFC3339_RE =
  /^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?(Z|[+-]\d{2}:\d{2}(:\d{2})?)?)?$/;

/** @param {unknown} value */
export function isRfc3339(value) {
  if (typeof value !== "string" || !value) return false;
  if (!RFC3339_RE.test(value)) return false;
  const normalized = value.replace(" ", "T").replace(/([+-]\d{2}:\d{2}):\d{2}$/, "$1");
  return !Number.isNaN(Date.parse(normalized));
}

/**
 * @param {unknown} value @param {string} path @param {string[]} errors
 * @returns {Record<string, any>}
 */
function requireObject(value, path, errors) {
  if (!isPlainObject(value)) {
    errors.push(`${path} must be an object`);
    return {};
  }
  return /** @type {Record<string, any>} */ (value);
}

/**
 * @param {unknown} value @param {string} path @param {string[]} errors
 * @returns {any[]}
 */
function requireArray(value, path, errors) {
  if (!Array.isArray(value)) {
    errors.push(`${path} must be an array`);
    return [];
  }
  return value;
}

/**
 * @param {Record<string, any>} obj @param {Iterable<string>} keys
 * @param {string} path @param {string[]} errors
 */
function requireKeys(obj, keys, path, errors) {
  const missing = [...keys].filter((k) => !(k in obj)).sort();
  if (missing.length) errors.push(`${path} missing keys: ${missing.join(", ")}`);
}

/** @param {unknown} value */
function reprish(value) {
  return value === null || value === undefined ? "None" : JSON.stringify(value);
}

/**
 * @param {unknown} data
 * @param {"hard" | "legacy"} [profile]
 * @param {{ repoRoot?: string, changeDir?: string }} [options]
 * @returns {string[]}
 */
export function validate(data, profile = "hard", options = {}) {
  /** @type {string[]} */
  const errors = [];
  const root = requireObject(data, "$", errors);
  requireKeys(root, TOP_LEVEL, "$", errors);
  // Forward-compatible extension: keys prefixed with "x_" are reserved for additive,
  // non-authoritative extensions and are ignored by this validator.
  const extras = Object.keys(root)
    .filter((k) => !TOP_LEVEL.has(k) && !OPTIONAL_TOP_LEVEL.has(k) && !k.startsWith("x_"))
    .sort();
  if (extras.length) errors.push(`$ has unsupported top-level keys: ${extras.join(", ")}`);
  if ("previous_handoff_id" in root) {
    const prev = root.previous_handoff_id;
    if (prev !== null && (typeof prev !== "string" || !prev)) {
      errors.push("previous_handoff_id must be a non-empty string or null");
    }
  }

  if (root.schema_version !== SCHEMA_VERSION) {
    errors.push(`schema_version must be ${SCHEMA_VERSION}`);
  }
  if (familyMajor(root.family_version) !== SUPPORTED_FAMILY_MAJOR) {
    errors.push(
      `family_version major must be ${SUPPORTED_FAMILY_MAJOR} ` +
        `(e.g. ${CURRENT_FAMILY_VERSION}); got ${reprish(root.family_version)}`
    );
  }
  if (root.type !== "delivery-handoff") errors.push("type must be delivery-handoff");
  if (typeof root.handoff_id !== "string" || !root.handoff_id) {
    errors.push("handoff_id must be a non-empty string");
  }
  if (!isRfc3339(root.generated_at)) errors.push("generated_at must be an RFC3339 timestamp");

  const stage = root.stage;
  if (!STAGES.has(stage)) {
    errors.push(`stage must be one of: ${[...STAGES].sort().join(", ")}`);
  }

  const revision = requireObject(root.source_revision, "source_revision", errors);
  requireKeys(revision, ["repo_head", "artifact_revision", "state_observed_at"], "source_revision", errors);
  if (revision.repo_head !== null && revision.repo_head !== undefined && typeof revision.repo_head !== "string") {
    errors.push("source_revision.repo_head must be a string or null");
  }
  if (
    revision.artifact_revision !== null &&
    revision.artifact_revision !== undefined &&
    typeof revision.artifact_revision !== "string"
  ) {
    errors.push("source_revision.artifact_revision must be a string or null");
  }
  if (!isRfc3339(revision.state_observed_at)) {
    errors.push("source_revision.state_observed_at must be RFC3339");
  }
  if ("revision_algo" in revision && revision.revision_algo !== undefined) {
    if (!Number.isInteger(revision.revision_algo) || revision.revision_algo < 1) {
      errors.push("source_revision.revision_algo must be an integer >= 1");
    }
  }

  const state = requireObject(root.state_source, "state_source", errors);
  requireKeys(state, ["kind", "label", "anchor"], "state_source", errors);
  if (!["none", "openspec_change"].includes(state.kind)) {
    errors.push("state_source.kind must be none or openspec_change");
  }
  if (state.kind === "openspec_change" && !state.anchor) {
    errors.push("state_source.anchor is required for openspec_change");
  }
  if (state.kind === "none" && state.anchor !== null && state.anchor !== undefined) {
    errors.push("state_source.anchor must be null when kind is none");
  }

  const snapshot = requireObject(root.capability_snapshot, "capability_snapshot", errors);
  requireKeys(snapshot, ["memory", "openspec", "superpowers"], "capability_snapshot", errors);
  if (!["ok", "stale-index", "down"].includes(snapshot.memory)) {
    errors.push("capability_snapshot.memory has an invalid value");
  }
  if (!["initialized", "cli-only", "unavailable"].includes(snapshot.openspec)) {
    errors.push("capability_snapshot.openspec has an invalid value");
  }
  const superpowers = snapshot.superpowers;
  if (
    !(
      ["loaded", "missing", "inline"].includes(superpowers) ||
      (typeof superpowers === "string" && superpowers.startsWith("partial("))
    )
  ) {
    errors.push("capability_snapshot.superpowers has an invalid value");
  }

  const bindings = requireObject(root.capability_bindings, "capability_bindings", errors);
  requireKeys(bindings, ["openspec", "memory", "superpowers", "subagents"], "capability_bindings", errors);

  const presentationCap = requireObject(root.presentation_capability, "presentation_capability", errors);
  requireKeys(presentationCap, ["mode", "source"], "presentation_capability", errors);
  if (!["delivery-ui/v1", "legacy-v0", "markdown"].includes(presentationCap.mode)) {
    errors.push("presentation_capability.mode has an invalid value");
  }
  if (!["host-declared", "detected", "unknown"].includes(presentationCap.source)) {
    errors.push("presentation_capability.source has an invalid value");
  }

  const gate = requireObject(root.gate_status, "gate_status", errors);
  requireKeys(
    gate,
    [
      "status",
      "summary",
      "evidence",
      "approved_by",
      "approved_at",
      "binds_to_revision",
      "accepted_warning_ids",
    ],
    "gate_status",
    errors
  );
  if (!["n/a", "pending", "pass", "warn", "block"].includes(gate.status)) {
    errors.push("gate_status.status has an invalid value");
  }
  requireArray(gate.evidence, "gate_status.evidence", errors);
  const warnings = requireArray(gate.accepted_warning_ids, "gate_status.accepted_warning_ids", errors);
  if (warnings.some((w) => typeof w !== "string" || !w)) {
    errors.push("gate_status.accepted_warning_ids must contain non-empty strings");
  }
  const approvalValues = [gate.approved_by, gate.approved_at, gate.binds_to_revision];
  const isNullish = (/** @type {unknown} */ v) => v === null || v === undefined;
  if (approvalValues.some((v) => !isNullish(v))) {
    if (approvalValues.some(isNullish)) {
      errors.push("gate approval requires approved_by, approved_at, and binds_to_revision together");
    }
    if (!isRfc3339(gate.approved_at)) {
      errors.push("gate_status.approved_at must be RFC3339 when approval exists");
    }
    if (!revisionsMatch(gate.binds_to_revision, revision.artifact_revision)) {
      errors.push("gate approval must bind source_revision.artifact_revision");
    }
  }
  if (gate.status === "warn" && (root.next_skill || root.next_action) && warnings.length === 0) {
    errors.push("a continuing warn gate requires accepted_warning_ids");
  }
  const visibleGate = JSON.stringify({ summary: gate.summary ?? null, evidence: gate.evidence ?? null });
  for (const warning of warnings) {
    if (typeof warning === "string" && warning && !visibleGate.includes(warning)) {
      errors.push(`accepted warning id is not visible in gate summary/evidence: ${warning}`);
    }
  }

  if (!["full", "degraded"].includes(root.evidence_mode)) {
    errors.push("evidence_mode must be full or degraded");
  }
  const nextSkill = root.next_skill ?? null;
  const nextAction = root.next_action ?? null;
  if (nextSkill !== null && nextAction !== null) {
    errors.push("next_skill and next_action cannot both be non-null");
  }

  if (profile === "hard") {
    if (root.evidence_mode !== "full") {
      errors.push("hard profile: evidence_mode must be full (no degraded evidence mode)");
    }
    const hasTransition = nextSkill !== null || nextAction !== null;
    const equivalent = bindings.memory?.equivalent;
    const supported = equivalent?.verified === true && namedPerson(equivalent.source) &&
      namedPerson(equivalent.permission) && Array.isArray(equivalent.evidence) &&
      equivalent.evidence.length > 0 && equivalent.evidence.every(namedPerson);
    const nonNominal = Object.entries(NOMINAL_SNAPSHOT)
      .filter(([key, nominal]) => snapshot[key] !== nominal && !(key === "memory" && supported))
      .map(([key]) => `${key}=${reprish(snapshot[key])}`)
      .sort();
    if (hasTransition && nonNominal.length) {
      errors.push(
        "hard profile: a non-nominal capability_snapshot cannot carry a stage " +
          `transition (${nonNominal.join(", ")}); report the failure with ` +
          "next_skill/next_action null and a stop_condition instead"
      );
    }
  }
  requireArray(root.required_inputs, "required_inputs", errors);
  if (typeof root.stop_condition !== "string") {
    errors.push("stop_condition must be a string");
  }

  const payload = requireObject(root.stage_payload, "stage_payload", errors);
  if (stage in STAGE_PAYLOAD_KEYS) {
    requireKeys(payload, STAGE_PAYLOAD_KEYS[/** @type {keyof typeof STAGE_PAYLOAD_KEYS} */ (stage)], "stage_payload", errors);
  }

  // The closing review gate can be live even when implementation was delegated.
  for (const approval of [gate, payload.implementation_gate]) {
    if (!approval || !("approval_mode" in Object(approval))) continue;
    const mode = approval.approval_mode;
    if (!["live","harness","request","delegated"].includes(mode)) errors.push("invalid approval_mode");
    if (mode !== "request" && mode !== "delegated") continue;
    const risk = mode === "request" ? "low" : "medium";
    if (payload.risk !== risk || (payload.route && !(risk === "low" ? ["Quick","Debug-Low"] :
        ["Standard","Debug-Medium"]).includes(payload.route))) errors.push("approval_mode conflicts with route or risk");
    if (mode === "delegated" && (approval === gate ? gate.status !== "pass" || warnings.length :
        !isRfc3339(approval.recorded_at))) errors.push("delegated approval requires a recorded pass without warnings");
    if (!namedPerson(approval.approved_by) || !isRfc3339(approval.approved_at) ||
        !normalizeRevision(approval.binds_to_revision) || !revisionsMatch(approval.binds_to_revision,revision.artifact_revision))
      errors.push("approval_mode requires current approval evidence");
    if (options.changeDir) {
      try {
        const current = checkImplementation(options.changeDir);
        if (current.basis !== mode || current.approvedBy !== approval.approved_by ||
            current.approvedAt !== approval.approved_at || !revisionsMatch(current.revision, approval.binds_to_revision) ||
            (approval !== gate && current.recordedAt !== approval.recorded_at)) errors.push("approval_mode differs from implementation record");
      } catch { errors.push("missing or invalid current implementation authority"); }
    }
    if (mode === "delegated" && stage === "delivery-plan-tasks") {
      const checked = payload.readiness_result;
      if (checked?.status !== "pass" || !Array.isArray(checked.warnings) || checked.warnings.length ||
          !revisionsMatch(checked.binds_to_revision,revision.artifact_revision)) errors.push("delegated readiness is stale or unresolved");
    }
  }

  const presentation = requireObject(root.presentation, "presentation", errors);
  requireKeys(
    presentation,
    ["schema", "from_task", "to_task", "summary", "evidence", "continue_prompt"],
    "presentation",
    errors
  );
  if (presentation.schema !== "delivery-presentation/v1") {
    errors.push("presentation.schema must be delivery-presentation/v1");
  }
  requireArray(presentation.evidence, "presentation.evidence", errors);

  if (stage === "delivery-explore") {
    if (nextAction !== null) errors.push("Explore must use next_skill, not next_action");
    if (!["selected", "needs_choice"].includes(payload.direction_alignment)) {
      errors.push("Explore direction_alignment must be selected or needs_choice");
    }
    if (state.kind !== "none") errors.push("Explore must use state_source.kind none");
    if (revision.artifact_revision !== null) {
      errors.push("Explore must have source_revision.artifact_revision null");
    }
    if (gate.status !== "n/a") errors.push("Explore gate_status.status must be n/a");
    if (!isNullish(gate.approved_by) || !isNullish(gate.approved_at) || !isNullish(gate.binds_to_revision)) {
      errors.push("Explore handoff cannot carry gate approval");
    }
    if (typeof payload.chosen_direction !== "string") {
      errors.push("stage_payload.chosen_direction must be a string");
    }
    if (!["none", "standard-likely", "high-likely"].includes(payload.risk_signal)) {
      errors.push("Explore stage_payload.risk_signal must be none, standard-likely, or high-likely");
    }
    for (const listKey of ["non_goals", "code_anchors", "quality_signals", "unknowns"]) {
      if (listKey in payload) {
        const arr = requireArray(payload[listKey], `stage_payload.${listKey}`, errors);
        if (arr.some((item) => typeof item !== "string" || !item.trim() || /^<[^>]+>$/.test(item.trim()))) {
          errors.push(`stage_payload.${listKey} must contain concrete non-empty strings`);
        }
      }
    }
    if (![null, "delivery-frame-spec"].includes(nextSkill)) {
      errors.push("Explore next_skill may only be delivery-frame-spec or null");
    }
    if (payload.direction_alignment === "needs_choice" && nextSkill !== null) {
      errors.push("needs_choice Explore state cannot transition");
    }
    if (payload.direction_alignment === "selected") {
      if (
        typeof payload.chosen_direction !== "string" ||
        !payload.chosen_direction.trim() ||
        /^<[^>]+>$/.test(payload.chosen_direction.trim())
      ) {
        errors.push("selected Explore direction requires a concrete non-empty chosen_direction");
      }
      if (!Array.isArray(payload.code_anchors) || payload.code_anchors.length === 0) {
        errors.push("selected Explore direction requires at least one code_anchors entry");
      }
    }
    const stopText = typeof root.stop_condition === "string" ? root.stop_condition.trim() : "";
    const continuePrompt = typeof presentation.continue_prompt === "string" ? presentation.continue_prompt.trim() : "";
    if (nextSkill === "delivery-frame-spec") {
      if (stopText !== "") {
        errors.push("transitioning Explore handoff must have empty stop_condition");
      }
      if (!continuePrompt.includes("delivery-frame-spec")) {
        errors.push("transitioning Explore handoff presentation.continue_prompt must reference delivery-frame-spec");
      }
    } else if (nextSkill === null) {
      if (!stopText || /^<[^>]+>$/.test(stopText)) {
        errors.push("non-transition Explore handoff requires a concrete stop_condition");
      }
      if (/^请使用\s+delivery-frame-spec\s*$/i.test(continuePrompt)) {
        errors.push("non-transition Explore handoff presentation.continue_prompt cannot prompt 请使用 delivery-frame-spec");
      }
    }
  } else if (stage === "delivery-frame-spec") {
    if ("external_artifacts" in payload) {
      if (!Array.isArray(payload.external_artifacts)) {
        errors.push("stage_payload.external_artifacts must be an array");
      } else {
        if (payload.external_artifacts.length > 10) errors.push("stage_payload.external_artifacts may contain at most 10 items");
        for (const [index, artifact] of payload.external_artifacts.entries()) {
          const label = `stage_payload.external_artifacts[${index}]`;
          if (!isPlainObject(artifact)) {
            errors.push(`${label} must be an object`);
            continue;
          }
          const keys = Object.keys(artifact);
          const extraKeys = keys.filter((key) => !["path", "digest", "claims_used"].includes(key));
          if (extraKeys.length) errors.push(`${label} has unsupported keys: ${extraKeys.join(", ")}`);
          if (typeof artifact.path !== "string" || !artifact.path.trim()) errors.push(`${label}.path is required`);
          if (typeof artifact.digest !== "string" || !SHA256.test(artifact.digest)) errors.push(`${label}.digest must use sha256:<64-hex>`);
          if (!Array.isArray(artifact.claims_used) || artifact.claims_used.length === 0 || artifact.claims_used.some((claim) => typeof claim !== "string" || !claim.trim())) {
            errors.push(`${label}.claims_used must be a non-empty string array`);
          }
          if (options.repoRoot && typeof artifact.path === "string" && artifact.path.trim()) {
            const absolute = isAbsolute(artifact.path) ? artifact.path : resolve(options.repoRoot, artifact.path);
            if (!existsSync(absolute)) errors.push(`${label}.path does not exist: ${absolute}`);
            else if (typeof artifact.digest === "string" && SHA256.test(artifact.digest)) {
              const actual = `sha256:${createHash("sha256").update(readFileSync(absolute)).digest("hex")}`;
              if (actual !== artifact.digest.toLowerCase()) errors.push(`${label}.digest does not match file contents`);
            }
          }
        }
      }
    }
    if (![null, "delivery-explore", "delivery-plan-tasks", "delivery-execute-verify"].includes(nextSkill)) {
      errors.push("Frame next_skill is invalid");
    }
    if (["delivery-plan-tasks", "delivery-execute-verify"].includes(nextSkill)) {
      if (state.kind !== "openspec_change") {
        errors.push("Frame mutation transition requires openspec_change state");
      }
      if (!["pass", "warn"].includes(gate.status)) {
        errors.push("Frame mutation transition requires a pass or accepted warn gate");
      }
      if (isNullish(gate.binds_to_revision)) {
        errors.push("Frame mutation transition requires revision-bound approval");
      }
      if (!revision.artifact_revision) {
        errors.push("Frame mutation transition requires artifact_revision");
      }
    }
  } else if (stage === "delivery-plan-tasks") {
    if (state.kind !== "openspec_change") errors.push("Plan must use openspec_change state");
    if (![null, "delivery-execute-verify"].includes(nextSkill)) {
      errors.push("Plan next_skill may only be delivery-execute-verify or null");
    }
    if (nextSkill === "delivery-execute-verify") {
      for (const [name, blockers] of [
        ["readiness_result.blockers", payload.readiness_result?.blockers],
        ["plan_decisions.remaining_blockers", payload.plan_decisions?.remaining_blockers],
      ]) {
        if (!Array.isArray(blockers) || blockers.length) errors.push(`Plan execution transition requires empty ${name}`);
      }
      if (!["pass", "warn"].includes(gate.status)) {
        errors.push("Plan execution transition requires a pass or accepted warn gate");
      }
      if (isNullish(gate.binds_to_revision)) {
        errors.push("Plan execution transition requires revision-bound approval");
      }
      if (!revision.artifact_revision) {
        errors.push("Plan execution transition requires artifact_revision");
      }
      if (payload.quality_profiles?.visual === "required") {
        if (!Array.isArray(payload.visual_validation_plan) || payload.visual_validation_plan.length === 0) {
          errors.push("stage_payload.visual_validation_plan must be a non-empty array when visual is required");
        }
      }
    }
  } else if (stage === "delivery-execute-verify") {
    if (state.kind !== "openspec_change") errors.push("Execute must use openspec_change state");
    if (nextSkill !== null) errors.push("Execute must use next_action, not next_skill");
    const archive = requireObject(payload.archive, "stage_payload.archive", errors);
    const review = requireObject(payload.code_review, "stage_payload.code_review", errors);
    if (payload.overall_status === "verified") {
      if (archive.status !== "deferred_to_openspec") {
        errors.push("verified Execute handoff must defer archive to OpenSpec");
      }
      if (nextAction === null) {
        errors.push("verified Execute handoff requires the resolved archive next_action");
      }
      if (!Array.isArray(payload.current_failures_or_blocks) || payload.current_failures_or_blocks.length) {
        errors.push("verified Execute handoff requires zero current failures or blockers");
      }
      if (!["pass", "warn"].includes(payload.spec_coherence)) errors.push("unresolved spec_coherence");
      const mode = review.mode ?? null;
      const indep = review.independent_review ?? null;
      if (mode === null || indep === null) {
        errors.push(
          "verified Execute handoff requires code_review.mode and code_review.independent_review"
        );
      } else if (mode === "self_fresh_context") {
        const changeDir = options.changeDir ?? (typeof state.anchor === "string" && state.anchor
          ? resolve(options.repoRoot ?? process.cwd(), state.anchor) : null);
        if (indep !== "low_accepted" || !namedPerson(review.accepted_by) ||
            (payload.risk !== undefined && payload.risk !== "low") ||
            !approvedLowRisk(changeDir, revision.artifact_revision)) {
          errors.push("self_fresh_context requires an approved Low risk revision and explicit user acceptance");
        }
      } else if (mode === "independent") {
        if (!namedPerson(review.reviewer)) errors.push("verified independent review requires a named reviewer");
        if (indep !== (review.status === "warn" ? "required_warn_accepted" : "required_pass")) {
          errors.push("independent_review must match the recorded review status");
        }
      } else if (!["independent", "self_fresh_context"].includes(mode)) {
        errors.push("code_review.mode must be independent or self_fresh_context");
      }
      if (!["pass", "warn"].includes(review.status)) {
        errors.push("verified Execute handoff requires code_review.status pass or warn");
      }
      if ((review.status === "warn" || payload.spec_coherence === "warn") &&
          (gate.status !== "warn" || !gate.accepted_warning_ids?.length)) {
        errors.push("verified warnings require an accepted warning gate");
      }
      if (revision.revision_algo >= 2 || mode === "self_fresh_context" || review.binds_to_revision != null) {
        if (!normalizeRevision(review.binds_to_revision) || !revisionsMatch(review.binds_to_revision, revision.artifact_revision)) {
          errors.push("code_review must bind to the reviewed artifact revision");
        }
      }
    }
    const implementationGate = payload.implementation_gate;
    const gatePresent = implementationGate !== null && implementationGate !== undefined;
    if (gatePresent) {
      const bound =
        isPlainObject(implementationGate) &&
        typeof implementationGate.approved_by === "string" &&
        implementationGate.approved_by.length > 0 &&
        isRfc3339(implementationGate.approved_at) &&
        implementationGate.binds_to_revision !== null &&
        implementationGate.binds_to_revision !== undefined &&
        revisionsMatch(implementationGate.binds_to_revision, revision.artifact_revision);
      if (!bound) errors.push("implementation gate is stale for the current artifact_revision");
    }
    if (
      payload.overall_status === "verified" &&
      Number.isInteger(revision.revision_algo) &&
      revision.revision_algo >= 2 &&
      !gatePresent
    ) {
      errors.push("verified Execute handoff requires implementation_gate when revision_algo >= 2");
    }
    if (
      payload.overall_status === "verified" &&
      payload.visual_evidence?.required === true &&
      payload.visual_evidence.g9 !== "pass"
    ) {
      errors.push("visual_evidence.g9 must be pass when visual evidence is required");
    }
    if (payload.overall_status === "verified" && payload.visual_evidence?.required === true &&
        revision.revision_algo >= 2 && (!normalizeRevision(payload.visual_evidence.source_artifact_revision) ||
        !revisionsMatch(payload.visual_evidence.source_artifact_revision, implementationGate?.binds_to_revision))) {
      errors.push("visual evidence revision must match the approved implementation gate");
    }
  }

  return errors;
}

/**
 * `<root>/openspec/changes/<id>` resolves to `<root>`; otherwise searches upwards for `.git`
 * (stopping before os.tmpdir() so temporary sandboxes do not escape to a parent git repo).
 * @param {string | null | undefined} changeDir
 * @returns {string | null}
 */
export function deriveRepoRootFromChangeDir(changeDir) {
  if (!changeDir) return null;
  const resolved = resolve(changeDir);
  const changesDir = dirname(resolved);
  const openspecDir = dirname(changesDir);
  if (basename(changesDir) === "changes" && basename(openspecDir) === "openspec") {
    return dirname(openspecDir);
  }
  const tempRoot = resolve(tmpdir()).toLowerCase();
  for (let dir = resolved; dir !== dirname(dir); dir = dirname(dir)) {
    if (dir.toLowerCase() === tempRoot) break;
    if (existsSync(join(dir, ".git"))) return dir;
  }
  return null;
}

/**
 * `<root>/openspec/changes/<id>/handoff.json` resolves to `<root>`; otherwise cwd.
 * @param {string | null} handoffPath
 * @param {string|null} cwd
 */
export function deriveRepoRoot(handoffPath, cwd) {
  if (!handoffPath) return cwd;
  const resolved = resolve(handoffPath);
  if (basename(resolved) === "handoff.json") {
    const derived = deriveRepoRootFromChangeDir(dirname(resolved));
    if (derived) return derived;
  }
  return cwd;
}

function namedPerson(value) {
  return typeof value === "string" && !!value.trim() && !/^(?:<.*>|none|null|n\/a|unknown|todo|tbd|待定|未指定)$/i.test(value.trim());
}

// A handoff can report a risk, but only the approved artifacts authorize the Low exception.
function approvedLowRisk(changeDir, revision) {
  if (!changeDir || !normalizeRevision(revision)) return false;
  try {
    const proposal = readFileSync(join(changeDir, "proposal.md"), "utf8");
    const gate = parseGateRecord(proposal).impl;
    if (gate?.status !== "approved" || !revisionsMatch(gate.revision, revision) ||
        hashChange(changeDir).revision !== normalizeRevision(revision)) return false;
    const tasks = readFileSync(join(changeDir, "tasks.md"), "utf8");
    const records = stripGateRecord(proposal) + "\n" + tasks;
    const levels = [];
    for (const match of records.matchAll(/^\s*-\s*(?:风险等级|建议车道\/风险|风险\/闸门|delivery_risk)\s*[:：]\s*([^\n；;]+)/gmi)) {
      levels.push(
        ...(match[1].match(/\b(?:low|medium|high|standard)\b|[低中高]风险|(?:^|(?<=[\/\s,，]))[低中高](?=$|[\/\s,，])/gi) ?? [])
          .map((s) => s.toLowerCase())
      );
    }
    return levels.length > 0 && levels.every((level) => level === "low" || level === "低风险" || level === "低");
  } catch {
    return false;
  }
}

/** @param {unknown} left @param {unknown} right */
function revisionsMatch(left, right) {
  const normalizedLeft = normalizeRevision(left);
  const normalizedRight = normalizeRevision(right);
  if (normalizedLeft && normalizedRight) return normalizedLeft === normalizedRight;
  return left === right;
}

function main() {
  const args = process.argv.slice(2);
  /** @type {"hard" | "legacy"} */
  let profile = "hard";
  /** @type {string | null} */
  let repoRootFlag = null;
  /** @type {string[]} */
  const positional = [];
  for (let i = 0; i < args.length; i += 1) {
    if (args[i] === "--profile") {
      const value = args[i + 1];
      if (value !== "hard" && value !== "legacy") {
        console.error("ERROR: --profile must be hard or legacy");
        return 2;
      }
      profile = value;
      i += 1;
    } else if (args[i] === "--repo-root") {
      const value = args[i + 1];
      if (!value) {
        console.error("ERROR: --repo-root requires a directory");
        return 2;
      }
      repoRootFlag = value;
      i += 1;
    } else {
      positional.push(args[i]);
    }
  }
  if (positional.length !== 1) {
    console.error("usage: node validate_handoff.mjs <handoff.json | -> [--profile hard|legacy] [--repo-root <dir>]");
    return 2;
  }

  let data;
  try {
    const raw = positional[0] === "-" ? readFileSync(0, "utf-8") : readFileSync(positional[0], "utf-8");
    data = JSON.parse(raw);
  } catch (exc) {
    console.error(`INVALID JSON: ${exc instanceof Error ? exc.message : exc}`);
    return 2;
  }

  const fileArg = positional[0] === "-" ? null : resolve(positional[0]);
  const adjacentChangeDir =
    fileArg && basename(fileArg) === "handoff.json" && existsSync(join(dirname(fileArg), "proposal.md"))
      ? dirname(fileArg)
      : undefined;
  const errors = validate(data, profile, {
    repoRoot: repoRootFlag ?? deriveRepoRoot(fileArg, process.cwd()),
    changeDir: adjacentChangeDir,
  });
  if (errors.length) {
    for (const error of errors) console.error(`ERROR: ${error}`);
    return 1;
  }
  console.log(`PASS: valid delivery-handoff/v1 (${profile} profile)`);
  return 0;
}

if (
  process.argv[1] && process.argv[1] !== "-" && existsSync(resolve(process.argv[1])) &&
  pathToFileURL(realpathSync(resolve(process.argv[1]))).href.toLowerCase() ===
    pathToFileURL(realpathSync(fileURLToPath(import.meta.url))).href.toLowerCase()
) {
  process.exit(main());
}
