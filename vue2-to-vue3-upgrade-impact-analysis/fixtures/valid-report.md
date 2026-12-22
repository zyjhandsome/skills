# Vue2 → Vue3 升级 — 决策包（样例·partial）

> 仅作校验器与写法参考；数值为示意。

## 状态

| 字段 | 取值 |
|---|---|
| analysis_status | partial |
| decision_status | needs_choice |
| batch_implementation_gate | frozen |
| implementation_readiness | not_assessed |
| behavior_parity_required | yes |
| schema | vue3-upgrade-report/v1 |
| producer | vue2-to-vue3-upgrade-impact-analysis |
| summary_path | fixtures/upgrade-summary.json |
| visual_acceptance_required | yes |
| network_mode | online |
| report_path | fixtures |
| evidence_as_of | 2026-08-01 |

**横幅：** 还差 1 个问题要用户回答（`package:vue-count-to`）；其余均已采用默认值，见 §7

## 1. 基线与假设

- 项目根路径：`/repo/admin-web`
- 前端 workspace：`admin-web`
- 环境前置：Node 18 / npm / Python PASS
- host_node_version: `v18.20.4`
- current_node_contract: `>=18`（package.json engines + CI）
- current_node_evidence: `engines.node >=18` 为声明；CI Node 18 build 为已知绿色基线
- target_node_requirement: `^18.0.0 || >=20.0.0`
- target_node_sources: `vue@3.5.18 → no engines.node; vite@5.4.19 → ^18.0.0 || >=20.0.0; https://registry.npmjs.org/vite/5.4.19`
- node_compatibility_status: compatible
- node_transition_strategy: same-node
- 构建变体 / 批次范围：`default` / `full-stack`
- 入口：workspace
- lockfile：`package-lock.json`（样例；若缺失须写「无 lockfile」且 handoff 保持 frozen）
- lockfile_status: present
- repo_revision: `3f2a1b7c9d0e`（git HEAD，样例；分析包绑定此仓库状态）
- browser_support_floor: 无 browserslist 配置；Vite 默认 modern target（不含 IE11）
- evidence_as_of: 2026-08-01
- 报告路径（解析结果）：见状态表 `report_path`
- 假设与限制：单仓画像；不实施、不执行 codemod

## 2. 仓画像与依赖就绪度

| 包名 | 当前版本 | Vue3 就绪度 | 建议 | 证据 |
|---|---|---|---|---|
| `vue` | 2.7.16 | needs-major | 直接升到 vue@3 | package.json / lock |
| `vue-router` | 3.6.5 | needs-major | vue-router@4 | package.json |
| `vuex` | 3.6.2 | needs-major | vuex@4 | package.json |
| `element-ui` | 2.15.14 | replace | Element Plus | package.json |
| `@vue/cli-service` | 5.0.8 | needs-major | 迁 Vite | package.json |
| `vue-i18n` | 8.28.2 | needs-major | 升大版本，保留 legacy 写法 | package.json |
| `vue-count-to` | 1.0.13 | unknown | 首页在用，没有可靠的 Vue 3 替代，须用户选择 | package.json / `src/views/Home.vue` |

## 3. 推荐迁移路径

- 推荐路径 id：`direct-vue3`
- runtime_axis: direct-vue3
- build_axis: vite
- topology_axis: single-cutover
- ui_cutover_staging: with-runtime（element-ui 不能在 Vue 3 上运行，UI 库必须同一次切换）
- 理由：单个 Vue 2 仓原地升级；运行时、路由、构建和 UI 库同一次切换
- 备选路径：—（入口已决定路径）
- Composition API 全仓重写：另立项，本次不评估工作量
- 命名配方（Name, never run）：`manual-vue3-runtime`、`webpack-to-vite`、`gogocode-element`、`manual-router4`（本技能不执行）

## 4. 子系统影响清单

