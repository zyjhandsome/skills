# Delivery Family contract

本文件定义四个 `delivery-*` Skill 的包级兼容边界与全家族共享约定。它不是第五个用户可见 Router；四个阶段 Skill 仍是唯一入口。

## 目录

1. Family 版本
2. 硬前提与软依赖
3. 能力绑定记录
4. 语言与命名约定（全家族）
5. Memory 索引新鲜度规则
6. 交付自检
7. 升级与兼容规则

## 1. Family 版本

```text
family_version: delivery-family/1.7
handoff_schema: delivery-handoff/v1
presentation_schema: delivery-presentation/v1
structured_ui_schema: delivery-ui/v1
visible_skills:
  - delivery-explore
  - delivery-frame-spec
  - delivery-plan-tasks
  - delivery-execute-verify
```

四个 Skill 和共享 references 必须原子安装/升级。发现缺失阶段或共享文件时停止跨阶段转换并报告缺失项；不要临时复制规则或创建替代 Router。

**链式接力与恢复。** 用户未点名阶段时从 Frame 开始。允许转换时直接读取下一阶段 `SKILL.md` 继续，进度消息不要求回复。宿主确实无法加载时说明限制、已做尝试和入口。停点及审批以 `authorization-and-stops.md` 为准。

1. “继续”先按用户指定任务、项目、会话匹配活跃 change 或已授权会话摘要。唯一匹配直接恢复，多项合理候选才列出差异请选。上下文压缩或会话恢复后重读当前阶段 `SKILL.md` 和适用契约。
2. 已建档时核对正式工件、`handoff.json`、当前分支和已暂存/未暂存/未跟踪变更、批准绑定、失败计数及验证证据。快照过期以实际状态和正式工件为准，重建快照，保留有效授权，从首个未完成或失效步骤开始。未建档时先验证摘要中的事实。摘要不可得先重建可调查信息，只补问无法恢复的关键决定，绝不猜测授权。
3. 短探索只留上下文。复杂探索形成关键选择或即将中断时，在会话提供可复用摘要，含问题与目标、证据、用户决定、Agent 建议、排除项与原因、未决项及下一步。只复用宿主已获许可的可恢复记录，无持久化时说明恢复限制。不得为此写项目文件或要求用户搬运 JSON。建档后将已确认目标、边界和验收归入提案与规格，技术取舍归入设计，Quick 用既有契约。
4. 先脱敏再进入工件、命令参数、日志、测试证据或报告。将密钥、个人信息和无关内部数据换成占位符。保留最少必要原句、来源、授权条件和范围。边界不清回查授权原文，仍不明只问差异。脚本只能拦截部分常见模式，禁止先传原文再清理。

**会话停点覆盖。** `会话停点覆盖`、「本会话只执行一个 Wave / 不要加载下一个 Skill」要求本阶段结束即停。建档后保存校验过的快照，明确下一会话入口，不加载下一阶段。Explore 仅在会话给出摘要。`逐闸门确认` 单独使用时保留原闸门，不额外引入会话切换。

**建档停点覆盖（仅 Frame）：** 当调用方要求本会话只创建或恢复 change、禁止规格闸门（固定信号：`建档停点覆盖`，或「本波禁止规格闸门 / 只建 change」），Frame 可以创建 change、意图草稿和调用方点名的受管附件目录（附件不计入 `artifact_revision`），但不得询问范围批准、不得写入规格批准、不得把 `next_skill` 设为 plan 或 execute。handoff 的 `gate_status` 保持 `pending` 或 `n/a`，`next_skill: null`。这不是降级模式，也不改 schema。未出现这些信号时，Frame 仍走完整规格闸门。

**版本权威源与兼容口径：** 本文件是 `family_version` 的唯一权威声明；其他文件中的版本字符串只是当前值的复制。兼容性按 **major** 判定：同 major 的 minor 递增是向后兼容的加法式变更（新增可选字段、`x_` 扩展键、软依赖放宽），不触发停机。`validate_handoff.mjs` 只校验 major（接受 `delivery-family/1.x`）。

