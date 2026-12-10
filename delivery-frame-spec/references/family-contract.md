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
family_version: delivery-family/1.6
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

**链式接力（宿主无关，按能力判定）：** handoff 校验通过且允许转换时，默认判定标准是——**当前宿主能否让 Agent 直接读取下一技能的 `SKILL.md`**（多数本地技能目录宿主均可，如 Claude Code / Cursor）。能读取则在**同一会话**读取并继续执行，不停下等用户复述；仅当宿主确实无法加载下一技能、或转换本身被闸门/阻塞项挡住时，才停止并提示「请使用 <next_skill>」。不为任何具体宿主写定制适配；换宿主时本规则无需修改。跨会话恢复走 `handoff-contract.md` 的持久化槽位（change 目录内 `handoff.json`）。

**会话停点覆盖：** 当调用方在本会话明确要求阶段结束即停（固定信号：`会话停点覆盖`，或「本会话只执行一个 Wave / 不要加载下一个 Skill」），即使宿主能读取下一技能，也必须在 handoff 校验后停止，不得同会话打开或执行下一技能。有活跃 change 的阶段在停止前落盘 `handoff.json`。Explore 尚无 change：校验后的交接留在对话里，只有用户点名的路径可以另存副本，且不得写入 `openspec/changes/`。`next_skill: delivery-frame-spec` 表示下一会话进入 Frame；`next_skill: null` 表示建议结束或阻塞，不要提示进入 Frame。这是调用方覆盖，不是降级模式，也不改 `delivery-handoff/v1`。未出现这些信号时，仍走上方默认链式接力。

**建档停点覆盖（仅 Frame）：** 当调用方要求本会话只创建或恢复 change、禁止规格闸门（固定信号：`建档停点覆盖`，或「本波禁止规格闸门 / 只建 change」），Frame 可以创建 change、意图草稿和调用方点名的受管附件目录（附件不计入 `artifact_revision`），但不得询问范围批准、不得写入规格批准、不得把 `next_skill` 设为 plan 或 execute。handoff 的 `gate_status` 保持 `pending` 或 `n/a`，`next_skill: null`。这不是降级模式，也不改 schema。未出现这些信号时，Frame 仍走完整规格闸门。

**版本权威源与兼容口径：** 本文件是 `family_version` 的唯一权威声明；其他文件中的版本字符串只是当前值的复制。兼容性按 **major** 判定：同 major 的 minor 递增是向后兼容的加法式变更（新增可选字段、`x_` 扩展键、软依赖放宽），不触发停机。`validate_handoff.mjs` 只校验 major（接受 `delivery-family/1.x`）。

## 2. 硬前提与软依赖

### 2.1 硬前提（无降级；非标称不得阶段转换）

以下能力是 Family 的**硬前提**。不为「未安装 / 未初始化」配置备用状态后端或证据后端。

| 能力 | 角色 | 运行中实际失败时 |
|---|---|---|
| OpenSpec（仓库已 init） | 唯一工件/状态后端 | **停止**一切 mutation、artifact、gate 写入；报告故障与最后已验证状态；恢复后继续。禁止创建应急 Markdown 状态 |
| Codebase Memory MCP（索引已建） | 唯一代码证据入口 | **停止**依赖证据的结论输出；报告故障（如索引损坏）；先修复/重建索引再继续。禁止用全仓 grep 转储替代图查询 |

**Explore 阶段特例：** 不要求 SubAgent。OpenSpec 在 explore 仅只读上下文；若 OpenSpec 不可用，可输出只读建议并结束（`next_skill: null`），但**不得**在 OpenSpec 非 `initialized` 时转换到 `delivery-frame-spec`。

### 2.2 软依赖（缺失不阻断阶段转换）

| 能力 | 角色 | 缺失时 |
|---|---|---|
| Superpowers | 方法层（TDD、systematic-debugging、review 等） | **不停止**。`capability_snapshot.superpowers` 标 `missing` 或 `inline`，遵循 `method-discipline-inline.md`；已加载则优先用 Superpowers 并标 `loaded` |
| SubAgent / worktree | 并行执行与（可选）独立审查载体 | 解析宿主并发上限与 worktree 支持写入 bindings。Explore **不要求** SubAgent。Plan/Execute 默认 inline；并行仅在独立性检查通过时。Medium/High `verified` 仍需独立审查（独立 SubAgent **或** 人类）——无二者则不得 `verified`，但可用顺序 inline 继续实施 |
| 结构化提问 / 展示 UI | 可选体验层 | Markdown fallback；不改变语义或授权 |

### 2.3 规则

- **不做安装态预检。** 阶段开始时不探测「是否安装/是否初始化」，直接按已就绪使用；第一次真实调用失败才触发对应行为。
- **失败报告形状（中文，固定三行）：** 仅用于**硬前提**运行时失败或硬前提非标称状态。四份阶段 `SKILL.md` 各保留完整副本以便阶段内可读。

```text
缺什么：<memory|openspec 的具体异常枚举或错误摘要>
能否降级：否（硬前提）；必须恢复后继续
下一步请你：<例如：修复 Memory 索引后回复继续 / 同意执行已解析的 initialize_repo / 恢复 OpenSpec 后继续>
```

