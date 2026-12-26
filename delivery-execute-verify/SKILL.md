---
name: delivery-execute-verify
description: >-
  Implement approved task sets or scoped defect/debug contracts with TDD and
  verify completion with fresh runtime and spec evidence. Use for 开始实施,
  按 tasks.md 执行, 按已批准范围修复缺陷, 新鲜验证, 确认是否已完成, or verified
  handoff. Does not sync or archive OpenSpec changes (route archiving to the
  resolved OpenSpec `archive_change` operation).
metadata:
  author: zyjhandsome
  version: "1.7.0"
  category: delivery
---

# Delivery Execute Verify

Shared family protocol: `../delivery-frame-spec/references/family-contract.md`. Handoff schema and template: `../delivery-frame-spec/references/handoff-contract.md` + `../delivery-frame-spec/references/handoff-template.md` (Execute block). Question protocol: `../delivery-frame-spec/references/batch-clarification.md`. OpenSpec operations: `../delivery-frame-spec/references/openspec-adapter.md`.

## Stage load card

| When | Read |
|---|---|
| Always | This file; `../delivery-frame-spec/references/authorization-and-stops.md`; `../delivery-frame-spec/references/family-contract.md` |
| Before formal mutation | Preflight and current authority |
| Task loop / TDD | `references/implementation-loop.md` |
| Parallel / SubAgent | `references/subagent-orchestration.md` (only when not default-inline) |
| Before verified | `references/artifact-gate-checks.md` (G1–G9 as applicable) + `references/verification-template.md`; visual-required also loads `references/delivery-visual-evidence-template.md` |
| Close-out | Prefer `../delivery-frame-spec/scripts/delivery_scaffold.mjs close-out` |
| Method layer (always) | `../delivery-frame-spec/references/method-discipline-inline.md` |
| Skip by default | upstream deep templates already consumed |

## Iron Rules

1. Apply `authorization-and-stops.md`. Direct has its own path. Formal implementation requires a current live, request or delegated basis.
2. No completion / merge / “done” language while required validation is failing or stale.
3. Ends at `overall_status: verified` + `stage_payload.archive.status: deferred_to_openspec` — **never** sync/archive OpenSpec inside this skill.
4. Default execute inline; parallel SubAgents only when independence checks pass. Trust diffs and reviews, not SubAgent summaries alone.
5. Validate and persist formal handoffs per the shared contract, observing 会话停点覆盖. Resume upstream automatically on backflow. Report S1 after verified close-out with archive deferred.
6. Resolve only required capabilities per `family-contract.md` section 2. Medium/High require independent review. Apply the method boundary even with Superpowers loaded.

## Direct

Before formal preflight, recheck the target, dependencies and project rules against the shared Direct exclusions. Inspect status and preserve existing changes. Edit only the authorized text, inspect the exact diff, run the smallest applicable check and report evidence. No OpenSpec change, handoff, independent review or tool setup. Stop editing and reroute on behavioral impact. For verification-only requests inspect the actual result and report without extending authority.

## Overview

Implement only approved scope, keep authoritative tasks synchronized, switch to evidence-driven debugging on failure, and require fresh runtime plus specification evidence before completion. Close-out: when the Fresh Verification Gate and review gates pass and all authoritative tasks are complete, end at `verified`, write evidence, and hand archive to the resolved OpenSpec `archive_change` operation. Commit / push / PR remain user-gated. Deployment, rollout, and post-release monitoring are out of scope.

## Input Contract

