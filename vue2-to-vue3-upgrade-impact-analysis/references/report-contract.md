# 报告契约

## 文件名

- `vue2-to-vue3-upgrade-report.md`（必填）
- `upgrade-summary.json`（必填，≤12 KiB）
- `inventory.json`（执行 profile 时必填）
- `decision-records/migration-path__<path-id>.md`（路径单元必填）
- `decision-records/subsystem__<subsystem-id>.md`（每个 High/blocker 或 `required_for_path=yes` 的子系统必填；
  其余子系统、设置、包和行为只在 §7 占一行，不产生记录）

语言：可见正文默认简体中文；枚举、包名、版本、路径、命令、URL 保持英文原文。

## 报告目录解析

1. 显式 `--output-dir`
2. 否则用默认目录 `<project-root>/.vue2-to-vue3-upgrade-analysis`；A→B 时 `<project-root>`
   指目标仓 B（`implementation_target`），不往 A 里写任何文件

用户用平常的话指定了位置，等同于给了 `--output-dir`。都没给时直接写默认目录，并在回复里报出绝对路径，不必先问：目录独立，删掉即可
还原。输出目录只属于本 Skill；自己管理证据目录的上层流程必须显式传 `--output-dir`。

## 多批次布局

| 批次数 | 布局 |
|---|---|
| 1 | 报告在证据目录根 |
| ≥2 | `<entry-kind>/<workspace-slug>__variant-<build-variant>__scope-<batch-scope>/vue2-to-vue3-upgrade-report.md` + 根 `BATCH-INDEX.md` |

`entry-kind`：`workspace` / `host-port`（多仓清单只在对话里列候选，不产生报告包）

## 顶层状态字段

| 字段 | 取值 |
|---|---|
| `analysis_status` | `partial` / `blocked` / `complete` |
| `decision_status` | `needs_choice` / `not_needed` / `decided` |
| `batch_implementation_gate` | `frozen` / `ready`（**仅分析交接**；≠实施授权） |
| `implementation_readiness` | `not_assessed`（本技能固定值） |
| `behavior_parity_required` | `yes` / `no` |
| `network_mode` | `online` / `offline` / `partial` |
| `report_path` | 实际报告目录（禁止单独 `.` / `./`；须与校验时目录 resolve 等价；相对路径相对进程 cwd） |
| `evidence_as_of` | 证据采集日，`YYYY-MM-DD`（registry/官方页/仓画像读取日；非“永远正确”证明） |

以下为独立输出字段；不表示任何外部流程的状态或实施授权：

| 字段 | 取值 |
|---|---|
| `schema` | `vue3-upgrade-report/v1` |
| `producer` | `vue2-to-vue3-upgrade-impact-analysis` |
| `summary_path` | 同一输出目录内的 `upgrade-summary.json` |
| `visual_acceptance_required` | `yes` / `no` |

`batch_implementation_gate=ready` 额外要求：§1 的结构化字段必须为
`lockfile_status: present`；`absent` / `unparsed` 一律保持 `frozen`。每个
High/blocker 与每个 `required_for_path=yes` 均为 `decided`（`deferred` 只允许
`complete`+`frozen`）。`network_mode: offline` 时不得写 `complete`，gate 保持 `frozen`。
只做摸底、不交接实施时，`partial` + `frozen` 是合法终态，未答的行保持 `needs_user`。
各种情况对应的顶层状态见 `user-decision-catalog.md` 的「状态」。

`upgrade-summary.json` 额外必填（仍 ≤12 KiB；不得出现 `required_skill` /
`consumer_skill` / `handoff_skill`）：