`memory` / `openspec` 与 `capability_snapshot` 键对齐：`memory` = Codebase Memory MCP（勿写成别的产品名）。Superpowers 缺失**不要**走三行停机报告。SubAgent/worktree 限制用三行前的技术摘要说明即可。

也可在三行前加一句技术摘要：「<能力> 调用失败：<错误摘要>。已停止 <受影响环节>。」
- **`openspec: cli-only`（异常可恢复，不是降级模式）：** 变更车道第一次真实需要 OpenSpec 时若发现 CLI 可用但仓库未 init，将快照标为 `openspec: cli-only`，用上列三行报告，并提议已解析的 `initialize_repo`（常见候选：`openspec init`）。用户同意后执行该操作并恢复标称态；用户拒绝则 mutation / artifact / gate 写入全部停止（只读调查除外）。禁止为此创建应急 Markdown 状态源。Explore 的只读查找不算这次停机：仓库未 init 或 OpenSpec 不可用时，记下真实状态并完成地图，以 `next_skill: null` 结束；只有用户要求转入 Frame 时才发三行报告并提议 `initialize_repo`。
- **Hard profile 转换门禁：** `validate_handoff.mjs`（`--profile hard`）要求阶段转换时硬前提标称：`memory: ok`、`openspec: initialized`。`superpowers` 可为 `loaded` / `missing` / `inline` / `partial(...)`，**单独不阻断**转换。`evidence_mode` 恒为 `full`（无 degraded 取证模式）。
- 硬前提出现非标称值（含 `openspec: cli-only`）时不得携带阶段转换（`next_skill`/`next_action` 保持 `null`，`stop_condition` 写明故障）。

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
- 保持英文的仅有：路径、命令、代码标识符、机读键/枚举（如 `medium`/`high`、handoff 键）、原始工具/测试输出（原样粘贴），以及 OpenSpec 的机器解析骨架（如 `## Requirements`、`### Requirement:`、`#### Scenario:`、`SHALL`/`MUST`——以当前 OpenSpec schema 实际声明为准）。
- 用户使用其他语言时跟随用户语言；机读骨架仍保持英文。
- 简报各部分用**稳定标题名**引用（如「意图」「代码事实」「开放问题清单」），不用章节号（`§` 等）。引用本家族契约章节时可用「family-contract 第 N 节」或标题名，避免与简报标题规则混淆。

## 5. Memory 索引新鲜度规则

已知存在于磁盘的路径/符号（git status、用户告知、先前读取、契约/任务引用）被 Memory `search_graph` / `search_code` / `get_code_snippet` 漏检时：

1. 视为索引过期，**先重建/刷新索引**（`index_repository` 或等价操作）再重查；
2. 图查询 miss 不得作为「代码不存在」的证据；
3. 重建后仍失败 → 按第 2.1 节硬前提故障处理（停止并报告）。

执行阶段编辑代码后，依赖影响面证据前先确认索引新鲜度。

## 6. 交付自检

修改任何 `delivery-*` 文件（SKILL、references、scripts、templates）后，发版/交付前运行一键自检：

```text
node delivery-frame-spec/tests/run_all.mjs
```

覆盖：`test_family_integrity.mjs`（引用存在性与版本一致性）、`test_routing_and_session_overlay.mjs`（路由与会话停点）、`test_cli_entrypoints.mjs`、`test_external_artifacts.mjs`、`test_template_anchor_consistency.mjs`（模板机读锚点与有限同义词锁）、`test_visual_gate.mjs`、`run_fixture_tests.mjs`（handoff 正/负夹具）、`test_single_chain.mjs`（单链四阶段，含失效级联与 High 切片）、`test_run_all_scope.mjs`（默认只跑家族套件）。任何一项失败都不得交付；某个 `neg-*` 夹具开始通过意味着护栏被削弱，须先恢复或给出替代控制。

改动会话停点/建档停点信号词、G9 证据结构或 `external_artifacts` 形状后，另跑 `node delivery-frame-spec/tests/run_all.mjs --with-consumers`，确认仓库内按名组合本家族的剧本没有悬空引用。

**现行验收入口只有 `run_all.mjs`。** `delivery-execute-verify/tests/legacy/` 下的 prompt 对照文档是历史场景集，不是现行行为验收标准。

## 7. 升级与兼容规则

1. 先比较 `family_version` 与 `handoff_schema`；只按 major 判兼容；major 不受支持时停止自动链式转换。
2. 外部能力按语义操作解析（OpenSpec 规则见 `openspec-adapter.md`），不把命令别名当稳定 API。
3. Memory 调用前发现当前 MCP schema；Superpowers 记录实际加载来源或 `delivery-inline`；SubAgent 使用宿主实际并发上限。
4. 外部能力升级后，只重新验证受影响的 adapter、工件和 gate。
5. handoff 是可验证的传输快照，不是第二状态源；OpenSpec change 仍是变更车道的唯一权威状态。快照的持久化槽位见 `handoff-contract.md`。
