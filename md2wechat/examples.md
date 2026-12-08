# Examples

## Naming

The source filename keeps its publish-date prefix. The article H1 is the content title after that prefix:

```
20260730 YC Startup School：Alexandr Wang 谈内部罗盘与前沿实验室重建_整理文档.md
# YC Startup School：Alexandr Wang 谈内部罗盘与前沿实验室重建
```

Deliverables (same filename, suffix only; the date stays in the filename):

```
20260730 YC Startup School：Alexandr Wang 谈内部罗盘与前沿实验室重建_整理文档_公众号文章.html
20260730 YC Startup School：Alexandr Wang 谈内部罗盘与前沿实验室重建_整理文档_公众号封面.png
```

Cover **text** is that same H1, centered on the image, speakers underneath, no white plate. Do not invent a shorter title and do not paint the date onto the cover. Cover **filename** follows the source file, including the date.

Do not leave 成稿、审计、完整版 HTML，or `*_公众号封面_2.35x1.png` in the source directory.

A leaked closed-door talk plus unverified financing news is **not** a WeChat deliverable. See `references/wechat-operation-policy.md` and the 梁文锋 / DeepSeek 2026-07-25 case: scan first, stop if 不可发布.

## Editorial-mode omit / keep

**Keep:** source H1, 人物背景, 核心导读, every reader-facing body H2 **verbatim**, 来源与说明 with 原文 and the committed 发布 date.

**Inside each H2:** flatten 核心洞察 / 深度解析 / 对谈实录 into narration. Do not retitle the section after its insight line.

**Omit:** 元数据表 rows, 目录, 延伸术语表, 自检报告, **关键语录与交锋时刻**, 编者注, 抓取流水, 视频链接.

Do not write new headings such as 「最好的产品，从一件没法继续做饭的小事长出来」when the source H2 is 「恼怒是灵感：厨房里长出 WhatsApp 中继」.

## Full-mode omit / keep (from production trial)

**Keep:** H1, 人物背景, 核心导读, all body sections with 核心洞察 / 深度解析 / 对谈实录 labels, 来源与说明 with 原文 and the committed 发布 date.

**Omit:** 元数据表 rows, 目录, 延伸术语表, 自检报告, **关键语录与交锋时刻**, 「完整整理版｜微信排版」eyebrow, long legal footer, 视频链接, 编辑说明, **过程流水账**. 副标题不要直接截断「内容来源」格.

**Subtitle:** `讲者 · 公开场次`，例如 `Garry Tan · Y Combinator · Startup School 2026`.

**Source footer:** `原文：{原标题}` and, on the next line, `发布：{YYYY-MM-DD}` when 「发布时间」has a committed date. Parenthetical notes in that cell are not copied.

**Body tables:** GFM `| col |` in 深度解析 etc. → inline-styled `<table>` (≤4 cols) or stacked cards (≥5 cols). Do not paste raw pipes.

## Cover prompt skeleton

Do **not** ask the image model to draw the title. The generated scene must stay wordless; `overlay_cover_text.py` is the only source of type (serif terracotta title, hairline, tracked people line). Filename = `{原文文件名}_公众号封面.png`.

```
Ultra-wide WeChat cover illustration for a 2.35:1 crop. Cream #FAFAF7
background, terracotta #D97757 accents. Put the metaphor on the LEFT and
RIGHT sides only, inside the outer 15% strips of the width, small, hugging
the border (partially cropped by the edge is fine). The middle 70% of the
width must be a completely empty quiet cream field — no objects, no shadows,
no texture — for later typography.

Absolutely no text, no letters, no Chinese characters, no numbers, no
arrows, no UI, no logos, no captions, no watermarks, no white plates,
no purple neon.
```

Why so strict: the 2.35:1 crop keeps the full width, so a two-line title plus
people line spans well over half of it. Image models drift objects toward the
centre; "keep the centre empty" or "about half the width" produced covers whose
title overlapped the artwork and had to be regenerated. The prompt must say the
middle 70% is empty, with the subject only in the outer 15% strips. If the
cropped image has anything inside the middle 70%, regenerate before overlaying.

After crop, overlay the **source H1** (the same string as the HTML H1; never a punchier rewrite):

```bash
python scripts/make_cover_235.py generated.png --out /tmp/cover-crop.png
python scripts/overlay_cover_text.py /tmp/cover-crop.png --title "{H1}" --people "{人物}" --out "{原文文件名}_公众号封面.png"
```

Target type (already encoded in the overlay script): title `#A85533` 华文中宋 with tracking; people `#B09480` sans with wider tracking; a short hairline between them. Do not switch back to Microsoft YaHei + `#1A1A1A`.
