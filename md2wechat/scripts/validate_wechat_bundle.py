#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate WeChat HTML (+ optional 2.35:1 cover) against md2wechat policy."""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")

from paths import pair_stem, source_stem
from sections import (
    ALLOWED_EXTRA_H2,
    forbidden_article_h2_patterns,
    is_source_omitted_h2,
    normalize_h2,
)
from wechat_policy import (
    parse_policy_ack,
    title_policy_errors,
    validate_article_residuals,
    validate_policy_audit,
    validate_source_against_audit,
)

RATIO = 2.35
RATIO_TOL = 0.02
COVER_TITLE_KEY = "WeChatCoverTitle"
COVER_PEOPLE_KEY = "WeChatCoverPeople"
AUDIT_DECISIONS = {"保留", "合并", "删减", "删除"}

FORBIDDEN_IN_ARTICLE = [
    (r"<script\b", "script tag inside article"),
    (r"<link\b", "link tag inside article"),
    (r"fonts\.googleapis", "Google Fonts in article"),
    (r"class=\"mermaid\"", "raw Mermaid block"),
    (r"&lt;video\b|<video\b", "raw <video> tag leaked into article"),
    (r"!\s*<a\s+href=", "unparsed Markdown image rendered as !<a href>"),
    (r"<p[^>]*>(?:<span[^>]*>)?\s*(?:`{3,}|~{3,})", "unparsed code fence leaked into paragraph"),
    (
        r"<p[^>]*>(?:<span[^>]*>)?\s*(?:flowchart\s+(?:LR|TD|TB|RL)|sequenceDiagram|stateDiagram(?:-v2)?)\b",
        "raw Mermaid source leaked into paragraph",
    ),
    *forbidden_article_h2_patterns(),
    (r"完整整理版｜微信排版", "redundant subtitle"),
    (r"用户提供完整字幕", "pipeline note leaked (字幕来源)"),
    (r"次要核对", "pipeline note leaked (次要核对)"),
    (r"浏览器 MCP", "pipeline note leaked (MCP)"),
    (r"已降级", "pipeline note leaked (抓取降级)"),
    (r"页面口径", "pipeline note leaked (日期口径对照)"),
    (r"元数据抓取", "pipeline note leaked (抓取时间)"),
    (r"\[编者注", "editor note leaked into reader copy"),
    (r">&gt;\s", "leftover Markdown blockquote marker"),
    # Transcript-correction notes from 整理文档 解析 / 自检 — process, not reader prose.
    (r"\bASR\b", "process note leaked (ASR)"),
    (r"字幕(?:作|里|误|写成|听成)", "process note leaked (字幕纠错)"),
    (r"听成", "process note leaked (听成…)"),
    (r"(?:没有|未)核对", "process note leaked (核对说明)"),
    (r"没有姓", "process note leaked (人名无姓说明)"),
    (r"口播里", "process note leaked (口播口径)"),
]

LONG_PARAGRAPH = 200
DISCLAIMER_RE = re.compile(
    r"这是(?:他|她|他们|两人)的(?:判断|回忆|体感|听说|主张|估计)"
    r"|不是(?:一份|一项)?(?:调查|统计|就业统计)"
    r"|这场没有|这是(?:当场的|阅读)?转述"
)
FINGERPRINT_RE = re.compile(r"<!-- md2wechat-source: (.+?) sha256:([0-9a-f]{16}) -->")

COMMON_REQUIRED_IN_ARTICLE = [
    (r'id="wechat-article"', "wechat-article container"),
    (r">来源与说明<", "source footer"),
    (r"style=", "inline styles"),
]

def extract_article(html: str) -> str:
    m = re.search(
        r'<section[^>]*id="wechat-article"[^>]*>(.*)</section>',
        html,
        flags=re.S | re.I,
    )
    return m.group(1) if m else html


def _recorded_attr(full_html: str, attr: str) -> str:
    if not full_html:
        return ""
    m = re.search(
        rf'<section[^>]*id="wechat-article"[^>]*\b{re.escape(attr)}="([^"]+)"',
        full_html,
        flags=re.I,
    )
    return m.group(1).strip().lower() if m else ""


