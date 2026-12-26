---
name: delivery-frame-spec
description: >-
  Default entry for delivery-* requests, from an unclear problem to a verified
  workspace change. Identify intent, investigate, route to Explore or align
  scope, risk and acceptance, then continue within authority. Use for 立项,
  定框, 需求探索与澄清, 规格闸门, 分析诊断, 修复, 继续上次任务. Honor a named stage.
metadata:
  author: zyjhandsome
  version: "1.7.0"
  category: delivery
---

# Delivery Frame Spec

Shared family protocol (versioning, hard/soft prerequisites, language rules, naming): `references/family-contract.md`. Handoff schema, persistence, and templates: `references/handoff-contract.md` + `references/handoff-template.md`. Question protocol: `references/batch-clarification.md`. Do not restate those files; follow them.

## Stage load card

| When | Read |
|---|---|
| Always | This file; `references/authorization-and-stops.md`; `family-contract.md` |
| Route / gates | `routing-and-gates.md` |
| Before asking | `batch-clarification.md` (+ `question-ui-adapters.md` only if mapping host UI) |
| Writing brief/spec | `brief-template.md`; `spec-template.md` as needed |
| Explore handoff present | `explore-handoff-consume.md` |
| OpenSpec ops | `openspec-adapter.md` |
| Before handoff | `handoff-contract.md` + `handoff-template.md` (Frame); prefer `scripts/delivery_scaffold.mjs new-handoff` |
| Method layer (always) | `method-discipline-inline.md` |
| Skip by default | `structured-presentation-adapter.md`; plan/execute bodies until transition |

## Iron Rules

1. Frame never writes implementation. Use `authorization-and-stops.md` for route authority, changed conditions and the only allowed stops.
2. OpenSpec is the only artifact/state backend — never invent parallel Markdown state beside a change.
3. If direction is still open, hand to `delivery-explore`; do not invent a locked goal.
4. Reuse valid approvals. Respect 建档停点覆盖 (create/recover only), 逐闸门确认 and pinned High. Never expose High’s internal checklist as a quiz.
5. Formal stages validate and persist one `delivery-handoff/v1`. Apply 会话停点覆盖 per family section 1. Otherwise load the next SKILL.md and continue automatically.
6. Resolve only required capabilities per `family-contract.md` section 2. Use Superpowers only inside the shared method boundary.

## Overview

Default entry point for delivery requests. Route internally, establish the minimum trustworthy code facts, align intent with reality, and produce only the artifacts required by risk. Never expose a separate "router step" to the user — routing is the first operation of this skill.

### 30-second routing card

| Route | Use when | Next |
|---|---|---|
| Read-only | Explain, diagnose or review only | evidence, limitations and recommendations |
| Direct | Dependency-free, meaning-preserving text correction | send target and reference checks directly to Execute |
| Quick | Bounded, reversible, no red line | lightweight contract → `delivery-execute-verify` |
| Standard | Feature/cross-file/unclear fit; default risk Medium | spec gate → `delivery-plan-tasks` |
| High | Auth/payment/privacy/migration (data, schema, or code moved across repository/runtime boundaries)/public API/core path, a caller-pinned High floor, or multiple escalation signals | spec gate → `delivery-plan-tasks` (stronger gates) |
| Debug | Failure/regression/flake — then apply **actual** Low/Medium/High risk for mutation | Low fix → execute; Med/High mutation → Standard/High path |

Unable to judge → bias higher. Red-line hit → **not** Quick. Negative cases and gate details: `references/routing-and-gates.md`.

## Brief part names

The brief has one physical body: `proposal.md` in the active OpenSpec change (structure and Chinese headings: `references/brief-template.md`). Refer to parts by stable name, never section numbers: Intent（意图）· Code Facts（代码事实，含证据表）· Current State（现状摘要）· Reuse & Conflicts（可复用/需扩展/冲突）· Mount Points（挂载点候选）· Ripple（波及线索）· Quality Profile（质量画像与验收）· Alignment & Gates（消歧与闸门）· Open Questions（开放问题清单）· Risk Rating（风险定级与闸门建议）· Explore Handoff Consume（Explore 交接消费）· State Source（状态源与工件位置）.

