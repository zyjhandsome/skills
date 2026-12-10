# skills

Cursor Agent Skills 集合。按用途分类如下。

## 交付流水线

四个 skill 按阶段串联（探索可选）；共享契约与脚本集中在 `delivery-frame-spec/`（四 skill 原子安装）。家族版本见 `delivery-frame-spec/references/family-contract.md`（当前 `delivery-family/1.6`）。

```
delivery-explore  →  delivery-frame-spec  →  delivery-plan-tasks  →  delivery-execute-verify
     （可选）              （默认入口）            （Standard/High）           （实现与验收）
```

| 技能 | 说明 |
|------|------|
| [delivery-explore](./delivery-explore/SKILL.md) | 交付探索：机会地图与方向选型（不实现、不立项） |
| [delivery-frame-spec](./delivery-frame-spec/SKILL.md) | 交付立项：路由 / 澄清 / Brief·Spec 闸门 |
| [delivery-plan-tasks](./delivery-plan-tasks/SKILL.md) | 交付规划：design / tasks / 实现闸门（不实现） |
| [delivery-execute-verify](./delivery-execute-verify/SKILL.md) | 交付实施与验证：按任务实现、调试、新鲜证据验收 |

归档仍交给 OpenSpec（`/opsx-archive` / `openspec-archive-change`），不在 execute 技能内完成。  
**现行自检：** `node delivery-frame-spec/tests/run_all.mjs`（`delivery-execute-verify/tests/legacy/` 仅为历史 prompt 对照，非验收）。

## 依赖升级影响分析

三个独立 skill：只分析、不实现；互不接力，也不内置挂接交付流水线。可单独调用；也可用下方提示词与 `delivery-frame-spec` 软挂载（frame 建/恢复 OpenSpec change，分析 skill 只写 `evidence/`）。报告可写入已有 change 的 `evidence/`，或用 `--output-dir`。

| 技能 | 说明 |
|------|------|
| [frontend-dependency-upgrade-impact-analysis](./frontend-dependency-upgrade-impact-analysis/SKILL.md) | 前端依赖升级影响分析：证据驱动的升级/移除/替换决策报告；A→B 迁入时可用 `migration-demand-diff` |
| [java-dependency-upgrade-impact-analysis](./java-dependency-upgrade-impact-analysis/SKILL.md) | Java/Maven/Gradle 依赖升级影响分析：处置阶梯、owner-first、确认队列决策包 |
| [vue2-to-vue3-upgrade-impact-analysis](./vue2-to-vue3-upgrade-impact-analysis/SKILL.md) | Vue 2→Vue 3 框架升级影响分析：迁移路径、子系统风险、确认队列；单仓原地升默认 `compat-big-bang`，A→B 分析默认 `host-port-direct` |

`vue2-to-vue3-upgrade-impact-analysis` 覆盖框架切仓决策（路径三维 + 子系统耦合 + Vue2 API 盘点），不是把 `vue` 当成又一个包来升。包级 from→to 仍走 frontend-dependency。A→B **实施**（改 B、视觉证据、iframe 退出）走下方 `vue2-pages-to-vue3-host-migration`，不要用本 skill 改代码。

### 与 delivery-* 联用（短提示词）

分析定稿后，仅当 `batch_implementation_gate=ready` 且你显式 go，再进入实施。  
**单仓原地升**不要同一会话从分析接到 Execute，按
[`docs/vue2-to-vue3-upgrade-impact-analysis-playbook.md`](./docs/vue2-to-vue3-upgrade-impact-analysis-playbook.md)
分波粘贴。Java 依赖挂载仍见
[`docs/java-dependency-upgrade-impact-analysis-usage.md`](./docs/java-dependency-upgrade-impact-analysis-usage.md)。

**前端依赖**

```text
/delivery-frame-spec 结合 /frontend-dependency-upgrade-impact-analysis
对以下依赖做升级影响分析（只出决策包，不改代码）。
项目：<仓库或前端 workspace>
目标：
- axios:1.6.0:1.7.9
- <开放目标包名>  # 或：移除/替换说明
```

**Java 依赖**

```text
/delivery-frame-spec 结合 /java-dependency-upgrade-impact-analysis
对以下依赖做升级影响分析（只出决策包，不改代码）。
项目：<仓库路径>
目标：
- <groupId:artifactId:from:to>
# 或写：整仓巡检，先候选再问我选批
```

**Vue2→Vue3（单仓原地升，只分析）**

