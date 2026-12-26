---
name: delivery-explore
description: >-
  Explore open product directions, feature ideas, and implementation or tradeoff
  options grounded in codebase evidence when the target change is not yet locked.
  Use for 交付探索, 方向选型, 方案路线摸底, 机会地图, 权衡地图, “还想加啥 / what's missing”,
  or “基于代码看看还能做什么 / 比较几种方向”. Not for concrete change framing
  (use delivery-frame-spec) or pure read-only codebase Q&A; hands off only to
  delivery-frame-spec.
metadata:
  author: zyjhandsome
  version: "1.7.0"
  category: delivery
---

# Delivery Explore

Shared family protocol: `../delivery-frame-spec/references/family-contract.md`. Handoff schema and template: `../delivery-frame-spec/references/handoff-contract.md` + `../delivery-frame-spec/references/handoff-template.md` (Explore block). Question protocol: `../delivery-frame-spec/references/batch-clarification.md`. OpenSpec read-only lookup: `../delivery-frame-spec/references/openspec-adapter.md`.

## Stage load card

| When | Read |
|---|---|
| Always | This file; `../delivery-frame-spec/references/authorization-and-stops.md`; `../delivery-frame-spec/references/family-contract.md` (skip re-reading files already in current session context) |
| Output shape | `references/explore-output-template.md` |
| OpenSpec context lookup | `../delivery-frame-spec/references/openspec-adapter.md` (`inspect_change` read-only) |
| Before asking user | `../delivery-frame-spec/references/batch-clarification.md` (direction forks only; skip 6-axis change-lane sweep) |
| On stage exit (handoff) | `../delivery-frame-spec/references/handoff-contract.md` + `../delivery-frame-spec/references/handoff-template.md` (Explore block); scaffold via `../delivery-frame-spec/scripts/delivery_scaffold.mjs`, validate via `../delivery-frame-spec/scripts/validate_handoff.mjs` |
| Method layer (always) | `../delivery-frame-spec/references/method-discipline-inline.md` |
| Skip by default | frame/plan/execute SKILL bodies until transition; `../delivery-frame-spec/references/structured-presentation-adapter.md` |

## Iron Rules

1. No implementation code; no formal OpenSpec delivery state (`state_source.kind: none`, `artifact_revision: null`, `gate_status.status: n/a`); the map is never an approved spec.
2. Memory-first evidence; bind every selected or recommended direction to concrete paths/symbols/clusters (`code_anchors`).
3. Next skill only: `delivery-frame-spec` (or `null` when ending); `next_action` is always `null`. Never hand off to plan or execute.
4. For advice or exploration only, deliver inline findings and unresolved choices at S5. Keep a redacted, resumable summary per `family-contract.md` section 1, including under 会话停点覆盖. Never ask for a JSON relay.
5. For onward work, use the inline relay below. Never initialize, write project state or require an index just to explore. Resolve permitted read-only evidence sources per the family contract. Superpowers methods stay within the shared boundary.

## Overview

Pre-delivery exploration: map what the codebase already does, surface grounded opportunity directions, and help the user pick a candidate before formal framing.

```text
delivery-explore → delivery-frame-spec → delivery-plan-tasks → delivery-execute-verify
```

Enter when the problem, value or direction is unclear, including when a proposed fix may miss the underlying need. A clear goal with unresolved business rules goes to Frame. For diagnosis alone give a read-only answer.

## Capability roles