| 字段 | 取值 |
|---|---|
| `lockfile_status` | `present` / `absent` / `unparsed`（与 §1 一致；`ready` 时必须 `present`） |
| `entry_mode` | 可选 `upgrade`（缺省）/ `residual-audit`；与 `recommended_path` 双向一致 |
| `named_recipes` | 配方 id 字符串数组（≤20）。`complete` 且路径不是 `residual-audit` 时非空。升级包不得出现 `vue-compat` |
| `named_validations` | 实施期验证短句数组（≤20）。`complete` 时非空，且能对应 `named_recipes`；每条运行面各需一条带 `lane:<name>` 标记的验证；提出了代码改动时必须有一条含 `console-baseline` |
| `runtime_lanes` | 运行面数组，取值 `dev` / `build` / `preview` / `ssr`。提出了代码改动（`named_recipes` 非空）时必填非空 |
| `ui_behavior_contract` | 可选对象；报告 §5 写了该块时必填。`required_assertions` 为 3..20 条具体断言 |
| `recipe_constraints` | 对象数组（≤20）：`id` / `after` / `atomic`，可选 `overlaps_with`。`complete` 且 `named_recipes` 非空时必填 |
| `decision_records` | 每份决策记录的路径，与 `decision-records/` 里的文件一一对应。写绝对路径；相对路径按校验时的 cwd 解析，不是相对本文件 |
| `next_action` | `complete` → `analysis_complete`；`needs_choice` → `answer_open_questions`，不得用 `analysis_complete` |

`recipe_constraints` 记录**顺序与原子性**，不是任务排期：

- `id` 必须与 `named_recipes` 一一对应（不多不少，不重复）
- `after` 每项只能是保留锚点 `baseline-green` / `visual-baseline` /
  `console-baseline` / `node-lane` / `first-install` / `runtime-cutover` /
  `post-cutover`，或另一个 `named_recipes` id；
  禁止自引用，recipe→recipe 边禁止成环
- `atomic`：`yes` 表示该配方没有可停留的中间态（必须整体落地或整体回退），
  `no` 表示可按目录/模块分批并逐批 review diff
- `overlaps_with`：可选字符串数组，声明与本配方**改写同一批调用点**的其他
  `named_recipes` id（典型：Vue core codemod × UI 库 codemod 同时命中 `.sync` /
  `v-model` 绑定）。声明必须**双向对称**（A 写了 B，B 也必须写 A）——单边声明
  正是它要消除的那个无主交叉点。校验器拒绝非对称声明、自引用和未命名配方。
  凡声明了 `overlaps_with`，§8 必须为该交集单列一行验证，不能用任一配方自身的
  验证行顶替

```json
{ "id": "gogocode-element", "after": ["runtime-cutover"], "atomic": "no",
  "overlaps_with": ["gogocode-vue"] }
```

约束的判定依据见 `implementation-sequencing-constraints.md`。本阶段只描述顺序，
不产出任务、责任人或工作量。

## 必选章节（按顺序）

1. 基线与假设
2. 仓画像与依赖就绪度
3. 推荐迁移路径
4. 子系统影响清单
5. 分层影响分析
6. 风险分级
7. 决策清单
8. 验证矩阵
9. 回滚与责任人
10. 未决问题与证据缺口

章节「1. 基线与假设」必须出现结构化字段
`lockfile_status: present|absent|unparsed`，并说明 lock 路径、解析错误或缺失时的
复现性风险。即使正文另写「无 lockfile」，也不得用自然语言同义词代替该字段；
非 `present` 时 handoff gate 必须
`frozen`。
§1 可复述 `evidence_as_of`；若复述则必须与状态表一致。

§1 还必须出现以下两个锚点字段（校验器强制，禁止占位）：

- `repo_revision:` 分析时刻的 git HEAD commit（无 git 时写关键文件 digest 并注明）。
  分析包只对该仓库状态有效；下游在消费本包前必须重跑画像并比对
  `repo_revision` / `vue_major` / `builder` / `ui_stack`，漂移即判定分析 stale、
  回炉重跑，不得沿用旧包。`inventory.json` 的 `repo_revision` 与 §1 不一致时
  校验器直接报错（stale analysis packet）。
- `browser_support_floor:` browserslist / `.browserslistrc` 原文；没有配置就写
  「无 browserslist 配置；Vite 默认 modern target（不含 IE11）」。两种情况都不用问。
  原文里还写着 IE 时照抄，并注明「遗留配置，Vue 3 不支持」；§7 的 `setting:browsers` 仍写
  `默认采用` 现代浏览器，`依据` 里建议删掉那一条。