```text
/vue2-to-vue3-upgrade-impact-analysis
做 Vue2→Vue3 升级影响分析（只出决策包，不改代码/不跑 codemod）。
项目：<前端 workspace>
--output-dir <前端 workspace>/.vue2-to-vue3-upgrade-analysis
# 或多仓：多仓巡检，先候选再问我选批
```

要做到仓内 `verified`（测试 + 需要时的视觉 G9，不含生产发布）：不要把 Frame /
Plan / Execute 焊进上面这一条。按
[`docs/vue2-to-vue3-upgrade-impact-analysis-playbook.md`](./docs/vue2-to-vue3-upgrade-impact-analysis-playbook.md)
分波粘贴（分析 → Frame 规格批准 → Plan go → Execute；样式残差才开视觉 Skill）。

**Vue2→Vue3（A→B 只分析）**

```text
/vue2-to-vue3-upgrade-impact-analysis
做 A→B host-port 影响分析（只出决策包）。
source_root：<Vue2 仓 A>
implementation_target：<Vue3 host B>
forbid_source_mutation: yes
# 默认路径 host-port-direct；compat 非主路径
```

配套说明：

- [`docs/frontend-dependency-upgrade-impact-analysis-usage.md`](./docs/frontend-dependency-upgrade-impact-analysis-usage.md)
- [`docs/java-dependency-upgrade-impact-analysis-usage.md`](./docs/java-dependency-upgrade-impact-analysis-usage.md)（分析-only；与 delivery-* 联用见同文件后半）
- [`docs/vue2-to-vue3-upgrade-impact-analysis-usage.md`](./docs/vue2-to-vue3-upgrade-impact-analysis-usage.md)（Vue2 分析-only）
- [`docs/vue2-to-vue3-upgrade-impact-analysis-playbook.md`](./docs/vue2-to-vue3-upgrade-impact-analysis-playbook.md)（单仓原地升到仓内 verified；每步独立会话）

## Spring Boot 4 存量升级

| 技能 | 说明 |
|------|------|
| [spring-boot-4-upgrade](./spring-boot-4-upgrade/SKILL.md) | 现有 Spring Boot 3.x 仓库升到已核实的 4.x GA：只评估或实施；批量存量仓按同一流程逐仓处理 |

详见[方案与使用示例](./docs/spring-boot-4-upgrade-plan.md)。独立可用，不强制串联依赖分析 Skill 或 delivery-*。

## Vue2 页面迁入 Vue3 Host

独立领域 skill：把 Vue2 源仓 A 的可切换用户行为（通常是一页）迁入已有 Vue3 宿主仓 B。默认 A 只读、B 壳保持 host-native、迁入内容 strict parity、视觉证据必做；只有 `assess` / `design` / `verify`，不改应用代码。不依赖、不调用 `delivery-*`；需要生命周期时按粘贴剧本组合 delivery。

| 技能 | 说明 |
|------|------|
| [vue2-pages-to-vue3-host-migration](./vue2-pages-to-vue3-host-migration/SKILL.md) | 跨仓页面迁移：页面闭包、Vuex→Pinia / Element UI→Plus 适配、iframe 退出、视觉与 runtime 证据 |

**不要**用它做「单仓把 Vue2 原地升到 Vue3」。单仓原地升的决策包走 `/vue2-to-vue3-upgrade-impact-analysis`（只分析）；改代码并验收按
[`docs/vue2-to-vue3-upgrade-impact-analysis-playbook.md`](./docs/vue2-to-vue3-upgrade-impact-analysis-playbook.md)。

A→B 不要混用职责：host-port **决策包**可用 vue 分析 skill；**页面迁入、iframe 退出**用本 skill。升级后「功能可用但搜索/表格/表单样式仍乱」走 `/frontend-ui-stack-visual-parity`（默认只定界，明确 go 后再改 CSS/配置）。

```text
/vue2-pages-to-vue3-host-migration
依次执行 assess 和 design（本阶段不改应用代码）。
源仓 A：<Vue2 仓库>
宿主仓 B：<已有 Vue3 仓库>
migration_unit：
- source_entry：<A 的页面/入口文件>
- host entry：<B 的 route 或 HTML 入口>
# 缺具体入口就停，不要编占位
A 只读；B 壳 host-native；内容区 strict parity；visual=required
```

### 与 delivery-* 联用

不要在同一会话里把 Frame 和 migrate 焊在一起。按
[`docs/vue2-pages-to-vue3-host-migration-playbook.md`](./docs/vue2-pages-to-vue3-host-migration-playbook.md)
分波粘贴：先建 change（无规格闸门），再 assess / design，然后 Frame 规格批准、
Plan go、Execute，最后 migrate `verify`。

