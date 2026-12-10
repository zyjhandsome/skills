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
  version: "1.6.3"
  category: delivery
---

# Delivery Explore

Shared family protocol: `../delivery-frame-spec/references/family-contract.md`. Handoff schema and template: `../delivery-frame-spec/references/handoff-contract.md` + `../delivery-frame-spec/references/handoff-template.md` (Explore block). Question protocol: `../delivery-frame-spec/references/batch-clarification.md`. OpenSpec read-only lookup: `../delivery-frame-spec/references/openspec-adapter.md`.

## Stage load card

| When | Read |
|---|---|
| Always | This file; `../delivery-frame-spec/references/family-contract.md` (skip re-reading files already in current session context) |
| Output shape | `references/explore-output-template.md` |
| OpenSpec context lookup | `../delivery-frame-spec/references/openspec-adapter.md` (`inspect_change` read-only) |
| Before asking user | `../delivery-frame-spec/references/batch-clarification.md` (direction forks only; skip 6-axis change-lane sweep) |
| On stage exit (handoff) | `../delivery-frame-spec/references/handoff-contract.md` + `../delivery-frame-spec/references/handoff-template.md` (Explore block); scaffold via `../delivery-frame-spec/scripts/delivery_scaffold.mjs`, validate via `../delivery-frame-spec/scripts/validate_handoff.mjs` |
| Superpowers missing | `../delivery-frame-spec/references/method-discipline-inline.md` |
| Skip by default | frame/plan/execute SKILL bodies until transition; `../delivery-frame-spec/references/structured-presentation-adapter.md` |

## Iron Rules

