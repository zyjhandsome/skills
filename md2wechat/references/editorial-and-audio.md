# Editorial and audio guide

Use this reference only for `editorial` mode.

## The target form

The article should behave as one argument, not a transcript archive. Keep the source H1, each reader-facing H2, **and that section's claim**. WeChat work happens inside the section: flatten 核心洞察 / 深度解析 / 对谈实录 into narration, drop process noise, make it listenable. Do not keep the old heading and swap in a different argument.

Do not invent a shorter heading outline. Section count follows the source, minus 元数据 / 目录 / 术语表 / 自检 / 关键语录与交锋时刻. Completeness means every remaining source H2 still carries that section's distinct turns from 对谈实录 — not one surviving mechanism under the same heading. Short quotes already in those sections stay; do not reprint the anthology.

Paragraphs may be short. Content may not be cut to fit a character budget. Split a long turn into the next paragraph; do not replace a stack of images with the last image, and do not skip a follow-up because the conclusion is already stated.

## What survives compression

Merge only a sentence that 核心洞察, 深度解析, and 对谈实录 already say the same way. Keep a turn when deleting it would lose an image, a question, an answer, a verb someone changed, or which person owns a number.

| Keep in the narration | Drop |
|---|---|
| The whole metaphor stack, in order. 「弗兰肯斯坦 / 克罗南伯格式拼接 / 产品经理地狱 / 一杯果昔」 is one argument, not four repeats of 「缝在一起」 | The same claim printed again from the insight line and the analysis line |
| The host's question and the guest's answer, including a refusal to give a tighter number and the host stretching that口径 | 「是。是。」, thanks, and sponsor reads |
| Who changed a word. If the guest says 抽走 and the host says 被打掉, both verbs stay, each with its speaker | A 深度解析 sentence that assigns the line to the other person. 对谈实录 wins |
| Names, books, and episode counts the speaker uses to land the point | 目录, 术语表, 自检, the quote anthology, ASR / 听成 / 没有核对 |
| Hedges that limit a figure, and a second figure that belongs to the other speaker | Process notes about how the transcript was checked |

When 深度解析 and 对谈实录 disagree on the speaker, follow 对谈实录. The analysis layer is a compression and can mis-assign a host line to the guest.

Length follows how many distinct turns the section has. The bands below are what a thin section often needs after the three layers are merged. They are not a ceiling. A 70-minute interview with a dozen H2s will run well past 8,000 汉字 once each turn is kept; that is the expected size, not a failure to edit.

| Source | After merging repeated layers | Do not |
|---|---|---|
| Talk or essay under 30 minutes | often 2,000–4,000 汉字 | Drop a branch to look short |
| 30–90 minutes, or 5–8 H2s | as long as the distinct turns | Keep only the insight sentence |
| Over 70 minutes, or ≥8 H2s | often well above 8,000 汉字 | Treat 8,000 as a max and cut the实录 |

If the knowledge base already extracted a section as its own note, that judgment is not “secondary color.” Keep it, with its mechanism, even after merging the insight/analysis/dialogue layers.

## Seven review dimensions

### 1. Mobile readability

- One paragraph should carry one move in the argument.
- Use short paragraphs and visible section breaks; do not split every sentence into a paragraph. A one-line question followed by a one-line answer is harder to read than to hear: when the question is about 40 汉字 or less, put it in the same paragraph as the answer. Keep both turns.
- Write the full name when the speaker changes. Do not start the next paragraph with that same full name. If the next sentence already says 他 or 她, drop the repeated name. Do not replace a name with 他 when the sentence has no pronoun — the listener still needs to know who is talking.
- On first mention write 中文（English）. The next time that English term appears in parentheses, keep only the shorter of the two. Do not stack the gloss again in the same article.
- In 核心导读, put one concrete scene before the acronym stack. The opening should give the eye a person or an image before RLHF, KV cache, and the rest.
- When the source has at least 12 reader-facing H2s, the builder places one gray sentence under each H2: the first sentence of that section's 核心洞察, color `#4A4A45`, not a new claim and not a new heading. If the section already opens with that sentence, the builder does not repeat it. A draft line `> **本节**：...` wins over the source sentence. Pieces shorter than 12 H2s do not get this line.
- Split a paragraph at about 150 汉字, on the next move in the argument, not mid-sentence. A phone line holds ~20 characters, so 150 is ~7 lines. The validator warns above 200 汉字 (~10 lines) and does not fail the build. Neither number is a ceiling, and neither is a reason to drop a turn. Judge length with the preview page's「按手机宽度预览」, not the desktop width.
- Keep the source H2 wording. Do not replace it with a punchier claim. If a source heading is generic (“背景”), keep it; do not invent a new label.
- Keep the numbers and names the speaker used to make the point, including a host's book or episode count and a number the guest refused to tighten. Drop a figure only when it is pipeline metadata (crawl time, player chrome) or a repeat of a figure already given in this section with the same owner.
- Terms the audience already knows in English stay recognizable: on first mention write 中文（English）— 「未来股权简单协议（SAFE）」「氛围式编程（vibe coding）」 — then use whichever is shorter. Never coin a Chinese rendering that replaces the English term outright; product and company names stay in English.
- When the 整理文档 already marks a judgment (`**加粗**` / 核心洞察 / 术语表词条), carry that same phrase into the WeChat draft as `==荧光笔==`. One to three marks per section. Do not highlight speaker names, metadata, or every oral number.

### 2. Listenability

