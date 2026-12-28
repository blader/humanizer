import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NUMBER = re.compile(r"\d[\d,.]*%?")


def numbers(text: str) -> set[str]:
    return {match.rstrip(".,") for match in NUMBER.findall(text)}


def readme_examples():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for number, name, before, after in re.findall(
        r"(?m)^\| ([0-9]+) \| \*\*(.+?)\*\* \| (.+?) \| (.+?) \|$", readme
    ):
        yield int(number), name, before, after


def clean(block: str) -> str:
    return " ".join(
        line.lstrip("> ").strip() for line in block.splitlines() if line.strip()
    )


def skill_examples():
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    headings = list(re.finditer(r"(?m)^### ([0-9]+)\. (.+)$", skill))
    for index, heading in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(skill)
        section = skill[heading.end() : end]
        for before, after in re.findall(
            r"\*\*Before\*\*\n((?:>.*\n?)+)\n\*\*After\*\*\n((?:>.*\n?)+)", section
        ):
            yield int(heading.group(1)), heading.group(2), clean(before), clean(after)


class ExampleNumberTests(unittest.TestCase):
    def check_examples(self, examples):
        seen = 0
        for number, name, before, after in examples:
            seen += 1
            self.assertLessEqual(
                numbers(before),
                numbers(after),
                f"pattern {number} ({name}) dropped numbers from the Before example",
            )
        self.assertGreater(seen, 0)

    def test_readme_examples_keep_numbers(self):
        self.check_examples(readme_examples())

    def test_skill_examples_keep_numbers(self):
        self.check_examples(skill_examples())


if __name__ == "__main__":
    unittest.main()
