# 决策记录 — `subsystem:store`

| 字段 | 内容 |
|---|---|
| 单元键 | subsystem:store |
| 类型 | subsystem |
| 当前结论 | Vuex 3 → 4；`store_target: vuex4`，换 Pinia 可另立项 |
| 风险 | medium |
| 命名配方 | manual-pinia-or-vuex4（Name, never run） |
| 兼容性证据（URL） | https://vuex.vuejs.org/guide/migrating-to-4-0-from-3-x.html |
| 已命名验证项 | 应用能启动；登录后用户信息写入并读出 |
| 回滚触发条件 + 恢复目标 | store 注入失败 → 整仓回滚 |
| 责任人 | 待指定 |
| 决策状态 | decided |
| 决策来源 | 默认采用 |
| 用户原话 | — |
