# Migration paths

This skill has one runtime mode: **straight to Vue 3**. There is no migration
build and no long-lived side-by-side deployment. The entry decides the path, so
the path is never a question for the user.

| Entry | Path id | Axes |
|---|---|---|
| One Vue 2 workspace, upgraded in place | `direct-vue3` | `direct-vue3` + `vite` + `single-cutover` |
| Source A moves into existing Vue 3 host B | `host-port-direct` | `direct-vue3` + `existing-vite` + `host-port` |

`residual-audit` is **not a migration path**. It inventories what an earlier
migration left behind in a workspace that is already on Vue 3, and it runs only
when the user asks for that. Entry rule: `dual-entry-and-batching.md`; packet
shape: `report-contract.md`.

If neither path fits (for example, two shells must stay deployed side by side
for a long time), say so, set `analysis_status=blocked` and stop. Do not invent
a third path.

## Axes (required in §3)

| Axis marker | Allowed values | Meaning |
|---|---|---|
| `runtime_axis:` | `direct-vue3` | Always this value |
| `build_axis:` | `vite` / `cli5-webpack5` / `existing-vite` | Toolchain move |
| `topology_axis:` | `single-cutover` / `host-port` | Fixed by the path |

`build_axis` is the only axis with a choice. Default to `vite`. Use
`cli5-webpack5` when the source leans on webpack-only behavior (`require.context`,
custom loaders, CJS or UMD entries) and replacing it costs more than it returns;
write the evidence in §3. Use `existing-vite` when the build is already Vite.

## What direct means for the plan

**No warning layer.** Nothing reports the calls that Vue 3 dropped. `.sync`,
filters, `.native`, removed instance APIs and renamed UI-kit props can all fail
while build and lint stay green. So each hit from the static scan needs a named
validation that exercises the behavior: the §10 checklist, the §5
`ui_behavior_contract` and the §8 interaction rows are the only safety net.

**No working halfway state.** From the moment the runtime becomes Vue 3 until the
last `required_for_path=yes` recipe lands, the app does not run. State this in §3
and §9: the work happens on a branch, those recipes land together, and rollback
means the previous release rather than a half-migrated one.

**The UI kit moves with the runtime.** A Vue 2 kit cannot run on Vue 3. When the
`ui` subsystem is `in_scope` with readiness `replace` or `needs-major`, §3 states
`ui_cutover_staging: with-runtime`; no other value exists. The Vue core rewrite
and the kit rewrite then land on **the same call sites**, and two correct rewrites
can combine into a wrong one: a core codemod turns `:visible.sync` into a valid
`v-model:visible` that names a prop the new kit no longer has. Give each such pair
its own §8 row (`named-migration-recipes.md`, Recipe intersections).

## In-place order (describe only)

1. Profile and dependency readiness
2. Baselines on the unmodified app: green build, screenshots, console
3. Node move, if the target toolchain needs one (`upgrade-before-vue`)
4. One cutover: `vue@3`, build tool, Router 4, store, UI kit, plugins
5. Source rewrites, scan hit by scan hit, until every lane boots
6. Interaction and visual checks against the baselines
7. Release; rollback = previous release

Ordering facts per recipe: `implementation-sequencing-constraints.md`.

## Host-port rules (A→B)

- Inventory **source A**; `implementation_target` is host **B**. Never edit A.
- Scope is usually `page-closure`: entry component, its own business children,
  and page-local API, utils and styles. Inventory all of A only when asked.
- Recipes adapt into B's router, store and UI stack. B's installed majors decide
  the values of `router_major`, `store_target`, `i18n_mode` and `test_runner`.
- Contrast B's Vue, router, store and UI majors in §3 and §5, fact vs inference.
- Prefer `build_axis: existing-vite`. If B is not on Vite, write what B uses.
- Record both lock statuses; the handoff gate follows **B**
  (`host_lockfile_status`). A missing lock in A is a reproducibility note.

## Never part of a path

- Options API → Composition API / `<script setup>` rewrite across the repo（另立项）
- Drive-by business refactors
