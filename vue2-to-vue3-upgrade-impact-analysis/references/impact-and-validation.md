# Impact and validation

## Evidence priority

1. Lockfile + `package.json` declared versions (fact). Record the scanner's
   `lockfile_status: present|absent|unparsed` in §1. Anything except `present`
   keeps `batch_implementation_gate=frozen` (still not a preflight hard block).
2. Config presence (`vue.config.js`, `vite.config.*`, babel, eslint)
3. Bounded source search via `profile_inventory.py`: filters / `Vue.filter`,
   `$listeners`, `.sync`, `new Vue(`, `Vue.use`, `slot-scope` / legacy `slot=`,
   event bus, router `addRoutes` / `*`, lifecycle destroy hooks,
   `Vue.prototype.$*` definitions/consumers, `globalProperties`, packages
   registered through `Vue.use`, and the silent-break family: `.native` /
   keyCode modifiers, component `model:` option, `Vue.component` /
   `Vue.directive` / `Vue.mixin` global registration, `Vue.extend` /
   `Vue.observable` / `propsData`, `<transition>` usage, AMD-style async
   component factories, same-element `v-for`+`v-if`, `$options.filters` object
   access, bare `<template>` wrappers, CSS that suppresses target-kit overlay
   chrome, the runtime-lane family (`module.exports` / `exports.x` inside
   source, `require.context`), `composition_context_removed`
   (`ctx.root` / `ctx.parent` / `ctx.listeners` / `ctx.refs`),
   `umd_library_export` (`libraryTarget: 'umd'` only), `qiankun_loader`, and
   `vite_plugin_qiankun`. Root Vue CLI, Vite and webpack configs also supply
   UMD and qiankun samples. Follow the active build script for custom config
   paths. Weigh confirmed runtime and output requirements when choosing the
   build axis (`subsystem-inventory.md`, “Builder-selection evidence”).
   Also complete §10
   `人工补搜检查` for residual gaps
   and non-`vue-*` blockers (`tui-editor`, internal plugins, editors, etc.).

   **Interaction assertion candidates:** counts plus five samples per signal are
   not a closure.    `source_impact_signals.interaction_assertion_candidates`
   locates every `model_option`, `native_modifier`, `keycode_modifier`,
   `transition_component`, `sync_modifier`, `options_filters_access`,
   `router_error_suppression` and `router_named_target` hit
   plus `kit_icon_class_prop`, `lone_template_wrapper`,
   `kit_chrome_css_suppression` and correlated `external_global_runtime` hits
   with file, line and excerpt, bounded by its own
   per-signal `cap`, `truncated_signals`, and hit/emitted counts (separate from
   the file-scan `truncated`). Each
   row needs an interaction-level check named in §8; `truncated: true` means the
   list is incomplete and must be re-scanned before it is treated as complete.
   Sequencing and atomicity for these rows:
   `implementation-sequencing-constraints.md`.

   **Silent-break rule:** `model_option` hits must be split into live options
   (a parent consumes the component via `v-model` — Vue3 silently rebinds to
   `modelValue` and the write-back chain goes dead; mark blocker) and dead
   options (parents bind the prop explicitly; low). `.native`, transition
   class renames, missing `emits`, `v-bind` order, watch-on-array and mixin
   data shallow merge all keep build and lint green — they must be closed by
   the fixed §10 rows plus interaction-level validations named in §8, never
   by "build passed".

   **`.sync` carries a prop name, not just a syntax.** `:p.sync="x"` →
   `v-model:p="x"` is the correct Vue3 rewrite and is safe when the component is
   your own. It is **not** safe when the component belongs to a UI kit that this
   same upgrade replaces: the rewrite preserves the argument `p`, which is the
   *old* kit's prop name. Whether that is right depends entirely on the target
   component — the new kit may have kept the name, renamed it, or dropped the
   argument in favor of a bare `v-model`. The rewritten binding compiles, lints
   and builds clean either way while possibly writing to a prop nothing reads —
   and because such components usually gate a subtree, the visible symptom is a
   child that never mounts and a `$refs` lookup that returns `undefined`, far
   from the binding. Split `sync_modifier` hits by whether the target is a
   first-party component or a kit component under replacement, and resolve the
   kit ones **per component** against the target kit's own props/emits before
   naming the assertion. Do not carry a conclusion from one overlay component to
   another: see the overlay prop-identity entry under `ui_behavior_contract`,
   where the two Element families move in opposite directions.

   **`$options.filters` is a second call shape.** Codemods rewrite the template
   pipe `{{ x | f }}` and routinely leave `this.$options.filters.f(x)` alone;
   Vue3 removes the entry altogether, so those sites throw at runtime with no
   static fingerprint. Treat pipe rewrites and object-access rewrites as two
   separate closures.

   **A bare `<template>` stops being an abstract wrapper.** Vue 2's codegen
   unwrapped any `<template>` that carried no slot target and emitted its
   children directly, so wrapping a panel body in a plain `<template>` was a
   free grouping device. Vue 3 classifies `template` as an abstract wrapper
   **only** when it carries `v-if` / `v-else` / `v-else-if` / `v-for` /
   `v-slot`; bare, it is an ordinary element and compiles to
   `createElementVNode("template", …)`. The children then mount into a real
   `<template>` element, which the UA stylesheet renders `display: none` — an
   entire section of the page silently blanks with no error, no warning, and no
   diff in the emitted component tree. It survives every codemod because the
   markup is valid in both majors, and it survives a screenshot comparison
   whenever the affected route was only reached at `component-shell`. Two
   properties make it cheap to close: `lone_template_wrapper` locates every
   indented no-attribute `<template>` (the SFC root sits at column 0 and is
   excluded), and `eslint-plugin-vue`'s `vue/no-lone-template` reports the same
   shape, so name a **static** validation for this row rather than resting on a
   rendered check. Hits in `.html` files may legitimately be native
   web-component templates; resolve those, do not assume them.

   **The mount container is no longer replaced, so its selector matches
   twice.** Vue 2's `el` / `$mount` replaced the host element with the rendered
   root; Vue 3's `mount()` renders **into** the container and leaves it in
   place. When `index.html` carries `<div id="app">` and the root SFC's own root
   element also carries `id="app"` — the overwhelmingly common Vue CLI shape —
   the upgraded DOM contains both, nested. This is not only the selector shift
   noted under `ui_visual_risk`: every global rule on that selector now applies
   **twice**, so `#app { padding-top: … }` doubles the offset, borders and
   backgrounds stack, and `min-height` compounds. The duplicate `id` also makes
   `document.getElementById` resolve to the outer element. Compare the mount
   selector in the HTML entry against the root component's root element
   attributes and record the collision; the fix is a decision (drop one side)
   and belongs in the packet, not in the implementer's judgment.

   **A UI-kit icon prop can turn a CSS class into a tag identity.** Legacy kits
   accepted font/sprite class strings (`el-icon-*`, `sprite-icon ...`) on
   `icon`; component-based target kits commonly require a Component instead.
   Depending on the exact target implementation, the old value either becomes
   a silent missing icon or is passed to DOM creation as a tag name. A
   whitespace-delimited class string is then capable of throwing during mount
   and blanking the route. Resolve severity against the selected target-kit
   version; never downgrade a proven mount throw to visual polish. Every
   `kit_icon_class_prop` row needs a render/interaction assertion after its prop
   is rewritten to a component, icon slot, or wrapper component. Identifier
   bindings the scanner cannot classify remain a §10 manual lookup.

   **Silence can also break in the other direction.** The family above is about
   working code going quiet. The inverse is code that was *already* wrong and was
   being muffled, where the upgrade removes the muffler and a latent defect
   becomes a hard failure on first load. Two router shapes carry it, and the
   `router_error_suppression` / `router_named_target` candidates locate them:

   - **A prototype patch that swallows navigation rejections.** The Router 3 era
     answer to redundant-navigation noise was to overwrite
     `VueRouter.prototype.push/replace` with a version that catches and discards
     the rejection. Router 4 has no such prototype to overwrite, so the patch
     silently stops applying — every rejection the app was throwing away for
     years now surfaces at once. The same applies to any `.catch(() => {})` on a
     navigation call. Inventory the patch *and* what it was hiding; deleting the
     patch is a one-line change whose blast radius is the entire route table.
   - **Required params are validated instead of ignored.** Navigating by name
     without the params the path pattern requires is silent in Router 3 and
     **throws** in Router 4. Combined with the swallowing patch above, such a
     call can have been broken since the day it was written, and it typically
     sits in app bootstrap, so the first symptom after cutover is a blank page
     rather than a broken link. Every name-target `push`/`replace` needs its
     params checked against the route definition — this is a per-call-site
     closure, not a codemod.

   **History mode is a migration decision, not a default.** Router 3's `mode`
   defaults to `'hash'`, so a project that never set `mode` is a hash project.
   Router 4 has no default: the history implementation is an explicit argument,
   and picking `createWebHistory` converts a working hash app to path routing.
   Record each entry's *current* mode as evidence and carry it forward
   (`createWebHashHistory` for hash); moving to path routing is a separate
   decision that needs a server rewrite rule. This is load-bearing for
   multi-page workspaces: a URL like `/app/report.html?token=…#/detail` keeps its
   entry filename and query in the fragment, but under path routing the router
   owns the pathname, so the first `push`/`replace` rewrites `report.html` away
   and the query with it. The page then 404s or silently loads a different entry.
   Assert after navigation that the pathname still ends in the expected `*.html`
   and the query survives — a build and a dev-server boot both pass while this is
   broken.

   **A `ref` on `router-view` changes owner.** Router 3's `router-view` is a
   functional component, so `<router-view ref="page">` put the ref on the
   *matched* component and parent pages called its methods directly. Router 4's
   `RouterView` is a stateful component and keeps the ref for itself, so the same
   call throws `TypeError: … is not a function`. Nothing in the template changes
   and no codemod flags it. `router_view_ref` locates the sites; the closure is
   the `v-slot="{ Component }"` form with the ref moved onto the rendered
   component, plus an assertion that the parent can still reach the page method.
