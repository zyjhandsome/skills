---
name: md2wechat
description: >-
  Turn 整理文档 Markdown into a WeChat Official Account article: paste-ready
  inline HTML and a 2.35:1 cover. Default editorial keeps the source H1,
  reader-facing H2s, and each section's claims; WeChat work is inside the
  section (flatten 三层, drop metadata noise, make it listenable). Use when
  整理文档 / lecture notes / interviews need 微信公众号排版 or 播报优化, or when a
  prior 公众号 was deleted for 运营规范. Editorial may use short paragraphs;
  it must still keep each section's distinct turns — metaphor stacks, the
  question and its answer, who changed a verb, and which speaker owns a
  number. Do not treat the old length band as a cap. Do not rewrite titles
  unless the user asks 改写标题 or policy requires it. Do not route
  from-scratch writing here.
---

# md2wechat

把整理文档变成真正适合公众号发布的内容，而不只是把 Markdown 换成带样式的 HTML。

公众号同时是阅读媒介和收听媒介。默认两件事一起做：**标题、小节标题和各节判断跟整理文档走**；节内按公众号做扫读、连续播报、合规和粘贴稳定性。用户明确要求“完整版/完整保留/只排版”时，连三层标签也保留。用户明确要求“改写标题”时，才另写 H1/H2。

## Source fidelity（默认，未要求改写标题时）

- 成稿 H1 = 源稿 `#` 第一行，封面叠字用同一句。这一句是源文件名去掉开头 `YYYYMMDD ` 和末尾 `_整理文档.md` 之后的内容标题。文件名保留发布日前缀。标题过长由叠字脚本缩小字号，不要另写短标题，也不要把 `YYYYMMDD` 抄进标题。
- 每个读者向 H2 原样出现，不得改成更冲的金句，也不得把两节合成一个新标题。篇末「关键语录与交锋时刻」不进公众号（金句留在各节正文里）。
- 各节的核心结论、必要机制/例子、会改变力度的限定仍在该节标题下；压缩的是三层重复和过程噪音，不是另写一篇。
- **分段可以，内容要完整。** 同一句在洞察、解析、实录里各说一遍，合成一段叙述。实录里另起的比喻、追问和回答、改口、数字归属，都还要留在这一节。字数表不是上限。深度解析和实录对「谁说的」不一致时，以实录为准。
- 文件名仍跟源文件走，保留源稿的发布日前缀，只加 `_公众号文章` / `_公众号封面`。页脚「原文：」用元数据原标题，不是 H1。下一行「发布：」用元数据「发布时间」里已经认定的 `YYYY-MM-DD`；这一格没有合法日期就省略这一行。标题里不再写一遍日期。

## Choose the mode

| User intent | Mode | Result |
|---|---|---|
| “生成/改写成公众号文章”“更易读/易听” | `editorial`（默认） | 先写公众号成稿 Markdown，再生成 HTML；**沿用源稿 H1 与读者向 H2**，节内去掉三层标签、改成可播报叙述。分段可以；实录里的比喻串、追问和归属仍在 |
| “改写标题”“重写小节标题”“不要跟原文标题走” | `editorial` + 改写标题 | 只有用户明确要求时，才另写 H1/H2 |
| “公众号完整版”“完整保留”“只排版” | `full` | 连“核心洞察/深度解析/对谈实录”三层也保留；只删除元数据噪音；运营规范阻断的主张不能靠 full 重印，删不掉就停 |

不要用 `full` 冒充“成稿”，也不要在用户要求完整保留时擅自压缩。默认也不要为了「更好听」另起一套章节标题。

## Read as needed

