from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def _guidance_files() -> list[Path]:
    """Everything an agent reads as instructions (not fixtures, not code)."""
    files = [ROOT / "SKILL.md", ROOT / "agents" / "openai.yaml"]
    for folder in ("references", "templates"):
        files.extend(path for path in sorted((ROOT / folder).iterdir()) if path.is_file())
    return files


class SkillStructureTests(unittest.TestCase):
    def test_skill_frontmatter_and_size(self) -> None:
        content = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(content.startswith("---\n"))
        self.assertIn("name: vue2-to-vue3-upgrade-impact-analysis", content)
        self.assertIn("Analyze, never implement", content)
        self.assertLess(len(content.splitlines()), 200)
        self.assertNotIn("delivery-", content.lower())
        self.assertNotIn("frontend-ui-stack-visual-parity", content)
        self.assertNotIn("upgrade-evidence/v1", content)
        self.assertIn("upgrade-summary.json", content)
        self.assertIn("when every other Skill folder is absent", content)
        self.assertIn("Name, never run, migration recipes", content)
        self.assertIn("Composition API", content)
        self.assertIn(".vue2-to-vue3-upgrade-analysis", content)
        self.assertIn("Minimum load (every run)", content)
        self.assertIn("python -m unittest discover -s tests", content)

    def test_runtime_resources_have_no_sibling_contract_dependency(self) -> None:
        files = [ROOT / "SKILL.md", ROOT / "agents" / "openai.yaml"]
        for folder in ["references", "templates", "scripts"]:
            files.extend(
                path
                for path in (ROOT / folder).rglob("*")
                if path.is_file() and path.suffix in {".md", ".yaml", ".json", ".py"}
            )
        forbidden = [
            "delivery-frame-spec",
            "delivery-execute-verify",
            "upgrade-evidence/v1",
            "frontend-ui-stack-visual-parity",
            "openspec/changes",
        ]
        for path in files:
            text = path.read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, text, f"{path.relative_to(ROOT)} couples to {token}")

    def test_referenced_markdown_files_exist(self) -> None:
        content = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        refs = set(re.findall(r"`references/([^`]+\.md)`", content))
        templates = set(re.findall(r"`templates/([^`]+\.md)`", content))
        self.assertTrue(refs)
        self.assertTrue(templates)
        for relative in refs:
            self.assertTrue((ROOT / "references" / relative).is_file(), relative)
        for relative in templates:
            self.assertTrue((ROOT / "templates" / relative).is_file(), relative)

    def test_required_reference_topics_present(self) -> None:
        required = {
            "environment-preflight.md",
            "dual-entry-and-batching.md",
            "migration-path-ladder.md",
            "subsystem-inventory.md",
            "impact-and-validation.md",
            "official-docs-index.md",
            "named-migration-recipes.md",
            "common-upgrade-patterns.md",
            "implementation-sequencing-constraints.md",
            "user-decision-catalog.md",
            "report-contract.md",
            "decision-record-schema.md",
        }
        for name in required:
            text = (ROOT / "references" / name).read_text(encoding="utf-8")
            self.assertGreater(len(text), 200, name)

    def test_official_docs_index_canonical_urls(self) -> None:
        text = (ROOT / "references" / "official-docs-index.md").read_text(
            encoding="utf-8"
        )
        for token in (
            "https://v3-migration.vuejs.org/",
            "https://v3-migration.vuejs.org/breaking-changes/",
            "https://router.vuejs.org/guide/migration/",
            "https://test-utils.vuejs.org/migration/",
            "do not invent",
            "vue_filter_register",
            "listeners_removed",
            "2023-12-31",
            "closed by interaction, not by warnings",
            "https://vite.dev/guide/",
            "v4-to-v5",
        ):
            self.assertIn(token, text)

    def test_recipes_named_not_executed(self) -> None:
        recipes = (ROOT / "references" / "named-migration-recipes.md").read_text(
            encoding="utf-8"
        )
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("| `manual-vue3-runtime` |", recipes)
        self.assertIn("gogocode", recipes)
        self.assertIn("vue-upgrade-tool", recipes)
        self.assertIn("manual-cli5-webpack5", recipes)
        self.assertIn("never runs", recipes.lower() + skill.lower())
        self.assertIn("Name, never run", skill)
        self.assertIn("Typical globs", recipes)
        self.assertIn("Implementation-stage command shape", recipes)

    def test_report_contract_enums(self) -> None:
        text = (ROOT / "references" / "report-contract.md").read_text(encoding="utf-8")
        for token in (
            "analysis_status",
            "decision_status",
            "batch_implementation_gate",
            "implementation_readiness",
            "required_for_path",
            "runtime_axis:",
            "vue2-to-vue3-upgrade-report.md",
            "决策清单",
            "Composition API 全仓重写：另立项，本次不评估工作量",
            "upgrade-summary.json",
            "`默认采用`",
            "`用户决定`",
            "人工补搜检查",
            "lockfile",
            "lockfile_status",
            "Vue.prototype",
            "globalProperties",
            ".vue2-to-vue3-upgrade-analysis",
            "无 lockfile",
            "禁止单独",
            "默认子系统全集",
            "推荐路径 id",
            "evidence_as_of",
            "named_recipes",
            "失败证明什么",
        ):
            self.assertIn(token, text)

    def test_only_the_direct_upgrade_is_offered(self) -> None:
        retired = (
            "compat-big-bang",
            "microfrontend-coexist",
            "deferred-inventory-only",
            "default_path_deviation",
            "after-runtime",
            "runtime_axis: compat",
        )
        for path in _guidance_files():
            text = path.read_text(encoding="utf-8")
            for token in retired:
                self.assertNotIn(token, text, f"{path.relative_to(ROOT)}: {token}")
        # Mentions that remain must be about leftovers or say it is not used.
        allowed = re.compile(r"no `@vue/compat`|not a recipe|rejects|不得|拒绝|不使用|residual|leftover|残留|compat_shims")
        for path in _guidance_files():
            lines = path.read_text(encoding="utf-8").splitlines()
            for index, line in enumerate(lines):
                if re.search(r"@vue/compat|vue-compat|compatConfig", line):
                    context = " ".join(lines[max(0, index - 1) : index + 2])
                    self.assertRegex(context, allowed, f"{path.relative_to(ROOT)}:{index + 1}")

        skill = _read("SKILL.md")
        ladder = _read("references", "migration-path-ladder.md")
        for text in (skill, ladder):
            self.assertIn("`direct-vue3`", text)
            self.assertIn("`host-port-direct`", text)
        self.assertIn("No warning layer", ladder)
        self.assertIn("No working halfway state", ladder)

    def test_user_never_has_to_reply_with_a_token(self) -> None:
        # Menus of verbatim reply strings were the main cost of the old flow.
        for path in _guidance_files():
            text = path.read_text(encoding="utf-8")
            found = re.findall(r"\b(?:confirm|proceed):[a-z<*]", text)
            self.assertEqual(found, [], str(path.relative_to(ROOT)))
            for token in ("人工答复", "确认队列", "human-confirmation-gates", "next-action-choice-menus"):
                self.assertNotIn(token, text, str(path.relative_to(ROOT)))

    def test_questions_are_capped_at_three_and_triggered(self) -> None:
        catalog = _read("references", "user-decision-catalog.md")
        section = catalog[
            catalog.index("## 只问这三件事") : catalog.index("## 怎么问")
        ]
        rows = re.findall(r"(?m)^\| (\d+) \| .+? \| .+? \| .+? \| (`[^`]+`) \|$", section)
        self.assertEqual(
            rows,
            [
                ("1", "`setting:project`"),
                ("2", "`package:<包名>`"),
                ("3", "`behavior:<slug>`"),
            ],
        )
        skill = _read("SKILL.md")
        block = skill[skill.index("## Questions: at most these three") : skill.index("## Workflow")]
        self.assertEqual(len(re.findall(r"(?m)^\d\. ", block)), 3)
        self.assertIn("in **one** message", block)
        self.assertIn("合并成一条消息", catalog)

    def test_every_default_is_listed_and_the_path_is_not_a_question(self) -> None:
        catalog = _read("references", "user-decision-catalog.md")
        defaults = catalog[catalog.index("## 直接采用的默认值") : catalog.index("## 状态")]
        for token in (
            "path:<id>",
            "setting:output-dir",
            "setting:package-manager",
            "setting:browsers",
            "setting:node",
            "setting:target-versions",
            "router_major: 4",
            "store_target: vuex4",
            "i18n_mode: legacy",
            "test_runner: keep",
            "upgrade-before-vue",
        ):
            self.assertIn(token, defaults, token)
        self.assertIn("默认值不是用户同意", catalog)
        self.assertIn("not a question", _read("SKILL.md"))

    def test_a_to_b_output_defaults_to_the_target_repo(self) -> None:
        self.assertIn("for A→B the root is B", _read("SKILL.md"))
        self.assertIn(
            "指目标仓 B（`implementation_target`）", _read("references", "report-contract.md")
        )
        self.assertIn(
            "A→B 时放在 B 的根目录", _read("references", "user-decision-catalog.md")
        )

    def test_finished_report_is_not_consent_to_implement(self) -> None:
        self.assertIn(
            "A finished report is not consent to change code", _read("SKILL.md")
        )
        catalog = _read("references", "user-decision-catalog.md")
        self.assertIn("报告完成不等于同意改代码", catalog)
        self.assertIn("handoff only", catalog)
        self.assertIn("not_assessed", catalog)

    def test_blockers_dedupe_documented(self) -> None:
        text = (ROOT / "references" / "subsystem-inventory.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("dedupe", text.lower())
        self.assertIn("queue_eligible=no", text)
        self.assertIn("`package:<name>`", text)

    def test_same_repo_host_is_host_port(self) -> None:
        text = (ROOT / "references" / "dual-entry-and-batching.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("not automatically in-place", text)
        self.assertIn("implementation_target", text)

    def test_agents_yaml_exists(self) -> None:
        text = (ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")
        self.assertIn("vue2-to-vue3-upgrade-impact-analysis", text)

    def test_decision_packet_template_matches_visual_and_manual_contract(self) -> None:
        text = (ROOT / "templates" / "decision-packet.md").read_text(encoding="utf-8")
        visual = text.index("### ui_visual_risk")
        section_five = text.index("## 5. 分层影响分析")
        section_six = text.index("## 6. 风险分级")
        self.assertLess(section_five, visual)
        self.assertLess(visual, section_six)

        checklist = text[text.index("### 人工补搜检查") :]
        prototype_lines = [line for line in checklist.splitlines() if "Vue.prototype" in line]
        target_lines = [
            line
            for line in checklist.splitlines()
            if "globalProperties" in line or "provide/inject" in line
        ]
        self.assertEqual(len(prototype_lines), 1)
        self.assertEqual(len(target_lines), 1)
        self.assertNotEqual(prototype_lines[0], target_lines[0])

    def test_residual_audit_is_a_writable_shape_not_just_a_permitted_word(self) -> None:
        # SKILL.md allows `entry_mode: residual-audit`; the contract, the
        # template and a golden fixture have to make it actually writable.
        contract = (ROOT / "references" / "report-contract.md").read_text(
            encoding="utf-8"
        )
        for token in (
            "entry_mode",
            "residual-audit",
            "residual_findings",
            "required_cleanup_assertions",
            "compat_shims_present",
            "runtime_lane_residues",
        ):
            self.assertIn(token, contract, token)

        template = (ROOT / "templates" / "decision-packet.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("### residual_findings", template)
        self.assertIn("| entry_mode |", template)

        fixture = ROOT / "fixtures" / "residual-audit"
        for name in (
            "vue2-to-vue3-upgrade-report.md",
            "upgrade-summary.json",
            "inventory.json",
        ):
            self.assertTrue((fixture / name).is_file(), name)

    def test_residual_audit_runs_only_when_the_user_asks(self) -> None:
        for parts in (
            ("SKILL.md",),
            ("references", "dual-entry-and-batching.md"),
            ("references", "migration-path-ladder.md"),
        ):
            text = _read(*parts)
            self.assertIn("residual-audit", text, parts)
            self.assertRegex(text, r"only\s+when\s+the\s+user\s+asks", parts)
        self.assertIn("只在用户主动要求时才写", _read("references", "report-contract.md"))

    def test_decision_record_says_who_decided(self) -> None:
        for text in (
            _read("references", "decision-record-schema.md"),
            _read("templates", "decision-record.md"),
        ):
            for token in ("决策状态", "决策来源", "用户原话", "待指定"):
                self.assertIn(token, text, token)

    def test_packet_template_uses_the_decision_list(self) -> None:
        template = _read("templates", "decision-packet.md")
        self.assertIn("## 7. 决策清单", template)
        self.assertIn("| 决策项 | 类型 | 状态 | 来源 | 决定 | 依据 |", template)
        self.assertIn("ui_cutover_staging: with-runtime", template)

    def test_node_version_is_computed_not_pinned(self) -> None:
        sources = (
            ROOT / "references" / "user-decision-catalog.md",
            ROOT / "references" / "environment-preflight.md",
            ROOT.parent / "docs" / "vue2-to-vue3-upgrade-impact-analysis-playbook.md",
        )
        for path in sources:
            if not path.is_file():
                # The installed copy ships without the repository docs folder.
                continue
            text = path.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"selected_node_version[:：]\s*`?v?\d", str(path))
            self.assertIn("evidence_as_of", text, str(path))

    def test_vue2_only_runtime_libraries_move_in_the_cutover(self) -> None:
        # Without a migration build, Vuex 3 or vue-i18n 8 keeps the app from booting.
        text = _read("references", "subsystem-inventory.md")
        defaults = text[text.index("## Default `required_for_path`") :]
        row = next(line for line in defaults.splitlines() if line.startswith("| `store`"))
        for token in ("i18n-plugins", "composition-existing", "`yes` when", "Vuex 3"):
            self.assertIn(token, row, token)
        for name in ("valid-report.md", "valid-report-complete.md"):
            self.assertRegex(
                _read("fixtures", name), r"\| `store` \| in_scope \| \w+ \| needs-major \| yes \|"
            )

    def test_old_toolchain_has_a_node_fallback(self) -> None:
        preflight = _read("references", "environment-preflight.md")
        for token in ("ERR_OSSL_EVP_UNSUPPORTED", "--openssl-legacy-provider", "Do not ask"):
            self.assertIn(token, preflight, token)
        self.assertIn("temporary-dual-node", _read("references", "user-decision-catalog.md"))

    def test_offline_run_still_writes_a_frozen_packet(self) -> None:
        preflight = _read("references", "environment-preflight.md")
        section = preflight[
            preflight.index("## When the network is down") : preflight.index(
                "## Node is a two-plane decision"
            )
        ]
        for token in ("network_mode", "offline", "partial", "frozen", "unverified"):
            self.assertIn(token, section, token)
        self.assertIn("no question to ask", section)


if __name__ == "__main__":
    unittest.main()
