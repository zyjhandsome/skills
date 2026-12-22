# Environment preflight

Run before any analysis write. Prefer `scripts/preflight.py`.

## Hard gates (failure → packet `blocked`, no report write)

| Probe | Pass | Fail |
|---|---|---|
| Node | `node -v` on PATH, or a project pin tool reports an installed version (nvm/fnm/volta recorded) | Missing → exit `5` |
| Package manager detect | At least one of npm/pnpm/yarn/bun detectable **or** lockfile present implying manager | No manager binary and no lockfile → exit `5` |
| Python | `python` or `python3 --version` (for validators) | Missing → exit `5` |

## Soft records (not hard blocks)

- Host Node vs project Node contract mismatch → record in baseline. The
  contract includes `.nvmrc`, `.node-version`, Volta, `engines.node`, CI
  workflow/setup-node, Docker/devcontainer base image, and deployment build
  settings when present; do not reduce it to `package.json#engines.node`.
- Multiple lockfiles → record; pick the manager by the default order in
  `user-decision-catalog.md` (`packageManager` field, CI, sibling lock). Do not ask
- Package-manager detection can pass without a lockfile; consume
  `profile_inventory.py`'s `lockfile_status` separately and keep handoff frozen
  for `absent` / `unparsed`
- Multiple Vue 2 workspaces and none named → ask which one (not exit `5`)
- Network: npm registry HEAD + `https://v3-migration.vuejs.org/` HEAD in same wave;
  see below (a network failure is not a tool-preflight failure)

## When the network is down

The two probes cover the two sources every version claim rests on. Record what
happened and keep going; there is no question to ask.

| Probes | `network_mode` | What to write |
|---|---|---|
| Both pass | `online` | Normal packet |
| Exactly one fails | `partial` | Normal packet. §10 names the failed source and the claims it weakens |
| Both fail | `offline` | `analysis_status=partial`, gate `frozen`. Label every version and breaking-change claim as inference and list each intended URL as unverified (`official-docs-index.md`). `target_node_requirement` stays `unknown` unless a cached registry copy is cited |

An `offline` packet never becomes `complete` or `ready`. Tell the user which
parts need a rerun once the network is back.

## Node is a two-plane decision

Do not collapse Node compatibility into “Vue 3 needs Node X”. `vue` is a
browser/runtime package and may not declare an `engines.node` floor; the
effective floor usually comes from the selected build/test/SSR/package-manager
toolchain and changes by version.

Record both planes in report §1:

1. **Current plane** — active host Node plus every project/CI/container/deploy
   declaration. State which version is known to run the existing baseline; a
   pin alone is a contract signal, not proof of a green build. Start from
   `profile_inventory.py`'s `node_pins` and `node_contract_evidence`, then fill
   any deployment-provider settings the repository cannot expose.
2. **Target plane** — choose concrete target versions before claiming a Node
   range. Fetch each execution-critical package's `engines.node` from registry
   metadata and cross-check official release/migration docs. At minimum cover
   the selected build tool and Vue plugin, test runner, SSR framework when
   present, and pinned package manager. Record packages that declare no Node
   engine instead of inventing one.

Compute the satisfiable intersection, preserving disjoint semver ranges such as
`^20.19.0 || >=22.12.0`; do not reduce them to a misleading single integer.

The intersection is a **range**; `.nvmrc`, `engines.node`, CI setup-node, the
Docker base image and the deployment builder each hold **one value**. Pick that
value here and record it in §1 as `selected_node_version:`; leaving it to
implementation is how the declaration surfaces drift apart. It is a default, not
a question: keep the current Node when it satisfies the range, otherwise take the
latest patch of the Active LTS line inside the range that is maintained longest,
computed from the official release schedule at `evidence_as_of`. "Current" means
what the project declares, not the analyst's machine; only when nothing declares
a Node version, use the host Node and label it inference. Then classify:

| `node_compatibility_status` | Meaning | Handoff effect |
|---|---|---|
| `compatible` | one supported Node range covers current baseline and target toolchain | may proceed |
| `upgrade-required` | target floor is higher, but a staged or temporary dual-Node route is selected | `build` is High + `required_for_path=yes`; `selected_node_version` is mandatory and the strategy defaults to `upgrade-before-vue` |
| `conflict` | current and target contracts have no proven transition | frozen |
| `unknown` | target versions or their `engines.node` could not be resolved | frozen |

A declared version is enough to classify the current plane. Whether the old code
really builds there is the first implementation check; name it in §8.

Allowed `node_transition_strategy` values are `same-node`,
`upgrade-before-vue`, `temporary-dual-node`, `blocked`, and `undecided`.
For `upgrade-before-vue`, name a pre-change build/test under the target Node as
implementation evidence.

An old toolchain may not run on the target Node. webpack 4 (Vue CLI 4) can fail
on Node 17+ with `ERR_OSSL_EVP_UNSUPPORTED`, and `node-sass` supports only
certain Node majors. When the repo has such a toolchain, keep
`upgrade-before-vue`, name the workaround to try first
(`NODE_OPTIONS=--openssl-legacy-provider` for webpack 4), and name
`temporary-dual-node` as the fallback: old Node for the baselines and the current
release, target Node from the cutover on. Do not ask. A dual-node plan names both
lanes, their owners (local/CI/container/deploy), the cutover condition, and the
removal condition. Never silently change only the analyst's local Node.

## Exit codes (`preflight.py`)

| Code | Meaning |
|---|---|
| `0` | Hard gates passed |
| `5` | Hard gate failed — chat gaps only, no report |
| `2` | Usage error |

## Agent protocol

1. Run preflight with `--project-root`.
2. On exit `5`: list missing probes in Chinese; set mental `analysis_status=blocked`; stop.
3. On exit `0`: proceed to inventory and analysis with the defaults from
   `user-decision-catalog.md`. Stop for an answer only when the project itself is
   ambiguous. If the chosen target versions change later, recompute
   `selected_node_version`. Do not hardcode a version in this file.