- 两种模式都必须先读 [references/wechat-operation-policy.md](references/wechat-operation-policy.md)，对源稿做《微信公众平台运营规范》门禁；不可发布就停，不要出 HTML。
- 两种模式都必须读 [references/content-integrity.md](references/content-integrity.md)，先完成内容覆盖审计，再交付。
- 做 `editorial` 时，必须读 [references/editorial-and-audio.md](references/editorial-and-audio.md)。
- 处理微信 HTML、表格或粘贴问题时，读 [references/wechat-constraints.md](references/wechat-constraints.md)。
- 查看命名和封面提示词时，读 [examples.md](examples.md)。
- 修订已发布的公众号稿（成稿已删）时，读下文「修订已发布稿」，用 `scripts/extract_draft_from_html.py` 把成稿从 HTML 还原，不要徒手从 HTML 抄。
- 改脚本后跑 `python -m unittest discover -s scripts/tests -v`，以及 `python scripts/build_wechat_html.py --self-test`。封面测试需要 Pillow 和一套中文字体（见第 4 步）；`scripts/tests/test_upstream_contract.py` 会直接读取同级 `content-structuring/fixtures/`，缺少该技能时自动跳过。所有脚本输出 UTF-8，Windows 终端乱码时先 `chcp 65001`。

## Outputs

与源文件同目录，两种模式都只交付这两个文件。文件名与原文文件名一致，只加后缀：

```text
{原文文件名去扩展名}_公众号文章.html
{原文文件名去扩展名}_公众号封面.png
```

例如 `20261116 The Pragmatic Engineer：代码变便宜之后的软件工程，Satya Nadella_整理文档.md` 对应同茎的 `_公众号文章.html` 与 `_公众号封面.png`。文件名保留这个日期；标题和封面叠字用去掉日期后的内容标题。

从临时成稿生成 HTML 时，必须 `--out` 到上述原文文件名，不能用成稿或 H1 另起名。

不要留下 `*_公众号成稿.md`、`*_公众号内容审计.md`、`*_公众号完整版.html`、`*_公众号封面_2.35x1.png`。成稿和覆盖审计只作内部工作：可写在临时目录，校验通过后删除。只删本次写入的临时文件，不得删除目录里其他篇目已有的公众号文件。

封面图上的标题必须与 HTML 的 H1 相同，也就是源文件名去掉发布日前缀后的内容标题（可按已有冒号折成两行，不得另写金句，不得把日期写进画面）。文字只由 `overlay_cover_text.py` 叠上去，水平垂直居中：标题在上、细分隔线、人物在下。不要白色底牌、色块或胶囊；**禁止让 GenerateImage 把汉字、字母、数字、箭头或标题画进画面**。封面**文件名**跟原文茎走，保留发布日，只多 `_公众号封面`。

## Workflow

### 1. Resolve and diagnose

以 `*_整理文档.md` 为内容源；只有 HTML 时，先寻找同名 Markdown，找不到再谨慎提取正文并披露这一降级。同名 HTML 也可用于提取用户明确要求保留的图。先判断受众、原稿信息密度、可验证边界和最值得承诺的一条主线。用户没有指定读者时，从标题、栏目和原稿语气合理推断，不必停下来提问。

先做运营规范门禁，再做覆盖审计。政策先于覆盖：`full` 不能用来重印被阻断的主张。

```bash
python scripts/scan_wechat_policy.py "<整理文档.md>"
```

退出码 1：按 [wechat-operation-policy.md](references/wechat-operation-policy.md) 判 `可发布 / 改写后可发布 / 不可发布`。闭门会外泄全文、未证实融资新闻、落马官员关系 → **不可发布，停交付**。改写不能把泄稿合法化；归因到「知情人士」也不能把传闻当新闻。只有公开可核实的主线，才继续往下写。

写作前列出源稿每个正文 H2 的核心结论、关键证据、限定/反方和行动含义，并完成覆盖判断。editorial 矩阵用 `保留 / 删减 / 删除`：节内把三层合成叙述仍标 `保留`，不要写成 `合并`（校验器报 `EDITORIAL CANNOT 合并 ACROSS H2`）。默认每个读者向 H2 标 `保留`，成稿位置写源稿原标题。因运营规范删去的章节标 `删除`，理由写「运营规范」。审计表不要写成交付文件。

### 2. Edit the content

