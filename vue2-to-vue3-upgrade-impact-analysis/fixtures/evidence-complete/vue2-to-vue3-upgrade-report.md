# Vue2 → Vue3 升级 — 决策包（样例·complete）

> 仅作校验器与写法参考；数值为示意。

## 状态

| 字段 | 取值 |
|---|---|
| analysis_status | complete |
| decision_status | decided |
| batch_implementation_gate | ready |
| implementation_readiness | not_assessed |
| behavior_parity_required | yes |
| schema | vue3-upgrade-report/v1 |
| producer | vue2-to-vue3-upgrade-impact-analysis |
| summary_path | fixtures/evidence-complete/upgrade-summary.json |
| visual_acceptance_required | yes |
| network_mode | online |
| report_path | fixtures/evidence-complete |
| evidence_as_of | 2026-08-01 |

**横幅：** 分析完成；`batch_implementation_gate=ready` 仅 handoff only——实施需另授权，本技能不改代码；`implementation_readiness=not_assessed`

## 1. 基线与假设

- 项目根路径：`/repo/admin-web`
- 前端 workspace：`admin-web`
- 环境前置：Node 18 / npm / Python PASS
- host_node_version: `v18.20.4`
- current_node_contract: `>=18`（package.json engines + CI）
- current_node_evidence: `engines.node >=18` 为声明；CI Node 18 build 为已知绿色基线
- target_node_requirement: `^18.0.0 || >=20.0.0`
- target_node_sources: `vue@3.5.39 → no engines.node; vite@5.4.19 → ^18.0.0 || >=20.0.0; https://registry.npmjs.org/vite/5.4.19`
- node_compatibility_status: compatible
- node_transition_strategy: same-node
- 构建变体 / 批次范围：`default` / `full-stack`
- 入口：workspace
- lockfile：`package-lock.json`（示例）
- lockfile_status: present
- repo_revision: `3f2a1b7c9d0e`（git HEAD，样例；分析包绑定此仓库状态）
- browser_support_floor: 无 browserslist 配置；Vite 默认 modern target（不含 IE11）
- evidence_as_of: 2026-08-01
- 报告路径（解析结果）：见状态表 `report_path`
- 假设与限制：未注明「用户决定」的项均为默认值，用户可随时改；实施另授权

## 2. 仓画像与依赖就绪度

| 包名 | 当前版本 | Vue3 就绪度 | 建议 | 证据 |
|---|---|---|---|---|
| `vue` | 2.7.16 | needs-major | 直接升到 vue@3 | lock |
| `vue-router` | 3.6.5 | needs-major | vue-router@4 | lock |
| `element-ui` | 2.15.14 | replace | element-plus | lock |
| `@vue/cli-service` | 5.0.8 | needs-major | Vite | lock |
| `vue-count-to` | 1.0.13 | unknown | 用 countup.js 自行封装（用户决定） | lock |

## 3. 推荐迁移路径

- 推荐路径 id：`direct-vue3`
- runtime_axis: direct-vue3
- build_axis: vite
- topology_axis: single-cutover
- ui_cutover_staging: with-runtime（element-ui 不能在 Vue 3 上运行，UI 库必须同一次切换）
- 理由：单个 Vue 2 仓原地升级；运行时、路由、构建和 UI 库同一次切换
- 备选路径：—（入口已决定路径）
- Composition API 全仓重写：另立项，本次不评估工作量
- 命名配方（Name, never run）：`manual-vue3-runtime`、`webpack-to-vite`、`gogocode-vue`、`gogocode-element`、`manual-router4`（本技能不执行）

## 4. 子系统影响清单

| 子系统 | scope_status | 风险 | 就绪度 | required_for_path | 命名配方 | 说明 |
|---|---|---|---|---|---|---|
| `core-vue` | in_scope | high | needs-major | yes | `manual-vue3-runtime`, `gogocode-vue` | 2.7 → 3；模板/API codemod 与 UI 库 codemod 命中同一批调用点 |
| `router` | in_scope | high | needs-major | yes | `manual-router4` | vue-router 3 → 4，沿用 hash 路由 |
| `build` | in_scope | high | needs-major | yes | `webpack-to-vite` | Vue CLI → Vite |
| `store` | in_scope | medium | needs-major | yes | `manual-pinia-or-vuex4` | Vuex 3 → 4；Vuex 3 不能装进 Vue 3 应用 |
| `ui` | in_scope | blocker | replace | yes | `gogocode-element` | Element UI → Element Plus |
| `test` | in_scope | medium | needs-major | no | — | test-utils v1 |
| `lint-ide` | in_scope | medium | needs-major | no | `eslint-vue3` | eslint-plugin-vue |
| `i18n-plugins` | not_applicable | n/a | unused | no | — | 未命中 vue-i18n 或已证明归属的 Vue 插件 |
| `composition-existing` | in_scope | low | unused | no | — | 未使用 composition-api 桥 |
| `blockers` | in_scope | blocker | unknown | yes | — | vue-count-to；element-ui 已由 `ui` 覆盖 |