- The article must remain understandable without seeing bold, cards, tables or indentation.
- Replace tables with sentences that state the comparison and conclusion.
- Reintroduce the speaker or subject after a long gap; avoid chains of “他/这/其”.
- Use spoken transitions such as “更重要的是”“对企业来说”“这意味着”.
- Avoid bare URLs, parenthetical source audits, slash-heavy phrases and consecutive labels.
- Read every quote as audio: if the listener cannot tell who is speaking, turn it into attributed narration.

### 3. Editorial value

- Keep the source title promise. Advance it in source order.
- Merge repeated insight/analysis/dialogue **inside** a section. Do not merge two source H2s under a new title.
- Keep an example when it explains a mechanism, makes the conclusion memorable, or is already a reusable insight in the source. Cutting the only mechanism turns a claim into a slogan. Cutting the earlier images in a stack and keeping the last one does the same thing.
- Preserve useful tension; do not flatten a nuanced discussion into motivational slogans.
- After the draft, check two things. A careful reader can reconstruct each source H2’s core claim. A careful reader of that section’s 对谈实录 can still find its metaphor stack, its question and answer, and the person who owns each number. If the second check fails, the article is incomplete even if it “reads well” and sits inside an old length band.

### 4. Credibility

- Attribute opinions and oral statistics to the speaker unless independently verified.
- Put the attribution in the verb, not in a trailing disclaimer: 「他估计两成到五成」「据他回忆」「他听说有投资人……」, not 「……。这是他的体感，不是调查。」 At most one stand-alone boundary sentence per section (validator warns on more), and only where the caveat changes the conclusion.
- Keep source caveats that affect the conclusion, but move process notes out of the reader copy. Process notes are anything about how the transcript was made or checked: ASR/字幕 corrections, 「口播里听成…」, 「没有核对」, 「两人都没有姓」, spelling variants of a name. The validator fails on these; if a name is uncertain, just use the best-supported form.
- The source 整理文档's 深度解析 and 术语表 may still carry such notes; do not carry them over.
- Named third parties stay named. If the guest answers Dario Amodei or Elon Musk by name, the article says so; 「某人」「一个流行说法」 is a cut, not a paraphrase. Where two speakers own two figures (a 25 % from the guest's opponent, a 75 % extrapolated by the host), keep each number with its owner.
- Do not re-grade the claim while shortening it. Keep the guest's concessions (「他也赞赏说话的勇气」), keep the hedge words that limit a number, and do not add intensifiers or verdicts the guest never said. Reading the WeChat sentence next to the 整理文档 sentence, the force should match.
- Do not promote a question from a video description into a claim made during the talk.
- Prefer precise paraphrase to long quotation. The paraphrase has to keep the speaker's images and the force of the line. 「很多人的观点缝在一起，最后拌成一杯果昔」 is not a paraphrase of a stack that also named 弗兰肯斯坦, 克罗南伯格, and 产品经理地狱.
- Attribution does not make a leak or unverified financing rumor publishable. Run the 运营规范 gate in `wechat-operation-policy.md` before writing.

### 5. Shareability

- The title is the source H1: the filename's content title after the `YYYYMMDD` prefix, so the title does not repeat that date. The filename keeps the date. Do not rewrite the title for shareability unless the user asked to 改写标题.
- The opening should tell readers why the issue matters now without clickbait.
- Include one or two short, source-faithful lines that can stand alone as share cards.
- The ending should give a decision rule readers can reuse.

### 6. Audience utility

- Separate “what this means for a company” from “what this means for an individual” when both are present.
- Convert trend commentary into questions, choices or next actions.
- Avoid generic “拥抱变化”; name what to inspect, stop, learn or test.

### 7. WeChat robustness

- Inline styles only inside the copied article.
- Editorial body normally contains no native tables.
- Visual hierarchy must survive loss of class names and page-level CSS.
- Cover text is centered on the 2.35:1 crop with no white plate: title on top, speakers below. The title is the article H1, the content title after the filename's `YYYYMMDD` prefix. `overlay_cover_text.py` writes that sentence into the PNG tEXt. The cover filename follows the source stem, keeps the date, and only adds `_公众号封面`.

## Suggested editorial draft shape

The builder accepts ordinary Markdown. Keep the metadata section because it supplies the subtitle and source footer; it is removed from the pasted article. The footer is `原文：{原标题}` plus `发布：{YYYY-MM-DD}` taken from the committed dates in 「发布时间」. Parenthetical notes in that cell are not copied. A cell with no `YYYY-MM-DD` omits the 发布 line.

```markdown
# {源稿 H1 原文}

## 文章元数据
| 项目 | 内容 |
|---|---|
| 原标题 | ... |
| 内容链接 | ... |
| 发布时间 | YYYY-MM-DD |
| 对谈人物 | A × B |
| 内容来源 | public venue/platform only |

> **人物背景**：one short reader-facing sentence.

## 核心导读
> **全文论点**：source thesis, not a rewrite.

## {源稿第一节 H2 原文}

> **本节**：only when you need to override the source 核心洞察 sentence. Otherwise leave this out; 12 or more reader H2s get that sentence from `--source`.

Narrative that keeps that section's claim, mechanism, boundary.

## {源稿第二节 H2 原文}
...
```

## Final listening pass

Listen mentally from the first character, without looking at formatting:

- Can a listener identify the topic within the first 20–30 seconds?
- Does each section begin with enough context after the heading is spoken?
- Are numbers rounded or explained instead of delivered as a dense sequence?
- Does every pronoun have an audible antecedent?
- Does the ending resolve the title promise?

If not, revise the prose rather than relying on visual styling.