4. Official docs URLs for the exact interval / library major — start from
   `official-docs-index.md` (EOL + canonical hubs + high-signal checklist), then
   fetch the linked page; do not invent breaks from memory. The static checklist
   gives candidates; each one is closed by an interaction assertion, because a
   direct upgrade has no runtime layer that reports leftovers
5. Inference — label explicitly

**Installed target major vs migration document.** A doc URL pins the interval
being crossed; it never pins what `npm i <pkg>` resolves to. Every package the
implementation stage will install needs its target major resolved from registry
metadata at `evidence_as_of` and written into the packet, and any gap between
that major and the migration-guide interval is written down in §7. Rules
and the `peer_conflicts` obligation: `subsystem-inventory.md`.

**Exact-pin siblings.** Vue's own packages pin each other to one exact version,
not to a range: `vue` depends on `@vue/compiler-sfc` and `@vue/server-renderer`
that way, and some releases of `@vue/server-renderer` also peer on an exact
`vue`. A separate pin in `package.json` that drifts from `vue` then installs a
second copy or fails as a peer conflict. Read the metadata of the selected
version, and record which alignment rules the package manager enforces and which
still need a named validation.

`direct-vue3` needs at least `vue` + `@vue/compiler-sfc` on one exact version; an
SSR workspace adds `@vue/server-renderer`. State the set
this workspace actually needs in §2, and keep the handoff `frozen` when the
selected target version is unavailable for any member of it — a partially
resolvable set is a conflict, not a rounding error.

