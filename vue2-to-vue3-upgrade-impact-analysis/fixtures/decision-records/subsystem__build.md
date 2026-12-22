# 决策记录 — `subsystem:build`

| 字段 | 内容 |
|---|---|
| 单元键 | subsystem:build |
| 类型 | subsystem |
| 当前结论 | Vue CLI → Vite，与 Vue 3 同一次切换 |
| 风险 | high |
| 命名配方 | webpack-to-vite（Name, never run） |
| 兼容性证据（URL） | https://v3-migration.vuejs.org/recommendations |
| 已命名验证项 | vite build；CI Node 对齐 |
| 回滚触发条件 + 恢复目标 | 构建失败 → 整仓回滚 |
| 责任人 | 待指定 |
| 决策状态 | decided |
| 决策来源 | 默认采用 |
| 用户原话 | — |
