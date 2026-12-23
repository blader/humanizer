#!/usr/bin/env python3
"""Remove chatbot wrappers left in standalone writing (Humanizer pattern 22).

This is a conservative rewriter for the sentences that assistants wrap around
answers, such as "Great question!", "Here's a summary.", "I hope this helps!",
and "Let me know if you'd like a deeper dive." It removes only whole sentences
from a known list. Genuine requests such as "Let me know by noon if you can
cover the shift." and "Want me to send the report by Friday?" stay untouched.

Protected material is never edited: YAML frontmatter, fenced and inline code,
blockquotes, HTML comments and tags, URLs and link targets, headings, tables,
and direct quotations. Line endings, BOMs, and trailing newlines are preserved.

Modes:
  default   Print the cleaned text for one file, --text, or stdin.
  --check   Print a report and exit 1 if any wrapper would be removed.
  --write   Edit files in place and print a report.
  --format json  Emit a machine-readable report (or object in default mode).

Standard library only. Python 3.10 or newer.

Examples:
    python scripts/clean-chat-residue.py draft.md
    python scripts/clean-chat-residue.py draft.md --check
    python scripts/clean-chat-residue.py draft.md --write
    python scripts/clean-chat-residue.py --text "Great question! The shop opens Friday. I hope this helps!"
    python scripts/clean-chat-residue.py draft.md --check --format json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence


# ---------------------------------------------------------------------------
# Wrapper sentences (pattern 22)
# ---------------------------------------------------------------------------

ASSISTANT_ACTIONS = (
    r"go\s+deeper|elaborate|expand|dive\s+deeper|walk\s+you\s+through|"
    r"explain\s+(?:further|that|this|it)|break\s+(?:that|this|it)\s+down|"
    r"keep\s+going|continue|show\s+(?:you\s+)?an?\s+example|provide\s+(?:an?\s+)?example|"
    r"clarify|adjust|change|revise|rewrite|shorten|summarize|add|remove|try\s+again"
)

WRAPPER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    # Greetings and flattery.
    ("greeting", re.compile(r"(?:great|excellent|good|fantastic|wonderful)\s+question[!.]", re.IGNORECASE)),
    ("flattery", re.compile(r"you(?:'re|\s+are)\s+absolutely\s+right[!.]", re.IGNORECASE)),
    ("greeting", re.compile(r"certainly[!.]", re.IGNORECASE)),
    # Helper offers and sign-offs.
    (
        "helper offer",
        re.compile(
            r"(?:i(?:'d|\s+would)\s+be\s+(?:happy|glad)|i(?:'m|\s+am)\s+(?:happy|glad)|happy|glad)\s+"
            r"to\s+help(?:\s+(?:you\s+)?with\s+(?:that|this))?[!.]",
            re.IGNORECASE,
        ),
    ),
    (
        "helper offer",
        re.compile(
            r"(?:i(?:'m|\s+am)\s+)?here\s+if\s+you\s+(?:have\s+(?:any\s+)?(?:other\s+|more\s+|further\s+)?questions|"
            r"need\s+(?:anything\s+else|more\s+help|further\s+help|help\s+with\s+(?:that|this)))[!.]",
            re.IGNORECASE,
        ),
    ),
    # Preview sentence.
    (
        "preview",
        re.compile(
            r"here(?:'s|\s+is)\s+(?:a|the)\s+(?:quick\s+|brief\s+|short\s+)?(?:summary|overview|breakdown|recap)"
            r"(?:\s+of\s+[^.!?\n]{1,80})?[.!]",
            re.IGNORECASE,
        ),
    ),
    # Closers that offer more assistant help.
    ("closer", re.compile(r"(?:i\s+)?hope\s+(?:this|that)\s+helps[!.]", re.IGNORECASE)),
    (
        "closer",
        re.compile(
            r"let\s+me\s+know\s+if\s+you(?:'d|\s+would)\s+like\s+(?:a\s+)?(?:deeper\s+dive|more\s+details?|"
            r"more\s+information|examples?)(?:\s+(?:on|about)\s+(?:this|that))?[!.]",
            re.IGNORECASE,
        ),
    ),
    (
        "closer",
        re.compile(
            rf"let\s+me\s+know\s+if\s+you(?:\s+want|(?:'d|\s+would)\s+like)\s+me\s+to\s+(?:{ASSISTANT_ACTIONS})"
            rf"(?:\s+(?:it|that|this))?[!.]",
            re.IGNORECASE,
        ),
    ),
    (
        "closer",
        re.compile(
            r"let\s+me\s+know\s+if\s+you\s+have\s+any\s+(?:(?:other|further|more|additional)\s+)?questions[!.]",
            re.IGNORECASE,
        ),
    ),
    ("closer", re.compile(r"let\s+me\s+know\s+if\s+you\s+need\s+anything\s+else[!.]", re.IGNORECASE)),
    (
        "closer",
        re.compile(
            r"let\s+me\s+know\s+if\s+(?:there(?:'s|\s+is)\s+)?anything\s+else\s+i\s+can\s+help(?:\s+you)?\s+with[!.]",
            re.IGNORECASE,
        ),
    ),
    (
        "closer",
        re.compile(
            rf"want\s+me\s+to\s+(?:{ASSISTANT_ACTIONS})(?:\s+(?:it|that|this))?\?",
            re.IGNORECASE,
        ),
    ),
    (
        "closer",
        re.compile(
            rf"would\s+you\s+like\s+me\s+to\s+(?:{ASSISTANT_ACTIONS})(?:\s+(?:it|that|this))?\?",
            re.IGNORECASE,
        ),
    ),
    (
        "closer",
        re.compile(
            r"is\s+there\s+anything\s+else\s+(?:i\s+can\s+help(?:\s+you)?\s+with|you(?:'d|\s+would)\s+like\s+to\s+know)\?",
            re.IGNORECASE,
        ),
    ),
    (
        "closer",
        re.compile(
            r"feel\s+free\s+to\s+(?:ask|reach\s+out)(?:\s+(?:me\s+)?(?:if\s+you\s+(?:have|need)\s+[^.!?\n]{1,60}|any\s*time))?[!.]",
            re.IGNORECASE,
        ),
    ),
    (
        "closer",
        re.compile(
            r"don'?t\s+hesitate\s+to\s+(?:ask|reach\s+out)(?:\s+if\s+you\s+(?:have|need)\s+[^.!?\n]{1,60})?[!.]",
            re.IGNORECASE,
        ),
    ),
    (
        "closer",
        re.compile(
            r"happy\s+to\s+help(?:\s+(?:further|with\s+(?:that|this)))?[!.]",
            re.IGNORECASE,
        ),
    ),
    (
        "closer",
        re.compile(
            r"glad\s+to\s+help(?:\s+with\s+(?:that|this))?[!.]",
            re.IGNORECASE,
        ),
    ),
)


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
BLOCKQUOTE_RE = re.compile(r"^[ \t]{0,3}>")
QUOTE_PATTERNS = (
    re.compile(r'"[^"\n]{1,600}"'),
    re.compile(r"“[^”\n]{1,600}”"),
    re.compile(r"(?<![\w])'(?:[^'\n]|(?<=[A-Za-z])'(?=[A-Za-z])){1,600}'(?![\w])"),
    re.compile(r"‘[^’\n]{1,600}’"),
)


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


def _line_col(text: str, index: int) -> tuple[int, int]:
    line = text.count("\n", 0, index) + 1
    last_newline = text.rfind("\n", 0, index)
    return line, index - last_newline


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


def build_mask(text: str) -> str:
    """Blank protected regions while keeping offsets and newlines unchanged."""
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
        if BLOCKQUOTE_RE.match(content):
            _blank(chars, start, end)
    for pattern in QUOTE_PATTERNS:
        _mask_matches(chars, pattern)
    return "".join(chars)


# ---------------------------------------------------------------------------
# Cleaning
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RemovedWrapper:
    line: int
    column: int
    label: str
    text: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class CleanResult:
    text: str
    changed: bool
    removed: tuple[RemovedWrapper, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "text": self.text,
            "changed": self.changed,
            "removed": [item.to_dict() for item in self.removed],
        }


def _segments(text: str, mask: str) -> list[tuple[str, int, int]]:
    segments: list[tuple[str, int, int]] = []
    current_kind: str | None = None
    current_start = 0
    current_end = 0
    for (start, end, _), (_, _, masked_content) in zip(_line_offsets(text), _line_offsets(mask)):
        kind = "blank" if not masked_content.strip() else "paragraph"
        if kind != current_kind:
            if current_kind is not None:
                segments.append((current_kind, current_start, current_end))
            current_kind = kind
            current_start = start
        current_end = end
    if current_kind is not None:
        segments.append((current_kind, current_start, current_end))
    return segments


def _preceding_boundary(masked: str, start: int, para_start: int) -> bool:
    index = start - 1
    while index >= para_start and masked[index] in " \t":
        index -= 1
    if index < para_start:
        return True
    return masked[index] in ".!?\n"


def _find_wrappers(text: str, mask: str, para_start: int, para_end: int) -> list[tuple[int, int, str, str]]:
    candidates: list[tuple[int, int, str, str]] = []
    for label, pattern in WRAPPER_PATTERNS:
        for match in pattern.finditer(mask, para_start, para_end):
            start, end = match.start(), match.end()
            if not match.group(0):
                continue
            if end < para_end and not mask[end].isspace():
                continue
            if not _preceding_boundary(mask, start, para_start):
                continue
            candidates.append((start, end, label, text[start:end]))
    candidates.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    selected: list[tuple[int, int, str, str]] = []
    last_end = para_start
    for candidate in candidates:
        if candidate[0] < last_end:
            continue
        selected.append(candidate)
        last_end = candidate[1]
    return selected


def _clean_paragraph(text: str, mask: str, para_start: int, para_end: int) -> tuple[str, list[RemovedWrapper]]:
    wrappers = _find_wrappers(text, mask, para_start, para_end)
    if not wrappers:
        return text[para_start:para_end], []
    removed = [
        RemovedWrapper(
            line=_line_col(text, start)[0],
            column=_line_col(text, start)[1],
            label=label,
            text=wrapper_text,
        )
        for start, _end, label, wrapper_text in wrappers
    ]
    spans: list[tuple[int, int]] = []
    for start, end, _label, _wrapper_text in wrappers:
        if mask[end:para_end].strip():
            # Extend over real whitespace only. Masked quotations and code look
            # like spaces in mask, so using the original text keeps them safe.
            while end < para_end and text[end].isspace():
                end += 1
        else:
            while start > para_start and text[start - 1].isspace():
                start -= 1
        if spans and start <= spans[-1][1]:
            spans[-1] = (spans[-1][0], max(spans[-1][1], end))
        else:
            spans.append((start, end))

    pieces: list[str] = []
    cursor = para_start
    for start, end in spans:
        pieces.append(text[cursor:start])
        cursor = end
    pieces.append(text[cursor:para_end])
    cleaned = "".join(pieces)
    if not cleaned.strip():
        return "", removed
    # If a wrapper at the very start was removed, a space before remaining text
    # or protected material (a quotation or code) should not lead the paragraph.
    # Indentation before a wrapper is kept.
    if spans and spans[0][0] == para_start:
        cleaned = cleaned.lstrip(" \t")
    # If wrappers at the end were removed, drop the space that separated them
    # from the remaining last sentence while keeping any final line break.
    if spans and not text[spans[-1][1] : para_end].strip():
        line_break = re.search(r"[\r\n]+$", cleaned)
        if line_break:
            cleaned = cleaned[: line_break.start()].rstrip(" \t") + line_break.group(0)
        else:
            cleaned = cleaned.rstrip(" \t")
    return cleaned, removed


def clean_text(text: str) -> CleanResult:
    """Remove known chatbot wrapper sentences from one document."""
    mask = build_mask(text)
    segments = _segments(text, mask)
    pieces: list[list[str]] = []
    removed: list[RemovedWrapper] = []
    skipped_any = False
    last_paragraph_skipped = False

    for kind, start, end in segments:
        if kind == "blank":
            if not pieces:
                if not skipped_any:
                    pieces.append(["blank", text[start:end]])
                continue
            if pieces[-1][0] == "blank":
                continue
            pieces.append(["blank", text[start:end]])
            continue

        cleaned, paragraph_removed = _clean_paragraph(text, mask, start, end)
        removed.extend(paragraph_removed)
        if not cleaned.strip():
            skipped_any = True
            last_paragraph_skipped = True
            continue
        pieces.append(["paragraph", cleaned])
        last_paragraph_skipped = False

    if pieces and pieces[-1][0] == "blank" and last_paragraph_skipped:
        pieces.pop()

    new_text = "".join(piece[1] for piece in pieces)
    if last_paragraph_skipped and new_text:
        # Keep the document's final-newline choice when a trailing wrapper
        # paragraph is removed. The remaining last line may carry the newline
        # that used to separate it from the removed paragraph.
        body = new_text.rstrip("\r\n")
        if text.endswith("\n"):
            ending = "\r\n" if text.endswith("\r\n") else "\n"
            new_text = body + ending
        else:
            new_text = body
    removed.sort(key=lambda item: (item.line, item.column))
    return CleanResult(text=new_text, changed=new_text != text, removed=tuple(removed))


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


def _write_stdout(text: str) -> None:
    """Write exact text, preserving CRLF when the host newline differs."""
    try:
        sys.stdout.flush()
        buffer = getattr(sys.stdout, "buffer", None)
        if buffer is not None:
            buffer.write(text.encode("utf-8"))
            buffer.flush()
            return
    except (AttributeError, OSError, ValueError):
        pass
    sys.stdout.write(text)


def _read_file(path: Path) -> tuple[str, bool]:
    data = path.read_bytes()
    has_bom = data.startswith(b"\xef\xbb\xbf")
    payload = data[3:] if has_bom else data
    return payload.decode("utf-8"), has_bom


def _write_file(path: Path, text: str, has_bom: bool) -> None:
    data = (b"\xef\xbb\xbf" if has_bom else b"") + text.encode("utf-8")
    path.write_bytes(data)


def _read_source(path: str, stdin_cache: dict[str, str]) -> tuple[str, str]:
    if path == "-":
        if "text" not in stdin_cache:
            stdin_cache["text"] = sys.stdin.read()
        return "<stdin>", stdin_cache["text"]
    try:
        text, _ = _read_file(Path(path))
        return path, text
    except (OSError, UnicodeDecodeError) as error:
        raise RuntimeError(f"Cannot read {path}: {error}") from error


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Remove chatbot wrapper sentences (Humanizer pattern 22) from standalone writing. "
            "Whole known sentences only; quotations, code, blockquotes, and genuine requests are protected."
        ),
        epilog=(
            "Examples:\n"
            "  python scripts/clean-chat-residue.py draft.md\n"
            "  python scripts/clean-chat-residue.py draft.md --check\n"
            "  python scripts/clean-chat-residue.py draft.md --write\n"
            "  python scripts/clean-chat-residue.py --text \"Great question! The shop opens Friday. I hope this helps!\"\n"
            "  python scripts/clean-chat-residue.py draft.md --check --format json"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("paths", nargs="*", metavar="PATH", help="Files to clean; use - for stdin")
    parser.add_argument("--text", help="Use this text instead of files")
    parser.add_argument("--check", action="store_true", help="Report wrappers without changing files; exit 1 if any exist")
    parser.add_argument("--write", action="store_true", help="Edit files in place")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Output format (default: text)")
    return parser


def _report_text(report: dict[str, object], mode: str) -> str:
    lines: list[str] = []
    verb = "removed" if mode == "write" else "would remove"
    for item in report["files"]:
        if item["changed"]:
            wrappers = item["removed"]
            lines.append(f"{item['path']}: {verb} {len(wrappers)} wrapper{'s' if len(wrappers) != 1 else ''}")
            for wrapper in wrappers:
                lines.append(f"  line {wrapper['line']}, column {wrapper['column']}: {wrapper['text']}")
        else:
            lines.append(f"{item['path']}: unchanged")
    total = report["removed_count"]
    lines.append(
        f"{report['files_checked']} file{'s' if report['files_checked'] != 1 else ''} checked; "
        f"{total} wrapper{'s' if total != 1 else ''} {verb if mode == 'write' else 'found'}"
    )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.check and args.write:
        parser.error("Pass --check or --write, not both.")
    if args.text is not None and args.paths:
        parser.error("Pass files or --text, not both.")
    if args.text is not None and args.write:
        parser.error("--write needs files, not --text.")
    if args.write and (not args.paths or "-" in args.paths):
        parser.error("--write needs one or more file paths, not stdin.")

    stdin_cache: dict[str, str] = {}
    try:
        if args.text is not None:
            sources = [("<text>", args.text)]
        elif args.write or args.check:
            paths = list(args.paths)
            if not paths:
                if sys.stdin.isatty():
                    parser.error("Pass files, --text TEXT, or pipe text on stdin.")
                paths = ["-"]
            if paths.count("-") > 1:
                parser.error("Read stdin only once.")
            sources = [_read_source(path, stdin_cache) for path in paths]
        else:
            paths = list(args.paths)
            if not paths:
                if sys.stdin.isatty():
                    parser.error("Pass one file, --text TEXT, or pipe text on stdin.")
                paths = ["-"]
            if len(paths) > 1:
                parser.error("Default mode prints cleaned text for one input; pass --check or --write for multiple files.")
            sources = [_read_source(paths[0], stdin_cache)]
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 2

    if not args.check and not args.write:
        label, source_text = sources[0]
        result = clean_text(source_text)
        if args.format == "json":
            payload = result.to_dict()
            payload["path"] = label
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            _write_stdout(result.text)
        return 0

    file_reports: list[dict[str, object]] = []
    for index, (label, source_text) in enumerate(sources):
        result = clean_text(source_text)
        if args.write and result.changed:
            path = Path(args.paths[index])
            try:
                _, has_bom = _read_file(path)
                _write_file(path, result.text, has_bom)
            except OSError as error:
                print(f"Cannot write {label}: {error}", file=sys.stderr)
                return 2
        file_reports.append(
            {
                "path": label,
                "changed": result.changed,
                "removed": [item.to_dict() for item in result.removed],
            }
        )

    any_changed = any(bool(item["changed"]) for item in file_reports)
    removed_count = sum(len(item["removed"]) for item in file_reports)
    report: dict[str, object] = {
        "mode": "write" if args.write else "check",
        "changed": any_changed,
        "removed_count": removed_count,
        "files_checked": len(file_reports),
        "files": file_reports,
    }
    if args.format == "json":
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(_report_text(report, "write" if args.write else "check"))
    if args.check and any_changed:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
