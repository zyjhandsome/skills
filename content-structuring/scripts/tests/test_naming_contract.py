#!/usr/bin/env python3
"""Filenames keep the publish date. The H1 is the content title after it."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


class NamingContractTest(unittest.TestCase):
    def test_filename_keeps_the_date_and_h1_is_the_content_title(self) -> None:
        texts = {
            "SKILL.md": _text("SKILL.md"),
            "templates": _text("references/templates.md"),
            "spec": _text("references/spec.md"),
            "editorial": _text("references/editorial-standards.md"),
        }
        pattern = "{发布日YYYYMMDD} {内容标题}_整理文档.md"
        for name in ("SKILL.md", "templates", "spec"):
            self.assertIn(pattern, texts[name], name)
            self.assertNotIn("{实质性短标题}", texts[name], name)
        self.assertIn("文件名保留发布日前缀", texts["SKILL.md"])
        self.assertIn("正文 H1 与文件名里的内容标题是同一句", texts["SKILL.md"])
        self.assertIn("H1 不含这个日期前缀", texts["templates"])
        self.assertIn("# {内容标题}", texts["templates"])
        self.assertNotIn("# {核心人物}：{实质性主张}", texts["templates"])
        self.assertIn("文件名本身保留真实发布日", texts["editorial"])


if __name__ == "__main__":
    unittest.main()