Standard/High require: a compatible `delivery-handoff/v1` snapshot whose revision matches current OpenSpec state (from chat, or the change's persisted `handoff.json`); unique state source; approved plan/tasks; route/risk and implementation-gate record; validation commands; forbidden scope.

Quick/Debug-Low require the current contract, accepted scope, files, observable result, tests, risk and implementation record. Rebuild stale snapshots from actual artifacts.

Debug diagnosis may remain read-only. Apply Quick, Standard or High by actual fix risk. Respect both High gates.

If inputs are missing, return to `delivery-frame-spec` or `delivery-plan-tasks`. Do not invent an implicit requirement during implementation.

## Capability roles

- **OpenSpec — the only execution backend.** Resolve `inspect_change`, `apply_tasks`, `continue_artifacts`, `validate_structure`, `verify_coherence`, `archive_change` as needed. OpenSpec tasks are the only task state. **Do not** invoke `archive_change` here and do not silently sync delta specs; after verified close-out, point `next_action` at the resolved archive operation.
- **Codebase Memory MCP — impact evidence.** Locate implementation and failure paths, check actual blast radius against planned scope, identify affected callers/tests, review final diff impact. Refresh the index after edits before relying on impact evidence (`family-contract.md` section 5). Never a task store or state source.
- Within `method-discipline-inline.md` borrow TDD, systematic debugging and verification-before-completion.

## Preflight

Before editing:

1. Recover state and current task.
2. Compare the implementation gate line in `proposal.md` with `implementation_gate` and current revision. Run `scripts/validate_delivery_change.mjs <change> --preflight`. Recheck live instructions, conditions, scope, risks, affected decisions and G8 before each mutation. Return expired authority for re-evaluation per `handoff-contract.md` section 4.
3. Confirm exact task scope, files/symbols, validation, dependencies; route any new uncertainty through **Decision Routing** before mutation.
4. Inspect staged, unstaged and untracked files. Protect user work. Recheck G8 against active changes. Isolate or coordinate before touching overlapping paths. Never use delegation for overlap.
5. Run or confirm the task's baseline validation. If baseline fails, switch to systematic diagnosis; proceed only when evidence proves the failure pre-existed and is independent of the target behavior, and the user approves a degradation record (command, failure signature, independence evidence, unaffected checks, scope/risk, approver, time, expiry). If independence is unknown, block.
6. Stop if branch/artifacts diverged enough to invalidate the plan.

## SubAgent Orchestration

SubAgents are optional for parallelism; independent review for Medium/High `verified` requires an independent SubAgent **or** a human. Resolve the host's **actual maximum concurrency and worktree support** into `capability_bindings.subagents` — never infer capacity from desired parallelism. Choose execution mode from task facts; ask the user only when isolation, uncommitted state, cost, or destructive integration requires a decision.

**Default: inline.** Sequential fresh SubAgents when multiple well-specified tasks need clean context + two-stage review but shared integration makes parallel unsafe. Parallel batches only when 2+ tasks are dependency-ready with no overlapping files/shared mutable state, independent validation, isolated workspaces, and available slots.

Build a dependency/file-ownership graph from approved `tasks.md` (Quick/Debug contract = single node unless it defines independent subtasks). Same-file tasks run sequentially; after each wave: review, integrate, validate, then next wave.

Worktree/git mutations require the same user authorization as ordinary git ops. Never stash/commit/discard user uncommitted changes to enable worktrees.

SubAgent packets must be self-contained (scope, files, validation, return format); SubAgents must not edit global task state or reinterpret scope from whole-chat context. Statuses: `completed` | `completed_with_concerns` | `needs_context` | `blocked` (Chinese labels and full checklists: `references/subagent-orchestration.md`). Main Agent inspects the real diff, runs spec then quality review, integrates, validates, then updates OpenSpec tasks — never trust the summary alone.

## User decision clicks

Fixed-choice decisions in this stage (missing go, baseline degradation acceptance, colliding user changes, destructive/irreversible external action, cost-affecting mode override, commit/PR/merge choice) follow the shared batch-clarification protocol. Reuse a recorded authorization while its exact operation and conditions remain unchanged. Scope ambiguity returns to `delivery-frame-spec`; design/task ambiguity returns to `delivery-plan-tasks`.

## Task Loop

For each ready task: mark only it in progress → load only its required context → write a failing behavior test when appropriate → confirm it fails for the intended reason → minimal implementation → task-level validation to green → refactor under passing tests → check diff against allowed/forbidden scope → record evidence and mark only proven work complete → next dependency-ready task.

Do not bulk-check tasks at the end. Do not uncheck unrelated tasks because final integration failed; reopen only affected work plus the final verification gate.

## TDD Rules

RED → GREEN → REFACTOR for behavior changes and bug fixes when infrastructure supports it.

**Timing guard (required):** never issue the failing-test edit and the production-code edit in the same parallel tool batch. Sequence: write the failing test only → run and **observe** RED for the intended reason → minimal implementation → observe GREEN. If this agent wrote implementation before its test, remove that unverified implementation and restart with RED (never delete pre-existing user code).

If TDD is genuinely unsuitable, record why, the approved alternative, and the residual coverage gap. Do not install a large framework solely for ceremony.

## Systematic Debugging Switch

Reproduce and record evidence before repair. Apply the shared debugging loop in `method-discipline-inline.md` including early backflow and the three-failure limit across sessions. Update obsolete assertions only when approved behavior changed. Retain coverage and run the original case and regressions.

## Decision Routing and Alignment Backflow

| Discovery | Return/update |
|---|---|
| wrong underlying goal | `delivery-explore` with evidence |
| fact establishable from code/tests/logs/config | investigate and record |
| behavior or acceptance wrong/unknown | `delivery-frame-spec` (brief/spec + approval) |
| design/decomposition, cost, migration, compatibility, rollback, or operations wrong/unknown | `delivery-plan-tasks` (design/tasks/readiness + gate) |
| low-risk reversible detail inside approved scope | decide in the current task; record rationale |
| current-stage authorization/exception needed | ask here via user decision clicks |
| impact expands or red-line domain appears | `delivery-frame-spec` (risk/route/gates) |

Pause affected mutation before backflow; update authoritative artifacts before continuing code. Every return to frame/plan carries this packet in the task/verification record and handoff:

```text
alignment_backflow:
  discovery / evidence / affected_scope / invalidated_artifacts /
  decision_needed / recommended_resolution / resume_point
```

The re-entering stage runs the three-item consume check in `handoff-contract.md` §7. Cascading invalidation: spec change invalidates plan/tasks/readiness/gate/affected acceptance/final verification; plan/tasks change invalidates readiness/gate/affected validation/final verification; detail change invalidates affected task validation and final verification. After correction: re-run the affected gates, resume only affected tasks, and always run fresh final verification before close.

## Fresh Verification Gate

Immediately before any completion claim:
1. Run `references/artifact-gate-checks.md` items G1–G9 as applicable. G9 is mandatory when `quality_profiles.visual=required`: create and validate this family’s own `delivery-visual-evidence/v1` record covering the approved revision and required states against their baseline, substitute, or new-UI `spec_assertion` (an external report may be cited by path/digest, never required or validated as Delivery state).
2. Before running the full final set bind the actual files per `references/verification-template.md`. Record run times, results, exit codes and failure counts. Recheck revisions after testing.
3. Verify each Requirement/Scenario against implementation and check diff/impact against the plan and forbidden scope.
4. Run risk-appropriate code review → resolve CRITICAL, fix or explicitly accept WARNING → record commands, time, outputs, and residual risk.

Runtime tests prove current runtime/static state; OpenSpec verify proves spec completeness/coherence. Neither substitutes for the other.
Functional smoke and code review do not substitute for required visual evidence.

## Verified close-out protocol

Trigger (all required):
- Implementation go recorded and every authoritative task `- [x]` (or lightweight contract fully done).
- Fresh Verification Gate freshly passed with recorded evidence, and spec coherence check passed with no blocking gaps.
- Medium/High need an independent SubAgent or human pass or explicitly accepted warnings, no CRITICAL. For Low review exceptions apply the S2 rule in `authorization-and-stops.md`.
- No open blocking residual.

Record `verification.md`, including passed, failed and unexecuted checks, effects and recovery. Missing essential evidence means S4 and blocked after remaining checks. On success defer archive and report the resolved entry point.

Use the close-out wizard to eliminate hand-written close-out JSON: `../delivery-frame-spec/scripts/delivery_scaffold.mjs close-out --change-dir <change> --review-status pass --reviewer <id> [--visual-report <report.md>] [--approved-by <who>]`. It checks every approved final command against `verification.md`, reads required visual IDs from the approved matrix, checks the report against the implementation-gate revision, and persists the validated `handoff.json` — it never runs archive or git. The review/evidence flags describe work that already happened; the wizard is a recorder, not a substitute for the gates.

Must not claim verified when any required validation failed or was not freshly run, any authoritative task remains open, or Medium/High independent review is missing. Non-blocking residuals (optional release smoke, accepted WARNINGs, `no writeback needed`) do not block close-out when recorded in evidence.

Complete any authorized documentation updates before final validation. Record whether other writeback is needed.

## Review

Review for correctness and edge/failure behavior; security/privacy/permission where applicable; migration/rollback/compatibility; maintainability and project patterns; tests and falsifiability; unintended scope and user changes. Treat review suggestions as hypotheses: verify before changing; re-run affected and final validation after fixes.

## Handoff

Follow the shared contract and template (Execute block). Put execution, verification, review, archive deferral, and alignment backflow in `stage_payload`; persist `handoff.json` after validation. Never project `closed` or an archive path before OpenSpec archive actually completes.

## References

Read as needed:

- `references/implementation-loop.md` — task/debug records, TDD timing guard
- `references/verification-template.md`
- `references/artifact-gate-checks.md` — G1–G9
- `references/subagent-orchestration.md` — Chinese templates and checklists
- `scripts/validate_delivery_change.mjs`
- `../delivery-frame-spec/scripts/delivery_scaffold.mjs` — new-handoff / quick-pack / close-out scaffolds
- `tests/test_template_anchor_consistency.mjs` — run whenever templates or `validate_delivery_change.mjs` anchors change

## Red Flags

- Editing without current authority.
- Required validation failing or not freshly run; "retry passed, therefore flaky"; OpenSpec verify treated as proof tests pass.
- Tasks bulk-checked/unchecked; tests deferred until all implementation ends.
- Parallel agents sharing files/state, dispatched before prerequisites integrate, or worktrees created over user uncommitted changes.
- A SubAgent given vague scope, whole-chat context, or permission to edit global task state; its summary trusted without diff, review, and integration validation.
- Medium/High `verified` without an independent review record.
- Scope expanding without artifact/risk backflow; returning upstream without the `alignment_backflow` packet; re-asking an unchanged recorded authorization.
- Merge recommendation or “done” language before evidence; review skipped for a closing release window.
- Syncing delta specs into `openspec/specs/` or moving the change to archive from this skill; claiming `closed`/archived when only this skill's gate passed.
- Violating the batch-clarification protocol (see its Anti-patterns).

Any red flag blocks verified close-out.
