---
name: vue2-to-vue3-upgrade-impact-analysis
description: >-
  Analyze, never implement, a direct Vue 2.x to Vue 3.x framework upgrade: one workspace upgraded in place, or a source A moved into an existing Vue 3 host B.
  Use when assessing Vue2→Vue3 impact, Webpack→Vite, Router 4, Vuex 4 or Pinia, Element UI→Plus, blocking plugins, or residual Vue2 debt.
  Not for single-page native host porting with visual/rollback evidence (use vue2-pages-to-vue3-host-migration).
metadata:
  author: zyjhandsome
  version: "2.0.0"
  category: upgrade-analysis
---

# Vue 2 → Vue 3 Upgrade Impact Analysis

Produce an evidence-backed decision packet — analysis only. Do not change
manifests, run install/upgrade, apply migration codemods, or edit application
code.

There is one runtime mode: **straight to Vue 3**, with no `@vue/compat` step and
no long-lived coexistence.

## Minimal caller input

A **short prompt** is enough: invoke the skill and give the project root (or
accept the stated cwd), or name A→B (`source_root` + `implementation_target`).

## Environment preflight

Before analysis (including manifest-only reads), run
`references/environment-preflight.md` via `python -B "<skill-dir>/scripts/preflight.py" --project-root <dir>` (`<skill-dir>` = folder holding this `SKILL.md`). Missing Node
(or project pin probe), package manager detection, or Python → batch-wide
`analysis_status=blocked`; list gaps in chat; **do not write** reports. Host vs
project Node mismatch is recorded, not a hard block. Node is two-plane: the
project's effective contract, separate from the selected target toolchain's
`engines.node` intersection. Unknown target range or unresolved conflict keeps
the handoff frozen. Do not hardcode a version in this skill.
Network down → still write the packet, as `partial` + `frozen`.

## Boundaries

- **Allowed:** read `package.json` / lockfiles / config / source / tests; run
  read-only inventory (`"<skill-dir>/scripts/profile_inventory.py"`); fetch official migration
  docs; write reports under the resolved Output directory.
- **Forbidden:** `npm/pnpm/yarn/bun install` or upgrade; edit source or config;
  run migration codemods; treat build/start success as release proof.
- **Name, never run, migration recipes** for gogocode, `vue-upgrade-tool`,
  `webpack-to-vite`, etc. See `references/named-migration-recipes.md`.
- **Default posture:** preserve observable behavior unless the user explicitly
  allows behavior change.
- **Composition API:** full Options→Composition rewrite is **out of scope**
  (mark「另立项」). Only assess **existing** `@vue/composition-api` / `setup`
  compatibility.
- **Independence:** this skill does not import or require any other skill.
- **Host-port:** never edit A; implement-on B only.

## Entry decides the path

| Entry | Input | Path (not a question) |
|---|---|---|
| In-place | project root | `direct-vue3`: `direct-vue3` + `vite` + `single-cutover` |
| A→B / 并入 / iframe 收编 | `source_root=A` + `implementation_target=B` | `host-port-direct`: `direct-vue3` + `existing-vite` + `host-port` |

- Several candidate projects and none named → show the candidate table and ask
  which one. No packet is written for the table.
- Same git repo with a separate Vue3 host that A moves into is `host-port`, not
  in-place. §1 then needs `source_root`, `implementation_target`,
  `forbid_source_mutation: yes`.
- Check CJS, `require.context` and UMD hits against the active build and
  replacement cost. If keeping webpack is justified, record
  `build_axis: cli5-webpack5` with the evidence; the path id stays the same.
- `vue_major=3` → say in chat that there is nothing to upgrade and stop, writing
  no files. Write a `residual-audit` packet only when the user asks for one;
  naming this skill is not asking.

One batch = **workspace × build variant × scope**. Details:
`references/dual-entry-and-batching.md`, `references/migration-path-ladder.md`.

## Questions: at most these three, only when triggered

1. Which project, or which A→B target, when several fit and none was named.
2. A package in real use that still has no reliable Vue 3 replacement after lookup.
3. A specific behavior that definitely cannot be preserved.

Ask question 1 first if it applies. Put the rest in **one** message after the
analysis, each with evidence, a recommendation and the cost of the other choice.
Everything else takes the default in `references/user-decision-catalog.md` and is
listed in §7 as `默认采用`; the user can change any of them at any time.

Plain language is a valid answer; never ask for a fixed reply string.「按建议来」
settles the questions listed in that message and nothing raised later. Record the
user's words in §7. **A finished report is not consent to change code.**

## Workflow

1. Preflight. Exit `5` → `blocked`.
2. Light inventory (`"<skill-dir>/scripts/profile_inventory.py"`). Already on
   Vue 3 → stop here. Cover `references/subsystem-inventory.md`. Record `lockfile_status`
   `present|absent|unparsed`; gate stays `frozen` unless `present`. Bind the
   packet to `repo_revision` and state `browser_support_floor` (§1 anchors).