def detect_profile(article: str, full_html: str = "") -> str:
    recorded = _recorded_attr(full_html, "data-wechat-mode")
    if recorded in {"full", "editorial"}:
        return recorded
    return "full" if re.search(r">(?:核心洞察|原声交锋)<", article) else "editorial"


def detect_archetype(article: str, full_html: str = "", source_text: str = "") -> str:
    if source_text:
        if re.search(r"^### 原声交锋\s*$", source_text, flags=re.M):
            return "contention"
        if re.search(r"^### 核心洞察\s*$", source_text, flags=re.M):
            return "three-layer"
    recorded = _recorded_attr(full_html, "data-wechat-archetype")
    if recorded in {"contention", "three-layer"}:
        return recorded
    if re.search(r">原声交锋<", article) and not re.search(r">核心洞察<", article):
        return "contention"
    return "three-layer"


def validate_html(
    path: Path, profile: str = "auto", source: Path | None = None
) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    article = extract_article(text)
    recorded_mode = _recorded_attr(text, "data-wechat-mode")
    if profile != "auto" and recorded_mode in {"full", "editorial"} and recorded_mode != profile:
        errors.append(
            f"MODE MISMATCH: HTML recorded mode={recorded_mode}, validator profile={profile}"
        )
    resolved_profile = detect_profile(article, text) if profile == "auto" else profile
    source_text = source.read_text(encoding="utf-8") if source and source.is_file() else ""

    for pat, msg in COMMON_REQUIRED_IN_ARTICLE:
        if not re.search(pat, article if "wechat-article" not in pat else text):
            # wechat-article id is on the section tag itself
            if pat == r'id="wechat-article"' and re.search(pat, text):
                continue
            if not re.search(pat, text):
                errors.append(f"MISSING: {msg}")

    for pat, msg in FORBIDDEN_IN_ARTICLE:
        if re.search(pat, article, flags=re.I):
            errors.append(f"FORBIDDEN: {msg}")

    # leftover GFM table pipes dumped as paragraphs (body tables must be converted)
    if re.search(r"<p[^>]*>\s*\|[^<]*\|", article):
        errors.append("FORBIDDEN: leftover Markdown table pipes in paragraphs")
    if re.search(r"<p[^>]*>\|[\s\-:|]+\|", article):
        errors.append("FORBIDDEN: leftover Markdown table separator row")

    # metadata table smell: 原标题 row as meta_row pattern densely
    if article.count("元数据抓取时间") or article.count(">文章元数据<"):
        errors.append("FORBIDDEN: 文章元数据 table/section leaked")

    # 来源与说明：原文标题，可选一行已认定的发布日
    footer = ""
    fm = re.search(r">来源与说明<.*$", article, flags=re.S)
    if fm:
        footer = fm.group(0)
        if "不代表" in footer or "非官方中文完整整理" in footer:
            errors.append("FORBIDDEN: long disclaimer in source footer")
        if not re.search(r"原文：", footer):
            errors.append("MISSING: 原文 in 来源与说明")
        if re.search(r"视频：|查看原视频|非逐字稿|href=", footer, flags=re.I):
            errors.append("FORBIDDEN: 来源与说明 must not contain a video link or disclaimer")
        # a GFM `\|` in 原标题 that was split naively leaves `… Work \` or a bare `\|`
        footer_text = re.sub(r"<[^>]+>", "\n", footer)
        m_title = re.search(r"原文：([^\n]*)", footer_text)
        if m_title:
            title_text = m_title.group(1).strip()
            if title_text.endswith("\\") or "\\|" in title_text:
                errors.append(
                    f"TRUNCATED 原文 title in 来源与说明: 「{title_text[-30:]}」 "
                    "(escaped pipe in 原标题 was not restored; rebuild with the current build script)"
                )
        m_date = re.search(r"发布：([^\n]*)", footer_text)
        if m_date and not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}(、\d{4}-\d{2}-\d{2})*", m_date.group(1).strip()
        ):
            got = m_date.group(1).strip()
            errors.append(f"FORBIDDEN: 发布 line must be ISO dates only, got 「{got[:80]}」")

    if resolved_profile == "full":
        archetype = detect_archetype(article, text, source_text)
        if archetype == "contention":
            # Contention-style interview keeps 原声交锋 / 语境与释义 (+ optional 未决问题).
            n_clash = len(re.findall(r">原声交锋<", article))
            n_context = len(re.findall(r">语境与释义<", article))
            n_unresolved = len(re.findall(r">未决问题<", article))
            if n_clash < 1 or n_context < 1:
                errors.append(
                    f"WEAK contention structure: 原声交锋={n_clash} 语境与释义={n_context} 未决问题={n_unresolved}"
                )
            elif n_clash != n_context or n_unresolved > n_clash:
                errors.append(
                    f"UNBALANCED contention layers: 原声交锋={n_clash} 语境与释义={n_context} 未决问题={n_unresolved}"
                )
            if source_text:
                if re.search(r"^>\s*\*\*核心冲突\*\*[：:]", source_text, flags=re.M) and not re.search(
                    r">核心冲突<", article
                ):
                    errors.append("MISSING: 核心冲突 card in contention full mode")
                src_unresolved = len(re.findall(r"^### 未决问题\s*$", source_text, flags=re.M))
                if src_unresolved > 0 and n_unresolved < 1:
                    errors.append("MISSING: 未决问题 layer dropped in contention full mode")
        else:
            # Three-layer full mode keeps 核心洞察 / 深度解析. 对谈实录 is optional (keynotes).
            # 关键语录 anthology is omitted in both modes.
            n_insight = len(re.findall(r">核心洞察<", article))
            n_analysis = len(re.findall(r">深度解析<", article))
            n_dialogue = len(re.findall(r">对谈实录<", article))
            if n_insight < 1 or n_analysis < 1:
                errors.append(
                    f"WEAK structure: 核心洞察={n_insight} 深度解析={n_analysis} 对谈实录={n_dialogue}"
                )
            elif n_insight != n_analysis:
                errors.append(
                    f"UNBALANCED layers: 核心洞察={n_insight} 深度解析={n_analysis} 对谈实录={n_dialogue}"
                )
    else:
        h2_count = len(re.findall(r"<h2\b", article, flags=re.I))
        if h2_count < 3:
            errors.append(f"WEAK editorial structure: only {h2_count} section headings")
        if re.search(r"<table\b", article, flags=re.I):
            errors.append("FORBIDDEN: editorial body contains a table; rewrite it for listening")
        if re.search(r">(?:核心洞察|深度解析|对谈实录|原声交锋|语境与释义|未决问题)<", article):
            errors.append("FORBIDDEN: editorial body contains raw upstream layer headings")

    return errors