| 子系统 | scope_status | 风险 | 就绪度 | required_for_path | 命名配方 | 说明 |
|---|---|---|---|---|---|---|
| `core-vue` | in_scope | high | needs-major | yes | `manual-vue3-runtime` | 2.7 → 3 |
| `router` | in_scope | high | needs-major | yes | `manual-router4` | vue-router 3 → 4 |
| `build` | in_scope | high | needs-major | yes | `webpack-to-vite` | CLI → Vite |
| `store` | in_scope | medium | needs-major | yes | `manual-pinia-or-vuex4` | Vuex 3 → 4；Vuex 3 不能装进 Vue 3 应用 |
| `ui` | in_scope | blocker | replace | yes | `gogocode-element` | Element UI → Plus |
| `test` | in_scope | medium | needs-major | no | — | test-utils v1 |
| `lint-ide` | in_scope | medium | needs-major | no | `eslint-vue3` | eslint-plugin-vue |
| `i18n-plugins` | in_scope | medium | needs-major | yes | `manual-i18n` | vue-i18n 8，只改安装方式 |
| `composition-existing` | in_scope | low | unused | no | — | 未使用 composition-api 桥 |
| `blockers` | in_scope | blocker | unknown | yes | — | vue-count-to；element-ui 已由 `ui` 覆盖 |

## 5. 分层影响分析

| 层级 | 文件/模块 | 事实或推断 | 所需变更（仅描述，不实施） | 风险 |
|---|---|---|---|---|
| 代码 | `src/**/*.vue` | 推断：存在 `.sync` / 过滤器可能 | 按已移除 API 清单改写 | 高 |
| 配置 | `vue.config.js` | 事实：Vue CLI | 迁 Vite 配置 | 高 |
| 路由 | `src/router` | 事实：vue-router@3 | Router 4 + 通配符 | 高 |
| UI | Element 表单页 | 事实：element-ui | 换 Element Plus | 阻塞 |
| 测试 | 少量 Jest | 事实：无 test-utils v2 | 升级挂载 API | 中 |

### ui_visual_risk

- triggers: element-ui-to-element-plus
- legacy_selectors: 待实施阶段按 `.el-*` 与 deep selector 清单逐项迁移
- css_entry_order: 需记录最终 Element/theme/app CSS cascade
- theme_and_teleport: 检查 `--el-*` 与 Select/DatePicker popper 容器
- tailwind_reset: not_applicable（仓画像未发现 Tailwind）
- primary_sample: 登录后主列表的搜索区 + Element 表格
- secondary_sample: not_applicable（未发现第二表格栈）
- baseline_status: required-before-implementation
- required_visual_states: search-default, table-empty, table-data, cell-popper, icon-toolbar
- recommended_next_action: run_visual_review

### ui_behavior_contract

- mount_timing: 待实施阶段核对 Element Plus 弹层（el-dialog / el-drawer）按 modelValue 懒挂载，子组件在打开前不存在；先取 `$refs` 再打开的调用点须改为打开后 nextTick
- prop_renames: 弹层可见性 prop 待**逐组件**按 Element Plus 的 props+emits 核对（dialog/drawer 与 popover/tooltip 方向相反，不得统一改写）；checkbox/radio `:label` → `:value`（待逐点扫描调用面）
- kit_internal_traversal: 待扫描 `$parent` 多跳写宿主状态、嵌套 `$refs`、`$nextTick` 改 kit DOM 与对查出节点 `click()`；命中项改公开 API 并断言宿主状态翻转
- enum_renames: size `mini` → `small`、`medium` → `default`；旧值不被识别且不报错
- event_contract: `update:<prop>` 事件名随 prop 改名同步变化；未声明 emits 的组件可能走 attrs fallthrough 双触发
- slot_contract: `slot=` / `slot-scope` → `#name` / `v-slot`，作用域插槽参数结构按 Element Plus 文档逐组件核对
- slot_content_shape: 待实施阶段核对 el-popover / el-tooltip / el-dropdown 的 `reference` 触发插槽内容形状，元素型根是硬要求，组件型根构建仍绿但运行时报 non-element root node
- required_behavior_assertions: drawer-open-mounts-child, dialog-visible-write-back, pagination-page-change, select-popper-teleport, table-size-enum-applies

## 6. 风险分级

| 项 | 分级 | 说明 | 上游链接 |
|---|---|---|---|
| Element UI | blocker | 无 Vue3 线 | https://element-plus.org/en-US/guide/migration.html |
| 构建 | high | CLI 维护态 | https://v3-migration.vuejs.org/recommendations |
| 路由 | high | major + 动态路由 | https://router.vuejs.org/guide/migration/ |

## 7. 决策清单

