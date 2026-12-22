# 决策目录：什么要问，什么直接定

原则：能从仓库、官方文档或 registry 查出来的，查出来就用；有安全默认值的，用默认值并写进
报告。只有下面三件事要问用户，而且要触发了才问。普通项目通常一个问题都没有。

## 只问这三件事

| # | 问题 | 什么时候问 | 建议怎么给 | §7 单元 |
|---|---|---|---|---|
| 1 | 分析哪个项目；A→B 时目标仓是哪个 | 候选不止一个，且用户没有指明 | 依赖 `vue` 2.x、离根目录最近的那个 | `setting:project` |
| 2 | 某个依赖包怎么处理 | 查过 registry 与上游后仍没有可靠的 Vue 3 替代，**并且**源码里真的在用 | `replace` / `fork` / `remove` 三选一，写明各自代价 | `package:<包名>` |
| 3 | 能不能接受某个行为变化 | 某个具体行为确定保不住 | 写清现在是什么样、升级后是什么样 | `behavior:<slug>` |

不要问的情况：

- 用户在调用里已经说过的（例如给了 `--output-dir`、点名了目录）。
- 只是「可能」有影响。先查清楚；查不清楚的写进 §10，不要让用户替你判断。
- 包有可靠替代，或包装了但源码没用。前者直接写替代方案，后者 §2 记 `unused` 并建议移除。
- 路径。入口已经决定路径，见 `migration-path-ladder.md`。
- 浏览器范围。一律按现代浏览器分析，配置里还写着 IE 也不问，处理办法见下面的默认值表。

第 2 问的「可靠」指：上游或公认的继任包声明支持 Vue 3，且仍在维护。只找到无人维护的
移植版，不算可靠。

## 怎么问

- 第 1 问没有答案就无法分析，单独先问。其余两类等画像做完，**合并成一条消息**一次问完。
- 每个问题写四点：要定什么、为什么要用户定（指到文件或配置）、建议、选别的会怎样。
- 用平常的话问。不要求用户回复固定格式的口令，也不要列一串内部字段名。
- 问之前先把报告写完：未答的行写 `needs_user`，其余照常。用户不回答，这份报告也能看。

示例：

> 报告已写到 `docs/vue3/`，还差 2 个问题：
>
> 1. `vue-count-to` 在首页用着，没有还在维护的 Vue 3 版本。建议换成 countup.js 自己封装一个
>    小组件，约 1 个文件。也可以直接去掉，数字就不再滚动。
> 2. `src/plugins/loader.js` 允许外部脚本用 `window.Vue.component()` 注册组件。升级后，外部按
>    Vue 2 写的组件都不能再用，要由提供方重写。建议接受，并提前通知提供方。不接受就只能先不升。
>
> 其他选择我都用了默认值，列在报告 §7，想改哪个直接说。

## 怎么读答复

| 用户说 | 怎么处理 |
|---|---|
| 「按建议来」「可以」「都行」「你定」 | 本条消息里列出的问题全部采用建议。每行 `来源` 写 `用户决定`，引用原话 |
| 「第 2 个改成 Pinia」「包管理器用 pnpm」 | 只改点到的那几项，其余不变 |
| 只答了一部分 | 答了的落定，没答的保持 `needs_user`，不要当成同意 |
| 答非所问或两种理解都说得通 | 只就那一项再问一句 |
| 「先不管它」「以后再说」 | 该行写 `deferred`。它若是 High/blocker 或路径必需，交接 gate 保持 `frozen` |

边界：

- 同意只覆盖**已经展示过**的问题。之后新冒出来的问题要重新问。
- 默认值不是用户同意。没人表态的行写 `默认采用`，不得写成 `用户决定`。
- **报告完成不等于同意改代码。** 用户在这里说的「可以」「继续」只用来落定决策；开始实施
  要另外得到明确授权。

## 直接采用的默认值

全部写进 §7，`来源` 写 `默认采用`，`依据` 写本项目的证据。用户可以随时改。

