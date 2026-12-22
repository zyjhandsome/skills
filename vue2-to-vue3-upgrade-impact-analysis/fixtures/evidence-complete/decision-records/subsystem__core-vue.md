# 决策记录 — `subsystem:core-vue`

| 字段 | 内容 |
|---|---|
| 单元键 | subsystem:core-vue |
| 类型 | subsystem |
| 当前结论 | vue 2.7 → vue@3，已移除的 API 在同一次切换里改完 |
| 风险 | high |
| 命名配方 | manual-vue3-runtime（Name, never run） |
| 兼容性证据（URL） | https://v3-migration.vuejs.org/breaking-changes/ |
| 已命名验证项 | 应用挂载；关键页面控制台无新增报错 |
| 回滚触发条件 + 恢复目标 | 运行时错误上升 → 整仓回滚 |
| 责任人 | 待指定 |
| 决策状态 | decided |
| 决策来源 | 默认采用 |
| 用户原话 | — |