1. No implementation code; no formal OpenSpec delivery state (`state_source.kind: none`, `artifact_revision: null`, `gate_status.status: n/a`); the map is never an approved spec.
2. Memory-first evidence; bind every selected or recommended direction to concrete paths/symbols/clusters (`code_anchors`).
3. Next skill only: `delivery-frame-spec` (or `null` when ending); `next_action` is always `null`. Never hand off to plan or execute.
4. Stage exit: emit and validate one complete `delivery-handoff/v1` object **once when leaving explore** (do not emit intermediate JSON on mid-stage turns while waiting for the user's choice). Default delivery is inline in conversation — never write under `openspec/changes/`; write a copy only if the user explicitly names a save path. When `direction_alignment: selected` and transition is allowed (`memory: ok`, `openspec: initialized`, user wants framing), follow the chain relay rule (`family-contract.md` section 1), including 会话停点覆盖: if the caller required this session to end after the current stage, emit the validated handoff (`next_skill: "delivery-frame-spec"`, optional user-named copy) and stop so the next session can enter Frame; otherwise, if the host can load skill files directly (e.g. Claude Code / Cursor), read `../delivery-frame-spec/SKILL.md` and continue in the same session; only when the host cannot, tell the user「请使用 delivery-frame-spec」.
5. Hard prerequisites for this stage: **Codebase Memory MCP** (evidence). OpenSpec is read-only context only — if `cli-only` or `unavailable`, do **not** abort exploration early: complete the map and allow advice-only end (`next_skill: null`), but transition to `delivery-frame-spec` requires `openspec: initialized`. **SubAgent is not required.** Superpowers is soft: if missing, use `method-discipline-inline.md` and set `superpowers: missing` or `inline`. On Memory runtime failure (or when the user asks to transition to Frame while OpenSpec is not `initialized`), stop and report per `family-contract.md` — no degraded exploration mode.

### Runtime failure report (Chinese, fixed 3 lines)

When a **hard** prerequisite fails at runtime, tell the user exactly:

```text
缺什么：<memory|openspec 的具体异常枚举或错误摘要>
能否降级：否（硬前提）；必须恢复后继续
下一步请你：<例如：修复 Memory 索引后回复继续 / 恢复 OpenSpec 后继续>
```

## Overview

Pre-delivery exploration: map what the codebase already does, surface grounded opportunity directions, and help the user pick a candidate before formal framing.

```text
delivery-explore → delivery-frame-spec → delivery-plan-tasks → delivery-execute-verify
```

Use this skill for open-ended ideation, opportunity mapping, “还想加啥功能？”, or when the product choice among directions is not yet locked. Do **not** use it when the user already named a concrete change (→ `delivery-frame-spec`), an approved spec needs a plan (→ `delivery-plan-tasks`), approved tasks need implementation (→ `delivery-execute-verify`), or the request is pure Q&A (Read-only via frame or a direct answer).

## Capability roles

- **Codebase Memory MCP — primary evidence provider.** Discover tool schemas first. Typical sequence: confirm index readiness → `get_architecture` (overview/clusters/boundaries/hotspots) → `search_graph` / `query_graph` / `search_code` for user themes → `trace_path` / `get_code_snippet` for high-value candidates before recommending them. Index freshness rule: `family-contract.md` section 5. Never replace a graph query with an unbounded whole-repository dump.
- **OpenSpec — read-only context only.** Read active changes and main specs (via the adapter's `inspect_change`, including `openspec list --specs --json`) to avoid duplicate or conflicting suggestions. **Before the explore handoff is emitted and validated, it is forbidden to** call `create_change`, write `openspec/changes/<id>/` artifacts as delivery state, or invent a parallel Markdown state file. Creating the change belongs exclusively to `delivery-frame-spec` after direction selection.
- **Superpowers / inline — method reuse, not owner.** Prefer Superpowers `brainstorming` disciplines when loaded; otherwise follow `method-discipline-inline.md`. Never let method skills own artifacts or state.
- **SubAgent — not used in explore.** Do not dispatch SubAgents for opportunity mapping.

## Start Here

`<skill-dir>` below is the absolute directory containing this `SKILL.md`.

1. Identify `<project-root>` and the exploration prompt.
2. Run Memory-first evidence gathering (`get_architecture` → targeted `search_graph` / `query_graph` / `trace_path` / `get_code_snippet`). On Memory failure, stop with the 3-line report.
3. Recover read-only context: active OpenSpec changes and main specs (via `../delivery-frame-spec/references/openspec-adapter.md` `inspect_change`), recent commits, and README/product docs — only enough to orient. If OpenSpec is uninitialized (`cli-only`) or `unavailable`, note that existing OpenSpec changes were not checked, record the real status in `capability_snapshot.openspec`, and continue building the map.
4. Separate **Fact / Inference / Decision** on every material claim.
5. Produce an exploration map (Output Contract below): for each competitive direction state primary benefit, evidence anchor, blast radius, adoption cost/prerequisite, and what condition would change the recommendation.
6. Help the user select or refine **one** candidate direction (ask only direction-changing questions; wait for user answer before loading handoff docs).
7. Run the **Direction Alignment Exit Check**.
8. At stage exit, generate the skeleton from the target repository and backfill actual observed fields (`capability_snapshot`, `capability_bindings`, `stage_payload`, `stop_condition`, and `presentation`):
   ```bash
   node "<skill-dir>/../delivery-frame-spec/scripts/delivery_scaffold.mjs" new-handoff delivery-explore --repo-root "<project-root>"
   node "<skill-dir>/../delivery-frame-spec/scripts/validate_handoff.mjs" - --repo-root "<project-root>"
   ```
9. Hand off to `delivery-frame-spec` (reusing already-loaded shared docs in same-session relay while re-verifying working-tree dirty state and Memory index freshness), or end cleanly (`next_skill: null`, concrete `stop_condition`, `presentation.continue_prompt: "end"` or recovery prompt) if they only wanted advice or OpenSpec is not initialized.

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
- `direction_alignment` is `selected` once a single direction is chosen (with concrete `chosen_direction` and non-empty `code_anchors`). If a direction-changing fork remains → `needs_choice`, stay in explore and open the next clarification wave without emitting a handoff JSON yet; if the user only wanted advice (or stops before initializing OpenSpec) after choosing a direction → keep `direction_alignment: selected`, set `next_skill: null`, record a concrete `stop_condition`, and set `presentation.continue_prompt` to `end` (or the recovery prompt) rather than「请使用 delivery-frame-spec」.
- directions that touch user-visible UI, performance, or compatibility surfaces pass evidence-backed `quality_signals` as hints; Explore never sets the final quality profile.

This is candidate-direction alignment, not specification approval. Do not ask frame-owned scope/acceptance/irreversible questions merely to look complete; pass them as `unknowns`.

## Output Contract

Default: keep the map **inline** in the conversation (structure: `references/explore-output-template.md`, Chinese). Key sections: 探索结论 / 方向清单（主要收益、证据、影响面、采用代价或前提、改变推荐的条件、风险信号）/ 非目标 / 质量线索 / 未知项 / 推荐（首选 + 备选）.

Rules:

- Directions without a code or product-doc anchor are labeled **Inference** and ranked below evidence-backed ones.
- Do not invent persistence/privacy/public-API work as “easy wins.”
- Risk signals are hints for the frame route (`none` → likely Quick/Standard, `standard-likely` → Standard/Medium, `high-likely` → High); the frame stage re-derives route/risk from evidence. Never claim “规格已批准” or “可以开始实现.”
- Quality signals are plain hints in this family handoff; Frame re-derives `quality_profiles.visual` from repository evidence.
- If the user explicitly asks to keep notes, offer a disposable note path they choose; default is inline only.

## Boundary vs `delivery-frame-spec`

Explore asks “what *might* we do?” with an informal inline map; frame asks “what are we doing *this* change?” with brief/spec + gates + state source. If the user suddenly locks a concrete change (“就做这个”), stop expanding the map and hand off immediately with the chosen direction and evidence anchors. If framing finds the direction still genuinely open, frame sends the user back here.

## Handoff

Follow `../delivery-frame-spec/references/handoff-contract.md` and `../delivery-frame-spec/references/handoff-template.md` (Explore block). `next_skill: delivery-frame-spec` requires `direction_alignment: selected`, nominal `memory: ok` + `openspec: initialized`, and `stop_condition: ""`. Advice-only or OpenSpec-uninitialized exits keep `direction_alignment: selected` (when chosen) or `needs_choice` (when unchosen) with `next_skill: null`, concrete `stop_condition`, and non-forwarding `presentation.continue_prompt`. Explore handoffs are inline by default (copy to disk only at a user-specified disposable path, never `openspec/changes/`).

## Red Flags

- Creating OpenSpec/Markdown delivery state from explore — including `create_change` before the handoff is emitted/validated.
- Handing off to plan or execute; marking `selected` while a direction-changing fork remains.
- Treating Memory clusters/hotspots as product priorities without user intent.
- Writing implementation, scaffolds, or “quick spikes” that mutate the repo.
- Running unbounded repo-wide dumps instead of targeted queries.
- Presenting the exploration map as an approved spec.
- Stopping the whole explore because Superpowers or SubAgent is missing.

Any red flag: stop, correct course, and remain in explore or hand off cleanly without carrying false approval.
