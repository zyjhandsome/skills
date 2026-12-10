#!/usr/bin/env python3
"""Create a bounded, read-only Vue workspace impact profile.

The script reads manifests, lock metadata and source text. It never installs,
upgrades, executes project scripts, or edits the analyzed workspace.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from collections.abc import Iterator
from datetime import date
from itertools import chain
from pathlib import Path

RELATED_NAMES = {
    "vue", "@vue/compat", "vue-router", "vuex", "pinia", "element-ui",
    "element-plus", "ant-design-vue", "vuetify", "vue-i18n",
    "vant",
    "@vue/test-utils", "@vue/composition-api", "@vue/cli-service",
    "@vue/compiler-sfc", "vue-template-compiler", "vite",
    "@vitejs/plugin-vue", "vite-plugin-vue2", "eslint-plugin-vue",
    "vuedraggable", "vue-draggable-next", "vue-class-component",
    "vue-property-decorator", "sass", "sass-loader", "webpack",
    # Non vue-* packages that commonly block Vue3 cutover or visual parity
    "tui-editor", "@toast-ui/editor", "@toast-ui/vue-editor",
    "vue2-editor", "quill", "mavon-editor", "wangeditor",
    # High-impact non-vue-* deps often missed by name heuristics
    "echarts", "xlsx", "normalize.css", "sortablejs", "file-saver",
    "jszip", "codemirror", "dropzone", "driver.js", "nprogress",
}

# Always surface these as replace/unknown even when not matching vue-* prefix rules.
REPLACE_ON_SIGHT = {
    "element-ui", "vite-plugin-vue2", "@vue/composition-api", "vue-template-compiler",
    "tui-editor", "@toast-ui/vue-editor", "vue2-editor", "mavon-editor",
}

LOCK_NAMES = ("pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb", "package-lock.json")
SKIP_DIRS = {"node_modules", ".git", "dist", "build", "coverage", ".idea", ".vscode"}
SOURCE_SUFFIXES = {".vue", ".js", ".jsx", ".ts", ".tsx", ".html"}
BUILD_CONFIG_NAMES = {
    f"{builder}.config.{ext}"
    for builder in ("vue", "vite", "webpack")
    for ext in ("js", "ts", "cjs", "mjs", "cts", "mts")
}

# Named groups capture evidence. The other alternatives consume comments and
# literals so that example code inside them cannot produce a hit.
MODULE_REFERENCE = r"""\b(?:from\s*|import\s*(?:\(\s*)?|require\s*\(\s*)['"]"""
BUILD_SIGNAL = re.compile(
    rf"""
    //[^\r\n]* | /\*[\s\S]*?(?:\*/|\Z)
    | (?P<source_cjs_export>\bmodule\s*\.\s*exports\b | ^[ \t]*exports\.[\w$]+\s*=)
    | (?P<webpack_require_context>\brequire\s*\.\s*context\s*\()
    | (?P<umd_library_export>\blibraryTarget\s*:\s*['"]umd['"])
    | (?P<qiankun_loader>{MODULE_REFERENCE}qiankun(?:/[^'"\r\n]*)?['"]
                         | \b(?:window|globalThis)\s*\.\s*qiankun\b)
    | (?P<vite_plugin_qiankun>{MODULE_REFERENCE}vite-plugin-qiankun(?:/[^'"\r\n]*)?['"])
    | "(?:\\[\s\S]|[^"\\\r\n])*" | '(?:\\[\s\S]|[^'\\\r\n])*' | `(?:\\[\s\S]|[^`\\])*`
    """,
    re.MULTILINE | re.VERBOSE,
)
INLINE_SCRIPT = re.compile(r"<!--.*?(?:-->|\Z)|<script(?=[\s>])[^>]*>(.*?)</script\s*>", re.I | re.S)
SOURCE_PATTERNS = {
    "new_vue": re.compile(r"\bnew\s+Vue\s*\("),
    "vue_use": re.compile(r"\bVue\.use\s*\("),
    "listeners_removed": re.compile(r"\$listeners\b"),
    "scoped_slots_changed": re.compile(r"\$scopedSlots\b"),
    "children_removed": re.compile(r"\$children\b"),
    "set_delete_removed": re.compile(r"\b(?:Vue|this)\.\$(?:set|delete)\s*\("),
    "sync_modifier": re.compile(r"\.sync\b"),
    "destroy_lifecycle": re.compile(r"\b(?:beforeDestroy|destroyed)\b"),
    "filters_option": re.compile(r"\bfilters\s*:"),
    "vue_filter_register": re.compile(r"\bVue\.filter\s*\("),
    # Object-access filter call sites. Codemods that rewrite the `| filter` pipe
    # routinely leave these untouched, and Vue3 drops `$options.filters` entirely.
    "options_filters_access": re.compile(r"\$options\.filters\b"),
    "slot_scope": re.compile(r"\bslot-scope\b"),
    "slot_attr_legacy": re.compile(r"""(?:^|\s)slot\s*=\s*['"][^'"]+['"]"""),
    "functional_component": re.compile(r"\bfunctional\s*:\s*true\b"),
    "router_add_routes": re.compile(r"\.addRoutes\s*\("),
    "router_wildcard": re.compile(r"path\s*:\s*['\"]\*['\"]"),
    # Router 3 code routinely muffled navigation rejections, either by
    # overwriting the router prototype or by catching and discarding. Router 4
    # has no such prototype and reports failures, so removing the muffler
    # exposes every defect it was hiding — starting on first load.
    "router_error_suppression": re.compile(
        r"\b(?:[A-Za-z_$][\w$]*)?Router\.prototype\.(?:push|replace)\s*=|"
        r"\.(?:push|replace)\s*\([^\n]{0,200}\)\s*\.catch\s*\("
    ),
    # Navigating by name with missing required params is silent in Router 3 and
    # throws in Router 4; each call site must be checked against its route.
    "router_named_target": re.compile(
        r"\.(?:push|replace)\s*\(\s*\{[^}]{0,300}?\bname\s*:"
    ),
    # Trigger/reference slots route their single child through a directive that
    # requires an element-rooted node. A component child keeps build, render and
    # screenshots identical while ref forwarding — and popper positioning — dies.
    # Both the legacy attribute shape and the migrated template shape are
    # candidates whose child root type must be resolved by hand.
    "ui_trigger_slot_target": re.compile(
        r"""<[A-Za-z][\w.-]*\b[^>]{0,300}?\bslot\s*=\s*['"](?:reference|trigger)['"]"""
        r"""|<template\b[^>]{0,160}?(?:#|v-slot:)(?:reference|trigger)\b[^>]{0,160}?>\s*<[A-Za-z][\w.-]*""",
        re.S,
    ),
    # Legacy UI kits accepted CSS class strings as icon identities. Component-
    # based target kits may instead treat that string as a component/tag name;
    # a whitespace-delimited sprite class can then abort mount rather than only
    # lose an icon. Keep this pattern high-confidence: known legacy icon tokens,
    # plus unbound multi-class values on Element-family component tags.
    "kit_icon_class_prop": re.compile(
        r"""
        <(?:(?:el|ep)-[\w-]+|El[A-Z][\w$]*)\b[^>]{0,800}?\b
        (?:
          (?:(?::|v-bind:)icon|icon)\s*=\s*
          (?:"[^"]*(?:sprite-icon|el-icon-)[^"]*"|'[^']*(?:sprite-icon|el-icon-)[^']*')
          |
          (?<![:\w-])icon\s*=\s*
          (?:"[A-Za-z0-9_-]+(?:\s+[A-Za-z0-9_-]+)+"|'[A-Za-z0-9_-]+(?:\s+[A-Za-z0-9_-]+)+')
        )
        """,
        re.S | re.X,
    ),
    # Vue 2 unwrapped a `<template>` carrying no structural directive and
    # rendered its children directly. Vue 3 only treats `template` as an
    # abstract wrapper when it carries v-if/v-else/v-for/v-slot; bare, it
    # compiles to a real `template` element whose children the UA stylesheet
    # hides. Column-0 matches are excluded so the SFC root is not a candidate.
    "lone_template_wrapper": re.compile(r"(?m)^[ \t]+<template\s*>"),
    # CSS that hides or overrides target-kit overlay chrome. Element UI rendered
    # that chrome inside the component subtree; Element Plus teleports it, so any
    # rule anchored on a component-local ancestor stops matching and the chrome
    # the app had suppressed reappears next to the replacement the app drew.
    "kit_chrome_css_suppression": re.compile(
        r"""
        \.(?:el|ep)-(?:dialog|drawer|overlay|popper|popover|tooltip|dropdown
                      |select-dropdown|picker-panel|message-box|notification
                      |image-viewer)
        [\w-]*__[\w-]+
        [^{}]{0,200}\{[^{}]{0,400}?
        (?:display\s*:\s*none|visibility\s*:\s*hidden)
        """,
        re.S | re.X | re.I,
    ),
    # Overlay visibility bindings whose prop identity is per-component in the
    # target kit, and which move in *opposite* directions: Element UI's popover
    # took a bare `v-model` and Element Plus needs `v-model:visible` (argument
    # added), while a dialog/drawer `:visible.sync` becomes a bare `v-model`
    # (argument removed). Neither direction can be inferred from the other.
    "kit_vmodel_prop_identity": re.compile(
        r"""<(?:(?:el|ep)-(?:dialog|drawer|popover|tooltip|popconfirm)
              |El(?:Dialog|Drawer|Popover|Tooltip|Popconfirm))
            \b[^>]{0,400}?\bv-model(?::[\w-]+)?\s*=""",
        re.S | re.X | re.I,
    ),
    # Reaching into a kit's internals by traversal instead of through its public
    # API. The hop count of a `$parent` chain, the shape of a nested `$refs`
    # chain, and the DOM a kit renders are all implementation details that any
    # kit upgrade is free to change — and lazily mounted overlays mean a queried
    # node may not exist at all. Assignments land on an inner instance, or the
    # query returns null, with no build or lint fingerprint.
    "kit_internal_traversal": re.compile(
        r"""
        \$parent\s*\.\s*\$parent
        | \$refs\b[\w$.\[\]'"-]{0,48}\.\s*\$refs\b
        | (?:querySelector(?:All)?|getElementById)\s*\([^)]{0,120}\)\s*\.\s*
          (?:click|focus|classList|value)\b
        | \.\s*classList\s*\.\s*(?:add|remove|toggle)\s*\(
        """,
        re.S | re.X,
    ),
    # Router 3's `router-view` is functional, so a `ref` on it fell through to
    # the matched component. Router 4's RouterView is stateful and keeps the ref
    # for itself, so calling a page method through it throws TypeError.
    "router_view_ref": re.compile(
        r"<(?:router-view|RouterView)\b[^>]{0,200}?\bref\s*=", re.S | re.I
    ),
    # This is only the loader half of the external-global pattern. A runtime
    # assertion candidate is emitted below only when the workspace also polls a
    # bare window/globalThis readiness or instance-registry field.
    "external_script_loader": re.compile(
        r"(?:document\s*\.\s*)?createElement\s*\(\s*['\"]script['\"]\s*\)"
        r"|<script\b[^>]{0,800}?\bsrc\s*=",
        re.I | re.S,
    ),
    "event_bus": re.compile(r"\.\$(?:on|off|once)\s*\("),
    "vue_prototype_assignment": re.compile(
        r"\bVue\.prototype(?:\.\$[A-Za-z_$][\w$]*|\[\s*['\"]\$[A-Za-z_$][\w$]*['\"]\s*\])\s*="
    ),
    "vue_prototype_define_property": re.compile(
        r"\bObject\.defineProperty\s*\(\s*Vue\.prototype\s*,\s*['\"]\$[A-Za-z_$][\w$]*['\"]"
    ),
    "global_properties_assignment": re.compile(
        r"\b[A-Za-z_$][\w$]*\.config\.globalProperties(?:\.\$[A-Za-z_$][\w$]*|\[\s*['\"]\$[A-Za-z_$][\w$]*['\"]\s*\])\s*="
    ),
    # Silent Vue3 breaks with weak or no build/lint fingerprints.
    "native_modifier": re.compile(r"\.native\b"),
    "keycode_modifier": re.compile(
        r"(?:@|v-on:)[\w-]+(?:\.[\w-]+)*\.\d{1,3}\b|\bVue\.config\.keyCodes\b"
    ),
    "model_option": re.compile(r"(?m)^\s*model\s*:\s*\{"),
    "global_component_register": re.compile(r"\bVue\.component\s*\("),
    "global_directive_register": re.compile(r"\bVue\.directive\s*\("),
    "global_mixin_register": re.compile(r"\bVue\.mixin\s*\("),
    "vue_extend": re.compile(r"\bVue\.extend\s*\("),
    "vue_observable": re.compile(r"\bVue\.observable\s*\("),
    "props_data_option": re.compile(r"\bpropsData\b"),
    "transition_component": re.compile(r"<transition(?:-group)?\b"),
    "async_component_legacy": re.compile(r"\bresolve\s*=>\s*require\s*\("),
    "v_for_with_v_if": re.compile(
        r"<[^>]{0,300}?v-for=[^>]{0,300}?v-if=|<[^>]{0,300}?v-if=[^>]{0,300}?v-for=",
        re.S,
    ),
    # Vue 2 `@vue/composition-api` setup context. Vue 3's setup context has
    # attrs/slots/emit/expose only; these fields fail at runtime, not at build.
    "composition_context_removed": re.compile(
        r"\b(?:ctx|context)\s*\.\s*(?:root|parent|listeners|refs)\b"
    ),
}
# Signals whose Vue3 breakage is invisible to build and lint: every hit needs an
# interaction-level or runtime-level assertion of its own, so counts and five
# samples are not enough evidence.
INTERACTION_ASSERTION_SIGNALS = (
    "model_option",
    "native_modifier",
    "keycode_modifier",
    "transition_component",
    # `.sync` is mechanically rewritable to `v-model:<arg>`, but when the bound
    # component belongs to a UI kit that is being replaced in the same upgrade,
    # the argument name must be re-resolved against the target kit's own prop.
    "sync_modifier",
    "options_filters_access",
    # Silence removed rather than introduced: these two are latent defects that
    # the old router hid and the new one reports, so the closure is per call
    # site (which route, which params) and cannot come from a codemod.
    "router_error_suppression",
    "router_named_target",
    # Needs the child's root type resolved against the target kit, which no
    # regex can decide.
    "ui_trigger_slot_target",
    "kit_icon_class_prop",
    # Both need a rendered-output assertion, not a diff review: the wrapper
    # blanks a subtree the screenshot comparison can only catch if the route was
    # reachable, and the suppression rule's survival depends on whether the
    # target kit teleports the node it points at.
    "lone_template_wrapper",
    "kit_chrome_css_suppression",
    # Each needs the target component's own props/emits, the kit's internal tree,
    # or the matched-component identity resolved by hand — no regex decides them.
    "kit_vmodel_prop_identity",
    "kit_internal_traversal",
    "router_view_ref",
    # Synthesized from external_script_loader + EXTERNAL_GLOBAL_READY below.
    "external_global_runtime",
)
INTERACTION_CANDIDATE_CAP = 200
INTERACTION_EXCERPT_LIMIT = 160
EXTERNAL_GLOBAL_READY = re.compile(
    r"\b(?:window|globalThis)\.([A-Za-z_$][\w$]*)\."
    r"(?:Loaded|Instances|ready|isReady)\b"
)
SCRIPT_SETUP_ATTR = re.compile(r"<script\b[^>]*\bsetup\b", re.I)
# Vue Options/Composition setup(props|context) — not editor callbacks like setup(editor)
VUE_SETUP_FN = re.compile(
    r"(?:^|[,\n{])\s*setup\s*\(\s*(?:props|context|ctx)?\s*[,)]",
    re.M,
)
EDITOR_SETUP_FN = re.compile(r"\bsetup\s*\(\s*editor\b", re.I)
PACKAGE_HINT = re.compile(
    r"(?:^|[-_/])(vue2?|plugin|editor|grid|tree|table|widget|component|ui)(?:$|[-_/])",
    re.I,
)
IMPORT_DEFAULT = re.compile(
    r"\bimport\s+(?:type\s+)?([A-Za-z_$][\w$]*)\s+from\s+['\"]([^'\"]+)['\"]"
)
IMPORT_NAMESPACE = re.compile(
    r"\bimport\s+\*\s+as\s+([A-Za-z_$][\w$]*)\s+from\s+['\"]([^'\"]+)['\"]"
)
REQUIRE_BINDING = re.compile(
    r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*require\(\s*['\"]([^'\"]+)['\"]\s*\)"
)
GLOBAL_MOUNT_CONSUMER = re.compile(r"\bthis\.(\$[A-Za-z_$][\w$]*)\b")
NODE_DECLARATION_PATTERN = re.compile(
    r"(?:node-version|NODE_VERSION|FROM\s+node:|setup-node|nodejs_version)",
    re.I,
)
VUE_BUILTIN_INSTANCE_PROPERTIES = {
    "$attrs", "$children", "$data", "$delete", "$destroy", "$el", "$emit",
    "$forceUpdate", "$listeners", "$mount", "$nextTick", "$off", "$on", "$once",
    "$options", "$parent", "$refs", "$root", "$scopedSlots", "$set", "$slots",
    "$watch",
}


def is_related(name: str) -> bool:
    return name in RELATED_NAMES or name.startswith("@vue/") or name.startswith("vue-")


def load_package_json(root: Path) -> dict:
    path = root / "package.json"
    if not path.is_file():
        raise FileNotFoundError(f"package.json not found under {root}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("package.json root must be an object")
    return data


def deps_map(pkg: dict) -> dict[str, str]:
    merged: dict[str, str] = {}
    for key in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
        block = pkg.get(key) or {}
        if isinstance(block, dict):
            merged.update({str(name): str(version) for name, version in block.items()})
    return merged


def node_contract_evidence(root: Path, pkg: dict) -> dict:
    """Collect bounded Node declarations without treating them as build proof."""
    candidates = [
        root / "Dockerfile",
        root / "docker-compose.yml",
        root / "docker-compose.yaml",
        root / ".gitlab-ci.yml",
        root / "azure-pipelines.yml",
        root / "netlify.toml",
        root / "vercel.json",
    ]
    for directory in (root / ".github" / "workflows", root / ".devcontainer"):
        if directory.is_dir():
            candidates.extend(path for path in directory.rglob("*") if path.is_file())
    # Node contracts often live outside root-level fixed names, e.g.
    # deployment/Dockerfile or .cloudbuild/build.yml. Bounded recursive scan.
    ci_file_name = re.compile(r"^(dockerfile|jenkinsfile)", re.I)
    ci_dir_hints = {
        "ci", "cicd", "build", "builds", "deploy", "deployment", "deployments",
        "pipeline", "pipelines", "cloudbuild", "circleci", "docker", "container",
        "containers", "k8s", "kubernetes", "infra",
    }

    def collect_ci_files(directory: Path, depth: int) -> None:
        if depth > 3 or len(candidates) > 400:
            return
        try:
            children = sorted(directory.iterdir(), key=lambda item: item.name.lower())
        except OSError:
            return
        for child in children:
            if child.name in SKIP_DIRS or child.name == ".git":
                continue
            if child.is_dir():
                collect_ci_files(child, depth + 1)
                continue
            if not child.is_file():
                continue
            in_ci_dir = any(
                part.lower().lstrip(".") in ci_dir_hints
                for part in child.relative_to(root).parts[:-1]
            )
            if ci_file_name.match(child.name) or (
                child.name.lower().endswith((".yml", ".yaml")) and in_ci_dir
            ):
                candidates.append(child)

    collect_ci_files(root, 0)
    declarations: list[dict[str, object]] = []
    seen: set[Path] = set()
    for path in candidates:
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        try:
            if path.stat().st_size > 512_000:
                continue
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for line_number, line in enumerate(lines, 1):
            if NODE_DECLARATION_PATTERN.search(line):
                declarations.append(
                    {
                        "path": path.relative_to(root).as_posix(),
                        "line": line_number,
                        "text": line.strip()[:300],
                    }
                )
                if len(declarations) >= 50:
                    break
        if len(declarations) >= 50:
            break
    volta = pkg.get("volta") if isinstance(pkg.get("volta"), dict) else {}
    engines = pkg.get("engines") if isinstance(pkg.get("engines"), dict) else {}
    return {
        "package_json_engines_node": engines.get("node"),
        "package_json_volta_node": volta.get("node"),
        "config_declarations": declarations,
        "known_green_baseline": None,
        "note": "declarations are contract signals; they do not prove a green build",
    }


def read_repo_revision(root: Path) -> str | None:
    """Read the current git HEAD commit by file inspection; never invokes git."""
    current = root
    git_dir: Path | None = None
    for _ in range(4):
        candidate = current / ".git"
        if candidate.is_dir():
            git_dir = candidate
            break
        if candidate.is_file():
            try:
                text = candidate.read_text(encoding="utf-8", errors="ignore").strip()
            except OSError:
                return None
            if text.startswith("gitdir:"):
                git_dir = (current / text.split(":", 1)[1].strip()).resolve()
            break
        if current.parent == current:
            break
        current = current.parent
    if git_dir is None or not git_dir.is_dir():
        return None
    try:
        head = (git_dir / "HEAD").read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        return None
    if not head.startswith("ref:"):
        return head or None
    ref = head.split(":", 1)[1].strip()
    try:
        ref_path = git_dir / ref
        if ref_path.is_file():
            value = ref_path.read_text(encoding="utf-8", errors="ignore").strip()
            return value or None
        packed = git_dir / "packed-refs"
        if packed.is_file():
            for line in packed.read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.endswith(f" {ref}"):
                    return line.split(" ", 1)[0]
    except OSError:
        return None
    return None


def read_browserslist(root: Path, pkg: dict) -> dict:
    """Record the declared browser support floor; resolving targets is Stage B."""
    value = pkg.get("browserslist")
    if isinstance(value, list):
        return {
            "entries": [str(item) for item in value],
            "source": "package.json#browserslist",
        }
    if isinstance(value, dict):
        flat: list[str] = []
        for env_entries in value.values():
            if isinstance(env_entries, list):
                flat.extend(str(item) for item in env_entries)
            elif isinstance(env_entries, str):
                flat.append(env_entries)
        if flat:
            return {"entries": flat, "source": "package.json#browserslist"}
    rc = root / ".browserslistrc"
    if rc.is_file():
        try:
            lines = rc.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            lines = []
        entries = [
            line.strip()
            for line in lines
            if line.strip() and not line.strip().startswith(("#", "["))
        ]
        if entries:
            return {"entries": entries, "source": ".browserslistrc"}
    return {"entries": [], "source": None}


def _extract_pnpm_version(raw_value: str) -> str | None:
    """Normalize a pnpm importer/dependency version entry to a clean version string."""
    val = raw_value.strip().strip("'\"")
    if not val or val.startswith(("link:", "workspace:", "file:", "git+", "http:", "https:")):
        return None
    if "(" in val:
        val = val.split("(", 1)[0].strip()
    if "_" in val:
        val = val.split("_", 1)[0].strip()
    if re.match(r"^\d+\.\d+", val):
        return val
    m_at = re.search(r"@(\d+\.\d+[^:'\"(\s_]*)$", val)
    if m_at:
        return m_at.group(1)
    m_slash = re.search(r"/(\d+\.\d+[^:'\"(\s_]*)$", val)
    if m_slash:
        return m_slash.group(1)
    return None


def _parse_pnpm_dep_groups(block_lines: list[tuple[int, str]], group_indent: int) -> dict[str, str]:
    """Parse dependencies/devDependencies/optionalDependencies from an importer block."""
    resolved: dict[str, str] = {}
    in_group = False
    pkg_indent: int | None = None
    current_pkg: str | None = None
    for indent, stripped in block_lines:
        if indent == group_indent and stripped.endswith(":"):
            group_name = stripped[:-1].strip().strip("'\"")
            in_group = group_name in {"dependencies", "devDependencies", "optionalDependencies"}
            pkg_indent = None
            current_pkg = None
            continue
        if indent <= group_indent:
            in_group = False
            pkg_indent = None
            current_pkg = None
            continue
        if not in_group:
            continue
        if pkg_indent is None or indent == pkg_indent:
            pkg_indent = indent
            current_pkg = None
            if ":" not in stripped:
                continue
            raw_key, raw_rest = stripped.split(":", 1)
            pkg_name = raw_key.strip().strip("'\"")
            rest = raw_rest.strip()
            if not rest:
                current_pkg = pkg_name
            else:
                ver = _extract_pnpm_version(rest)
                if ver and pkg_name not in resolved:
                    resolved[pkg_name] = ver
        elif current_pkg is not None and indent > pkg_indent and ":" in stripped:
            field_key, field_val = stripped.split(":", 1)
            if field_key.strip().strip("'\"") == "version":
                ver = _extract_pnpm_version(field_val)
                if ver and current_pkg not in resolved:
                    resolved[current_pkg] = ver
    return resolved


def _parse_pnpm_importers(text: str) -> dict[str, dict[str, str]]:
    """Extract per-importer resolved versions from pnpm-lock.yaml (v5, v6, and v9)."""
    importers: dict[str, dict[str, str]] = {}
    top_level_lines: list[tuple[int, str]] = []
    in_importers = False
    importer_indent: int | None = None
    current_importer: str | None = None
    current_block: list[tuple[int, str]] = []

    def flush_importer() -> None:
        nonlocal current_importer, current_block
        if current_importer is not None and importer_indent is not None and current_block:
            group_indent = min(ind for ind, _ in current_block)
            importers[current_importer] = _parse_pnpm_dep_groups(current_block, group_indent)
        current_importer = None
        current_block = []

    for raw_line in text.splitlines():
        comment_stripped = re.sub(r"\s+#.*$", "", raw_line)
        stripped = comment_stripped.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(comment_stripped) - len(comment_stripped.lstrip(" "))
        if indent == 0:
            if in_importers:
                flush_importer()
                in_importers = False
            if stripped == "importers:":
                in_importers = True
                importer_indent = None
                continue
        if in_importers:
            if importer_indent is None:
                importer_indent = indent
            if indent == importer_indent and stripped.endswith(":"):
                flush_importer()
                raw_imp = stripped[:-1].strip().strip("'\"")
                norm_imp = raw_imp.replace("\\", "/").strip("/")
                current_importer = "." if norm_imp in ("", ".") else norm_imp
                continue
            if current_importer is not None and indent > importer_indent:
                current_block.append((indent, stripped))
        else:
            top_level_lines.append((indent, stripped))

    if in_importers:
        flush_importer()

    if "." not in importers and top_level_lines:
        root_deps = _parse_pnpm_dep_groups(top_level_lines, 0)
        if root_deps:
            importers["."] = root_deps
    return importers


def pnpm_lock_versions(
    lockfiles: list[str],
    package_names: set[str],
    project_root: Path | None = None,
) -> dict[str, str]:
    """Resolve versions for ``project_root`` from pnpm-lock.yaml (v5, v6, and v9 shapes).

    Prefer the target workspace's ``importers`` entry so sibling workspaces with
    a different major version cannot shadow or poison this workspace's resolution
    based on package entry ordering.
    """
    lock = next((Path(item) for item in lockfiles if Path(item).name == "pnpm-lock.yaml"), None)
    if not lock:
        return {}
    try:
        text = lock.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return {}

    importer_key = "."
    if project_root is not None:
        try:
            rel = project_root.resolve().relative_to(lock.parent.resolve()).as_posix()
            importer_key = "." if rel in ("", ".") else rel.strip("/")
        except ValueError:
            importer_key = "."

    importers = _parse_pnpm_importers(text)
    if importers:
        selected = importers.get(importer_key)
        if selected is None and importer_key != ".":
            selected = importers.get(".")
        if selected is not None:
            return {name: ver for name, ver in selected.items() if name in package_names}
        return {}

    versions: dict[str, str] = {}
    for name in package_names:
        escaped = re.escape(name)
        match = re.search(rf"(?m)^\s*['\"]?/?{escaped}@(\d[^:'\"(\s]*)", text)
        if not match:
            match = re.search(rf"(?m)^\s*['\"]?/{escaped}/(\d[^:_'\"\s]*)", text)
        if match:
            versions[name] = match.group(1)
    return versions


def yarn_lock_versions(lockfiles: list[str], package_names: set[str]) -> dict[str, str]:
    """Best-effort resolved versions from yarn.lock (classic and berry shapes)."""
    lock = next((Path(item) for item in lockfiles if Path(item).name == "yarn.lock"), None)
    if not lock:
        return {}
    try:
        text = lock.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return {}
    versions: dict[str, str] = {}
    for name in package_names:
        escaped = re.escape(name)
        match = re.search(
            rf"(?ms)^\"?{escaped}@[^\n]*:\r?\n(?:[ \t]+[^\n]*\n)*?[ \t]+version:?\s*\"?([0-9][^\s\"]*)\"?",
            text,
        )
        if match:
            versions[name] = match.group(1)
    return versions


def build_entry_evidence(root: Path, source_roots: list[Path]) -> dict:
    """List multi-entry build candidates that drive Vite input mapping and G9 samples."""
    vue_config = root / "vue.config.js"
    pages_configured = False
    if vue_config.is_file():
        try:
            pages_configured = bool(
                re.search(
                    r"(?m)^\s*pages\s*:",
                    vue_config.read_text(encoding="utf-8", errors="ignore"),
                )
            )
        except OSError:
            pass
    html_files: list[str] = []
    public = root / "public"
    if public.is_dir():
        html_files = sorted(
            path.relative_to(root).as_posix() for path in public.rglob("*.html")
        )[:20]
    entry_files: list[str] = []
    for source_root in source_roots:
        for pattern in ("main*.js", "main*.ts"):
            entry_files.extend(
                path.relative_to(root).as_posix()
                for path in source_root.rglob(pattern)
                if not _path_is_skipped(path, root)
            )
    return {
        "vue_config_pages_detected": pages_configured,
        "public_html_files": html_files,
        "entry_file_candidates": sorted(set(entry_files))[:20],
        "note": "multi-entry evidence for build input mapping; not a build proof",
    }


def major_from_spec(spec: str) -> int | None:
    """Extract a numeric major without lexicographic version comparisons."""
    match = re.search(r"(?<!\d)(\d+)(?:\.\d+)?", spec)
    return int(match.group(1)) if match else None


def _string_vue_major(major: int | None) -> str | None:
    return str(major) if major is not None else None


def classify_vue3_readiness(name: str, spec: str) -> str:
    major = major_from_spec(spec)
    if name in REPLACE_ON_SIGHT:
        return "replace"
    if name in {
        "@toast-ui/editor", "quill", "wangeditor",
        "echarts", "xlsx", "normalize.css", "sortablejs", "file-saver",
        "jszip", "codemirror", "dropzone", "driver.js", "nprogress",
    }:
        # Framework-agnostic or CSS/reset utilities: still surface for regression.
        return "unknown"
    minimum_majors = {
        "vue": 3,
        "vue-router": 4,
        "vuex": 4,
        "pinia": 2,
        "element-plus": 1,
        "ant-design-vue": 2,
        "vuetify": 3,
        "vant": 3,
        "vue-i18n": 9,
        "@vue/test-utils": 2,
        "@vue/compiler-sfc": 3,
        "@vue/compat": 3,
        "@vue/cli-service": 5,
        "@vitejs/plugin-vue": 1,
        "vite": 2,
        "eslint-plugin-vue": 7,
        "vuedraggable": 4,
        "vue-draggable-next": 2,
    }
    minimum = minimum_majors.get(name)
    if minimum is None or major is None:
        return "unknown"
    return "ready" if major >= minimum else "needs-major"


def count_composition_setup(text: str, relative: str) -> int:
    """Count likely Vue Composition/Options setup usage; skip editor callbacks."""
    count = 0
    if relative.endswith(".vue") and SCRIPT_SETUP_ATTR.search(text):
        count += 1
    for match in VUE_SETUP_FN.finditer(text):
        window = text[match.start() : match.start() + 48]
        if EDITOR_SETUP_FN.search(window):
            continue
        # TinyMCE / toast-ui paths often use setup(editor); already skipped above.
        if "tinymce" in relative.lower() and "props" not in window and "context" not in window:
            continue
        count += 1
    return count


def _path_is_skipped(path: Path, root: Path) -> bool:
    """Skip generated directories by their path relative to the project root.

    ``path.parts`` includes the absolute prefix, so a checkout under a parent
    named ``build`` or ``dist`` would otherwise hide every source file.
    """
    try:
        relative = path.resolve().relative_to(root.resolve())
    except ValueError:
        return True
    return any(part in SKIP_DIRS for part in relative.parts)


def find_lockfiles(root: Path) -> list[str]:
    """Find lockfiles from the project root up to and including its git root.

    Nearest lockfiles come first. Stop at ``.git`` and climb at most four
    parents, so a checkout under a deep temp or home directory does not adopt
    an unrelated ``package-lock.json``. A lockfile outside the git repository
    is not this workspace's lock.
    """
    found: list[str] = []
    current = root.resolve()
    for _ in range(4):
        for name in LOCK_NAMES:
            candidate = current / name
            if candidate.is_file():
                found.append(str(candidate.resolve()))
        if (current / ".git").exists():
            break
        parent = current.parent
        if parent == current or parent.drive != root.resolve().drive:
            break
        current = parent

    def distance(item: str) -> tuple[int, str]:
        parent = Path(item).parent
        try:
            return (len(parent.relative_to(root.resolve()).parts), item)
        except ValueError:
            return (10_000, item)

    return sorted(set(found), key=distance)


def _npm_lock_version(
    packages: dict, name: str, project_root: Path, lock_root: Path
) -> str | None:
    """Prefer this package's own ``node_modules/<name>``, then the hoisted root.

    ``node_modules/<dep>/node_modules/<name>`` is that dependency's copy. It
    must not replace the version this package resolves.
    """
    suffix = f"node_modules/{name}"
    try:
        relative = project_root.resolve().relative_to(lock_root.resolve()).as_posix()
    except ValueError:
        relative = ""
    if relative == ".":
        relative = ""
    direct = f"{relative}/{suffix}" if relative else suffix
    hoisted = suffix
    direct_version: str | None = None
    hoisted_version: str | None = None
    for key, meta in packages.items():
        if not isinstance(meta, dict) or not meta.get("version"):
            continue
        normalized = str(key).replace("\\", "/").lstrip("./")
        version = str(meta["version"])
        if normalized == direct:
            direct_version = version
        elif relative and normalized == hoisted:
            hoisted_version = version
    if direct_version is not None:
        return direct_version
    return hoisted_version


def package_lock_versions(
    lockfiles: list[str], package_names: set[str], project_root: Path
) -> dict[str, str]:
    lock = next((Path(item) for item in lockfiles if Path(item).name == "package-lock.json"), None)
    if not lock:
        return {}
    try:
        data = json.loads(lock.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    versions: dict[str, str] = {}
    packages = data.get("packages") if isinstance(data, dict) else None
    if isinstance(packages, dict):
        for name in package_names:
            version = _npm_lock_version(packages, name, project_root, lock.parent)
            if version:
                versions[name] = version
    dependencies = data.get("dependencies") if isinstance(data, dict) else None
    if isinstance(dependencies, dict):
        for name in package_names:
            meta = dependencies.get(name)
            if name not in versions and isinstance(meta, dict) and meta.get("version"):
                versions[name] = str(meta["version"])
    return versions


def reconcile_resolved_versions(
    resolved: dict[str, str], declared: dict[str, str]
) -> tuple[dict[str, str], list[str]]:
    """Drop lock records whose major disagrees with package.json.

    A root lock can legally contain another workspace's Vue. Using that record
    as this package's resolved version relabels a Vue 2 workspace as Vue 3.
    """
    kept: dict[str, str] = {}
    errors: list[str] = []
    for name, version in resolved.items():
        spec = declared.get(name, "")
        declared_major = major_from_spec(spec) if spec else None
        resolved_major = major_from_spec(version)
        if (
            declared_major is not None
            and resolved_major is not None
            and declared_major != resolved_major
        ):
            errors.append(f"major-mismatch:{name}")
            continue
        kept[name] = version
    return kept, errors


def lockfile_digests(lockfiles: list[str]) -> dict[str, str]:
    """sha256 per lockfile so downstream staleness checks share one digest definition."""
    digests: dict[str, str] = {}
    for item in lockfiles:
        path = Path(item)
        try:
            digests[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            digests[path.name] = "unreadable"
    return digests


def assess_lockfiles(lockfiles: list[str]) -> dict:
    """Return a conservative, machine-readable lockfile state."""
    if not lockfiles:
        return {"status": "absent", "errors": []}
    errors: list[str] = []
    for item in lockfiles:
        path = Path(item)
        try:
            if path.stat().st_size == 0:
                errors.append(f"empty:{path}")
                continue
            if path.name == "package-lock.json":
                data = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    errors.append(f"invalid-root:{path}")
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            errors.append(f"unparsed:{path}:{type(exc).__name__}")
    return {"status": "unparsed" if errors else "present", "errors": errors}


def package_peer_vue_specs(
    root: Path, lockfiles: list[str], package_names: set[str]
) -> dict[str, str]:
    """Read Vue peer ranges from package-lock metadata or installed packages."""
    specs: dict[str, str] = {}
    lock = next((Path(item) for item in lockfiles if Path(item).name == "package-lock.json"), None)
    if lock:
        try:
            data = json.loads(lock.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            data = {}
        packages = data.get("packages") if isinstance(data, dict) else None
        if isinstance(packages, dict):
            for name in package_names:
                meta = packages.get(f"node_modules/{name}")
                peers = meta.get("peerDependencies") if isinstance(meta, dict) else None
                if isinstance(peers, dict) and peers.get("vue"):
                    specs[name] = str(peers["vue"])
    modules_root = root / "node_modules"
    for name in package_names - specs.keys():
        manifest = modules_root.joinpath(*name.split("/"), "package.json")
        try:
            meta = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        peers = meta.get("peerDependencies") if isinstance(meta, dict) else None
        if isinstance(peers, dict) and peers.get("vue"):
            specs[name] = str(peers["vue"])
    return specs


def package_name_from_specifier(specifier: str) -> str | None:
    if not specifier or specifier.startswith((".", "/", "#")):
        return None
    parts = specifier.split("/")
    if specifier.startswith("@"):
        return "/".join(parts[:2]) if len(parts) >= 2 else None
    return parts[0]


def _append_sample(target: dict[str, list[str]], key: str, relative: str) -> None:
    bucket = target.setdefault(key, [])
    if relative not in bucket and len(bucket) < 5:
        bucket.append(relative)


def _match_excerpt(text: str, start: int, limit: int = INTERACTION_EXCERPT_LIMIT) -> str:
    """Return the trimmed source line containing ``start``, bounded to ``limit``."""
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", start)
    if line_end == -1:
        line_end = len(text)
    excerpt = text[line_start:line_end].strip()
    if len(excerpt) > limit:
        return excerpt[: limit - 1] + "…"
    return excerpt


def discover_source_roots(root: Path) -> list[Path]:
    """Discover bounded sibling source roots used by multi-page Vue workspaces.

    Vue CLI projects commonly keep additional entries in top-level directories
    such as ``src.mobile``. Scanning only ``src`` silently drops an entire build
    surface, while recursively scanning the repository pulls in vendored assets.
    Restrict discovery to conventional top-level ``src`` variants.
    """
    candidates = []
    try:
        children = sorted(root.iterdir(), key=lambda item: item.name.lower())
    except OSError:
        return candidates
    for child in children:
        if not child.is_dir():
            continue
        name = child.name
        if name == "src" or name.startswith(("src.", "src-", "src_")):
            candidates.append(child)
    return candidates


def iter_build_signals(path: Path, text: str, *, is_config: bool) -> Iterator[str]:
    if path.suffix.lower() in {".html", ".vue"}:
        scripts = (m[1] for m in INLINE_SCRIPT.finditer(text) if m[1] is not None)
    else:
        scripts = (text,)
    for script in scripts:
        for match in BUILD_SIGNAL.finditer(script):
            signal = match.lastgroup
            if signal is None:
                continue
            if is_config and signal in {"source_cjs_export", "webpack_require_context"}:
                continue
            yield signal


def scan_source(
    root: Path,
    source_roots: list[Path] | None = None,
    max_files: int = 5000,
    max_bytes: int = 1_000_000,
) -> dict:
    signal_keys = list(SOURCE_PATTERNS) + ["composition_setup", "external_global_runtime"]
    counts: Counter[str] = Counter()
    samples: dict[str, list[str]] = {key: [] for key in signal_keys}
    scanned_files = 0
    skipped_large = 0
    truncated = False
    plugin_packages: dict[str, list[str]] = {}
    legacy_definitions: dict[str, list[str]] = {}
    vue3_definitions: dict[str, list[str]] = {}
    consumers: dict[str, list[str]] = {}
    candidates: list[dict[str, object]] = []
    candidate_total: Counter[str] = Counter()
    candidate_emitted: Counter[str] = Counter()
    candidate_truncated_signals: set[str] = set()
    external_ready_rows: list[dict[str, object]] = []
    roots = source_roots if source_roots is not None else discover_source_roots(root)
    configs = (root / name for name in sorted(BUILD_CONFIG_NAMES))
    source_files = (path for source_root in roots for path in source_root.rglob("*"))
    for path in chain(configs, source_files):
        is_config = path.name in BUILD_CONFIG_NAMES
        if not is_config and path.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        if not path.is_file() or _path_is_skipped(path, root):
            continue
        # Root configs have a fixed allowlist and their own size bound. Keep
        # the source-file counter and budget comparable with earlier profiles.
        in_source_tree = path.parent != root
        if in_source_tree and scanned_files >= max_files:
            truncated = True
            break
        try:
            if path.stat().st_size > max_bytes:
                skipped_large += 1
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if in_source_tree:
            scanned_files += 1
        relative = path.relative_to(root).as_posix()
        for signal in iter_build_signals(path, text, is_config=is_config):
            counts[signal] += 1
            _append_sample(samples, signal, relative)
        if is_config:
            continue
        bindings: dict[str, str] = {}
        for pattern in (IMPORT_DEFAULT, IMPORT_NAMESPACE, REQUIRE_BINDING):
            for match in pattern.finditer(text):
                package = package_name_from_specifier(match.group(2))
                if package:
                    bindings[match.group(1)] = package
        vue_bindings = {"Vue"}
        vue_bindings.update(binding for binding, package in bindings.items() if package == "vue")
        for vue_binding in vue_bindings:
            for match in re.finditer(
                rf"\b{re.escape(vue_binding)}\.use\s*\(\s*([A-Za-z_$][\w$]*)",
                text,
            ):
                package = bindings.get(match.group(1))
                if package and package != "vue":
                    _append_sample(plugin_packages, package, relative)
            definition_patterns = (
                re.compile(
                    rf"\b{re.escape(vue_binding)}\.prototype\.(\$[A-Za-z_$][\w$]*)\s*="
                ),
                re.compile(
                    rf"\b{re.escape(vue_binding)}\.prototype\[\s*['\"](\$[A-Za-z_$][\w$]*)['\"]\s*\]\s*="
                ),
                re.compile(
                    rf"\bObject\.defineProperty\s*\(\s*{re.escape(vue_binding)}\.prototype\s*,\s*['\"](\$[A-Za-z_$][\w$]*)['\"]"
                ),
            )
            for pattern in definition_patterns:
                for match in pattern.finditer(text):
                    _append_sample(legacy_definitions, match.group(1), relative)
        for match in re.finditer(
            r"\b[A-Za-z_$][\w$]*\.config\.globalProperties\.(\$[A-Za-z_$][\w$]*)\s*=",
            text,
        ):
            _append_sample(vue3_definitions, match.group(1), relative)
        for match in GLOBAL_MOUNT_CONSUMER.finditer(text):
            name = match.group(1)
            if name not in VUE_BUILTIN_INSTANCE_PROPERTIES:
                _append_sample(consumers, name, relative)
        for key, pattern in SOURCE_PATTERNS.items():
            matches = list(pattern.finditer(text))
            if matches:
                counts[key] += len(matches)
                if len(samples[key]) < 5:
                    samples[key].append(relative)
                if key in INTERACTION_ASSERTION_SIGNALS:
                    candidate_total[key] += len(matches)
                    for match in matches:
                        if candidate_emitted[key] >= INTERACTION_CANDIDATE_CAP:
                            candidate_truncated_signals.add(key)
                            continue
                        candidates.append({
                            "signal": key,
                            "file": relative,
                            "line": text.count("\n", 0, match.start()) + 1,
                            "match": _match_excerpt(text, match.start()),
                        })
                        candidate_emitted[key] += 1
        for match in EXTERNAL_GLOBAL_READY.finditer(text):
            external_ready_rows.append({
                "signal": "external_global_runtime",
                "file": relative,
                "line": text.count("\n", 0, match.start()) + 1,
                "match": _match_excerpt(text, match.start()),
            })
        setup_hits = count_composition_setup(text, relative)
        if setup_hits:
            counts["composition_setup"] += setup_hits
            if len(samples["composition_setup"]) < 5:
                samples["composition_setup"].append(relative)
    # Bare globals are high-noise in isolation. Emit the mandatory runtime
    # closure only when the workspace also contains an external script loader.
    if counts.get("external_script_loader") and external_ready_rows:
        counts["external_global_runtime"] = len(external_ready_rows)
        for row in external_ready_rows:
            if len(samples["external_global_runtime"]) < 5:
                relative = str(row["file"])
                if relative not in samples["external_global_runtime"]:
                    samples["external_global_runtime"].append(relative)
            candidate_total["external_global_runtime"] += 1
            if candidate_emitted["external_global_runtime"] >= INTERACTION_CANDIDATE_CAP:
                candidate_truncated_signals.add("external_global_runtime")
                continue
            candidates.append(row)
            candidate_emitted["external_global_runtime"] += 1
    mount_names = sorted(set(legacy_definitions) | set(vue3_definitions) | set(consumers))
    global_mounts = {
        name: {
            "legacy_definition_samples": legacy_definitions.get(name, []),
            "vue3_definition_samples": vue3_definitions.get(name, []),
            "consumer_samples": consumers.get(name, []),
            "unresolved_consumer": bool(consumers.get(name))
            and not bool(legacy_definitions.get(name) or vue3_definitions.get(name)),
        }
        for name in mount_names
    }
    return {
        "scanned_files": scanned_files,
        "skipped_large_files": skipped_large,
        "truncated": truncated,
        "signals": dict(sorted(counts.items())),
        "samples": {key: value for key, value in samples.items() if value},
        "vue_plugin_packages": dict(sorted(plugin_packages.items())),
        "global_mounts": global_mounts,
        "interaction_assertion_candidates": {
            "cap": INTERACTION_CANDIDATE_CAP,
            "cap_scope": "per-signal",
            "truncated": bool(candidate_truncated_signals),
            "truncated_signals": sorted(candidate_truncated_signals),
            "total_hits_by_signal": dict(sorted(candidate_total.items())),
            "emitted_rows_by_signal": dict(sorted(candidate_emitted.items())),
            "rows": sorted(
                candidates,
                key=lambda row: (row["file"], row["line"], row["signal"]),
            ),
        },
    }


def profile(root: Path) -> dict:
    pkg = load_package_json(root)
    deps = deps_map(pkg)
    lockfiles = find_lockfiles(root)
    lockfile_state = assess_lockfiles(lockfiles)
    resolved = package_lock_versions(lockfiles, set(deps), root)
    resolved_source = "package-lock.json" if resolved else None
    if not resolved:
        resolved = pnpm_lock_versions(lockfiles, set(deps), root)
        resolved_source = "pnpm-lock.yaml" if resolved else None
    if not resolved:
        resolved = yarn_lock_versions(lockfiles, set(deps))
        resolved_source = "yarn.lock" if resolved else None
    resolved, mismatch_errors = reconcile_resolved_versions(resolved, deps)
    if mismatch_errors:
        lockfile_state = {
            "status": "unparsed" if lockfile_state["status"] == "present" else lockfile_state["status"],
            "errors": list(lockfile_state["errors"]) + mismatch_errors,
        }
        if not resolved:
            resolved_source = None
    peer_vue_specs = package_peer_vue_specs(root, lockfiles, set(deps))
    source_roots = discover_source_roots(root)
    scan_roots = list(source_roots)
    public_root = root / "public"
    if public_root.is_dir():
        # Static HTML is a common loader surface for bare window globals. Keep
        # it out of source_roots/build-entry semantics while including it in the
        # bounded impact scan.
        scan_roots.append(public_root)
    source_impact = scan_source(root, scan_roots)
    related = {}
    for name, spec in sorted(deps.items()):
        candidate_reasons: list[str] = []
        if is_related(name):
            candidate_reasons.append("known-vue-package")
        if PACKAGE_HINT.search(name):
            candidate_reasons.append("package-name-heuristic")
        if name in peer_vue_specs:
            candidate_reasons.append(f"peerDependencies.vue={peer_vue_specs[name]}")
        if name in source_impact["vue_plugin_packages"]:
            candidate_reasons.append("registered-via-Vue.use")
        if not candidate_reasons:
            continue
        effective = resolved.get(name, spec)
        related[name] = {
            "declared_version": spec,
            "resolved_version": resolved.get(name),
            "readiness": classify_vue3_readiness(name, effective),
            "candidate_reasons": candidate_reasons,
            "classification_basis": (
                "minimum-compatible-major; verify selected target version from official sources"
                if is_related(name)
                else "candidate-only; verify Vue3 support, maintenance status, and replacement"
            ),
        }
    vue_spec = deps.get("vue", "")
    scripts = json.dumps(pkg.get("scripts") or {})
    if "vite" in deps or re.search(r"\bvite\b", scripts):
        builder = "vite-vue2" if "vite-plugin-vue2" in deps else "vite"
    elif "@vue/cli-service" in deps or "vue-cli-service" in scripts:
        builder = "vue-cli"
    elif "webpack" in deps:
        builder = "webpack-custom"
    else:
        builder = "unknown"
    package_manager = pkg.get("packageManager")
    volta = pkg.get("volta") if isinstance(pkg.get("volta"), dict) else {}
    ui_stacks = [
        name
        for name in ("element-ui", "element-plus", "ant-design-vue", "vuetify", "vant")
        if name in deps
    ]
    browserslist_info = read_browserslist(root, pkg)
    return {
        "project_root": str(root.resolve()),
        "profile_as_of": date.today().isoformat(),
        "repo_revision": read_repo_revision(root),
        "package_name": pkg.get("name"),
        "package_manager_pin": package_manager,
        "node_pins": {
            "engines": (pkg.get("engines") or {}).get("node"),
            "volta": volta.get("node"),
            ".nvmrc": (root / ".nvmrc").read_text(encoding="utf-8").strip() if (root / ".nvmrc").is_file() else None,
            ".node-version": (root / ".node-version").read_text(encoding="utf-8").strip() if (root / ".node-version").is_file() else None,
        },
        "node_contract_evidence": node_contract_evidence(root, pkg),
        "vue_version_spec": vue_spec or None,
        # Contract: string major ("2" / "3"), never int — matches dual-entry schema.
        "vue_major": _string_vue_major(
            major_from_spec(resolved.get("vue", vue_spec)) if vue_spec else None
        ),
        "builder": builder,
        "has_typescript": bool(deps.get("typescript") or (root / "tsconfig.json").is_file()),
        "store": "both" if "vuex" in deps and "pinia" in deps else "vuex" if "vuex" in deps else "pinia" if "pinia" in deps else "none",
        "ui_stack": ui_stacks[0] if ui_stacks else "none",
        "ui_stacks": ui_stacks,
        "source_roots": [path.relative_to(root).as_posix() for path in source_roots],
        "composition_bridge": "@vue/composition-api" in deps,
        "lockfiles": lockfiles,
        "lockfile_status": lockfile_state["status"],
        "lockfile_errors": lockfile_state["errors"],
        "lockfile_digests": lockfile_digests(lockfiles),
        "resolved_versions_source": resolved_source,
        "browserslist": browserslist_info["entries"],
        "browserslist_source": browserslist_info["source"],
        "build_entries": build_entry_evidence(root, source_roots),
        "related_packages": related,
        "source_impact_signals": source_impact,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--output",
        type=Path,
        help="explicit UTF-8 JSON artifact path; omitted means no filesystem writes",
    )
    args = parser.parse_args()
    root = args.project_root.resolve()
    try:
        data = profile(root)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 4
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"invalid package.json: {exc}", file=sys.stderr)
        return 3
    rendered = json.dumps(data, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    if args.json:
        print(rendered)
    else:
        print(f"workspace: {data['package_name']} @ {data['project_root']}")
        print(f"vue: {data['vue_version_spec']} (major={data['vue_major']})")
        print(f"builder: {data['builder']} store: {data['store']} ui: {data['ui_stack']}")
        print(
            f"locks: {len(data['lockfiles'])} ({data['lockfile_status']}) "
            f"source files: {data['source_impact_signals']['scanned_files']}"
        )
        interaction = data["source_impact_signals"]["interaction_assertion_candidates"]
        print(
            f"interaction assertion candidates: {len(interaction['rows'])}"
            + (" (truncated)" if interaction["truncated"] else "")
        )
        for name, meta in data["related_packages"].items():
            shown = meta["resolved_version"] or meta["declared_version"]
            print(f"  - {name}@{shown} [{meta['readiness']}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
