from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "scripts" / "profile_inventory.py"


class ProfileInventoryTests(unittest.TestCase):
    def _run_profile(self, root: Path) -> dict:
        result = subprocess.run(
            [
                sys.executable,
                str(PROFILE),
                "--project-root",
                str(root),
                "--json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_profiles_vue2_element_cli_project(self) -> None:
        pkg = {
            "name": "admin-web",
            "dependencies": {
                "vue": "^2.7.16",
                "vue-router": "^3.6.5",
                "vuex": "^3.6.2",
                "element-ui": "^2.15.14",
                "tui-editor": "1.3.3",
                "echarts": "4.2.1",
                "xlsx": "0.14.1",
                "normalize.css": "7.0.0",
            },
            "devDependencies": {
                "@vue/cli-service": "^5.0.8",
            },
            "scripts": {"serve": "vue-cli-service serve"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(
                json.dumps(pkg), encoding="utf-8"
            )
            workflows = root / ".github" / "workflows"
            workflows.mkdir(parents=True)
            (workflows / "ci.yml").write_text(
                "steps:\n  - uses: actions/setup-node@v4\n    with:\n      node-version: 18\n",
                encoding="utf-8",
            )
            (root / "Dockerfile").write_text("FROM node:18-alpine\n", encoding="utf-8")
            data = self._run_profile(root)
            self.assertEqual(data["vue_major"], "2")
            self.assertIsInstance(data["vue_major"], str)
            self.assertEqual(data["builder"], "vue-cli")
            self.assertEqual(data["ui_stack"], "element-ui")
            self.assertEqual(data["store"], "vuex")
            self.assertEqual(data["lockfile_status"], "absent")
            node_declarations = data["node_contract_evidence"]["config_declarations"]
            self.assertTrue(
                any(item["path"] == ".github/workflows/ci.yml" for item in node_declarations)
            )
            self.assertTrue(any(item["path"] == "Dockerfile" for item in node_declarations))
            self.assertIsNone(data["node_contract_evidence"]["known_green_baseline"])
            self.assertEqual(
                data["related_packages"]["element-ui"]["readiness"], "replace"
            )
            self.assertEqual(
                data["related_packages"]["tui-editor"]["readiness"], "replace"
            )
            self.assertEqual(
                data["related_packages"]["echarts"]["readiness"], "unknown"
            )
            self.assertEqual(
                data["related_packages"]["xlsx"]["readiness"], "unknown"
            )
            self.assertEqual(
                data["related_packages"]["normalize.css"]["readiness"], "unknown"
            )

    def test_source_signals_slot_scope_and_filter(self) -> None:
        pkg = {
            "name": "signal-web",
            "dependencies": {"vue": "2.6.10"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            src.mkdir()
            (src / "main.js").write_text(
                "import Vue from 'vue'\nVue.filter('x', v => v)\n",
                encoding="utf-8",
            )
            (src / "Table.vue").write_text(
                '<template><div><span slot-scope="row">{{ row }}</span>'
                '<div slot="footer">f</div></div></template>\n'
                "<script>\nexport default {\n  setup(props) { return {} }\n}\n"
                "</script>\n",
                encoding="utf-8",
            )
            (src / "Tinymce" / "index.vue").parent.mkdir(parents=True)
            (src / "Tinymce" / "index.vue").write_text(
                "<template><div /></template>\n"
                "<script>\nexport default {\n  mounted() {\n"
                "    const editor = {}; editor.setup(editor => {});\n"
                "    setup(editor) { return editor }\n"
                "  }\n}\n</script>\n",
                encoding="utf-8",
            )
            data = self._run_profile(root)
            signals = data["source_impact_signals"]["signals"]
            self.assertGreaterEqual(signals.get("slot_scope", 0), 1)
            self.assertGreaterEqual(signals.get("vue_filter_register", 0), 1)
            self.assertGreaterEqual(signals.get("slot_attr_legacy", 0), 1)
            self.assertGreaterEqual(signals.get("composition_setup", 0), 1)
            samples = data["source_impact_signals"]["samples"]
            self.assertNotIn("src/Tinymce/index.vue", samples.get("composition_setup", []))

    def test_discovers_opaque_plugins_and_global_prototype_mounts(self) -> None:
        pkg = {
            "name": "legacy-plugin-web",
            "dependencies": {
                "vue": "2.6.14",
                "legacy-tree-grid-pro": "1.2.3",
                "acme-rich-editor": "4.5.6",
                "@corp/legacy-kit": "2.0.0",
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            src.mkdir()
            (src / "main.js").write_text(
                "import VueAlias from 'vue'\n"
                "import LegacyKit from '@corp/legacy-kit'\n"
                "VueAlias.use(LegacyKit)\n"
                "VueAlias.prototype.$http = client\n",
                encoding="utf-8",
            )
            (src / "Feature.vue").write_text(
                "<script>export default { mounted() { this.$http('/health') } }</script>",
                encoding="utf-8",
            )
            data = self._run_profile(root)
            related = data["related_packages"]
            for name in (
                "legacy-tree-grid-pro",
                "acme-rich-editor",
                "@corp/legacy-kit",
            ):
                self.assertIn(name, related)
                self.assertEqual(related[name]["readiness"], "unknown")
            self.assertIn(
                "registered-via-Vue.use",
                related["@corp/legacy-kit"]["candidate_reasons"],
            )
            mounts = data["source_impact_signals"]["global_mounts"]
            self.assertEqual(mounts["$http"]["legacy_definition_samples"], ["src/main.js"])
            self.assertEqual(mounts["$http"]["consumer_samples"], ["src/Feature.vue"])
            self.assertFalse(mounts["$http"]["unresolved_consumer"])

    def test_detects_silent_vue3_break_signals_and_repo_anchor(self) -> None:
        pkg = {"name": "silent-web", "dependencies": {"vue": "2.7.16"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            (root / ".browserslistrc").write_text("> 1%\nnot ie 11\n", encoding="utf-8")
            git_refs = root / ".git" / "refs" / "heads"
            git_refs.mkdir(parents=True)
            (root / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
            (git_refs / "main").write_text("3f2a1b7c9d0e\n", encoding="utf-8")
            deployment = root / "deployment"
            deployment.mkdir()
            (deployment / "Dockerfile").write_text("FROM node:10.23.1\n", encoding="utf-8")
            src = root / "src"
            src.mkdir()
            (src / "FilterBox.vue").write_text(
                "<template>\n"
                '<div><el-input @keyup.enter.native="go" @keyup.13="go" />\n'
                '<li v-for="item in list" v-if="item.ok">{{ item }}</li>\n'
                "<transition name=\"fade\"><div /></transition></div>\n"
                "</template>\n"
                "<script>\n"
                "export default {\n"
                "  model: { prop: 'value', event: 'update:model' },\n"
                "}\n"
                "Vue.component('x-box', {})\n"
                "Vue.directive('focus', {})\n"
                "Vue.mixin({})\n"
                "const Lazy = resolve => require(['./Lazy.vue'], resolve)\n"
                "</script>\n",
                encoding="utf-8",
            )
            data = self._run_profile(root)
            signals = data["source_impact_signals"]["signals"]
            for key in (
                "native_modifier",
                "keycode_modifier",
                "model_option",
                "global_component_register",
                "global_directive_register",
                "global_mixin_register",
                "transition_component",
                "async_component_legacy",
                "v_for_with_v_if",
            ):
                self.assertGreaterEqual(signals.get(key, 0), 1, key)
            self.assertEqual(data["repo_revision"], "3f2a1b7c9d0e")
            self.assertEqual(data["browserslist"], ["> 1%", "not ie 11"])
            self.assertEqual(data["browserslist_source"], ".browserslistrc")
            node_paths = [
                item["path"]
                for item in data["node_contract_evidence"]["config_declarations"]
            ]
            self.assertIn("deployment/Dockerfile", node_paths)

    def test_interaction_assertion_candidates_locate_every_silent_break(self) -> None:
        pkg = {"name": "assertion-web", "dependencies": {"vue": "2.7.16"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            src.mkdir()
            (src / "Picker.vue").write_text(
                "<template>\n"
                '  <el-input @click.native="go" />\n'
                '  <el-input @keyup.13="go" />\n'
                "  <transition name=\"slide\"><div /></transition>\n"
                "</template>\n"
                "<script>\n"
                "export default {\n"
                "  model: { prop: 'value', event: 'change' },\n"
                "}\n"
                "</script>\n",
                encoding="utf-8",
            )
            (src / "Order.vue").write_text(
                '<template><a @click.native="save" /></template>\n',
                encoding="utf-8",
            )

            data = self._run_profile(root)

            candidates = data["source_impact_signals"]["interaction_assertion_candidates"]
            self.assertEqual(candidates["cap"], 200)
            self.assertEqual(candidates["cap_scope"], "per-signal")
            self.assertFalse(candidates["truncated"])
            rows = candidates["rows"]
            located = {(row["signal"], row["file"], row["line"]) for row in rows}
            self.assertIn(("native_modifier", "src/Picker.vue", 2), located)
            self.assertIn(("keycode_modifier", "src/Picker.vue", 3), located)
            self.assertIn(("transition_component", "src/Picker.vue", 4), located)
            self.assertIn(("model_option", "src/Picker.vue", 8), located)
            self.assertIn(("native_modifier", "src/Order.vue", 1), located)
            # Every hit is listed, not only the first five samples of each signal.
            self.assertEqual(
                len([row for row in rows if row["signal"] == "native_modifier"]), 2
            )
            self.assertEqual(
                sorted(rows, key=lambda row: (row["file"], row["line"], row["signal"])),
                rows,
            )
            for row in rows:
                self.assertTrue(row["match"].strip())
                self.assertLessEqual(len(row["match"]), 160)

    def test_locates_sync_bindings_filter_access_and_runtime_lane_signals(self) -> None:
        pkg = {"name": "lane-web", "dependencies": {"vue": "2.7.16", "element-ui": "2.15.14"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            src.mkdir()
            (src / "Drawer.vue").write_text(
                "<template>\n"
                '  <el-drawer :visible.sync="open" />\n'
                "</template>\n"
                "<script>\n"
                "export default {\n"
                "  methods: {\n"
                "    label(v) { return this.$options.filters.money(v) },\n"
                "  },\n"
                "}\n"
                "</script>\n",
                encoding="utf-8",
            )
            (src / "constant.js").write_text(
                "module.exports = { PAGE_SIZE: 20 }\n"
                "const views = require.context('./views', true, /\\.vue$/)\n",
                encoding="utf-8",
            )

            data = self._run_profile(root)

            signals = data["source_impact_signals"]["signals"]
            for key in ("sync_modifier", "options_filters_access", "source_cjs_export",
                        "webpack_require_context"):
                self.assertGreaterEqual(signals.get(key, 0), 1, key)
            rows = data["source_impact_signals"]["interaction_assertion_candidates"]["rows"]
            located = {(row["signal"], row["file"], row["line"]) for row in rows}
            # A `.sync` on a UI-kit component that is itself being replaced needs a
            # per-hit assertion, not a count plus five samples.
            self.assertIn(("sync_modifier", "src/Drawer.vue", 2), located)
            self.assertIn(("options_filters_access", "src/Drawer.vue", 7), located)
            # Runtime-lane signals are lane evidence, not interaction assertions.
            self.assertNotIn(
                "source_cjs_export", {row["signal"] for row in rows}
            )

    def test_locates_removed_silence_and_trigger_slot_candidates(self) -> None:
        # The inverse of a silent break: Router 3 swallowed navigation failures
        # and ignored missing required params, so the upgrade turns latent
        # defects into first-load throws. Trigger slots add a content-shape
        # constraint that no rename can see.
        pkg = {
            "name": "silence-web",
            "dependencies": {"vue": "2.7.16", "vue-router": "3.6.5", "element-ui": "2.15.14"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            (src / "router").mkdir(parents=True)
            (src / "router" / "index.js").write_text(
                "const routerPush = VueRouter.prototype.push\n"
                "VueRouter.prototype.replace = function replace(location) {\n"
                "  return routerPush.call(this, location).catch(error => error)\n"
                "}\n",
                encoding="utf-8",
            )
            (src / "App.vue").write_text(
                "<template>\n"
                '  <el-popover><el-autocomplete slot="reference" v-model="q" /></el-popover>\n'
                "</template>\n"
                "<script>\n"
                "export default {\n"
                "  methods: {\n"
                "    init() { this.$router.replace({ name: 'class' }) },\n"
                "  },\n"
                "}\n"
                "</script>\n",
                encoding="utf-8",
            )

            data = self._run_profile(root)

            signals = data["source_impact_signals"]["signals"]
            for key in (
                "router_error_suppression",
                "router_named_target",
                "ui_trigger_slot_target",
            ):
                self.assertGreaterEqual(signals.get(key, 0), 1, key)
            rows = data["source_impact_signals"]["interaction_assertion_candidates"]["rows"]
            located = {(row["signal"], row["file"]) for row in rows}
            self.assertIn(("router_error_suppression", "src/router/index.js"), located)
            self.assertIn(("router_named_target", "src/App.vue"), located)
            self.assertIn(("ui_trigger_slot_target", "src/App.vue"), located)

    def test_locates_legacy_icon_class_props_without_flagging_component_icons(self) -> None:
        pkg = {
            "name": "icon-web",
            "dependencies": {"vue": "2.7.16", "element-ui": "2.15.14"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            src.mkdir()
            (src / "Toolbar.vue").write_text(
                "<template>\n"
                '  <el-button icon="sprite-icon size-13-icon add-b-icon" />\n'
                '  <el-button :icon="\'el-icon-edit\'" />\n'
                "  <el-button icon='custom-sprite add-action' />\n"
                '  <el-button :icon="EditIcon" />\n'
                "</template>\n",
                encoding="utf-8",
            )

            data = self._run_profile(root)

            signals = data["source_impact_signals"]["signals"]
            self.assertEqual(signals.get("kit_icon_class_prop"), 3)
            candidates = data["source_impact_signals"]["interaction_assertion_candidates"]
            rows = [row for row in candidates["rows"]
                    if row["signal"] == "kit_icon_class_prop"]
            self.assertEqual([row["line"] for row in rows], [2, 3, 4])
            self.assertEqual(candidates["total_hits_by_signal"]["kit_icon_class_prop"], 3)
            self.assertEqual(candidates["emitted_rows_by_signal"]["kit_icon_class_prop"], 3)

    def test_locates_lone_template_wrappers_without_flagging_sfc_root(self) -> None:
        # Vue 2 unwrapped a bare `<template>` and rendered its children; Vue 3
        # compiles it to a real element the UA stylesheet hides, so the section
        # blanks with no error. The SFC root sits at column 0 and must not be a
        # candidate, and any structural directive makes the wrapper legitimate.
        pkg = {"name": "panel-web", "dependencies": {"vue": "2.7.16"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            src.mkdir()
            (src / "Panel.vue").write_text(
                "<template>\n"
                "  <panel-frame>\n"
                "    <template>\n"
                "      <p>{{ description }}</p>\n"
                "    </template>\n"
                '    <template #footer>\n'
                "      <el-button>ok</el-button>\n"
                "    </template>\n"
                '    <template v-if="loaded">\n'
                "      <basic-info />\n"
                "    </template>\n"
                "  </panel-frame>\n"
                "</template>\n",
                encoding="utf-8",
            )

            data = self._run_profile(root)

            signals = data["source_impact_signals"]["signals"]
            self.assertEqual(signals.get("lone_template_wrapper"), 1)
            rows = [row for row
                    in data["source_impact_signals"]["interaction_assertion_candidates"]["rows"]
                    if row["signal"] == "lone_template_wrapper"]
            self.assertEqual([(row["file"], row["line"]) for row in rows],
                             [("src/Panel.vue", 3)])

    def test_locates_css_suppression_of_teleported_kit_chrome(self) -> None:
        # Element UI rendered dialog/drawer chrome inside the component subtree;
        # Element Plus teleports it, so a rule anchored on a component-local
        # ancestor stops matching and the app's own close button becomes a
        # duplicate rather than a replacement.
        pkg = {
            "name": "drawer-web",
            "dependencies": {"vue": "2.7.16", "element-ui": "2.15.14"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            src.mkdir()
            (src / "Detail.vue").write_text(
                "<style scoped>\n"
                "::v-deep .el-drawer__header {\n"
                "  display: none;\n"
                "}\n"
                ".panel .el-dialog__headerbtn { visibility: hidden }\n"
                ".el-table__row { color: red }\n"
                "</style>\n",
                encoding="utf-8",
            )

            data = self._run_profile(root)

            signals = data["source_impact_signals"]["signals"]
            self.assertEqual(signals.get("kit_chrome_css_suppression"), 2)
            rows = [row for row
                    in data["source_impact_signals"]["interaction_assertion_candidates"]["rows"]
                    if row["signal"] == "kit_chrome_css_suppression"]
            self.assertEqual([row["line"] for row in rows], [2, 5])

    def test_locates_overlay_vmodel_bindings_for_per_component_resolution(self) -> None:
        # Overlay visibility prop identity moves in opposite directions between
        # component families, so every binding is a candidate regardless of which
        # shape it currently uses: a bare `v-model` is right for a dialog and
        # wrong for a popover, and `v-model:visible` is the reverse.
        pkg = {
            "name": "overlay-web",
            "dependencies": {"vue": "2.7.16", "element-ui": "2.15.14"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            src.mkdir()
            (src / "Roles.vue").write_text(
                "<template>\n"
                '  <el-popover v-model="visible" trigger="click">\n'
                "    <template #reference><span>cfg</span></template>\n"
                "  </el-popover>\n"
                '  <el-dialog v-model:visible="dialogShown" />\n'
                '  <el-select v-model="picked" />\n'
                "</template>\n",
                encoding="utf-8",
            )

            data = self._run_profile(root)

            signals = data["source_impact_signals"]["signals"]
            self.assertEqual(signals.get("kit_vmodel_prop_identity"), 2)
            rows = [row for row
                    in data["source_impact_signals"]["interaction_assertion_candidates"]["rows"]
                    if row["signal"] == "kit_vmodel_prop_identity"]
            self.assertEqual([row["line"] for row in rows], [2, 5])

    def test_locates_kit_internal_traversal_and_router_view_ref(self) -> None:
        # Hop counts, nested ref chains, kit-rendered DOM and queried nodes are
        # all implementation details. Router 3's functional router-view passed a
        # `ref` through to the matched component; Router 4's keeps it.
        pkg = {
            "name": "traversal-web",
            "dependencies": {
                "vue": "2.7.16", "vue-router": "3.6.5", "element-ui": "2.15.14",
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            src.mkdir()
            (src / "Drawer.vue").write_text(
                "<script>\n"
                "export default {\n"
                "  methods: {\n"
                "    createCancel() { this.$parent.$parent.drawer = false },\n"
                "    focusName() { this.$refs.panel.$refs.input.focus() },\n"
                "    merge(td) { td.classList.add('is-merged') },\n"
                "    relogin() { document.getElementById('reloginBtn').click() },\n"
                "  },\n"
                "}\n"
                "</script>\n",
                encoding="utf-8",
            )
            (src / "App.vue").write_text(
                '<template><router-view ref="routerView" /></template>\n',
                encoding="utf-8",
            )

            data = self._run_profile(root)

            signals = data["source_impact_signals"]["signals"]
            self.assertEqual(signals.get("kit_internal_traversal"), 4)
            self.assertEqual(signals.get("router_view_ref"), 1)
            located = {(row["signal"], row["file"], row["line"]) for row
                       in data["source_impact_signals"]["interaction_assertion_candidates"]["rows"]}
            for line in (4, 5, 6, 7):
                self.assertIn(("kit_internal_traversal", "src/Drawer.vue", line), located)
            self.assertIn(("router_view_ref", "src/App.vue", 1), located)

    def test_correlates_external_script_loader_with_global_runtime_polling(self) -> None:
        pkg = {"name": "editor-web", "dependencies": {"vue": "2.7.16"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            public = root / "public"
            src.mkdir()
            public.mkdir()
            (public / "index.html").write_text(
                '<script src="/vendor/editor.js"></script>\n', encoding="utf-8"
            )
            (src / "Editor.vue").write_text(
                "<script>\n"
                "export default {\n"
                "  mounted() {\n"
                "    this.timer = setInterval(() => {\n"
                "      if (window.EWEBEDITOR.Loaded) {\n"
                "        this.editor = globalThis.EWEBEDITOR.Instances[this.id]\n"
                "      }\n"
                "    }, 20)\n"
                "  },\n"
                "}\n"
                "</script>\n",
                encoding="utf-8",
            )

            data = self._run_profile(root)

            signals = data["source_impact_signals"]["signals"]
            self.assertEqual(signals.get("external_script_loader"), 1)
            self.assertEqual(signals.get("external_global_runtime"), 2)
            rows = data["source_impact_signals"]["interaction_assertion_candidates"]["rows"]
            external_rows = [row for row in rows
                             if row["signal"] == "external_global_runtime"]
            self.assertEqual([row["line"] for row in external_rows], [5, 6])

    def test_global_polling_without_loader_is_not_a_runtime_candidate(self) -> None:
        pkg = {"name": "global-web", "dependencies": {"vue": "2.7.16"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            src.mkdir()
            (src / "feature.js").write_text(
                "if (window.RUNTIME_CONFIG.ready) start()\n", encoding="utf-8"
            )

            data = self._run_profile(root)

            signals = data["source_impact_signals"]["signals"]
            self.assertNotIn("external_global_runtime", signals)
            rows = data["source_impact_signals"]["interaction_assertion_candidates"]["rows"]
            self.assertNotIn("external_global_runtime", {row["signal"] for row in rows})

    def test_candidate_cap_is_per_signal_so_noisy_family_does_not_hide_blocker(self) -> None:
        pkg = {
            "name": "noisy-web",
            "dependencies": {"vue": "2.7.16", "element-ui": "2.15.14"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            src = root / "src"
            src.mkdir()
            native_rows = "\n".join(
                f'  <el-button @click.native="go({index})" />'
                for index in range(201)
            )
            (src / "Noisy.vue").write_text(
                "<template>\n"
                f"{native_rows}\n"
                '  <el-button icon="sprite-icon add-action" />\n'
                "</template>\n",
                encoding="utf-8",
            )

            data = self._run_profile(root)

            candidates = data["source_impact_signals"]["interaction_assertion_candidates"]
            self.assertTrue(candidates["truncated"])
            self.assertEqual(candidates["truncated_signals"], ["native_modifier"])
            self.assertEqual(candidates["total_hits_by_signal"]["native_modifier"], 201)
            self.assertEqual(candidates["emitted_rows_by_signal"]["native_modifier"], 200)
            self.assertEqual(candidates["emitted_rows_by_signal"]["kit_icon_class_prop"], 1)

    def test_interaction_candidates_empty_without_source_roots(self) -> None:
        pkg = {"name": "no-src", "dependencies": {"vue": "2.7.16"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")

            data = self._run_profile(root)

            candidates = data["source_impact_signals"]["interaction_assertion_candidates"]
            self.assertEqual(candidates, {
                "cap": 200,
                "cap_scope": "per-signal",
                "truncated": False,
                "truncated_signals": [],
                "total_hits_by_signal": {},
                "emitted_rows_by_signal": {},
                "rows": [],
            })

    def test_marks_malformed_package_lock_unparsed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(
                json.dumps({"name": "bad-lock", "dependencies": {"vue": "2.6.14"}}),
                encoding="utf-8",
            )
            (root / "package-lock.json").write_text("{broken", encoding="utf-8")
            data = self._run_profile(root)
            self.assertEqual(data["lockfile_status"], "unparsed")
            self.assertTrue(data["lockfile_errors"])
            digest = data["lockfile_digests"]["package-lock.json"]
            self.assertRegex(digest, r"^[0-9a-f]{64}$")

    def test_profiles_multiple_source_roots_and_vant_ui(self) -> None:
        pkg = {
            "name": "multi-page-vue2",
            "dependencies": {
                "vue": "2.7.14",
                "element-ui": "2.15.14",
                "vant": "2.12.54",
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            desktop = root / "src"
            mobile = root / "src.mobile"
            desktop.mkdir()
            mobile.mkdir()
            (desktop / "main.js").write_text(
                "import Vue from 'vue'\nnew Vue({})\n", encoding="utf-8"
            )
            (mobile / "main.js").write_text(
                "import Vue from 'vue'\nimport Vant from 'vant'\n"
                "Vue.use(Vant)\nnew Vue({})\n",
                encoding="utf-8",
            )

            data = self._run_profile(root)

            self.assertEqual(data["source_roots"], ["src", "src.mobile"])
            self.assertEqual(data["source_impact_signals"]["scanned_files"], 2)
            self.assertEqual(data["source_impact_signals"]["signals"]["new_vue"], 2)
            self.assertIn("vant", data["related_packages"])
            self.assertEqual(data["related_packages"]["vant"]["readiness"], "needs-major")
            self.assertEqual(data["ui_stacks"], ["element-ui", "vant"])

    def test_explicit_output_writes_reproducible_inventory(self) -> None:
        pkg = {"name": "output-case", "dependencies": {"vue": "2.7.14"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            root.mkdir()
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            output = Path(tmp) / "evidence" / "inventory.json"

            result = subprocess.run(
                [
                    sys.executable,
                    str(PROFILE),
                    "--project-root",
                    str(root),
                    "--json",
                    "--output",
                    str(output),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["package_name"], "output-case")
            self.assertEqual(json.loads(result.stdout)["package_name"], "output-case")

    def test_parent_directory_named_build_does_not_hide_sources(self) -> None:
        pkg = {"name": "under-build", "dependencies": {"vue": "^2.6.14"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "build" / "app"
            src = root / "src"
            src.mkdir(parents=True)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            (src / "main.js").write_text(
                "import Vue from 'vue'\nnew Vue({})\n", encoding="utf-8"
            )
            data = self._run_profile(root)
            signals = data["source_impact_signals"]
            self.assertGreaterEqual(signals["scanned_files"], 1)
            self.assertGreaterEqual(signals["signals"].get("new_vue", 0), 1)

    def test_lock_major_mismatch_does_not_relabel_vue2_as_vue3(self) -> None:
        pkg = {"name": "legacy", "dependencies": {"vue": "^2.7.16"}}
        lock = {
            "name": "other",
            "lockfileVersion": 3,
            "packages": {
                "": {"name": "other"},
                "node_modules/vue": {"version": "3.4.21"},
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "work"
            root = parent / "app"
            root.mkdir(parents=True)
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            (parent / "package-lock.json").write_text(
                json.dumps(lock), encoding="utf-8"
            )
            data = self._run_profile(root)
            self.assertEqual(data["vue_major"], "2")
            vue = data["related_packages"]["vue"]
            self.assertNotEqual(vue["resolved_version"], "3.4.21")
            self.assertEqual(data["lockfile_status"], "unparsed")
            self.assertTrue(
                any("major-mismatch:vue" in item for item in data["lockfile_errors"])
            )

    def test_nested_workspace_lock_wins_over_root_vue3(self) -> None:
        root_pkg = {
            "name": "mono",
            "private": True,
            "workspaces": ["packages/*"],
            "dependencies": {"vue": "^3.4.0"},
        }
        legacy_pkg = {"name": "legacy", "dependencies": {"vue": "^2.7.16"}}
        lock = {
            "name": "mono",
            "lockfileVersion": 3,
            "packages": {
                "": {"name": "mono"},
                "node_modules/vue": {"version": "3.4.21"},
                "packages/legacy": {"name": "legacy"},
                "packages/legacy/node_modules/vue": {"version": "2.7.16"},
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "mono"
            legacy = root / "packages" / "legacy"
            (legacy / "src").mkdir(parents=True)
            (root / ".git").mkdir()
            (root / "package.json").write_text(json.dumps(root_pkg), encoding="utf-8")
            (legacy / "package.json").write_text(
                json.dumps(legacy_pkg), encoding="utf-8"
            )
            (root / "package-lock.json").write_text(json.dumps(lock), encoding="utf-8")
            data = self._run_profile(legacy)
            self.assertEqual(data["vue_major"], "2")
            self.assertEqual(
                data["related_packages"]["vue"]["resolved_version"], "2.7.16"
            )
            self.assertEqual(data["lockfile_status"], "present")
            self.assertTrue(
                all("package-lock.json" in item and "mono" in item for item in data["lockfiles"])
            )

    def test_transitive_nested_vue_does_not_override_importer(self) -> None:
        legacy_pkg = {"name": "legacy", "dependencies": {"vue": "^2.7.16"}}
        lock = {
            "name": "mono",
            "lockfileVersion": 3,
            "packages": {
                "": {"name": "mono"},
                "node_modules/vue": {"version": "3.4.21"},
                "packages/legacy/node_modules/vue": {"version": "2.7.16"},
                "packages/legacy/node_modules/foo/node_modules/vue": {"version": "3.5.0"},
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "mono"
            legacy = root / "packages" / "legacy"
            legacy.mkdir(parents=True)
            (root / ".git").mkdir()
            (root / "package.json").write_text(
                json.dumps({"name": "mono", "private": True}), encoding="utf-8"
            )
            (legacy / "package.json").write_text(json.dumps(legacy_pkg), encoding="utf-8")
            (root / "package-lock.json").write_text(json.dumps(lock), encoding="utf-8")
            data = self._run_profile(legacy)
            self.assertEqual(data["vue_major"], "2")
            self.assertEqual(
                data["related_packages"]["vue"]["resolved_version"], "2.7.16"
            )
            self.assertEqual(data["lockfile_status"], "present")
            self.assertFalse(
                any("major-mismatch:vue" in item for item in data["lockfile_errors"])
            )

    def test_lockfile_walk_stops_at_git_root(self) -> None:
        stray = {
            "name": "stray",
            "lockfileVersion": 3,
            "packages": {"node_modules/vue": {"version": "3.5.0"}},
        }
        own = {
            "name": "app",
            "lockfileVersion": 3,
            "packages": {"node_modules/vue": {"version": "2.6.14"}},
        }
        pkg = {"name": "app", "dependencies": {"vue": "^2.6.14"}}
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            (repo / ".git").mkdir(parents=True)
            (repo / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            (repo / "package-lock.json").write_text(json.dumps(own), encoding="utf-8")
            (base / "package-lock.json").write_text(json.dumps(stray), encoding="utf-8")
            data = self._run_profile(repo)
            self.assertEqual(data["vue_major"], "2")
            self.assertEqual(
                data["related_packages"]["vue"]["resolved_version"], "2.6.14"
            )
            self.assertTrue(
                all(Path(item).parent == repo.resolve() for item in data["lockfiles"])
            )

    def test_composition_context_and_umd_export_are_signals(self) -> None:
        pkg = {"name": "signals", "dependencies": {"vue": "^2.6.14"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            src.mkdir()
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            (src / "legacy.js").write_text(
                "import { start } from 'qiankun'\nstart()\n"
                "export default {\n"
                "  setup(props, ctx) {\n"
                "    return { router: ctx.root.$router, parent: ctx.parent }\n"
                "  }\n"
                "}\n",
                encoding="utf-8",
            )
            (root / "vue.config.js").write_text(
                "module.exports = { configureWebpack: { output: { libraryTarget: 'umd' } } }\n",
                encoding="utf-8",
            )
            data = self._run_profile(root)
            impact = data["source_impact_signals"]
            signals = impact["signals"]
            self.assertGreaterEqual(signals.get("composition_context_removed", 0), 1)
            self.assertEqual(signals.get("umd_library_export"), 1)
            self.assertEqual(impact["samples"]["umd_library_export"], ["vue.config.js"])
            self.assertEqual(impact["samples"]["qiankun_loader"], ["src/legacy.js"])
            self.assertNotIn("source_cjs_export", signals)

    def test_qiankun_loader_is_not_umd_library_export(self) -> None:
        pkg = {"name": "signals", "dependencies": {"vue": "^2.6.14"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            src.mkdir()
            (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
            (src / "micro.js").write_text(
                "import { start } from 'qiankun'\nstart()\n",
                encoding="utf-8",
            )
            (root / "vite.config.ts").write_text(
                "import qiankun from 'vite-plugin-qiankun'\n"
                "export default { plugins: [qiankun('app')] }\n",
                encoding="utf-8",
            )
            data = self._run_profile(root)
            signals = data["source_impact_signals"]["signals"]
            self.assertEqual(signals.get("umd_library_export", 0), 0)
            self.assertEqual(signals.get("qiankun_loader", 0), 1)
            self.assertEqual(signals.get("vite_plugin_qiankun", 0), 1)
            samples = data["source_impact_signals"]["samples"]
            self.assertEqual(samples["qiankun_loader"], ["src/micro.js"])
            self.assertEqual(samples["vite_plugin_qiankun"], ["vite.config.ts"])

    def test_plugin_alias_and_commented_cjs_in_vite_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(json.dumps({
                "dependencies": {"vue": "^2.7.0", "vite": "^4"},
            }), encoding="utf-8")
            src = root / "src"
            src.mkdir()
            (src / "plugins.ts").write_text(
                "// Previously: module.exports = legacy\n"
                "/* require.context('./views') */\n"
                "const example = 'module.exports'\n"
                "import qiankun from 'vite-plugin-qiankun'\n"
                "export const plugins = [qiankun('legacy')]\n",
                encoding="utf-8",
            )
            data = self._run_profile(root)
            self.assertEqual(data["builder"], "vite")
            signals = data["source_impact_signals"]["signals"]
            self.assertEqual(signals.get("vite_plugin_qiankun"), 1)
            for key in ("qiankun_loader", "source_cjs_export", "webpack_require_context"):
                self.assertNotIn(key, signals)

    def test_root_config_signals_with_no_source_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name":"shell"}', encoding="utf-8")
            (root / "vite.config.cjs").write_text(
                "const qiankun = require('vite-plugin-qiankun')\n"
                "module.exports = { plugins: [qiankun('shell')] }\n",
                encoding="utf-8",
            )
            impact = self._run_profile(root)["source_impact_signals"]
            self.assertEqual(impact["scanned_files"], 0)
            self.assertEqual(impact["signals"], {"vite_plugin_qiankun": 1})

    def test_pnpm_workspace_importer_is_invariant_to_package_entry_order(self) -> None:
        host_pkg = {"name": "host-web", "dependencies": {"vue": "^3.4.0"}}
        legacy_pkg = {
            "name": "legacy-web",
            "dependencies": {"vue": "^2.7.16", "element-ui": "^2.15.14"},
            "devDependencies": {"@vue/cli-service": "^5.0.8"},
        }
        importers_block = (
            "lockfileVersion: '9.0'\n\n"
            "importers:\n\n"
            "  .: {}\n\n"
            "  packages/host:\n"
            "    dependencies:\n"
            "      vue:\n"
            "        specifier: ^3.4.0\n"
            "        version: 3.4.21(typescript@5.4.5)\n\n"
            "  packages/legacy:\n"
            "    dependencies:\n"
            "      vue:\n"
            "        specifier: ^2.7.16\n"
            "        version: 2.7.16\n"
            "      element-ui:\n"
            "        specifier: ^2.15.14\n"
            "        version: 2.15.14(vue@2.7.16)\n"
            "    devDependencies:\n"
            "      '@vue/cli-service':\n"
            "        specifier: ^5.0.8\n"
            "        version: 5.0.8(@babel/core@7.24.0)\n\n"
        )
        vue2_pkg_entry = "  vue@2.7.16:\n    resolution: {integrity: sha512-vue2}\n"
        vue3_pkg_entry = "  vue@3.4.21:\n    resolution: {integrity: sha512-vue3}\n"

        with tempfile.TemporaryDirectory() as tmp:
            mono = Path(tmp) / "mono"
            host = mono / "packages" / "host"
            legacy = mono / "packages" / "legacy"
            host.mkdir(parents=True)
            legacy.mkdir(parents=True)
            (mono / ".git").mkdir()
            (mono / "package.json").write_text('{"name":"mono","private":true}', encoding="utf-8")
            (host / "package.json").write_text(json.dumps(host_pkg), encoding="utf-8")
            (legacy / "package.json").write_text(json.dumps(legacy_pkg), encoding="utf-8")

            for packages_order in (
                "packages:\n\n" + vue2_pkg_entry + "\n" + vue3_pkg_entry,
                "packages:\n\n" + vue3_pkg_entry + "\n" + vue2_pkg_entry,
            ):
                (mono / "pnpm-lock.yaml").write_text(
                    importers_block + packages_order, encoding="utf-8"
                )
                data = self._run_profile(legacy)
                self.assertEqual(data["vue_major"], "2")
                self.assertEqual(data["lockfile_status"], "present")
                self.assertEqual(data["lockfile_errors"], [])
                self.assertEqual(data["resolved_versions_source"], "pnpm-lock.yaml")
                self.assertEqual(
                    data["related_packages"]["vue"]["resolved_version"], "2.7.16"
                )
                self.assertEqual(
                    data["related_packages"]["element-ui"]["resolved_version"], "2.15.14"
                )
                self.assertEqual(
                    data["related_packages"]["@vue/cli-service"]["resolved_version"], "5.0.8"
                )

                host_data = self._run_profile(host)
                self.assertEqual(host_data["vue_major"], "3")
                self.assertEqual(host_data["lockfile_status"], "present")
                self.assertEqual(
                    host_data["related_packages"]["vue"]["resolved_version"], "3.4.21"
                )

            # pnpm v5 workspace importer shape must also resolve the target workspace cleanly.
            v5_lock = (
                "lockfileVersion: 5.4\n\n"
                "importers:\n\n"
                "  packages/host:\n"
                "    specifiers:\n"
                "      vue: ^3.4.0\n"
                "    dependencies:\n"
                "      vue: 3.4.21\n\n"
                "  packages/legacy:\n"
                "    specifiers:\n"
                "      vue: ^2.7.16\n"
                "      element-ui: ^2.15.14\n"
                "    dependencies:\n"
                "      vue: 2.7.16\n"
                "      element-ui: 2.15.14_vue@2.7.16\n\n"
                "packages:\n"
                "  /vue/3.4.21:\n"
                "    dev: false\n"
                "  /vue/2.7.16:\n"
                "    dev: false\n"
            )
            (mono / "pnpm-lock.yaml").write_text(v5_lock, encoding="utf-8")
            v5_data = self._run_profile(legacy)
            self.assertEqual(v5_data["lockfile_status"], "present")
            self.assertEqual(v5_data["related_packages"]["vue"]["resolved_version"], "2.7.16")
            self.assertEqual(v5_data["related_packages"]["element-ui"]["resolved_version"], "2.15.14")

            # Genuine stale lockfile on the target importer itself must still flag major-mismatch.
            stale_importer = importers_block.replace("version: 2.7.16", "version: 3.4.21", 1)
            (mono / "pnpm-lock.yaml").write_text(
                stale_importer + "packages:\n\n" + vue3_pkg_entry, encoding="utf-8"
            )
            stale_data = self._run_profile(legacy)
            self.assertEqual(stale_data["vue_major"], "2")
            self.assertEqual(stale_data["lockfile_status"], "unparsed")
            self.assertIn("major-mismatch:vue", stale_data["lockfile_errors"])


if __name__ == "__main__":
    unittest.main()