`editorial`：先在临时目录写公众号成稿 Markdown，再生成 HTML。先抄源稿 H1 和读者向 H2（不含「关键语录与交锋时刻」），再写节内正文。公众号适配发生在**节内**：去掉「核心洞察/深度解析/对谈实录」标签，把对话改成叙述，表格改成口语化结论，删掉目录、术语表、自检、关键语录汇编、编者注和抓取流水。叙述可以短段。一段大约 150 字、后面还有下一个论证动作，就拆开；校验器在单段超过 200 字时 WARN，不阻断。150 和 200 都不是删实录的上限。不要为了压到旧的字数带而删掉实录里的独立回合。什么留下、什么才是重复，按 [editorial-and-audio.md](references/editorial-and-audio.md) 的「What survives compression」。整理文档里已经加粗或写进核心洞察、术语表的判断，用 `==这句话==` 做成浅底荧光笔，每节一两处即可。不要把一节的洞察句提升为新 H2。链接、来源和复杂数字不要打断正文播报。正文主动提出的问题必须在本节或后文明确回答。只有用户明确要求「改写标题」，或源稿 H1 本身触碰运营规范 4.11 时，才另写 H1/H2，并给校验器加 `--allow-heading-rewrite`。

手机上长时间读，还要守这几条，不能靠删实录来换：人名在换人时写出，同一个人接着说就不要每段再用全名起句；大约 40 字以内的短问句跟回答写在同一段，问和答都留着。术语第一次写「中文（English）」，后面只用较短的那一个。核心导读先给一个能看见的场面，再堆缩写。读者向 H2 达到 12 节时，生成脚本会用源稿该节核心洞察的第一句，在标题下加一行灰色本节句（`#4A4A45`）；正文开头已经是这句就不再重复。成稿若写了 `> **本节**：...`，以成稿为准，不要另写一句新判断。短文不加本节句。

`full`：保留原稿主体和三层结构；删除目录、术语表、自检、关键语录汇编、抓取流水、编辑注及冗长免责声明。输出文件名仍是 `{原文文件名}_公众号文章.html`。

共同要求：归属写在正文动词里，按 [content-integrity.md](references/content-integrity.md) 的 Attribution 规则执行（点名的人保留姓名、两个数字两个归属、让步句跟着结论走、简介问题不是嘉宾结论、未核实不升级成事实）。来源与说明写「原文：{原标题}」，下一行写「发布：{YYYY-MM-DD}」（合集多个日期用顿号）。不要视频链接、把日期括在标题后面，或编辑说明。日期只取「发布时间」开头已经认定的日期，括号里的现场日、抓取日、另一口径留在整理文档；这一格没有合法日期就不要写「发布」行。原标题含 `|` 时整理文档里写的是 `\|`，脚本会还原，不要改成全角「｜」或删掉后半截。标题和正文不要用外泄、全文、突然、震惊、心虚、爆料做传播点。

### 3. Build paste-ready HTML

使用绝对路径，避免依赖当前目录：

```bash
python scripts/build_wechat_html.py "<临时成稿.md>" --mode editorial --out "<原文文件名>_公众号文章.html" --source "<整理文档.md>"
python scripts/build_wechat_html.py "<整理文档.md>" --mode full
```

从临时成稿构建时必须带 `--source <整理文档.md>`：脚本把源稿文件名和哈希写进 HTML 注释，校验器据此发现「整理文档后来改过、公众号稿没跟上」。整理文档每次修订后，都要重写成稿并重新生成，不能只重新校验。

脚本会自动在每个读者向 H2 上方加一行「第 N 节」（核心导读不编号，不改 H2 原文），这一行上方留 48px。正文段后距是 20px，行高仍是 28px。荧光笔底色是 `#F0D5C4`；论点卡和表头仍用浅色 `#FBEEE6`。读者向 H2 达到 12 节时，脚本从 `--source` 的核心洞察取第一句，放到标题下面做成灰色本节句。预览页顶部有「按手机宽度预览」按钮，只在复制区域之外。