| 决策项 | 类型 | 状态 | 来源 | 决定 | 依据 |
|---|---|---|---|---|---|
| `path:direct-vue3` | path | decided | 默认采用 | 原地直接升到 Vue 3 | 用户给的是单个 Vue 2 仓 |
| `setting:project` | setting | decided | 默认采用 | `/repo/admin-web` | 仓内只有一个前端 workspace |
| `setting:output-dir` | setting | decided | 默认采用 | `fixtures` | 用户没有指定输出目录 |
| `setting:package-manager` | setting | decided | 默认采用 | npm | 仓内是 `package-lock.json` |
| `setting:browsers` | setting | decided | 默认采用 | 现代浏览器，不含 IE11 | 没有 browserslist 配置，沿用 Vite 默认 target |
| `setting:node` | setting | decided | 默认采用 | 沿用 Node 18 | §1 矩阵为 compatible，不需要升 Node |
| `setting:target-versions` | setting | decided | 默认采用 | vue 3.5.18、vue-router 4、vuex 4、element-plus 2、vite 5.4.19 | 取 evidence_as_of 当日 registry 上互相兼容的稳定版 |
| `subsystem:core-vue` | subsystem | decided | 默认采用 | 纳入 | Vue 运行时本身 |
| `subsystem:router` | subsystem | decided | 默认采用 | 纳入；`router_major: 4` | 官方迁移文档区间是 3 → 4；`latest` 已是 5，裸装会装错 |
| `subsystem:build` | subsystem | decided | 默认采用 | 纳入；Vue CLI → Vite | Vue CLI 只做维护，构建须同次切换 |
| `subsystem:store` | subsystem | decided | 默认采用 | 纳入；`store_target: vuex4` | Vuex 4 改动最小；换 Pinia 可另立项 |
| `subsystem:ui` | subsystem | decided | 默认采用 | 纳入；Element UI → Element Plus | element-ui 不能在 Vue 3 上运行 |
| `subsystem:test` | subsystem | decided | 默认采用 | 纳入；`test_runner: keep` | 保留 Jest，只升 test-utils |
| `subsystem:i18n-plugins` | subsystem | decided | 默认采用 | 纳入；`i18n_mode: legacy` | 保留现有 `$t` 写法 |
| `subsystem:blockers` | subsystem | decided | 默认采用 | 纳入；处理方式见 `package:vue-count-to` | 该包在首页使用 |
| `package:vue-count-to` | package | needs_user | — | 建议 replace：用 countup.js 自行封装 | 首页在用；没有持续维护的 Vue 3 版本；移除会丢掉计数动画 |

## 8. 验证矩阵

| 命名配方 | 实施期命令 | 失败证明什么 | 证据状态 |
|---|---|---|---|
| `manual-vue3-runtime` | 装 vue@3 并改用 `createApp` 后启动 dev 与 build | 入口仍走 Vue 2 API，应用起不来 | 待执行 |
| `webpack-to-vite` | `vite build`（人接受配置后） | 非 0 退出 | 待执行 |
| `gogocode-element` | Element 主表单/表格页渲染 | Plus 映射缺失 | 待执行 |
| `manual-router4` | 登录跳转 + 404 通配 | history / catch-all 行为错 | 待执行 |
| `manual-pinia-or-vuex4` | Vuex 4 安装 API 冒烟 | store 注入失败 | 待执行 |
| `manual-i18n` | 切换语言后检查文案与回退 | 语言包没有注入 | 待执行 |
| `eslint-vue3` | Vue3 eslint 规则 | 残留 Vue2 API lint | 待执行 |

## 9. 回滚与责任人

| 单元 | 触发条件 | 恢复目标 | 责任人 |
|---|---|---|---|
| 整仓切流 | 冒烟失败或错误率上升 | 回布上一版本 admin-web | 前端组 |

## 10. 未决问题与证据缺口

### 人工补搜检查