**已是 Vue3 的入口规则：** 画像 `vue_major` 为 `3`（或大面积 Vue3 源码与 Vue2
基线描述矛盾）时，不得按 Vue2 基线模板产出 `complete` 报告。默认在对话里说明后停止，
不写任何文件；用户主动要求时，才按下面的残留审计形态产出。
`inventory.json` `vue_major=3` 而报告 `complete` 且状态表未写
`entry_mode: residual-audit` 时，校验器报错。

### residual-audit（残留审计形态）

已是 Vue3 的仓没有 cutover 可规划，所以本形态把「升级路径机器」换成「上一轮迁移
留下了什么」。只在用户主动要求时才写：§7 的 path 行必须是
`用户决定` 并引用用户原话。没有这句话就停下，不写报告。

- 状态表加一行 `entry_mode | residual-audit`。该字段缺省即 `upgrade`，所以此前
  写的所有升级包依然合法；写了就必须与路径 id 双向一致。
- §3 `推荐路径 id：residual-audit`。三轴照写，但描述的是**当前观测到的现状**，不是提议的
  切换。
- §1 的 Node 矩阵照写，但 `analysis_status=complete` 不再要求解析出目标 Node
  ——本形态不提议更换工具链。
- §5 必须出现 `### residual_findings`，五个标记均非占位：
  `compat_shims_present:`（compat alias / `compatConfig` 是否仍在生效，warning 是否
  已分类）、`codemod_artifacts:`（上一轮 codemod 的错误改写特征，以及 build/lint
  为何没拦住）、`silent_break_residues:`（`.sync` 产物 prop 身份、`$options.filters`
  对象访问、`.native`、枚举改名等静默失效残留）、`runtime_lane_residues:`（只在
  dev 或只在 build 暴露的残留）、`required_cleanup_assertions:`（≥3 条唯一断言，
  逐条对应 §8）。
- 免除只针对「不提议代码改动」。一旦 `named_recipes` 非空（即本包提出了清理动作），
  `recipe_constraints` / `runtime_lanes` / `console-baseline` 命名验证与升级包**同等
  要求**——清理同样要落到两条运行面上，同样需要清理前的控制台基线做对照。
- 金样例：`fixtures/residual-audit/`（报告 + summary + inventory + 决策记录）。

§1 还必须分别记录当前与目标 Node 契约，禁止只写“Node 18 PASS”或笼统的
“Vue3 最低 Node”：

- `host_node_version:` 当前分析进程的 `node -v`
- `current_node_contract:` 当前项目 pins / `engines` / CI / 容器 / 部署声明的综合结论
- `current_node_evidence:` 逐项来源，并区分“声明”与“已知绿色基线”
- `target_node_requirement:` 已选目标工具链精确版本的 `engines.node` 可满足交集
- `target_node_sources:` `package@version → engines.node`（无字段也要明确写）及官方/registry 证据，至少一个完整的 `https://` URL
- `node_compatibility_status:` `compatible` / `upgrade-required` / `conflict` / `unknown`
- `node_transition_strategy:` `same-node` / `upgrade-before-vue` /
  `temporary-dual-node` / `blocked` / `undecided`
- `selected_node_version:` 交集里**实际要落到** `.nvmrc` / `engines.node` / CI /
  Docker / 部署 builder 的那一个版本。`node_compatibility_status: upgrade-required`
  时**由校验器强制**：缺失报错，写成区间（含 `||` / `^` / `~` / `>=` / `x`）也报错——
  区间不是版本，`target_node_requirement` 不能顶替这一行。缺它就等于把各声明面填什么
  留给实施期各自决定，声明面必然分叉。`compatible` + `same-node` 不要求：那种情况下
  没有任何声明面被改写，可写当前基线版本或省略。

`target_node_requirement` 必须保留完整 semver 联合范围，不能把
`^20.19.0 || >=22.12.0` 简化为“Node 20+”。`analysis_status=complete` 不允许目标要求或
`node_compatibility_status` 仍为 `unknown`（`residual-audit` 除外）。
`node_compatibility_status=conflict|unknown` 时 handoff gate 必须 `frozen`；
`upgrade-required` 时 §4 的 `build` 必须为 `high|blocker`、
`required_for_path=yes`，并按普通 High 子系统进入 §7 与 Decision Record。

