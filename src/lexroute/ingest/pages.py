"""Shared helpers for reading saved LawPhil pages (statutes and decisions)."""

from __future__ import annotations

import html
import re
import unicodedata

ENCODING = "cp1252"  # LawPhil pages declare windows-1252

P = re.compile(r"<p\b([^>]*)>(.*?)</p>", re.S | re.I)
TAG = re.compile(r"<[^>]+>")
BR = re.compile(r"<br\s*/?>", re.I)
# LawPhil hides an obfuscated "lawphil" watermark in <cite> tags (e.g. "(awÞhi(");
# it is not source text and is removed before parsing.
WATERMARK = re.compile(r"<cite>.*?</cite>", re.S | re.I)


def clean(text: str) -> str:
    """NFC, unescape entities, collapse whitespace. Never rewords."""
    text = unicodedata.normalize("NFC", html.unescape(text)).replace("\xa0", " ")
    return " ".join(text.split())
