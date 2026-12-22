# 决策记录 — `path:direct-vue3`

| 字段 | 内容 |
|---|---|
| 单元键 | path:direct-vue3 |
| 类型 | path |
| 当前结论 | 单仓原地直接升到 Vue 3，构建与 UI 库同一次切换 |
| 风险 | high |
| 命名配方 | manual-vue3-runtime, webpack-to-vite（Name, never run） |
| 兼容性证据（URL） | https://v3-migration.vuejs.org/breaking-changes/ |
| 已命名验证项 | dev 与 build 各冒烟一次；关键路由逐个打开 |
| 回滚触发条件 + 恢复目标 | 冒烟失败 → 回布上一版本 |
| 责任人 | 待指定 |
| 决策状态 | decided |
| 决策来源 | 默认采用 |
| 用户原话 | — |