## Impact layers (report §5)

| Layer | Examples |
|---|---|
| 代码 | SFC API breaks, filters, functional components, render `h` |
| 配置 | Vite/CLI config, `vue` aliases and externals, env defines |
| 路由 | Router 3→4 history/mode, guards, `*` catch-all |
| 状态 | Vuex install → Vuex4 / Pinia module map |
| UI | Element UI→Plus (or peer UI) component/API/CSS |
| 测试 | test-utils v1→v2, mount options, E2E smoke value |
| 构建/部署 | Vite build output, publicPath/base, current/target Node contract, CI/container/deploy Node alignment |

## Node compatibility matrix

In §1, write concrete lines for `host_node_version`, `current_node_contract`,
`current_node_evidence`, `target_node_requirement`, `target_node_sources`,
`node_compatibility_status`, and `node_transition_strategy`.

- `current_node_contract` answers what the existing project is configured or
  evidenced to run on. Distinguish pins/declarations from a known-green build.
- `target_node_requirement` is the semver intersection for the selected target
  versions, not the requirement of an unversioned “Vue 3”.
- `target_node_sources` lists `package@version → engines.node` (or explicitly
  `no engines.node`) with registry/official evidence and `evidence_as_of`.
- If target versions are not concrete enough to resolve engines, use
  `node_compatibility_status: unknown`; do not let the handoff become `ready`.
