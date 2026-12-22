# Subsystem inventory (default full-stack)

Every workspace packet must classify these subsystems. Missing detection →
`unknown` with evidence gap, not silent omit.

Two different facts share this table and must never be collapsed into one cell:
the **migration document** to read (fixed by the interval you are crossing) and
the **installed target major** (resolved from registry metadata at
`evidence_as_of`). See "Installed target major" below.

| Subsystem id | What to detect | Migration document (interval) | Installed target |
|---|---|---|---|
| `core-vue` | `vue` major/version, SFC compiler | Vue 2→3 breaking index | `vue` 3.x + `@vue/compiler-sfc` at the **same exact version** |
| `router` | `vue-router` | v3→v4 guide (primary cutover for a Vue2 workspace) | `vue-router` — `latest` has moved past v4; resolve and pin the major. Default `router_major: 4`, listed in §7 |
| `build` | Vue CLI / Webpack / Vite; multi-entry evidence (`build_entries`: `pages`, entry globs, `public/*.html`); browser floor (browserslist → Vite target / `@vitejs/plugin-legacy`); builder-selection signals `source_cjs_export`, `webpack_require_context`, `umd_library_export`; microfrontend signals `qiankun_loader`, `vite_plugin_qiankun` | Vite migration page **for the selected major**, or Vue CLI 5 / webpack 5 docs when `build_axis` stays `cli5-webpack5` | The builder named by `build_axis`. Vue CLI 5 + `vue-loader` 17 and a kept webpack 5 config are valid Vue 3 targets; do not treat Vite as mandatory |
| `store` | Vuex / Pinia / both | Vuex 3→4, or Vuex→Pinia cookbook | In-place default is Vuex 4. Pinia only when the A→B host already uses it, or the user asks for it |
| `ui` | Element UI / Ant Design Vue 1.x / Vuetify 2 / other | that library's own migration page | Matching Vue3 library (e.g. Element Plus), major resolved from registry |
| `test` | `@vue/test-utils`, Jest/Vitest, E2E | test-utils v1→v2 | `@vue/test-utils` v2 line + Vitest/Jest Vue3 config |
| `lint-ide` | eslint-plugin-vue, Vetur/Volar | eslint-plugin-vue Vue3 rule set | Vue3 eslint rules + Volar / `vue-tsc` |
| `i18n-plugins` | vue-i18n; peer metadata; non-`vue-*` packages proven imported then registered via `Vue.use`; plugin/editor/grid name candidates are provisional only | `vue-i18n` v8→v9 guide | Resolve the installed major; later `vue-i18n` majors raise `engines.node` and must enter the Node matrix |
| `composition-existing` | `@vue/composition-api` on Vue ≤2.6, and Vue 2.7 native `setup`. `ctx.root` / `ctx.parent` / `ctx.listeners` / `ctx.refs` are absent from the Vue 3 setup context | listeners-removed page; inventory key `composition_context_removed` | Remove the bridge plugin on Vue 3. Removed context fields are compatibility work, not a full Composition rewrite |
| `blockers` | Packages with no Vue3 line, opaque/internal packages, unresolved plugin candidates | — | one `package:<name>` row per package in §7: replace / fork / remove |

## Builder-selection evidence

Follow the workspace's dev and build scripts to the active config. Use the
sample paths for `source_cjs_export`, `webpack_require_context` and
`umd_library_export` to verify which shipped entries or consumers depend on
them. Compare the work to replace that behavior with the cost of keeping
webpack during cutover. For an existing Vite project whose only CJS mention
is a comment or a config file's own export, keep Vite. If a live webpack
dependency justifies `cli5-webpack5`, record the reason in §3 and in the `build`
decision record. The path id stays the same.

`qiankun_loader` identifies references to the qiankun runtime. A
`vite_plugin_qiankun` import points to Vite integration. Check which host or
sub-app uses each before selecting the build axis (`common-upgrade-patterns.md`).
Rsbuild/Rspack is not covered: `build_axis` accepts only `vite` / `cli5-webpack5` /
`existing-vite`. If the user wants it, say this skill has no evidence for it and
keep one of the three.

## Installed target major