## 2. 硬前提与软依赖

### 2.1 按路线解析能力

正式建档的唯一工件后端是 OpenSpec。优先通过 Codebase Memory MCP 查代码证据。未建档探索与只读可用项目允许的文档、代码、测试及定向检索。Direct 按 `authorization-and-stops.md` 处理。不要因未使用的能力阻塞这些路线。Explore 不要求 SubAgent。

### 2.2 软依赖（缺失不阻断阶段转换）

| 能力 | 角色 | 缺失时 |
|---|---|---|
| Superpowers | 方法层（TDD、systematic-debugging、review 等） | **不停止**。`capability_snapshot.superpowers` 标 `missing` 或 `inline`，已加载标 `loaded`。均按 `method-discipline-inline.md` 限定方法边界 |
| SubAgent / worktree | 并行执行与（可选）独立审查载体 | 解析宿主并发上限与 worktree 支持写入 bindings。Explore **不要求** SubAgent。Plan/Execute 默认 inline；并行仅在独立性检查通过时。Medium/High `verified` 仍需独立审查（独立 SubAgent **或** 人类）——无二者则不得 `verified`，但可用顺序 inline 继续实施 |
| 结构化提问 / 展示 UI | 可选体验层 | Markdown fallback；不改变语义或授权 |

### 2.3 初始化、替代和失败

按需探测版本、根目录、既有状态和项目限制。`openspec: cli-only` 按 `authorization-and-stops.md` 的初始化条件及 `openspec-adapter.md` 处理，严禁平行状态。图索引不足先按第 5 节恢复。合规等效方法须记录权限依据、实际来源、查询范围及验证结论，不伪造工具状态。正式 handoff 的 hard profile 要求 `evidence_mode: full`、`openspec: initialized` 和 `memory: ok` 或经证实的代码证据替代（见 `handoff-contract.md`）。未满足时保留真实快照、两个 next 置 null，继续不依赖缺失能力的工作。

必要能力无法恢复且无等效替代，统一用三行报告：

```text
S4 缺少什么及影响：<能力、具体失败和未验证范围>
已尝试：<恢复、合规替代及失败证据>
恢复入口：<前提、保留的工作和下一步>
```

### 2.4 推荐的用户级规则

宿主同时加载方法类技能时，可在项目规则中明确以下边界。仅用户授权后修改项目规则。

> delivery-* 流程的正式工件只放在对应 OpenSpec change 内。以 delivery 的闸门、提问、阶段衔接和 git 规则为准。Superpowers 仅提供 TDD、调试、验证与审查方法，不另写 docs/superpowers/。

## 3. 能力绑定记录

`capability_bindings` 记录本次实际解析到的版本/接口（绑定 ≠ 健康）。只记录本阶段实际需要的绑定；未使用的方法不要求穷举。

```json
{
  "capability_bindings": {
    "openspec": {
      "version": null,
      "schema": null,
      "operations": {
        "initialize_repo": null,
        "create_change": null,
        "inspect_change": null,
        "continue_artifacts": null,
        "apply_tasks": null,
        "validate_structure": null,
        "verify_coherence": null,
        "archive_change": null
      }
    },
    "memory": { "server": null, "schema_version": null, "resolved_tools": [] },
    "superpowers": { "source": null, "version": null, "resolved_methods": [] },
    "subagents": {
      "max_concurrency": null,
      "worktree_support": "unknown|available|unavailable",
      "independent_review": "available|human_only|unavailable"
    }
  }
}
```

当使用内联方法纪律时：`capability_bindings.superpowers.source = "delivery-inline"`，并列出实际用到的纪律名。  
命名约定：引用外部能力时写 仓库 + 语义能力，如 Superpowers `brainstorming`、OpenSpec `create_change`、Codebase Memory MCP `trace_path`。裸技能名保留给 `delivery-*` 家族。

## 4. 语言与命名约定（全家族）