脚本会把自身目录加入 `sys.path`。当前 `python` 缺 Pillow 时，改用已安装 Pillow 的解释器跑封面和校验，不要跳过。

默认输出 `{原文文件名}_公众号文章.html`，与源文件同目录。从临时成稿构建时必须 `--out` 到该路径。

复制区域 `#wechat-article` 内必须全是内联样式，不依赖 class、外链 CSS、JavaScript 或 Mermaid。行高用大于该元素字号的 `px`，不要无单位倍数。每个块写明 `text-align:left` 或 `center`（只有标题、副标题与图片图注居中）。`p` / `h1`–`h3` / `td` 的文字包在一个 `<span>` 里，避免浏览器复制出 `text-align:start`，也避免加粗和荧光笔被行高检测当成叠字。正文表格在 `editorial` 中改写为句子；`full` 中 ≤4 列转内联表，≥5 列转卡片。独立行 `![alt](https://...)` 与紧邻 `*图注*` 会编译为带 `referrerpolicy="no-referrer"` 的内联样式 `<img>` 卡片与剥离外部 URL 后的纯文本图注（正文仍须用「如图 N 所示，…」写清结论以保证听书可懂）。`editorial` 模式会自动剥离 `<video>`、` ```mermaid ` 与 `**全名**（14:20）：「…」` 类时间码角注，保持听书纯净；`full` 模式会追踪代码围栏，将 `<video>` 与 ` ```mermaid ` 优雅降级为纯文本说明卡而非泄漏源码（仅用户明确要求保留流程图画面时，才渲染为 PNG 以普通图片插入；不得保留 Mermaid 源码）。

### 4. Make the cover

首图目标 2.35:1，默认 1175×500。画面应有单一隐喻，**主体只放在左右两侧最外 15% 的窄条里**，小而贴边（被边框裁掉一部分也可以），**中间 70% 的宽度完全空着**，留给叠字。只写「正中留空」不够：图像模型会把物体往中间漂，裁成 2.35:1 后两行标题加人物行要占到一半以上的宽度，标题会压在画面上。裁好后先看中间 70% 是否干净，有东西就重新生成，再叠字。

文字与画面必须分两步，不要写进生成提示词：

1. GenerateImage 只画场景。提示词须写明：无文字、无汉字、无字母、无数字、无箭头、无 UI、无水印；中间 70% 的宽度完全空着，主体只放在左右最外 15%。不要写成「正中约一半」。
2. `make_cover_235.py` 裁成 1175×500。
3. `overlay_cover_text.py` 叠字。脚本会选用宋体标题（华文中宋等）、字距、陶土色标题 `#A85533`、浅陶土人物行 `#B09480`、中间细分隔线；长标题按冒号折行并自动缩小字号。不要手写另一套颜色或微软雅黑纯黑硬叠。

```bash
python scripts/make_cover_235.py "<generated.png>" --out "<临时>/cover-crop.png"
python scripts/overlay_cover_text.py "<临时>/cover-crop.png" --title "<H1>" --people "<人物>" --out "<原文文件名>_公众号封面.png"
```

叠字脚本把标题写入 PNG tEXt，校验器拿它和文章 H1 对。已经叠过字的文件会拒绝第二次写入；改标题时从无字裁切图重跑。

裁切、叠字和封面校验需要 Pillow。先确认当前 Python 能执行 `from PIL import Image`；缺失时使用已有的工作区 Python 运行时或在当前环境安装 Pillow，不得跳过封面校验。

叠字还需要一套系统中文字体：标题优先宋体（Windows 华文中宋 / 宋体，macOS 宋体-简，Linux Noto Serif CJK / 思源宋体），人物行优先黑体（鸿蒙 / 等线 / 微软雅黑，PingFang，Noto Sans CJK / 文泉驿）。宋体缺失时脚本会降级到黑体并在 stderr 打 `WARN`，可以继续交付；两类都没有时才退出，按提示装字体（Debian/Ubuntu `apt install fonts-noto-cjk`）或设置环境变量 `PILLOW_CJK_FONT=<字体文件路径>`。不要为了跳过字体去改脚本——Pillow 自带字体没有汉字。