集成路线下，代码修改由 `delivery-execute-verify` 唯一拥有；migrate skill 只跑 `verify` 刷新领域证据。

配套说明：

- [`docs/vue2-pages-to-vue3-host-migration-playbook.md`](./docs/vue2-pages-to-vue3-host-migration-playbook.md)（A→B 用户粘贴剧本；每步独立会话）
- [`docs/vue2-pages-to-vue3-host-migration-usage.md`](./docs/vue2-pages-to-vue3-host-migration-usage.md)（解耦原则与交接字段；顺序以剧本为准）

## AngularJS 混合页迁入 Vue3 Host

独立领域 skill：把 AngularJS 1.x / jQuery / JSP / Thymeleaf 混合页（或可切换用户行为）迁入已有 Vue3 宿主仓 B。默认 A 只读、B 壳 host-native、对照矩阵必做；只有 `assess` / `design` / `verify`（确认无 host 时才用 `greenfield`），不改应用代码。不依赖、不调用 `delivery-*`；需要生命周期时按粘贴剧本组合 delivery。

| 技能 | 说明 |
|------|------|
| [angularjs-to-vue3-host-migration](./angularjs-to-vue3-host-migration/SKILL.md) | 跨仓混合页迁移：页面闭包、控件矩阵、落地策略/切换处置、iframe 边界、视觉与 runtime 证据 |

**不要**用它做「没有旧页对等目标的常规 Vue3 功能」，也不要用 hosted 路径把已有 host B 推倒重建成绿场壳。Vue2 页面迁入走 `/vue2-pages-to-vue3-host-migration`；单仓 Vue2 原地升走 `/vue2-to-vue3-upgrade-impact-analysis`。

A→B 不要混用职责：本 skill 只出领域证据与页级设计；改 B 应用代码只在 `delivery-execute-verify`。双 URL 黑盒验收走 `/frontend-parity-check`（一侧是宿主 iframe 时必须声明 `compareSurface`）；仓内 CSS 根因走 `/frontend-ui-stack-visual-parity`。

```text
/angularjs-to-vue3-host-migration
mode: assess（本阶段不改应用代码）
源仓 A：<AngularJS/jQuery/JSP 仓库>
宿主仓 B：<已有 Vue3 仓库>
# 选定单元后再跑 design：
# migration_unit：<A 的页面/URL/菜单项/用户行为>
# 宿主已有入口时填 host entry；新落地不填，由 design 给出
A 只读；B 壳 host-native；内容区 strict parity
```

### 与 delivery-* 联用

不要在同一会话里把 Frame 和 migrate 焊在一起。按
[`docs/angularjs-to-vue3-host-migration-playbook.md`](./docs/angularjs-to-vue3-host-migration-playbook.md)
分波粘贴：先建 change（无规格闸门），再 assess / design，然后 Frame 规格批准、
Plan go、Execute，最后 migrate `verify`。已有壳页对等修复走 repair 快车道
（Frame + Plan 同会话，规格与实施两道闸门仍分开问）。

集成路线下，代码修改由 `delivery-execute-verify` 唯一拥有；migrate skill 只跑 `verify` 刷新领域证据。

配套说明：

- [`docs/angularjs-to-vue3-host-migration-playbook.md`](./docs/angularjs-to-vue3-host-migration-playbook.md)（A→B 用户粘贴剧本；每步独立会话）
- [`docs/angularjs-to-vue3-host-migration-usage.md`](./docs/angularjs-to-vue3-host-migration-usage.md)（解耦原则与交接字段；顺序以剧本为准）
- [`docs/angularjs-host-migration-hiapm-appendix.md`](./docs/angularjs-host-migration-hiapm-appendix.md)（hiapm → apmweb3 项目专有误判钉子）

## 前端 parity 验收

两个独立 skill，输入不同，不要混用。

| 技能 | 说明 |
|------|------|
| [frontend-parity-check](./frontend-parity-check/SKILL.md) | 两个可访问 URL 的黑盒比对（功能 + 样式六层；支持宿主 iframe 比较面）；只读、不改业务代码 |
| [frontend-ui-stack-visual-parity](./frontend-ui-stack-visual-parity/SKILL.md) | 仓内 CSS 根因定界（Tailwind Preflight×Element 等）；go 后最小 CSS/配置修复 |