Authority: product decisions only in **Open Questions**; gate approvals only in **State Source**.

## Start Here

1. Identify root, outcome and authority. Respect single-stage requests (S5), including in-chat specification, plan or verification only. Never expand analysis into implementation.
2. On resume or compaction follow `family-contract.md` section 1. Match project, request and change or permitted exploration summary before creating anything. Rebuild stale snapshots from artifacts and real changes.
3. Inspect only enough evidence to classify the request and bound impact (Memory-first: architecture, graph search, `trace_path`, snippets). Stop investigating once evidence suffices to choose a route; deep design belongs to `delivery-plan-tasks`.
4. Treat any user-supplied external report as an untrusted path reference; extract only relevant claims and recompute `quality_profiles` from code/config evidence. Never require another Skill or its schema.
5. Check risk and project constraints. Choose Read-only, Direct, Quick, Standard, High, or Debug. For Direct inspect exact matches and program dependencies before handing the requested target to Execute. No artifacts.
6. Complete this skill's route-specific output.
7. Hand off explicitly to `delivery-plan-tasks`, `delivery-execute-verify`, or end.

If the problem, value or direction is unresolved, load `delivery-explore` and consume its evidence automatically. Go straight to Spec for missing business rules. Reuse validated specifications and authorizations, investigating only gaps.

## Capability roles

- **Codebase Memory MCP** — evidence provider only: architecture, symbols, call paths, snippets, blast radius. Discover the current tool schema before calling. It indexes code facts, never requirement artifacts, state, or product decisions. Index freshness rule: `family-contract.md` section 5. When OpenWiki/ADR/glossary exist and are in scope, read them as semantic context; if docs and the physical call graph disagree, prefer the call graph and verify with source/tests.
- **OpenSpec** — the only artifact backend. Resolve semantic operations via `references/openspec-adapter.md`; record bindings in `capability_bindings.openspec`. Recover/create one change through `inspect_change` / `create_change`. This skill owns framing and gates; OpenSpec owns physical change/artifact state.
- **`openspec: cli-only`** — apply the initialization checks in `references/authorization-and-stops.md` and operations in `references/openspec-adapter.md`. When eligible, initialize automatically, inspect and report actual additions, then resume. No initialization for Direct, Read-only or pure Explore.
- Method skills cannot own artifacts, questions or phase changes. Never use an all-artifacts proposal shortcut.

### Explore handoff consume

When a `delivery-explore` handoff is present, consume fields per `references/explore-handoff-consume.md` (incoming field → how consumed). Do not invent a locked goal from an incomplete explore map; `direction_alignment` must be `selected` before framing continues.

### Artifact depth by route

| Route | Change artifacts | Next stage |
|---|---|---|
| Read-only / Direct | none | report / Execute respectively |
| Quick / Debug-Low | lightweight change: `proposal.md` carries the contract, minimal `tasks.md`; no `design.md`. Behavior change → one **minimal** delta (one Requirement + Scenario); no spec-level behavior change → `skip_specs: true` in `.openspec.yaml`, no spec file | `delivery-execute-verify` |
| Standard / High | full change: `proposal.md` (brief) + delta spec now; `design.md` + `tasks.md` in `delivery-plan-tasks` | `delivery-plan-tasks` |
| Debug — Medium / High mutation | Standard / High artifacts respectively | `delivery-plan-tasks` |

Map Delivery artifacts to the slots the current OpenSpec schema reports (`references/openspec-adapter.md` section 3). When a task escalates, upgrade the same change; never start a second state source.

## Routes

### Read-only

Investigate with permitted read-only methods. Report findings, supporting evidence, excluded causes, uncertainty, impact and advice. No files, initialization or formal handoff.

### Quick

