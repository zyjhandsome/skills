from __future__ import annotations

import importlib.util
import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_upgrade_summary", ROOT / "scripts" / "validate_upgrade_summary.py"
)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ValidateUpgradeSummaryTests(unittest.TestCase):
    def setUp(self) -> None:
        raw = (ROOT / "fixtures" / "upgrade-summary.json").read_bytes()
        self.data = json.loads(raw)
        self.raw_size = len(raw)

    def test_valid_summary(self) -> None:
        self.assertEqual([], MODULE.validate(self.data, self.raw_size))

    def test_rejects_skill_dependency_field(self) -> None:
        self.data["required_skill"] = "other-skill"
        self.assertTrue(any("another Skill" in e for e in MODULE.validate(self.data, self.raw_size)))

    def test_rejects_context_bloat(self) -> None:
        self.assertTrue(any("exceeds" in e for e in MODULE.validate(self.data, MODULE.MAX_BYTES + 1)))

    def test_host_port_summary_ok(self) -> None:
        raw = (ROOT / "fixtures" / "upgrade-summary-host-port.json").read_bytes()
        data = json.loads(raw)
        self.assertEqual([], MODULE.validate(data, len(raw)))
        self.assertEqual(data["recommended_path"], "host-port-direct")
        self.assertEqual(data["axes"]["topology"], "host-port")

    def test_rejects_retired_paths_and_axes(self) -> None:
        for path in ("compat-big-bang", "microfrontend-coexist", "deferred-inventory-only"):
            with self.subTest(path):
                data = {**self.data, "recommended_path": path}
                errors = MODULE.validate(data, self.raw_size)
                self.assertTrue(any(path in e and "not supported" in e for e in errors))
        for axis, value in (("runtime", "compat"), ("topology", "coexist"), ("build", None)):
            with self.subTest(axis):
                data = {**self.data, "axes": {**self.data["axes"], axis: value}}
                errors = MODULE.validate(data, self.raw_size)
                self.assertTrue(any(f"axes.{axis}" in e for e in errors))

    def test_rejects_planning_a_migration_build_recipe(self) -> None:
        text = json.dumps(self.data).replace("manual-vue3-runtime", "vue-compat")
        errors = MODULE.validate(json.loads(text), self.raw_size)
        self.assertEqual(1, len(errors), errors)
        self.assertIn("moves directly to Vue 3: vue-compat", errors[0])

    def test_complete_requires_named_recipes(self) -> None:
        self.data["named_recipes"] = []
        self.data["named_validations"] = ["vite build"]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("named_recipes" in e for e in errors))

    def test_needs_choice_rejects_analysis_complete(self) -> None:
        self.data["analysis_status"] = "partial"
        self.data["decision_status"] = "needs_choice"
        self.data["batch_implementation_gate"] = "frozen"
        self.data["next_action"] = "analysis_complete"
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("needs_choice" in e for e in errors))

    def test_rejects_fewer_than_five_required_states(self) -> None:
        # Downstream visual gates hard-count >=5 required-state evidence rows.
        self.data["ui_visual_risk"]["required_states"] = [
            "search-default", "table-empty", "table-data", "cell-popper",
        ]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("5..20" in e for e in errors))

    def test_ready_requires_lockfile_present(self) -> None:
        self.data["lockfile_status"] = "absent"
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("lockfile_status" in e for e in errors))

    def test_complete_requires_recipe_constraints(self) -> None:
        del self.data["recipe_constraints"]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("requires recipe_constraints" in e for e in errors))

    def test_recipe_constraints_must_cover_every_named_recipe(self) -> None:
        self.data["recipe_constraints"] = self.data["recipe_constraints"][:2]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("must cover each named_recipes id" in e for e in errors))

    def test_recipe_constraints_reject_unknown_after_target(self) -> None:
        self.data["recipe_constraints"][0]["after"] = ["after-lunch"]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("after-lunch" in e for e in errors))

    def test_recipe_constraints_reject_self_reference(self) -> None:
        self.data["recipe_constraints"][0]["after"] = ["webpack-to-vite"]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("must not reference itself" in e for e in errors))

    def test_recipe_constraints_reject_cycle(self) -> None:
        self.data["recipe_constraints"] = [
            {"id": "webpack-to-vite", "after": ["manual-router4"], "atomic": "yes"},
            {"id": "manual-vue3-runtime", "after": ["first-install"], "atomic": "yes"},
            {"id": "gogocode-element", "after": ["webpack-to-vite"], "atomic": "no"},
            {"id": "manual-router4", "after": ["gogocode-element"], "atomic": "yes"},
        ]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("must not form a cycle" in e for e in errors))

    def test_recipe_constraints_reject_bad_atomic(self) -> None:
        self.data["recipe_constraints"][0]["atomic"] = "maybe"
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("atomic must be yes or no" in e for e in errors))

    def test_recipe_constraints_accept_console_baseline_anchor(self) -> None:
        self.data["recipe_constraints"][0]["after"] = ["node-lane", "console-baseline"]
        self.assertEqual([], MODULE.validate(self.data, self.raw_size))

    def test_overlaps_with_must_reference_a_named_recipe(self) -> None:
        self.data["recipe_constraints"][0]["overlaps_with"] = ["gogocode-vue"]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("overlaps_with must reference" in e for e in errors))

    def test_overlaps_with_must_be_mutual(self) -> None:
        # A one-sided declaration is the unowned codemod intersection itself.
        self.data["recipe_constraints"][0]["overlaps_with"] = ["gogocode-element"]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("must be mutual" in e for e in errors))

    def test_overlaps_with_accepts_mutual_declaration(self) -> None:
        self.data["recipe_constraints"][0]["overlaps_with"] = ["gogocode-element"]
        self.data["recipe_constraints"][2]["overlaps_with"] = ["webpack-to-vite"]
        self.assertEqual([], MODULE.validate(self.data, self.raw_size))

    def test_overlaps_with_rejects_self_reference(self) -> None:
        self.data["recipe_constraints"][0]["overlaps_with"] = ["webpack-to-vite"]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("overlaps_with must not reference itself" in e for e in errors))

    def test_complete_requires_runtime_lanes(self) -> None:
        del self.data["runtime_lanes"]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("requires runtime_lanes" in e for e in errors))

    def test_each_runtime_lane_needs_a_tagged_validation(self) -> None:
        self.data["runtime_lanes"] = ["dev", "build", "ssr"]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("lane:<name>" in e and "ssr" in e for e in errors))

    def test_rejects_unknown_runtime_lane(self) -> None:
        self.data["runtime_lanes"] = ["staging"]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("runtime_lanes must be one of" in e for e in errors))

    def test_complete_requires_console_baseline_validation(self) -> None:
        self.data["named_validations"] = [
            item for item in self.data["named_validations"] if "console-baseline" not in item
        ]
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("console-baseline" in e for e in errors))

    def test_ui_behavior_contract_requires_three_assertions(self) -> None:
        self.data["ui_behavior_contract"] = {"required_assertions": ["a", "b"]}
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("required_assertions must contain 3..20" in e for e in errors))

    def test_ui_behavior_contract_accepts_concrete_assertions(self) -> None:
        self.data["ui_behavior_contract"] = {
            "required_assertions": [
                "drawer-open-mounts-child",
                "dialog-visible-write-back",
                "pagination-page-change",
            ]
        }
        self.assertEqual([], MODULE.validate(self.data, self.raw_size))

    def test_fixture_summaries_carry_the_assertions_of_their_report(self) -> None:
        for name in ("upgrade-summary.json", "upgrade-summary-host-port.json"):
            with self.subTest(name):
                data = json.loads((ROOT / "fixtures" / name).read_text(encoding="utf-8"))
                report = (ROOT / data["report_path"]).read_text(encoding="utf-8")
                match = re.search(r"(?m)^- required_behavior_assertions: (.+)$", report)
                assert match
                self.assertEqual(
                    data["ui_behavior_contract"]["required_assertions"],
                    match.group(1).split(", "),
                )

    def test_residual_audit_summary_fixture_is_valid(self) -> None:
        raw = (ROOT / "fixtures" / "residual-audit" / "upgrade-summary.json").read_bytes()
        data = json.loads(raw)
        self.assertEqual([], MODULE.validate(data, len(raw)))
        self.assertEqual(data["entry_mode"], "residual-audit")
        self.assertEqual(data["recommended_path"], "residual-audit")

    def test_residual_audit_path_requires_residual_entry_mode(self) -> None:
        self.data["recommended_path"] = "residual-audit"
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("entry_mode=residual-audit" in e for e in errors))

    def test_residual_entry_mode_requires_residual_path(self) -> None:
        self.data["entry_mode"] = "residual-audit"
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("requires recommended_path" in e for e in errors))

    def test_rejects_unknown_entry_mode(self) -> None:
        self.data["entry_mode"] = "cleanup"
        errors = MODULE.validate(self.data, self.raw_size)
        self.assertTrue(any("entry_mode must be one of" in e for e in errors))

    def test_residual_audit_naming_recipes_still_needs_lanes_and_baseline(self) -> None:
        # Exemption is keyed to proposed mutations, not to the path label: a
        # cleanup that names recipes must still say how it is verified.
        raw = (ROOT / "fixtures" / "residual-audit" / "upgrade-summary.json").read_bytes()
        data = json.loads(raw)
        del data["runtime_lanes"]
        data["named_validations"] = [
            item for item in data["named_validations"] if "console-baseline" not in item
        ]
        errors = MODULE.validate(data, len(raw))
        self.assertTrue(any("requires runtime_lanes" in e for e in errors))
        self.assertTrue(any("console-baseline" in e for e in errors))

    def test_recipe_constraints_optional_while_partial(self) -> None:
        raw = (ROOT / "templates" / "upgrade-summary.json").read_bytes()
        data = json.loads(raw)
        del data["recipe_constraints"]
        errors = MODULE.validate(data, len(raw))
        self.assertFalse(any("recipe_constraints" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
