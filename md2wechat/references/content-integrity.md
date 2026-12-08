# Content integrity gate

Read this reference for both `editorial` and `full` modes. Passing HTML validation does not prove semantic completeness.

## Build the source inventory

For every reader-facing H2 in the source, capture four things:

1. Core claim — what the section asks the reader to believe.
2. Necessary support — the example, mechanism or comparison that makes the claim intelligible.
3. Boundary — uncertainty, counterargument, speaker attribution or condition that prevents overclaiming.
4. Consequence — what the claim changes for the intended reader.

Ignore metadata, table of contents, glossary, self-check, the 关键语录与交锋时刻 anthology, and production notes. Do not ignore a remaining body section merely because its details do not fit the new article.

## Decide coverage explicitly

Create a coverage inventory before writing. Do not save `*_公众号内容审计.md` as a deliverable. If a working audit file is needed for validation, write it to a temp directory and delete it after the HTML and cover pass.

The coverage table must contain every source H2 exactly once.

Allowed decisions:

- `保留`: default. The source H2 title stays, and the core claim, necessary support and material boundary remain recognizable under that title. Editorial layer flattening (核心洞察 / 深度解析 / 对谈实录 into one narration) is recorded on this row.
- `合并`: this row joined two reader-facing H2s. Editorial rejects it — the validator error is `EDITORIAL CANNOT 合并 ACROSS H2`, and the fix is `保留` plus flattening inside the section. Never use `合并` as the name for that layer flattening. `full` still accepts the token mechanically; do not use it to retitle or combine sections.
- `删减`: the source H2 title stays; secondary evidence or branches are removed; record what and why.
- `删除`: the core claim is absent; allowed for 运营规范. 「关键语录与交锋时刻」is omitted like 术语表 / 自检, not listed in the coverage matrix.

`full` mode may not use `删减` or `删除` for reader-facing body sections, except when [wechat-operation-policy.md](wechat-operation-policy.md) requires it. Policy precedes coverage: a blocked claim is `删除` with reason `运营规范`, or the job stops. `full` may not reprint a blocked claim. `editorial` may also delete for policy; “篇幅有限” is still not a valid reason.

Both modes keep the source H1 and reader-facing H2 titles unless the user explicitly asked to 改写标题. Do not treat a punchier heading as `保留`.

## Required audit format

The validator reads this file mechanically. Copy the skeleton below as-is and fill the `…`; it passes `validate_wechat_bundle.py` without further edits.

```markdown
# 公众号内容审计

## 文件与模式
- 模式：editorial
- 源稿：…
- 成稿：…

## 覆盖矩阵
| 源稿主题 | 处理 | 成稿位置 | 核心保留与删减理由 |
|---|---|---|---|
| 源稿 H2 原文 | 保留 | 源稿 H2 原文 | 节内去掉三层标签；结论与机制仍在 |

## 闭环检查
- 标题承诺：…；正文如何兑现：…
- 显式问题：问题 → 回答位置；没有则写「无」。不得写「均已回答」而不列问题。
- 事实与观点：列出需要归因的口述数字、观察和编辑推论。
- 来源披露：公开来源 …；编辑压缩 …；非逐字稿
- 重要删除：逐项列出；没有则写「无」。

## 运营规范
- 官方页：微信公众平台运营规范（发送内容规范 + 当地法律监管）
- 扫描：风险码或「无」
- 处理：改写 / 删除 / 停交付 / 误报说明
- 发布结论：可发布 | 改写后可发布 | 不可发布
```

### What the validator checks literally

| Check | Requirement |
|---|---|
| Section words | The text must contain all of `标题承诺`、`显式问题`、`事实与观点`、`来源披露`、`重要删除`、`运营规范`、`发布结论` |
| `模式：` line | `editorial` or `full`; must equal the profile the validator detects from the HTML |
| 覆盖矩阵 rows | Column 1 must equal a reader-facing source H2 **character for character** (only surrounding spaces and backticks are stripped; the `##` prefix is not part of it). Every reader-facing H2 appears exactly once; no extra rows |
| 处理 | `保留` / `删减` / `删除`, and the token `合并`, which `editorial` rejects. Layer flattening stays `保留`. `full` rejects `删减` / `删除` unless column 4 contains `运营规范` |
| `非逐字稿` | Required verbatim when `模式：editorial` and the source mentions `对谈人物` or `演讲`. Put it on the 来源披露 line as shown |
| `发布结论` | Exactly one of the three values. `可发布` is rejected while the source still carries a mechanical stop signal; `不可发布` is rejected once an HTML exists |