## 5. 分层影响分析

| 层级 | 文件/模块 | 事实或推断 | 所需变更（仅描述，不实施） | 风险 |
|---|---|---|---|---|
| 代码 | `src/**` | 推断 | 按已移除 API 清单改写 | 高 |
| 路由 | `src/router` | 事实 | Router 4 | 高 |
| UI | Element 页面 | 事实 | Element Plus | 阻塞 |
| 构建 | CLI | 事实 | Vite | 高 |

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

- mount_timing: Element Plus 弹层（el-dialog / el-drawer）按 modelValue 懒挂载，子组件在打开前不存在；已登记 4 处「先取 `$refs` 再打开」的调用点，须改为打开后 nextTick
- prop_renames: 弹层可见性逐组件查 Element Plus 的 props+emits，两族方向相反：dialog/drawer 由 `:visible.sync` 去掉参数改裸 `v-model`（7 处命中），popover/tooltip 由旧库裸 `v-model` 加上参数改 `v-model:visible`（3 处命中，其中【配置角色】一处 popover 若沿用裸 `v-model` 会落到无 `modelValue` 的 attrs、弹层不开而本地标志已翻、遮罩孤存）；受控模式下 EP popover 的 `trigger` 失效，产品要的 click 须靠绑定与 reference 节点修复，不得改 `trigger` 充数。另 checkbox/radio `:label` → `:value`（2 处）
- kit_internal_traversal: 3 处 `$parent.$parent` 写宿主 `drawer`（EP 在 slot 内容与页面之间多了 overlay/focus-trap，赋值落在内部实例，取消钮静默无效而关闭图标因走 `$emit` 仍可用）、2 处嵌套 `$refs` 链、1 处 `$nextTick` 改 `td.classList` 做表格合并（改用 `:span-method`）、1 处对 `getElementById` 结果 `click()`（节点在 dialog footer 内，关闭态不挂 DOM）；逐点改公开 API 并断言宿主状态翻转
- enum_renames: size `mini` → `small`、`medium` → `default`；已登记 9 处 `size="mini"`，旧值不被识别且不报错
- event_contract: `update:<prop>` 事件名随 prop 改名同步变化；3 个组件未声明 emits，存在 attrs fallthrough 双触发风险
- slot_contract: `slot=` / `slot-scope` → `#name` / `v-slot`；el-table 列插槽作用域参数按 Element Plus 文档逐列核对
- slot_content_shape: el-popover / el-tooltip / el-dropdown 的 `reference` 触发插槽在 Element Plus 下会对唯一子节点挂指令，要求元素型根；已登记 3 处 `#reference` 内直接放组件（含 1 处 el-autocomplete），构建仍绿、运行时报 non-element root node 且定位失效，须包一层元素或改用 `virtual-triggering`
- required_behavior_assertions: drawer-open-mounts-child, dialog-visible-write-back, pagination-page-change, select-popper-teleport, table-size-enum-applies, popover-reference-element-root

## 6. 风险分级

| 项 | 分级 | 说明 | 上游链接 |
|---|---|---|---|
| UI | blocker | Element 大步 | https://element-plus.org/en-US/guide/migration.html |

## 7. 决策清单