当 `推荐路径 id` 为 `host-port-direct` 或 `topology_axis: host-port` 时，§1 **额外**
必须出现具体值（禁止占位）：

- `source_root:` Vue2 源仓绝对或仓内可解析路径（只读）
- `implementation_target:` Vue3 宿主仓 B（实施落点）
- `forbid_source_mutation: yes`
- 建议同时写 `batch_scope: page-closure|full-stack`（页闭包为 A→B 轻量默认）
- **双根 lock：** 写 `source_lockfile_status:`（A，只读画像）与
  `host_lockfile_status:`（B）。`lockfile_status` 在 host-port **默认等于
  `host_lockfile_status`**（实施落点 B 的可复现性）。A 无 lock 不得单独把
  handoff 永久冻死——若 B lock=`present` 且该定的都已定，gate 可为 `ready`；
  若 B lock 非 `present`，gate 必须 `frozen`。

章节「3. 推荐迁移路径」必须出现字面：`Composition API 全仓重写：另立项，本次不评估工作量`。
章节「3」必须出现 `推荐路径 id：<path-id>`，取值由入口决定（见
`migration-path-ladder.md`）：

| 入口 | 路径 id | `runtime_axis:` | `build_axis:` | `topology_axis:` |
|---|---|---|---|---|
| 原地升级 | `direct-vue3` | `direct-vue3` | `vite` / `cli5-webpack5` / `existing-vite` | `single-cutover` |
| A→B | `host-port-direct` | `direct-vue3` | 优先 `existing-vite` | `host-port` |
| 残留审计 | `residual-audit`（仅限 `entry_mode: residual-audit`） | `direct-vue3` | 现状 | 现状 |

三个轴标记都必须写出来。校验器拒绝路径 id 与轴不一致的报告，也拒绝任何打算使用
`@vue/compat` 的升级包；写「不使用」不受影响。§7 唯一 path 行的 id 必须与 §3 相同。

§4 的 `ui` 行为 `in_scope` 且就绪度是 `replace` 或 `needs-major` 时（UI 库整体替换
或大版本跨越），章节「3」必须额外出现：

- `ui_cutover_staging: with-runtime`。只有这一个取值：Vue 2 的 UI 库不能在 Vue 3 上运行，
  必须与运行时同一次切换。代价是 Vue core 改写与 UI 库改写落在同一批调用点上，两个各自正确
  的改写合起来可能是错的（见 `named-migration-recipes.md` 的 Recipe intersections），所以
  §8 必须单列交集验证。取值后可直接续写中文理由。

当 §2 出现 UI-kit、Tailwind/reset、表格/editor/tree/DAG 等视觉触发包，或
源码证据命中 scoped-style/fallthrough/theme/Teleport 风险时，状态表必须写
`visual_acceptance_required: yes`，§5 必须含 `### ui_visual_risk` 与以下非空标记：

- `triggers:`
- `legacy_selectors:`
- `css_entry_order:`
- `theme_and_teleport:`
- `tailwind_reset:`
- `primary_sample:`
- `secondary_sample:`（不适用时写有依据的 `not_applicable`）
- `baseline_status:`
- `required_visual_states:`（`visual_acceptance_required: yes` 时至少列 **5 个唯一状态**，
  逗号分隔；下游视觉门禁按状态行硬计数 ≥5，少于 5 会在基线窗口关闭后才失败。
  summary 的 `ui_visual_risk.required_states` 同样要求 5..20 项）
- `recommended_next_action:`（通用动作，不得填写其他 Skill 名称）

仅写“做视觉回归”不合规。无触发器时可写
`visual_acceptance_required: no`，但须保留可审计的证据理由。

§4 的 `ui` 行为 `in_scope` 且就绪度是 `replace` 或 `needs-major` 时，§5 还必须含
`### ui_behavior_contract`，与 `ui_visual_risk` **并列而不是合并**——懒挂载、prop 改名、
枚举改名、事件契约变化都是视觉 diff 看不见、build 也不报的行为破坏，放进视觉块等于
用截图去验证一件截图验证不了的事。以下标记非空（不适用时写带依据的
`not_applicable`）：