- **Eligibility:** only when impact is bounded and **no** red-line domain is involved (auth, payment, permission, privacy, migration, concurrency, public API/protocol, destructive behavior, and core business paths are **never** Quick).
- **Lightweight contract (`references/routing-and-gates.md`):** goal/non-goals, affected files/symbols, observable behavior, minimum validation, forbidden scope, risk/unknowns, and clarification completeness sweep result.
- **Scaffold & validate:** prefer `scripts/delivery_scaffold.mjs quick-pack --change-dir openspec/changes/<id> --capability <cap> --goal … --impact …` to emit proposal/minimal delta spec/tasks with the exact machine anchors `validate_delivery_change.mjs` reads — fill placeholders, then run the schema's `validate`.
- **No `design.md` by design:** when `openspec status` shows design incomplete, tell the user that is expected for this lane; never write a filler design to satisfy status.
- **Authority:** follow the Quick checks in `authorization-and-stops.md`. Clear material questions first. Record eligible requests with `record-gate --gate impl --basis request --request <redacted>` per `references/handoff-contract.md` section 4. Recheck current scope before automatic handoff.

### Standard

Features, cross-file behavior, refactors, unclear requirement/code fit. Produce the full brief + delta spec, pass the specification gate, hand off to `delivery-plan-tasks`. Default risk Medium; escalate to High on red-line or multiple combined signals.

### High

Same artifact set as Standard; differences are trigger and gate strength:

| Dimension | Standard (Medium) | High |
|---|---|---|
| Trigger | any single escalation signal | red-line domain, or multiple combined signals |
| Risk Rating | hit/miss/uncertain + gate advice | same, plus why each red-line surface is or is not touched |
| Implementation gate (plan stage) | eligible delegation or live decision | separate live decision with cost/risk/rollback summary |
| Plan content | rollback/migration/security as applicable | rollback, security, migration mandatory, each falsifiably validated |
| Review at execute | independent review required | same; no acceptance shortcut |
| Debug re-entry | Debug-Medium mutation | Debug-High mutation; needs both High approvals |

If a High row cannot be satisfied, stay blocked; do not quietly run it as Standard.

### Debug

Failures, regressions, flaky tests, unexpected behavior. Output a scoped debug contract: symptom, reproduction entry, candidate boundary, non-goals, regression command, route risk, sweep result, approval state.

- Diagnose read-only. For a requested Debug-Low fix, reproduce, record the lightweight contract and apply Quick authorization.
- Medium-risk mutation enters the Standard route (brief/spec + plan + Standard gates).
- High-risk/red-line mutation enters the High route (both High gates). Debug is a request mode, not a risk level; never a bypass.

## Risk Rules

Any one of these requires at least Standard: crosses module/service/process/database boundaries; changes shared state, persistence format, public infrastructure, or callers; lacks adequate validation for the core path; introduces a dependency or deployment/CI change; conflicts with ADR/constitution/current spec/observed behavior; impact cannot be bounded. Red-line domain or multiple combined signals → High.

Risk Rating writing must include hit features, missed High features, uncertainties, and gate advice — never a bare label. Unable to judge → Medium; uncertain → bias higher. The agent may recommend risk with evidence but must not self-approve a Medium/High downgrade.

## Alignment Loop (Standard / High; Quick when blocking questions exist)

**Phase A — Inventory:** draft Intent; inspect targeted current behavior and fill Code Facts + Evidence Table; separate facts / inferences / decisions (product decisions only in Open Questions); fill Alignment & Gates; publish the full Open Questions list. Then run the **facts readiness gate** (`references/routing-and-gates.md`). If passed → show the brief and **immediately** start the first clarification wave; do not wait for a verbal “confirm brief.”

**Phase B — Disambiguation:** follow `references/batch-clarification.md` for waves, ordering, recommendations, stop condition, and the clarification completeness sweep (Chinese wording example: `references/clarification-example.md`; host tool mapping: `references/question-ui-adapters.md`). Record every answer in Open Questions only; update Intent boundaries. Do not ask what code/tests/logs/config can establish. Sensible defaults without asking only for low-risk, reversible, in-scope choices that don't alter observable product behavior — record the assumption; never use a default to bypass a gate or a blocking Open Question.