- `upgrade-required` makes the `build` subsystem High and
  `required_for_path=yes`. Its decision record must cover local development,
  CI, Docker/devcontainer, deployment builders, package-manager/Corepack,
  native addons, caches, and rollback.

### Worked intersection (shape, not a lookup table)

Three selected packages, each with a differently shaped union range, observed on
one `evidence_as_of`:

```text
vite@8.2.1      engines.node = ^20.19.0 || >=22.12.0
vitest@4.1.11   engines.node = ^20.0.0 || ^22.0.0 || >=24.0.0
vue-i18n@11.4.8 engines.node = >= 22
```

`vite ∩ vitest` = `^20.19.0 || ^22.12.0 || >=24.0.0` — an operand that appears in
neither input. Adding `vue-i18n` removes the Node 20 branch entirely, leaving
`^22.12.0 || >=24.0.0`. Two lessons the packet must reflect: copying any single
operand ("Node 20+", "^20.19.0 || >=22.12.0") is wrong, and a single library
major on a subsystem that looks unrelated to the build can delete a whole Node
lane. Re-resolve these numbers per run; they are a shape, not a fact to reuse.

Name validations for: existing baseline on its current Node; existing baseline
on the proposed target Node before Vue dependency changes (when feasible);
frozen install + build/test on the target Node; and alignment of every declared
Node surface after implementation.

## Dev lane and build lane are two runtime faces

Treat the toolchain the same way the Node matrix is treated: as **two planes that
must be evidenced separately**. A dev server and a production build do not share
module resolution, entry topology, or environment handling, so "the build is
green" is not evidence about the dev lane and vice versa. Each divergence class
below produces a defect that is invisible on one lane and fatal on the other:

| Class | Why the lanes disagree |
|---|---|
| Source-level CommonJS (`module.exports`, `exports.x`) | A production build passes source through the rollup commonjs transform; the dev server serves source as native ESM and the import resolves to `undefined` |
| `require.context` | A Webpack-only API with no Vite equivalent on either lane — but it fails at different times, and a glob-import shim must be checked on both |
| Multi-entry (MPA) URL shape | Vue CLI `pages` serves flat paths with history fallback; a Vite MPA is addressed by real HTML file paths. `rollupOptions.input` fixes the build without fixing the dev URL |
| `base` / `publicPath` | Dev almost always serves from `/`, so a wrong `base` only appears in the built artifact |
| Env and mode branches | `process.env` inlining, `import.meta.env`, and `NODE_ENV`-gated code take different branches per lane |
| Dependency pre-bundling | Dev pre-bundles `node_modules` with esbuild; the build does not. A CJS-only dependency can work on exactly one lane |

Obligations for the packet:

- Record which lanes the workspace actually has (`dev`, `build`+static serve,
  SSR/preview) in the `build` subsystem row, and carry the MPA entry evidence
  into the **dev URL shape**, not only into `rollupOptions.input`.
- §8 must name **at least one validation per lane**, and `named_validations`
  must contain a dev-lane entry whenever a dev lane exists. A single row that
  says "build passes" satisfies neither.