- `mount_timing:`（新库是否延迟/懒挂载子树，`$refs` 何时可用）
- `prop_renames:`（值契约改名。**弹层可见性 prop 必须逐组件查目标库 props+emits**，
  禁止写成全库统一规则：Element UI→Plus 里 dialog/drawer 是 `:visible.sync` →
  `v-model`（去掉参数），popover/tooltip 是裸 `v-model` → `v-model:visible`
  （加上参数），两族方向相反，任一族的结论都不能套到另一族。另记受控模式对
  `trigger` 的影响：改 `trigger` 让弹层出现不算修复）
- `kit_internal_traversal:`（靠遍历伸进目标库内部而不是走公开 API：`$parent` 多跳
  写宿主状态、嵌套 `$refs` 链、`$nextTick` 里改 kit 渲染出的 DOM（`classList` /
  `querySelector`）、对查出来的节点 `click()`。跳数与内部 DOM 都不是契约，升级即
  改写；断言必须落在**宿主状态真的变了**，不是处理函数跑了）
- `enum_renames:`（size / type 等枚举取值改名或删除，旧值静默失效）
- `event_contract:`（`update:<prop>` 事件名、payload、`emits` 声明与双触发）
- `slot_contract:`（插槽名与作用域参数结构）
- `slot_content_shape:`（插槽**内容形状**约束：触发型插槽对唯一子节点的根类型有要求，
  与改名无关。放组件型根时构建与视觉都不报，只在运行时报 non-element root node
  且转发 ref 失效）
- `required_behavior_assertions:`（逗号分隔，**至少 3 条唯一断言**；每条对应 §8 一行
  交互级验证。下限只是防止用一行敷衍，真正的义务是每个非 `not_applicable` 的类别
  都要产出断言）

summary 的 `ui_behavior_contract.required_assertions` 必须同时给出（3..20 条），
否则下游只读 summary 时看不到这些断言。

章节「3」或「7」附近必须出现：`Name, never run`，**或**同时出现「命名配方」与「不执行」（二者缺一不可；仅有「命名配方」表头不算）。
章节「10」必须出现字面：`人工补搜检查`，并勾选/回答下列项（即使 profile 已扫描）：

- `slot-scope` / 旧 `slot=` 模板
- 全局 `Vue.filter` 注册
- 非 `vue-*` 前缀的 Vue2-only / 编辑器类包
- `Vue.prototype.$*` 定义与 `this.$*` 消费点（独立行）
- 对应的 `app.config.globalProperties` 或 `provide/inject` 迁移目标（独立行）
- lockfile 缺失或未解析时的版本复现风险
- `model:` 选项（自定义 v-model；必须区分父级 v-model 消费的「活」选项与
  显式 `:prop` 绑定的「死」选项，活选项标 blocker——Vue3 下静默失效不报错）
- `.native` / keyCode 修饰符（build 都不报错，会不会失效要看写法。`@keyup.13` 这类数字键、
  没带具体按键的 `@keyup.native` 不再触发；`@keyup.enter.native`、`@click.native` 通常仍会
  触发，除非目标组件在 `emits` 里声明了同名事件，或没把 attrs 透传到根元素。都应删掉 `.native`）
- `emits` 声明与事件双触发（未声明 emit 走 attrs fallthrough 触发两次）
- `Vue.component` / `Vue.directive` / `Vue.mixin` 全局注册与自定义指令钩子改名
- `<transition>` 过渡类名（`v-enter` → `v-enter-from`；动画静默失效）
- 静默语义变更族（v-if/v-for 优先级、v-bind 合并顺序、watch 数组、
  mixin data 浅合并、attribute coercion）
- `.sync` 修饰符与目标 UI 库 prop 身份（`:p.sync` → `v-model:p` 保留的 `p` 是**旧库**
  的 prop 名；同批替换 UI 库时必须**逐组件**按新库 props+emits 重解析，且不得把某个
  弹层组件的结论套到另一个——两族方向可能相反。否则绑定编译通过却写不进任何 prop，
   常表现为子树不挂载、`$refs` 取不到，或弹层不开而本地标志已翻）
- 靠遍历伸进目标库内部的调用点（`$parent` 多跳写宿主状态、嵌套 `$refs` 链、
  `$nextTick` 里改 kit 渲染出的 DOM、对查出来的节点 `click()`）：跳数与内部 DOM 都不是
  契约；逐点写明改成哪个公开 API，断言落在宿主状态真的变了