| 决策项 | 类型 | 状态 | 来源 | 决定 | 依据 |
|---|---|---|---|---|---|
| `path:direct-vue3` | path | decided | 默认采用 | 原地直接升到 Vue 3 | 用户给的是单个 Vue 2 仓 |
| `setting:project` | setting | decided | 默认采用 | `/repo/admin-web` | 仓内只有一个前端 workspace |
| `setting:output-dir` | setting | decided | 默认采用 | `fixtures/evidence-complete` | 用户没有指定输出目录 |
| `setting:package-manager` | setting | decided | 默认采用 | npm | 仓内是 `package-lock.json` |
| `setting:browsers` | setting | decided | 默认采用 | 现代浏览器，不含 IE11 | 没有 browserslist 配置，沿用 Vite 默认 target |
| `setting:node` | setting | decided | 默认采用 | 沿用 Node 18 | §1 矩阵为 compatible，不需要升 Node |
| `setting:target-versions` | setting | decided | 默认采用 | vue 3.5.39、vue-router 4、vuex 4、element-plus 2、vite 5.4.19 | 取 evidence_as_of 当日 registry 上互相兼容的稳定版 |
| `subsystem:core-vue` | subsystem | decided | 默认采用 | 纳入 | Vue 运行时本身 |
| `subsystem:router` | subsystem | decided | 默认采用 | 纳入；`router_major: 4` | 官方迁移文档区间是 3 → 4；`latest` 已是 5，裸装会装错 |
| `subsystem:build` | subsystem | decided | 默认采用 | 纳入；Vue CLI → Vite | Vue CLI 只做维护，构建须同次切换 |
| `subsystem:store` | subsystem | decided | 默认采用 | 纳入；`store_target: vuex4` | Vuex 4 改动最小；换 Pinia 可另立项 |
| `subsystem:ui` | subsystem | decided | 默认采用 | 纳入；Element UI → Element Plus | element-ui 不能在 Vue 3 上运行 |
| `subsystem:test` | subsystem | decided | 默认采用 | 纳入；`test_runner: keep` | 保留 Jest，只升 test-utils |
| `subsystem:blockers` | subsystem | decided | 默认采用 | 纳入；处理方式见 `package:vue-count-to` | 该包在首页使用 |
| `package:vue-count-to` | package | decided | 用户决定 | replace：用 countup.js 自行封装 | 用户答复「换成 countup.js 自己包一层」 |

## 8. 验证矩阵

| 命名配方 | 实施期命令 | 失败证明什么 | 证据状态 |
|---|---|---|---|
| `manual-vue3-runtime` | 装 vue@3 并改用 `createApp` 后启动 dev 与 build | 入口仍走 Vue 2 API，应用起不来 | 待实施阶段 |
| `webpack-to-vite` | `vite build`（人接受配置后） | 非 0 退出或 `base`/`publicPath` 错 | 待实施阶段 |
| `gogocode-vue` | 按目录逐批 review codemod diff | `.sync` / filters / 已移除实例 API 改写错误 | 待实施阶段 |
| `gogocode-element` | Element 主表单/表格页渲染 | Plus 映射缺失或样式崩 | 待实施阶段 |
| `gogocode-vue` × `gogocode-element` | 同一批弹层文件：打开→改值→关闭，断言父级回写 | 两个各自正确的改写合起来错：`.sync` 变成 `v-model:<旧库 prop>`，build 与 lint 全绿但绑定已死 | 待实施阶段 |
| `manual-router4` | 登录跳转 + 404 通配 | history / catch-all 行为错 | 待实施阶段 |
| `manual-pinia-or-vuex4` | Vuex 4 安装 API 冒烟 | store 注入失败 | 待实施阶段 |
| `eslint-vue3` | Vue3 eslint 规则 | 残留 Vue2 API lint | 待实施阶段

## 9. 回滚与责任人

| 单元 | 触发条件 | 恢复目标 | 责任人 |
|---|---|---|---|
| 整仓 | 冒烟失败 | 上一版本 | 前端组 |

## 10. 未决问题与证据缺口

### 人工补搜检查