- The runtime-lane signals (`source_cjs_export`, `webpack_require_context`) are
  lane evidence, not interaction assertions: they belong in the §10 runtime-lane
  row and in the `build` decision record.

## External global scripts are a runtime contract

Bare globals injected by an HTML or dynamically-created `<script>` are neither
npm dependencies nor Vue plugins. When inventory correlates an external script
loader with `window.X` / `globalThis.X` readiness or instance-registry polling,
name `manual-external-global-script` and keep the row runtime-required.

Static review may establish loader ownership, URL/base behavior, DOM selectors,
polling bounds and cleanup, but it cannot prove instance-registration timing.
After cutover, assert on every applicable runtime lane that the script loads,
the ready condition terminates, the instance is retrievable, and one minimal
behavior round-trip succeeds (for an editor, set/get content). Vue3 host-element
preservation and tick/mount timing are part of this check. If auth prevents the
real component from mounting, the assertion is unexecuted rather than passed.

## Console baseline

`visual-baseline` has a sibling. Runtime console output must be captured on the
**pre-upgrade revision under the same capture conditions** as the post-upgrade
capture, and named as a `console-baseline` sequence anchor obligation.

Without it, every post-upgrade console error is arguable: a third-party editor
throwing `SecurityError`, an analytics script timing out, a backend 404 in a
detached environment all look exactly like upgrade regressions, and the party
that wants the gate to pass is the one classifying them. With it, the
regression set is a diff and the environmental set is proven pre-existing.

Name it whenever the packet names any post-cutover functional validation. The
baseline window closes at the first dependency or source mutation, exactly like
the visual baseline, so it costs nothing extra when captured in the same pass
and cannot be recovered afterwards at the same revision.

### Which console output carries a disposal obligation

Define the obligation by **emitter**, never by an enumerated list of remembered
message texts: a list of strings is read as exhaustive, and every warning
outside it gets filed as pre-existing noise by whoever wants the gate to pass.
Classify each distinct message by where it comes from:

| Emitter | Examples | Why it is upgrade-relevant |
|---|---|---|
| Vue core runtime | removed instance APIs, `Runtime directive used on component with non-element root node`, failed component/prop resolution | the framework stating that a construct no longer holds |
| The target UI kit itself | the kit's own deprecation helper firing on every mount of a migrated component (a `type` enum value, a renamed slot) | you migrated *onto* an API the new major already deprecates — see below |
| Build / style toolchain | style-compiler `@import` deprecation (re-emitted per compile and amplified when injected via `additionalData`), plugin/loader deprecations | the new toolchain's own removal clock, and the highest-volume class |
| Application code | app-level warn/error | may be pre-existing — the baseline decides, not the reader |

Rules:

- Anything **absent from `console-baseline` is a regression candidate**
  regardless of emitter, and anything present in it is pre-existing only for
  the same message class, not for the same page.
- Count distinct message classes; do not sample. A per-mount warning is one
  class with a large count. Volume is not severity and severity is not volume,
  so a screenful of one deprecation must not be allowed to bury one error.
- **Deprecated on arrival.** A codemod maps an old API to the target's nearest
  equivalent, and that equivalent is sometimes already deprecated in the target
  major. The result is a whole class of warnings that no app-level review will
  attribute to the migration. Treat it as codemod residue (see
  `named-migration-recipes.md`): expect one call site per warning, and dispose
  the class in one pass instead of chasing instances.
- Exactly three legal dispositions: **rewrite** to the non-deprecated API;
  **config-silenced**, meaning a scoped suppression of one *named* deprecation
  id in build config (the style compiler's deprecation-silencing option is the
  common case) recorded with that id, the reason, and the condition that removes
  it; or **accepted-residual** with an owner. Blanket console filtering,
  wrapping `console.*`, and any suppression of errors are never legal.

## Browser support floor and build entries