### 5. Validate before delivery

```bash
python scripts/validate_wechat_bundle.py "<原文文件名>_公众号文章.html" --cover "<原文文件名>_公众号封面.png" --source "<整理文档.md>" --audit "<临时目录>/公众号内容审计.md"
# 仅当用户明确要求改写标题时加： --allow-heading-rewrite
# 仅当走完下文「误报流程」、正文仍保留触发词时加： --policy-ack <code>:<理由≥8字>
```

必须修到退出码为 0。缺 `--source` / `--audit` 会失败（调试结构可用 `--html-only`，不能当交付）。

校验器判失败的项：HTML 结构与内联样式；来源页脚含原文，发布日若出现则只能是 ISO 日期且与源稿「发布时间」已认定的日期一致，原标题没被 `\|` 截断（`TRUNCATED 原文`）；封面比例、封面 tEXt 标题 = 文章 H1、封面/HTML 与原文文件名同茎；源稿 H1 / 读者向 H2 原样保留；源稿指纹缺失或与当前整理文档不一致（`STALE`）；漏进正文的转写过程笔记（ASR、字幕作…、听成、没有核对、没有姓、口播里）；正文仍带源稿的 stop 信号；审计文件不符合字面要求。`WARN`（段落超过 200 字、同一节多于一句句末免责声明）不阻断交付，但每条都要改或能说出保留理由。

审计文件按 [content-integrity.md](references/content-integrity.md) 的骨架原样填写；校验器逐字读它：七个关键词（标题承诺、显式问题、事实与观点、来源披露、重要删除、运营规范、发布结论）必须都出现；`- 模式：editorial|full` 要与 HTML 实际模式一致；覆盖矩阵第一列必须逐字等于源稿读者向 H2、每个恰好一行、不得多出；处理只能是 `保留 / 删减 / 删除`，外加会被 editorial 拒绝的 `合并`（节内去掉三层仍标 `保留`；full 的 `删减 / 删除` 理由里必须含「运营规范」）；editorial 且源稿含「对谈人物」或「演讲」时，审计里必须出现「非逐字稿」四个字。

**运营规范误报流程**（源稿扫描 stop，但人工判定是误报，例如公开演讲里讲者回忆一次闭门会）：① 审计「扫描」行照抄风险码，「处理」行写明为何是误报；② 「发布结论」写 `改写后可发布`——源稿仍带 stop 信号时校验器不接受 `可发布`；③ 优先改写正文去掉触发词；确需保留原词时，校验加 `--policy-ack <code>:<理由>`，code 取扫描器给出的风险码（`leak_closed_door` / `unverified_finance` / `political_public_event`），理由至少 8 字。`--policy-ack` 只放行正文残留，不改变源稿判定，也不能用来把真正的泄稿、未核实融资变成可发布；真正触碰条款的，按 [wechat-operation-policy.md](references/wechat-operation-policy.md) 停交付。

机器之外还要人工检查：只听音频是否能理解指代和转折；只扫标题、每节首段和金句是否能复述主线；标题是否兑现；显式问题是否逐一回答；每个重要判断是否能区分“事实、讲者观点、编辑推论”。再抽两节对照实录：比喻有没有只剩一句泛称，追问有没有被跳过，改口和数字有没有安到另一个人身上。发布结论是「不可发布」时不要修校验器去出 HTML。交付前删除临时成稿和审计文件。

### 5b. 修订已发布稿 / 整理文档改名

成稿是临时文件，交付后已删。要改一篇已发布的公众号稿（补回漏掉的归属、改一句措辞），先把成稿还原出来，再走正常的改稿 → 构建 → 校验：

