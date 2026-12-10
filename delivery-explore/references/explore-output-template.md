# 探索产出与交接模板

面向人的默认结构；正文可中文。机读键名保持与 handoff 块一致。

## 探索地图（非正式）

```text
## 探索结论（非正式）
方向对齐状态：selected | needs_choice
代码锚点：

### 方向清单
1. <名称> — <一句话主要收益 / 目标价值>
   证据：<真实路径/符号/模块或产品文档；纯推断须标 Inference>
   大致影响面：
   采用代价或前提：
   改变推荐的条件：
   风险信号：none | standard-likely | high-likely

### 非目标（本次探索不建议碰）

### 质量线索（非权威提示，由 Frame 按代码重算）
- <如 visual / performance / compatibility 触及证据；无则写无>

### 未知项

### 推荐
首选：
备选：
```

## 交接块

仅在**阶段正式退出**时（已选定方向转入 Frame、用户只需建议到此结束、因前置阻塞停机、或命中 `会话停点覆盖`）生成并校验一个完整的 `delivery-handoff/v1` JSON 对象；轮中仍在向用户提问选方向时只发地图与批量澄清题，不重复输出中间 JSON。

使用共享模板 `../../delivery-frame-spec/references/handoff-template.md`（Explore 差异块）与 `../../delivery-frame-spec/references/handoff-contract.md`；将 `direction_alignment`、`chosen_direction`、`non_goals`、`code_anchors`、`risk_signal`、`quality_signals` 和 `unknowns` 写入 `stage_payload`，不要输出平行的伪 YAML 交接块。

## 与 framing 的最小差异检查

退出 `delivery-explore` 前核对：

1. 若 `direction_alignment` 为 `selected`：`chosen_direction` 是否写清一个候选方向及其目标价值，且 `code_anchors` 至少有一处真实代码或产品文档锚点？若仍未选定，保持 `needs_choice`，不要编造方向或锚点。
2. 会改变方向选择的分叉是否均已决定？若否，`direction_alignment` 必须为 `needs_choice` 且 `next_skill` 为 `null`。
3. 已知边界是否进入 `non_goals`，质量表面提示是否记入 `quality_signals`，其余范围/验收细节是否作为 `unknowns` 交给 framing？
4. 是否仍宣称“规格已批准”或伪造 `gate_status: pass`？（探索阶段 `gate_status.status` 恒为 `n/a`。）
5. 是否已创建正式状态源？（探索阶段 `state_source.kind` 必须为 `none`、`artifact_revision` 为 `null`。）
6. 若用户选定方向但明确“只需建议 / 暂不立项”或 `openspec` 尚未 `initialized`：保持 `direction_alignment: selected`、`next_skill: null`，填写具体 `stop_condition`，并将 `presentation.continue_prompt` 设为 `end` 或恢复提示（不得仍写「请使用 delivery-frame-spec」）。