- 四份 `SKILL.md` 为英文；**所有面向人的 Markdown 工件默认中文**（简报/契约/设计/任务/验证报告的正文、标题、表格），遵循 `references/` 下的中文模板。
- 保持英文的仅有：路径、命令、代码标识符、机读键/枚举（如 `medium`/`high`、handoff 键）、已脱敏的必要工具/测试输出，以及 OpenSpec 的机器解析骨架（如 `## Requirements`、`### Requirement:`、`#### Scenario:`、`SHALL`/`MUST`——以当前 OpenSpec schema 实际声明为准）。
- 用户使用其他语言时跟随用户语言；机读骨架仍保持英文。
- 简报各部分用**稳定标题名**引用（如「意图」「代码事实」「开放问题清单」），不用章节号（`§` 等）。引用本家族契约章节时可用「family-contract 第 N 节」或标题名，避免与简报标题规则混淆。

## 5. Memory 索引新鲜度规则

已知存在于磁盘的路径/符号（git status、用户告知、先前读取、契约/任务引用）被 Memory `search_graph` / `search_code` / `get_code_snippet` 漏检时：

1. 视为索引过期，项目允许且当前路线需要时**先重建/刷新索引**（`index_repository` 或等价操作）再重查；
2. 图查询 miss 不得作为「代码不存在」的证据；
3. 仍失败时按第 2.3 节核对等效替代和影响。

执行阶段编辑代码后，依赖影响面证据前先确认索引新鲜度。

## 6. 交付自检

修改任何 `delivery-*` 文件（SKILL、references、scripts、templates）后，发版/交付前运行一键自检：

```text
node delivery-frame-spec/tests/run_all.mjs
```

覆盖：`test_family_integrity.mjs`（引用存在性与版本一致性）、`test_routing_and_session_overlay.mjs`（路由与会话停点）、`test_cli_entrypoints.mjs`、`test_external_artifacts.mjs`、`test_template_anchor_consistency.mjs`（模板机读锚点与有限同义词锁）、`test_visual_gate.mjs`、`run_fixture_tests.mjs`（handoff 正/负夹具）、`test_single_chain.mjs`（单链四阶段，含失效级联与 High 切片）、`test_run_all_scope.mjs`（默认只跑家族套件）。任何一项失败都不得交付；某个 `neg-*` 夹具开始通过意味着护栏被削弱，须先恢复或给出替代控制。

改动会话停点/建档停点信号词、G9 证据结构或 `external_artifacts` 形状后，另跑 `node delivery-frame-spec/tests/run_all.mjs --with-consumers`，确认仓库内按名组合本家族的剧本没有悬空引用。

脚本自检不能替代独立沙箱中的真实 Agent 行为验收。

## 7. 升级与兼容规则

1. 先比较 `family_version` 与 `handoff_schema`；只按 major 判兼容；major 不受支持时停止自动链式转换。
2. 外部能力按语义操作解析（OpenSpec 规则见 `openspec-adapter.md`），不把命令别名当稳定 API。
3. Memory 调用前发现当前 MCP schema；Superpowers 记录实际加载来源或 `delivery-inline`；SubAgent 使用宿主实际并发上限。
4. 外部能力升级后，只重新验证受影响的 adapter、工件和 gate。
5. handoff 是可验证的传输快照，不是第二状态源；OpenSpec change 仍是变更车道的唯一权威状态。快照的持久化槽位见 `handoff-contract.md`。

### 1.6 → 1.7

旧版 v1 快照仍可读。算法 2 忽略闸门记录和任务勾选。无法证明绑定当前工件的旧批准按 `handoff-contract.md` 第 4 节核实或补齐，切勿直接沿用不同算法的摘要。缺块用 `record-gate --init`，不会自动授予权限。旧任务在 Plan 补齐「对应需求/场景」和「失败测试或已批准替代验证」。G9 使用审批矩阵与 `--required-state-ids` 增补的必测状态，保留原有有效报告，不设家族统一五行下限。