- 路由 history 实现与多页入口 URL 形态（Router 3 的 `mode` 缺省是 hash，Router 4 无
  缺省；逐入口记录当前 mode 并沿用，改路径路由是另一个决策。多页仓还须断言首次
  `push`/`replace` 之后 `*.html` 入口名与 query 仍在）
- `router-view` 上的 `ref` 归属（Router 3 的 `router-view` 是函数式组件，`ref` 落到
  匹配组件；Router 4 的 `RouterView` 是有状态组件，`ref` 归它自己，父页调子页方法会抛
  TypeError；逐处改 `v-slot="{ Component }"` 并断言父页仍调得到）
- UI-kit `icon` prop 的 class/sprite 字符串（目标 prop 是否要求 Component；逐调用点
  分类为静默缺图或 mount throw，并绑定渲染/交互断言）
- `$options.filters` 对象访问调用点（与模板管道 `| filter` 是两处独立改写面，
  codemod 通常只处理管道）
- 裸 `<template>` 包默认槽（无 `v-if`/`v-for`/`v-slot` 的缩进 `<template>`：Vue2
  透明拆包，Vue3 编成真实 `template` 元素，子节点被 UA 样式表整块隐藏；标记与
  `vue/no-lone-template` 静态验证的归属都要写明）
- 挂载容器选择器对撞（HTML 入口的挂载选择器 vs 根组件根元素的 id/class：Vue3 挂进
  容器而不替换它，同名时同一条全局规则命中两次，`padding`/`min-height` 翻倍）
- 被 CSS 抑制的目标库 overlay chrome（隐藏 dialog/drawer `__header`、`__close`
  的规则在目标库 teleport 后锚点失配，被隐藏的 chrome 回来而应用自绘的替代件仍在，
  症状是**重复控件**；逐条判定锚点是否留在原处，并优先改用目标库自带 opt-out prop）
- dev 与 build 运行面差异（源码内 CJS、`require.context`、多入口 URL 形态、
  `base`/`publicPath`、env 分支）：两条运行面各自的验证归属必须写明，
  不得以其一代替另一条
- router 导航静默变抛错（旧版 `push`/`replace` 的 prototype 吞错覆写与 `.catch`
  吞错在新版失效；按 name 跳转缺必填参数由静默变抛错）：吞错覆写掩盖的失败面与
   逐调用点的必填参数核对都要写明，这是**静默被移除**而非被引入的一族
- 外部全局脚本运行期契约（HTML/动态 script loader、`window.X` / `globalThis.X`
  ready/instance polling、host DOM selector、超时/清理；静态复核不得代替真实挂载后的
  ready → instance → 最小行为 round-trip）
- 目标依赖弃用告警面（迁移后落在目标大版本**已弃用**的 API 上；样式/构建工具
  自身的弃用告警）：构建与截图都看不见，只在控制台按 mount / 按编译刷量，
  处置口径见 `impact-and-validation.md` 的控制台分类
- `<template v-for>` 的 `key`（官方 `key-attribute`：`<template v-for>` 上的 key
  与非 `v-for` 节点上的 key 不再按 Vue 2 的规则放置）
- `transition-group` 默认根节点（默认不再渲染包裹用的根元素）
- 作为根元素的 `<transition>`（`transition-as-root`）
- props `default` 工厂里的 `this`（`default()` 内访问 `this` 失效，例如 `this.$t`）
- `inline-template` 属性（已移除）
- custom element 的保留标签 `is`（`<tr is="my-row">` 这类写法不再按组件渲染）
- `@vue/composition-api` 的 setup context（`ctx.root` / `ctx.parent` /
  `ctx.listeners` / `ctx.refs` 在 Vue 3 的 setup context 中不存在；与全仓
  Composition 重写不是同一件事）

上述每一项必须有**独立行**与非空实质结果；禁止一行打包全部项，禁止仅写
`已声明` / `已检查` / `已核对` / `ok` 等空泛词。

