#!/usr/bin/env python3
"""Scan English prose for the AI-writing tells listed in SKILL.md.

This is a read-only companion to the Humanizer skill. It flags likely tells with
a line and column, shows the matching text, and points back to the numbered
pattern. It never rewrites the draft and never calls a model.

The scanner uses heuristics, not proof. One watched word or punctuation mark
rarely proves much on its own, so weak patterns have a low severity. Quoted
text, blockquotes, code, link targets, URLs, YAML frontmatter, and headings are
protected by default. Pass --include-quotes to scan quotations too.

Standard library only. Python 3.10 or newer.

Examples:
    python scripts/scan-tells.py draft.md
    cat draft.md | python scripts/scan-tells.py -
    python scripts/scan-tells.py --text "It's not just fast. It's a workflow."
    python scripts/scan-tells.py draft.md --format json --min-severity medium
    python scripts/scan-tells.py draft.md --pattern 1,4,22

Exit status is 0 when no tells are found at or above the severity threshold, 1
when tells are found, and 2 when an input cannot be read.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Iterable, Sequence


SEVERITIES = ("info", "low", "medium", "high")
SEVERITY_RANK = {name: index for index, name in enumerate(SEVERITIES)}
SEVERITY_SCORE = {"info": 0, "low": 1, "medium": 2, "high": 3}

PATTERN_NAMES = {
    1: "Not X but Y",
    2: "One-line closers and dramatic fragments",
    3: "Sayings that sound deep",
    4: "Staged run-up before the point",
    5: "Arguing with no one",
    6: "Forced triads",
    7: "Repeated sentence openings",
    8: "Dashes as the universal connector",
    9: "Stacked qualifiers",
    10: "Hyphenated pairs everywhere",
    11: "Passive voice and missing subjects",
    12: "Overused AI words",
    13: "Inflated significance",
    14: "Vague connection or association",
    15: "Shallow -ing phrases",
    16: "Sales language",
    17: "Borrowed authority",
    18: "Avoiding is, are, and has",
    19: "Bold as decoration",
    20: "Decorative headings",
    21: "Curly quotation marks",
    22: "Chatbot residue",
    23: "Knowledge-limit disclaimers and guesses",
    24: "A heading repeated in the first sentence",
    25: "Writing about the document instead of its subject",
    26: "Re-explaining what the reader knows",
}

PATTERN_SEVERITY = {
    1: "high",
    2: "high",
    3: "medium",
    4: "high",
    5: "medium",
    6: "low",
    7: "medium",
    8: "medium",
    9: "low",
    10: "low",
    11: "low",
    12: "medium",
    13: "high",
    14: "low",
    15: "medium",
    16: "medium",
    17: "medium",
    18: "low",
    19: "low",
    20: "low",
    21: "low",
    22: "high",
    23: "medium",
    24: "low",
    25: "low",
    26: "medium",
}

PATTERN_ADVICE = {
    1: "Name the real contrast or drop the invented negative half.",
    2: "Cut the verdict that repeats the paragraph. End on the example, number, or consequence.",
    3: "Say what happened in plain words. Keep a metaphor only when it makes an unfamiliar idea easier to see.",
    4: "Cut the announcement and state the point. Preserve a real comparison or warning.",
    5: "Drop the objection nobody raised. Keep a tradeoff or real objection the reader faces.",
    6: "Keep three items only when each adds a distinct fact. Cut filler added to sound complete.",
    7: "Combine repeated openings or start with the action. Keep deliberate rhythm such as 'She came. She saw. She conquered.'",
    8: "Use words or punctuation to show how clauses relate. Preserve deliberate pauses, numeric ranges, and notation.",
    9: "Collapse redundant hedges. Keep the real degree of uncertainty and any legal or safety condition.",
    10: "Hyphenate compound modifiers before a noun. Leave predicate adverbs open unless a style guide or dictionary requires the hyphen.",
    11: "Name the actor when it helps the reader see who is responsible. Keep passive voice when the actor is unknown or irrelevant.",
    12: "Replace empty praise with detail. Keep precise technical terms and words the writer uses on purpose. A single match proves nothing.",
    13: "State the change and its result. Keep real awards, plans, results, and the writer's own judgment.",
    14: "Name the relationship if you know it. Keep general wording when an association is the exact finding.",
    15: "Cut the -ing clause unless it states a real consequence. Keep the difference between interpretation and fact.",
    16: "Describe what the reader will find. Keep a pitch's enthusiasm, offer, and call to action when they serve the writer's purpose.",
    17: "Name the source and what it said, or drop the appeal. Keep real publications, audience figures, and citations.",
    18: "Use is, are, or has when it carries the same meaning. Keep verbs that show a temporary role or action.",
    19: "Keep bold for definitions, steps, warnings, and labels that help scanning. Drop emphasis that singles out every noun.",
    20: "Use headings that help the reader find something. Prefer sentence case unless the publication uses title case.",
    21: "Use the target format's quote marks in new prose. Preserve existing direct quotes exactly, including their delimiters.",
    22: "Remove assistant greetings, flattery, previews, offers, and sign-offs from standalone writing. Keep genuine requests in correspondence.",
    23: "Remove comments about training limits or searches. Keep real gaps in the record, dates, and source limits that affect interpretation.",
    24: "Cut the first sentence when it only repeats the heading. Lead with the new information.",
    25: "Cut narration about the document's sections, tables, or layout unless the reader needs it to navigate or reproduce results.",
    26: "Lead with the decision or answer. Cut background the reader supplied and reasoning they already accepted.",
}


@dataclass(frozen=True)
class Finding:
    pattern: int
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
# Protected regions
# ---------------------------------------------------------------------------

INLINE_CODE_RE = re.compile(r"(?<!`)(`+)(?!`)([^\n]+?)(?<!`)\1(?!`)")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
HTML_TAG_RE = re.compile(r"</?[A-Za-z][^>\n]*>")
MD_LINK_TARGET_RE = re.compile(
    r"\]\(\s*(?:<[^>\n]+>|[^)\s]+)(?:\s+[\"'][^\"'\n]*[\"'])?\s*\)"
)
REF_DEF_RE = re.compile(r"(?m)^[ \t]{0,3}\[[^\]\n]+\]:[^\n]*$")
URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>()\[\]{}\"']+")
ATX_RE = re.compile(r"^[ \t]{0,3}(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")
SETEXT_RE = re.compile(r"^[ \t]{0,3}(?:=+|-+)[ \t]*$")
THEMATIC_RE = re.compile(r"^[ \t]{0,3}(?:(?:\*[ \t]*){3,}|(?:_[ \t]*){3,})$")
TABLE_ROW_RE = re.compile(r"^[ \t]*\|")
TABLE_SEPARATOR_RE = re.compile(r"^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*(?:\|[ \t]*:?-{3,}:?[ \t]*)+\|?[ \t]*$")
BLOCKQUOTE_RE = re.compile(r"^[ \t]{0,3}>")
QUOTE_PATTERNS = (
    re.compile(r'"[^"\n]{1,600}"'),
    re.compile(r"“[^”\n]{1,600}”"),
    re.compile(r"(?<![\w])'(?:[^'\n]|(?<=[A-Za-z])'(?=[A-Za-z])){1,600}'(?![\w])"),
    re.compile(r"‘[^’\n]{1,600}’"),
)


def _line_offsets(text: str) -> list[tuple[int, int, str, str]]:
    """Return (start, end, content_without_newline, raw_line) for each line."""
    lines: list[tuple[int, int, str, str]] = []
    offset = 0
    for raw in text.splitlines(keepends=True):
        content = raw.rstrip("\r\n")
        lines.append((offset, offset + len(raw), content, raw))
        offset += len(raw)
    if not text:
        return lines
    if not lines or offset < len(text):
        raw = text[offset:]
        lines.append((offset, offset + len(raw), raw.rstrip("\r\n"), raw))
    return lines


def _blank(chars: list[str], start: int, end: int) -> None:
    for index in range(start, end):
        if chars[index] not in "\r\n":
            chars[index] = " "


def _frontmatter_span(text: str) -> tuple[int, int] | None:
    if not (text.startswith("---\n") or text.startswith("---\r\n")):
        return None
    for line_start, line_end, content, _ in _line_offsets(text)[1:200]:
        if content.strip() == "---":
            return (0, line_end)
    return None


def _fenced_spans(text: str, skip_until: int = 0) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    fence_char: str | None = None
    fence_len = 0
    open_start = 0
    for start, end, content, _ in _line_offsets(text):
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
    for match in pattern.finditer(current):
        _blank(chars, match.start(), match.end())


def build_mask(
    text: str,
    *,
    protect_quotes: bool = True,
    protect_headings: bool = True,
    protect_blockquotes: bool = True,
) -> str:
    """Blank protected regions while keeping string length and line breaks."""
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
    for start, end, content, _ in _line_offsets(text):
        if not BLOCKQUOTE_RE.match(content):
            continue
        if protect_blockquotes:
            _blank(chars, start, end)
        else:
            prefix = re.match(r"^[ \t]{0,3}(?:>[ \t]?)+", content)
            if prefix:
                _blank(chars, start, start + prefix.end())
    if protect_quotes:
        for pattern in QUOTE_PATTERNS:
            _mask_matches(chars, pattern)
    if protect_headings:
        for start, end, content, _ in _line_offsets(text):
            if ATX_RE.match(content) or SETEXT_RE.match(content) or THEMATIC_RE.match(content):
                _blank(chars, start, end)
    for start, end, content, _ in _line_offsets(text):
        if TABLE_ROW_RE.match(content) or TABLE_SEPARATOR_RE.match(content):
            _blank(chars, start, end)
    return "".join(chars)


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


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
    pattern: int,
    severity: str,
    start: int,
    end: int,
    advice: str | None = None,
    match_text: str | None = None,
) -> Finding:
    line, column = _line_col(text, start)
    return Finding(
        pattern=pattern,
        name=PATTERN_NAMES[pattern],
        severity=severity,
        line=line,
        column=column,
        match=(match_text if match_text is not None else text[start:end]).strip(),
        excerpt=_excerpt(text, start, end),
        advice=advice or PATTERN_ADVICE[pattern],
    )


def _paragraph_spans(masked: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    start: int | None = None
    end = 0
    for line_start, line_end, content, _ in _line_offsets(masked):
        if content.strip():
            if start is None:
                start = line_start
            end = line_end
        elif start is not None:
            spans.append((start, end))
            start = None
    if start is not None:
        spans.append((start, end))
    return spans


# ---------------------------------------------------------------------------
# Pattern-specific validators
# ---------------------------------------------------------------------------

ALLOWED_HYPHENATED_PREDICATES = {"well-being", "ill-being", "well-nigh"}
ADJECTIVAL_PASSIVES = {
    "advanced",
    "allowed",
    "based",
    "born",
    "called",
    "closed",
    "committed",
    "completed",
    "concerned",
    "dedicated",
    "designed",
    "detailed",
    "established",
    "excited",
    "expected",
    "experienced",
    "finished",
    "fixed",
    "included",
    "interested",
    "intended",
    "involved",
    "known",
    "limited",
    "located",
    "married",
    "named",
    "needed",
    "opened",
    "pleased",
    "prepared",
    "qualified",
    "related",
    "required",
    "satisfied",
    "supposed",
    "supported",
    "surprised",
    "tired",
    "used",
    "worried",
}
PASSIVE_PARTICIPLE_RE = re.compile(
    r"\b(?:was|were|is|are|been|being|be|get|got)\s+([a-z]+)\b", re.IGNORECASE
)
PASSIVE_OPEN_AFTER = {"made": {"of", "from", "out of", "in", "with", "for", "to"}}
CITATION_RE = re.compile(
    r"\bet\s+al\.|doi:|https?://|arxiv|\(\s*[A-Z][A-Za-z-]+(?:\s+et\s+al\.)?,?\s*(?:19|20)\d{2}\s*\)|\(\s*(?:19|20)\d{2}\s*\)",
    re.IGNORECASE,
)
TRIAD_SUFFIX_RE = re.compile(r"(?:tion|sion|ment|ness|ity|ance|ence|ship|dom|ism)s?$", re.IGNORECASE)


def _is_nominalized_triad(match: re.Match[str], _text: str) -> bool:
    suffixes = sum(bool(TRIAD_SUFFIX_RE.search(group)) for group in match.groups())
    return suffixes >= 2


def _is_hyphenated_predicate(match: re.Match[str], _text: str) -> bool:
    words = re.findall(r"[A-Za-z]+-[A-Za-z]+", match.group(0))
    return bool(words) and words[-1].lower() not in ALLOWED_HYPHENATED_PREDICATES


def _is_likely_passive(match: re.Match[str], text: str) -> bool:
    words = PASSIVE_PARTICIPLE_RE.search(match.group(0))
    if not words:
        return False
    participle = words.group(1).lower()
    if participle in ADJECTIVAL_PASSIVES:
        return False
    following = text[match.end() : match.end() + 20].lstrip().lower()
    for preposition in PASSIVE_OPEN_AFTER.get(participle, ()):
        if following.startswith(preposition + " "):
            return False
    return True


def _is_uncited_authority(match: re.Match[str], text: str) -> bool:
    line_start = text.rfind("\n", 0, match.start()) + 1
    line_end = text.find("\n", match.end())
    if line_end == -1:
        line_end = len(text)
    return CITATION_RE.search(text[line_start:line_end]) is None


def _is_chat_greeting(match: re.Match[str], text: str) -> bool:
    before_line = text[text.rfind("\n", 0, match.start()) + 1 : match.start()]
    before_line = re.sub(r"^[ \t]{0,3}(?:>[ \t]?)+", "", before_line).rstrip(" \t")
    if before_line and not before_line.endswith((".", "!", "?")):
        return False
    after = text[match.end() : match.end() + 1]
    return after in {"!", ".", ","} or not after


# ---------------------------------------------------------------------------
# Regex rules for sentence-level patterns
# ---------------------------------------------------------------------------

RuleCheck = Callable[[re.Match[str], str], bool]


@dataclass(frozen=True)
class Rule:
    pattern: int
    regex: re.Pattern[str]
    severity: str | None = None
    advice: str | None = None
    check: RuleCheck | None = None
    overlap_ok: bool = False


def _r(
    pattern: int,
    expression: str,
    *,
    flags: int = re.IGNORECASE,
    severity: str | None = None,
    advice: str | None = None,
    check: RuleCheck | None = None,
    overlap_ok: bool = False,
) -> Rule:
    return Rule(pattern, re.compile(expression, flags), severity, advice, check, overlap_ok)


RULES: tuple[Rule, ...] = (
    # 1. Not X but Y
    _r(1, r"\bnot\s+(?:just|only|merely|simply|so much)\b[^.!?\n]{0,90}?\bbut\b[^.!?\n]{0,90}"),
    _r(
        1,
        r"\b(?:it|this|that|they)(?:'s|'re|\s+is|\s+are)\s+not\s+(?:just|only|merely|simply)\b"
        r"[^.!?\n]{0,80}[.!?]\s+(?:it|this|that|they)(?:'s|'re|\s+is|\s+are)\b[^.!?\n]{0,100}",
    ),
    _r(1, r"\bnot\s+(?:a|an|the)?\s*[a-z][\w-]*(?:\s+[a-z][\w-]*){0,4},\s*but\s+(?:a|an|the)?\s*[a-z]"),
    _r(1, r"\bless\s+\w[\w\s-]{0,30},\s*more\s+\w"),
    _r(1, r"\brather\s+than\s+simply\b"),
    _r(1, r"\bno\s+guessing\b"),
    # 2. One-line closers and dramatic fragments
    _r(
        2,
        r"\b(?:that(?:'s| is)\s+(?:the real win|the power of\b[^.!?\n]{0,60}|what really matters|"
        r"the kind of\b[^.!?\n]{0,80})|let that sink in\b|this matters because\b[^.!?\n]{0,100})",
    ),
    _r(
        2,
        r"\bNo\s+[A-Za-z][\w-]*(?:\s+[A-Za-z][\w-]*){0,2}\.\s+No\s+[A-Za-z][\w-]*(?:\s+[A-Za-z][\w-]*){0,2}\.",
        flags=0,
        severity="medium",
        advice="Two clipped 'No X. No Y.' sentences often dramatize a plain point. Put the count back with the action.",
    ),
    _r(
        2,
        r"(?m)^[ \t]*(?:overall|ultimately)\b[^.!?\n]{0,200}[.!?]?[ \t]*(?=\s*\Z)",
        flags=re.IGNORECASE | re.MULTILINE,
        severity="medium",
        advice="Cut a closing 'Overall' or 'Ultimately' verdict that restates the paragraph.",
    ),
    # 3. Sayings that sound deep
    _r(
        3,
        r"\b(?:at its core|what really matters|the deeper (?:issue|problem|truth|meaning|question|reason)|"
        r"the (?:currency|architecture|fabric|heartbeat|cornerstone|blueprint|symphony|tapestry) of|more than just a)\b",
    ),
    # 4. Staged run-up before the point
    _r(
        4,
        r"\b(?:i'?m|i am|we'?re|we are)\s+(?:thrilled|excited|delighted|proud|pleased|happy)\s+to\s+"
        r"(?:announce|share|unveil|introduce|present|reveal)\b",
    ),
    _r(4, r"\blet'?s\s+(?:dive|delve|jump|get started|explore|unpack|take a look|break (?:it|this) down)\b"),
    _r(
        4,
        r"\bhere(?:'s| is)\s+(?:the thing|what you need to know|what nobody tells you|the kicker|the catch|the truth|"
        r"the part\b)",
    ),
    _r(
        4,
        r"\bthe (?:best|worst|real|simple|hard|hardest|key|important|interesting|surprising|secret) part\s*[:?]\s*[^.!?\n]{1,80}",
    ),
    _r(
        4,
        r"\bthe (?:best|worst|hard|hardest|real|key|important|interesting|surprising) part\s+"
        r"(?:is|was|about\s+\w+\s+is)\b[^.!?\n]{0,80}",
    ),
    _r(
        4,
        r"\bthe (?:real|big|simple|hidden|key) (?:problem|issue|trick|secret|question|reason)\s*[:?]\s*[^.!?\n]{1,80}",
    ),
    _r(4, r"\bthe part (?:nobody|no one) tells you(?: about)?\b"),
    _r(4, r"\bthe part (?:worth sharing|that (?:doesn'?t|does not|matters|changes|makes))\b"),
    _r(4, r"\bwithout further ado\b"),
    # 5. Arguing with no one
    _r(5, r"\bi(?:'m| am) not saying\b"),
    _r(5, r"\bdon'?t get me wrong\b"),
    _r(5, r"\bsome (?:people )?(?:might|may|would|could|will) (?:say|argue|claim|object|tell you)\b"),
    _r(5, r"\ba tempting (?:approach|option|idea|alternative) (?:would be|is|might be)\b"),
    _r(5, r"\byou (?:might|may|could) be (?:thinking|wondering|asking)\b"),
    _r(5, r"\bone might (?:argue|think|say|ask|wonder)\b"),
    _r(5, r"\bcritics (?:might|may|will|could) (?:say|argue|claim)\b"),
    # 6. Forced triads
    _r(
        6,
        r"\b([A-Za-z][a-z-]{2,})\s*,\s*([A-Za-z][a-z-]{2,})\s*,?\s+and\s+([A-Za-z][a-z-]{2,})\b",
        flags=re.IGNORECASE,
        check=_is_nominalized_triad,
    ),
    # 9. Stacked qualifiers
    _r(
        9,
        r"\b(?:could|might|may|can|would)\s+(?:potentially|possibly|arguably|conceivably|perhaps|maybe|probably|likely)\b",
    ),
    _r(9, r"\b(?:potentially|possibly|arguably|conceivably)\s+(?:could|might|may|can|would)\b"),
    _r(9, r"\b(?:seems?|appears?)\s+to\s+(?:possibly|potentially|arguably|likely|probably|perhaps)\b"),
    # 10. Hyphenated pairs everywhere
    _r(
        10,
        r"\b(?:is|are|was|were|be|been|being|seems?|looks?|feels?|remains?|becomes?)\s+"
        r"(?:well|better|best|more|most|less|least|highly|widely|poorly|strongly|fully|partly|carefully|clearly|"
        r"easy|hard|fast|slow|real|long|short|open|close|full|half|newly|publicly|privately)-[a-z]+\b",
        check=_is_hyphenated_predicate,
    ),
    # 11. Passive voice and missing subjects
    _r(
        11,
        r"\b(?:was|were|is|are|been|being|be|get|got)\s+"
        r"(?:[a-z]+ed|written|made|done|given|taken|sent|held|built|found|known|seen|shown|told|brought|kept|left|"
        r"set|put|run|cut|read|paid|sold|won|lost|chosen|driven|spoken|rejected|submitted|issued|charged|refunded)\b"
        r"(?:\s+by\b)?",
        check=_is_likely_passive,
    ),
    # 13. Inflated significance
    _r(
        13,
        r"\b(?:marks?|represents?|signals?|ushers?\s+in|stands?\s+as|serves?\s+as)\s+(?:a|an)\s+"
        r"(?:pivotal|critical|crucial|significant|historic|monumental|transformative|defining|watershed|milestone|"
        r"turning\s+point|new\s+(?:era|chapter)|testament|major\s+milestone)\b",
    ),
    _r(
        13,
        r"\b(?:pivotal|defining|transformative|monumental|historic|watershed)\s+"
        r"(?:moment|milestone|chapter|era|shift|achievement|step|occasion)\b",
    ),
    _r(13, r"\b(?:is|are|stands? as|serves? as)\s+a\s+testament\s+to\b"),
    _r(13, r"\b(?:left|leaves?|leaving)\s+(?:an?\s+)?(?:indelible|lasting|enduring)\s+mark\b"),
    _r(13, r"\b(?:cements?|solidifies?|secures?)\s+(?:its|their|his|her)\s+(?:place|position|status|legacy|reputation)\b"),
    _r(
        13,
        r"\b(?:poised|positioned|set|ready)\s+to\s+(?:revolutionize|transform|reshape|redefine|dominate|change\s+the\s+way)\b",
    ),
    _r(13, r"\b(?:the\s+future\s+of|a\s+new\s+era\s+of|the\s+next\s+chapter\s+of|the\s+next\s+frontier\s+of)\b"),
    _r(13, r"\bthat(?:'s| is)\s+the\s+kind\s+of\b[^.!?\n]{0,100}"),
    _r(13, r"\b(?:underscores?|highlights?|demonstrates?)\s+the\s+(?:importance|power|potential|value|significance|impact)\s+of\b"),
    # 14. Vague connection or association
    _r(
        14,
        r"\b(?:is|are|was|were|been|be|becomes?|became|remains?)\s+"
        r"(?:closely\s+|widely\s+|often\s+|frequently\s+|historically\s+|long\s+)?"
        r"(?:associated|connected|linked|tied)\s+(?:with|to)\b",
    ),
    _r(14, r"\b(?:has|have|had)\s+(?:strong\s+|close\s+|deep\s+|long-standing\s+)?(?:ties|connections|links)\s+(?:to|with)\b"),
    # 15. Shallow -ing phrases
    _r(
        15,
        r",\s*(?:thereby\s+)?(?:highlighting|underscoring|reflecting|symbolizing|showcasing|emphasizing|demonstrating|"
        r"illustrating|signaling|mirroring|encapsulating|reinforcing|solidifying|cementing|representing|revealing|"
        r"suggesting|pointing\s+to|paving\s+the\s+way\s+for)\b[^.!?\n]{0,140}",
    ),
    # 16. Sales language
    _r(16, r"\bnestled\s+in\s+the\s+heart\s+of\b"),
    _r(16, r"\bin\s+the\s+heart\s+of\b"),
    _r(16, r"\b(?:breathtaking|unmatched|unrivaled|world[- ]class|best[- ]in[- ]class|one[- ]of[- ]a[- ]kind)\b"),
    _r(16, r"\bmust[- ]visit\b"),
    _r(16, r"\bgame[- ]chang(?:er|ers|ing)\b"),
    _r(16, r"\bcutting[- ]edge\b|\bstate[- ]of[- ]the[- ]art\b"),
    _r(16, r"\bseamless(?:ly)?\b"),
    _r(16, r"\belevate\s+your\b|\bunlock\s+(?:the\s+)?(?:full\s+)?potential\b"),
    _r(16, r"\btake\s+[^.!?\n]{0,40}\s+to\s+the\s+next\s+level\b"),
    _r(16, r"\bredefine\s+(?:the|what|how)\b|\brevolutioniz(?:e|es|ed|ing)\b"),
    _r(16, r"\bempower(?:s|ing)?\s+(?:you|teams|businesses|users|organizations)\b"),
    _r(16, r"\b(?:look\s+no\s+further|unforgettable|stunning|exquisite|premier\s+destination|don'?t\s+miss|limited[- ]time|exclusive\s+offer)\b"),
    _r(16, r"\b(?:transform\s+your|indulge\s+in)\b"),
    # 17. Borrowed authority
    _r(
        17,
        r"\b(?:industry\s+|leading\s+|top\s+|medical\s+|health\s+|financial\s+|tech\s+)?experts\s+"
        r"(?:say|says|agree|agrees|believe|believes|recommend|recommends|warn|warns|suggest|suggests|note|notes)\b",
        check=_is_uncited_authority,
    ),
    _r(17, r"\baccording\s+to\s+(?:industry\s+)?(?:experts|analysts|researchers|authorities|specialists)\b", check=_is_uncited_authority),
    _r(
        17,
        r"\b(?:studies|research|science)\s+(?:show|shows|suggest|suggests|prove|proves|confirm|confirms|indicate|indicates)\b",
        check=_is_uncited_authority,
    ),
    _r(17, r"\b(?:studies|research)\s+have\s+(?:shown|suggested|found|proven|confirmed|indicated)\b", check=_is_uncited_authority),
    _r(17, r"\b(?:it\s+is|it's)\s+(?:widely\s+)?(?:known|accepted|believed|understood|recognized)\s+that\b", check=_is_uncited_authority),
    _r(17, r"\b(?:leading|top|renowned|world[- ]renowned|trusted)\s+(?:experts|authorities|professionals|voices|thought\s+leaders|minds)\b"),
    _r(17, r"\b(?:everyone|everybody)\s+knows\b|\bthought\s+leaders\s+(?:agree|say|believe|suggest)\b"),
    # 18. Avoiding is, are, and has
    _r(18, r"\b(?:serves?|served|serving|stands?|stood|standing)\s+as\s+(?:a|an|the)\b"),
    _r(18, r"\bboasts?\b|\bboasted\b|\bboasting\b"),
    _r(
        18,
        r"\bfeatures?\s+(?:a|an|the|built-in|advanced|powerful|comprehensive|robust|seamless|intuitive|wide|rich|diverse|"
        r"multiple|several|cutting-edge|state-of-the-art|unique|key|new)\b",
    ),
    _r(18, r"\b(?:acts?|functions?|operates?)\s+as\s+(?:a|an|the)\b"),
    # 22. Chatbot residue
    _r(22, r"\b(?:great|excellent|good|fantastic|wonderful)\s+question\b", check=_is_chat_greeting),
    _r(22, r"\byou(?:'re| are)\s+absolutely\s+right\b"),
    _r(22, r"\bi\s+hope\s+(?:this|that)\s+helps\b|\bhope\s+(?:this|that)\s+helps\b"),
    _r(22, r"\blet\s+me\s+know\s+if\s+you(?:'d| would)\s+(?:like|want)\s+(?:a\s+deeper\s+dive|more\s+details?|more\s+information|me\s+to\s+[^.!?\n]{1,60})\b"),
    _r(22, r"\blet\s+me\s+know\s+if\s+you\s+(?:have\s+any\s+(?:other|further|more|additional)\s+questions|need\s+anything\s+else)\b"),
    _r(22, r"\b(?:want\s+me\s+to|would\s+you\s+like\s+me\s+to)\s+(?:go\s+deeper|elaborate|expand|dive\s+deeper|walk\s+you\s+through|explain\s+further|break\s+(?:that|this|it)\s+down)\b[^.!?\n]{0,20}\?"),
    _r(22, r"\bis\s+there\s+anything\s+else\s+i\s+can\s+help(?:\s+you)?\s+with\b"),
    _r(22, r"\bfeel\s+free\s+to\s+(?:ask|reach\s+out)(?:\s+(?:me\s+)?(?:if\s+you\s+(?:have|need)\s+[^.!?\n]{1,50}|any\s*time))?[.!]"),
    _r(22, r"\bhere(?:'s| is)\s+(?:a|the)\s+(?:quick\s+|brief\s+)?(?:summary|overview|breakdown|recap)(?:\s+of\s+[^.!?\n]{1,60})?[.!]"),
    _r(22, r"\bcertainly[!.]"),
    _r(22, r"\b(?:i(?:'d| would)\s+be\s+(?:happy|glad)|i(?:'m| am)\s+(?:happy|glad)|happy|glad)\s+to\s+help(?:\s+(?:you\s+)?with\s+(?:that|this))?[!.]"),
    # 23. Knowledge-limit disclaimers and guesses
    _r(23, r"\bas\s+an\s+ai(?:\s+language\s+model)?\b|\bi(?:'m| am)\s+(?:just\s+)?an\s+ai\b"),
    _r(23, r"\bmy\s+(?:training|knowledge)\s+(?:data\s+)?(?:cutoff|cut-off)\b|\bas\s+of\s+my\s+(?:last|knowledge)\s+(?:update|training)\b"),
    _r(23, r"\bi\s+(?:don'?t|do\s+not)\s+have\s+access\s+to\s+(?:real-time|current|live|up-to-date|browsing)\b"),
    _r(23, r"\bi\s+(?:cannot|can'?t|am\s+unable\s+to)\s+(?:browse|access|verify|provide\s+real-time)\b"),
    _r(23, r"\bbased\s+on\s+(?:the\s+)?(?:available|provided)\s+information\b"),
    _r(
        23,
        r"\b(?:little|nothing)\s+is\s+(?:publicly\s+)?(?:known|available|documented)\s+about\b[^.!?\n]{0,100}?"
        r"\b(?:suggesting|implying|which\s+suggests|hinting)\b",
    ),
    _r(
        23,
        r"\b(?:it\s+is|it's|information\s+about\s+[^.!?\n]{1,50}\s+is)\s+(?:unclear|unknown|not\s+publicly\s+available|not\s+known)\b"
        r"[^.!?\n]{0,80}\b(?:suggesting|implying|which\s+suggests|hinting)\b",
    ),
    # 25. Writing about the document instead of its subject
    _r(
        25,
        r"\bthe\s+(?:table|chart|figure|graph|diagram|list|section|following)\s+(?:below|above)\s+"
        r"(?:shows?|compares?|lists?|summarizes?|outlines?|details?|illustrates?)\b",
    ),
    _r(
        25,
        r"\bthis\s+(?:article|post|section|guide|document|report|essay)\s+(?:will\s+)?"
        r"(?:explore|cover|discuss|examine|delve|walk\s+through|look\s+at|outline|summarize)\b",
    ),
    _r(25, r"\bin\s+this\s+(?:article|post|section|guide|document|report|essay)\b"),
    _r(25, r"\b(?:was|were|is|are)\s+(?:added|included|updated)\s+to\s+replace\b"),
    _r(25, r"\b(?:compiled|drawn|sourced|adapted|pulled)\s+from\b"),
    _r(25, r"\bas\s+(?:shown|seen|listed|described|mentioned)\s+(?:below|above|earlier)\b"),
    # 26. Re-explaining what the reader knows
    _r(
        26,
        r"\bas\s+(?:you\s+know|you\s+may\s+know|we\s+(?:discussed|agreed|established|already\s+know|mentioned)|"
        r"previously\s+(?:discussed|mentioned|agreed)|mentioned\s+(?:earlier|above|before))\b",
    ),
    _r(26, r"\bas\s+you(?:'ve|\s+have)?\s+(?:likely\s+)?(?:seen|noticed|heard)\b"),
    _r(26, r"\b(?:to\s+reiterate|to\s+recap|as\s+previously\s+mentioned|per\s+our\s+(?:earlier|previous|last)\s+(?:conversation|discussion|email))\b"),
    _r(26, r"\bwe\s+(?:already\s+)?(?:agreed|established|discussed)\s+(?:that|earlier|before)\b"),
)


# ---------------------------------------------------------------------------
# Rule groups that need paragraph context
# ---------------------------------------------------------------------------

WATCHED_WORDS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("additionally", re.compile(r"\badditionally\b", re.IGNORECASE)),
    ("crucial", re.compile(r"\bcrucial(?:ly)?\b", re.IGNORECASE)),
    ("delve", re.compile(r"\bdelv(?:e|es|ed|ing)\b", re.IGNORECASE)),
    ("enduring", re.compile(r"\benduring\b", re.IGNORECASE)),
    ("intricate", re.compile(r"\bintricate(?:ly)?\b", re.IGNORECASE)),
    ("landscape", re.compile(r"\blandscape\b", re.IGNORECASE)),
    ("meaningful", re.compile(r"\bmeaningful(?:ly)?\b", re.IGNORECASE)),
    ("pivotal", re.compile(r"\bpivotal\b", re.IGNORECASE)),
    (
        "quietly",
        re.compile(
            r"\bquietly\s+(?:changed|revolutionized|transformed|reshaped|became|emerged|built|launched|redefined|"
            r"amassed|dominated|grew|confident|powerful|one of|the most|responsible|shaping|shaped|driving|drove|"
            r"rebuilding|rebuilt|revolutionising|revolutionizing|transforming|reshaping)\b",
            re.IGNORECASE,
        ),
    ),
    ("robust", re.compile(r"\brobust(?:ly|ness)?\b", re.IGNORECASE)),
    ("showcase", re.compile(r"\bshowcas(?:e|es|ed|ing)\b", re.IGNORECASE)),
    ("tapestry", re.compile(r"\btapestr(?:y|ies)\b", re.IGNORECASE)),
    ("testament", re.compile(r"\btestament\b", re.IGNORECASE)),
    ("underscore", re.compile(r"\bunderscor(?:e|es|ed|ing)\b", re.IGNORECASE)),
    ("leverage", re.compile(r"\bleverag(?:e|es|ed|ing)\b", re.IGNORECASE)),
    ("transformative", re.compile(r"\btransformative\b", re.IGNORECASE)),
    ("game-changer", re.compile(r"\bgame[- ]chang(?:er|ers|ing)\b", re.IGNORECASE)),
    (
        "unlock",
        re.compile(
            r"\bunlock(?:s|ed|ing)?\s+(?:(?:the|new|full|your|its|their)\s+){0,2}"
            r"(?:potential|value|growth|insights?|possibilities|opportunities|efficiency|productivity|innovation|success)\b",
            re.IGNORECASE,
        ),
    ),
    ("empower", re.compile(r"\bempower(?:s|ed|ing)?\b", re.IGNORECASE)),
    ("elevate", re.compile(r"\belevat(?:e|es|ed|ing)\b", re.IGNORECASE)),
    ("foster", re.compile(r"\bfoster(?:s|ed|ing)?\b", re.IGNORECASE)),
    ("realm", re.compile(r"\brealm\b", re.IGNORECASE)),
    ("myriad", re.compile(r"\bmyriad\b", re.IGNORECASE)),
    ("multifaceted", re.compile(r"\bmultifaceted\b", re.IGNORECASE)),
    ("holistic", re.compile(r"\bholistic\b", re.IGNORECASE)),
    ("synergy", re.compile(r"\bsynerg(?:y|ies|istic)\b", re.IGNORECASE)),
    ("paradigm", re.compile(r"\bparadigm(?:s|atic)?\b", re.IGNORECASE)),
    ("profound", re.compile(r"\bprofound(?:ly)?\b", re.IGNORECASE)),
    ("meticulous", re.compile(r"\bmeticulous(?:ly)?\b", re.IGNORECASE)),
    (
        "navigate",
        re.compile(
            r"\bnavigat(?:e|es|ed|ing)\s+(?:the|this|these|a|an|complex|changing|evolving|new|digital|modern|"
            r"regulatory|uncertain|landscape|world)\b",
            re.IGNORECASE,
        ),
    ),
)

DASH_RE = re.compile(
    r"(?<=[ \t])[—–-](?=[ \t])|(?<=[ \t])--(?=[ \t])|(?<=[A-Za-z])[—–](?=[A-Za-z])|"
    r"(?<=[A-Za-z0-9])[—–](?=[A-Za-z0-9])"
)
SENTENCE_RE = re.compile(r"[^\s][^.!?]*(?:[.!?]+|$)")
OPENING_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’-]*")


def _repeated_opening_findings(text: str, masked: str) -> list[Finding]:
    findings: list[Finding] = []
    for para_start, para_end in _paragraph_spans(masked):
        sentences = list(SENTENCE_RE.finditer(masked, para_start, para_end))
        openings: list[tuple[str, str] | None] = []
        for sentence in sentences:
            words = OPENING_WORD_RE.findall(sentence.group(0))[:2]
            openings.append(tuple(word.lower() for word in words) if len(words) == 2 else None)
        index = 0
        while index + 1 < len(sentences):
            key = openings[index]
            if key is None or key != openings[index + 1]:
                index += 1
                continue
            last = index + 1
            while last + 1 < len(sentences) and openings[last + 1] == key:
                last += 1
            start = sentences[index].start()
            end = sentences[last].end()
            findings.append(_make_finding(text, 7, PATTERN_SEVERITY[7], start, end))
            index = last + 1
    return findings


def _dash_findings(text: str, masked: str) -> list[Finding]:
    findings: list[Finding] = []
    for para_start, para_end in _paragraph_spans(masked):
        dashes: list[re.Match[str]] = []
        for match in DASH_RE.finditer(masked, para_start, para_end):
            token = match.group(0)
            if token in "—–":
                before = text[match.start() - 1]
                after = text[match.end()]
                if before.isdigit() and after.isdigit():
                    continue
            dashes.append(match)
        if len(dashes) < 2:
            continue
        first = dashes[0]
        advice = (
            f"{len(dashes)} clause dashes in one paragraph. Use words or punctuation to show how clauses relate. "
            "Keep deliberate pauses, numeric ranges, and established notation."
        )
        findings.append(
            _make_finding(text, 8, PATTERN_SEVERITY[8], first.start(), first.end(), advice=advice, match_text=first.group(0))
        )
    return findings


def _watched_word_findings(text: str, masked: str) -> list[Finding]:
    findings: list[Finding] = []
    for para_start, para_end in _paragraph_spans(masked):
        hits: list[tuple[str, re.Match[str]]] = []
        for word, pattern in WATCHED_WORDS:
            match = pattern.search(masked, para_start, para_end)
            if match:
                hits.append((word, match))
        if not hits:
            continue
        hits.sort(key=lambda item: item[1].start())
        distinct = [word for word, _ in hits]
        if len(distinct) > 1:
            severity = "medium"
            advice = (
                f"{len(distinct)} watched words share one paragraph ({', '.join(distinct)}). "
                "Replace empty praise or filler with detail. Keep precise technical terms and words the writer likes."
            )
        else:
            severity = "low"
            advice = PATTERN_ADVICE[12]
        for word, match in hits:
            findings.append(
                _make_finding(
                    text,
                    12,
                    severity,
                    match.start(),
                    match.end(),
                    advice=f"'{word}': {advice}",
                    match_text=match.group(0),
                )
            )
    return findings


# ---------------------------------------------------------------------------
# Markdown formatting patterns
# ---------------------------------------------------------------------------

BOLD_RE = re.compile(
    r"(?<!\*)\*\*(?![\s*])([^*\n]+?)(?<![\s*])\*\*(?!\*)|"
    r"(?<!_)__(?![\s_])([^_\n]+?)(?<![\s_])__(?!_)"
)
BULLET_LABEL_RE = re.compile(
    r"^[ \t]*(?:[-*+]|\d+[.)])[ \t]+\*\*(?P<label>[^*\n]+?)\*\*[ \t]*:?[ \t]*(?P<rest>.*)$"
)
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]")
LEADING_QUESTION_MARKS_RE = re.compile(r"^[ \t]*(?:\?\?|!!|！！)[ \t]+")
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
CURLY_QUOTE_RE = re.compile(r"“[^”\n]{0,600}”|”[^“\n]{0,600}“|‘[^’\n]{0,600}’|[“”]")


def _format_mask(text: str, *, include_quotes: bool) -> str:
    return build_mask(
        text,
        protect_quotes=not include_quotes,
        protect_headings=False,
        protect_blockquotes=not include_quotes,
    )


def _bold_findings(text: str, mask: str) -> list[Finding]:
    findings: list[Finding] = []
    lines = _line_offsets(text)
    mask_lines = _line_offsets(mask)
    group: list[tuple[int, int, str]] = []

    def flush() -> None:
        nonlocal group
        if not group:
            return
        group_start = group[0][0]
        group_end = group[-1][1]
        mask_chunk = mask[group_start:group_end]
        spans = list(BOLD_RE.finditer(mask_chunk))
        if len(spans) >= 3:
            first = spans[0]
            start = group_start + first.start()
            end = group_start + first.end()
            advice = (
                f"Paragraph uses {len(spans)} bold spans. Keep bold for definitions, steps, warnings, or labels "
                "that help scanning; drop emphasis that singles out every noun."
            )
            findings.append(_make_finding(text, 19, PATTERN_SEVERITY[19], start, end, advice=advice))
        group = []

    for (start, end, content, _), (_, _, masked_content, _) in zip(lines, mask_lines):
        is_heading = bool(ATX_RE.match(content)) or bool(SETEXT_RE.match(content))
        is_table = content.lstrip().startswith("|")
        if not masked_content.strip() or is_heading or is_table:
            flush()
            continue
        group.append((start, end, content))
        bullet = BULLET_LABEL_RE.match(content)
        if bullet:
            label = bullet.group("label").strip().rstrip(":：—-").strip()
            rest = bullet.group("rest").strip()
            if label and rest:
                rest_words = re.match(r"[\w'’-]+(?:\s+[\w'’-]+){0,6}", rest)
                phrase = rest_words.group(0) if rest_words else ""
                if phrase.lower().startswith(label.lower()) and (
                    len(phrase) == len(label) or not phrase[len(label)].isalnum()
                ):
                    bold_start = start + content.find("**")
                    bold_end = start + content.find("**", bold_start - start + 2) + 2
                    advice = (
                        "The bold label repeats at the start of the item. Drop the label or turn the list into prose."
                    )
                    findings.append(
                        _make_finding(
                            text,
                            19,
                            PATTERN_SEVERITY[19],
                            bold_start,
                            bold_end,
                            advice=advice,
                        )
                    )
    flush()
    return findings


def _heading_text(content: str) -> str:
    match = ATX_RE.match(content)
    if not match:
        return ""
    return match.group(2).strip()


def _plain_heading(content: str) -> str:
    text = _heading_text(content)
    text = re.sub(r"[*_`~]+", "", text)
    text = EMOJI_RE.sub("", text)
    text = LEADING_QUESTION_MARKS_RE.sub("", text)
    text = HEADING_ORDINAL_RE.sub("", text)
    text = re.sub(r"\s+", " ", text).strip(" :;-–—")
    return text


def _decorative_heading_findings(text: str, mask: str) -> list[Finding]:
    findings: list[Finding] = []
    for (start, end, content, _), (_, _, masked_content, _) in zip(_line_offsets(text), _line_offsets(mask)):
        if not masked_content.strip():
            continue
        match = ATX_RE.match(content)
        if not match:
            continue
        raw_heading = _heading_text(content)
        clean = _plain_heading(content)
        reasons: list[str] = []
        if EMOJI_RE.search(raw_heading) or LEADING_QUESTION_MARKS_RE.search(raw_heading):
            reasons.append("emoji or ornamental symbols")
        if HYPE_HEADING_RE.search(clean):
            reasons.append("hype wording")
        words = re.findall(r"[A-Za-z][A-Za-z'’-]*", clean)
        if len(words) >= 4:
            content_words = [word for word in words[1:] if word.lower() not in SMALL_TITLE_WORDS]
            capitalized = sum(1 for word in content_words if word[0].isupper())
            if len(content_words) >= 3 and capitalized >= 3 and capitalized / len(content_words) >= 0.75:
                reasons.append("title case")
        if not reasons:
            continue
        advice = (
            f"Heading reads as decoration ({', '.join(reasons)}). Use a plain label that helps the reader find "
            "something, and prefer sentence case unless the publication uses title case."
        )
        line_start = start + (len(content) - len(content.lstrip(" \t")))
        findings.append(
            _make_finding(
                text,
                20,
                PATTERN_SEVERITY[20],
                line_start,
                end - (len(content) - len(content.rstrip())),
                advice=advice,
                match_text=content.strip(),
            )
        )
    return findings


def _curly_quote_findings(text: str, *, include_quotes: bool) -> list[Finding]:
    scan_mask = build_mask(
        text,
        protect_quotes=False,
        protect_headings=False,
        protect_blockquotes=not include_quotes,
    )
    findings: list[Finding] = []
    for match in CURLY_QUOTE_RE.finditer(scan_mask):
        findings.append(
            _make_finding(
                text,
                21,
                PATTERN_SEVERITY[21],
                match.start(),
                match.end(),
                match_text=text[match.start() : match.end()],
            )
        )
    return findings


def _repeated_heading_findings(text: str, mask: str) -> list[Finding]:
    findings: list[Finding] = []
    lines = _line_offsets(text)
    mask_lines = _line_offsets(mask)
    for index, ((start, end, content, _), (_, _, masked_content, _)) in enumerate(zip(lines, mask_lines)):
        if not masked_content.strip() or not ATX_RE.match(content):
            continue
        heading = _plain_heading(content)
        if not heading:
            continue
        next_index = index + 1
        while next_index < len(lines) and not lines[next_index][2].strip():
            next_index += 1
        if next_index >= len(lines):
            continue
        next_start, _, next_content, _ = lines[next_index]
        stripped = next_content.lstrip()
        if (
            ATX_RE.match(next_content)
            or SETEXT_RE.match(next_content)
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
        if not remainder or GENERIC_HEADING_REMAINDER_RE.fullmatch(remainder):
            start_at = next_start + (len(next_content) - len(stripped))
            findings.append(
                _make_finding(
                    text,
                    24,
                    PATTERN_SEVERITY[24],
                    start_at,
                    start_at + len(sentence),
                    advice=(
                        f"The first sentence repeats the heading '{heading}' without adding information. "
                        "Lead with the new detail instead."
                    ),
                    match_text=sentence,
                )
            )
    return findings


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def scan_text(
    text: str,
    *,
    include_quotes: bool = False,
    patterns: Iterable[int] | None = None,
) -> list[Finding]:
    """Return findings for one draft, sorted by line, column, and pattern."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    selected = set(patterns) if patterns is not None else set(PATTERN_NAMES)

    prose_mask = build_mask(
        text,
        protect_quotes=not include_quotes,
        protect_headings=True,
        protect_blockquotes=not include_quotes,
    )
    findings: list[Finding] = []

    overlaps: dict[int, list[tuple[int, int]]] = {}
    for rule in RULES:
        if rule.pattern not in selected:
            continue
        severity = rule.severity or PATTERN_SEVERITY[rule.pattern]
        advice = rule.advice or PATTERN_ADVICE[rule.pattern]
        seen = overlaps.setdefault(rule.pattern, [])
        for match in rule.regex.finditer(prose_mask):
            if match.end() <= match.start() or not match.group(0).strip():
                continue
            if rule.check is not None and not rule.check(match, text):
                continue
            start, end = match.start(), match.end()
            if any(start < old_end and end > old_start for old_start, old_end in seen):
                continue
            seen.append((start, end))
            findings.append(
                _make_finding(
                    text,
                    rule.pattern,
                    severity,
                    start,
                    end,
                    advice=advice,
                    match_text=text[start:end],
                )
            )

    if 7 in selected:
        findings.extend(_repeated_opening_findings(text, prose_mask))
    if 8 in selected:
        findings.extend(_dash_findings(text, prose_mask))
    if 12 in selected:
        findings.extend(_watched_word_findings(text, prose_mask))
    if 21 in selected:
        findings.extend(_curly_quote_findings(text, include_quotes=include_quotes))

    format_mask = _format_mask(text, include_quotes=include_quotes)
    if 19 in selected:
        findings.extend(_bold_findings(text, format_mask))
    if 20 in selected:
        findings.extend(_decorative_heading_findings(text, format_mask))
    if 24 in selected:
        findings.extend(_repeated_heading_findings(text, format_mask))

    findings.sort(key=lambda item: (item.line, item.column, item.pattern, item.match))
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


