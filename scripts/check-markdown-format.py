#!/usr/bin/env python3
"""Lint Markdown for the formatting tells in Humanizer patterns 19, 20, 21, and 24.

This is a read-only companion to the Humanizer skill. It checks Markdown prose
for formatting habits that make text look machine-styled:

  P19  bold-cluster         three or more bold spans in one prose paragraph
  P19  bold-repeated-label  a bold bullet or line label repeated by the sentence
  P20  decorative-heading   emoji, hype wording, or title case in a heading
  P21  curly-quotes         curly double or single quotation marks in prose
  P24  repeated-heading     a first sentence that only repeats its heading

It reports places to review; it never edits files. Protected material is
skipped: YAML frontmatter, fenced and inline code, HTML, URLs and link targets,
blockquotes, tables, and Markdown structural lines. Style guides and deliberate
voice choices come first, so these findings are heuristics, not verdicts.

Standard library only. Python 3.10 or newer.

Examples:
    python scripts/check-markdown-format.py README.md
    python scripts/check-markdown-format.py docs/guide.md --format json
    python scripts/check-markdown-format.py --text $'## Uptime\\n\\nUptime is critical.'
    python scripts/check-markdown-format.py draft.md --code bold-cluster,curly-quotes
    python scripts/check-markdown-format.py draft.md --min-severity low --exit-zero
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Sequence


SEVERITIES = ("info", "low", "medium", "high")
SEVERITY_RANK = {name: index for index, name in enumerate(SEVERITIES)}
SEVERITY_SCORE = {"info": 0, "low": 1, "medium": 2, "high": 3}

PATTERN_NAMES = {
    19: "Bold as decoration",
    20: "Decorative headings",
    21: "Curly quotation marks",
    24: "A heading repeated in the first sentence",
}
PATTERN_SEVERITY = {19: "low", 20: "low", 21: "low", 24: "low"}
RULES: dict[str, tuple[int, str, str]] = {
    "bold-cluster": (
        19,
        "low",
        "Keep bold for definitions, steps, warnings, or labels that help scanning. Drop emphasis that singles out every noun.",
    ),
    "bold-repeated-label": (
        19,
        "low",
        "The bold label repeats at the start of the sentence or item. Drop the label or turn the labeled list into prose.",
    ),
    "decorative-heading": (
        20,
        "low",
        "Use a plain heading that helps the reader find something. Prefer sentence case unless the publication uses title case.",
    ),
    "curly-quotes": (
        21,
        "low",
        "Use the target format's quote marks in new prose. Preserve existing direct quotes exactly, including their delimiters.",
    ),
    "repeated-heading": (
        24,
        "low",
        "Cut the first sentence when it only repeats the heading. Lead with the new information instead.",
    ),
}
CODES = tuple(RULES)


@dataclass(frozen=True)
class Finding:
    pattern: int
    code: str
    name: str
    severity: str
    line: int
    column: int
    match: str
    excerpt: str
    advice: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Markdown masking
# ---------------------------------------------------------------------------

INLINE_CODE_RE = re.compile(r"(?<!`)(`+)(?!`)([^\n]+?)(?<!`)\1(?!`)")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
HTML_TAG_RE = re.compile(r"</?[A-Za-z][^>\n]*>")
MD_LINK_TARGET_RE = re.compile(
    r"\]\(\s*(?:<[^>\n]+>|[^)\s]+)(?:\s+[\"'][^\"'\n]*[\"'])?\s*\)"
)
REF_DEF_RE = re.compile(r"(?m)^[ \t]{0,3}\[[^\]\n]+\]:[^\n]*$")
URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>()\[\]{}\"']+")
BLOCKQUOTE_RE = re.compile(r"^[ \t]{0,3}>")
ATX_RE = re.compile(r"^[ \t]{0,3}(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")
SETEXT_UNDERLINE_RE = re.compile(r"^[ \t]{0,3}(?:=+|-+)[ \t]*$")
THEMATIC_RE = re.compile(r"^[ \t]{0,3}(?:(?:\*[ \t]*){3,}|(?:_[ \t]*){3,})$")
TABLE_ROW_RE = re.compile(r"^[ \t]*\|")
TABLE_SEPARATOR_RE = re.compile(r"^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*(?:\|[ \t]*:?-{3,}:?[ \t]*)+\|?[ \t]*$")
QUOTE_PATTERNS = (
    re.compile(r'"[^"\n]{1,600}"'),
    re.compile(r"“[^”\n]{1,600}”"),
    re.compile(r"(?<![\w])'(?:[^'\n]|(?<=[A-Za-z])'(?=[A-Za-z])){1,600}'(?![\w])"),
    re.compile(r"‘[^’\n]{1,600}’"),
)
CURLY_QUOTE_RE = re.compile(r"“[^”\n]{0,600}”|”[^“\n]{0,600}“|‘[^’\n]{0,600}’|[“”]")


def _line_offsets(text: str) -> list[tuple[int, int, str]]:
    lines: list[tuple[int, int, str]] = []
    offset = 0
    for raw in text.splitlines(keepends=True):
        lines.append((offset, offset + len(raw), raw.rstrip("\r\n")))
        offset += len(raw)
    if text and (not lines or offset < len(text)):
        raw = text[offset:]
        lines.append((offset, offset + len(raw), raw.rstrip("\r\n")))
    return lines


def _blank(chars: list[str], start: int, end: int) -> None:
    for index in range(start, end):
        if chars[index] not in "\r\n":
            chars[index] = " "


def _frontmatter_span(text: str) -> tuple[int, int] | None:
    if not (text.startswith("---\n") or text.startswith("---\r\n")):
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


def _mask_matches(chars: list[str], pattern: re.Pattern[str]) -> None:
    current = "".join(chars)
    spans = [(match.start(), match.end()) for match in pattern.finditer(current)]
    for start, end in spans:
        _blank(chars, start, end)


def build_base_mask(text: str) -> str:
    """Mask code, HTML, links, blockquotes, tables, and rules, but keep quotes and headings."""
    chars = list(text)
    frontmatter = _frontmatter_span(text)
    if frontmatter:
        _blank(chars, *frontmatter)
    skip_until = frontmatter[1] if frontmatter else 0
    for start, end in _fenced_spans(text, skip_until):
        _blank(chars, start, end)
    _mask_matches(chars, INLINE_CODE_RE)
    _mask_matches(chars, HTML_COMMENT_RE)
    _mask_matches(chars, HTML_TAG_RE)
    _mask_matches(chars, MD_LINK_TARGET_RE)
    _mask_matches(chars, REF_DEF_RE)
    _mask_matches(chars, URL_RE)
    for start, end, content in _line_offsets(text):
        if (
            BLOCKQUOTE_RE.match(content)
            or TABLE_ROW_RE.match(content)
            or TABLE_SEPARATOR_RE.match(content)
            or THEMATIC_RE.match(content)
            or SETEXT_UNDERLINE_RE.match(content)
        ):
            _blank(chars, start, end)
    return "".join(chars)


def build_prose_mask(base_mask: str) -> str:
    """Mask direct quotations too, so bold inside quoted material is protected."""
    chars = list(base_mask)
    for pattern in QUOTE_PATTERNS:
        _mask_matches(chars, pattern)
    return "".join(chars)


# ---------------------------------------------------------------------------
# Formatting checks
# ---------------------------------------------------------------------------

BOLD_RE = re.compile(
    r"(?<!\*)\*\*(?![\s*])([^*\n]+?)(?<![\s*])\*\*(?!\*)|"
    r"(?<!_)__(?![\s_])([^_\n]+?)(?<![\s_])__(?!_)"
)
BOLD_LABEL_RE = re.compile(
    r"^[ \t]*(?:[-*+]|\d+[.)])?[ \t]*\*\*(?P<label>[^*\n]+?)\*\*[ \t]*[:—–-]?[ \t]*(?P<rest>.*)$"
)
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]")
LEADING_ORNAMENT_RE = re.compile(r"^[ \t]*(?:\?\?|!!|！！|[→➜➡★☆•·])[ \t]*")
HYPE_HEADING_RE = re.compile(
    r"\b(?:unleash(?:ing)?|revolutionary|game[- ]chang(?:er|ing)|ultimate|supercharge(?:d|s|ing)?|unlock(?:ing)?|"
    r"transform(?:ative|ing)?|powerful|cutting[- ]edge|seamless|next[- ]level|deep\s+dive|"
    r"everything\s+you\s+need\s+to\s+know|why\s+[^.!?\n]{1,40}\s+matters|the\s+future\s+of|a\s+new\s+era|"
    r"mastering|dominating|crushing|secret(?:s)?\s+to|complete\s+guide|ultimate\s+guide)\b",
    re.IGNORECASE,
)
SMALL_TITLE_WORDS = {
    "a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "into", "nor",
    "of", "on", "onto", "or", "over", "per", "so", "the", "to", "up", "via", "with", "yet",
}
HEADING_ORDINAL_RE = re.compile(r"^(?:\d+(?:\.\d+)*|[A-Za-z])[.)]\s+")
GENERIC_HEADING_REMAINDER_RE = re.compile(
    r"^(?:(?:is|are|was|were|can\s+be|remains?|seems?)\s+)?"
    r"(?:critical|crucial|essential|vital|important|key|matters?|significant|"
    r"(?:a|an|the|our|your|their)?\s*(?:key|critical|important|major|vital|central|essential|top|high)\s+"
    r"(?:priority|concern|factor|part|issue|topic|component|aspect|element)|"
    r"something|one\s+of\s+the\s+(?:most\s+)?(?:important|critical|key)\s+(?:things|parts|factors|issues)|"
    r"easy|simple|straightforward|hard|difficult|challenging|fun|exciting|tricky|complicated|"
    r"deserves?\s+(?:attention|care|focus|thought)|needs?\s+(?:attention|care|focus|thought)|"
    r"requires?\s+(?:attention|care|focus|thought)|"
    r"plays?\s+an?\s+(?:important|critical|key|vital|central|major)\s+role|"
    r"is\s+worth\s+(?:noting|mentioning|remembering)|"
    r"(?:a|an|the)?\s*priority|"
    r"(?:a|an|the)?\s*(?:must|given|necessity|essential|requirement))$",
    re.IGNORECASE,
)


def _line_col(text: str, index: int) -> tuple[int, int]:
    line = text.count("\n", 0, index) + 1
    last_newline = text.rfind("\n", 0, index)
    return line, index - last_newline


def _excerpt(text: str, start: int, end: int, width: int = 150) -> str:
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", start)
    if line_end == -1:
        line_end = len(text)
    raw = text[line_start:line_end]
    if len(raw) <= width:
        return raw.strip()
    match_start = max(0, start - line_start)
    match_end = min(len(raw), max(match_start + 1, end - line_start))
    left = max(0, match_start - 50)
    right = min(len(raw), max(match_end + 50, left + width))
    left = max(0, min(left, right - width))
    prefix = "..." if left > 0 else ""
    suffix = "..." if right < len(raw) else ""
    return prefix + raw[left:right].strip() + suffix


def _make_finding(
    text: str,
    code: str,
    start: int,
    end: int,
    advice: str | None = None,
    match_text: str | None = None,
) -> Finding:
    pattern, severity, default_advice = RULES[code]
    line, column = _line_col(text, start)
    return Finding(
        pattern=pattern,
        code=code,
        name=PATTERN_NAMES[pattern],
        severity=severity,
        line=line,
        column=column,
        match=(match_text if match_text is not None else text[start:end]).strip(),
        excerpt=_excerpt(text, start, end),
        advice=advice or default_advice,
    )


def _bold_findings(text: str, base_mask: str, prose_mask: str) -> list[Finding]:
    findings: list[Finding] = []
    lines = _line_offsets(text)
    prose_lines = _line_offsets(prose_mask)
    group: list[tuple[int, int]] = []

    def flush_group() -> None:
        nonlocal group
        if not group:
            return
        group_start = group[0][0]
        group_end = group[-1][1]
        masked_chunk = prose_mask[group_start:group_end]
        spans: list[re.Match[str]] = []
        for span in BOLD_RE.finditer(masked_chunk):
            absolute_start = group_start + span.start()
            absolute_end = group_start + span.end()
            line_start = prose_mask.rfind("\n", 0, absolute_start) + 1
            prefix = prose_mask[line_start:absolute_start]
            line_lead = re.fullmatch(r"[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?", prefix) is not None
            inner = (span.group(1) or span.group(2) or "").strip()
            after = prose_mask[absolute_end : absolute_end + 1]
            label_like = line_lead and (
                inner.endswith((".", ":", "!", "?")) or after in {":", "："}
            )
            if not label_like:
                spans.append(span)
        if len(spans) >= 3:
            first = spans[0]
            start = group_start + first.start()
            end = group_start + first.end()
            advice = (
                f"Paragraph uses {len(spans)} inline bold spans. Keep bold for definitions, steps, warnings, or "
                "labels that help scanning; drop emphasis that singles out every noun."
            )
            findings.append(_make_finding(text, "bold-cluster", start, end, advice=advice))
        group = []

    for (start, _end, content), (_, _, prose_content) in zip(lines, prose_lines):
        is_heading = bool(ATX_RE.match(content))
        if not prose_content.strip() or is_heading:
            flush_group()
            continue
        group.append((start, _end))
        if not base_mask[start : start + len(content)].strip():
            continue
        label_match = BOLD_LABEL_RE.match(content)
        if not label_match:
            continue
        label = label_match.group("label").strip().rstrip(":：—-").strip()
        rest = label_match.group("rest").strip()
        if not label or not rest:
            continue
        rest_lower = rest.lower()
        label_lower = label.lower()
        if not rest_lower.startswith(label_lower):
            continue
        boundary = rest_lower[len(label_lower) : len(label_lower) + 1]
        if boundary and boundary.isalnum():
            continue
        bold_start = start + content.find("**")
        bold_end = start + content.find("**", bold_start - start + 2) + 2
        findings.append(_make_finding(text, "bold-repeated-label", bold_start, bold_end))
    flush_group()
    return findings


def _heading_content(content: str) -> str:
    match = ATX_RE.match(content)
    return match.group(2).strip() if match else ""


def _plain_heading(content: str) -> str:
    text = _heading_content(content)
    text = re.sub(r"[*_`~]+", "", text)
    text = EMOJI_RE.sub("", text)
    text = LEADING_ORNAMENT_RE.sub("", text)
    text = HEADING_ORDINAL_RE.sub("", text)
    text = re.sub(r"\s+", " ", text).strip(" :;-–—")
    return text


def _heading_reasons(raw_heading: str, clean_heading: str) -> list[str]:
    reasons: list[str] = []
    if EMOJI_RE.search(raw_heading) or LEADING_ORNAMENT_RE.search(raw_heading):
        reasons.append("emoji or ornamental symbols")
    if HYPE_HEADING_RE.search(clean_heading):
        reasons.append("hype wording")
    words = re.findall(r"[A-Za-z][A-Za-z'’-]*", clean_heading)
    if len(words) >= 4:
        content_words = [word for word in words[1:] if word.lower() not in SMALL_TITLE_WORDS]
        capitalized = sum(1 for word in content_words if word[0].isupper())
        if len(content_words) >= 3 and capitalized >= 3 and capitalized / len(content_words) >= 0.75:
            reasons.append("title case")
    return reasons


def _decorative_heading_findings(text: str, base_mask: str) -> list[Finding]:
    findings: list[Finding] = []
    for start, end, content in _line_offsets(text):
        if not base_mask[start:end].strip() or not ATX_RE.match(content):
            continue
        raw_heading = _heading_content(content)
        clean = _plain_heading(content)
        reasons = _heading_reasons(raw_heading, clean)
        if not reasons:
            continue
        advice = (
            f"Heading reads as decoration ({', '.join(reasons)}). Use a plain label that helps the reader find "
            "something, and prefer sentence case unless the publication uses title case."
        )
        line_start = start + (len(content) - len(content.lstrip(" \t")))
        line_end = end - (len(content) - len(content.rstrip()))
        findings.append(
            _make_finding(
                text,
                "decorative-heading",
                line_start,
                line_end,
                advice=advice,
                match_text=content.strip(),
            )
        )
    return findings


def _curly_quote_findings(text: str, base_mask: str) -> list[Finding]:
    findings: list[Finding] = []
    for match in CURLY_QUOTE_RE.finditer(base_mask):
        findings.append(
            _make_finding(
                text,
                "curly-quotes",
                match.start(),
                match.end(),
                match_text=text[match.start() : match.end()],
            )
        )
    return findings


def _repeated_heading_findings(text: str, base_mask: str) -> list[Finding]:
    findings: list[Finding] = []
    lines = _line_offsets(text)
    mask_lines = _line_offsets(base_mask)
    for index, (_, _, content) in enumerate(lines):
        if not mask_lines[index][2].strip() or not ATX_RE.match(content):
            continue
        heading = _plain_heading(content)
        if not heading:
            continue
        next_index = index + 1
        while next_index < len(lines) and not lines[next_index][2].strip():
            next_index += 1
        if next_index >= len(lines):
            continue
        next_start, _, next_content = lines[next_index]
        stripped = next_content.lstrip()
        # The first nonblank line must be ordinary prose. Protected lines are
        # blank in base_mask, so checking it also skips code, tables, and quotes.
        if not mask_lines[next_index][2].strip():
            continue
        if (
            ATX_RE.match(next_content)
            or SETEXT_UNDERLINE_RE.match(next_content)
            or THEMATIC_RE.match(next_content)
            or stripped.startswith((">", "|", "```", "~~~", "<"))
            or re.match(r"^(?:[-*+]|\d+[.)])[ \t]+", stripped)
        ):
            continue
        sentence_match = re.match(r"^[ \t]*([^.!?]+[.!?]?)", next_content)
        if not sentence_match:
            continue
        sentence = sentence_match.group(1).strip()
        sentence_lower = re.sub(r"\s+", " ", sentence).strip().lower()
        heading_lower = re.sub(r"\s+", " ", heading).strip().lower()
        if not sentence_lower.startswith(heading_lower):
            continue
        boundary = sentence_lower[len(heading_lower) : len(heading_lower) + 1]
        if boundary and boundary.isalnum():
            continue
        remainder = sentence[len(heading) :].strip().rstrip(".!?").strip()
        if remainder and not GENERIC_HEADING_REMAINDER_RE.fullmatch(remainder):
            continue
        start_at = next_start + (len(next_content) - len(stripped))
        advice = (
            f"The first sentence repeats the heading '{heading}' without adding information. "
            "Lead with the new detail instead."
        )
        findings.append(
            _make_finding(
                text,
                "repeated-heading",
                start_at,
                start_at + len(sentence),
                advice=advice,
                match_text=sentence,
            )
        )
    return findings


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def scan_markdown(text: str, *, codes: Iterable[str] | None = None) -> list[Finding]:
    """Return formatting findings for one Markdown document, sorted by position."""
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    selected = set(codes) if codes is not None else set(RULES)
    unknown = selected - set(RULES)
    if unknown:
        raise ValueError(f"Unknown code(s): {', '.join(sorted(unknown))}")

    base_mask = build_base_mask(text)
    prose_mask = build_prose_mask(base_mask)
    findings: list[Finding] = []

    if {"bold-cluster", "bold-repeated-label"} & selected:
        findings.extend(
            item
            for item in _bold_findings(text, base_mask, prose_mask)
            if item.code in selected
        )
    if "decorative-heading" in selected:
        findings.extend(_decorative_heading_findings(text, base_mask))
    if "curly-quotes" in selected:
        findings.extend(_curly_quote_findings(text, base_mask))
    if "repeated-heading" in selected:
        findings.extend(_repeated_heading_findings(text, base_mask))

    findings.sort(key=lambda item: (item.line, item.column, item.pattern, item.code))
    return findings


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


def _parse_codes(values: Sequence[str] | None) -> set[str] | None:
    if not values:
        return None
    selected: set[str] = set()
    for value in values:
        for part in value.split(","):
            part = part.strip()
            if not part:
                continue
            if part not in RULES:
                raise argparse.ArgumentTypeError(
                    f"Unknown code '{part}'. Choose from: {', '.join(CODES)}"
                )
            selected.add(part)
    return selected


def _read_source(path: str, stdin_cache: dict[str, str]) -> tuple[str, str]:
    if path == "-":
        if "text" not in stdin_cache:
            stdin_cache["text"] = sys.stdin.read()
        return "<stdin>", stdin_cache["text"]
    file_path = Path(path)
    try:
        return str(file_path), file_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise RuntimeError(f"Cannot read {path}: {error}") from error


def _summary(records: Sequence[dict[str, object]]) -> dict[str, object]:
    by_severity = {name: 0 for name in SEVERITIES}
    by_code: dict[str, int] = {}
    by_pattern: dict[str, int] = {}
    score = 0
    for record in records:
        severity = str(record["severity"])
        by_severity[severity] += 1
        score += SEVERITY_SCORE[severity]
        code = str(record["code"])
        by_code[code] = by_code.get(code, 0) + 1
        pattern_key = str(record["pattern"])
        by_pattern[pattern_key] = by_pattern.get(pattern_key, 0) + 1
    return {
        "total": len(records),
        "score": score,
        "by_severity": by_severity,
        "by_code": dict(sorted(by_code.items())),
        "by_pattern": dict(sorted(by_pattern.items(), key=lambda item: int(item[0]))),
    }


def _render_text(records: Sequence[dict[str, object]], summary: dict[str, object], sources: Sequence[str]) -> str:
    if not records:
        count = len(sources)
        return f"No Markdown formatting tells found in {count} source{'s' if count != 1 else ''}."
    lines: list[str] = []
    for record in records:
        lines.append(
            f"{record['source']}:{record['line']}:{record['column']}: "
            f"{str(record['severity']).upper()} P{record['pattern']} {record['code']} ({record['name']})"
        )
        lines.append(f"  match: {record['match']}")
        lines.append(f"  line:  {record['excerpt']}")
        lines.append(f"  fix:   {record['advice']}")
        lines.append("")
    severity = summary["by_severity"]
    severity_text = ", ".join(f"{name} {severity[name]}" for name in reversed(SEVERITIES) if severity[name])
    lines.append(
        f"{summary['total']} finding{'s' if summary['total'] != 1 else ''} in "
        f"{len(sources)} source{'s' if len(sources) != 1 else ''} ({severity_text}); score {summary['score']}"
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Lint Markdown for Humanizer's formatting tells: decorative bold, decorative headings, "
            "curly quotation marks, and first sentences that repeat their heading. Read-only."
        ),
        epilog=(
            "Codes:\n"
            "  bold-cluster         P19  three or more bold spans in one prose paragraph\n"
            "  bold-repeated-label  P19  bold label immediately repeated by the sentence\n"
            "  decorative-heading   P20  emoji, hype wording, or title case in a heading\n"
            "  curly-quotes         P21  curly double or single quotation marks in prose\n"
            "  repeated-heading     P24  first sentence only repeats the heading\n\n"
            "Examples:\n"
            "  python scripts/check-markdown-format.py README.md\n"
            "  python scripts/check-markdown-format.py docs/guide.md --format json\n"
            "  python scripts/check-markdown-format.py draft.md --code bold-cluster,curly-quotes"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("paths", nargs="*", metavar="PATH", help="Markdown files to check; use - for stdin")
    parser.add_argument("--text", help="Check this Markdown text instead of files")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Output format (default: text)")
    parser.add_argument(
        "--min-severity",
        choices=SEVERITIES[1:],
        default="low",
        help="Smallest severity to report and count toward exit status (default: low)",
    )
    parser.add_argument("--code", action="append", metavar="CODE[,CODE]", help="Check only these rule codes; repeatable")
    parser.add_argument("--exit-zero", action="store_true", help="Return 0 even when findings exist")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.text is not None and args.paths:
        parser.error("Pass files or --text, not both.")
    try:
        selected = _parse_codes(args.code)
    except argparse.ArgumentTypeError as error:
        parser.error(str(error))

    stdin_cache: dict[str, str] = {}
    if args.text is not None:
        sources = [("<text>", args.text)]
    else:
        paths = list(args.paths)
        if not paths:
            if sys.stdin.isatty():
                parser.error("Pass one or more files, --text TEXT, or pipe Markdown on stdin.")
            paths = ["-"]
        if paths.count("-") > 1:
            parser.error("Read stdin only once.")
        try:
            sources = [_read_source(path, stdin_cache) for path in paths]
        except RuntimeError as error:
            print(str(error), file=sys.stderr)
            return 2

    threshold = SEVERITY_RANK[args.min_severity]
    records: list[dict[str, object]] = []
    source_labels: list[str] = []
    for label, source_text in sources:
        source_labels.append(label)
        for finding in scan_markdown(source_text, codes=selected):
            if SEVERITY_RANK[finding.severity] < threshold:
                continue
            record = finding.to_dict()
            record["source"] = label
            records.append(record)

    summary = _summary(records)
    if args.format == "json":
        payload = {"findings": records, "summary": summary, "sources": source_labels}
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(_render_text(records, summary, source_labels))
    if records and not args.exit_zero:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
