#!/usr/bin/env python3
"""List paragraphs whose sentences all run to the same length.

A person varies rhythm with the meaning. A paragraph whose sentences all run
to about the same length reads as machine-made, and no single flagged phrase
shows why. This script measures the spread and names the flat paragraphs so
an editor can rewrite them.

Usage:
    python3 scripts/sentence-rhythm.py FILE [FILE ...]
    python3 scripts/sentence-rhythm.py -            # read standard input

Spread is the standard deviation of sentence length, in words. The sentence
split is approximate: abbreviations such as "et al." and "Fig." count as
sentence ends, so read the numbers as a guide, not a grade.
"""

from __future__ import annotations

import re
import statistics
import sys
from pathlib import Path

# Below this spread, in words, sentence lengths barely move.
FLAT_SPREAD = 4.0
# A two-sentence paragraph cannot show a rhythm.
MIN_SENTENCES = 3
# Blocks that are not prose: headings, tables, quotes, code fences, indented code.
NON_PROSE = ("#", "|", ">", "```", "    ")


def paragraphs(text: str) -> list[str]:
    blocks = re.split(r"\n\s*\n", text)
    return [
        block.strip()
        for block in blocks
        if block.strip() and not block.lstrip().startswith(NON_PROSE)
    ]


def sentences(paragraph: str) -> list[str]:
    return [part for part in re.split(r"(?<=[.!?])\s+", paragraph) if part.strip()]


def report(name: str, text: str) -> int:
    flat = []
    total = 0
    for number, block in enumerate(paragraphs(text), start=1):
        parts = sentences(block)
        total += len(parts)
        if len(parts) < MIN_SENTENCES:
            continue
        lengths = [len(part.split()) for part in parts]
        spread = statistics.pstdev(lengths)
        if spread < FLAT_SPREAD:
            flat.append((number, len(parts), statistics.mean(lengths), spread, block))

    if not flat:
        print(f"{name}: no flat paragraphs in {total} sentences")
        return 0

    print(f"{name}: {len(flat)} flat paragraph(s) in {total} sentences")
    for number, count, mean, spread, block in flat:
        preview = " ".join(block.split())[:80]
        print(
            f"  paragraph {number}: {count} sentences, "
            f"mean {mean:.1f} words, spread {spread:.1f}"
        )
        print(f'    "{preview}..."')
    return len(flat)


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__.strip())
        return 2

    for arg in argv:
        if arg == "-":
            report("stdin", sys.stdin.read())
            continue
        path = Path(arg)
        if not path.is_file():
            print(f"Cannot read {arg}", file=sys.stderr)
            return 1
        report(str(path), path.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