def _parse_patterns(values: Sequence[str] | None) -> set[int] | None:
    if not values:
        return None
    selected: set[int] = set()
    for value in values:
        for part in value.split(","):
            part = part.strip()
            if not part:
                continue
            try:
                number = int(part)
            except ValueError as error:
                raise argparse.ArgumentTypeError(f"Invalid pattern number: {part}") from error
            if number not in PATTERN_NAMES:
                raise argparse.ArgumentTypeError(f"Pattern number must be from 1 to {len(PATTERN_NAMES)}: {number}")
            selected.add(number)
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
    by_pattern: dict[str, int] = {}
    score = 0
    for record in records:
        severity = str(record["severity"])
        by_severity[severity] += 1
        score += SEVERITY_SCORE[severity]
        pattern_key = str(record["pattern"])
        by_pattern[pattern_key] = by_pattern.get(pattern_key, 0) + 1
    return {
        "total": len(records),
        "score": score,
        "by_severity": by_severity,
        "by_pattern": dict(sorted(by_pattern.items(), key=lambda item: int(item[0]))),
    }


def _render_text(records: Sequence[dict[str, object]], summary: dict[str, object], sources: Sequence[str]) -> str:
    if not records:
        count = len(sources)
        return f"No AI-writing tells found in {count} source{'s' if count != 1 else ''}."
    lines: list[str] = []
    for record in records:
        lines.append(
            f"{record['source']}:{record['line']}:{record['column']}: "
            f"{str(record['severity']).upper()} P{record['pattern']} {record['name']}"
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
            "Scan English prose for AI-writing tells from Humanizer's 26 patterns. "
            "Read-only: this tool flags text and never rewrites it."
        ),
        epilog=(
            "Examples:\n"
            "  python scripts/scan-tells.py draft.md\n"
            "  python scripts/scan-tells.py --text \"It's not just fast. It's a workflow.\"\n"
            "  python scripts/scan-tells.py draft.md --format json --min-severity medium\n"
            "  python scripts/scan-tells.py draft.md --pattern 1,4,22"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("paths", nargs="*", metavar="PATH", help="Markdown or text files to scan; use - for stdin")
    parser.add_argument("--text", help="Scan this text instead of files")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Output format (default: text)")
    parser.add_argument(
        "--min-severity",
        choices=SEVERITIES[1:],
        default="low",
        help="Smallest severity to report and count toward the exit status (default: low)",
    )
    parser.add_argument("--pattern", action="append", metavar="N[,N]", help="Scan only these pattern numbers; repeatable")
    parser.add_argument("--include-quotes", action="store_true", help="Also scan blockquotes and quoted text")
    parser.add_argument("--exit-zero", action="store_true", help="Return 0 even when tells are found")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.text is not None and args.paths:
        parser.error("Pass files or --text, not both.")
    try:
        selected = _parse_patterns(args.pattern)
    except argparse.ArgumentTypeError as error:
        parser.error(str(error))

    inputs: list[str]
    stdin_cache: dict[str, str] = {}
    if args.text is not None:
        sources = [("<text>", args.text)]
    else:
        inputs = list(args.paths)
        if not inputs:
            if sys.stdin.isatty():
                parser.error("Pass one or more files, --text TEXT, or pipe text on stdin.")
            inputs = ["-"]
        if inputs.count("-") > 1:
            parser.error("Read stdin only once.")
        try:
            sources = [_read_source(path, stdin_cache) for path in inputs]
        except RuntimeError as error:
            print(str(error), file=sys.stderr)
            return 2

    threshold = SEVERITY_RANK[args.min_severity]
    records: list[dict[str, object]] = []
    source_labels: list[str] = []
    for label, source_text in sources:
        source_labels.append(label)
        for finding in scan_text(source_text, include_quotes=args.include_quotes, patterns=selected):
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
