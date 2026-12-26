# 探索产出与交接模板

面向人的默认结构；正文可中文。机读键名保持与 handoff 块一致。

## 探索地图（非正式）

```text
## 探索结论（非正式）
方向对齐状态：selected | needs_choice
用户与场景、真实障碍、可观察改善、约束、已证实假设和仍待确认的偏好：
代码锚点：

### 方向清单
1. <名称> — <一句话主要收益 / 目标价值>
   证据：<真实路径/符号/模块或产品文档；纯推断须标 Inference>
   大致影响面：
   成本、前提、风险及可逆性：
   改变推荐的条件：
   风险信号：none | standard-likely | high-likely

### 非目标（本次探索不建议碰）

### 质量线索（非权威提示，由 Frame 按代码重算）
- <如 visual / performance / compatibility 触及证据；无则写无>

### 未知项

### 推荐
首选：
备选及排除原因（仅当存在真实备选时）：
```

## 交接块

先调查再问。按新证据持续修正判断。确认核心问题、价值、约束、关键假设和取舍，仅余规格细节才移交。唯一方向可将依据并入规格确认；用户偏好未决不能代选。阶段性探索只按 `family-contract.md` 第 1 节在会话交付摘要。

使用共享模板 `../../delivery-frame-spec/references/handoff-template.md`（Explore 差异块）与 `../../delivery-frame-spec/references/handoff-contract.md`；将 `direction_alignment`、`chosen_direction`、`non_goals`、`code_anchors`、`risk_signal`、`quality_signals` 和 `unknowns` 写入 `stage_payload`，不要输出平行的伪 YAML 交接块。

## 与 framing 的最小差异检查

退出 `delivery-explore` 前核对：

1. 若 `direction_alignment` 为 `selected`：`chosen_direction` 是否写清一个候选方向及其目标价值，且 `code_anchors` 至少有一处真实代码或产品文档锚点？若仍未选定，保持 `needs_choice`，不要编造方向或锚点。
2. 会改变方向选择的分叉是否均已决定？若否，`direction_alignment` 必须为 `needs_choice` 且 `next_skill` 为 `null`。
3. 已知边界是否进入 `non_goals`，质量表面提示是否记入 `quality_signals`，其余范围/验收细节是否作为 `unknowns` 交给 framing？
4. 是否仍宣称“规格已批准”或伪造 `gate_status: pass`？（探索阶段 `gate_status.status` 恒为 `n/a`。）
5. 是否已创建正式状态源？（探索阶段 `state_source.kind` 必须为 `none`、`artifact_revision` 为 `null`。）
6. 用户只要建议时附未决项，在 S5 结束。需要继续但未初始化时由 Frame 接收会话结论并处理，不在探索阶段建档。