3. Build the Node compatibility matrix from current pins/`engines`/CI/container
   evidence and the **exact selected target versions** of the build, test, SSR,
   and package-manager toolchain. Do not call this a universal “Vue 3 minimum”:
   use registry metadata and official docs as of `evidence_as_of`. Classify it
   as `compatible` / `upgrade-required` / `conflict` / `unknown`; put any Node
   transition under the `build` subsystem with one exact `selected_node_version`.
4. Classify subsystems (`risk`, readiness, `required_for_path`) and Vue-related
   packages (`ready` / `needs-major` / `replace` / `unknown` / `unused`). Look
   every `unknown` up before keeping it.
5. Write the path and axes; name recipes; never execute. Give every
   named recipe one `recipe_constraints` row (`after` + `atomic`) per
   `references/implementation-sequencing-constraints.md` — order and atomicity
   are code facts, not a schedule.
6. Map impact (`references/impact-and-validation.md`); cite
   `references/official-docs-index.md`. Fact vs inference. Complete §10
   人工补搜检查. Register every `Vue.prototype.$*`
   and `globalProperties` / `provide/inject` target. UI/CSS triggers → full
   `ui_visual_risk`; a UI-kit `replace`/`needs-major` also needs
   `### ui_behavior_contract` and `ui_cutover_staging: with-runtime`.
   Nothing reports leftover Vue 2 calls at runtime, so every silent-break hit
   needs an interaction check. Dev and build are two runtime lanes: one named
   validation each, plus a `console-baseline`.
7. Write the packet with §7 filled in: settled rows, plus `needs_user` rows for
   triggered questions. Decision Records for the path and every High / blocker /
   required subsystem. Run the validator.
8. Report in chat: the conclusion, the questions if any, and where the defaults
   are listed. On an answer: update §7, recompute what it affects, validate again.
9. Stop. Do not open implementation plans.

## Output

1. `--output-dir` or the place the user named, else
   `<project-root>/.vue2-to-vue3-upgrade-analysis`; for A→B the root is B, since
   A stays untouched. Write there and state the absolute path; do not ask. A
   caller that owns an evidence root must pass `--output-dir`.
2. Bundle: `vue2-to-vue3-upgrade-report.md`, `upgrade-summary.json` (≤12 KiB),
   `inventory.json` when profiled, `decision-records/*.md`.
3. Multi-batch:
   `<entry-kind>/<slug>__variant-<v>__scope-<s>/` + `BATCH-INDEX.md`.
4. Prose ZH; enums/paths/URLs verbatim. Contract:
   `references/report-contract.md`.

## Validator

```shell
python -m unittest discover -s tests -v   # maintainer self-test (run inside <skill-dir>)
python -B "<skill-dir>/scripts/validate_report.py" <report.md>
python -B "<skill-dir>/scripts/validate_report.py" --evidence-dir <evidence-dir> [--json]
python -B "<skill-dir>/scripts/validate_upgrade_summary.py" <upgrade-summary.json>
python -B "<skill-dir>/scripts/preflight.py" --project-root <dir> [--json]
python -B "<skill-dir>/scripts/profile_inventory.py" --project-root <dir> [--json] [--output <inventory.json>]
```

Exit `0` pass / `3` errors / `4` missing. Pass = shape only. Fixtures:
`fixtures/valid-report*.md`, `decision-records/`, `evidence-complete/`.

## Completion gate

| Field | Values |
|---|---|
| `analysis_status` | `partial` / `blocked` / `complete` |
| `decision_status` | `needs_choice` / `not_needed` / `decided` |
| `batch_implementation_gate` | `frozen` / `ready` (handoff only) |
| `implementation_readiness` | always `not_assessed` |

`complete` needs: preflight OK; profiled; path and axes written; recipes named,
not run; Node current and target contracts evidenced; no `needs_user` row left;
online evidence; Decision Records present; validator `0`. Gate `ready` also needs
lockfile `present` and every High / blocker / required row `decided`. Otherwise
`partial` + `frozen` is a valid endpoint.

## Context budget and portability

Return `upgrade-summary.json` by default. Load the full report only for a named
section, one decision record for a named decision, and inventory only for a
named evidence question. The output bundle must validate and remain useful
when every other Skill folder is absent.

## References

**Minimum load (every run):** `references/environment-preflight.md`,
`references/subsystem-inventory.md`, `references/user-decision-catalog.md`; plus
`references/report-contract.md` before writing any packet — the validator
enforces fields listed only there.

**On demand:** `references/dual-entry-and-batching.md`,
`references/migration-path-ladder.md`, `references/impact-and-validation.md`,
`references/implementation-sequencing-constraints.md`,
`references/official-docs-index.md`, `references/named-migration-recipes.md`,
`references/common-upgrade-patterns.md`,
`references/decision-record-schema.md`, `templates/decision-packet.md`,
`templates/decision-record.md`, `scripts/`, `fixtures/`.