§1 must state `browser_support_floor:` from browserslist/`.browserslistrc`
evidence (or an explicit "no config + Vite modern default"). This is a default,
never a question. Vue 3 needs native `Proxy`, so it cannot run in IE at all and
no plugin changes that: treat an IE entry still in the config as a leftover,
analyze for the remaining browsers, and recommend deleting the entry in the
`setting:browsers` row. For old browsers that do have `Proxy` but sit below
Vite's modern target, name `@vitejs/plugin-legacy` in the `build` row.

Multi-page workspaces must carry the inventory `build_entries` evidence
(`vue.config.js` `pages`, custom entry globs, `public/*.html`, `main*` files)
into the `build` decision: every entry maps to a Vite `rollupOptions.input`
row **and to a dev-server URL** (see the lane table above), and is a candidate
for visual sample selection. A dropped entry is a silently missing build
surface; an entry whose dev URL shape changed is a build that ships while
nobody can open the page locally. Three more per-entry obligations that only
bite on MPA workspaces:

- **`base` / `outDir` must branch on Vite's `command`, not its `mode`.** These
  are independent axes: `vite build --mode development` is still a build and
  still needs the deployment prefix, while `vite serve` needs to be served from
  `/`. Keying the config on `mode` produces artifacts that load from the wrong
  prefix whenever a non-production mode is built — a class that neither lane's
  smoke test catches, because each lane is usually exercised in only one mode.
  Record which axis the config currently keys on.
- **Router history implementation is per entry.** Each entry has its own router
  instance and may have had a different `mode`; see the history-mode note above.
- **Store shape is per entry.** Each entry builds its own store, so a component
  shared across entries can `dispatch` an action that only one entry registers.
  Under Vue 2 this was a console warning that most repos had learned to ignore;
  it stays a warning after the upgrade, which means it will be filed as
  pre-existing noise unless the console baseline names it. Inventory every
  action/getter a shared component reaches for against **every** entry's store,
  and gate or provide the missing ones rather than letting the entry render a
  half-initialized component.

## Validation matrix guidance

§8 table headers (required): `命名配方 | 实施期命令 | 失败证明什么 | 证据状态`.

Every in-scope §4 recipe other than `—` must have one §8 row. Commands are
**named for the implementation stage**; do not run them here. `证据状态` is
usually `待实施阶段` / `待执行`.

Also name, without executing:

- Smoke/E2E routes over deep unit rewrites when UT migration cost is high
- Visual sample states when `visual_acceptance_required=yes` (generic next action only)
- Rollback = redeploy previous workspace release / revert upgrade branch

## Structured UI visual risk

Set `visual_acceptance_required: yes` when any of these is evidenced: UI-kit
major/replacement, Tailwind/reset/Preflight change, global theme variables,
scoped-style or class/style fallthrough changes, mixed table stacks, or heavy
editor/tree/DAG CSS. Inventory at least:

- legacy `/deep/`, `>>>`, `::v-deep`, structural and Element-internal selectors;
- actual global CSS entry/cascade order and theme variable roots;
- UI-kit icon system migration (element-ui font icons `el-icon-*` and
  class-based sprites → target-kit icon components; old string props may either
  stop rendering or abort mount when interpreted as a tag identity;
  `.el-icon-*` CSS selectors go dead) — a mandatory trigger, not optional;
- UI-kit component value contracts that shift silently — these belong to the
  `ui_behavior_contract` block below, not here; list them there and keep this
  block to what a screenshot can actually show;
- transition class renames (`v-enter`→`v-enter-from`): animations fail
  silently with a green build — include animated states when present;
- mount container DOM change (Vue3 renders into the host el instead of
  replacing it, so `#app > *` selectors shift **and** an id/class shared by the
  HTML container and the root component's root element now matches twice,
  doubling padding/border/min-height — see the evidence note above). The extra
  nesting also lengthens the **height chain**: a global flex utility on a page
  shell (`.flex-box { align-items: center }`) that used to sit on a
  content-height box can end up on a box stretched to full height, and then
  vertically centers the shorter column instead of top-aligning it. Zeroing the
  duplicated padding does not fix this second cause; inventory global flex/align
  utilities applied to page shells alongside the container change, and prefer
  `align-items: stretch` on the shells that must top-align;