```bash
python scripts/extract_draft_from_html.py "<原文文件名>_公众号文章.html" --out "<临时>/成稿.md" --source "<整理文档.md>"
# 在 <临时>/成稿.md 上改
python scripts/build_wechat_html.py "<临时>/成稿.md" --mode editorial --out "<原文文件名>_公众号文章.html" --source "<整理文档.md>"
python scripts/validate_wechat_bundle.py …   # 同第 5 步
```

还原脚本只认本技能生成的 HTML：H1、人物背景、全文论点、洞察卡、对话卡、原图卡片（`<img>` + 图注）、代码块、荧光笔、加粗、链接都回到成稿语法，「第 N 节」会去掉（构建时再加）。带 `--source` 时元数据表从整理文档原样抄回来，不带就只剩页脚里的原标题，副标题会丢。它是还原手段，不是第二份内容源：改完仍要对照整理文档核内容，交付前删掉临时成稿。

整理文档**改名**（例如换成更长的描述性文件名）后，两份公众号交付物都要重做，不是只改文件名：校验器按文件名同茎判 HTML/封面，按指纹判 `STALE`。流程是把成稿还原（或从新整理文档重写）→ `--out` 到新文件名 → 封面用 `make_cover_235.py` 的无字裁切图重新叠字出到新文件名 → 校验 → 删掉旧茎的 HTML/PNG（只删这一篇的）。讲稿页 `md2html-lecture` 的页脚也要跟着重建。

### 6. Hand off

可发布或改写后可发布：告诉用户打开 HTML，复制米色卡片内的正文，粘贴到公众号编辑器，上传 2.35:1 封面并手机预览。没有公众号登录态时停在这里；群发或发表必须由用户确认。扫描仍有残余风险时，在交接里写明，不要暗示「校验通过=平台不会删」。

不可发布：只说明触碰了哪几条运营规范、为什么停，不要交付粘贴稿。

## Non-negotiable anti-patterns

校验器已经挡住文件名、封面比例与 tEXt 标题、H1/H2 保真、页脚内容与 `\|` 截断、Mermaid 源码、转写纠错残留、指纹 `STALE`、缺 `--source`/`--audit`，以及正文残留的 stop 信号——这些不必靠记忆，跑到退出码 0 即可。下面只列机器判不出的错误：

- 公众号标题、封面标题和源稿 H1 各写各的；或把发布日写进标题；或从文件名里去掉已有的发布日
- 把原稿逐段换皮，或把各节改写成另一条主线，却仍沿用源稿标题
- 为了短、为了「好扫」或为了凑进旧的字数带，只留结论句：删掉比喻串里除了最后一喻之外的那些，跳过主持人的追问和对方的改口，或把深度解析里写错的说话人当成实录
- 归属失真：匿名化讲者点名的人、合并两个人各自的数字、删掉让步句、替讲者加更重的判断、把简介里的问题写成嘉宾结论——规则见 [content-integrity.md](references/content-integrity.md)
- 每段末尾补一句「这是他的判断 / 不是调查」来代替把归属写进动词
- 在正文提出问题，后文没有明确回答
- 用表格、括号注释、裸链接和连续 speaker 标签组织需要播报的正文
- 用自造中文译名整个替换读者熟悉的英文术语（SAFE、vibe coding），首现不给英文
- 审计表为凑过校验而填：没逐节核对就全写 `保留`；或用 `--html-only` 当交付
- 整理文档修订或改名后只重跑校验、不重写成稿、不重建封面（见 5b）；修订已发布稿时徒手从 HTML 抄回成稿
- 让 GenerateImage 把标题、人名、箭头或任何字母汉字画进画面；封面加白底牌 / 胶囊；或手写另一套颜色硬叠
- 把成稿、审计留在源目录当交付件；清目录时删掉其他篇目已有的公众号文件
- 用改写、`full`、「知情人士」归因、页脚免责声明或拆字谐音把运营规范阻断的材料变成可发布；源稿不可发布仍先出 HTML——条款与借口对照见 [wechat-operation-policy.md](references/wechat-operation-policy.md)