| 项 | 默认值 | 理由 | 写到哪 |
|---|---|---|---|
| 迁移路径 | 原地升级 `direct-vue3`；A→B `host-port-direct` | 入口决定 | `path:<id>`、§3 |
| 输出目录 | `--output-dir` 或用户说的位置，否则 `<project-root>/.vue2-to-vue3-upgrade-analysis`；A→B 时放在 B 的根目录 | 目录独立，删掉即可还原；A 不改动 | `setting:output-dir` |
| 包管理器 | 依次看 `packageManager` 字段、CI 实际用的、与 workspace 同级的 lock。仍判断不了则 `lockfile_status: unparsed`，gate 保持 `frozen` | 跟随项目现状 | `setting:package-manager` |
| 浏览器范围 | 现代浏览器（Chrome 等）：沿用项目 browserslist，没有配置就用构建工具默认值。配置里还写着 IE 时当作遗留配置，按去掉 IE 后的范围分析，并在 `依据` 里建议删掉那一条。若还有 `last 2 versions` 这类范围写法，同时建议加上 `not dead`，否则 IE 10/11 仍在范围内 | Vue 3 不能在 IE 上运行，polyfill 和 `@vitejs/plugin-legacy` 也补不了 | `setting:browsers`、§1 `browser_support_floor` |
| 目标版本 | `evidence_as_of` 当天 registry 上互相兼容的稳定版，major 以官方迁移文档覆盖的为准；没有迁移文档的构建和 lint 工具取当天稳定版。不直接取 `latest` | `latest` 可能已越过迁移文档的区间 | `setting:target-versions`、§1、§2 |
| Node 版本 | 当前 Node 满足目标范围就沿用。否则取范围内维护期最长的 Active LTS 的精确补丁版，按 `evidence_as_of` 当天的官方 release schedule 计算 | 各声明面只能填一个值 | `setting:node`、§1 `selected_node_version` |
| Node 过渡 | `upgrade-before-vue`：先让旧代码在新 Node 上跑通，再动 Vue。旧构建可能跑不了新 Node（如 webpack 4）时，写明先试的办法和退路 `temporary-dual-node` | 一次只改一个变量；细则见 `environment-preflight.md` | `setting:node`、§1 `node_transition_strategy` |
| 构建工具 | Vite。源码大量依赖 webpack 专有能力、替换代价高时用 `cli5-webpack5` | 见 `subsystem-inventory.md` | `subsystem:build`、§3 `build_axis` |
| 路由 | `router_major: 4` | 官方迁移文档区间是 3 → 4；裸装会装到 5 | `subsystem:router` |
| 状态库 | `store_target: vuex4` | 改动最小；换 Pinia 是另一件事 | `subsystem:store` |
| 国际化 | `i18n_mode: legacy`；子系统在范围内但没用 vue-i18n 写 `none`；子系统 `not_applicable` 时不写这一行 | 保留现有 `$t` 写法。须确认所选大版本仍支持 legacy | `subsystem:i18n-plugins` |
| 测试 | `test_runner: keep`，只升 `@vue/test-utils` | 换 runner 后测试变红，分不清原因 | `subsystem:test` |
| UI 库 | 与 Vue 3 同一次切换 | Vue 2 的 UI 库不能在 Vue 3 上运行 | `subsystem:ui`、§3 `ui_cutover_staging` |
| 子系统范围 | High/blocker 与路径必需的全部纳入 | 少一个就升不上去 | `subsystem:<id>` |
| 分析范围 | 原地升级 `full-stack`；A→B `page-closure` | 入口决定 | §1 `batch_scope` |
| 行为 | 保留现有可观察行为 | 默认姿态 | 状态表 `behavior_parity_required: yes` |
| 离线 | 照常写报告，`partial` + `frozen`，把没查到的列进 §10 | 见 `environment-preflight.md` | 状态表 `network_mode` |
| 责任人 | `待指定` | 分析阶段不需要 | §9、决策记录 |

用户改了默认值后，重算受影响的部分再出报告：配方、目标版本、Node 范围、§8 验证行，以及
有决策记录的单元。

## 状态

§7 每行的状态：

| 状态 | 含义 | 来源 |
|---|---|---|
| `decided` | 已定 | `默认采用` 或 `用户决定` |
| `needs_user` | 等用户回答上面三问之一。`决定` 写建议 | `—` |
| `blocked` | 证据不足，或用户的选择使路径走不通（例如新旧两套外壳要长期并存） | `—` |
| `deferred` | 用户明确说以后再定 | `用户决定` |

顶层状态：

| 情况 | `analysis_status` | `decision_status` | `batch_implementation_gate` |
|---|---|---|---|
| 环境预检失败 | `blocked`，不写报告 | `not_needed` | `frozen` |
| 项目已经是 Vue 3，用户没要求残留审计 | 对话里说明后停止，不写报告 | — | — |
| 还有 `needs_user` | `partial` | `needs_choice` | `frozen` |
| 离线，或目标版本没查全 | `partial` | 有未答问题写 `needs_choice`，否则 `decided` | `frozen` |
| 路径走不通 | `blocked` | `decided` | `frozen` |
| 都定了，但有 `deferred` / `blocked` 行，或 lockfile 不是 `present` | `complete` | `decided` | `frozen` |
| 都定了，High/blocker 与路径必需的行都是 `decided`，lockfile `present` | `complete` | `decided` | `ready` |

`ready` 只表示分析可以交接（handoff only）。`implementation_readiness` 始终是 `not_assessed`。