§4 必须覆盖默认子系统全集（`core-vue` / `router` / `build` / `store` /
`ui` / `test` / `lint-ide` / `i18n-plugins` / `composition-existing` /
`blockers`）；不适用者标 `not_applicable`，不得省略。
§4 中每个 `risk` 为 `high`/`blocker` 的 `in_scope` 子系统，以及每个
`required_for_path=yes` 行，必须出现在 §7；`analysis_status=complete` 时，它们和路径都须有
对应的 decision record。其余子系统不产生记录。
`in_scope` 且 `high`/`blocker` 的行必须 `required_for_path=yes`。

## 仓画像表列（§2）

`包名 | 当前版本 | Vue3 就绪度 | 建议 | 证据`

就绪度：`ready` / `needs-major` / `replace` / `unknown` / `unused`

## 子系统表列（§4）

`子系统 | scope_status | 风险 | 就绪度 | required_for_path | 命名配方 | 说明`

`required_for_path`：`yes` / `no`

## 验证矩阵表列（§8）

`命名配方 | 实施期命令 | 失败证明什么 | 证据状态`

§4 中 `in_scope` 且命名配方不是 `—` 的每一配方 id，必须在本表出现至少一行。
实施期命令本阶段不执行；禁止空行或 `待补` / `tbd`。

## 决策清单表列（§7）

`决策项 | 类型 | 状态 | 来源 | 决定 | 依据`

这张表回答两件事：定了什么、谁定的。什么该问、默认值是什么，见 `user-decision-catalog.md`。

### 要有哪些行

| 类型 | 决策项 | 什么时候必须有 |
|---|---|---|
| `path` | `path:<id>` | 恰好一行 |
| `setting` | `setting:project`、`setting:output-dir` | 总是 |
| `setting` | `setting:package-manager`、`setting:browsers`、`setting:node`、`setting:target-versions` | 升级包 |
| `subsystem` | `subsystem:<id>` | High/blocker、`required_for_path=yes`，以及 `in_scope` 的 `router` / `store` / `i18n-plugins` / `test` |
| `package` | `package:<npm 包名>` | §2 就绪度为 `unknown` 的每个包 |
| `behavior` | `behavior:<slug>` | 某个行为变化确定避免不了 |

§2 的 `unknown` 在报告里指：查过 registry 和上游，源码确实在用，仍没有可靠的 Vue 3 替代。
画像脚本输出的 `unknown` 只表示还没查，不能原样抄进来。

### 状态与来源

- 状态：`decided` / `needs_user` / `blocked` / `deferred`
- 来源：`decided` 写 `默认采用` 或 `用户决定`；`deferred` 只能是 `用户决定`；其余写 `—`
- `用户决定` 的「依据」必须用「…」引用用户原话
- 用户在请求里点名的项目、目标仓或输出目录写 `用户决定`；自己推出来的才写 `默认采用`
- `package` 与 `behavior` 不能是 `默认采用`，定了就必须是 `用户决定`
- 有 `needs_user` 行，当且仅当 `decision_status: needs_choice`
- `behavior_parity_required: no`，当且仅当有一行 `behavior` 已定为 `accept`

### 「决定」怎么写

行定了之后，下面这些必须带上取值；`needs_user` 行写建议。

| 决策项 | 写法 |
|---|---|
| `subsystem:router` | `router_major: 4` 或 `5` |
| `subsystem:store` | `store_target: vuex4` 或 `pinia` |
| `subsystem:i18n-plugins` | `i18n_mode: legacy`、`composition` 或 `none`（没用 vue-i18n） |
| `subsystem:test` | `test_runner: keep` 或 `vitest` |
| `package:<包名>` | 以 `replace` / `fork` / `remove` 开头，接具体做法 |
| `behavior:<slug>` | 以 `accept` / `keep` 开头，接具体内容 |

纳入某个子系统和它的取值写在同一行，例如「纳入；`store_target: vuex4`」。同一取值若也写进
decision record，两处必须一致。`i18n_mode` 只管 vue-i18n，不能顺带决定另一个组件包怎么处理。

## 校验

```shell
python -m unittest discover -s tests -v
python scripts/validate_report.py <report.md>
python scripts/validate_report.py --evidence-dir <evidence-dir> [--json]
```

退出码 `0` / `3` / `4`。通过只表示结构合规。