| 项 | 结果 |
|---|---|
| `slot-scope` / 旧 `slot=` | 已纳入影响面 |
| 全局 `Vue.filter` | 已纳入影响面 |
| 非 `vue-*` Vue2-only / 编辑器包 | 已覆盖 vue-count-to 等残余候选 |
| `Vue.prototype.$*` / `this.$*` 定义与消费点 | 已登记定义与消费者 |
| `globalProperties` / `provide/inject` 迁移目标 | 已登记迁移目标 |
| lockfile 缺失或未解析 | 有 lockfile |
| `model:` 选项（自定义 v-model prop/event） | 已扫描：2 处活选项列入 core-vue 影响面 |
| `.native` / keyCode 修饰符 | 已扫描：6 处 `.native` 列入影响面 |
| `emits` 声明与事件双触发 | 已核对：无未声明 emit 的双触发风险 |
| `Vue.component` / `Vue.directive` / `Vue.mixin` 全局注册与指令钩子改名 | 已扫描：3 处全局组件注册列入影响面 |
| `<transition>` 过渡类名（v-enter → v-enter-from） | 已扫描：无 transition 组件使用 |
| 静默语义变更（v-if/v-for 优先级、v-bind 顺序、watch 数组、data 浅合并、attr coercion） | 已扫描：同元素 v-if+v-for 无命中；其余列入实施期核对 |
| `.sync` 修饰符与目标 UI 库 prop 身份 | 已扫描：11 处，其中 7 处绑在 element-ui 组件上，逐组件按 Element Plus 的 props+emits 重解析——dialog/drawer 去掉参数改裸 `v-model`，popover/tooltip 反而要加上参数，两族方向相反，不得互相套用 |
| 靠遍历伸进目标库内部的调用点 | 已扫描：3 处 `$parent.$parent` 写宿主弹层标志、2 处嵌套 `$refs` 链、1 处 `$nextTick` 改 `td.classList` 做表格合并、1 处对 `getElementById` 结果 `click()`（目标节点在弹层内，关闭态不挂 DOM）；逐点改公开 API 并断言宿主状态翻转 |
| 路由 history 实现与多页入口 URL 形态 | 已扫描：2 个入口的 Router 3 `mode` 均未设置（即 hash），沿用为 `createWebHashHistory`；改路径路由另立决策。断言首次 `replace` 后 `*.html` 入口名与 `crntProjectSelfCode` query 仍在 |
| `router-view` 上的 `ref` 归属 | 已扫描：2 处 `<router-view ref="routerView">`，Router 3 下 `ref` 落到匹配组件，Router 4 归 RouterView 自身；改 `v-slot="{ Component }"` 并断言父页仍调得到页面方法 |
| UI-kit `icon prop` 的 sprite 字符串 | 已扫描：2 处 `sprite-icon` class prop，均按目标组件 prop 重写并绑定 mount/点击断言 |
| `$options.filters` 过滤器对象访问 | 已扫描：3 处对象访问调用点，独立于管道写法列入 core-vue 影响面 |
| 裸 `<template>` 包默认槽 | 已扫描：4 处无属性缩进 `<template>`（Panel 正文与基本信息块），Vue3 下编成真实 `template` 元素后整块不渲染；逐处改具名槽并补 `vue/no-lone-template` |
| 挂载容器选择器对撞 | 已核对：`public/index.html` 挂载点 `#app` 与根组件根元素 `id="app"` 同名，Vue3 挂进容器后同一条 `#app` 规则命中两次（顶距翻倍），列入 ui 影响面并须二选一 |
| 被 CSS 抑制的目标库 overlay chrome | 已扫描：2 处 `::v-deep .el-drawer__header { display: none }`，Element Plus teleport 后锚点失配，被隐藏的 header 与应用自绘关闭钮并存；绑定弹层打开态断言 |
| dev 与 build 运行面差异（源码 CJS、`require.context`、多入口 URL 形态） | 已扫描：src 内 2 处 `module.exports`、单入口无 `require.context`；两条运行面各列一条验证 |
| router 导航静默变抛错（旧 `push/replace` 吞错覆写；按 name 跳转缺必填参数） | 已扫描：1 处 prototype 吞错覆写、5 处按 name 跳转，其中 1 处（启动期 `replace({name:'class'})`）缺必填参数，Router 4 下会抛错；逐调用点列入 §8 断言 |
| 外部全局脚本运行期契约 | 未发现 HTML/动态 loader 与 `globalThis.X` ready/instance polling 的关联命中 |
| 目标依赖弃用告警面（迁移后落在目标大版本已弃用 API；样式/构建工具自身弃用告警） | 已核对 Element Plus 弃用清单：`type="text"`（8 处）与 dialog `title` 插槽（3 处）落在已弃用 API 上，按 mount 刷告警；样式编译器 `@import` 前置注入为工具链弃用面，两类均在 console 处置协议内 |
| `<template v-for>` 的 key | 已核对：3 处 `<template v-for>` 的 key 在子节点上，须按 key-attribute 改到 template 上 |
| `transition-group` 默认根节点 | 已核对：2 处依赖默认包裹元素的选择器，目标版本不再渲染该根节点 |
| 作为根元素的 `<transition>`（transition-as-root） | 已核对：1 个组件以 transition 为根，按 transition-as-root 单列 |
| props default 工厂里的 `this` | 已核对：4 处 `default()` 读取 `this.$t`，Vue 3 工厂内没有 `this` |
| `inline-template` 属性 | 已全仓搜索，无 `inline-template` |
| custom element 的保留标签 `is` | 已核对：无 `<tr is="...">` 一类保留标签组件写法 |
| `@vue/composition-api` setup context（`ctx.root` / `ctx.parent` / `ctx.listeners`） | 已核对：6 处 `ctx.root` / `ctx.parent`，Vue 3 setup context 没有这些字段 |

- 无阻塞缺口；实施需另授权