def article_warnings(article: str) -> list[str]:
    """Readability smells that need judgment, not a hard stop."""
    warns: list[str] = []
    for raw in re.findall(r"<p\b[^>]*>(.*?)</p>", article, flags=re.S | re.I):
        text = re.sub(r"<[^>]+>", "", raw).strip()
        if len(text) > LONG_PARAGRAPH:
            warns.append(
                f"LONG PARAGRAPH {len(text)} chars (>{LONG_PARAGRAPH}; ~{len(text) // 20} phone lines): "
                f"{text[:24]}…"
            )
    chunks = re.split(r"<h2\b[^>]*>", article, flags=re.I)
    for chunk in chunks[1:]:
        heading = re.sub(r"<[^>]+>", "", chunk.split("</h2>", 1)[0]).strip()
        hits = DISCLAIMER_RE.findall(re.sub(r"<[^>]+>", "", chunk))
        if len(hits) > 1:
            warns.append(
                f"TRAILING DISCLAIMERS x{len(hits)} in「{heading[:20]}」: fold attribution into "
                "the verb (他估计/他听说/据他回忆); keep at most one boundary sentence per section"
            )
    return warns


def validate_source_fingerprint(html_text: str, source: Path) -> list[str]:
    m = FINGERPRINT_RE.search(html_text)
    if not m:
        return ["MISSING source fingerprint; rebuild with build_wechat_html.py --source <整理文档.md>"]
    name, digest = m.group(1), m.group(2)
    actual = hashlib.sha256(source.read_bytes()).hexdigest()[:16]
    if name != source.name or digest != actual:
        return [
            f"STALE: article was built from {name} sha256:{digest}, but {source.name} is now "
            f"sha256:{actual}; regenerate the article from the current 整理文档"
        ]
    return []


