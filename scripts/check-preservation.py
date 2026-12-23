#!/usr/bin/env python3
"""Compare a rewrite with its original and flag protected details that went missing.

Humanizer's step 4 says to compare the final text with the original: quotations
character by character, numbers, units and time frames, links, code, dates, and
YAML frontmatter. This tool automates that mechanical check. It does not judge
style, tone, or whether a claim is true.

Errors (exit status 1):
  - direct quotations, including their quote marks
  - fenced code blocks and inline code
  - Markdown link targets and bare URLs
  - numeric values and counts, including simple number words in count phrases
  - units and time frames attached to numbers
  - full dates with a year, compared by calendar value so formats can change
  - YAML frontmatter

Warnings (exit status 0 unless --strict):
  - loose month, weekday, and time-of-day words
  - proper nouns, acronyms, and hedge words that disappeared

Added details are allowed, so extra items in the rewrite are not errors. Text
inside code, quotations, link targets, and HTML tags is protected first and is
not counted twice. Standard library only. Python 3.10 or newer.

Examples:
    python scripts/check-preservation.py draft.md rewrite.md
    python scripts/check-preservation.py before.txt after.txt --format json
    python scripts/check-preservation.py before.txt after.txt --strict
    cat rewrite.md | python scripts/check-preservation.py before.md -
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence


HARD_KINDS = (
    "frontmatter",
    "code block",
    "inline code",
    "link target",
    "quotation",
    "number",
    "unit",
    "date",
)
SOFT_KINDS = ("date or time word", "proper noun", "acronym", "hedge")
ALL_KINDS = HARD_KINDS + SOFT_KINDS

# ---------------------------------------------------------------------------
# Shared text helpers
# ---------------------------------------------------------------------------

INLINE_CODE_RE = re.compile(r"(?<!`)(`+)(?!`)([^\n]+?)(?<!`)\1(?!`)")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
HTML_TAG_RE = re.compile(r"</?[A-Za-z][^>\n]*>")
HTML_ATTR_RE = re.compile(r"\b(?:href|src)\s*=\s*(?:\"([^\"]+)\"|'([^']+)')", re.IGNORECASE)
MD_LINK_RE = re.compile(
    r"!?\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s)\n]+))(?:\s+[\"'][^\"'\n]*[\"'])?\s*\)"
)
REF_DEF_RE = re.compile(r"(?m)^[ \t]{0,3}\[[^\]\n]+\]:[ \t]*<?([^\s>]+)>?[^\n]*$")
MD_REF_LINK_RE = re.compile(r"!?\[[^\]\n]*\]\[[^\]\n]+\]")
URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>()\[\]{}\"']+")
QUOTE_PATTERNS = (
    re.compile(r'"[^"\n]{1,600}"'),
    re.compile(r"“[^”\n]{1,600}”"),
    re.compile(r"(?<![\w])'(?:[^'\n]|(?<=[A-Za-z])'(?=[A-Za-z])){1,600}'(?![\w])"),
    re.compile(r"‘[^’\n]{1,600}’"),
)


@dataclass(frozen=True)
class ProtectedItem:
    kind: str
    value: str
    display: str
    line: int
    column: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class CheckResult:
    passed: bool
    errors: tuple[ProtectedItem, ...]
    warnings: tuple[ProtectedItem, ...]
    checked: dict[str, int]

    def to_dict(self) -> dict[str, object]:
        return {
            "passed": self.passed,
            "errors": [item.to_dict() for item in self.errors],
            "warnings": [item.to_dict() for item in self.warnings],
            "summary": {
                "errors": len(self.errors),
                "warnings": len(self.warnings),
                "checked": self.checked,
            },
        }


def _normalize_text(text: str) -> str:
    return text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")


def _line_offsets(text: str) -> list[tuple[int, int, str]]:
    lines: list[tuple[int, int, str]] = []
    offset = 0
    for raw in text.splitlines(keepends=True):
        lines.append((offset, offset + len(raw), raw.rstrip("\n")))
        offset += len(raw)
    if text and (not lines or offset < len(text)):
        raw = text[offset:]
        lines.append((offset, offset + len(raw), raw.rstrip("\n")))
    return lines


def _line_col(text: str, index: int) -> tuple[int, int]:
    line = text.count("\n", 0, index) + 1
    last_newline = text.rfind("\n", 0, index)
    return line, index - last_newline


def _blank(chars: list[str], start: int, end: int) -> None:
    for index in range(start, end):
        if chars[index] != "\n":
            chars[index] = " "


def _frontmatter_span(text: str) -> tuple[int, int] | None:
    if not text.startswith("---\n"):
        return None
    for _, end, content in _line_offsets(text)[1:200]:
        if content.strip() == "---":
            return (0, end)
    return None


def _fenced_spans(text: str, skip_until: int = 0) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    fence_char: str | None = None
    fence_len = 0
    open_start = 0
    for start, end, content in _line_offsets(text):
        if end <= skip_until:
            continue
        if fence_char is None:
            match = re.match(r"^[ \t]{0,3}(`{3,}|~{3,})", content)
            if match:
                marker = match.group(1)
                fence_char = marker[0]
                fence_len = len(marker)
                open_start = start
        else:
            closing = rf"^[ \t]{{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$"
            if re.match(closing, content):
                spans.append((open_start, end))
                fence_char = None
    if fence_char is not None:
        spans.append((open_start, len(text)))
    return spans


def _mask_regex(chars: list[str], pattern: re.Pattern[str]) -> None:
    current = "".join(chars)
    spans = [(match.start(), match.end()) for match in pattern.finditer(current)]
    for start, end in spans:
        _blank(chars, start, end)


# ---------------------------------------------------------------------------
# Numbers, units, and dates
# ---------------------------------------------------------------------------

DIGIT_NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9_.])(?P<currency>[$€£])?(?P<number>\d[\d,]*(?:\.\d+)?)(?P<percent>%)?"
)
UNIT_AFTER_RE = re.compile(
    r"^[ \t-]?(?P<unit>%|percentage\s+points?\b|percent\b|milliseconds?\b|ms\b|seconds?\b|secs?\b|s\b|"
    r"minutes?\b|mins?\b|hours?\b|hrs?\b|h\b|days?\b|weeks?\b|months?\b|years?\b|"
    r"gigabytes?\b|megabytes?\b|kilobytes?\b|terabytes?\b|gb\b|mb\b|kb\b|tb\b|bytes?\b|"
    r"kilograms?\b|kg\b|milligrams?\b|mg\b|grams?\b|g\b|kilometers?\b|kilometres?\b|km\b|"
    r"miles?\b|mi\b|feet\b|foot\b|ft\b|inches?\b|inch\b|centimeters?\b|centimetres?\b|cm\b|"
    r"millimeters?\b|millimetres?\b|mm\b|meters?\b|metres?\b|m\b|"
    r"degrees?\s+celsius\b|°c\b|celsius\b|degrees?\s+fahrenheit\b|°f\b|fahrenheit\b|"
    r"dollars?\b|usd\b|euros?\b|eur\b|pounds?\s+sterling\b|gbp\b)",
    re.IGNORECASE,
)
CURRENCY_UNITS = {"$": "usd", "€": "eur", "£": "gbp"}
UNIT_ALIASES = {
    "%": "percent",
    "percent": "percent",
    "percentage point": "percent",
    "percentage points": "percent",
    "ms": "ms",
    "millisecond": "ms",
    "milliseconds": "ms",
    "s": "second",
    "sec": "second",
    "secs": "second",
    "second": "second",
    "seconds": "second",
    "min": "minute",
    "mins": "minute",
    "minute": "minute",
    "minutes": "minute",
    "h": "hour",
    "hr": "hour",
    "hrs": "hour",
    "hour": "hour",
    "hours": "hour",
    "day": "day",
    "days": "day",
    "week": "week",
    "weeks": "week",
    "month": "month",
    "months": "month",
    "year": "year",
    "years": "year",
    "kb": "kb",
    "kilobyte": "kb",
    "kilobytes": "kb",
    "mb": "mb",
    "megabyte": "mb",
    "megabytes": "mb",
    "gb": "gb",
    "gigabyte": "gb",
    "gigabytes": "gb",
    "tb": "tb",
    "terabyte": "tb",
    "terabytes": "tb",
    "byte": "byte",
    "bytes": "byte",
    "kg": "kg",
    "kilogram": "kg",
    "kilograms": "kg",
    "g": "g",
    "gram": "g",
    "grams": "g",
    "mg": "mg",
    "milligram": "mg",
    "milligrams": "mg",
    "km": "km",
    "kilometer": "km",
    "kilometers": "km",
    "kilometre": "km",
    "kilometres": "km",
    "mi": "mi",
    "mile": "mi",
    "miles": "mi",
    "ft": "ft",
    "foot": "ft",
    "feet": "ft",
    "inch": "in",
    "inches": "in",
    "cm": "cm",
    "centimeter": "cm",
    "centimeters": "cm",
    "centimetre": "cm",
    "centimetres": "cm",
    "mm": "mm",
    "millimeter": "mm",
    "millimeters": "mm",
    "millimetre": "mm",
    "millimetres": "mm",
    "m": "m",
    "meter": "m",
    "meters": "m",
    "metre": "m",
    "metres": "m",
    "°c": "degc",
    "celsius": "degc",
    "degree celsius": "degc",
    "degrees celsius": "degc",
    "°f": "degf",
    "fahrenheit": "degf",
    "degree fahrenheit": "degf",
    "degrees fahrenheit": "degf",
    "$": "usd",
    "usd": "usd",
    "dollar": "usd",
    "dollars": "usd",
    "€": "eur",
    "eur": "eur",
    "euro": "eur",
    "euros": "eur",
    "£": "gbp",
    "gbp": "gbp",
    "pound sterling": "gbp",
    "pounds sterling": "gbp",
}

NUMBER_WORDS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
    "hundred": 100,
    "dozen": 12,
    "once": 1,
    "twice": 2,
}
WORD_NUMBER_UNITS = (
    r"percentage\s+points?|percent|milliseconds?|seconds?|secs?|minutes?|mins?|hours?|hrs?|"
    r"days?|weeks?|months?|years?|gigabytes?|megabytes?|kilobytes?|terabytes?|bytes?|"
    r"kilograms?|milligrams?|grams?|kilometers?|kilometres?|miles?|feet|foot|inches?|"
    r"centimeters?|centimetres?|millimeters?|millimetres?|meters?|metres?|"
    r"degrees?\s+celsius|degrees?\s+fahrenheit|dollars?|euros?|pounds?\s+sterling|"
    r"times?|members?|attendees?|volunteers?|stores?|customers?|users?|requests?|seats?|"
    r"pages?|lines?|steps?|bars?|people|persons?|participants?|respondents?|teams?|"
    r"teammates?|partners?|items?|options?|files?|sites?|schools?|classes?|tests?|trials?|"
    r"calls?|emails?|messages?|errors?|bugs?|tickets?|orders?|words?|sentences?|paragraphs?|"
    r"sections?|chapters?|examples?|cases?|points?|reports?|interviews?"
)
WORD_NUMBER_STOPWORDS = (
    "of|the|a|an|to|and|or|but|can|will|would|could|should|is|are|was|were|for|with|from|"
    "in|on|at|by|as|that|this|it|its|their|your|our|my|his|her|them|we|you|they|i|not|no|per"
)
WORD_NUMBER_RE = re.compile(
    rf"\b(?P<word>{'|'.join(sorted(NUMBER_WORDS, key=len, reverse=True))})\b"
    rf"(?P<middle>(?:[ \t-]+(?!(?:{WORD_NUMBER_STOPWORDS})\b)[a-z][a-z-]*){{0,2}})"
    rf"[ \t-]+(?P<noun>{WORD_NUMBER_UNITS})\b",
    re.IGNORECASE,
)
MONTH_NUMBERS = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}
MONTH_NAME_PATTERN = "|".join(name.capitalize() for name in MONTH_NUMBERS)
DATE_YMD_RE = re.compile(r"\b(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})\b")
DATE_MDY_RE = re.compile(
    rf"\b(?P<month>{MONTH_NAME_PATTERN})\s+(?P<day>\d{{1,2}})(?:st|nd|rd|th)?,?\s+(?P<year>\d{{4}})\b"
)
DATE_DMY_RE = re.compile(
    rf"\b(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\s+(?P<month>{MONTH_NAME_PATTERN})\s+(?P<year>\d{{4}})\b"
)
MONTH_DAY_RE = re.compile(
    rf"\b(?:{MONTH_NAME_PATTERN}|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b"
)
TIME_WORD_RE = re.compile(r"\b(?:today|tomorrow|yesterday|noon|midnight)\b", re.IGNORECASE)
MONTH_DAY_WORDS = {
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december", "monday", "tuesday",
    "wednesday", "thursday", "friday", "saturday", "sunday",
}
HEDGE_RE = re.compile(
    r"\b(?:may|might|could|possibly|perhaps|likely|unlikely|suggests?|suggested|appears?|"
    r"appeared|seems?|seemed|probably|arguably|potentially|uncertain|unclear|estimates?|"
    r"estimated|approximately)\b"
)
PROPER_NOUN_RE = re.compile(r"(?<![A-Za-z0-9_])[A-Z][A-Za-z-]*(?:\s+[A-Z][A-Za-z-]*)*")
ACRONYM_RE = re.compile(r"\b[A-Z]{2,}\d*\b")
UNIT_ACRONYMS = {"GB", "MB", "KB", "TB", "KG", "MG", "KM", "CM", "MM", "FT", "USD", "EUR", "GBP", "MS"}


def _canonical_date(year: str, month: str, day: str) -> str | None:
    month_number = int(month) if month.isdigit() else MONTH_NUMBERS.get(month.lower())
    if month_number is None:
        return None
    try:
        value = dt.date(int(year), month_number, int(day))
    except ValueError:
        return None
    return f"date:{value.isoformat()}"


def _date_matches(text: str) -> list[tuple[int, int, str, str]]:
    """Return (start, end, canonical, display) for full dates with a year."""
    found: list[tuple[int, int, str, str]] = []
    occupied: list[tuple[int, int]] = []
    for pattern in (DATE_YMD_RE, DATE_MDY_RE, DATE_DMY_RE):
        for match in pattern.finditer(text):
            start, end = match.start(), match.end()
            if any(start < old_end and end > old_start for old_start, old_end in occupied):
                continue
            groups = match.groupdict()
            month = str(MONTH_NUMBERS.get(str(groups["month"]).lower(), "")) if pattern is not DATE_YMD_RE else groups["month"]
            canonical = _canonical_date(groups["year"], month, groups["day"])
            if canonical is None:
                continue
            occupied.append((start, end))
            found.append((start, end, canonical, match.group(0)))
    found.sort(key=lambda item: item[0])
    return found


def _normalize_number(raw: str) -> str:
    value = raw.replace(",", "")
    if "." in value:
        value = value.rstrip("0").rstrip(".") or "0"
    if value.startswith("."):
        value = "0" + value
    value = value.lstrip("0") or "0"
    if value.startswith("."):
        value = "0" + value
    return value


def _normalize_unit(raw: str) -> str | None:
    key = re.sub(r"\s+", " ", raw.strip().lower())
    if key in UNIT_ALIASES:
        return UNIT_ALIASES[key]
    if key.endswith("s") and key[:-1] in UNIT_ALIASES:
        return UNIT_ALIASES[key[:-1]]
    return None


TRIM_URL_END = ".,;:!?"


def _trim_url(url: str) -> str:
    return url.rstrip(TRIM_URL_END)


# ---------------------------------------------------------------------------
# Extraction
# ---------------------------------------------------------------------------


def _extract_items(text: str) -> dict[str, dict[str, ProtectedItem]]:
    text = _normalize_text(text)
    items: dict[str, dict[str, ProtectedItem]] = {kind: {} for kind in ALL_KINDS}

    def add(kind: str, value: str, display: str, start: int) -> None:
        if not value or value in items[kind]:
            return
        line, column = _line_col(text, start)
        items[kind][value] = ProtectedItem(kind, value, display, line, column)

    chars = list(text)

    # 1. Frontmatter and fenced code blocks.
    frontmatter = _frontmatter_span(text)
    if frontmatter:
        raw = text[frontmatter[0] : frontmatter[1]].rstrip("\n")
        canonical = "\n".join(line.rstrip() for line in raw.split("\n"))
        add("frontmatter", canonical, raw, 0)
        _blank(chars, *frontmatter)
    skip_until = frontmatter[1] if frontmatter else 0
    for start, end in _fenced_spans(text, skip_until):
        raw = text[start:end].rstrip("\n")
        add("code block", raw, raw, start)
        _blank(chars, start, end)

    # 2. Inline code.
    current = "".join(chars)
    inline_matches = list(INLINE_CODE_RE.finditer(current))
    for match in inline_matches:
        add("inline code", match.group(2), match.group(0), match.start())
    for match in inline_matches:
        _blank(chars, match.start(), match.end())

    # 3. HTML link attributes, then mask HTML so attributes are not read as quotes.
    current = "".join(chars)
    for match in HTML_ATTR_RE.finditer(current):
        target = match.group(1) or match.group(2)
        add("link target", target, target, match.start())
    _mask_regex(chars, HTML_COMMENT_RE)
    _mask_regex(chars, HTML_TAG_RE)

    # 4. Direct quotations, including their delimiters.
    for pattern in QUOTE_PATTERNS:
        current = "".join(chars)
        matches = list(pattern.finditer(current))
        for match in matches:
            raw = text[match.start() : match.end()]
            add("quotation", raw, raw, match.start())
        for match in matches:
            _blank(chars, match.start(), match.end())

    # 5. Markdown links, reference definitions, and bare URLs.
    current = "".join(chars)
    markdown_links = list(MD_LINK_RE.finditer(current))
    for match in markdown_links:
        target = match.group(1) or match.group(2)
        add("link target", target, target, match.start())
    for match in markdown_links:
        _blank(chars, match.start(), match.end())

    current = "".join(chars)
    ref_defs = list(REF_DEF_RE.finditer(current))
    for match in ref_defs:
        target = match.group(1)
        add("link target", target, target, match.start())
    for match in ref_defs:
        _blank(chars, match.start(), match.end())

    current = "".join(chars)
    bare_urls = list(URL_RE.finditer(current))
    for match in bare_urls:
        target = _trim_url(match.group(0))
        add("link target", target, target, match.start())
    for match in bare_urls:
        _blank(chars, match.start(), match.end())

    # Reference-style link IDs such as [notes][1] are labels, not counts.
    _mask_regex(chars, MD_REF_LINK_RE)

    current = "".join(chars)

    # 6. Full dates are compared as dates so 2026-12-19 and December 19, 2026
    # match each other and their digits are not counted twice.
    for start, end, canonical, display in _date_matches(current):
        add("date", canonical, display, start)
        _blank(chars, start, end)

    clean = "".join(chars)

    # 7. Digit numbers, word counts, and attached units.
    for match in DIGIT_NUMBER_RE.finditer(clean):
        raw = match.group(0)
        add("number", _normalize_number(match.group("number")), raw, match.start())
        currency = match.group("currency")
        if currency:
            add("unit", CURRENCY_UNITS[currency], currency, match.start())
        if match.group("percent"):
            add("unit", "percent", "%", match.start())
        following = clean[match.end() : match.end() + 40]
        unit_match = UNIT_AFTER_RE.match(following)
        if unit_match:
            unit_raw = unit_match.group("unit")
            canonical = _normalize_unit(unit_raw)
            if canonical:
                add("unit", canonical, unit_raw, match.start())

    for match in WORD_NUMBER_RE.finditer(clean):
        word = match.group("word").lower()
        value = str(NUMBER_WORDS[word])
        add("number", value, match.group(0), match.start())
        noun = match.group("noun")
        canonical = _normalize_unit(noun)
        if canonical:
            add("unit", canonical, noun, match.start())

    # 8. Remaining month, weekday, and time-of-day words. The month/day pattern
    # is case-sensitive so the modal verb "may" is not treated as a date.
    for pattern in (MONTH_DAY_RE, TIME_WORD_RE):
        for match in pattern.finditer(clean):
            raw = match.group(0)
            add("date or time word", raw.lower(), raw, match.start())

    # 9. Warnings: proper nouns, acronyms, and hedges.
    for match in PROPER_NOUN_RE.finditer(clean):
        raw = match.group(0)
        if len(raw) < 2 or raw.isupper() or raw == "I" or raw.lower() in MONTH_DAY_WORDS:
            continue
        before = clean[: match.start()].rstrip(" \t")
        at_boundary = not before or before.endswith(("\n", ".", "!", "?", ":", "|"))
        if at_boundary and " " not in raw:
            continue
        if raw.lower() in {"the", "this", "that", "these", "those", "there", "here", "it", "we", "you", "they"}:
            continue
        add("proper noun", raw, raw, match.start())

    for match in ACRONYM_RE.finditer(clean):
        raw = match.group(0)
        if raw in {"US", "OK"} or raw in UNIT_ACRONYMS:
            continue
        add("acronym", raw, raw, match.start())

    for match in HEDGE_RE.finditer(clean):
        raw = match.group(0)
        add("hedge", raw.lower(), raw, match.start())

    return items


# ---------------------------------------------------------------------------
# Comparison and public API
# ---------------------------------------------------------------------------


def extract_items(text: str) -> dict[str, dict[str, ProtectedItem]]:
    """Return protected items found in text, grouped by kind and canonical value."""
    return _extract_items(text)


def compare_texts(original: str, rewrite: str) -> CheckResult:
    """Check that every protected item in original also appears in rewrite."""
    before = _extract_items(original)
    after = _extract_items(rewrite)
    errors: list[ProtectedItem] = []
    warnings: list[ProtectedItem] = []
    checked: dict[str, int] = {}

    for kind in ALL_KINDS:
        if before[kind]:
            checked[kind] = len(before[kind])
        target = errors if kind in HARD_KINDS else warnings
        for value, item in before[kind].items():
            if value not in after[kind]:
                target.append(item)

    errors.sort(key=lambda item: (item.line, item.column, item.kind))
    warnings.sort(key=lambda item: (item.line, item.column, item.kind))
    return CheckResult(passed=not errors, errors=tuple(errors), warnings=tuple(warnings), checked=checked)


def render_text(result: CheckResult) -> str:
    total = sum(result.checked.values())
    lines: list[str] = []
    if result.passed:
        header = f"PASS: {total} protected item{'s' if total != 1 else ''} kept"
        if result.warnings:
            header += f", {len(result.warnings)} warning{'s' if len(result.warnings) != 1 else ''} to check"
        lines.append(header)
    else:
        lines.append(
            f"FAIL: {len(result.errors)} protected item{'s' if len(result.errors) != 1 else ''} missing from the rewrite"
            + (f" ({len(result.warnings)} warning{'s' if len(result.warnings) != 1 else ''})" if result.warnings else "")
        )

    def describe(item: ProtectedItem, label: str) -> None:
        display = item.display.replace("\n", "\\n")
        if len(display) > 120:
            display = display[:117] + "..."
        lines.append(f"  {label} {item.kind} at line {item.line}, column {item.column}: {display}")

    if result.errors:
        lines.append("")
        lines.append("Restore these items:")
        for item in result.errors:
            describe(item, "MISSING")
    if result.warnings:
        lines.append("")
        lines.append("Check these by hand (not errors unless --strict):")
        for item in result.warnings:
            describe(item, "WARNING")

    lines.append("")
    if result.checked:
        compared = ", ".join(f"{kind}: {count}" for kind, count in result.checked.items())
        lines.append(f"Compared {total} protected items ({compared}).")
    else:
        lines.append("Compared 0 protected items.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def _read_path(path: str, stdin_cache: dict[str, str]) -> tuple[str, str]:
    if path == "-":
        if "text" not in stdin_cache:
            stdin_cache["text"] = sys.stdin.read()
        return "<stdin>", stdin_cache["text"]
    file_path = Path(path)
    try:
        return str(file_path), file_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise RuntimeError(f"Cannot read {path}: {error}") from error


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Compare a rewrite with its original and fail when protected details go missing: "
            "quotations, code, links, numbers, units, dates, and frontmatter."
        ),
        epilog=(
            "Examples:\n"
            "  python scripts/check-preservation.py draft.md rewrite.md\n"
            "  python scripts/check-preservation.py before.txt after.txt --format json\n"
            "  python scripts/check-preservation.py before.txt after.txt --strict\n"
            "  cat rewrite.md | python scripts/check-preservation.py before.md -"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("original", metavar="ORIGINAL", help="Original draft path; use - for stdin")
    parser.add_argument("rewrite", metavar="REWRITE", help="Rewritten draft path; use - for stdin")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Output format (default: text)")
    parser.add_argument("--strict", action="store_true", help="Treat warnings (names, acronyms, hedges) as failures")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.original == "-" and args.rewrite == "-":
        parser.error("Read stdin for at most one of ORIGINAL or REWRITE.")

    stdin_cache: dict[str, str] = {}
    try:
        before_label, before_text = _read_path(args.original, stdin_cache)
        after_label, after_text = _read_path(args.rewrite, stdin_cache)
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 2

    result = compare_texts(before_text, after_text)
    failed = bool(result.errors) or (args.strict and bool(result.warnings))
    if args.format == "json":
        payload = result.to_dict()
        payload["before"] = before_label
        payload["after"] = after_label
        payload["strict"] = args.strict
        payload["failed"] = failed
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(render_text(result))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