Any package the implementation stage will actually install must have its target
**major resolved from registry `dist-tags` / version metadata at
`evidence_as_of`** and written into the packet. A migration guide URL pins the
interval being crossed, never the version that `npm i <pkg>` will produce; the
two drift apart the moment upstream ships a new major. Concretely:

- Never state an installed target as a bare number copied from this file or from
  a doc title. Resolve it, cite it, date it.
- A bare install (`npm i <pkg>`) resolves `dist-tags.latest`. When `latest` is
  ahead of the migration-guide interval, write the gap and the pinned major in §7
  (`setting:target-versions`, or the fork value of that subsystem).
- Do not resolve through `latest` / `next` / `rc` / `beta` / `edge` tags. Those
  tags are maintained per package and routinely point somewhere unexpected
  (a `next` tag can be years older than `latest`).

## Cross-subsystem peer constraints (`peer_conflicts`)

Subsystem rows are classified independently, but peer ranges are not: a router
major can constrain the build tool and the store, a test runner can constrain
the build tool, an i18n major can constrain Node. When a selected target's
`peerDependencies` reach into another subsystem, record it on **both** rows —
in the §4 说明 cell, and in the decision record when the subsystem has one — as
`peer_conflicts: <package>@<version> → <peer> <range> (subsystem)`. An unrecorded
peer range becomes an install-time warning or resolution failure that no
subsystem owned.

## `blockers` vs dedicated subsystems (dedupe)

- If a Vue2-only package is already owned by a dedicated subsystem row
  (e.g. `element-ui` → `ui`, `vue-i18n` → `i18n-plugins`), do **not** also
  count it under `blockers`.
- Set `blockers` risk to `n/a` (or list residuals only) and keep
  `queue_eligible=no` when every blocker package is covered elsewhere.
- Use `blockers` only for residual packages that have **no** dedicated
  subsystem owner.
- Dedicated ownership needs package-specific evidence (import/registration,
  peer metadata, or maintainer documentation). A name heuristic or a generic
  `i18n_mode` decision does not own the package; unresolved candidates go to
  `blockers`.
- The subsystem row says the work is in scope; the `package:<name>` row says what
  happens to that package. Regardless of owner, every package left as `unknown`
  in §2 needs its own `package:` row, and only the user can settle it.
- Look a package up before leaving it `unknown`: registry metadata, the upstream
  repository, and a named successor. Not imported anywhere → `unused`. A
  maintained Vue 3 replacement → `replace`. Neither of those is a question.

## Classification fields (per subsystem)

| Field | Values |
|---|---|
| `scope_status` | `in_scope` / `not_applicable` |
| `risk` | `blocker` / `high` / `medium` / `low` / `n/a` |
| `readiness` | `ready` / `needs-major` / `replace` / `unknown` / `unused` |
| `required_for_path` | `yes` / `no` — path cannot hand off as `ready` unless every `yes` is `decided` |
| `queue_eligible` | listed in §7: `yes` if `risk` in `blocker|high` **or** `required_for_path=yes`, and for every in-scope `router` / `store` / `i18n-plugins` / `test` |

## Default `required_for_path` (upgrade paths)

| Subsystem | Default |
|---|---|
| `core-vue` | `yes` |
| `router` | `yes` |
| `build` | `yes` |
| `ui` | `yes` (always `yes` when `risk=blocker`) |
| `store` / `i18n-plugins` / `composition-existing` | In-place: `yes` when the source uses a Vue 2 line of the library (Vuex 3, vue-i18n 8, `@vue/composition-api`, a Vue2-only plugin or editor). It cannot install into a Vue 3 app, so the app does not boot until it moves. Otherwise `no` |
| `test` / `lint-ide` | `no` unless caller expands |
| `blockers` | `no` when deduped into dedicated rows; else `yes` for residual blockers |

Any `in_scope` row with `risk` in `blocker|high` **must** set `required_for_path=yes`.

The scanner reports heuristic and `Vue.use` discoveries as `unknown`, meaning not
looked up yet. Resolve each against peer metadata or an official/current
maintainer source before writing §2. Never silently omit an
opaque package and never claim `replace` from its name alone.

## Composition API rule

- `composition-existing`: analyze compatibility of **current** usage only.
- Do **not** estimate full Options→Composition rewrite effort.
- Packet must state:「Composition API 全仓重写：另立项，本次不评估工作量」.