def source_sections(path: Path) -> list[str]:
    """Reader-facing source H2s. Noise / meta / structural headings are skipped
    by normalized name, so `## 延伸术语表（可选）` is not demanded of the article."""
    sections: list[str] = []
    fence: str | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if fence is not None:
            if re.match(rf"^\s*{re.escape(fence[0])}{{{len(fence)},}}\s*$", line):
                fence = None
            continue
        m_fence = re.match(r"^\s*(`{3,}|~{3,})(.*)$", line)
        if m_fence and not (m_fence.group(1)[0] == "`" and "`" in m_fence.group(2)):
            fence = m_fence.group(1)
            continue
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m and not is_source_omitted_h2(m.group(1)):
            sections.append(m.group(1))
    return sections


def audit_rows(path: Path) -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not (line.strip().startswith("|") and line.strip().endswith("|")):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 2 or cells[0] in {"源稿主题", "---"}:
            continue
        if re.fullmatch(r"[-: ]+", cells[0]):
            continue
        reason = cells[3].strip("`") if len(cells) > 3 else ""
        rows.append((cells[0].strip("`"), cells[1].strip("`"), reason))
    return rows


def validate_coverage(source: Path, audit: Path, profile: str) -> list[str]:
    errors: list[str] = []
    if not source.is_file():
        return [f"coverage source not found: {source}"]
    if not audit.is_file():
        return [f"coverage audit not found: {audit}"]

    src_text = source.read_text(encoding="utf-8")
    audit_text = audit.read_text(encoding="utf-8")
    sections = source_sections(source)
    rows = audit_rows(audit)

    for required in (
        "标题承诺",
        "显式问题",
        "事实与观点",
        "来源披露",
        "重要删除",
        "运营规范",
        "发布结论",
    ):
        if required not in audit_text:
            errors.append(f"AUDIT MISSING: {required}")
    errors.extend(validate_policy_audit(audit_text, html_delivered=True))

    row_map: dict[str, list[tuple[str, str]]] = {}
    for heading, decision, reason in rows:
        row_map.setdefault(heading, []).append((decision, reason))

    for heading in sections:
        decisions = row_map.get(heading, [])
        if not decisions:
            errors.append(f"AUDIT MISSING SOURCE SECTION: {heading}")
            continue
        if len(decisions) > 1:
            errors.append(f"AUDIT DUPLICATE SOURCE SECTION: {heading}")
        for decision, reason in decisions:
            if decision not in AUDIT_DECISIONS:
                errors.append(f"AUDIT INVALID DECISION: {heading} -> {decision}")
            if profile == "full" and decision in {"删减", "删除"}:
                if "运营规范" not in reason:
                    errors.append(f"FULL MODE CANNOT {decision}: {heading}")
            if profile == "editorial" and decision == "合并":
                errors.append(
                    f"EDITORIAL CANNOT 合并 ACROSS H2: {heading}; "
                    "use 保留 and flatten 三层 inside the section"
                )

    extra = sorted(set(row_map) - set(sections))
    for heading in extra:
        errors.append(f"AUDIT UNKNOWN SOURCE SECTION: {heading}")

    mode_match = re.search(r"模式[：:]\s*`?(editorial|full)`?", audit_text)
    if mode_match and mode_match.group(1) != profile:
        errors.append(
            f"AUDIT PROFILE MISMATCH: audit={mode_match.group(1)} validator={profile}"
        )

    if profile == "editorial" and ("对谈人物" in src_text or "演讲" in src_text):
        if "非逐字稿" not in audit_text:
            errors.append("AUDIT MISSING: non-verbatim editorial disclosure")

    return errors


def extract_h1(article: str) -> str:
    m = re.search(r"<h1\b[^>]*>(.*?)</h1>", article, flags=re.S | re.I)
    if not m:
        return ""
    return re.sub(r"<[^>]+>", "", m.group(1)).strip()


def extract_source_h1(md: str) -> str:
    for line in md.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def extract_html_h2s(article: str) -> list[str]:
    found: list[str] = []
    for raw in re.findall(r"<h2\b[^>]*>(.*?)</h2>", article, flags=re.S | re.I):
        found.append(re.sub(r"<[^>]+>", "", raw).strip())
    return found


def norm_heading(text: str) -> str:
    return normalize_h2(text)


def committed_publish_date(source_text: str) -> str:
    """YYYY-MM-DD list the footer should show, or '' when the cell has none."""
    from build_wechat_html import parse_meta_table, public_date

    lines = source_text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("|"):
            meta, _ = parse_meta_table(lines, i)
            return public_date(meta.get("发布时间", ""))
    return ""


