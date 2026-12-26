# 方法纪律与 Superpowers 边界

四个阶段始终遵循本文件。可用时借用方法，缺失时使用下列内联纪律并记录 `source: delivery-inline`。优先遵守用户、宿主和项目的强制约束。

## Superpowers 已加载时的边界

- brainstorming 借用先调查再比较的方法。提问走 `batch-clarification.md`，不写 `docs/superpowers/specs/`，不强制跳往 writing-plans。禁止探索时修改项目。
- writing-plans 借用任务依赖、签名、断言与评审重点。不写 `docs/superpowers/plans/`，不插入提交或额外派发步骤。不得用 openspec-propose 一次跨过闸门。
- subagent-driven-development / executing-plans 可借用自含任务包与规格、质量双审。禁止按 “Rulings, not stalls” 裁决业务分歧，按 `alignment_backflow` 回流。子任务不得再派发、自动提交或另设任务台账。
- test-driven-development、systematic-debugging、verification-before-completion 可借用，仍需适用的 G1–G9 与验证报告。不自动转 finishing-a-development-branch。using-git-worktrees 仅在已授权时使用。

## 探索 / 定框（对应 brainstorming）

- 存在实质分叉时比较真实候选，给出依据和推荐。若只有一个合理方向，按 Explore 退出条件检查。
- 不把探索地图当成已批准规格；不替用户锁定产品范围。

## 计划（对应 writing-plans）

- 任务必须是纵向行为切片，含真实路径/符号与可证伪验证。
- 不为“占满并行槽”强拆任务；共享可变状态则顺序执行。

## 实施 · TDD 时序（对应 test-driven-development）

- 行为变更：先只写失败测试 → 观察 RED（正确原因）→ 最小实现 → 观察 GREEN → 再重构。
- **禁止**同一并行工具批次里同时改失败测试与生产代码。
- 若本 Agent 已先写了未经验证的实现：撤掉该实现，从 RED 重来（勿删用户既有代码）。
- 写测试前说明哪项缺失行为会使测试失败，独立推导期望值，避免复用被测构造逻辑。
- TDD 确实不适用时记录原因、替代验证与残留覆盖缺口。

## 调试（对应 systematic-debugging）

失败时暂停普通实施：复现 → 证据（日志/输入/环境）→ 限定失败路径 → 一个可证伪根因假设 → 一次最小实验 → 修根因 → 重跑原复现与回归。  
单次重试通过不能证明偶发。旧断言与新批准行为冲突时保留旧失败证据，按已批标准更新期望并保留原覆盖。不得因失败降低验收。

按失败用例与错误特征标识同一故障，在现有任务或验证记录中持久化累计连续失败数、尝试假设、证据、已排除原因、影响、回流次数和恢复点。换写法、切会话、压缩或重命名不清零。没有新证据或可检验假设立即停止该路径。同一故障连续 3 次修复失败必须停止修补并重新分析。能定位时提前回流，方向错回 Explore，业务或验收冲突回 Frame，设计或依赖错误回 Plan，实现缺陷由 Execute 自修，环境先尝试获准恢复。回流携带原包，核对失效级联并复核授权。第二次回流仍未解决，停止重复尝试，说明实际缺失项，按 S2/S3/S4 处理并继续其他获准工作。

## 完成前验证（对应 verification-before-completion）

- 声称完成 / `verified` 前：跑当前完整验证集，读退出码与失败计数；规格核对与运行时证据缺一不可。
- 任一必需验证失败或未新鲜跑过 → 禁止完成/合并话术。

## 审查（对应 requesting/receiving-code-review）

- Medium/High：`verified` 需要独立审查（独立 SubAgent **或** 人类）`pass`/`warn`，无 CRITICAL。
- 审查建议当假设：改前核实，改后重跑受影响验证与最终验证。

## 并行 / worktree（对应 dispatching-parallel-agents / using-git-worktrees）

- 默认 inline。仅当任务无共享可变状态、无文件重叠、验证独立、且宿主有空槽时并行。
- 不得为启用 worktree 而 stash/commit/丢弃用户未提交改动。
