# 实现就绪审查模板

就绪审查正文写进 `design.md` 的 `## 实现就绪审查`，在发出实现闸门询问之前写完。实现批准不写在这份审查里：用 `delivery_scaffold.mjs record-gate --gate impl` 写入 `proposal.md`「状态源与工件位置」的闸门记录块。在途项目若只有旧的文字批准，先按 `handoff-contract.md` 第 4 节核对原批准，再恢复或重新取得批准。

```markdown
# 实现就绪审查

## 结论
- 就绪 / 未就绪
- 风险等级：
- 所需批准：

## 阻塞项
- <发现 → 受影响工件 → 必须修正内容>

## 警告项
- <发现 → 修正方式或明确接受风险>

## 建议项
- <不阻塞实施的改进>

## 覆盖情况
| 需求/场景 | 技术计划 | 任务 | 验证 | 状态 |
|---|---|---|---|---|

## 技术决策就绪度
- 对齐完整性扫描：已检查的适用维度 / 证据解决项 / 不适用项 / 剩余阻塞
- Agent 自主决定及依据：
- 用户决定及记录：
- 回 Frame 的事项及状态：
- 剩余待决阻塞项：无 / <列表>

## 代码事实新鲜度
（对照简报「代码事实」块及其「证据表」）
- 分支/提交：
- 变基/重构检查：
- 缺失/改名路径：

## 并行安全
- 独立任务组：
- 共享文件/状态：
- 所有权：
- 集成顺序：
- **其他 active changes 路径重叠（G8）：** 无 / <change-id → 重叠路径>；若有重叠：阻塞或用户已接受（记录）

## 后端结构验证
- 命令/工具：
- 结果：

## 闸门记录
见 `proposal.md` 闸门记录和 `handoff-contract.md` 第 4 节。
```

只有阻塞项和用户必决技术事项均为零才可判定“就绪”。结构校验不能替代这次语义审查；实现 go 只覆盖闸门摘要中明确展示的警告项。G8 路径重叠未处理前不得就绪。

## 委托实施的证据格式

1. 在 `design.md` 保留实质设计正文，随后写唯一的 `## 实现就绪审查`。下列围栏紧跟该标题，后接上方人读清单。逐项对批准的规格和当前实际任务核实结论，写真实依据，未决用 pending，未解决的警告与阻塞记录原 ID。禁止仅填空数组冒充审查。

```markdown
## 实现就绪审查
~~~delivery-readiness
{
  "status": "pass", "blockers": [], "warnings": [],
  "scope": "matched", "scope_evidence": "<逐项对照需求、任务和排除项的依据>",
  "decisions": {
    "cost": {"status":"resolved","evidence":"<成本依据>"},
    "migration": {"status":"resolved","evidence":"<迁移依据>"},
    "compatibility": {"status":"resolved","evidence":"<兼容依据>"},
    "rollback": {"status":"resolved","evidence":"<回退依据>"},
    "security": {"status":"resolved","evidence":"<安全边界依据>"},
    "irreversible": {"status":"resolved","evidence":"<可逆性依据>"}
  }
}
~~~
```

2. 设计及任务定稿后再计算完整修订，避免设计正文自引用。用 `new-handoff delivery-plan-tasks` 生成当前快照，填 `stage_payload.risk` 和 `readiness_result` 的真实 status、blockers、warnings、suggestions、`binds_to_revision`（当前完整修订）。填 `plan_decisions.remaining_blockers`。先校验并保存尚未转换的 Plan 快照，保留上游 ID。此时不问用户，不写虚假停点。
3. 按授权契约复查实际调用方、风险、证据和 G8，包括其他活跃 change 的任务和设计。执行 `record-gate --gate impl --from-delegation`，脚本复读规格授权、范围、设计语义记录、任务、Plan 审查绑定及当前路径占用。快照只保存审查对应的完整修订和结论投影，缺失或过期先重新审查。成功才把实施行投影到 `gate_status`，填 `approval_mode: delegated`、pass 和当前完整修订，重新校验并保存。执行时再按 `--preflight` 复查，审查正文受实施修订保护。任何实质变化均重做受影响检查。
