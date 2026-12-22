from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALIDATE = ROOT / "scripts" / "validate_report.py"
FIXTURES = ROOT / "fixtures"


def _load_validator():
    spec = importlib.util.spec_from_file_location("validate_report_under_test", VALIDATE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module

DEFAULT_SUBSYSTEM_ROWS = """| 子系统 | scope_status | 风险 | 就绪度 | required_for_path | 命名配方 | 说明 |
|---|---|---|---|---|---|---|
| `core-vue` | in_scope | medium | needs-major | no | manual-vue3-runtime | note |
| `router` | in_scope | medium | needs-major | no | manual-router4 | note |
| `build` | in_scope | medium | needs-major | no | webpack-to-vite | note |
| `store` | in_scope | medium | needs-major | no | vuex4 | note |
| `ui` | not_applicable | n/a | unused | no | — | no UI kit |
| `test` | in_scope | medium | needs-major | no | test-utils | note |
| `lint-ide` | in_scope | medium | needs-major | no | eslint-vue3 | note |
| `i18n-plugins` | not_applicable | n/a | unused | no | — | none |
| `composition-existing` | in_scope | low | unused | no | — | none |
| `blockers` | in_scope | n/a | unused | no | — | none |"""

MINIMAL_SECTIONS = """
## 1. 基线与假设
- lockfile：`package-lock.json`
- lockfile_status: present
- repo_revision: 3f2a1b7c9d0e
- browser_support_floor: 无 browserslist 配置；Vite 默认 modern target（不含 IE11）
- host_node_version: v18.20.4
- current_node_contract: >=18 from engines and CI
- current_node_evidence: engines declaration; CI Node 18 green build
- target_node_requirement: ^18.0.0 || >=20.0.0
- target_node_sources: vue@3.5.18 no engines.node; vite@5.4.19 engines.node ^18.0.0 || >=20.0.0; https://registry.npmjs.org/vite/5.4.19
- node_compatibility_status: compatible
- node_transition_strategy: same-node
- 说明：分析说明（非占位）
## 2. 仓画像与依赖就绪度
| 包名 | 当前版本 | Vue3 就绪度 | 建议 | 证据 |
|---|---|---|---|---|
| `vue` | 2.7.16 | needs-major | vue3 | lock |
## 3. 推荐迁移路径
- 推荐路径 id：`direct-vue3`
- Composition API 全仓重写：另立项，本次不评估工作量
- 命名配方（Name, never run）：manual-vue3-runtime（本技能不执行）
- runtime_axis: direct-vue3
- build_axis: vite
- topology_axis: single-cutover
## 4. 子系统影响清单
{subsystem_table}
## 5. 分层影响分析
分析说明（非占位）
## 6. 风险分级
分析说明（非占位）
## 7. 决策清单
{queue_table}
## 8. 验证矩阵
| 命名配方 | 实施期命令 | 失败证明什么 | 证据状态 |
|---|---|---|---|
| manual-vue3-runtime | install vue@3 and boot with createApp | entry still calls Vue 2 APIs | 待实施阶段 |
| manual-router4 | migrate router per Vue Router 4 guide | 404 or history break | 待实施阶段 |
| webpack-to-vite | vite build after human-accept config | non-zero vite build | 待实施阶段 |
| vuex4 | Vuex 4 install API smoke | store inject fail | 待实施阶段 |
| test-utils | @vue/test-utils v2 mount | unit suite red | 待实施阶段 |
| eslint-vue3 | eslint-plugin-vue vue3 rules | leftover Vue2 lint | 待实施阶段 |
| gogocode-element | element form/table pages render | Plus mapping missing | 待实施阶段 |
## 9. 回滚与责任人
分析说明（非占位）
## 10. 未决问题与证据缺口
### 人工补搜检查
- slot-scope：无命中
- Vue.filter：无命中
- 非 `vue-*`：无候选
- Vue.prototype：无挂载
- globalProperties / provide/inject：n/a（无自定义挂载）
- lockfile：lockfile_status=present
- `model:` 选项（自定义 v-model）：无命中
- `.native` / keyCode 修饰符：无命中
- `emits` 声明与事件双触发：无未声明 emit
- `Vue.component` / `Vue.directive` / `Vue.mixin` 全局注册：无命中
- `<transition>` 过渡类名（v-enter → v-enter-from）：无命中
- 静默语义变更（v-if/v-for 优先级等）：同元素无命中
"""


def _status_block(
    analysis: str = "complete",
    decision: str = "decided",
    gate: str = "ready",
    report_path: str = "fixtures",
) -> str:
    return f"""# probe

## 状态

| 字段 | 取值 |
|---|---|
| analysis_status | {analysis} |
| decision_status | {decision} |
| batch_implementation_gate | {gate} |
| implementation_readiness | not_assessed |
| behavior_parity_required | yes |
| schema | vue3-upgrade-report/v1 |
| producer | vue2-to-vue3-upgrade-impact-analysis |
| summary_path | {report_path}/upgrade-summary.json |
| visual_acceptance_required | yes |
| network_mode | online |
| report_path | {report_path} |
| evidence_as_of | 2026-08-01 |
"""


DEFAULT = "默认采用"
USER = "用户决定"


def _row(
    unit: str,
    status: str = "decided",
    source: str = DEFAULT,
    decision: str = "纳入",
    basis: str = "仓内证据",
) -> str:
    return f"| `{unit}` | {unit.split(':', 1)[0]} | {status} | {source} | {decision} | {basis} |"


DEFAULT_DECISION_ROWS = (
    _row("setting:project", decision="admin-web"),
    _row("setting:output-dir", decision="docs/"),
    _row("setting:package-manager", decision="npm"),
    _row("setting:browsers", decision="现代浏览器"),
    _row("setting:node", decision="沿用 Node 18"),
    _row("setting:target-versions", decision="vue 3.5.18"),
    _row("subsystem:router", decision="纳入；`router_major: 4`"),
    _row("subsystem:store", decision="纳入；`store_target: vuex4`"),
    _row("subsystem:test", decision="纳入；`test_runner: keep`"),
)


def _decisions(*extra: str, path: str = "direct-vue3") -> str:
    """The §7 table of an ordinary packet: every row a default, nothing asked."""
    return "\n".join(
        (
            "| 决策项 | 类型 | 状态 | 来源 | 决定 | 依据 |",
            "|---|---|---|---|---|---|",
            _row(f"path:{path}", decision="原地直接升到 Vue 3"),
            *DEFAULT_DECISION_ROWS,
            *extra,
        )
    )


def _record(
    unit: str,
    status: str = "decided",
    risk: str = "high",
    source: str = DEFAULT,
    words: str = "—",
) -> str:
    return (
        "| 字段 | 内容 |\n|---|---|\n"
        f"| 单元键 | {unit} |\n"
        f"| 类型 | {unit.split(':', 1)[0]} |\n"
        "| 当前结论 | ok |\n"
        f"| 风险 | {risk} |\n"
        "| 命名配方 | x |\n"
        "| 兼容性证据（URL） | https://example.com |\n"
        "| 已命名验证项 | smoke |\n"
        "| 回滚触发条件 + 恢复目标 | revert |\n"
        "| 责任人 | 待指定 |\n"
        f"| 决策状态 | {status} |\n"
        f"| 决策来源 | {source} |\n"
        f"| 用户原话 | {words} |\n"
    )


def _high_ui_table() -> str:
    return DEFAULT_SUBSYSTEM_ROWS.replace(
        "| `ui` | not_applicable | n/a | unused | no | — | no UI kit |",
        "| `ui` | in_scope | blocker | replace | yes | gogocode-element | Element |",
    )


class ValidateReportTests(unittest.TestCase):
    def _run(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(VALIDATE), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_partial_fixture_passes(self) -> None:
        result = self._run(str(FIXTURES / "valid-report.md"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_complete_fixture_passes(self) -> None:
        result = self._run(str(FIXTURES / "valid-report-complete.md"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_rejects_ui_trigger_without_visual_risk_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            text = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
            start = text.index("### ui_visual_risk")
            end = text.index("## 6. 风险分级", start)
            text = text[:start] + text[end:]
            text = text.replace("| report_path | fixtures |", f"| report_path | {root.resolve()} |")
            report = root / "report.md"
            report.write_text(text, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3)
            self.assertIn("ui_visual_risk", result.stdout + result.stderr)

    def test_rejects_fewer_than_five_required_visual_states(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            text = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
            text = text.replace(
                "- required_visual_states: search-default, table-empty, table-data, cell-popper, icon-toolbar",
                "- required_visual_states: search-default, table-empty, table-data, cell-popper",
            )
            text = text.replace("| report_path | fixtures |", f"| report_path | {root.resolve()} |")
            report = root / "report.md"
            report.write_text(text, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3)
            self.assertIn("required_visual_states needs at least 5", result.stdout + result.stderr)

    def test_rejects_missing_compact_summary_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            text = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
            text = text.replace("| summary_path | fixtures/upgrade-summary.json |", "| summary_path | TBD |")
            text = text.replace("| report_path | fixtures |", f"| report_path | {root.resolve()} |")
            report = root / "report.md"
            report.write_text(text, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3)
            self.assertIn("summary_path", result.stdout + result.stderr)

    def test_evidence_dir_complete_passes(self) -> None:
        result = self._run("--evidence-dir", str(FIXTURES / "evidence-complete"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def _copy_complete_evidence(self, target: Path) -> None:
        shutil.copytree(FIXTURES / "evidence-complete", target, dirs_exist_ok=True)
        report = target / "vue2-to-vue3-upgrade-report.md"
        body = report.read_text(encoding="utf-8")
        body = body.replace(
            "| report_path | fixtures/evidence-complete |",
            f"| report_path | {target.resolve()} |",
        ).replace(
            "| summary_path | fixtures/evidence-complete/upgrade-summary.json |",
            f"| summary_path | {(target / 'upgrade-summary.json').resolve()} |",
        )
        report.write_text(body, encoding="utf-8")
        summary = target / "upgrade-summary.json"
        data = json.loads(summary.read_text(encoding="utf-8"))
        data["report_path"] = str(report.resolve())
        data["inventory_path"] = str((target / "inventory.json").resolve())
        data["decision_records"] = [
            str(path.resolve()) for path in sorted((target / "decision-records").glob("*.md"))
        ]
        summary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def test_evidence_dir_rejects_missing_summary_and_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            self._copy_complete_evidence(root)
            (root / "upgrade-summary.json").unlink()
            inventory = root / "inventory.json"
            if inventory.exists():
                inventory.unlink()

            result = self._run("--evidence-dir", str(root))

            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("upgrade-summary.json", result.stdout)
            self.assertIn("inventory.json", result.stdout)

    def test_evidence_dir_rejects_cross_artifact_status_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            self._copy_complete_evidence(root)
            summary = root / "upgrade-summary.json"
            data = json.loads(summary.read_text(encoding="utf-8"))
            data["recommended_path"] = "host-port-direct"
            data["axes"] = {
                "runtime": "direct-vue3",
                "build": "existing-vite",
                "topology": "host-port",
            }
            summary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

            result = self._run("--evidence-dir", str(root))

            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("recommended_path", result.stdout)

    def test_evidence_dir_rejects_decision_record_manifest_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            self._copy_complete_evidence(root)
            summary = root / "upgrade-summary.json"
            data = json.loads(summary.read_text(encoding="utf-8"))
            data["decision_records"] = []
            summary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

            result = self._run("--evidence-dir", str(root))

            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("decision_records", result.stdout + result.stderr)

    def _edit(self, path: Path, *pairs: tuple[str, str]) -> None:
        body = path.read_text(encoding="utf-8")
        for old, new in pairs:
            self.assertIn(old, body)
            body = body.replace(old, new)
        path.write_text(body, encoding="utf-8")

    def _assert_evidence_rejected(self, root: Path, message: str) -> None:
        result = self._run("--evidence-dir", str(root))
        combined = result.stdout + result.stderr
        self.assertEqual(result.returncode, 3, combined)
        self.assertIn(message, combined)

    def test_evidence_dir_rejects_record_claiming_a_default_was_the_user(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            self._copy_complete_evidence(root)
            self._edit(
                root / "decision-records" / "subsystem__router.md",
                ("| 决策来源 | 默认采用 |", "| 决策来源 | 用户决定 |"),
            )
            self._assert_evidence_rejected(root, "决策来源 '用户决定' != §7 '默认采用'")

    def test_evidence_dir_rejects_record_quoting_words_absent_from_the_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            self._copy_complete_evidence(root)
            self._edit(
                root / "vue2-to-vue3-upgrade-report.md",
                (
                    "| `subsystem:router` | subsystem | decided | 默认采用 |",
                    "| `subsystem:router` | subsystem | decided | 用户决定 |",
                ),
                ("官方迁移文档区间是 3 → 4；", "用户说「路由就用 4」；"),
            )
            self._edit(
                root / "decision-records" / "subsystem__router.md",
                ("| 决策来源 | 默认采用 |", "| 决策来源 | 用户决定 |"),
                ("| 用户原话 | — |", "| 用户原话 | 「都按最新的来」 |"),
            )
            self._assert_evidence_rejected(root, "用户原话 must repeat the words")

    def test_evidence_dir_rejects_fork_value_that_differs_from_the_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            self._copy_complete_evidence(root)
            self._edit(
                root / "decision-records" / "subsystem__router.md",
                ("`router_major: 4`", "`router_major: 5`"),
            )
            self._assert_evidence_rejected(root, "but §7 says '4'")

    def test_complete_unknown_package_requires_a_package_row(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            self._copy_complete_evidence(root)
            report = root / "vue2-to-vue3-upgrade-report.md"
            body = report.read_text(encoding="utf-8")
            body, removed = re.subn(r"(?m)^\| `package:vue-count-to` \|.*\n", "", body)
            self.assertEqual(removed, 1)
            report.write_text(body, encoding="utf-8")
            self._assert_evidence_rejected(root, "unknown package 'vue-count-to'")

    def test_deferred_unknown_package_cannot_get_ready_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            self._copy_complete_evidence(root)
            self._edit(
                root / "vue2-to-vue3-upgrade-report.md",
                (
                    "| `package:vue-count-to` | package | decided |",
                    "| `package:vue-count-to` | package | deferred |",
                ),
            )
            self._assert_evidence_rejected(root, "blocked/deferred")

    def test_optional_subsystem_and_settings_need_no_record(self) -> None:
        # Records exist for what can break the cutover. The test runner and the
        # settings are visible in §7, and that is enough.
        report = FIXTURES / "evidence-complete" / "vue2-to-vue3-upgrade-report.md"
        self.assertIn("| `subsystem:test` |", report.read_text(encoding="utf-8"))
        records = {p.name for p in (report.parent / "decision-records").glob("*.md")}
        self.assertNotIn("subsystem__test.md", records)
        self.assertFalse([name for name in records if name.startswith("setting")])

    def test_evidence_dir_rejects_named_recipe_summary_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            self._copy_complete_evidence(root)
            summary = root / "upgrade-summary.json"
            data = json.loads(summary.read_text(encoding="utf-8"))
            data["named_recipes"] = [
                recipe for recipe in data["named_recipes"] if recipe != "eslint-vue3"
            ]
            summary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

            result = self._run("--evidence-dir", str(root))

            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("named_recipes", result.stdout + result.stderr)

    def test_multi_batch_accepts_documented_host_port_entry_kind(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            batches = [
                root / "workspace" / "desktop__variant-default__scope-full-stack",
                root / "host-port" / "mobile__variant-default__scope-page-closure",
            ]
            for batch in batches:
                self._copy_complete_evidence(batch)
            (root / "BATCH-INDEX.md").write_text(
                "# Batch index\n\n"
                "| path | workspace | variant | scope | analysis_status | decision_status | batch_implementation_gate |\n"
                "|---|---|---|---|---|---|---|\n"
                + "\n".join(
                    f"| {batch.relative_to(root).as_posix()} | {batch.parent.name} | default | full-stack | complete | decided | ready |"
                    for batch in batches
                ),
                encoding="utf-8",
            )

            result = self._run("--evidence-dir", str(root))

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_missing_path_exit_4(self) -> None:
        result = self._run(str(FIXTURES / "no-such-report.md"))
        self.assertEqual(result.returncode, 4)

    def test_rejects_complete_missing_subsystem_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = _status_block(report_path=str(root.resolve())) + MINIMAL_SECTIONS.format(
                subsystem_table=_high_ui_table().replace(
                    "| `core-vue` | in_scope | medium | needs-major | no | manual-vue3-runtime | note |",
                    "| `core-vue` | in_scope | high | needs-major | yes | manual-vue3-runtime | note |",
                ),
                queue_table=_decisions(
                    _row("subsystem:core-vue"), _row("subsystem:ui")
                ),
            )
            if "实施需另授权" not in body:
                body = body.replace(
                    f"| report_path | {root.resolve()} |",
                    f"| report_path | {root.resolve()} |\n\n**横幅：** 实施需另授权，本技能不改代码",
                )
            report = root / "vue2-to-vue3-upgrade-report.md"
            report.write_text(body, encoding="utf-8")
            records = root / "decision-records"
            records.mkdir()
            (records / "migration-path__direct-vue3.md").write_text(
                _record("path:direct-vue3"), encoding="utf-8"
            )
            (records / "subsystem__ui.md").write_text(
                _record("subsystem:ui", risk="blocker"), encoding="utf-8"
            )
            result = self._run("--evidence-dir", str(root))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("subsystem__core-vue.md", result.stdout)

    def test_rejects_name_recipe_without_never_run(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        body = body.replace(
            "- 命名配方（Name, never run）：manual-vue3-runtime（本技能不执行）",
            "- 命名配方：manual-vue3-runtime",
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("Name-never-run", result.stdout)

    def test_rejects_list_that_hides_a_setting_default(self) -> None:
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        body = re.sub(r"(?m)^\| `setting:browsers` \|.*\n", "", body)
        self._assert_probe_rejected(body, "setting:browsers")

    def test_rejects_missing_lockfile_baseline(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        body = body.replace(
            "- lockfile：`package-lock.json`\n- lockfile_status: present",
            "- 无锁声明",
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("lockfile", result.stdout.lower())

    def test_rejects_missing_target_node_requirement(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        body = body.replace("- target_node_requirement: ^18.0.0 || >=20.0.0\n", "")
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("target_node_requirement", result.stdout)

    def test_rejects_ready_gate_with_unknown_node_matrix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = _status_block(report_path=str(root.resolve())) + MINIMAL_SECTIONS.format(
                subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
                queue_table=_decisions(),
            )
            body = body.replace(
                "- target_node_requirement: ^18.0.0 || >=20.0.0",
                "- target_node_requirement: unknown (target versions not selected)",
            ).replace(
                "- node_compatibility_status: compatible",
                "- node_compatibility_status: unknown",
            ).replace(
                "- node_transition_strategy: same-node",
                "- node_transition_strategy: undecided",
            ).replace(
                f"| report_path | {root.resolve()} |",
                f"| report_path | {root.resolve()} |\n\n**横幅：** 实施需另授权 handoff only",
            )
            report = root / "vue2-to-vue3-upgrade-report.md"
            report.write_text(body, encoding="utf-8")
            records = root / "decision-records"
            records.mkdir()
            (records / "migration-path__direct-vue3.md").write_text(
                _record("path:direct-vue3"), encoding="utf-8"
            )
            result = self._run("--evidence-dir", str(root))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("Node status conflict/unknown", result.stdout)

    def test_upgrade_required_node_makes_build_high_and_required(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        body = body.replace(
            "- node_compatibility_status: compatible",
            "- node_compatibility_status: upgrade-required",
        ).replace(
            "- node_transition_strategy: same-node",
            "- node_transition_strategy: upgrade-before-vue",
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("requires §4 build risk", result.stdout)

    def test_rejects_ready_when_no_lockfile(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = _status_block(report_path=str(root.resolve())) + MINIMAL_SECTIONS.format(
                subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
                queue_table=_decisions(),
            )
            body = body.replace(
                "- lockfile：`package-lock.json`",
                "- lockfile：无 lockfile（复现性风险升高）",
            )
            body = body.replace("- lockfile_status: present", "- lockfile_status: absent")
            body = body.replace(
                f"| report_path | {root.resolve()} |",
                f"| report_path | {root.resolve()} |\n\n**横幅：** 实施需另授权，本技能不改代码",
            )
            report = root / "vue2-to-vue3-upgrade-report.md"
            report.write_text(body, encoding="utf-8")
            records = root / "decision-records"
            records.mkdir()
            (records / "migration-path__direct-vue3.md").write_text(
                _record("path:direct-vue3"), encoding="utf-8"
            )
            result = self._run("--evidence-dir", str(root))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("lockfile_status=present", result.stdout)

    def test_rejects_missing_axis_markers(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        body = body.replace("- runtime_axis: direct-vue3\n", "")
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("runtime_axis:", result.stdout)

    def test_rejects_missing_manual_gap_checklist(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        body = body.replace(
            "### 人工补搜检查\n"
            "- slot-scope：无命中\n"
            "- Vue.filter：无命中\n"
            "- 非 `vue-*`：无候选\n"
            "- Vue.prototype：无挂载\n"
            "- globalProperties / provide/inject：n/a（无自定义挂载）\n"
            "- lockfile：lockfile_status=present\n",
            "- x\n",
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("人工补搜检查", result.stdout)

    def test_rejects_checklist_title_without_required_items(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        body = body.replace(
            "### 人工补搜检查\n"
            "- slot-scope：无命中\n"
            "- Vue.filter：无命中\n"
            "- 非 `vue-*`：无候选\n"
            "- Vue.prototype：无挂载\n"
            "- globalProperties / provide/inject：n/a（无自定义挂载）\n"
            "- lockfile：lockfile_status=present\n",
            "### 人工补搜检查\n- 已检查\n",
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("manual checklist missing item", result.stdout)

    def test_rejects_high_subsystem_missing_from_decision_list(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS.replace(
                "| `core-vue` | in_scope | medium | needs-major | no | manual-vue3-runtime | note |",
                "| `core-vue` | in_scope | high | needs-major | yes | manual-vue3-runtime | note |",
            ),
            queue_table=_decisions(),
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("the §7 decision list", result.stdout)

    def test_rejects_deferred_blocker_with_ready_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = _status_block(report_path=str(root.resolve())) + MINIMAL_SECTIONS.format(
                subsystem_table=_high_ui_table(),
                queue_table=_decisions(
                    _row("subsystem:ui", "deferred", USER, "以后再做", "用户说「UI 以后再说」")
                ),
            )
            body = body.replace(
                f"| report_path | {root.resolve()} |",
                f"| report_path | {root.resolve()} |\n\n**横幅：** 实施需另授权 handoff only",
            )
            report = root / "vue2-to-vue3-upgrade-report.md"
            report.write_text(body, encoding="utf-8")
            records = root / "decision-records"
            records.mkdir()
            (records / "migration-path__direct-vue3.md").write_text(
                _record("path:direct-vue3"), encoding="utf-8"
            )
            (records / "subsystem__ui.md").write_text(
                _record("subsystem:ui", "deferred", "blocker", USER, "「UI 以后再说」"), encoding="utf-8"
            )
            result = self._run("--evidence-dir", str(root))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("blocked/deferred", result.stdout)

    def test_rejects_bare_dot_report_path(self) -> None:
        body = _status_block(
            analysis="partial",
            decision="decided",
            gate="frozen",
            report_path=".",
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("report_path", result.stdout)

    def test_rejects_wrong_absolute_report_path(self) -> None:
        body = _status_block(
            analysis="partial",
            decision="decided",
            gate="frozen",
            report_path="C:/totally/wrong",
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("does not match actual report directory", result.stdout)

    def test_rejects_unknown_path_id(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(path="banana-path"),
        )
        body = body.replace(
            "- 推荐路径 id：`direct-vue3`",
            "- 推荐路径 id：`banana-path`",
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("unknown path id", result.stdout)

    def test_rejects_incomplete_default_subsystem_set(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=(
                "| 子系统 | scope_status | 风险 | 就绪度 | required_for_path | 命名配方 | 说明 |\n"
                "|---|---|---|---|---|---|---|\n"
                "| `core-vue` | in_scope | medium | needs-major | no | vue | note |"
            ),
            queue_table=_decisions(),
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("missing default subsystem rows", result.stdout)

    def test_rejects_axis_conflict_with_path_preset(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        body = body.replace("topology_axis: single-cutover", "topology_axis: host-port")
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("conflicts with", result.stdout)

    def test_rejects_decision_path_mismatch_recommended(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(path="host-port-direct"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("does not match §3", result.stdout)

    def test_rejects_missing_evidence_as_of(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        body = body.replace("| evidence_as_of | 2026-08-01 |\n", "")
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("evidence_as_of", result.stdout)

    def test_rejects_decision_record_without_http_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = _status_block(report_path=str(root.resolve())) + MINIMAL_SECTIONS.format(
                subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
                queue_table=_decisions(),
            )
            body = body.replace(
                f"| report_path | {root.resolve()} |",
                f"| report_path | {root.resolve()} |\n\n**横幅：** 实施需另授权 handoff only",
            )
            report = root / "vue2-to-vue3-upgrade-report.md"
            report.write_text(body, encoding="utf-8")
            records = root / "decision-records"
            records.mkdir()
            bad = _record("path:direct-vue3").replace(
                "https://example.com",
                "not-a-url",
            )
            (records / "migration-path__direct-vue3.md").write_text(
                bad, encoding="utf-8"
            )
            result = self._run("--evidence-dir", str(root))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("http(s) URL", result.stdout)

    def test_rejects_single_line_shallow_checklist(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        body = body.replace(
            "### 人工补搜检查\n"
            "- slot-scope：无命中\n"
            "- Vue.filter：无命中\n"
            "- 非 `vue-*`：无候选\n"
            "- Vue.prototype：无挂载\n"
            "- globalProperties / provide/inject：n/a（无自定义挂载）\n"
            "- lockfile：lockfile_status=present\n",
            "### 人工补搜检查\n"
            "- slot-scope / Vue.filter / 非 `vue-*` / Vue.prototype / "
            "globalProperties / lockfile：已声明\n",
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertTrue(
                "dedicated line" in result.stdout or "shallow answer" in result.stdout,
                result.stdout,
            )

    def test_rejects_missing_repo_revision_anchor(self) -> None:
        body = _status_block(
            analysis="partial", decision="decided", gate="frozen"
        ) + MINIMAL_SECTIONS.format(
            subsystem_table=DEFAULT_SUBSYSTEM_ROWS,
            queue_table=_decisions(),
        )
        body = body.replace("- repo_revision: 3f2a1b7c9d0e\n", "")
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("repo_revision", result.stdout)

    def test_rejects_complete_packet_on_already_vue3_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            self._copy_complete_evidence(root)
            inventory = root / "inventory.json"
            data = json.loads(inventory.read_text(encoding="utf-8"))
            data["vue_major"] = "3"
            inventory.write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
            )

            result = self._run("--evidence-dir", str(root))

            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("residual-audit", result.stdout + result.stderr)

    def test_rejects_inventory_repo_revision_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            self._copy_complete_evidence(root)
            inventory = root / "inventory.json"
            data = json.loads(inventory.read_text(encoding="utf-8"))
            data["repo_revision"] = "deadbeef0000"
            inventory.write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
            )

            result = self._run("--evidence-dir", str(root))

            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("stale analysis packet", result.stdout + result.stderr)

    def test_host_port_fixture_ok(self) -> None:
        result = self._run(str(FIXTURES / "valid-report-host-port.md"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_host_port_rejects_compat_runtime(self) -> None:
        body = (FIXTURES / "valid-report-host-port.md").read_text(encoding="utf-8")
        body = body.replace("runtime_axis: direct-vue3", "runtime_axis: compat")
        self._assert_probe_rejected(body, "invalid runtime_axis:")

    def test_host_port_requires_source_markers(self) -> None:
        body = (FIXTURES / "valid-report-host-port.md").read_text(encoding="utf-8")
        body = body.replace("- source_root: `/repo/vue2-source`\n", "")
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "vue2-to-vue3-upgrade-report.md"
            body = body.replace("| report_path | fixtures |", f"| report_path | {tmp} |")
            body = body.replace(
                "| summary_path | fixtures/upgrade-summary.json |",
                f"| summary_path | {Path(tmp).as_posix()}/upgrade-summary.json |",
            )
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("source_root:", result.stdout + result.stderr)

    def _probe_report(self, body: str, tmp: str) -> subprocess.CompletedProcess[str]:
        report = Path(tmp) / "vue2-to-vue3-upgrade-report.md"
        body = body.replace("| report_path | fixtures |", f"| report_path | {tmp} |")
        body = body.replace(
            "| summary_path | fixtures/upgrade-summary.json |",
            f"| summary_path | {Path(tmp).as_posix()}/upgrade-summary.json |",
        )
        report.write_text(body, encoding="utf-8")
        return self._run(str(report))

    def _assert_probe_rejected(self, body: str, *messages: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            combined = result.stdout + result.stderr
            self.assertEqual(result.returncode, 3, combined)
            for message in messages:
                self.assertIn(message, combined)

    def _fixture(self, name: str, *pairs: tuple[str, str]) -> str:
        """Read a fixture and apply edits, failing if an edit no longer matches."""
        body = (FIXTURES / name).read_text(encoding="utf-8")
        for old, new in pairs:
            self.assertIn(old, body)
            body = body.replace(old, new)
        return body

    def test_rejects_ui_kit_swap_without_behavior_contract(self) -> None:
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        start = body.index("### ui_behavior_contract")
        end = body.index("## 6. 风险分级", start)
        body = body[:start] + body[end:]
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("ui_behavior_contract", result.stdout + result.stderr)

    def test_rejects_fewer_than_three_behavior_assertions(self) -> None:
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        body = body.replace(
            "- required_behavior_assertions: drawer-open-mounts-child, "
            "dialog-visible-write-back, pagination-page-change, "
            "select-popper-teleport, table-size-enum-applies",
            "- required_behavior_assertions: drawer-open-mounts-child, "
            "dialog-visible-write-back",
        )
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("at least 3 unique", result.stdout + result.stderr)

    def test_rejects_ui_kit_swap_without_slot_content_shape(self) -> None:
        # A renamed slot and a slot whose content root type is constrained are
        # two different risks; the second one survives build, lint and a visual
        # diff, so the block has to carry it explicitly.
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        body = re.sub(r"(?m)^- slot_content_shape:.*\n", "", body)
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("slot_content_shape", result.stdout + result.stderr)

    def test_rejects_missing_router_silent_to_throw_checklist_row(self) -> None:
        # Router 4 reports what Router 3 swallowed: the removed suppression and
        # the newly validated required params are per-call-site closures.
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        body = re.sub(r"(?m)^\| router 导航静默变抛错.*\n", "", body)
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn(
                "router navigation silent-to-throw", result.stdout + result.stderr
            )

    def test_rejects_missing_target_deprecation_checklist_row(self) -> None:
        # Migrating onto an already-deprecated target API is invisible to build
        # and to screenshots, and only shows up as per-mount console noise.
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        body = re.sub(r"(?m)^\| 目标依赖弃用告警面.*\n", "", body)
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn(
                "target dependency deprecation surface",
                result.stdout + result.stderr,
            )

    def test_rejects_missing_ui_icon_prop_checklist_row(self) -> None:
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        body = re.sub(r"(?m)^\| UI-kit `icon prop`.*\n", "", body)
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn(
                "UI kit icon prop class identity", result.stdout + result.stderr
            )

    def test_backtick_pipes_do_not_change_table_width(self) -> None:
        module = _load_validator()
        line = "| build | subsystem | ready | Node `^20.19.0 || >=22.12.0` | a |"
        cells = module.split_markdown_cells(line)
        self.assertEqual(len(cells), 5)
        self.assertIn("||", cells[3])
        filtered = "| ui | subsystem | ready | `{{ a | currency }}` | b |"
        self.assertEqual(len(module.split_markdown_cells(filtered)), 5)

    def test_recipe_notes_are_not_recipe_ids(self) -> None:
        module = _load_validator()
        self.assertEqual(
            module.extract_recipe_ids("`eslint-vue3` (none after runtime); n/a"),
            {"eslint-vue3"},
        )
        self.assertEqual(
            module.extract_recipe_ids("`manual-vue3-runtime`, `gogocode-vue`"),
            {"manual-vue3-runtime", "gogocode-vue"},
        )

    def test_fixture_manual_gap_rows_are_unique(self) -> None:
        marker = "| `<template v-for>` 的 key |"
        seen = 0
        for path in FIXTURES.rglob("*.md"):
            count = path.read_text(encoding="utf-8").count(marker)
            if not count:
                continue
            seen += 1
            self.assertEqual(count, 1, path)
        self.assertGreaterEqual(seen, 5)

    def test_rejects_missing_template_vfor_key_checklist_row(self) -> None:
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        body = re.sub(r"(?m)^\| `<template v-for>` 的 key.*\n", "", body)
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("template v-for key placement", result.stdout + result.stderr)

    def test_rejects_missing_external_global_runtime_checklist_row(self) -> None:
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        body = re.sub(r"(?m)^\| 外部全局脚本运行期契约.*\n", "", body)
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn(
                "external global script runtime contract",
                result.stdout + result.stderr,
            )

    def test_rejects_ui_kit_swap_without_cutover_staging(self) -> None:
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        body = re.sub(r"(?m)^- ui_cutover_staging:.*\n", "", body)
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("ui_cutover_staging", result.stdout + result.stderr)

    def _make_node_upgrade_required(self, body: str) -> str:
        return body.replace(
            "- node_compatibility_status: compatible\n"
            "- node_transition_strategy: same-node",
            "- node_compatibility_status: upgrade-required\n"
            "- node_transition_strategy: upgrade-before-vue",
        )

    def test_rejects_node_upgrade_without_a_selected_version(self) -> None:
        # Wave 3 writes .nvmrc/engines/CI/Docker from this field. Without it the
        # analysis reads complete, and the pick only surfaces downstream — which
        # sends the human back to redo the analysis wave.
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        body = self._make_node_upgrade_required(body)
        self.assertNotIn("selected_node_version", body)
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("selected_node_version", result.stdout + result.stderr)

    def test_rejects_selected_node_version_that_is_a_range(self) -> None:
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        body = self._make_node_upgrade_required(body).replace(
            "- node_compatibility_status: upgrade-required",
            "- selected_node_version: `^20.19.0 || >=22.12.0`\n"
            "- node_compatibility_status: upgrade-required",
        )
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("one concrete version", result.stdout + result.stderr)

    def test_compatible_node_needs_no_selected_version(self) -> None:
        # same-node rewrites no declaration surface, so there is nothing to pick
        # and demanding it would be pure confirmation tax.
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        self.assertIn("- node_compatibility_status: compatible", body)
        self.assertNotIn("selected_node_version", body)
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_rejects_decided_subsystem_without_its_fork_value(self) -> None:
        # "The router comes along" does not say which major gets installed. The
        # value has a default, so the list has to show which one was taken.
        body = self._fixture(
            "valid-report-complete.md", ("纳入；`router_major: 4`", "纳入")
        )
        self._assert_probe_rejected(body, "router_major")

    def test_rejects_fork_value_outside_its_allowed_values(self) -> None:
        body = self._fixture(
            "valid-report-complete.md", ("`router_major: 4`", "`router_major: 3`")
        )
        self._assert_probe_rejected(body, "invalid router_major")

    def test_rejects_in_scope_fork_that_is_not_listed(self) -> None:
        # `store` is optional for the cutover, but its default still picks a
        # library, so leaving the row out would hide the choice from the user.
        body = self._fixture("valid-report-complete.md")
        body = re.sub(r"(?m)^\| `subsystem:store` \|.*\n", "", body)
        self._assert_probe_rejected(body, "§7 must list subsystem:store")

    def test_rejects_every_retired_compat_and_coexist_value(self) -> None:
        # The skill has one runtime mode. Old packets and old habits must fail
        # loudly instead of passing as an unusual but accepted plan.
        path_line = "推荐路径 id：`direct-vue3`"
        staging = "ui_cutover_staging: with-runtime"
        cases = {
            "compat path": ((path_line, "推荐路径 id：`compat-big-bang`"), "unknown 推荐路径 id"),
            "coexist path": ((path_line, "推荐路径 id：`microfrontend-coexist`"), "unknown 推荐路径 id"),
            "inventory path": ((path_line, "推荐路径 id：`deferred-inventory-only`"), "unknown 推荐路径 id"),
            "compat runtime": (("runtime_axis: direct-vue3", "runtime_axis: compat"), "invalid runtime_axis:"),
            "coexist topology": (("topology_axis: single-cutover", "topology_axis: coexist"), "invalid topology_axis:"),
            "kit after runtime": ((staging, "ui_cutover_staging: after-runtime"), "invalid ui_cutover_staging"),
            "compat recipe": (("`manual-vue3-runtime`", "`vue-compat`"), "names 'vue-compat'"),
            "compat plan": (("- 理由：", "- 理由：先用 @vue/compat 过渡；"), "§3 plans @vue/compat"),
        }
        for name, (edit, message) in cases.items():
            with self.subTest(name):
                self._assert_probe_rejected(
                    self._fixture("valid-report-complete.md", edit), message
                )

    def test_saying_compat_is_not_used_is_allowed(self) -> None:
        body = self._fixture(
            "valid-report-complete.md", ("- 理由：", "- 理由：不使用 @vue/compat；")
        )
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(body, tmp)
            self.assertNotIn("@vue/compat", result.stdout + result.stderr)

    def test_rejects_settled_row_without_a_source(self) -> None:
        body = self._fixture(
            "valid-report-complete.md",
            ("| `setting:node` | setting | decided | 默认采用 |", "| `setting:node` | setting | decided | — |"),
        )
        self._assert_probe_rejected(body, "a settled row must say")

    def test_rejects_user_decision_without_the_users_words(self) -> None:
        # A blanket "sounds good" is consent, a default is not. Requiring the
        # quote is what stops one from being recorded as the other.
        body = self._fixture(
            "valid-report-complete.md",
            ("用户答复「换成 countup.js 自己包一层」", "用户已同意"),
        )
        self._assert_probe_rejected(body, "quotes nothing")

    def test_rejects_package_and_behavior_settled_by_default(self) -> None:
        cases = {
            "package": ("| `package:vue-count-to` | package | decided | 用户决定 |",
                        "| `package:vue-count-to` | package | decided | 默认采用 |"),
            "behavior": ("| `package:vue-count-to` | package |",
                         "| `behavior:count-animation` | behavior | decided | 默认采用 | keep：保留动画 | 首页 |\n"
                         "| `package:vue-count-to` | package |"),
        }
        for unit_type, edit in cases.items():
            with self.subTest(unit_type):
                self._assert_probe_rejected(
                    self._fixture("valid-report-complete.md", edit),
                    f"only the user can settle a {unit_type} row",
                )

    def test_rejects_package_decision_without_an_action(self) -> None:
        body = self._fixture(
            "valid-report-complete.md", ("| replace：用 countup.js", "| 用 countup.js")
        )
        self._assert_probe_rejected(body, "决定 must start with one of")

    def test_rejects_deferral_by_default(self) -> None:
        body = self._fixture(
            "valid-report-complete.md",
            ("| `subsystem:test` | subsystem | decided |", "| `subsystem:test` | subsystem | deferred |"),
        )
        self._assert_probe_rejected(body, "only the user may defer")

    def test_behavior_parity_follows_the_accepted_changes(self) -> None:
        parity_no = ("| behavior_parity_required | yes |", "| behavior_parity_required | no |")
        accepted = (
            "| `package:vue-count-to` | package |",
            "| `behavior:count-animation` | behavior | decided | 用户决定 | accept：不再有计数动画 | 用户说「动画不要了」 |\n"
            "| `package:vue-count-to` | package |",
        )
        self._assert_probe_rejected(
            self._fixture("valid-report-complete.md", parity_no),
            "behavior_parity_required=no requires",
        )
        self._assert_probe_rejected(
            self._fixture("valid-report-complete.md", accepted),
            "behavior_parity_required must be no",
        )
        both = self._fixture("valid-report-complete.md", parity_no, accepted)
        with tempfile.TemporaryDirectory() as tmp:
            result = self._probe_report(both, tmp)
            self.assertNotIn("behavior_parity_required", result.stdout + result.stderr)

    def test_open_question_and_decision_status_imply_each_other(self) -> None:
        self._assert_probe_rejected(
            self._fixture(
                "valid-report.md",
                ("| decision_status | needs_choice |", "| decision_status | decided |"),
            ),
            "require decision_status=needs_choice",
        )
        self._assert_probe_rejected(
            self._fixture(
                "valid-report.md",
                (
                    "| `package:vue-count-to` | package | needs_user | — | 建议 replace：用 countup.js 自行封装 | 首页在用；",
                    "| `package:vue-count-to` | package | decided | 用户决定 | replace：用 countup.js 自行封装 | 用户说「可以」；",
                ),
            ),
            "requires a needs_user row",
        )

    def test_offline_packet_is_a_frozen_draft(self) -> None:
        body = self._fixture(
            "valid-report-complete.md", ("| network_mode | online |", "| network_mode | offline |")
        )
        self._assert_probe_rejected(
            body,
            "network_mode=offline forbids analysis_status=complete",
            "network_mode=offline requires batch_implementation_gate=frozen",
        )

    def test_leftover_ie_target_is_settled_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            self._copy_complete_evidence(root)
            inventory = root / "inventory.json"
            data = json.loads(inventory.read_text(encoding="utf-8"))
            for query in ("> 1%, ie 11", "defaults, not ie 11"):
                with self.subTest(query):
                    data["browserslist"] = [query]
                    inventory.write_text(json.dumps(data), encoding="utf-8")
                    result = self._run("--evidence-dir", str(root))
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_residual_audit_runs_only_on_request(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = self._copy_residual_evidence(root)
            self._edit(
                report,
                ("| `path:residual-audit` | path | decided | 用户决定 |", "| `path:residual-audit` | path | decided | 默认采用 |"),
            )
            self._assert_evidence_rejected(root, "runs only when the user asks for it")

    def test_multi_batch_rejects_inventory_as_an_entry_kind(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            batch = root / "inventory" / "desktop__variant-default__scope-full-stack"
            self._copy_complete_evidence(batch)
            (root / "BATCH-INDEX.md").write_text(
                f"# Batch index\n\n- {batch.relative_to(root).as_posix()}\n", encoding="utf-8"
            )
            self._assert_evidence_rejected(root, "invalid multi-batch report layout")

    def test_rejects_validation_matrix_missing_named_recipe(self) -> None:
        body = (FIXTURES / "valid-report.md").read_text(encoding="utf-8")
        body = body.replace(
            "| `gogocode-element` | Element 主表单/表格页渲染 | Plus 映射缺失 | 待执行 |\n",
            "",
        )
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "vue2-to-vue3-upgrade-report.md"
            body = body.replace("| report_path | fixtures |", f"| report_path | {tmp} |")
            body = body.replace(
                "| summary_path | fixtures/upgrade-summary.json |",
                f"| summary_path | {Path(tmp).as_posix()}/upgrade-summary.json |",
            )
            report.write_text(body, encoding="utf-8")
            result = self._run(str(report))
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertIn("gogocode-element", result.stdout + result.stderr)

    def test_golden_complete_fixture_demonstrates_a_codemod_intersection(self) -> None:
        # The golden sample teaches by example: if it never declares an
        # intersection, agents learn that omitting one is acceptable.
        summary = json.loads(
            (FIXTURES / "evidence-complete" / "upgrade-summary.json").read_text(
                encoding="utf-8"
            )
        )
        declared = {
            item["id"]: set(item.get("overlaps_with", []))
            for item in summary["recipe_constraints"]
        }
        pairs = [
            (left, right)
            for left, others in declared.items()
            for right in others
            if left in declared.get(right, set())
        ]
        self.assertTrue(pairs, "golden fixture must show a mutual overlaps_with pair")

    def test_rejects_declared_overlap_without_intersection_row(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._copy_complete_evidence(target)
            report = target / "vue2-to-vue3-upgrade-report.md"
            body = report.read_text(encoding="utf-8")
            body = re.sub(
                r"(?m)^\| `gogocode-vue` × `gogocode-element` \|.*\n", "", body
            )
            report.write_text(body, encoding="utf-8")
            result = self._run("--evidence-dir", str(target))
            combined = result.stdout + result.stderr
            self.assertEqual(result.returncode, 3, combined)
            self.assertIn("intersection row", combined)

    def _copy_residual_evidence(self, target: Path) -> Path:
        shutil.copytree(FIXTURES / "residual-audit", target, dirs_exist_ok=True)
        report = target / "vue2-to-vue3-upgrade-report.md"
        body = report.read_text(encoding="utf-8")
        body = body.replace(
            "| report_path | fixtures/residual-audit |",
            f"| report_path | {target.resolve()} |",
        ).replace(
            "| summary_path | fixtures/residual-audit/upgrade-summary.json |",
            f"| summary_path | {(target / 'upgrade-summary.json').resolve()} |",
        )
        report.write_text(body, encoding="utf-8")
        summary_path = target / "upgrade-summary.json"
        data = json.loads(summary_path.read_text(encoding="utf-8"))
        data["report_path"] = str(report.resolve())
        data["inventory_path"] = str((target / "inventory.json").resolve())
        data["decision_records"] = [
            str((target / "decision-records" / name).resolve())
            for name in sorted(
                item.name for item in (target / "decision-records").glob("*.md")
            )
        ]
        summary_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return report

    def test_residual_audit_evidence_dir_passes(self) -> None:
        # An already-Vue3 workspace must have a writable branch, not just a
        # permitted word: the whole bundle has to validate in residual mode.
        result = self._run("--evidence-dir", str(FIXTURES / "residual-audit"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_residual_audit_requires_entry_mode_declaration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            report = self._copy_residual_evidence(target)
            body = report.read_text(encoding="utf-8").replace(
                "| entry_mode | residual-audit |\n", ""
            )
            report.write_text(body, encoding="utf-8")
            result = self._run("--evidence-dir", str(target))
            combined = result.stdout + result.stderr
            self.assertEqual(result.returncode, 3, combined)
            self.assertIn("entry_mode", combined)

    def test_residual_audit_path_id_requires_residual_entry_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            report = self._copy_residual_evidence(target)
            body = report.read_text(encoding="utf-8").replace(
                "| entry_mode | residual-audit |", "| entry_mode | upgrade |"
            )
            report.write_text(body, encoding="utf-8")
            result = self._run("--evidence-dir", str(target))
            combined = result.stdout + result.stderr
            self.assertEqual(result.returncode, 3, combined)
            self.assertIn("entry_mode: residual-audit", combined)

    def test_residual_audit_requires_residual_findings_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            report = self._copy_residual_evidence(target)
            body = report.read_text(encoding="utf-8")
            start = body.index("### residual_findings")
            end = body.index("## 6. 风险分级", start)
            report.write_text(body[:start] + body[end:], encoding="utf-8")
            result = self._run("--evidence-dir", str(target))
            combined = result.stdout + result.stderr
            self.assertEqual(result.returncode, 3, combined)
            self.assertIn("residual_findings", combined)

    def test_residual_audit_requires_three_cleanup_assertions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            report = self._copy_residual_evidence(target)
            body = report.read_text(encoding="utf-8")
            body = re.sub(
                r"(?m)^- required_cleanup_assertions:.*$",
                "- required_cleanup_assertions: dialog-visible-write-back, "
                "compat-warning-count-zero",
                body,
            )
            report.write_text(body, encoding="utf-8")
            result = self._run("--evidence-dir", str(target))
            combined = result.stdout + result.stderr
            self.assertEqual(result.returncode, 3, combined)
            self.assertIn("required_cleanup_assertions", combined)

    def test_residual_audit_rejected_on_vue2_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._copy_residual_evidence(target)
            inventory_path = target / "inventory.json"
            inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
            inventory["vue_major"] = "2"
            inventory_path.write_text(
                json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            result = self._run("--evidence-dir", str(target))
            combined = result.stdout + result.stderr
            self.assertEqual(result.returncode, 3, combined)
            self.assertIn("already-Vue3 workspace", combined)

    def test_already_vue3_workspace_rejects_upgrade_mode_packet(self) -> None:
        # The pre-existing guard must key on the declared mode, not on the word
        # "residual-audit" appearing anywhere in the prose.
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._copy_complete_evidence(target)
            inventory_path = target / "inventory.json"
            inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
            inventory["vue_major"] = "3"
            inventory_path.write_text(
                json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            report = target / "vue2-to-vue3-upgrade-report.md"
            report.write_text(
                report.read_text(encoding="utf-8")
                + "\n附注：如需 residual-audit 请另开分析。\n",
                encoding="utf-8",
            )
            result = self._run("--evidence-dir", str(target))
            combined = result.stdout + result.stderr
            self.assertEqual(result.returncode, 3, combined)
            self.assertIn("entry_mode: residual-audit", combined)


if __name__ == "__main__":
    unittest.main()
