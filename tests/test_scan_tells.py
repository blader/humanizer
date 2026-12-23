"""Tests for scripts/scan-tells.py."""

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
SCRIPT = ROOT / "scripts" / "scan-tells.py"

SPEC = importlib.util.spec_from_file_location("scan_tells", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
scan_tells = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = scan_tells
SPEC.loader.exec_module(scan_tells)


POSITIVE_EXAMPLES = {
    1: "It's not just a faster build tool. It's a workflow upgrade that saves hours every week.",
    2: "We cut cold starts in half. No hacks. No workarounds. That's the real win.",
    3: "Trust is the currency of remote work. At its core, it's about keeping commitments across time zones.",
    4: "Here's what you need to know. Sharing a build folder saves space. The part nobody tells you about? One checkout can run another checkout's code.",
    5: "I'm not saying documentation doesn't matter. You could categorize the problem another way, but the issue is whether the agent can use the instruction when it acts.",
    6: "The workshop offers connection, collaboration, and community. Each person brings a draft.",
    7: "We checked the logs. We checked the config. We restarted the worker.",
    8: "The rollout - delayed twice already - starts Monday - assuming QA signs off.",
    9: "It could potentially be argued that the survey might suggest returns are rising.",
    10: "The process is well-documented.",
    11: "An error was made on our end and you were charged twice. A refund was issued today.",
    12: "Let's delve into the intricate pricing landscape. Plans start at $9 per seat.",
    13: "Opening our Chicago office marks a pivotal moment for our Midwest customers.",
    14: "He was associated with Acme Corp, which he co-founded in 2021.",
    15: "Revenue grew 18% in Q3, underscoring strong execution and reflecting growing demand.",
    16: "Nestled in the heart of downtown, our boutique hotel offers breathtaking skyline views and an unmatched guest experience.",
    17: "Industry experts say long forms hurt conversion. In our test, 7 of 10 users dropped off at step three.",
    18: "The CLI serves as the main interface and features built-in retries.",
    19: "Your **link** expires in **24 hours**, and the **host** can send a new one.",
    20: "## ?? All Six Options, On One Screen",
    21: 'Click \u201cSave\u201d, then "Close".',
    22: "Great question! The shop opens Friday. I hope this helps.",
    23: "Information about her early life is not publicly available, suggesting she prefers to maintain a low profile.",
    24: "## Uptime\n\nUptime is critical. We promise 99.9% uptime per 30-day month.",
    25: "The table below compares seasonal fares. July tickets cost twice as much as May tickets.",
    26: "As you know, we agreed that we need 99% of requests under 400 ms before launch. Across 41,228 requests, 99.4% finished under 400 ms, so we can ship today.",
}


def patterns_of(text: str, **kwargs) -> set[int]:
    return {finding.pattern for finding in scan_tells.scan_text(text, **kwargs)}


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


class PatternCoverageTests(unittest.TestCase):
    def test_every_pattern_has_a_positive_example(self) -> None:
        self.assertEqual(set(POSITIVE_EXAMPLES), set(range(1, 27)))
        for number, text in POSITIVE_EXAMPLES.items():
            with self.subTest(pattern=number, text=text):
                self.assertIn(number, patterns_of(text))

    def test_pattern_names_match_skill_headings(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        import re

        headings = {
            int(number): name
            for number, name in re.findall(r"(?m)^### ([0-9]+)\. (.+)$", skill)
        }
        self.assertEqual(scan_tells.PATTERN_NAMES, headings)

    def test_finding_sorting_and_fields(self) -> None:
        text = "Great question! It's not just fast, but reliable. I hope this helps."
        findings = scan_tells.scan_text(text)
        keys = [(item.line, item.column, item.pattern) for item in findings]
        self.assertEqual(keys, sorted(keys))
        by_pattern = {item.pattern: item for item in findings}
        self.assertEqual(by_pattern[1].name, "Not X but Y")
        self.assertEqual(by_pattern[22].name, "Chatbot residue")
        for finding in findings:
            self.assertIn(finding.severity, scan_tells.SEVERITIES)
            self.assertTrue(finding.match)
            self.assertTrue(finding.excerpt)
            self.assertTrue(finding.advice)

    def test_colon_reveal_and_other_staged_forms(self) -> None:
        for text in (
            "The best part: it learns.",
            "The hard part is picking a date nobody argues about.",
            "We're thrilled to announce the new pricing.",
            "Let's dive in.",
            "Here's the thing about invoices.",
        ):
            with self.subTest(text=text):
                self.assertIn(4, patterns_of(text))

    def test_weak_patterns_need_context(self) -> None:
        self.assertIn(10, patterns_of("The process is well-documented."))
        self.assertNotIn(10, patterns_of("We have a well-documented process."))


class FalsePositiveGuardTests(unittest.TestCase):
    def test_quotations_are_protected_by_default(self) -> None:
        text = 'She wrote, "It\'s not just fast, but reliable. Great question! I hope this helps."'
        self.assertNotIn(1, patterns_of(text))
        self.assertNotIn(22, patterns_of(text))
        self.assertIn(1, patterns_of(text, include_quotes=True))
        self.assertIn(22, patterns_of(text, include_quotes=True))

    def test_blockquotes_are_protected_by_default(self) -> None:
        text = "> Great question! The rollout - one - two - starts Monday."
        self.assertEqual(patterns_of(text), set())
        self.assertIn(22, patterns_of(text, include_quotes=True))

    def test_code_and_urls_are_protected(self) -> None:
        text = (
            "```text\nIt's not just fast, but reliable. Great question!\n```\n\n"
            "Run `delve --intricate --pivotal` or visit https://example.com/not-just-fast-but-good.\n"
        )
        self.assertEqual(patterns_of(text), set())

    def test_frontmatter_is_protected(self) -> None:
        text = '---\ntitle: "It\'s not just fast, but reliable."\n---\n\nThe shop opens Friday.\n'
        self.assertEqual(patterns_of(text), set())

    def test_yaml_and_numeric_dashes_are_kept(self) -> None:
        text = "Temperatures were 20\u201325 \u00b0C, the vote was 7-2, and see pp. 12-18.\n\nI was going to say yes - then I saw the deposit."
        self.assertNotIn(8, patterns_of(text))

    def test_repeated_dash_connectors_are_flagged(self) -> None:
        text = "The rollout - delayed twice already - starts Monday - assuming QA signs off."
        self.assertIn(8, patterns_of(text))

    def test_deliberate_rhythm_is_not_flagged_as_repeated_openings(self) -> None:
        self.assertNotIn(7, patterns_of("She came. She saw. She conquered."))
        self.assertIn(7, patterns_of("We checked the logs. We checked the config. We restarted the worker."))

    def test_literal_quietly_and_plain_is_are_has_are_kept(self) -> None:
        self.assertNotIn(12, patterns_of("The key was in the lock. I turned it quietly so the dog wouldn't wake up."))
        self.assertIn(12, patterns_of("The team quietly transformed the release process."))
        self.assertNotIn(18, patterns_of("The CLI is the main interface and has built-in retries."))

    def test_real_triad_and_plain_contrast_are_kept(self) -> None:
        self.assertNotIn(6, patterns_of("We tested logs, config, and secrets before the release."))
        self.assertIn(6, patterns_of("The workshop offers connection, collaboration, and community."))
        self.assertNotIn(1, patterns_of("We didn't lose the backups. We lost the encryption keys."))

    def test_plain_let_me_know_and_great_question_noun_are_kept(self) -> None:
        text = "Let me know by noon if you can cover the shift. Otherwise I'll ask Jo. She asked a great question about caching."
        self.assertNotIn(22, patterns_of(text))

    def test_chatbot_residue_phrases_are_flagged(self) -> None:
        for text in (
            "Great question! The shop opens Friday.",
            "I hope this helps.",
            "Let me know if you'd like a deeper dive.",
            "Want me to go deeper?",
            "Here's a summary. They moved the deadline to Thursday.",
            "I'd be happy to help with that. The shop opens Friday.",
            "Feel free to reach out if you have questions.",
        ):
            with self.subTest(text=text):
                self.assertIn(22, patterns_of(text))

    def test_located_and_adjectival_passives_are_kept(self) -> None:
        text = "The office is located by the station. No configuration needed. The report is based on three interviews."
        self.assertNotIn(11, patterns_of(text))
        self.assertIn(11, patterns_of("The report was written by Jo."))
        self.assertIn(11, patterns_of("A refund was issued today."))

    def test_uncited_authority_guard(self) -> None:
        self.assertNotIn(17, patterns_of("Research shows that walks help (Smith et al., 2024)."))
        self.assertIn(17, patterns_of("Research shows that walks help."))

    def test_tables_are_not_treated_as_prose(self) -> None:
        text = "| Rule | Before | After |\n|---|---|---|\n| A | Great question! | The shop opens Friday. |\n| B | Great question! | The shop opens Friday. |"
        self.assertEqual(patterns_of(text), set())

    def test_heading_guards(self) -> None:
        self.assertNotIn(20, patterns_of("## How the six options compare\n\nThe screen shows six options."))
        self.assertNotIn(20, patterns_of("## Editor launch schedule\n\nWe launch on Friday."))
        self.assertIn(20, patterns_of("## The Ultimate Guide to Everything\n\nRead this first."))
        self.assertNotIn(24, patterns_of("## Uptime\n\nWe promise 99.9% uptime per 30-day month."))
        self.assertNotIn(24, patterns_of("## Exports\n\nExports now include refunds."))
        self.assertIn(24, patterns_of("## Security\n\nSecurity matters. We rotate keys weekly."))
        self.assertIn(24, patterns_of("## Getting started\n\nGetting started is easy. Run the installer."))

    def test_bold_guards_and_label_repetition(self) -> None:
        self.assertNotIn(19, patterns_of("Your **link** expires in 24 hours."))
        bullets = "- **Search:** Search now checks invoice numbers.\n- **Exports:** Exports now include refunds."
        self.assertIn(19, patterns_of(bullets))
        self.assertNotIn(19, patterns_of("- **Search:** You can find invoices by number.\n- **Exports:** Refunds are included."))

    def test_curly_quotes_in_code_and_blockquotes_are_kept(self) -> None:
        text = "Use `\u201cSave\u201d` in code.\n\n> Click \u201cSave\u201d, then Close.\n"
        self.assertNotIn(21, patterns_of(text))

    def test_watched_word_clusters_raise_severity(self) -> None:
        single = [item for item in scan_tells.scan_text("The report is crucial.") if item.pattern == 12]
        self.assertEqual(len(single), 1)
        self.assertEqual(single[0].severity, "low")
        cluster = [item for item in scan_tells.scan_text("Additionally, the robust system is crucial.") if item.pattern == 12]
        self.assertEqual({item.severity for item in cluster}, {"medium"})
        self.assertGreaterEqual(len(cluster), 3)


class CliTests(unittest.TestCase):
    def test_text_output_and_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "draft.md"
            draft.write_text("It's not just a faster build tool. It's a workflow upgrade.\n", encoding="utf-8")
            result = run_cli(str(draft))
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("P1 Not X but Y", result.stdout)
            self.assertIn("HIGH", result.stdout)
            self.assertIn("finding", result.stdout)
            relaxed = run_cli(str(draft), "--exit-zero")
            self.assertEqual(relaxed.returncode, 0)
            clean = run_cli("--text", "The shop opens Friday at nine.")
            self.assertEqual(clean.returncode, 0)
            self.assertIn("No AI-writing tells found", clean.stdout)

    def test_json_output_schema(self) -> None:
        result = run_cli(
            "--text",
            "Great question! It's not just fast, but reliable. I hope this helps.",
            "--format",
            "json",
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["summary"]["total"], len(payload["findings"]))
        self.assertEqual(payload["summary"]["score"], sum(scan_tells.SEVERITY_SCORE[item["severity"]] for item in payload["findings"]))
        self.assertEqual(payload["sources"], ["<text>"])
        self.assertTrue(all(item["source"] == "<text>" for item in payload["findings"]))
        self.assertEqual({item["pattern"] for item in payload["findings"]}, {1, 22})
        for field in ("pattern", "name", "severity", "line", "column", "match", "excerpt", "advice"):
            self.assertIn(field, payload["findings"][0])

    def test_pattern_and_severity_filters(self) -> None:
        text = "Great question! Research shows that walks help."
        filtered = run_cli("--text", text, "--pattern", "22", "--format", "json")
        payload = json.loads(filtered.stdout)
        self.assertEqual({item["pattern"] for item in payload["findings"]}, {22})
        high_only = run_cli("--text", text, "--min-severity", "high", "--format", "json")
        high_payload = json.loads(high_only.stdout)
        self.assertEqual({item["pattern"] for item in high_payload["findings"]}, {22})
        medium_plus = run_cli("--text", text, "--min-severity", "medium", "--format", "json")
        medium_payload = json.loads(medium_plus.stdout)
        self.assertEqual({item["pattern"] for item in medium_payload["findings"]}, {17, 22})

    def test_stdin_and_include_quotes(self) -> None:
        quoted = "> Great question! The shop opens Friday.\n"
        hidden = run_cli("-", stdin=quoted)
        self.assertEqual(hidden.returncode, 0)
        shown = run_cli("-", "--include-quotes", "--format", "json", stdin=quoted)
        self.assertEqual(shown.returncode, 1)
        self.assertIn("<stdin>", shown.stdout)
        self.assertEqual({item["pattern"] for item in json.loads(shown.stdout)["findings"]}, {22})

    def test_missing_file_is_a_clean_error(self) -> None:
        result = run_cli("does-not-exist.md")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Cannot read does-not-exist.md", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_invalid_pattern_is_rejected(self) -> None:
        result = run_cli("--text", "Hello.", "--pattern", "99")
        self.assertEqual(result.returncode, 2)
        self.assertIn("1 to 26", result.stderr)


if __name__ == "__main__":
    unittest.main()