- SCSS `@import` → `@use` semantics when the build migration rewrites
  `prependData`/`additionalData`: namespace isolation can drop globals, which is
  the visual half. The other half is not visual at all — `@import` is deprecated
  in current Dart Sass, so keeping it (which is what a working style build does)
  emits a deprecation per compile unit, multiplied by every file the injected
  preamble reaches. That half belongs to the console taxonomy above and is
  disposed there, not by a screenshot;
- Tailwind prefix/Preflight/important/content/safelist and dynamic classes;
- primary search + table page and secondary table when mixed;
- Teleport/append target, overflow/z-index and theme inheritance. Inventory
  every rule that **suppresses or overrides the kit's own overlay chrome**
  (dialog/drawer `__header`, `__headerbtn`, `__close`, popper arrows) —
  `kit_chrome_css_suppression` locates the `display:none` / `visibility:hidden`
  shape. The failure is not that scoped styles cannot reach teleported nodes:
  teleported children do carry the emitting component's scope id. It is that
  such rules are almost always *descendant* selectors (`::v-deep .el-drawer__header`,
  or a local wrapper class), and teleport removes the anchor from the ancestor
  chain, so the selector stops matching. The suppressed chrome returns while the
  replacement the app drew for it stays, and the symptom is a **duplicated
  control** — two close buttons, two titles — not a missing one. Resolve each
  rule by asking whether its anchor stays behind, and prefer the kit's own
  opt-out prop over CSS;
- baseline status and required visual states — on a UI-kit migration the
  required states must cover icon states, navigation states and popper
  triggers, not only table/dialog states.

Write these as the §5 `ui_visual_risk` block defined by `report-contract.md`.
Keep it self-contained: record required visual states and a generic next action;
do not require, invoke, or name another Skill.

When `visual_acceptance_required=yes`, name **at least 5 unique required states**
(e.g. default, empty, data, popper/overlay, icon/toolbar). Downstream visual
gates hard-count evidence rows with a floor of five; naming fewer states fails
only after the pre-upgrade baseline window has already closed.

## Structured UI behavior contract

Replacing a UI kit (or crossing its major) shifts two independent things: how it
**looks**, and how it **behaves**. `ui_visual_risk` covers the first. The second
needs its own §5 block, `### ui_behavior_contract`, because every item in it
keeps the build green *and* survives a visual diff — the screenshots match
because the broken state never renders at all.

Required when §4 `ui` is `in_scope` with readiness `replace` or `needs-major`.
Inventory at least:

- **Mount timing.** Overlay components in the new kit are commonly lazy: the
  subtree does not exist until the model value flips true. Any code that reads
  `this.$refs.child` before opening — or immediately after setting the flag,
  without awaiting a tick — silently gets `undefined`. The symptom surfaces far
  from the cause, usually as a dead button rather than as an error at the
  binding. `$refs` is not the only reader: a `document.getElementById(id).click()`
  whose target element lives inside an overlay's markup throws on `null` once the
  kit stops rendering closed overlays. Inventory programmatic clicks and focus
  calls the same way, and check where the queried node is declared.
- **Traversal into kit internals.** A kit's internal component tree and rendered
  DOM are not a contract, and every one of these shapes silently retargets when
  the kit changes — `kit_internal_traversal` locates all four:
  - **`$parent` hop counts.** `this.$parent.$parent.drawer = false` worked only
    because the old kit happened to put exactly two instances between the slot
    content and the page. Target kits routinely add overlay and focus-trap
    components, so the assignment lands on a kit-internal instance: the host
    flag never changes and the cancel button does nothing, while the close icon
    still works because it goes through `$emit`. Replace with an emit or a
    `v-model` write and assert the **host** state flipped, not that the handler ran.
  - **Nested `$refs` chains.** `$refs.a.$refs.input.$refs.input` encodes the old
    kit's internal component nesting. Resolve against the target's exposed refs
    or a single `$el.querySelector`.
  - **Direct DOM mutation of kit output.** `$nextTick` + `td.classList` /
    `querySelector` to merge table cells or restyle rows depends on the kit's row
    and cell timing. Target kits mount later or differently, so the query returns
    `undefined` and throws. Move to the kit's own API (a table's span/merge hook)
    rather than re-timing the hack.
  - **Programmatic clicks on queried nodes** (see mount timing above).

  All four share one property worth stating in the packet: they were *already*
  fragile and the upgrade is what collects the bill, so the closure is a rewrite
  to a public API plus a host-state assertion — never a longer chain or a
  bigger `$nextTick`.
