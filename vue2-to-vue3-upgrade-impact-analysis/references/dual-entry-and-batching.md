# Dual entry and batching

## Entries

| `entry_kind` | Trigger | Output shape |
|---|---|---|
| `workspace` | One frontend root / workspace name | Full decision packet for that workspace |
| `host-port` | Source Vue2 A + implementation target Vue3 B | Packet rooted on A inventory; §1 dual roots; path `host-port-direct`; implement-on-B only |

A list of repositories, or a parent folder with several frontends, is not an
entry of its own. Show the candidate table in chat, ask which project to analyze
(question 1 in `user-decision-catalog.md`), then run one of the two entries above
for it. No report is written for the table.

If exactly one Vue 2 workspace exists, take it and say so. Do not ask.

## Candidate table (one row per workspace)

| Field | Notes |
|---|---|
| `workspace_id` | Stable slug |
| `root_path` | Absolute or repo-relative |
| `vue_major` | string `"2"` / `"3"` / `"unknown"` (never int) |
| `vue_version` | From lock or package.json |
| `builder` | `vue-cli` / `webpack` / `vite` / `unknown` |
| `ui_stack` | e.g. `element-ui` / `element-plus` / `none` / `other` |
| `store` | `vuex` / `pinia` / `both` / `none` |
| `blocker_count` | Rough count of Vue2-only deps |
| `suggested_batch` | Human-facing label |

Leave out workspaces that are already on Vue 3 unless the user asks for a re-audit.

## Topology: same git repo is not automatically in-place

「单个仓库」只说明 git 边界，不决定 `topology_axis`。

| Observed layout | Entry / path |
|---|---|
| One Vue2 SPA; this workspace **is** the app being upgraded | `workspace` + `direct-vue3` |
| Same git repo contains a Vue2 app **and** an already-Vue3 host it moves into (packages, apps, or iframe target) | `host-port` with two roots (`source_root` = Vue2 workspace, `implementation_target` = Vue3 host) |
| Two git repos, iframe / 微前端收编 | `host-port` (same dual-root packet) |
| Target workspace itself is **already on Vue 3** (`vue_major=3`), or manifests say Vue3 while a caller/report describes a Vue2 baseline | Stop and say so. `entry_mode: residual-audit` only when the user asks for it — never a Vue2-baseline upgrade packet |
| Several Vue2 workspaces, none named | Candidate table, then ask which one |

A Vue3 workspace elsewhere in the tree does not by itself make this a port: the
request has to be about moving A into it. When the request reads both ways, that
is question 1 (which project, and which target). An in-place path with
`topology_axis: host-port` is invalid.

## Already-Vue3 / partially-upgraded target (residual-audit)

Profile `vue_major=3` on the analysis target means there is no Vue2 baseline
to upgrade. Say so in chat（已经是 Vue 3，没有可升级的内容）and stop; write no
packet. Mention that a residual audit exists; do not start it.

Run the residual audit only when the user asks for it in their own words, for
example「查一下上次迁移留下的问题」. Then declare `entry_mode: residual-audit`,
quote those words in the §7 path row, and produce a residual list (leftover
Vue2-only APIs, dead build configs, silent-break hits) plus a §8 validation
matrix, without recommending an upgrade path. A `complete` packet over a
`vue_major=3` inventory without `residual-audit` fails the validator.

A partial upgrade (Vue3 manifest + widespread Vue2 source hits) follows the same
rule. The residual audit is the only packet shape that fits it, and that still
does not authorize writing one unasked.

## Batch identity

One analysis batch =

`entry_kind × workspace_slug × build_variant × batch_scope`

- `build_variant`: `default` or env/mode slug (`legacy-webpack`, `vite-app`, …)
- `batch_scope`: usually `full-stack`; for A→B prefer `page-closure` (entry SFC +
  direct business children + page-local API/utils/styles). May narrow to
  `build-ui` only if caller bounds it
- Directory token example:  
  `workspace/my-admin__variant-default__scope-full-stack/`  
  Host-port example:  
  `host-port/vue2-a__variant-default__scope-page-closure/`

## Multi-batch root

≥2 workspace packets under the evidence dir → require `BATCH-INDEX.md` with
columns: path, workspace, variant, scope, `analysis_status`, `decision_status`,
`batch_implementation_gate`.
