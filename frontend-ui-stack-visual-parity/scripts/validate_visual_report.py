#!/usr/bin/env python3
"""Validate the machine anchors of a UI stack visual parity report.

Exit 0: valid shape. Exit 3: validation errors. Exit 4: path missing.
Zero third-party dependencies.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


PLACEHOLDER = re.compile(r"^(?:|<[^>]+>|tbd|todo|n/?a|none|null|待定|待补)$", re.I)
EMPTY_LIST_VALUE = re.compile(r"^(?:\[\s*\]|无|none|n/?a|null)$", re.I)
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".ppm"}
SUBSTITUTE_EVIDENCE_PREFIX = re.compile(r"^(?:manual|computed-style|devtools|policy|threshold|approved-substitute)\s*:", re.I)
APPROVED_SKIP_NOTE = re.compile(r"(?:approved|accepted|waived|coverage[-_ ]gap|已批准|用户确认|用户接受|显式接受|豁免)", re.I)
PHASE_B_TOKEN = re.compile(r"(?:go:visual-fix|go:phase-b|开始修复|批准按方案改\s*css)", re.I)
DISALLOWED_GO_PROSE = re.compile(r"^(?:继续|看起来没问题|全部放行|同意|好的|可以|ok|yes|approved)$", re.I)
ISO_TIMESTAMP = re.compile(
    r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})?$"
)
REQUIRED_EVIDENCE_CHECKS = ["V0", "V1", "V2", "V3", "V4"]
REQUIRED_PRIMARY_CHECKS = ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]
REQUIRED_CHECKS = REQUIRED_EVIDENCE_CHECKS + REQUIRED_PRIMARY_CHECKS
REQUIRED_STATUS = {
    "schema": {"visual-parity-report/v1"},
    "producer": {"frontend-ui-stack-visual-parity"},
    "execution_scope": {"analysis_only", "analysis_and_remediation"},
    "analysis_status": {"partial", "blocked", "complete"},
    "strategy_status": {"needs_choice", "decided", "not_needed"},
    "remediation_status": {"not_started", "awaiting_go", "in_progress", "done", "skipped"},
    "assessment_mode": {"strict_parity", "consistency_review"},
    "behavior_parity_required": {"yes", "no"},
    "visual_acceptance_required": {"yes", "no"},
    "final_visual_result": {"pending", "pass", "fail"},
}
OPTIONAL_STATUS = {
    "parity_topology": {"same-repo", "cross-repo"},
}


def clean(value: str) -> str:
    return value.strip().strip("`").strip()


def table_map(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in text.splitlines():
        match = re.match(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", line)
        if not match:
            continue
        key, value = clean(match.group(1)), clean(match.group(2))
        if key and key not in {"字段", "Id", "id", "---"} and not set(key) <= {"-", ":"}:
            values.setdefault(key, value)
    return values


def checklist(text: str) -> dict[str, tuple[str, str]]:
    rows: dict[str, tuple[str, str]] = {}
    for line in text.splitlines():
        match = re.match(r"^\|\s*`?([VPS]\d+)`?\s*\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|", line, re.I)
        if match:
            rows[match.group(1).upper()] = (
                clean(match.group(2)).lower(),
                clean(match.group(3)),
            )
    return rows


def section_value(text: str, label: str) -> str | None:
    match = re.search(rf"^-\s*{re.escape(label)}\s*[：:]\s*(.+)$", text, re.M | re.I)
    return clean(match.group(1)) if match else None


def parse_required_state_rows(text: str) -> list[dict[str, str]]:
    heading = re.search(r"^###\s+Required state evidence\s*$", text, re.M | re.I)
    if not heading:
        return []
    tail = text[heading.end() :]
    next_heading = re.search(r"^#{2,3}\s+", tail, re.M)
    section = tail[: next_heading.start()] if next_heading else tail
    headers: list[str] | None = None
    rows: list[dict[str, str]] = []
    for raw_line in section.splitlines():
        line = raw_line.strip()
        if not line.startswith("|") or not line.endswith("|"):
            continue
        cells = [clean(cell) for cell in line.strip("|").split("|")]
        if len(cells) < 2 or all(set(cell) <= {"-", ":"} and bool(cell) for cell in cells):
            continue
        if headers is None:
            headers = [cell.lower() for cell in cells]
            continue
        if len(cells) != len(headers):
            rows.append({"__malformed__": raw_line})
            continue
        rows.append(dict(zip(headers, cells)))
    return rows


def _parse_phase_b_go(raw: str | None, expected_packet_revision: str) -> str | None:
    """Return an error string if Phase B go is missing, plain prose, or revision-mismatched."""
    if raw is None or PLACEHOLDER.match(raw) or raw.lower() in {"未批准", "n/a-analysis-only"}:
        return "completed remediation requires a revision-bound Phase B go"
    unwrapped = raw
    m_wrap = re.match(r"^已批准\s*[（(](.+)[）)]$", unwrapped)
    if m_wrap:
        unwrapped = clean(m_wrap.group(1))
    parts = [clean(p) for p in re.split(r"\s*(?:/|\|)\s*|\s+\+\s+", unwrapped) if clean(p)]
    if len(parts) != 4:
        return "completed remediation requires a revision-bound Phase B go (token / approver / timestamp / packet_revision)"
    token, approver, timestamp, revision = parts
    if not PHASE_B_TOKEN.search(token) or DISALLOWED_GO_PROSE.match(token):
        return "Phase B go requires an explicit Phase B go token (e.g. go:visual-fix / 开始修复 / 批准按方案改 CSS)"
    if PLACEHOLDER.match(approver) or DISALLOWED_GO_PROSE.match(approver) or approver.lower() == "未批准":
        return "Phase B go requires a concrete approver"
    if not ISO_TIMESTAMP.match(timestamp):
        return "Phase B go requires an ISO/RFC3339 approval timestamp"
    if PLACEHOLDER.match(revision):
        return "Phase B go requires a concrete packet_revision"
    if expected_packet_revision and not PLACEHOLDER.match(expected_packet_revision) and revision != expected_packet_revision:
        return f"Phase B go revision {revision!r} does not match packet_revision {expected_packet_revision!r}"
    return None


def _is_image_path(value: str) -> bool:
    return Path(value).suffix.lower() in IMAGE_SUFFIXES


def _resolve_artifact_path(
    raw_path: str,
    base_dir: Path,
    topology: str,
    root_override: str | None = None,
) -> Path:
    candidate = Path(raw_path)
    if candidate.is_absolute():
        return candidate
    in_bundle = base_dir / candidate
    if in_bundle.exists() or not (topology == "cross-repo" and root_override):
        return in_bundle
    override_dir = Path(root_override)
    if not override_dir.is_absolute():
        override_dir = (base_dir / override_dir).resolve()
    return override_dir / candidate


def _validate_on_disk_bundle(
    base_dir: Path,
    *,
    fields: dict[str, str],
    text: str,
    state_rows: list[dict[str, str]],
    assessment: str,
    analysis: str,
    remediation: str,
    final_result: str,
    artifacts: str,
    topology: str,
    source_snapshot: str,
    packet_revision: str,
) -> list[str]:
    errors: list[str] = []
    must_have_evidence = (
        analysis == "complete"
        or remediation == "done"
        or final_result == "pass"
        or (assessment == "strict_parity" and artifacts == "present")
    )
    baseline_root = section_value(text, "baseline_root") or clean(fields.get("baseline_root", ""))
    candidate_root = section_value(text, "candidate_root") or clean(fields.get("candidate_root", ""))

    if must_have_evidence:
        for row in state_rows:
            if "__malformed__" in row:
                continue
            row_id = row.get("id", "<unknown>")
            row_result = row.get("result", "").lower()
            if row_result != "pass":
                continue
            current_val = row.get("current", "")
            baseline_val = row.get("baseline", "")
            diff_val = row.get("diff/policy", "") or row.get("diff", "")

            if assessment == "strict_parity" or _is_image_path(current_val):
                cur_file = _resolve_artifact_path(current_val, base_dir, topology, candidate_root)
                if not _is_image_path(current_val) or not cur_file.is_file() or cur_file.stat().st_size == 0:
                    errors.append(f"required state {row_id} missing on-disk current image: {current_val}")
            if assessment == "strict_parity":
                base_file = _resolve_artifact_path(baseline_val, base_dir, topology, baseline_root)
                if not _is_image_path(baseline_val) or not base_file.is_file() or base_file.stat().st_size == 0:
                    errors.append(f"required state {row_id} missing on-disk baseline image: {baseline_val}")
            if _is_image_path(diff_val):
                diff_file = _resolve_artifact_path(diff_val, base_dir, topology, candidate_root)
                if not diff_file.is_file() or diff_file.stat().st_size == 0:
                    errors.append(f"required state {row_id} missing on-disk diff image: {diff_val}")

    artifact_index = section_value(text, "artifact_index") or ""
    manifest_path = base_dir / "capture-manifest.json"
    if (analysis == "complete" or remediation == "done") and "capture-manifest.json" in artifact_index and not manifest_path.is_file():
        errors.append("complete report references capture-manifest.json in artifact_index, but file is missing")
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"capture-manifest.json is invalid JSON: {exc}")
            manifest = None
        if isinstance(manifest, dict):
            if manifest.get("schema") != "visual-capture-manifest/v1":
                errors.append("capture-manifest.json must declare schema=visual-capture-manifest/v1")
            if source_snapshot and not PLACEHOLDER.match(source_snapshot) and manifest.get("source_snapshot") != source_snapshot:
                errors.append("capture-manifest.json source_snapshot does not match report source_snapshot")
            manifest_rev = clean(str(manifest.get("packet_revision", "")))
            if packet_revision and manifest_rev and manifest_rev != packet_revision:
                errors.append("capture-manifest.json packet_revision does not match report packet_revision")
            manifest_states = manifest.get("states")
            if isinstance(manifest_states, list):
                by_id = {
                    clean(str(item.get("id", ""))): item
                    for item in manifest_states
                    if isinstance(item, dict) and clean(str(item.get("id", "")))
                }
                for row in state_rows:
                    if "__malformed__" in row:
                        continue
                    rid = row.get("id", "")
                    if not rid:
                        continue
                    if rid not in by_id:
                        errors.append(f"capture-manifest.json missing required state {rid}")
                    elif (analysis == "complete" or remediation == "done") and clean(
                        str(by_id[rid].get("result", ""))
                    ).lower() != row.get("result", "").lower():
                        errors.append(f"capture-manifest.json state {rid} result disagrees with report")

    summary_path = base_dir / "visual-summary.json"
    if summary_path.is_file():
        try:
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"visual-summary.json is invalid JSON: {exc}")
            summary = None
        if isinstance(summary, dict):
            for key, expected in (
                ("source_snapshot", source_snapshot),
                ("analysis_status", analysis),
                ("remediation_status", remediation),
                ("assessment_mode", assessment),
                ("final_visual_result", final_result),
            ):
                if expected and not PLACEHOLDER.match(expected) and summary.get(key) != expected:
                    errors.append(f"visual-summary.json {key} does not match report")
            summary_rev = clean(str(summary.get("packet_revision", "")))
            if packet_revision and summary_rev and summary_rev != packet_revision:
                errors.append("visual-summary.json packet_revision does not match report packet_revision")
    return errors


def validate(text: str, base_dir: Path | None = None) -> list[str]:
    errors: list[str] = []
    fields = table_map(text)
    for field, allowed in REQUIRED_STATUS.items():
        value = clean(fields.get(field, ""))
        if value not in allowed:
            errors.append(f"{field} must be one of {sorted(allowed)}")
    for field, allowed in OPTIONAL_STATUS.items():
        if field in fields:
            value = clean(fields.get(field, ""))
            if value not in allowed:
                errors.append(f"{field} must be one of {sorted(allowed)}")

    scope = clean(fields.get("execution_scope", ""))
    source_snapshot = clean(fields.get("source_snapshot", ""))
    packet_revision = clean(fields.get("packet_revision", ""))
    assessment = clean(fields.get("assessment_mode", ""))
    analysis = clean(fields.get("analysis_status", ""))
    strategy = clean(fields.get("strategy_status", ""))
    remediation = clean(fields.get("remediation_status", ""))
    final_result = clean(fields.get("final_visual_result", ""))
    topology = clean(fields.get("parity_topology", "same-repo")) or "same-repo"

    if PLACEHOLDER.match(source_snapshot):
        errors.append("report requires a concrete source_snapshot")

    edited_files = section_value(text, "已改文件")
    has_edited_files = bool(
        edited_files
        and not PLACEHOLDER.match(edited_files)
        and not EMPTY_LIST_VALUE.match(edited_files)
        and edited_files not in {"未修改", "未改动"}
    )
    if scope == "analysis_only":
        if remediation in {"in_progress", "done"}:
            errors.append("execution_scope=analysis_only cannot have remediation_status in_progress or done")
        if has_edited_files:
            errors.append("execution_scope=analysis_only cannot record modified files")
    elif remediation in {"not_started", "awaiting_go", "skipped"} and has_edited_files:
        errors.append(f"remediation_status={remediation} cannot record modified files before Phase B go")

    if remediation in {"in_progress", "done"}:
        if scope != "analysis_and_remediation":
            errors.append("Phase B remediation requires execution_scope=analysis_and_remediation")
        go_error = _parse_phase_b_go(section_value(text, "Phase B go"), packet_revision)
        if go_error:
            errors.append(go_error)

    strategy_confirmation = section_value(text, "批准人 / 时间 / packet_revision")
    if packet_revision and strategy_confirmation and not PLACEHOLDER.match(strategy_confirmation):
        strat_parts = [clean(p) for p in re.split(r"\s*(?:/|\|)\s*|\s+\+\s+", strategy_confirmation) if clean(p)]
        if len(strat_parts) >= 3 and strat_parts[-1] != packet_revision:
            errors.append("strategy confirmation packet_revision does not match report packet_revision")

    baseline = section_value(text, "baseline_source / substitute_standard")
    if assessment == "strict_parity" and (baseline is None or PLACEHOLDER.match(baseline)):
        errors.append("strict_parity requires a traceable baseline_source")
    if assessment == "consistency_review" and (baseline is None or PLACEHOLDER.match(baseline)):
        errors.append("consistency_review requires an approved substitute standard")

    if topology == "cross-repo":
        for label in ("baseline_root", "candidate_root", "forbid_baseline_mutation"):
            value = section_value(text, label)
            if value is None or PLACEHOLDER.match(value):
                # also allow status-table fields
                value = clean(fields.get(label, ""))
            if not value or PLACEHOLDER.match(value):
                errors.append(f"cross-repo requires concrete {label}")
            elif label == "forbid_baseline_mutation" and value.lower() not in {"yes", "true"}:
                errors.append("cross-repo forbid_baseline_mutation must be yes")

    artifacts = section_value(text, "baseline_artifacts_status")
    if artifacts is None:
        artifacts = clean(fields.get("baseline_artifacts_status", ""))
    if assessment == "strict_parity":
        if artifacts not in {"present", "missing", "unverified"}:
            errors.append(
                "strict_parity requires baseline_artifacts_status: present|missing|unverified"
            )
        elif (analysis == "complete" or remediation == "done" or final_result == "pass") and artifacts != "present":
            errors.append(
                "complete strict_parity requires baseline_artifacts_status=present"
            )
        elif artifacts == "missing" and analysis not in {"blocked", "partial"}:
            errors.append(
                "baseline_artifacts_status=missing requires analysis_status blocked|partial"
            )

    for field in [
        "adapter / browser",
        "viewport / device_scale_factor",
        "locale / timezone / theme",
        "font_ready_condition",
        "animation_policy",
        "data_fixture / dynamic_masks",
    ]:
        if PLACEHOLDER.match(clean(fields.get(field, ""))):
            errors.append(f"capture context missing {field}")

    residual_risks = section_value(text, "residual_risks") or ""
    has_residual_record = bool(
        residual_risks and not PLACEHOLDER.match(residual_risks) and not EMPTY_LIST_VALUE.match(residual_risks)
    )
    claiming_pass = analysis == "complete" or remediation == "done" or final_result == "pass"

    parsed_states = parse_required_state_rows(text)
    valid_state_rows = [row for row in parsed_states if "__malformed__" not in row]
    if any("__malformed__" in row for row in parsed_states):
        errors.append("required state evidence contains malformed table row(s)")
    if len(valid_state_rows) < 5:
        errors.append("required state evidence must contain at least five result rows")
    else:
        seen_ids: set[str] = set()
        pass_count = 0
        for idx, row in enumerate(valid_state_rows, start=1):
            row_id = row.get("id", "")
            route = row.get("route", "")
            state_name = row.get("state", "")
            row_result = row.get("result", "").lower()
            if PLACEHOLDER.match(row_id) or PLACEHOLDER.match(route) or PLACEHOLDER.match(state_name):
                errors.append(f"required state row {idx} requires concrete id, route, and state")
            elif row_id in seen_ids:
                errors.append(f"duplicate required state id: {row_id}")
            else:
                seen_ids.add(row_id)

            if row_result not in {"pass", "fail", "pending", "skip"}:
                errors.append(f"required state {row_id or idx} has invalid result {row_result!r}")
                continue

            if row_result == "pass":
                pass_count += 1

            if claiming_pass:
                baseline_cell = row.get("baseline", "")
                current_cell = row.get("current", "")
                diff_cell = row.get("diff/policy", "") or row.get("diff", "")
                notes_cell = row.get("notes", "")
                if row_result in {"fail", "pending"}:
                    errors.append(f"complete/pass report cannot have required state {row_id}={row_result}")
                elif row_result == "skip":
                    approval_evidence = f"{diff_cell} {notes_cell}"
                    if not (APPROVED_SKIP_NOTE.search(approval_evidence) and has_residual_record):
                        errors.append(
                            f"skipped required state {row_id} requires explicit approval in diff/policy and residual_risks"
                        )
                else:
                    if PLACEHOLDER.match(current_cell) or current_cell.lower() in {"pending", "skip", "fail"}:
                        errors.append(f"required state {row_id} missing current evidence")
                    elif assessment == "strict_parity" and not _is_image_path(current_cell):
                        errors.append(f"strict_parity state {row_id} current must be an image path")
                    elif assessment == "consistency_review" and not (
                        _is_image_path(current_cell) or SUBSTITUTE_EVIDENCE_PREFIX.match(current_cell)
                    ):
                        errors.append(
                            f"consistency_review state {row_id} current must be an image path or approved inspection record"
                        )
                    if PLACEHOLDER.match(diff_cell) or diff_cell.lower() in {"pending", "skip", "fail"}:
                        errors.append(f"required state {row_id} missing diff/policy evidence")
                    if assessment == "strict_parity":
                        if PLACEHOLDER.match(baseline_cell) or baseline_cell.lower() in {"pending", "skip", "fail"}:
                            errors.append(f"strict_parity state {row_id} missing baseline evidence")
                        elif not _is_image_path(baseline_cell):
                            errors.append(f"strict_parity state {row_id} baseline must be an image path")
        if claiming_pass and pass_count == 0:
            errors.append("complete/pass report requires at least one passing required state")

    checks = checklist(text)
    for check in REQUIRED_CHECKS:
        entry = checks.get(check)
        if entry is None:
            errors.append(f"missing verification row {check}")
            continue
        result, note = entry
        if result not in {"pass", "fail", "pending", "skip"}:
            errors.append(f"verification row {check} must be pass|fail|pending|skip")
            continue
        if analysis == "complete" or remediation == "done":
            if check in REQUIRED_EVIDENCE_CHECKS and result != "pass":
                errors.append(f"complete report requires {check}=pass")
            elif check in REQUIRED_PRIMARY_CHECKS and result != "pass":
                if not (result == "skip" and APPROVED_SKIP_NOTE.search(note)):
                    errors.append(f"complete report requires {check}=pass")

    for sec_id, (sec_result, _) in checks.items():
        if not sec_id.startswith("S"):
            continue
        if (analysis == "complete" or remediation == "done") and sec_result == "pending":
            errors.append(f"complete report cannot leave secondary check {sec_id}=pending")
        elif (analysis == "complete" or remediation == "done") and sec_result == "fail" and not has_residual_record:
            errors.append(f"secondary failure {sec_id}=fail must be recorded in residual_risks")

    if analysis == "complete":
        if strategy == "needs_choice":
            errors.append("complete report cannot have strategy_status=needs_choice")
        if remediation == "done" and final_result != "pass":
            errors.append("remediation_status=done requires final_visual_result=pass")
        if final_result != "pass":
            errors.append("complete report requires final_visual_result=pass")
        blocking_val = section_value(text, "blocking_decisions")
        if blocking_val and not EMPTY_LIST_VALUE.match(blocking_val):
            errors.append("complete report cannot have unresolved blocking_decisions")
    elif remediation == "done" and final_result != "pass":
        errors.append("remediation_status=done requires final_visual_result=pass")

    for label in [
        "blocking_decisions",
        "change_candidates",
        "validation_scope",
        "residual_risks",
        "artifact_index",
        "next_action",
    ]:
        value = section_value(text, label)
        if value is None or PLACEHOLDER.match(value):
            errors.append(f"output index missing {label}")

    if base_dir is not None:
        errors.extend(
            _validate_on_disk_bundle(
                base_dir,
                fields=fields,
                text=text,
                state_rows=valid_state_rows,
                assessment=assessment,
                analysis=analysis,
                remediation=remediation,
                final_result=final_result,
                artifacts=artifacts,
                topology=topology,
                source_snapshot=source_snapshot,
                packet_revision=packet_revision,
            )
        )
    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: validate_visual_report.py <report.md>", file=sys.stderr)
        return 4
    path = Path(argv[1]).resolve()
    if not path.is_file():
        print(f"ERROR: report not found: {path}", file=sys.stderr)
        return 4
    errors = validate(path.read_text(encoding="utf-8"), base_dir=path.parent)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 3
    print("PASS: visual parity report contract valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