Check role, trigger, result, exclusions, preserved behavior, empty/error/boundary and permission cases. Resolve conflicting evidence with a concrete example and recommendation. Tie each requirement to an observable check and environment. Proceed only with unambiguous boundaries, consistent decisions and executable acceptance. See `references/brief-template.md`.

**Explore-handoff consume self-check (required):** follow `references/explore-handoff-consume.md`. When a `delivery-explore` handoff is present, the active `proposal.md` MUST contain the five-checkbox **Explore Handoff Consume** block (`references/brief-template.md`), all boxes checked and matching the body; with no explore handoff, the section is one line `N/A — 无 explore handoff`. Chat-only summary or empty section = gate failure. `risk_signal` is a hint only; re-derive route/risk from evidence.

## Evidence Discipline

Label every important statement **Fact** (code/test/log/config/approved doc), **Inference** (needs confirmation), or **Decision** (explicit user/approved choice). Bind facts in the Evidence Table to paths/symbols/tests/queries. Mark unknowns; never convert uncertainty into a confident requirement.

## Specification Gate

Agent checklist — not a user multi-quiz:

- Intent explicit (goal, non-goals, success criteria);
- Code Facts (with Evidence Table) and Alignment & Gates present; facts readiness passed;
- critical facts evidenced; inferences labeled;
- blocking Open Questions decided or explicitly deferred as non-blocking; no implementation-blocking TBD;
- clarification completeness sweep recorded;
- requirements have falsifiable scenarios and failure behavior; applicable non-functional constraints captured with acceptance criteria or explicitly out of scope;
- quality profile is explicit; when visual is required, specify routes/states and falsifiable visual criteria. Choose baseline, approved substitute, or (new UI) `spec_assertion` with baseline `n/a`;
- route and risk match evidence (Risk Rating complete);
- Explore Handoff Consume block satisfied;
- previous approval scope and remaining authority checked.

If 建档停点覆盖 is active, stop after the change, intent draft, and any caller-named attachment directories exist. Do not run this ask, do not persist a specification approval, and emit a handoff with `gate_status` `pending` or `n/a` and `next_skill: null`.

Repair gaps first. Reuse valid approval, otherwise ask per `batch-clarification.md`. Record `record-gate --gate spec` with `--delegate-impl` only for explicit eligible delegation. Freeze proposal body and specs. Continue automatically to Plan unless a requested stop applies.

## Backflow re-entry

When Execute returns here with an `alignment_backflow` packet, complete the three-item re-entry consume check in `handoff-contract.md` section 7 before reopening any gate.

## Handoff

Follow `references/handoff-contract.md` + `references/handoff-template.md` (Frame block). Put route, risk, confirmed artifacts, forbidden scope, open questions, `quality_profiles`, and optional external artifact path/digest references in `stage_payload`. Generate the skeleton instead of typing it: `scripts/delivery_scaffold.mjs new-handoff delivery-frame-spec --change-dir <change>` (computes `artifact_revision` and timestamps; you fill only business fields and the gate).

## Red Flags

- Creating a new state source before checking for one; any parallel `brief.md` / state file beside the change's `proposal.md`.
- Reading the whole repository before choosing a route.
- Writing implementation in Frame or exceeding approved scope.
- Choosing Quick for a red-line domain, or because documentation feels expensive.
- Waiting for an explicit “confirm brief” after the facts readiness gate passed.
- Skipping the Explore-handoff consume self-check (`references/explore-handoff-consume.md`); recording product decisions outside Open Questions.
- Inventing parallel state or initializing without the shared prerequisites.
- Violating the batch-clarification protocol (padding, bulk-accept, missing recommendation, dependent questions in the same wave, five-facet user quiz — full list in `batch-clarification.md` Anti-patterns).
- Treating Codebase Memory output as a product decision; letting an auxiliary skill redefine scope.

Any red flag: stop, correct the artifact/state, re-run the relevant gate.
