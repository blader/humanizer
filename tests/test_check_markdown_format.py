"""Tests for scripts/check-markdown-format.py."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check-markdown-format.py"

SPEC = importlib.util.spec_from_file_location("check_markdown_format", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
check_markdown_format = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = check_markdown_format
SPEC.loader.exec_module(check_markdown_format)


def run_cli(*args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        input=stdin,
        text=True,
        encoding="utf-8",
        capture_output=True,
        cwd=ROOT,
        env=env,
        timeout=30,
    )


def codes_of(text: str, **kwargs) -> list[str]:
    return [finding.code for finding in check_markdown_format.scan_markdown(text, **kwargs)]


class BoldTests(unittest.TestCase):
    def test_bold_cluster_is_flagged(self) -> None:
        text = "Your **link** expires in **24 hours**, and the **host** can send a new one."
        findings = check_markdown_format.scan_markdown(text)
        self.assertEqual([(item.pattern, item.code) for item in findings], [(19, "bold-cluster")])
        finding = findings[0]
        self.assertEqual(finding.line, 1)
        self.assertEqual(finding.column, 6)
        self.assertEqual(finding.match, "**link**")
        self.assertEqual(finding.severity, "low")
        self.assertIn("3 inline bold spans", finding.advice)

    def test_two_bold_spans_are_not_a_cluster(self) -> None:
        self.assertNotIn("bold-cluster", codes_of("Your **link** expires in **24 hours**."))

    def test_bold_cluster_works_across_soft_wrapped_lines(self) -> None:
        text = "Your **link** expires in **24 hours**,\nand the **host** can send a new one."
        findings = check_markdown_format.scan_markdown(text)
        self.assertEqual([item.code for item in findings], ["bold-cluster"])
        self.assertEqual(findings[0].line, 1)

    def test_repeated_bullet_labels_are_flagged(self) -> None:
        text = "- **Search:** Search now checks invoice numbers.\n- **Exports:** Exports now include refunds."
        findings = check_markdown_format.scan_markdown(text)
        self.assertEqual([item.code for item in findings], ["bold-repeated-label", "bold-repeated-label"])
        self.assertEqual(findings[0].pattern, 19)
        self.assertEqual(findings[0].line, 1)
        self.assertEqual(findings[0].match, "**Search:**")
        self.assertEqual(findings[1].line, 2)
        self.assertEqual(findings[1].column, 3)

    def test_repeated_label_without_bullet_and_dash_separator(self) -> None:
        text = "**Exports** — Exports now include refunds."
        findings = check_markdown_format.scan_markdown(text)
        self.assertEqual([item.code for item in findings], ["bold-repeated-label"])
        self.assertEqual(findings[0].match, "**Exports**")

    def test_non_repeating_bold_labels_are_kept(self) -> None:
        text = (
            "- **Search:** You can find invoices by number.\n"
            "- **Exports:** Refunds are included in the download.\n"
            "- **Alerts:** We email you when a job fails."
        )
        self.assertEqual(codes_of(text), [])

    def test_inflected_repeat_is_not_an_exact_label_repeat(self) -> None:
        self.assertNotIn("bold-repeated-label", codes_of("- **Search:** Searching now covers invoices."))

    def test_bold_labels_that_start_steps_are_not_a_cluster(self) -> None:
        text = (
            "1. **Read the whole piece.** Find the point.\n"
            "2. **Rewrite the passage.** Merge or split sentences.\n"
            "3. **Read it aloud.** Check the rhythm.\n"
            "4. **Compare with the original.** Keep the facts."
        )
        self.assertEqual(codes_of(text), [])

    def test_bold_at_start_of_ordinary_sentence_still_counts(self) -> None:
        text = "**Fast** builds, **cheap** plans, and **safe** defaults are not enough."
        self.assertEqual(codes_of(text), ["bold-cluster"])

    def test_bold_in_protected_regions_is_ignored(self) -> None:
        text = (
            "## **Bold** **heading** **words**\n\n"
            "```text\n**one** **two** **three**\n```\n\n"
            "> **one** **two** **three** in a quote\n\n"
            "Run `**one** **two** **three**` in code.\n\n"
            "He said, \"**one** is **two** and **three**.\"\n\n"
            "| **one** | **two** | **three** |\n|---|---|---|\n"
        )
        self.assertEqual(codes_of(text), [])


class HeadingTests(unittest.TestCase):
    def test_title_case_with_ornament_is_flagged(self) -> None:
        findings = check_markdown_format.scan_markdown("## ?? All Six Options, On One Screen\n\nAll six fit.")
        self.assertEqual([(item.pattern, item.code) for item in findings], [(20, "decorative-heading")])
        finding = findings[0]
        self.assertEqual(finding.line, 1)
        self.assertEqual(finding.match, "## ?? All Six Options, On One Screen")
        self.assertIn("ornamental symbols", finding.advice)
        self.assertIn("title case", finding.advice)

    def test_emoji_heading_is_flagged(self) -> None:
        findings = check_markdown_format.scan_markdown("## \U0001f680 Launch plan\n\nWe launch Monday.")
        self.assertEqual([item.code for item in findings], ["decorative-heading"])
        self.assertIn("emoji", findings[0].advice)

    def test_hype_heading_is_flagged(self) -> None:
        for heading in ("## The Ultimate Guide to Everything", "## Unleashing the Power of Widgets"):
            with self.subTest(heading=heading):
                findings = check_markdown_format.scan_markdown(f"{heading}\n\nRead this first.")
                self.assertEqual([item.code for item in findings], ["decorative-heading"])
                self.assertIn("hype wording", findings[0].advice)

    def test_plain_headings_are_kept(self) -> None:
        text = (
            "## How the six options compare\n\nAll six fit on one screen.\n\n"
            "## Editor launch schedule\n\nWe launch on Friday.\n\n"
            "## The 26 patterns\n\nThey are listed here.\n\n"
            "## A. Staging instead of stating\n\nLead with the point.\n\n"
            "## Claude.ai and Claude Desktop\n\nInstall it here.\n\n"
            "## Claude Code\n\nRun the installer."
        )
        self.assertEqual(codes_of(text), [])

    def test_headings_in_code_blockquote_and_frontmatter_are_ignored(self) -> None:
        text = (
            "---\ntitle: \"## All Six Options, On One Screen\"\n---\n\n"
            "```markdown\n## The Ultimate Guide to Everything\n```\n\n"
            "> ## All Six Options, On One Screen\n"
        )
        self.assertEqual(codes_of(text), [])


class CurlyQuoteTests(unittest.TestCase):
    def test_curly_double_and_single_quotes_are_flagged(self) -> None:
        text = 'Click \u201cSave\u201d, then \u2018Close\u2019, instead of "Cancel".'
        findings = check_markdown_format.scan_markdown(text)
        self.assertEqual([(item.pattern, item.code) for item in findings], [(21, "curly-quotes"), (21, "curly-quotes")])
        self.assertEqual([item.match for item in findings], ["\u201cSave\u201d", "\u2018Close\u2019"])
        self.assertEqual(findings[0].line, 1)
        self.assertEqual(findings[0].column, 7)

    def test_straight_quotes_and_curly_apostrophes_pass(self) -> None:
        text = 'It\u2019s fine to click "Save", then \'Close\'.'
        self.assertNotIn("curly-quotes", codes_of(text))

    def test_curly_quotes_in_protected_regions_are_ignored(self) -> None:
        text = (
            "---\ntitle: \u201cDraft\u201d\n---\n\n"
            "Run `\u201cSave\u201d` in code.\n\n"
            "```text\n\u201cSave\u201d\n```\n\n"
            "> Click \u201cSave\u201d, then Close.\n\n"
            "Visit https://example.com/\u201cSave\u201d now.\n\n"
            "| \u201cSave\u201d | Close |\n|---|---|\n\n"
            '<a title="\u201cSave\u201d">Save</a>\n'
        )
        self.assertEqual(codes_of(text), [])


class RepeatedHeadingTests(unittest.TestCase):
    def test_heading_repeated_in_first_sentence_is_flagged(self) -> None:
        text = "## Uptime\n\nUptime is critical. We promise 99.9% uptime per 30-day month."
        findings = check_markdown_format.scan_markdown(text)
        self.assertEqual([(item.pattern, item.code) for item in findings], [(24, "repeated-heading")])
        finding = findings[0]
        self.assertEqual(finding.line, 3)
        self.assertEqual(finding.column, 1)
        self.assertEqual(finding.match, "Uptime is critical.")
        self.assertIn("Uptime", finding.advice)

    def test_heading_with_generic_predicates_is_flagged(self) -> None:
        for heading, sentence in (
            ("Performance", "Performance matters."),
            ("Security", "Security is critical."),
            ("Reliability", "Reliability is a top priority."),
            ("Getting started", "Getting started is easy."),
            ("Accessibility", "Accessibility deserves attention."),
        ):
            with self.subTest(heading=heading):
                text = f"## {heading}\n\n{sentence} {heading} also has new details."
                findings = check_markdown_format.scan_markdown(text, codes=["repeated-heading"])
                self.assertEqual([item.match for item in findings], [sentence], findings)

    def test_sentence_that_adds_information_is_kept(self) -> None:
        cases = [
            "## Uptime\n\nWe promise 99.9% uptime per 30-day month.",
            "## Uptime\n\nUptime is critical to customers who export nightly.",
            "## Exports\n\nExports now include refunds.",
            "## Performance\n\nSpeed matters when the queue is full.",
        ]
        for text in cases:
            with self.subTest(text=text):
                self.assertNotIn("repeated-heading", codes_of(text))

    def test_non_prose_after_heading_is_skipped(self) -> None:
        cases = [
            "## Uptime\n\n- Uptime is critical.",
            "## Uptime\n\n| Metric | Value |\n|---|---|\n| Uptime | 99.9% |",
            "## Uptime\n\n> Uptime is critical.",
            "## Uptime\n\n```text\nUptime is critical.\n```",
            "## Uptime\n\n## Uptime details\n\nUptime is critical.",
            "## Uptime\n\n`Uptime is critical.`",
        ]
        for text in cases:
            with self.subTest(text=text):
                self.assertNotIn("repeated-heading", codes_of(text))

    def test_heading_inside_code_is_not_treated_as_a_heading(self) -> None:
        text = "```markdown\n## Uptime\n\nUptime is critical.\n```\n"
        self.assertEqual(codes_of(text), [])


class RepositoryAndApiTests(unittest.TestCase):
    def test_current_readme_and_skill_have_no_formatting_findings(self) -> None:
        for name in ("README.md", "SKILL.md"):
            with self.subTest(file=name):
                findings = check_markdown_format.scan_markdown((ROOT / name).read_text(encoding="utf-8"))
                self.assertEqual(findings, [], findings)

    def test_codes_filter_and_unknown_code(self) -> None:
        text = "## ?? All Six Options, On One Screen\n\nClick \u201cSave\u201d now."
        self.assertEqual(codes_of(text, codes=["curly-quotes"]), ["curly-quotes"])
        self.assertEqual(codes_of(text, codes=["decorative-heading"]), ["decorative-heading"])
        with self.assertRaises(ValueError):
            check_markdown_format.scan_markdown(text, codes=["not-a-code"])

    def test_crlf_input_has_same_findings(self) -> None:
        text = "## Uptime\r\n\r\nUptime is critical. We promise 99.9% uptime.\r\n"
        findings = check_markdown_format.scan_markdown(text)
        self.assertEqual([(item.code, item.line, item.match) for item in findings], [("repeated-heading", 3, "Uptime is critical.")])

    def test_findings_are_sorted_by_position(self) -> None:
        text = (
            "## ?? All Six Options, On One Screen\n\n"
            "Click \u201cSave\u201d now. Your **link** expires in **24 hours**, and the **host** can send a new one.\n"
        )
        findings = check_markdown_format.scan_markdown(text)
        keys = [(item.line, item.column, item.pattern) for item in findings]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual({item.code for item in findings}, {"decorative-heading", "curly-quotes", "bold-cluster"})


class CliTests(unittest.TestCase):
    def test_text_output_exit_codes_and_exit_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "draft.md"
            original = "## Uptime\n\nUptime is critical. We promise 99.9% uptime.\n"
            draft.write_text(original, encoding="utf-8")
            result = run_cli(str(draft))
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("LOW P24 repeated-heading", result.stdout)
            self.assertIn("Uptime is critical.", result.stdout)
            self.assertEqual(draft.read_text(encoding="utf-8"), original)
            relaxed = run_cli(str(draft), "--exit-zero")
            self.assertEqual(relaxed.returncode, 0)
            clean = run_cli("--text", "The shop opens Friday at nine.")
            self.assertEqual(clean.returncode, 0)
            self.assertIn("No Markdown formatting tells found", clean.stdout)

    def test_json_schema(self) -> None:
        text = "Your **link** expires in **24 hours**, and **host** can send one. Click \u201cSave\u201d."
        result = run_cli("--text", text, "--format", "json")
        self.assertEqual(result.returncode, 1, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["sources"], ["<text>"])
        self.assertEqual(payload["summary"]["total"], len(payload["findings"]))
        self.assertEqual(payload["summary"]["by_code"], {"bold-cluster": 1, "curly-quotes": 1})
        self.assertEqual(payload["summary"]["by_pattern"], {"19": 1, "21": 1})
        self.assertEqual(payload["summary"]["score"], 2)
        for finding in payload["findings"]:
            self.assertEqual(finding["source"], "<text>")
            for field in ("pattern", "code", "name", "severity", "line", "column", "match", "excerpt", "advice"):
                self.assertIn(field, finding)

    def test_code_and_severity_filters(self) -> None:
        text = "Your **link** expires in **24 hours**, and **host** can send one. Click \u201cSave\u201d."
        only_curly = run_cli("--text", text, "--code", "curly-quotes", "--format", "json")
        payload = json.loads(only_curly.stdout)
        self.assertEqual([item["code"] for item in payload["findings"]], ["curly-quotes"])
        multi = run_cli("--text", text, "--code", "bold-cluster,curly-quotes", "--format", "json")
        self.assertEqual({item["code"] for item in json.loads(multi.stdout)["findings"]}, {"bold-cluster", "curly-quotes"})
        hidden = run_cli("--text", text, "--min-severity", "medium")
        self.assertEqual(hidden.returncode, 0)
        self.assertIn("No Markdown formatting tells found", hidden.stdout)
        invalid = run_cli("--text", text, "--code", "nope")
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("Unknown code 'nope'", invalid.stderr)

    def test_stdin_multiple_files_and_missing_file(self) -> None:
        piped = run_cli("-", "--format", "json", stdin="## ?? All Six Options, On One Screen\n\nAll six fit.\n")
        self.assertEqual(piped.returncode, 1, piped.stderr)
        payload = json.loads(piped.stdout)
        self.assertEqual(payload["sources"], ["<stdin>"])
        self.assertEqual(payload["findings"][0]["code"], "decorative-heading")
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "one.md"
            second = Path(tmp) / "two.md"
            first.write_text("Click \u201cSave\u201d now.\n", encoding="utf-8")
            second.write_text("The shop opens Friday.\n", encoding="utf-8")
            multi = run_cli(str(first), str(second), "--format", "json")
            self.assertEqual(multi.returncode, 1, multi.stderr)
            multi_payload = json.loads(multi.stdout)
            self.assertEqual(multi_payload["sources"], [str(first), str(second)])
            self.assertEqual(multi_payload["summary"]["total"], 1)
            self.assertEqual(multi_payload["findings"][0]["source"], str(first))
        missing = run_cli("does-not-exist.md")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("Cannot read does-not-exist.md", missing.stderr)
        self.assertNotIn("Traceback", missing.stderr)
        both = run_cli("draft.md", "--text", "Hello.")
        self.assertEqual(both.returncode, 2)
        self.assertIn("not both", both.stderr)


if __name__ == "__main__":
    unittest.main()
