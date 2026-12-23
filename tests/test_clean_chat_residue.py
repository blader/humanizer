"""Tests for scripts/clean-chat-residue.py."""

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
SCRIPT = ROOT / "scripts" / "clean-chat-residue.py"

SPEC = importlib.util.spec_from_file_location("clean_chat_residue", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
clean_chat_residue = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = clean_chat_residue
SPEC.loader.exec_module(clean_chat_residue)


def run_cli(*args: str, stdin: str | None = None) -> subprocess.CompletedProcess[bytes]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        input=stdin.encode("utf-8") if stdin is not None else None,
        capture_output=True,
        cwd=ROOT,
        env=env,
        timeout=30,
    )
    return completed


def output_text(completed: subprocess.CompletedProcess[bytes]) -> str:
    return completed.stdout.decode("utf-8")


def error_text(completed: subprocess.CompletedProcess[bytes]) -> str:
    return completed.stderr.decode("utf-8")


class CleanTextTests(unittest.TestCase):
    def test_removes_greeting_preview_and_closer_chain(self) -> None:
        result = clean_chat_residue.clean_text("Great question! Here's a summary. The shop opens Friday. I hope this helps!")
        self.assertTrue(result.changed)
        self.assertEqual(result.text, "The shop opens Friday.")
        self.assertEqual([item.label for item in result.removed], ["greeting", "preview", "closer"])
        self.assertEqual([item.text for item in result.removed], ["Great question!", "Here's a summary.", "I hope this helps!"])

    def test_removes_wrapper_families(self) -> None:
        cases = {
            "Excellent question. The shop opens Friday.": "The shop opens Friday.",
            "You're absolutely right! The shop opens Friday.": "The shop opens Friday.",
            "Certainly! The shop opens Friday.": "The shop opens Friday.",
            "I'd be happy to help with that. The shop opens Friday.": "The shop opens Friday.",
            "Happy to help! The shop opens Friday.": "The shop opens Friday.",
            "Here's a summary. The shop opens Friday.": "The shop opens Friday.",
            "The shop opens Friday. I hope this helps!": "The shop opens Friday.",
            "The shop opens Friday. Hope that helps.": "The shop opens Friday.",
            "The shop opens Friday. Let me know if you'd like a deeper dive.": "The shop opens Friday.",
            "The shop opens Friday. Let me know if you'd like me to expand that.": "The shop opens Friday.",
            "The shop opens Friday. Let me know if you want me to shorten it.": "The shop opens Friday.",
            "The shop opens Friday. Let me know if you have any other questions.": "The shop opens Friday.",
            "The shop opens Friday. Let me know if you need anything else.": "The shop opens Friday.",
            "The shop opens Friday. Is there anything else I can help you with?": "The shop opens Friday.",
            "The shop opens Friday. Want me to go deeper?": "The shop opens Friday.",
            "The shop opens Friday. Would you like me to walk you through it?": "The shop opens Friday.",
            "The shop opens Friday. Feel free to ask if you have questions.": "The shop opens Friday.",
            "The shop opens Friday. Don't hesitate to reach out.": "The shop opens Friday.",
            "The shop opens Friday. I'm here if you have any questions.": "The shop opens Friday.",
            "The shop opens Friday. I'm here if you need anything else.": "The shop opens Friday.",
        }
        for before, expected in cases.items():
            with self.subTest(before=before):
                result = clean_chat_residue.clean_text(before)
                self.assertTrue(result.changed)
                self.assertEqual(result.text, expected)

    def test_keeps_genuine_requests_and_human_phrases(self) -> None:
        cases = [
            "Let me know by noon if you can cover the shift. Otherwise I'll ask Jo.",
            "Want me to send the report by Friday?",
            "Would you like me to book the room for Thursday?",
            "Feel free to reach out to us by replying to this email by noon tomorrow to request a full refund.",
            "Feel free to ask questions at the end of the session.",
            "Let me know if you'd like more details about the invoice by Friday.",
            "Let me know if you'd like me to send the contract today.",
            "She asked a great question about caching.",
            "Certainly, we can move the meeting.",
            "You're right about the deadline.",
            "You're absolutely right about the deadline.",
            "Happy to help with the move on Saturday.",
            "I'm here if you need help with the invoice.",
            "I hope this helps the team hit the deadline.",
        ]
        for text in cases:
            with self.subTest(text=text):
                result = clean_chat_residue.clean_text(text)
                self.assertFalse(result.changed)
                self.assertEqual(result.text, text)
                self.assertEqual(result.removed, ())

    def test_removes_interior_closer_before_signoff(self) -> None:
        result = clean_chat_residue.clean_text("Body. I hope this helps! Thanks, Alex.")
        self.assertEqual(result.text, "Body. Thanks, Alex.")
        self.assertEqual(len(result.removed), 1)

    def test_removes_adjacent_closers_without_trailing_space(self) -> None:
        text = "The shop opens Friday. Want me to go deeper? Let me know if you'd like a deeper dive."
        result = clean_chat_residue.clean_text(text)
        self.assertEqual(result.text, "The shop opens Friday.")

    def test_removed_wrapper_records_line_and_column(self) -> None:
        result = clean_chat_residue.clean_text("Intro.\n\nGreat question! Body.")
        self.assertEqual(result.text, "Intro.\n\nBody.")
        self.assertEqual(result.removed[0].line, 3)
        self.assertEqual(result.removed[0].column, 1)

    def test_preserves_direct_quotations(self) -> None:
        cases = [
            'She said, "Great question! I hope this helps." The shop opens Friday.',
            "She said, 'Great question! I hope this helps.' The shop opens Friday.",
            "She said, \u201cGreat question! I hope this helps.\u201d The shop opens Friday.",
        ]
        for text in cases:
            with self.subTest(text=text):
                result = clean_chat_residue.clean_text(text)
                self.assertFalse(result.changed)
                self.assertEqual(result.text, text)

    def test_preserves_blockquotes(self) -> None:
        text = "> Great question! The shop opens Friday. I hope this helps.\n"
        result = clean_chat_residue.clean_text(text)
        self.assertFalse(result.changed)
        self.assertEqual(result.text, text)

    def test_preserves_code_blocks_inline_code_and_urls(self) -> None:
        text = (
            "Great question! The shop opens Friday.\n\n"
            "```text\nGreat question! I hope this helps!\n```\n\n"
            "Run `I hope this helps! --now` or see https://example.com/Great-question!/I-hope-this-helps!.\n"
        )
        result = clean_chat_residue.clean_text(text)
        self.assertEqual(
            result.text,
            "The shop opens Friday.\n\n"
            "```text\nGreat question! I hope this helps!\n```\n\n"
            "Run `I hope this helps! --now` or see https://example.com/Great-question!/I-hope-this-helps!.\n",
        )

    def test_preserves_frontmatter_and_crlf(self) -> None:
        text = "---\r\ntitle: Great question!\r\n---\r\n\r\nGreat question! The shop opens Friday.\r\n"
        result = clean_chat_residue.clean_text(text)
        self.assertEqual(result.text, "---\r\ntitle: Great question!\r\n---\r\n\r\nThe shop opens Friday.\r\n")

    def test_protected_text_between_wrappers_survives(self) -> None:
        first = clean_chat_residue.clean_text('Great question! "The shop opens Friday." Next.')
        self.assertEqual(first.text, '"The shop opens Friday." Next.')
        second = clean_chat_residue.clean_text('"The shop opens Friday." I hope this helps!')
        self.assertEqual(second.text, '"The shop opens Friday."')
        third = clean_chat_residue.clean_text("Before. `code` I hope this helps!")
        self.assertEqual(third.text, "Before. `code`")

    def test_headings_links_and_tables_are_not_wrappers(self) -> None:
        text = (
            "## Great question!\n\n"
            "See [I hope this helps!](https://example.com/Great-question!) now.\n\n"
            "| Great question! | The shop opens Friday. |\n|---|---|\n"
        )
        result = clean_chat_residue.clean_text(text)
        self.assertFalse(result.changed)
        self.assertEqual(result.text, text)

    def test_wrapper_after_heading_without_blank_line(self) -> None:
        result = clean_chat_residue.clean_text("## Answer\nGreat question! Body.")
        self.assertEqual(result.text, "## Answer\nBody.")

    def test_wrapper_only_paragraphs_are_dropped_cleanly(self) -> None:
        between = clean_chat_residue.clean_text("Before.\n\nGreat question!\n\nAfter.")
        self.assertEqual(between.text, "Before.\n\nAfter.")
        start = clean_chat_residue.clean_text("Great question!\n\nBody.")
        self.assertEqual(start.text, "Body.")
        end = clean_chat_residue.clean_text("Body.\n\nI hope this helps!")
        self.assertEqual(end.text, "Body.")
        middle = clean_chat_residue.clean_text("Great question!\n\nBody.\n\nI hope this helps!")
        self.assertEqual(middle.text, "Body.")
        with_newline = clean_chat_residue.clean_text("Body.\n\nI hope this helps!\n")
        self.assertEqual(with_newline.text, "Body.\n")
        crlf_with_newline = clean_chat_residue.clean_text("Body.\r\n\r\nI hope this helps!\r\n")
        self.assertEqual(crlf_with_newline.text, "Body.\r\n")

    def test_indentation_before_wrapper_is_preserved(self) -> None:
        result = clean_chat_residue.clean_text("  Great question! Body.")
        self.assertEqual(result.text, "  Body.")

    def test_cleaning_is_idempotent(self) -> None:
        text = "Great question! The shop opens Friday. Want me to go deeper?"
        first = clean_chat_residue.clean_text(text)
        second = clean_chat_residue.clean_text(first.text)
        self.assertEqual(first.text, "The shop opens Friday.")
        self.assertFalse(second.changed)
        self.assertEqual(second.removed, ())

    def test_empty_and_whitespace_text(self) -> None:
        self.assertEqual(clean_chat_residue.clean_text("").text, "")
        whitespace = "  \n\n\t\n"
        result = clean_chat_residue.clean_text(whitespace)
        self.assertFalse(result.changed)
        self.assertEqual(result.text, whitespace)


