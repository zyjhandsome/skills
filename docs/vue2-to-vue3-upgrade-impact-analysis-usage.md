# Vue2→Vue3 升级影响分析 — 使用导览

> 受众：第一次跑本 Skill 的同学，以及只需要决策包、还不改代码的调用方。  
> 基准：`vue2-to-vue3-upgrade-impact-analysis/SKILL.md` + `references/*`。  
> 语言：正文简体中文；枚举、包名、路径、命令、URL 保持英文原文。
>
> 本 Skill **只出决策包**，不改代码、不跑 codemod、不写 OpenSpec/delivery 状态。  
> 单仓原地升要做到仓内 `verified`，唯一顺序以
> [`vue2-to-vue3-upgrade-impact-analysis-playbook.md`](./vue2-to-vue3-upgrade-impact-analysis-playbook.md)
> 为准。跨仓页面迁入走
> [`vue2-pages-to-vue3-host-migration-playbook.md`](./vue2-pages-to-vue3-host-migration-playbook.md)，
> 不要用本 Skill 当实施器。

---

## 1. 一句话心智模型

Agent 体检环境 → 画像项目 → 按「直接升到 Vue 3」分析影响 → 写出报告 → 有必须由你定的事才问（最多三类，一次问完）→ `analysis_status=complete`（本 Skill 终点）。

只有一种升级方式：**直接升到 Vue 3**，不经过 `@vue/compat` 过渡。路径由入口决定，不用你选：

| 你给的输入 | 路径 |
|---|---|
| 一个 Vue2 项目，原地升级 | `direct-vue3` |
| Vue2 仓 A 迁入已有的 Vue3 仓 B | `host-port-direct` |

**只有** `batch_implementation_gate=ready` **且**另有实施授权时，才可以改依赖 / 跑配方。那一步不在本 Skill 内，`implementation_readiness` 永远是 `not_assessed`。

| 轴 | 问题 | 典型取值 |
|---|---|---|
| `analysis_status` | 证据齐了吗？ | `partial` / `blocked` / `complete` |
| `decision_status` | 人拍板了吗？ | `needs_choice` / `not_needed` / `decided` |
| `batch_implementation_gate` | 整批能否去交接实施？ | `frozen` / `ready`（仅分析交接；≠实施授权） |

`ready` 额外要求：lockfile `present`；每个 High/blocker 与每个 `required_for_path=yes` 均为 `decided`（`deferred` 只允许 `complete` + `frozen`）。

---

## 2. 最短上手提示词

先决定输出目录，再抄提示词——这一步选错，Wave 2 会到空目录里找分析包。

| 你接下来要做什么 | `--output-dir` 写哪 |
|---|---|
| 之后要按原地升剧本改代码、做到仓内 `verified` | `<workspace>/openspec/changes/vue2-to-vue3-inplace-<SLUG>/evidence/vue2-to-vue3-upgrade` |
| 只要一份决策包，不接剧本 | 可以不写，默认是 `<前端 workspace>/.vue2-to-vue3-upgrade-analysis` |
| A→B 只分析 | 可以不写，默认是 `<Vue3 host B>/.vue2-to-vue3-upgrade-analysis`；A 里不写任何文件 |

它不会问你存到哪里：没指定就写默认目录，并在回复里给出绝对路径。想换地方，在提示词里写
`--output-dir`，或直接说「报告写到 <目录>」。默认目录不会自动加进 `.gitignore`，不想提交就自己
忽略或删掉，删掉不影响项目。

**单仓原地升（要接剧本，推荐）：**

```text
用 vue2-to-vue3-upgrade-impact-analysis 做 Vue2→Vue3 升级影响分析。
只出决策包，不改代码、不跑 codemod。
项目：<前端 workspace 绝对路径>
--output-dir <workspace>/openspec/changes/vue2-to-vue3-inplace-<SLUG>/evidence/vue2-to-vue3-upgrade
```

**单仓一次性分析（不接剧本）：** 同上，把 `--output-dir` 换成
`<前端 workspace>/.vue2-to-vue3-upgrade-analysis`。两个目录不要同时维护。

**手上有多个项目：** 把父目录当项目路径给它，它会先列出候选并问你分析哪一个。一次出一个项目的
决策包。

**A→B 只分析（不是页面迁入实施）：**

```text
用 vue2-to-vue3-upgrade-impact-analysis 做 A→B host-port 影响分析（只出决策包）。
source_root：<Vue2 仓 A>
implementation_target：<Vue3 host B>
forbid_source_mutation: yes
```

想把报告挂进 OpenSpec change 时，由**调用方**提供绝对路径。单仓原地升剧本默认：
`--output-dir <workspace>/openspec/changes/vue2-to-vue3-inplace-<SLUG>/evidence/vue2-to-vue3-upgrade`。
本 Skill 不认识 OpenSpec，也不创建 change。

---

## 3. 它会问你什么

只有下面三件事会问，而且要触发了才问。普通项目通常一个都没有。除第一个外，都在分析做完之后
合并成一条消息问。

