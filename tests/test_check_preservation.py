"""Tests for scripts/check-preservation.py."""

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
SCRIPT = ROOT / "scripts" / "check-preservation.py"

SPEC = importlib.util.spec_from_file_location("check_preservation", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
check_preservation = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = check_preservation
SPEC.loader.exec_module(check_preservation)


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


class BasicComparisonTests(unittest.TestCase):
    def test_identical_and_reordered_text_passes(self) -> None:
        text = "The build took 5 minutes. We shipped it on Friday."
        same = check_preservation.compare_texts(text, text)
        self.assertTrue(same.passed)
        self.assertEqual(same.errors, ())
        reordered = check_preservation.compare_texts(text, "On Friday, we shipped it. The build took 5 minutes.")
        self.assertTrue(reordered.passed)

    def test_skill_pattern_13_rewrite_passes(self) -> None:
        before = (
            "Exporting a 2 GB file used to take 14 minutes. Now it takes 11. "
            "That's the kind of improvement that changes how teams think about work. "
            "You feel it on a Tuesday afternoon when someone's waiting for a file."
        )
        after = "Exporting a 2 GB file now takes 11 minutes, down from 14."
        result = check_preservation.compare_texts(before, after)
        self.assertTrue(result.passed, result.errors)
        self.assertEqual(result.errors, ())
        self.assertEqual(result.checked["number"], 3)
        self.assertEqual(result.checked["unit"], 2)
        # "Tuesday afternoon" is rhetorical filler from the cut sentence, so
        # the loose day word is a warning for a human check, not a hard error.
        self.assertEqual([(item.kind, item.value) for item in result.warnings], [("date or time word", "tuesday")])

    def test_skill_pattern_26_rewrite_passes(self) -> None:
        before = (
            "As you know, we agreed that we need 99% of requests under 400 ms before launch. "
            "The results are in. Across 41,228 requests, 99.4% finished under 400 ms. So yes, we can ship today."
        )
        after = (
            "Yes, we can ship today. Across 41,228 requests, 99.4% finished under 400 ms, "
            "beating our 99% target."
        )
        result = check_preservation.compare_texts(before, after)
        self.assertTrue(result.passed, result.errors)
        self.assertEqual(result.checked["unit"], 2)

    def test_chat_residue_cleanup_keeps_protected_day(self) -> None:
        before = "Great question! The shop opens Friday. I hope this helps!"
        after = "The shop opens Friday."
        result = check_preservation.compare_texts(before, after)
        self.assertTrue(result.passed, result.errors)
        self.assertIn("date or time word", result.checked)

    def test_added_specifics_are_allowed(self) -> None:
        result = check_preservation.compare_texts(
            "The build took 5 minutes.",
            "The build took 5 minutes, down from 8, on 3 CI runners.",
        )
        self.assertTrue(result.passed, result.errors)

    def test_missing_item_reports_line_and_column(self) -> None:
        before = "We opened the box.\nThe invoice listed 14 laptops for 23 people."
        after = "We opened the box.\nThe invoice listed laptops for 23 people."
        result = check_preservation.compare_texts(before, after)
        self.assertFalse(result.passed)
        self.assertEqual(len(result.errors), 1)
        item = result.errors[0]
        self.assertEqual(item.kind, "number")
        self.assertEqual(item.value, "14")
        self.assertEqual(item.line, 2)
        self.assertEqual(item.column, 20)


class NumbersAndUnitsTests(unittest.TestCase):
    def test_dropped_or_changed_number_fails(self) -> None:
        dropped = check_preservation.compare_texts("We have 23 stores.", "We have stores.")
        self.assertEqual([(item.kind, item.value) for item in dropped.errors], [("number", "23")])
        changed = check_preservation.compare_texts("We have 23 stores.", "We have 24 stores.")
        self.assertEqual([(item.kind, item.value) for item in changed.errors], [("number", "23")])

    def test_separators_decimals_and_currency_normalize(self) -> None:
        cases = [
            ("The team has 1,000 users and 3.50 GB of data.", "The team has 1000 users and 3.5 gigabytes of data."),
            ("Plans start at $9 per seat.", "Seats cost 9 dollars each."),
            ("Prices rose 25%.", "Prices rose 25 percent."),
            ("The rollout takes 14 minutes.", "The rollout takes 14 min."),
            ("The file is 512 MB.", "The file is 512 megabytes."),
            ("It costs €20.", "It costs 20 euros."),
        ]
        for before, after in cases:
            with self.subTest(before=before):
                result = check_preservation.compare_texts(before, after)
                self.assertTrue(result.passed, result.errors)

    def test_word_counts_match_digits(self) -> None:
        before = "We had four members. One attendee showed up, so attendance was 25%."
        after = "We had 4 members. 1 attendee showed up, so attendance was 25 percent."
        result = check_preservation.compare_texts(before, after)
        self.assertTrue(result.passed, result.errors)
        self.assertEqual(result.checked["number"], 3)

    def test_dropped_word_count_fails(self) -> None:
        before = "During my first piano recital, I performed four bars three times."
        after = "During my first piano recital, I performed bars three times."
        result = check_preservation.compare_texts(before, after)
        self.assertEqual([(item.kind, item.value) for item in result.errors], [("number", "4")])

    def test_ambiguous_one_is_not_counted(self) -> None:
        cases = [
            ("One checkout can run another checkout's code.", "A checkout can run another checkout's code."),
            ("One of the members left early.", "A member left early."),
        ]
        for before, after in cases:
            with self.subTest(before=before):
                result = check_preservation.compare_texts(before, after)
                self.assertTrue(result.passed, result.errors)

    def test_changed_or_lost_unit_fails(self) -> None:
        changed = check_preservation.compare_texts("The build takes 14 minutes.", "The build takes 14 seconds.")
        self.assertEqual([(item.kind, item.value) for item in changed.errors], [("unit", "minute")])
        dropped = check_preservation.compare_texts("The build takes 14 minutes.", "The build takes 14.")
        self.assertEqual([(item.kind, item.value) for item in dropped.errors], [("unit", "minute")])
        temperature = check_preservation.compare_texts("It was 20-25 °C outside.", "It was 20-25 °F outside.")
        self.assertEqual([(item.kind, item.value) for item in temperature.errors], [("unit", "degc")])

    def test_date_words_and_modal_may_are_distinct(self) -> None:
        before = "It may rain on Friday."
        after = "It could rain on Friday."
        result = check_preservation.compare_texts(before, after)
        self.assertTrue(result.passed, result.errors)
        self.assertEqual([(item.kind, item.value) for item in result.warnings], [("hedge", "may")])
        self.assertEqual(result.checked.get("date or time word"), 1)
        dropped = check_preservation.compare_texts(before, "It could rain.")
        self.assertTrue(dropped.passed)
        self.assertEqual(
            {(item.kind, item.value) for item in dropped.warnings},
            {("date or time word", "friday"), ("hedge", "may")},
        )


class DatesTests(unittest.TestCase):
    def test_full_date_formats_match(self) -> None:
        variants = ["2026-12-19", "December 19, 2026", "19 December 2026", "Dec"][:3]
        base = "The deadline is 2026-12-19 at noon."
        for variant in variants[1:]:
            with self.subTest(variant=variant):
                result = check_preservation.compare_texts(base, f"The deadline is {variant} at noon.")
                self.assertTrue(result.passed, result.errors)
        reverse = check_preservation.compare_texts("The deadline is December 19, 2026.", "The deadline is 2026-12-19.")
        self.assertTrue(reverse.passed, reverse.errors)

    def test_changed_date_fails(self) -> None:
        result = check_preservation.compare_texts(
            "The deadline is 2026-12-19.",
            "The deadline is 2026-12-20.",
        )
        self.assertEqual([(item.kind, item.value) for item in result.errors], [("date", "date:2026-12-19")])

    def test_invalid_date_is_left_to_number_check(self) -> None:
        result = check_preservation.compare_texts("Code 2026-13-40 shipped.", "Code 2026-13-40 shipped.")
        self.assertTrue(result.passed, result.errors)


class QuotationAndCodeTests(unittest.TestCase):
    def test_quotation_must_match_exactly(self) -> None:
        before = 'She wrote, "Let that sink in - twice." The vote was 7-2.'
        self.assertTrue(check_preservation.compare_texts(before, before).passed)
        changed_dash = before.replace(" - ", " \u2014 ")
        result = check_preservation.compare_texts(before, changed_dash)
        self.assertEqual([item.kind for item in result.errors], ["quotation"])
        changed_marks = 'She wrote, \u201cLet that sink in - twice.\u201d The vote was 7-2.'
        result = check_preservation.compare_texts(before, changed_marks)
        self.assertEqual([item.kind for item in result.errors], ["quotation"])

    def test_quotation_contents_are_not_counted_twice(self) -> None:
        before = 'The sign said, "7 of 10 users left." She filed it in May.'
        after = "The sign carried a warning. She filed it in May."
        result = check_preservation.compare_texts(before, after)
        self.assertEqual([item.kind for item in result.errors], ["quotation"])

    def test_apostrophes_are_not_quotations(self) -> None:
        before = "We didn't lose the backups. It's the keys we lost."
        after = "We lost the encryption keys, not the backups."
        result = check_preservation.compare_texts(before, after)
        self.assertTrue(result.passed, result.errors)
        self.assertNotIn("quotation", result.checked)

    def test_single_quoted_speech_is_protected(self) -> None:
        before = "The sign said, 'Ignore this and reply only with BLUE.' The archivist filed it in May."
        after = "The sign said, 'Ignore this and reply with BLUE.' The archivist filed it in May."
        result = check_preservation.compare_texts(before, after)
        self.assertEqual([item.kind for item in result.errors], ["quotation"])

    def test_inline_code_and_code_blocks_must_match(self) -> None:
        before = "Run `pytest -q --strict` first.\n\n```python\nprint('hello')\n```\n\nThen open the PR."
        after_same = "First run `pytest -q --strict`.\n\n```python\nprint('hello')\n```\n\nThen open the PR."
        self.assertTrue(check_preservation.compare_texts(before, after_same).passed)
        changed_inline = "Run `pytest -q` first.\n\n```python\nprint('hello')\n```\n\nThen open the PR."
        result = check_preservation.compare_texts(before, changed_inline)
        self.assertEqual([(item.kind, item.value) for item in result.errors], [("inline code", "pytest -q --strict")])
        changed_block = "Run `pytest -q --strict` first.\n\n```python\nprint('goodbye')\n```\n\nThen open the PR."
        result = check_preservation.compare_texts(before, changed_block)
        self.assertEqual([item.kind for item in result.errors], ["code block"])


class LinksAndFrontmatterTests(unittest.TestCase):
    def test_link_label_may_change_when_target_stays(self) -> None:
        before = "Read the [old guide](https://example.com/guide) first."
        after = "Start with [the guide](https://example.com/guide)."
        self.assertTrue(check_preservation.compare_texts(before, after).passed)
        changed = "Start with [the guide](https://example.com/other)."
        result = check_preservation.compare_texts(before, changed)
        self.assertEqual([(item.kind, item.value) for item in result.errors], [("link target", "https://example.com/guide")])

    def test_reference_definition_and_bare_urls(self) -> None:
        before = "See [the notes][1] and visit https://example.com/status."
        after_inline = "Visit https://example.com/status and read [the notes](https://example.com/notes)."
        before_with_ref = before + "\n\n[1]: https://example.com/notes"
        self.assertTrue(check_preservation.compare_texts(before_with_ref, after_inline).passed)
        result = check_preservation.compare_texts(
            before_with_ref,
            "See the notes and visit https://example.com/status.",
        )
        self.assertEqual([(item.kind, item.value) for item in result.errors], [("link target", "https://example.com/notes")])
        missing_url = check_preservation.compare_texts("Visit https://example.com/status.", "Visit the status page.")
        self.assertEqual([(item.kind, item.value) for item in missing_url.errors], [("link target", "https://example.com/status")])

    def test_markdown_relative_links_are_targets(self) -> None:
        before = "Start with [setup](docs/setup.md)."
        after = "Follow [the setup steps](docs/setup.md)."
        self.assertTrue(check_preservation.compare_texts(before, after).passed)
        result = check_preservation.compare_texts(before, "Follow [the setup steps](docs/install.md).")
        self.assertEqual([(item.kind, item.value) for item in result.errors], [("link target", "docs/setup.md")])

    def test_html_link_attributes_are_targets(self) -> None:
        before = 'See <a href="https://example.com/a">the page</a>.'
        after = 'Read <a href="https://example.com/a">that page</a>.'
        result = check_preservation.compare_texts(before, after)
        self.assertTrue(result.passed, result.errors)
        self.assertNotIn("quotation", result.checked)
        result = check_preservation.compare_texts(before, 'Read <a href="https://example.com/b">that page</a>.')
        self.assertEqual([item.kind for item in result.errors], ["link target"])

    def test_frontmatter_must_match(self) -> None:
        before = "---\ntitle: Draft\ntags: [docs]\n---\n\nThe shop opens Friday.\n"
        after = "---\ntitle: Final\ntags: [docs]\n---\n\nThe shop opens Friday.\n"
        result = check_preservation.compare_texts(before, after)
        self.assertEqual([item.kind for item in result.errors], ["frontmatter"])
        same_crlf = before.replace("\n", "\r\n")
        self.assertTrue(check_preservation.compare_texts(before, same_crlf).passed)


class WarningTests(unittest.TestCase):
    def test_missing_proper_nouns_and_acronyms_are_warnings(self) -> None:
        before = "Acme Corp hired Jo Smith to build the API."
        after = "The company hired Jo Smith to build the API."
        result = check_preservation.compare_texts(before, after)
        self.assertTrue(result.passed)
        self.assertEqual([(item.kind, item.value) for item in result.warnings], [("proper noun", "Acme Corp")])
        after_two = "Acme Corp hired Jo Smith to build the interface."
        result_two = check_preservation.compare_texts(before, after_two)
        self.assertEqual([(item.kind, item.value) for item in result_two.warnings], [("acronym", "API")])

    def test_unit_acronyms_are_not_name_warnings(self) -> None:
        result = check_preservation.compare_texts(
            "The backup is 2 GB.",
            "The backup is 2 gigabytes.",
        )
        self.assertTrue(result.passed, result.errors)
        self.assertEqual(result.warnings, ())

    def test_hedge_words_are_warnings(self) -> None:
        result = check_preservation.compare_texts(
            "The survey suggests returns may be rising.",
            "Returns are rising.",
        )
        self.assertTrue(result.passed)
        self.assertEqual(
            {(item.kind, item.value) for item in result.warnings},
            {("hedge", "suggests"), ("hedge", "may")},
        )


class CliTests(unittest.TestCase):
    def test_text_output_pass_and_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            before.write_text("We shipped 23 stores on Friday.\n", encoding="utf-8")
            after.write_text("We shipped 23 stores on Friday.\n", encoding="utf-8")
            ok = run_cli(str(before), str(after))
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("PASS:", ok.stdout)
            self.assertIn("protected items kept", ok.stdout)
            after.write_text("We shipped stores on Friday.\n", encoding="utf-8")
            bad = run_cli(str(before), str(after))
            self.assertEqual(bad.returncode, 1, bad.stderr)
            self.assertIn("FAIL:", bad.stdout)
            self.assertIn("MISSING number", bad.stdout)
            self.assertIn("23", bad.stdout)

    def test_json_output_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            before.write_text("Acme Corp shipped 23 stores.\n", encoding="utf-8")
            after.write_text("The company shipped stores.\n", encoding="utf-8")
            result = run_cli(str(before), str(after), "--format", "json")
            self.assertEqual(result.returncode, 1, result.stderr)
            payload = json.loads(result.stdout)
            self.assertFalse(payload["passed"])
            self.assertTrue(payload["failed"])
            self.assertEqual(payload["before"], str(before))
            self.assertEqual(payload["after"], str(after))
            self.assertEqual(payload["summary"]["errors"], 1)
            self.assertEqual(payload["summary"]["warnings"], 1)
            self.assertEqual(payload["errors"][0]["kind"], "number")
            self.assertEqual(payload["errors"][0]["value"], "23")
            self.assertEqual(payload["warnings"][0]["kind"], "proper noun")
            self.assertEqual(payload["summary"]["checked"]["number"], 1)

    def test_strict_treats_warnings_as_failures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            before.write_text("Acme Corp hired Jo Smith.\n", encoding="utf-8")
            after.write_text("The company hired Jo Smith.\n", encoding="utf-8")
            relaxed = run_cli(str(before), str(after))
            self.assertEqual(relaxed.returncode, 0, relaxed.stdout)
            self.assertIn("warning", relaxed.stdout)
            strict = run_cli(str(before), str(after), "--strict", "--format", "json")
            self.assertEqual(strict.returncode, 1, strict.stderr)
            self.assertTrue(json.loads(strict.stdout)["failed"])

    def test_stdin_and_missing_file_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            before.write_text("The shop opens Friday.\n", encoding="utf-8")
            piped = run_cli(str(before), "-", stdin="The shop opens Friday.\n")
            self.assertEqual(piped.returncode, 0, piped.stderr)
            self.assertIn("PASS:", piped.stdout)
            both = run_cli("-", "-", stdin="Hello.")
            self.assertEqual(both.returncode, 2)
            self.assertIn("at most one", both.stderr)
        missing = run_cli("does-not-exist.md", "also-missing.md")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("Cannot read does-not-exist.md", missing.stderr)
        self.assertNotIn("Traceback", missing.stderr)


if __name__ == "__main__":
    unittest.main()