- **Prop renames.** Value contracts that change identity while keeping their
  meaning: checkbox/radio `:label` becoming `:value`, date-picker
  `value-format` defaults. Combined with a mechanical `.sync` rewrite these
  produce bindings that compile and write nowhere.
- **Overlay visibility prop identity is per component, and the two directions
  are opposite.** There is no kit-wide rule here, and writing one down is worse
  than writing nothing: an agent applies it uniformly and breaks the call sites
  that were already correct. Resolve **each** overlay component against the
  selected kit version's own `props` + `emits`. In Element UI → Element Plus,
  verified against the target's API tables, the two families move in opposite
  directions:
  - dialog / drawer: Element UI `:visible.sync` → Element Plus `model-value` /
    `v-model` — the argument is **removed**;
  - popover / tooltip / popconfirm: Element UI bare `v-model` → Element Plus
    `visible` / `v-model:visible` — the argument is **added**.

  So a mechanical `:p.sync` → `v-model:p` rewrite is right for one family and
  wrong for the other, and a mechanical "collapse to bare `v-model`" is wrong
  for the other one. A bare `v-model` on a component with no `modelValue` prop
  falls through to attrs: the overlay never opens while the app's own local flag
  still flips, so a full-screen mask or a disabled page is a common first
  symptom rather than a missing popper. `kit_vmodel_prop_identity` locates these
  bindings; each row is closed by reading the target component's props/emits,
  never by analogy with a sibling component.

  Controlled mode can also change the **trigger** contract. Element Plus popover
  and tooltip document `trigger` as "not valid in controlled mode": binding
  `visible` takes over visibility entirely, so a `trigger="click"` that worked
  under Element UI stops opening the popper. The correct closure is the binding
  and the reference node; changing `trigger` to `hover` makes the popper appear
  and is **not** a fix — it silently changes the interaction the product
  specified. Record the intended trigger as part of the assertion.
- **Icon prop identity.** A legacy font/sprite class string is not a Component.
  Resolve every `kit_icon_class_prop` candidate against the selected target
  kit, and assert both successful mount and the actual icon/toolbar action.
- **Enum renames.** Dropped or renamed enum values (`mini` / `medium` sizes,
  type/status vocabularies). An unrecognized enum value is usually ignored, not
  rejected.
- **Event contract.** `update:<prop>` names follow prop renames; missing `emits`
  declarations turn into attrs fallthrough and double-fire; payload shapes
  change per component.
- **Slot contract.** Slot names and scoped-slot parameter shapes.
- **Slot content shape.** Independent of names: what a slot is allowed to
  *contain*. Trigger/reference slots (popover, tooltip, dropdown) in modern kits
  route their single child through a directive that clones the child VNode, which
  requires an **element-rooted** node. Passing a component whose own root is
  another component compiles, renders, and diffs identically, then warns
  `Runtime directive used on component with non-element root node` at runtime
  while ref forwarding — and therefore popper positioning — silently fails. A
  mechanical slot rename cannot see this: the name is already correct. Inventory
  every trigger slot whose direct child is a component tag rather than a plain
  element, and assert the trigger interaction, not just the render.

Close each with an interaction-level assertion in §8 and mirror the list into
`ui_behavior_contract.required_assertions` (3..20) so a summary-only consumer
still sees them. Contract details: `report-contract.md`.

## Out of scope work

Full Composition API rewrite, design-system restyle unrelated to Vue3, backend
contract changes.