- **Codebase Memory MCP — primary evidence provider.** Discover tool schemas first. Typical sequence: confirm index readiness → `get_architecture` (overview/clusters/boundaries/hotspots) → `search_graph` / `query_graph` / `search_code` for user themes → `trace_path` / `get_code_snippet` for high-value candidates before recommending them. Index freshness rule: `family-contract.md` section 5. Never replace a graph query with an unbounded whole-repository dump.
- **OpenSpec — read-only context only.** Read active changes and main specs (via the adapter's `inspect_change`, including `openspec list --specs --json`) to avoid duplicate or conflicting suggestions. **Before the explore handoff is emitted and validated, it is forbidden to** call `create_change`, write `openspec/changes/<id>/` artifacts as delivery state, or invent a parallel Markdown state file. Creating the change belongs exclusively to `delivery-frame-spec` after direction selection.
- Reuse brainstorming only inside `method-discipline-inline.md`.
- **SubAgent — not used in explore.** Do not dispatch SubAgents for opportunity mapping.

## Start Here

`<skill-dir>` below is the absolute directory containing this `SKILL.md`.

1. Identify `<project-root>` and the exploration prompt.
2. Investigate code, logs, tests, documentation, earlier decisions and the actual affected user journey before asking. Verify whether the proposed fix addresses the observed problem. Prefer graph evidence and use permitted targeted alternatives if needed.
3. Recover read-only context: active OpenSpec changes and main specs (via `../delivery-frame-spec/references/openspec-adapter.md` `inspect_change`), recent commits, and README/product docs — only enough to orient. If OpenSpec is uninitialized (`cli-only`) or `unavailable`, note that existing OpenSpec changes were not checked, record the real status in `capability_snapshot.openspec`, and continue building the map.
4. Separate **Fact / Inference / Decision** on every material claim.
5. Compare real options by benefit, cost, risk, reversibility and constraints. State the evidence behind the recommendation and what would change it. Never manufacture alternatives.
6. For unresolved business preferences use as many focused waves as needed. Re-evaluate after each answer, carrying forward resolved decisions. Explain each choice and impact.
7. Run the **Direction Alignment Exit Check**.
8. For a formal inline transition generate and validate the observed snapshot. Skip this step when only reporting advice or when using an in-context summary:
   ```bash
   node "<skill-dir>/../delivery-frame-spec/scripts/delivery_scaffold.mjs" new-handoff delivery-explore --repo-root "<project-root>"
   node "<skill-dir>/../delivery-frame-spec/scripts/validate_handoff.mjs" - --repo-root "<project-root>"
   ```
9. When authorized, return the goal, evidence, direction, trade-offs, exclusions and remaining spec details to Frame automatically. Honor explicit stop signals.

## Stance

- Evidence before opinions. Multiple interesting directions are allowed; do not funnel into a single interrogative path too early. Prefer diagrams/tables when they clarify architecture or tradeoffs.
- When product choices become blocking for *which* direction to pursue, use batch clarification per the shared protocol. Direction selection is usually a **single** question after the map; if multiple **independent** forks remain, list them together in one wave. For a single question, an unambiguous「按推荐方向」counts as selecting that direction; a multi-fork wave still requires per-item choices.
- Gate asks (specification/implementation) are owned by frame/plan; explore only clarifies **direction** forks.

## Direction Alignment Exit Check

Before handing a selected direction to `delivery-frame-spec`, verify:

- `chosen_direction` states one candidate in the user's terms and names the problem/value it targets;
- every unresolved fork that could change the chosen direction is decided (independent forks via batch clarification);
- `non_goals` captures known boundaries, or says which boundaries remain for framing;
- evidence-findable gaps were investigated; remaining uncertainty is listed under `unknowns` without inventing decisions;
- key constraints are known, directional assumptions evidenced or explicitly confirmed and material trade-offs resolved. Only spec details remain. With one viable direction, include its rationale in the specification ask (D8). Never turn an unconfirmed preference into a user choice. Mark `selected` with concrete anchors only after this check. Otherwise use `needs_choice`.
- directions that touch user-visible UI, performance, or compatibility surfaces pass evidence-backed `quality_signals` as hints; Explore never sets the final quality profile.

This is candidate-direction alignment, not specification approval. Do not ask frame-owned scope/acceptance/irreversible questions merely to look complete; pass them as `unknowns`.

## Output Contract

Default: keep the map **inline** in the conversation (structure: `references/explore-output-template.md`, Chinese). Key sections: 探索结论 / 方向清单（主要收益、证据、影响面、采用代价或前提、改变推荐的条件、风险信号）/ 非目标 / 质量线索 / 未知项 / 推荐（首选 + 备选）.

Rules:

- Directions without a code or product-doc anchor are labeled **Inference** and ranked below evidence-backed ones.
- Do not invent persistence/privacy/public-API work as “easy wins.”
- Risk signals are hints for the frame route (`none` → likely Quick/Standard, `standard-likely` → Standard/Medium, `high-likely` → High); the frame stage re-derives route/risk from evidence. Never claim “规格已批准” or “可以开始实现.”
- Quality signals are plain hints in this family handoff; Frame re-derives `quality_profiles.visual` from repository evidence.
- Keep short exploration in context. At a key decision or interruption include a recoverable summary with excluded options and reasons. Follow the family recovery rules.

## Boundary vs `delivery-frame-spec`

When the user selects a concrete direction, verify the exit conditions and relay it to Frame. Reopen only a direction-changing gap.

## Handoff

Use `../delivery-frame-spec/references/handoff-contract.md` for formal transitions. Never falsify tool status. When OpenSpec is uninitialized or no formal snapshot is possible, pass findings in context to the Frame intake for permitted setup. Keep advice-only work read-only and explain recovery limits.

## Red Flags

- Creating OpenSpec/Markdown delivery state from explore — including `create_change` before the handoff is emitted/validated.
- Handing off to plan or execute; marking `selected` while a direction-changing fork remains.
- Treating Memory clusters/hotspots as product priorities without user intent.
- Writing implementation, scaffolds, or “quick spikes” that mutate the repo.
- Running unbounded repo-wide dumps instead of targeted queries.
- Presenting the exploration map as an approved spec.
- Stopping the whole explore because Superpowers or SubAgent is missing.

Any red flag: stop, correct course, and remain in explore or hand off cleanly without carrying false approval.
