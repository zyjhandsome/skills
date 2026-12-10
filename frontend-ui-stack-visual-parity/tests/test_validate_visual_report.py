from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_visual_report", ROOT / "scripts" / "validate_visual_report.py"
)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ValidateVisualReportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.valid = (ROOT / "fixtures" / "valid-report.md").read_text(encoding="utf-8")

    def test_valid_independent_report(self) -> None:
        self.assertEqual([], MODULE.validate(self.valid))

    def test_rejects_strict_parity_without_baseline(self) -> None:
        text = self.valid.replace("git:before-upgrade/screenshots", "TBD")
        self.assertIn("strict_parity requires a traceable baseline_source", MODULE.validate(text))

    def test_rejects_completed_remediation_without_go(self) -> None:
        text = self.valid.replace(
            "Phase B go：go:visual-fix / user / 2026-08-04T10:00:00+08:00 / r2",
            "Phase B go：未批准",
        )
        self.assertTrue(any("Phase B go" in error for error in MODULE.validate(text)))

    def test_rejects_placeholder_source_snapshot(self) -> None:
        text = self.valid.replace(
            "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef", "TBD"
        )
        self.assertTrue(any("source_snapshot" in error for error in MODULE.validate(text)))

    def test_cross_repo_fixture_ok(self) -> None:
        text = (ROOT / "fixtures" / "valid-report-cross-repo.md").read_text(encoding="utf-8")
        self.assertEqual([], MODULE.validate(text))

    def test_cross_repo_requires_roots(self) -> None:
        text = (ROOT / "fixtures" / "valid-report-cross-repo.md").read_text(encoding="utf-8")
        text = text.replace("- baseline_root：`/repo/vue2-source`\n", "")
        errors = MODULE.validate(text)
        self.assertTrue(any("baseline_root" in e for e in errors), errors)

    def test_rejects_failed_required_row(self) -> None:
        text = self.valid.replace("| P4 | pass |", "| P4 | fail |")
        self.assertIn("complete report requires P4=pass", MODULE.validate(text))

    def test_rejects_failed_required_state_evidence_row(self) -> None:
        text = self.valid.replace(
            "| table-data | /users | data | b/4.png | c/4.png | d/4.png | pass |",
            "| table-data | /users | data | b/4.png | c/4.png | d/4.png | fail |",
        )
        errors = MODULE.validate(text)
        self.assertTrue(any("table-data=fail" in e for e in errors), errors)

    def test_required_state_skip_requires_explicit_approval_and_residual_risk(self) -> None:
        unapproved = self.valid.replace(
            "| cell-popper | /users | select open | b/5.png | c/5.png | d/5.png | pass |",
            "| cell-popper | /users | select open | skip | skip | skip | skip |",
        )
        self.assertTrue(any("cell-popper" in e for e in MODULE.validate(unapproved)))

        approved = self.valid.replace(
            "| cell-popper | /users | select open | b/5.png | c/5.png | d/5.png | pass |",
            "| cell-popper | /users | select open | n/a | n/a | approved by user: coverage-gap | skip |",
        ).replace(
            "- residual_risks：[]",
            "- residual_risks：[cell-popper skipped with user approval]",
        )
        self.assertEqual([], MODULE.validate(approved))

    def test_rejects_plain_text_or_mismatched_phase_b_go(self) -> None:
        plain = self.valid.replace(
            "Phase B go：go:visual-fix / user / 2026-08-04T10:00:00+08:00 / r2",
            "Phase B go：看起来没问题，继续",
        )
        self.assertTrue(any("Phase B go" in e for e in MODULE.validate(plain)))

        with_rev = self.valid.replace(
            "| source_snapshot |",
            "| packet_revision | r3 |\n| source_snapshot |",
        )
        self.assertTrue(any("packet_revision" in e for e in MODULE.validate(with_rev)))
        matched_rev = with_rev.replace("/ r2", "/ r3")
        self.assertEqual([], MODULE.validate(matched_rev))

    def test_rejects_analysis_only_with_completed_remediation(self) -> None:
        contradictory = self.valid.replace(
            "| execution_scope | analysis_and_remediation |",
            "| execution_scope | analysis_only |",
        )
        errors = MODULE.validate(contradictory)
        self.assertTrue(any("analysis_only" in e for e in errors), errors)

    def test_cli_checks_on_disk_pngs_and_manifest_binding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp)
            report = bundle / "ui-stack-visual-parity-report.md"
            report.write_text(self.valid, encoding="utf-8")
            # Missing PNGs and missing capture-manifest.json must fail CLI check.
            self.assertEqual(3, MODULE.main(["validate_visual_report.py", str(report)]))

            # Populate minimal non-empty PNG files for b/, c/, d/ 1..5.
            png_1x1 = (
                b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
                b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf"
                b"\xc0\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82"
            )
            for folder in ("b", "c", "d"):
                (bundle / folder).mkdir(parents=True, exist_ok=True)
                for idx in range(1, 6):
                    (bundle / folder / f"{idx}.png").write_bytes(png_1x1)

            state_ids = ["search-default", "search-wrap", "table-empty", "table-data", "cell-popper"]
            snapshot = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
            bad_manifest = {
                "schema": "visual-capture-manifest/v1",
                "producer": "frontend-ui-stack-visual-parity",
                "source_snapshot": "f" * 64,
                "states": [{"id": sid, "result": "pass"} for sid in state_ids],
            }
            (bundle / "capture-manifest.json").write_text(json.dumps(bad_manifest), encoding="utf-8")
            self.assertEqual(3, MODULE.main(["validate_visual_report.py", str(report)]))

            good_manifest = {**bad_manifest, "source_snapshot": snapshot}
            (bundle / "capture-manifest.json").write_text(json.dumps(good_manifest), encoding="utf-8")
            summary = json.loads((ROOT / "fixtures" / "valid-summary.json").read_text(encoding="utf-8"))
            (bundle / "visual-summary.json").write_text(json.dumps(summary), encoding="utf-8")
            self.assertEqual(0, MODULE.main(["validate_visual_report.py", str(report)]))


if __name__ == "__main__":
    unittest.main()