def footer_publish_date(article: str) -> str | None:
    """发布 value, '' when the line is absent, None when the footer is missing."""
    fm = re.search(r">来源与说明<.*$", article, flags=re.S)
    if not fm:
        return None
    footer_text = re.sub(r"<[^>]+>", "\n", fm.group(0))
    m = re.search(r"发布：([^\n]*)", footer_text)
    if not m:
        return ""
    return m.group(1).strip()


def validate_footer_date(article: str, source_text: str) -> list[str]:
    expected = committed_publish_date(source_text)
    actual = footer_publish_date(article)
    if actual is None or actual == expected:
        return []
    shown = actual or "（无）"
    want = expected or "（无）"
    return [f"FOOTER DATE: 发布：{shown} != 发布时间 {want}"]


def validate_heading_fidelity(
    source: Path, article: str, profile: str, allow_rewrite: bool = False
) -> list[str]:
    """Default: article H1 and reader-facing H2s must match the source."""
    if allow_rewrite:
        return []
    if not source.is_file():
        return [f"heading source not found: {source}"]

    errors: list[str] = []
    src_text = source.read_text(encoding="utf-8")
    src_h1 = extract_source_h1(src_text)
    html_h1 = extract_h1(article)
    if src_h1 and html_h1 != src_h1:
        errors.append(f"H1 rewritten: {html_h1!r} != source {src_h1!r}")

    required = source_sections(source)
    html_h2s = extract_html_h2s(article)
    html_set = {norm_heading(h) for h in html_h2s}

    for heading in required:
        if norm_heading(heading) not in html_set:
            errors.append(f"MISSING SOURCE H2: {heading}")

    allowed = {norm_heading(h) for h in required} | {
        norm_heading(h) for h in ALLOWED_EXTRA_H2
    }
    for heading in html_h2s:
        if norm_heading(heading) not in allowed:
            errors.append(f"REWRITTEN OR EXTRA H2: {heading}")
    return errors


def validate_deliverable_names(
    html: Path, cover: Path | None, source: Path | None = None
) -> list[str]:
    errors: list[str] = []
    hp = pair_stem(html)
    if not hp or hp[1] != "公众号文章" or html.suffix.lower() != ".html":
        errors.append("HTML filename must be {原文文件名}_公众号文章.html")
        return errors
    if source is not None:
        expected = source_stem(source)
        if hp[0] != expected:
            errors.append(
                f"HTML stem must match source filename: {hp[0]} != {expected}"
            )
    if cover is None:
        return errors
    cp = pair_stem(cover)
    if not cp or cp[1] != "公众号封面" or cover.suffix.lower() != ".png":
        errors.append("cover filename must be {原文文件名}_公众号封面.png")
    elif cp[0] != hp[0]:
        errors.append("cover filename stem must match 公众号文章.html")
    return errors


def article_metrics(path: Path, profile: str = "auto") -> tuple[str, int, float]:
    text = path.read_text(encoding="utf-8")
    article = extract_article(text)
    resolved_profile = detect_profile(article, text) if profile == "auto" else profile
    plain = re.sub(r"<[^>]+>", "", article)
    plain = re.sub(r"\s+", "", plain)
    han_chars = len(re.findall(r"[\u4e00-\u9fff]", plain))
    # WeChat TTS speed varies; 260 Han characters/minute is a useful planning estimate.
    return resolved_profile, han_chars, han_chars / 260 if han_chars else 0.0