Noise headings (`目录`、`延伸术语表`、`自检报告`、`关键语录与交锋时刻`、`编者注`、`编辑说明`、`免责声明`, with or without a `（可选）` suffix) and `文章元数据` / `核心导读` are not reader-facing H2s: do not list them in the matrix.

Do not put the audit inside the pasted WeChat article, and do not leave it next to the source as a deliverable.

## Article integrity checks

### Promise closure

- The title is the source H1 unless policy or an explicit 改写标题 request changed it. That H1 is the filename's content title after the publish-date prefix; the filename keeps the date. The conclusion answers that same promise.
- Every explicit question in the opening or body receives an explicit answer.
- A heading that promises a number, such as “两件事”, delivers both items with comparable clarity.

### Attribution

- Attribute oral statistics, market observations, predictions and contested causal claims to the speaker. Unverified material stays marked as such; compression must not promote it to fact.
- Questions posed in the show notes or 简介 are questions, not things the guest said. Do not turn 「他是否认为…？」 into 「他认为…」.
- Keep the names the speaker names. When the source quotes or argues with a public figure (Dario Amodei, Elon Musk, Sam Altman …), the WeChat copy keeps the name; 「某人」「一个说法」「有人预测」 is an information loss, not a safety measure. Anonymise only when the 运营规范 gate requires it, and then say so in the audit.
- When two people in the source own two numbers, keep both owners. 「Dario 说 25%，主持人推到 75%」 must not collapse into 「有人说 25%、75%」 or into one speaker owning both.
- Keep the speaker's hedges and concessions (「他也赞赏说话的勇气」「有真正的挑战」). Dropping the hedge sharpens the claim; so does adding a judgment the speaker never made (「更神圣」「对不上这笔钱」). Compression may shorten a sentence, never re-grade it.
- When 深度解析 and 对谈实录 name different speakers for the same line, follow 对谈实录. The analysis sentence is a summary and can move a host's credit onto the guest. Do not copy that mis-assignment into the article. A later section where the guest does say it stays in that later section.
- Label editor synthesis with language such as “可以把这条规律概括为”.
- Use quotation marks only for wording supported as a direct quote; use a card without quote marks for editorial summaries.

### Compression without distortion

- Preserve the distinction between correlation and causation, total unemployment and structural displacement, capability and commercial value, and fact versus forecast when those distinctions drive the source.
- Keep a counterpoint when removing it would make the retained claim stronger than the source.
- Keep at least one mechanism or example for every major conclusion; conclusions without support become slogans. One surviving example is the floor, not the target. Also keep the rest of that section's distinct turns: the other images in the same stack, the question that produced the answer, a verb the other speaker changed, and a number that belongs to someone else. See editorial-and-audio.md, 「What survives compression」. Short paragraphs are how that length stays listenable.

### Reader-facing provenance

Attribute oral claims in the body. 来源与说明 contains `原文：{原标题}` and, on the next line, `发布：{YYYY-MM-DD}` when 「发布时间」has a committed date. Several committed dates are joined with `、`. No video URL, no date parenthesis on the 原文 line, and no “非逐字稿” note. Parenthetical event days, crawl days, and a conflicting upload day stay in the 整理文档; a cell with no `YYYY-MM-DD` produces no 发布 line. The 原标题 is copied whole: a title written as `… Work \| Daron Acemoglu` in the 整理文档 metadata table (the GFM escape for a literal `|`) must come out as `… Work | Daron Acemoglu`, not `… Work \`. The build script handles the escape; the validator fails a footer that ends in `\` or still shows `\|`, and fails when the 发布 line does not match the committed date.

Keep operational details such as crawler failures or ASR tooling out of the article unless they materially affect reliability. If automatic transcription materially limits quote accuracy, avoid long direct quotations.

## Validation meaning

The deterministic validator requires `--source` and `--audit` (unless `--html-only`). It checks HTML, that 来源与说明 contains 原文 plus a 发布 line that matches the committed date when one exists, that the cover/HTML filenames match the source filename plus suffix, that cover PNG tEXt `WeChatCoverTitle` equals the article H1, that the article H1 and reader-facing H2s match the source (unless `--allow-heading-rewrite`), the mechanical 运营规范 title/audit gate, and that stop signals do not remain in the pasted article unless `--policy-ack` names them. A human or model must still judge whether coverage is truthful and whether the source is publishable. Never report “content complete” or “safe to publish” based only on exit code 0. If 发布结论 is 不可发布, do not emit HTML. `--html-only` is for debugging structure, not delivery.
