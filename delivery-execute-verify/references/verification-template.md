# 验证报告模板

```markdown
# <变更名称>：验证报告

## 范围与状态
- 状态源：
- 风险/闸门：
- 提交/差异：

## 运行与静态证据

使用新批准记录的正式任务在最终验证前后运行 `delivery_scaffold.mjs worktree-revision --change-dir <change>`，比对实际目标内容，记录一次一致的结果。检查实际 diff 完整覆盖所有相关文件和依赖，路径或结果变化须重跑。无标准仓库根时显式传 `--repo-root <项目根>`。旧记录同样核对最新工作区，不能证明时重新验证。

- 工作区修订：<sha256:hex，未使用该锚点时删掉整行>

| 时间 | 命令/动作 | 退出码/结果 | 失败数 | 覆盖范围 |
|---|---|---|---|---|

### 主验证证据（机器锚点，标签稳定勿改）
每条最终验证命令在上表或下列锚点记录一次，命令原样对应 tasks.md，时间取本次运行实际时间，不得早于实现批准的记录时间，保留毫秒；旧记录按可核实的批准时间。单项可只填下列三行。表内的 `|` 写成 `\|`，校验时还原。
- 命令：<主验证命令或动作>
- 时间：<RFC3339，如 2026-07-16T09:00:00Z>
- 结果：<如 exit 0 / 2 passed，或负例的实际 exit 2>

## 需求验证
| 需求/场景 | 实现证据 | 验证方式 | 结果 |
|---|---|---|---|

## 视觉证据（`quality_profiles.visual=required` 时）
- Visual report：<path>
- Source artifact revision：sha256:<修订>
- Assessment mode：<strict_parity|consistency_review|spec_assertion>
- Baseline / substitute：<path/revision/approved standard>
- Capture context：<browser + viewport + locale + timezone + theme>
- Required states：<baseline/current/diff paths + results>
- Visual validator：<command + exit/result>
- G9 Visual Evidence：pass / fail / not_required
- Accepted differences / coverage gaps：

## 规格一致性
- 工具/审查：
- 完整性：
- 正确性：
- 一致性：

## 代码审查
### 阻塞项
### 警告项
### 建议项

## 降级项与残余风险
- 跳过/降级检查：
- 批准/原因：
- 覆盖缺口：

## 最终闸门
- 运行/静态检查：通过 / 失败
- 规格核对：通过 / 失败
- 代码审查：通过 / 失败
- G9 视觉证据：通过 / 失败 / 不适用
- 是否达到已验证：是 / 否
- OpenSpec 归档：deferred_to_openspec（本技能不执行）/ blocked(<原因>)

## 资产回写
- 已更新：
- 无需回写，原因：
```

机器结果写 `pass`、`通过`、`exit N` 或测试计数（如 `exit 0 / 2 passed / 0 failed`），解释放在覆盖范围。预期非零退出码须事先写在 `tasks.md` 对应命令的预期结果中；失败数记录未达到预期的检查数。

规则补充：

- 当「是否达到已验证」为「是」时，本技能结束于已验证交接；Agent MUST NOT 在本技能内同步 delta 到 `openspec/specs/` 或移动 change 到 archive。
- 归档获单独授权后才由用户或 Agent 调用已解析的 OpenSpec `archive_change` 操作，保留当前版本的 sync 摘要与确认交互。
- 非阻塞残余（如发布前可选手册冒烟）写入「降级项与残余风险」，不得单独用来阻止已验证收尾。
- git commit / push / PR 仍须用户显式授权，与 OpenSpec 归档分离。

不得根据旧日志、部分命令、未经诊断的重试结果或 Agent 自述标记为“通过”。