class CliTests(unittest.TestCase):
    def test_default_mode_prints_cleaned_text_without_writing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "draft.md"
            original = "Great question! The shop opens Friday. I hope this helps!\n"
            draft.write_bytes(original.encode("utf-8"))
            result = run_cli(str(draft))
            self.assertEqual(result.returncode, 0, error_text(result))
            self.assertEqual(output_text(result), "The shop opens Friday.\n")
            self.assertEqual(draft.read_text(encoding="utf-8"), original)

    def test_stdin_and_text_modes(self) -> None:
        piped = run_cli("-", stdin="Great question! Body.")
        self.assertEqual(piped.returncode, 0, error_text(piped))
        self.assertEqual(output_text(piped), "Body.")
        no_args = run_cli(stdin="Great question! Body.")
        self.assertEqual(no_args.returncode, 0, error_text(no_args))
        self.assertEqual(output_text(no_args), "Body.")
        direct = run_cli("--text", "Body. Want me to go deeper?")
        self.assertEqual(direct.returncode, 0, error_text(direct))
        self.assertEqual(output_text(direct), "Body.")
        direct_missing = run_cli("--text", "Body.")
        self.assertEqual(output_text(direct_missing), "Body.")

    def test_default_mode_json(self) -> None:
        result = run_cli("--text", "Great question! Body. I hope this helps!", "--format", "json")
        self.assertEqual(result.returncode, 0, error_text(result))
        payload = json.loads(output_text(result))
        self.assertEqual(payload["path"], "<text>")
        self.assertEqual(payload["text"], "Body.")
        self.assertTrue(payload["changed"])
        self.assertEqual([item["label"] for item in payload["removed"]], ["greeting", "closer"])

    def test_check_mode_exit_codes_and_no_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "draft.md"
            original = "Great question! Body.\n"
            draft.write_text(original, encoding="utf-8")
            changed = run_cli(str(draft), "--check")
            self.assertEqual(changed.returncode, 1, error_text(changed))
            self.assertIn("would remove 1 wrapper", output_text(changed))
            self.assertIn("Great question!", output_text(changed))
            self.assertEqual(draft.read_text(encoding="utf-8"), original)
            clean_draft = Path(tmp) / "clean.md"
            clean_draft.write_text("Body.\n", encoding="utf-8")
            clean = run_cli(str(clean_draft), "--check")
            self.assertEqual(clean.returncode, 0, error_text(clean))
            self.assertIn("unchanged", output_text(clean))
            direct = run_cli("--check", "--text", "Great question! Body.")
            self.assertEqual(direct.returncode, 1)
            direct_clean = run_cli("--check", "--text", "Body.")
            self.assertEqual(direct_clean.returncode, 0)

    def test_check_mode_json_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "draft.md"
            draft.write_text("Intro.\n\nGreat question! Body.\n", encoding="utf-8")
            result = run_cli(str(draft), "--check", "--format", "json")
            self.assertEqual(result.returncode, 1, error_text(result))
            payload = json.loads(output_text(result))
            self.assertEqual(payload["mode"], "check")
            self.assertTrue(payload["changed"])
            self.assertEqual(payload["removed_count"], 1)
            self.assertEqual(payload["files_checked"], 1)
            item = payload["files"][0]
            self.assertEqual(item["path"], str(draft))
            self.assertTrue(item["changed"])
            self.assertEqual(item["removed"][0]["line"], 3)
            self.assertEqual(item["removed"][0]["column"], 1)
            self.assertEqual(item["removed"][0]["text"], "Great question!")

    def test_write_mode_updates_file_and_preserves_bom_and_crlf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "draft.md"
            original = "\ufeffIntro.\r\n\r\nGreat question! Body.\r\n\r\nI hope this helps!\r\n"
            draft.write_bytes(original.encode("utf-8"))
            result = run_cli(str(draft), "--write")
            self.assertEqual(result.returncode, 0, error_text(result))
            self.assertIn("removed 2 wrappers", output_text(result))
            written = draft.read_bytes()
            self.assertTrue(written.startswith(b"\xef\xbb\xbf"))
            self.assertEqual(written.decode("utf-8-sig"), "Intro.\r\n\r\nBody.\r\n")
            again = run_cli(str(draft), "--write")
            self.assertEqual(again.returncode, 0, error_text(again))
            self.assertIn("unchanged", output_text(again))
            self.assertEqual(draft.read_bytes(), written)

    def test_write_mode_multiple_files_and_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "one.md"
            second = Path(tmp) / "two.md"
            first.write_text("Great question! One.\n", encoding="utf-8")
            second.write_text("Two.\n", encoding="utf-8")
            result = run_cli(str(first), str(second), "--write", "--format", "json")
            self.assertEqual(result.returncode, 0, error_text(result))
            payload = json.loads(output_text(result))
            self.assertEqual(payload["mode"], "write")
            self.assertEqual(payload["files_checked"], 2)
            self.assertEqual(payload["removed_count"], 1)
            self.assertTrue(payload["changed"])
            self.assertEqual(first.read_text(encoding="utf-8"), "One.\n")
            self.assertEqual(second.read_text(encoding="utf-8"), "Two.\n")
            check = run_cli(str(first), str(second), "--check")
            self.assertEqual(check.returncode, 0, error_text(check))

    def test_check_multiple_files_returns_one_when_any_change(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clean = Path(tmp) / "clean.md"
            dirty = Path(tmp) / "dirty.md"
            clean.write_text("Body.\n", encoding="utf-8")
            dirty.write_text("I hope this helps! Body.\n", encoding="utf-8")
            result = run_cli(str(clean), str(dirty), "--check")
            self.assertEqual(result.returncode, 1, error_text(result))
            self.assertIn("unchanged", output_text(result))
            self.assertIn("would remove 1 wrapper", output_text(result))

    def test_argument_errors_and_missing_file(self) -> None:
        default_multiple = run_cli("a.md", "b.md")
        self.assertEqual(default_multiple.returncode, 2)
        self.assertIn("one input", error_text(default_multiple))
        write_text = run_cli("--text", "Great question! Body.", "--write")
        self.assertEqual(write_text.returncode, 2)
        write_stdin = run_cli("-", "--write")
        self.assertEqual(write_stdin.returncode, 2)
        both_modes = run_cli("draft.md", "--check", "--write")
        self.assertEqual(both_modes.returncode, 2)
        missing = run_cli("does-not-exist.md")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("Cannot read does-not-exist.md", error_text(missing))
        self.assertNotIn("Traceback", error_text(missing))
        missing_write = run_cli("does-not-exist.md", "--write")
        self.assertEqual(missing_write.returncode, 2)
        self.assertIn("Cannot read does-not-exist.md", error_text(missing_write))

    def test_non_utf8_file_is_a_clean_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.md"
            bad.write_bytes(b"Great question! \xff\xfe\n")
            result = run_cli(str(bad), "--check")
            self.assertEqual(result.returncode, 2)
            self.assertIn("Cannot read", error_text(result))
            self.assertNotIn("Traceback", error_text(result))


if __name__ == "__main__":
    unittest.main()