| 项 | 结果 |
|---|---|
| `slot-scope` / 旧 `slot=` | 待精确扫描 |
| 全局 `Vue.filter` | 待精确扫描 |
| 非 `vue-*` Vue2-only / 编辑器包 | 待核对候选（含 vue-count-to） |
| `Vue.prototype.$*` / `this.$*` 定义与消费点 | 待逐一登记 |
| `globalProperties` / `provide/inject` 迁移目标 | 待逐一登记 |
| lockfile 缺失或未解析 | lockfile_status=present（样例 package-lock.json） |
| `model:` 选项（自定义 v-model prop/event） | 待精确扫描（区分父级 v-model 消费的活选项与显式绑定的死选项） |
| `.native` / keyCode 修饰符 | 待精确扫描 |
| `emits` 声明与事件双触发 | 待逐组件核对未声明 emit 的 fallthrough 双触发风险 |
| `Vue.component` / `Vue.directive` / `Vue.mixin` 全局注册与指令钩子改名 | 待精确扫描 |
| `<transition>` 过渡类名（v-enter → v-enter-from） | 待扫描 transition 组件与相关 CSS 类 |
| 静默语义变更（v-if/v-for 优先级、v-bind 顺序、watch 数组、data 浅合并、attr coercion） | 同元素 v-if+v-for 待扫描；其余列入实施期核对 |
| `.sync` 修饰符与目标 UI 库 prop 身份 | 待精确扫描；element-ui 组件上的 `.sync` 须**逐组件**按 Element Plus 的 props+emits 重解析，不得机械沿用旧 prop 名，也不得把某个弹层组件的结论套到另一个 |
| 靠遍历伸进目标库内部的调用点 | 待扫描 `$parent` 多跳、嵌套 `$refs`、`$nextTick` 改 kit DOM 与对查出节点 `click()`；命中项逐点改公开 API 并断言宿主状态翻转 |
| 路由 history 实现与多页入口 URL 形态 | 待逐入口记录 Router 3 当前 `mode`（未设置即 hash）并沿用；改路径路由属另一个决策，须另配服务端 rewrite |
| `router-view` 上的 `ref` 归属 | 待扫描 `<router-view ref>`；命中项改 `v-slot="{ Component }"` 并断言父页仍调得到页面方法 |
| UI-kit `icon prop` 的 sprite 字符串 | 待精确扫描；命中项须按目标 UI 库分类为静默缺图或 mount throw |
| `$options.filters` 过滤器对象访问 | 待精确扫描（管道之外的调用点，Vue3 已移除该入口） |
| 裸 `<template>` 包默认槽 | 待扫描无属性缩进 `<template>`；命中项须改具名槽并绑定 `vue/no-lone-template` 静态验证 |
| 挂载容器选择器对撞 | 待核对 HTML 入口挂载选择器与根组件根元素 id/class 是否同名；同名时全局规则命中两次，须二选一 |
| 被 CSS 抑制的目标库 overlay chrome | 待扫描隐藏 dialog/drawer `__header` / `__close` 的规则；逐条判定 teleport 后锚点是否失配导致重复控件 |
| dev 与 build 运行面差异（源码 CJS、`require.context`、多入口 URL 形态） | 待扫描；两条运行面各需独立验证，不得以其一代替另一条 |
| router 导航静默变抛错（旧 `push/replace` 吞错覆写；按 name 跳转缺必填参数） | 待逐调用点扫描；吞错覆写掩盖的失败与必填参数缺失均在 Router 4 下暴露 |
| 外部全局脚本运行期契约 | 待关联 HTML/动态 loader 与 `globalThis.X` ready/instance polling，并绑定真实挂载断言 |
| 目标依赖弃用告警面（迁移后落在目标大版本已弃用 API；样式/构建工具自身弃用告警） | 待按目标 UI 库与样式编译器的弃用清单核对，命中项走 console 处置协议 |
| `<template v-for>` 的 key | 待按官方 key-attribute 页核对 `<template v-for>` 与非 v-for 节点上的 key |
| `transition-group` 默认根节点 | 待核对默认不再渲染包裹根元素后的选择器与布局 |
| 作为根元素的 `<transition>`（transition-as-root） | 待核对根节点是 transition 的组件 |
| props default 工厂里的 `this` | 待核对 `default()` 内对 `this` 的访问（含 `this.$t`） |
| `inline-template` 属性 | 待全仓搜索 `inline-template`，Vue 3 已移除该属性 |
| custom element 的保留标签 `is` | 待核对 `<tr is="...">` 一类写法，Vue 3 不再按组件渲染 |
| `@vue/composition-api` setup context（`ctx.root` / `ctx.parent` / `ctx.listeners`） | 待核对 setup 第二个参数上的 `ctx.root`、`ctx.parent`、`ctx.listeners`、`ctx.refs` |

- 过滤器与 `$listeners` 的静态命中数待补精确扫描
- Element Plus 视觉回归范围按 §5 `required_visual_states` 执行