**有两个能打开的 URL，要验收「新页是否与旧页一致」**

```text
/frontend-parity-check
baseline：<升级前 URL>
candidate：<升级后 URL>
# 登录态 / 是否同一套数据 / 是否允许改版：没给就先问齐
# 一侧是宿主壳内 iframe 时声明 compareSurface（frame/root + URL pattern）
# 默认 auto-interactive：短探测；未就绪开专用窗口，用户登录后回复「已登录」
# 只有明确要复用已打开的浏览器时，才用 scripts/export-storage-state.mjs
# 只截图不点 journey，不能宣称功能一致
```

**只有仓库代码，功能可用但样式乱**

独立 skill：针对「功能基本可用、搜索/表格/表单样式仍乱」做定界；也用于 A→B 迁入后与源仓 A 的样式对齐。**默认不改代码**，仅在用户对当前定界包明确 go 后允许改 CSS/配置（不装包、不升依赖、不重开 Vue2→3 路径选择；跨仓时只改 candidate/host）。

```text
/frontend-ui-stack-visual-parity
项目：<前端 workspace>
# 可选：最差的 1～2 个列表页路由或文件
# 跨仓：baseline=源仓 A，candidate=Vue3 host B
# Phase A 只定界；回复「开始修复」等明确 go 后再改 CSS/配置
```

## 内容整理与发布

| 技能 | 说明 |
|------|------|
| [content-structuring](./content-structuring/SKILL.md) | 内容结构化整理（源材料→中文深度整理稿；v5.53.2） |
| [ai-agent-update-brief](./ai-agent-update-brief/SKILL.md) | AI 编码 Agent / IDE / CLI 工具更新简报生成 |
| [github-repo-usage-article](./github-repo-usage-article/SKILL.md) | GitHub 仓库「使用示例」深度文章（房屋风格） |
| [md2html-lecture](./md2html-lecture/SKILL.md) | 将 content-structuring 的整理稿转换成单文件 HTML 阅读页 |
| [md2wechat](./md2wechat/SKILL.md) | 整理文档 MD → 微信公众号内联 HTML + 2.35:1 封面；含 build/validate 脚本 |

### md2html-lecture：把整理稿渲染成网页

`md2html-lecture` **基于 [content-structuring](./content-structuring/SKILL.md) 的成稿**做确定性转换（对谈三层或争辩型访谈），生成自包含的单文件 HTML 讲义：护眼 / 阅读 / 深色主题、字号与「Aa」排版、目录、层级标签、可折叠实录、人物背景和来源面板，以及可选的 Mermaid 图示。适用请求里常出现「讲义」「整理稿转 HTML」「护眼阅读页」。不是通用 Markdown→HTML（公众号粘贴走 [md2wechat](./md2wechat/SKILL.md)）。

用法：

```bash
python md2html-lecture/scripts/build_html.py "path/to/<整理文档>.md"
```

已有讲义要升级时使用升级脚本。目标页若已有人工图示，上面的转换命令会拒绝覆盖并返回退出码 2：

```bash
python md2html-lecture/scripts/batch_upgrade_dir.py "path/to/目录" --glob "<name>.html"
```

结构转换由脚本完成；Mermaid 图示不在源 Markdown 中，转换后按小节补在核心洞察之后（详见 `md2html-lecture/SKILL.md`）。

### md2wechat：整理文档 → 公众号粘贴稿 + 封面

`md2wechat` 把 content-structuring 产出的 `*_整理文档.md` 转成**可粘贴进微信公众号**的内联样式 HTML，并生成 **2.35:1** 封面 PNG。默认 `editorial`：沿用源稿 H1 / 读者向 H2，节内压平三层、改成可播报叙述。用户明确要求「完整保留 / 只排版」时才走 `full`。

用法（在 `md2wechat/` 下，或把 `scripts/` 换成 `md2wechat/scripts/`）：

```bash
python scripts/scan_wechat_policy.py "path/to/<整理文档>.md"
python scripts/build_wechat_html.py "path/to/<成稿或整理文档>.md" --mode editorial --out "<stem>_公众号文章.html"
python scripts/make_cover_235.py "cover-src.png" --out /tmp/cover-crop.png
python scripts/overlay_cover_text.py /tmp/cover-crop.png --title "<H1>" --people "<人物>" --out "<stem>_公众号封面.png"
python scripts/validate_wechat_bundle.py "<stem>_公众号文章.html" --cover "<stem>_公众号封面.png" --source "path/to/<整理文档>.md" --audit /tmp/公众号内容审计.md
```