def validate_cover(
    path: Path, expected_title: str | None = None, expected_people: str | None = None
) -> list[str]:
    errors: list[str] = []
    try:
        from PIL import Image
    except ImportError:
        errors.append("Pillow not installed; cannot validate cover ratio")
        return errors
    with Image.open(path) as im:
        w, h = im.size
        info = dict(im.info)
    if h == 0:
        errors.append("cover height is 0")
        return errors
    r = w / h
    if abs(r - RATIO) > RATIO_TOL:
        errors.append(f"cover ratio {r:.3f} != 2.35 (±{RATIO_TOL})")
    stored_title = (info.get(COVER_TITLE_KEY) or "").strip()
    if expected_title:
        if not stored_title:
            errors.append(
                "cover missing WeChatCoverTitle tEXt; re-run overlay_cover_text.py"
            )
        elif stored_title != expected_title:
            errors.append(f"cover title {stored_title!r} != H1 {expected_title!r}")
    if expected_people is not None:
        stored_people = (info.get(COVER_PEOPLE_KEY) or "").strip()
        if stored_people != expected_people.strip():
            errors.append(
                f"cover people {stored_people!r} != expected {expected_people!r}"
            )
    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html", type=Path)
    ap.add_argument("--cover", type=Path, default=None)
    ap.add_argument("--source", type=Path, default=None, help="Source *_整理文档.md")
    ap.add_argument("--audit", type=Path, default=None, help="Content coverage audit Markdown")
    ap.add_argument(
        "--profile",
        choices=("auto", "editorial", "full"),
        default="auto",
    )
    ap.add_argument(
        "--allow-heading-rewrite",
        action="store_true",
        help="Permit H1/H2 rewrite when the user explicitly asked to 改写标题",
    )
    ap.add_argument(
        "--html-only",
        action="store_true",
        help="Lint HTML structure only; skip source, audit, heading, and policy gates",
    )
    ap.add_argument(
        "--policy-ack",
        action="append",
        default=[],
        metavar="CODE:REASON",
        help="Allow a remaining stop signal in the article (code:reason, ≥8 chars)",
    )
    ap.add_argument(
        "--people",
        default=None,
        help="Expected cover people line; compared to PNG tEXt when --cover is set",
    )
    args = ap.parse_args(argv)

    errors: list[str] = []
    acks: dict[str, str] = {}
    for raw in args.policy_ack:
        try:
            code, reason = parse_policy_ack(raw)
        except ValueError as exc:
            errors.append(f"POLICY ACK: {exc}")
            continue
        acks[code] = reason

    if not args.html.is_file():
        print(f"ERROR: HTML not found: {args.html}")
        return 2
    errors.extend(validate_html(args.html, profile=args.profile, source=args.source))

    resolved_profile, han_chars, minutes = article_metrics(args.html, profile=args.profile)
    article = extract_article(args.html.read_text(encoding="utf-8"))
    errors.extend(title_policy_errors(extract_h1(article)))
    errors.extend(validate_deliverable_names(args.html, args.cover, args.source))
    errors.extend(validate_article_residuals(article, acks))

    if not args.html_only:
        if args.source is None:
            errors.append("MISSING: --source is required (or pass --html-only)")
        if args.audit is None:
            errors.append(
                "MISSING: --audit is required (write a temp coverage audit, then delete it)"
            )
        if args.source is not None and args.audit is not None:
            errors.extend(validate_coverage(args.source, args.audit, resolved_profile))
        if args.source is not None and args.source.is_file():
            errors.extend(
                validate_source_fingerprint(args.html.read_text(encoding="utf-8"), args.source)
            )
            source_text = args.source.read_text(encoding="utf-8")
            audit_text = (
                args.audit.read_text(encoding="utf-8")
                if args.audit is not None and args.audit.is_file()
                else None
            )
            errors.extend(
                validate_source_against_audit(
                    source_text, audit_text, html_delivered=True
                )
            )
            errors.extend(
                validate_heading_fidelity(
                    args.source,
                    article,
                    resolved_profile,
                    allow_rewrite=args.allow_heading_rewrite,
                )
            )
            errors.extend(validate_footer_date(article, source_text))

    if args.cover:
        if not args.cover.is_file():
            errors.append(f"cover not found: {args.cover}")
        else:
            errors.extend(
                validate_cover(
                    args.cover,
                    expected_title=extract_h1(article),
                    expected_people=args.people,
                )
            )

    warnings = article_warnings(article)
    if errors:
        print("FAIL")
        for e in errors:
            print(" -", e)
        for w in warnings:
            print(" - WARN", w)
        return 1
    print("OK")
    for w in warnings:
        print("WARN", w)
    print(
        f"PROFILE {resolved_profile} | Han chars {han_chars} | "
        f"estimated voice {minutes:.1f} min @ 260 chars/min"
    )
    print(
        "COVERAGE checked against source+audit"
        if args.source is not None and args.audit is not None
        else "COVERAGE skipped (--html-only)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