| 问题 | 什么时候问 | 一般建议 |
|---|---|---|
| 分析哪个项目；A→B 时目标仓是哪个 | 候选不止一个，你又没指明 | 依赖 `vue` 2.x、离根目录最近的那个 |
| 某个依赖包怎么处理 | 查过之后仍没有可靠的 Vue 3 替代，而源码真的在用 | `replace` / `fork` / `remove` 三选一，附各自代价 |
| 能不能接受某个行为变化 | 某个具体行为确定保不住 | 逐条写清升级前后各是什么样 |

用平常的话回答就行，没有固定口令。「按建议来」表示采纳那条消息里列出的全部建议；只答了一部分，
其余的继续等你。之后新冒出来的问题会另外问。

**其余全部取默认值，不问你**，列在报告「7. 决策清单」里，来源写 `默认采用`；你拍板的写
`用户决定` 并引用原话。主要默认值：

| 项 | 默认 |
|---|---|
| 输出目录 | `--output-dir`，没给就用 `<项目>/.vue2-to-vue3-upgrade-analysis`（A→B 时是 B） |
| 包管理器 | 跟随项目现状（`packageManager`、CI、lock） |
| 浏览器范围 | 现代浏览器（Chrome 等）：沿用项目 browserslist，没有就用构建工具默认值。配置里还写着 IE 时当作遗留，不问你，报告会建议删掉 |
| Node | 当前版本满足就沿用；否则取目标范围内维护期最长的 Active LTS，并先让旧代码在新 Node 上跑通 |
| 构建工具 | Vite；大量依赖 webpack 专有能力时保留 webpack 5 |
| 路由 / 状态库 | Vue Router 4 / Vuex 4 |
| 国际化 / 测试 | vue-i18n 的 legacy 写法 / 保留现有测试工具 |
| UI 库 | 与 Vue 3 同一次切换 |

想改哪个直接说，例如「状态库改用 Pinia」。Agent 会重算受影响的部分再更新报告。完整清单见 Skill 的
`references/user-decision-catalog.md`。

几种特殊情况：

- **没有 lockfile**：照常分析，但最多到 `complete` + `frozen`。先补 lock 才能到 `ready`。
- **连不上网**：照常写报告，标为 `partial` + `frozen`，并列出哪些结论没有核实。
- **项目已经是 Vue 3**：告诉你没有可升级的内容，然后停止。你主动要求时才出残留审计。
- **同一个 git 仓里既有 Vue2 应用，又有要迁入的 Vue3 宿主**：按 A→B 处理，不是原地升。

### 直接升级的代价

- 没有过渡层替你报出残留的 Vue 2 写法。`.sync`、过滤器、`.native`、改名的组件属性都可能在构建
  全绿的情况下失效，所以报告会给每一类命中配一条交互验证。
- 从换成 Vue 3 到最后一个必需改动落地之间，应用跑不起来。这段工作要在分支上一次做完，回滚就是
  退回上一个版本。

贴剧本跑时，目标 Vue 版本用的是剧本通用头里那个**核对日期已知的固定钉**，它随时间必然落后于
registry 最新补丁；要装别的补丁，在通用头写出精确版本号。单独跑本 Skill 时不吃这个钉，按当天
registry 解析。

`Composition API` 全仓重写：另立项，本次不评估工作量。

---

## 4. 定稿之后

横幅若写 `batch_implementation_gate=ready`，只表示分析交接可以开始，不是
install / codemod / 改 `package.json` 的授权。你在分析里回答过问题，也不等于同意改代码。

- 只要决策包：到此停止。
- 单仓原地升要改代码并做到仓内 `verified`：按
  [`vue2-to-vue3-upgrade-impact-analysis-playbook.md`](./vue2-to-vue3-upgrade-impact-analysis-playbook.md)
  分波粘贴；不要同一会话从本 Skill 接到 Execute。实施会话（Wave 4）通过后还须
  新开 Wave 5 做独立功能验证，才能声称仓内 `verified`。
- 跨仓把一页迁入已有 Vue3 host：按
  [`vue2-pages-to-vue3-host-migration-playbook.md`](./vue2-pages-to-vue3-host-migration-playbook.md)。

报告里的 `recommended_next_action`（如 `run_visual_review`）是通用动作，**不会**
写出其他 Skill 名称。Skill 名只出现在上述剧本里。

定稿的 `upgrade-summary.json` 应含 `lockfile_status`、`named_recipes`、
`named_validations`，供后续实施会话在不加载本 Skill 文件夹时仍能点名配方与
验证命令（仍不在分析阶段执行）。

---

## 5. 相关路径

- Skill：`vue2-to-vue3-upgrade-impact-analysis/SKILL.md`
- 单仓原地升剧本：`docs/vue2-to-vue3-upgrade-impact-analysis-playbook.md`
- A→B 页面迁入剧本：`docs/vue2-pages-to-vue3-host-migration-playbook.md`
- 校验：

```shell
python vue2-to-vue3-upgrade-impact-analysis/scripts/validate_report.py <report.md>
python vue2-to-vue3-upgrade-impact-analysis/scripts/validate_upgrade_summary.py <upgrade-summary.json>
```