详见 `md2wechat/SKILL.md`。

## 讲解与沟通

| 技能 | 说明 |
|------|------|
| [eli5](./eli5/SKILL.md) | 按听众校准讲解（年龄 / 年级 / 岗位 / 家人）：词汇、类比、语气、深度；来源 [DreambigOu/ELI5](https://github.com/DreambigOu/ELI5) |
| [show-me](./show-me/SKILL.md) | 先渲染再开口：计划、对比、布局、选项写成自包含 HTML 并在浏览器前置打开；来源 [charlie947/show-me](https://github.com/charlie947/show-me) |

触发示例：`ELI5 what a database index is`、`Explain this to my manager`、`Break this down for a 5th grader`。未指定听众时默认 Age 5。  
`show-me` 触发示例：`show me`、`let me see it`、`give me options`、对比/选型时不要用文字描述视觉方案。

## 目录结构

```
delivery-explore/
├── SKILL.md
└── references/
    └── explore-output-template.md

delivery-frame-spec/                    # 家族枢纽（共享 references + scripts + tests）
├── SKILL.md
├── references/
│   ├── family-contract.md              # 版本 / 硬软前提 / 链式接力
│   ├── handoff-contract.md
│   ├── handoff-template.md             # 四阶段共用
│   ├── batch-clarification.md
│   ├── method-discipline-inline.md     # Superpowers 软依赖回退
│   ├── openspec-adapter.md
│   ├── routing-and-gates.md
│   ├── brief-template.md
│   ├── spec-template.md
│   ├── explore-handoff-consume.md
│   └── …
├── scripts/
│   ├── validate_handoff.mjs
│   ├── delivery_scaffold.mjs
│   └── hash_change_artifacts.mjs
└── tests/
    ├── run_all.mjs                     # 一键自检入口
    └── fixtures/

delivery-plan-tasks/
├── SKILL.md
└── references/
    ├── plan-template.md
    ├── readiness-review.md
    └── tasks-template.md

delivery-execute-verify/
├── SKILL.md
├── references/
│   ├── artifact-gate-checks.md
│   ├── implementation-loop.md
│   ├── subagent-orchestration.md
│   └── verification-template.md
├── scripts/
│   └── validate_delivery_change.mjs
└── tests/
    ├── test_template_anchor_consistency.mjs
    └── legacy/                         # 非现行验收

frontend-dependency-upgrade-impact-analysis/
├── SKILL.md              # 技能加载器（边界、工作流、报告闸门）
├── agents/
│   └── openai.yaml
├── fixtures/             # 合成前端 fixture（测试用）
├── references/           # 证据 schema、风险模型、迁入差分、报告契约等
├── scripts/              # 报告生成、Node 兼容探测、migration-demand-diff
└── tests/

java-dependency-upgrade-impact-analysis/
├── SKILL.md              # 技能加载器（边界、环境前置、工作流、报告闸门）
├── agents/
│   └── openai.yaml
├── fixtures/             # 决策包样例（partial / complete）
├── references/           # 处置阶梯、owner、拆批、确认队列、报告契约等
├── scripts/              # validate_report.py 结构校验
├── templates/            # 决策包 / 决策记录中文模板
└── tests/

vue2-to-vue3-upgrade-impact-analysis/
├── SKILL.md              # 技能加载器（原地升 / host-port、工作流、报告闸门）
├── agents/
│   └── openai.yaml
├── fixtures/             # 决策包样例（partial / complete / host-port）
├── references/           # 迁移路径、子系统清单、确认闸门、报告契约等
├── scripts/              # preflight / profile_inventory / validate_report
├── templates/            # 决策包 / 决策记录中文模板
└── tests/

spring-boot-4-upgrade/
├── SKILL.md              # 技能加载器（3.x→4.x 分阶段路线、状态闸门、批量推进）
├── agents/
│   └── openai.yaml
├── assets/               # 迁移报告、证据契约与批量清单模板
├── references/           # 盘点评估、OpenRewrite、兼容性、安全与验收契约
├── scripts/              # check_contract.py 证据契约校验
└── tests/

vue2-pages-to-vue3-host-migration/
├── SKILL.md              # 技能加载器（模式、闭包、授权、视觉/runtime 闸门）
├── agents/
│   └── openai.yaml
├── references/           # 页面闭包、Vue 变换、host 切片、视觉/runtime、领域包
├── scripts/              # validate_domain_packet / visual / runtime
└── tests/

angularjs-to-vue3-host-migration/
├── SKILL.md              # 技能加载器（assess/design/verify、hosted 闸门）
├── agents/
│   └── openai.yaml
├── references/           # hosted method、绿场映射、jQuery/变量链
├── scripts/              # generate_migration_plan（unit decisions / comparison surface）
└── tests/

frontend-ui-stack-visual-parity/
├── SKILL.md              # 技能加载器（Phase A 定界 / Phase B CSS 闸门）
├── agents/
│   └── openai.yaml
├── fixtures/             # 报告与 summary 样例（含 cross-repo）
├── references/           # 配置盘点、诊断流程、捕获契约、验证清单
├── scripts/              # validate_visual_report / validate_visual_summary
├── templates/
└── tests/

frontend-parity-check/
├── SKILL.md              # 技能加载器（双 URL、六层判定、Playwright 授权）
├── agents/
│   └── openai.yaml
├── references/           # 提问模板、配置字段、判定阶梯、安装与登录
├── scripts/              # preflight / prepare-auth / capture / compare / export-storage-state + 内置自检
└── templates/            # parity-config.json、parity-config-hosted-iframe.json

content-structuring/
├── SKILL.md              # 加载器（v5.53.2）
├── agents/
│   └── openai.yaml
├── fixtures/             # 迷你金样（闸门回归）
├── references/           # spec / editorial-standards / language-and-gates / templates / interview-structures / over-translation-guard / lexicon
└── scripts/
    ├── selfcheck.py          # 一键机检闭环（4c–4f / 判断行 / 括注）
    ├── normalize_spacing.py  # 4d
    ├── check_4c.py           # 4c 裸词辅助
    └── tests/

ai-agent-update-brief/
├── SKILL.md
├── agents/
│   └── openai.yaml
├── references/
│   ├── sources.md             # 官方来源索引（失效须同轮回填）
│   ├── html-theme.md          # 亮/暗主题 token 与脚本契约
│   └── report-skeleton.html   # 可复制的 HTML 骨架
└── scripts/
    ├── verify-brief.mjs       # 内容硬闸（章节 / 工具 / 日期 / 残片）
    ├── verify-theme.mjs       # 可选：双主题截图
    └── tests/test_verify_brief.mjs

github-repo-usage-article/
├── SKILL.md              # 技能加载器（工作流、六件套、机械闸门、复审模式）
├── agents/
│   └── openai.yaml
├── TEMPLATE.md           # 带注释的文章骨架模板
├── EXAMPLE.md            # 黄金范例（现行规则成稿，Codebase Memory MCP）
└── scripts/
    ├── validate.py       # 成稿机械校验（必须跑）
    ├── fix-wikilink-anchors.py
    ├── tests/test_validate.py
    └── legacy/fix-beginner-sections.py  # 仅存量「新手专区」修稿

md2wechat/
├── SKILL.md
├── agents/
│   └── openai.yaml
├── examples.md
├── references/
│   ├── wechat-operation-policy.md
│   ├── content-integrity.md
│   ├── editorial-and-audio.md
│   └── wechat-constraints.md
└── scripts/
    ├── build_wechat_html.py
    ├── make_cover_235.py
    ├── overlay_cover_text.py
    ├── validate_wechat_bundle.py
    └── tests/

md2html-lecture/
├── SKILL.md              # 技能加载器（工作流、边界、验收）
├── agents/
│   └── openai.yaml
├── references/           # 结构映射、升级与告警、验收、模板设计决策
├── assets/
│   └── template.html     # 单文件 HTML 模板（护眼/阅读/深色、CSS/JS + 占位符）
└── scripts/
    ├── build_html.py     # 确定性转换；带人工图示的已有讲义拒绝覆盖
    ├── batch_upgrade_dir.py
    └── tests/

eli5/
├── SKILL.md              # 听众校准讲解（上游 DreambigOu/ELI5）
└── LICENSE               # MIT

show-me/
├── SKILL.md              # 先渲染再开口（上游 charlie947/show-me）
└── LICENSE               # MIT
```

安装：将需要的技能目录复制到项目的 `.cursor/skills/` 或 `~/.cursor/skills/` 即可。

技能设计、工程化与三阶评测规约见 [`docs/skill-authoring-and-evaluation-spec.md`](./docs/skill-authoring-and-evaluation-spec.md)。  
Frontmatter 与剧本契约自检：`node docs/tests/run_all.mjs`（单独校验技能元数据：`node docs/tests/test_skills_frontmatter.mjs`）。
