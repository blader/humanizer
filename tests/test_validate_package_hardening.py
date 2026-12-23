"""Regression tests for scripts/validate-package.py hardening."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def package_copy() -> Iterator[Path]:
    with tempfile.TemporaryDirectory() as tmp:
        destination = Path(tmp) / "package"
        shutil.copytree(
            ROOT,
            destination,
            ignore=shutil.ignore_patterns(".git", "tests", "__pycache__", ".pytest_cache"),
        )
        yield destination


def run_validator(package: Path) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, str(package / "scripts" / "validate-package.py")],
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        cwd=package,
        env=env,
        timeout=30,
    )


def combined_output(result: subprocess.CompletedProcess[str]) -> str:
    return result.stdout + result.stderr


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


class ValidPackageTests(unittest.TestCase):
    def test_valid_package_copy_passes(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        version = re.search(r'(?m)^\s+version:\s*"([^"]+)"', skill)
        self.assertIsNotNone(version)
        with package_copy() as package:
            result = run_validator(package)
            self.assertEqual(result.returncode, 0, combined_output(result))
            self.assertEqual(result.stdout.strip(), f"Humanizer package v{version.group(1)} is valid")
            self.assertEqual(result.stderr, "")

    def test_crlf_checkout_still_passes(self) -> None:
        with package_copy() as package:
            for path in (
                package / "SKILL.md",
                package / "README.md",
                package / "CHANGELOG.md",
                package / "skills" / "humanizer" / "SKILL.md",
                package / ".claude-plugin" / "plugin.json",
                package / ".claude-plugin" / "marketplace.json",
                package / ".cursor-plugin" / "plugin.json",
                package / ".codex-plugin" / "plugin.json",
            ):
                data = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                path.write_bytes(data)
            result = run_validator(package)
            self.assertEqual(result.returncode, 0, combined_output(result))
            self.assertIn("is valid", result.stdout)

    def test_empty_marketplace_plugins_list_still_passes(self) -> None:
        with package_copy() as package:
            path = package / ".claude-plugin" / "marketplace.json"
            marketplace = json.loads(path.read_text(encoding="utf-8"))
            marketplace["plugins"] = []
            write_json(path, marketplace)
            result = run_validator(package)
            self.assertEqual(result.returncode, 0, combined_output(result))


class DecodeAndJsonTests(unittest.TestCase):
    def test_invalid_utf8_fails_with_plain_message(self) -> None:
        relative_paths = (
            "SKILL.md",
            "README.md",
            "CHANGELOG.md",
            ".claude-plugin/plugin.json",
            ".claude-plugin/marketplace.json",
        )
        for relative in relative_paths:
            with self.subTest(path=relative), package_copy() as package:
                write_bytes(package / relative, b"\xff\xfe\x00not utf-8\n")
                result = run_validator(package)
                self.assertEqual(result.returncode, 1)
                output = combined_output(result)
                self.assertIn(f"Cannot read {relative}", result.stderr)
                self.assertNotIn("Traceback", output)

    def test_missing_package_files_fail_with_plain_messages(self) -> None:
        for relative in ("SKILL.md", "CHANGELOG.md", ".claude-plugin/marketplace.json"):
            with self.subTest(path=relative), package_copy() as package:
                (package / relative).unlink()
                result = run_validator(package)
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"Cannot read {relative}", result.stderr)
                self.assertNotIn("Traceback", combined_output(result))

    def test_non_object_plugin_json_fails_cleanly(self) -> None:
        for directory in (".claude-plugin", ".cursor-plugin", ".codex-plugin"):
            relative = f"{directory}/plugin.json"
            for value in ([], "humanizer", None, 42):
                with self.subTest(path=relative, value=value), package_copy() as package:
                    write_json(package / relative, value)
                    result = run_validator(package)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(f"{relative} must contain a JSON object", result.stderr)
                    self.assertNotIn("Traceback", combined_output(result))

    def test_malformed_plugin_json_keeps_plain_message(self) -> None:
        for directory in (".claude-plugin", ".cursor-plugin", ".codex-plugin"):
            relative = f"{directory}/plugin.json"
            with self.subTest(path=relative), package_copy() as package:
                (package / relative).write_text("{not valid json", encoding="utf-8")
                result = run_validator(package)
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"Fix the JSON in {relative}", result.stderr)
                self.assertNotIn("Traceback", combined_output(result))

    def test_malformed_marketplace_json_fails_cleanly(self) -> None:
        with package_copy() as package:
            path = package / ".claude-plugin" / "marketplace.json"
            path.write_text('{"plugins": [}', encoding="utf-8")
            result = run_validator(package)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Fix the JSON in .claude-plugin/marketplace.json", result.stderr)
            self.assertNotIn("Traceback", combined_output(result))

    def test_non_object_marketplace_root_fails_cleanly(self) -> None:
        for value in ([], "humanizer", None, 42):
            with self.subTest(value=value), package_copy() as package:
                write_json(package / ".claude-plugin" / "marketplace.json", value)
                result = run_validator(package)
                self.assertEqual(result.returncode, 1)
                self.assertIn(".claude-plugin/marketplace.json must contain a JSON object", result.stderr)
                self.assertNotIn("Traceback", combined_output(result))

    def test_marketplace_plugins_must_be_a_list_of_objects(self) -> None:
        invalid_values = [
            {},
            {"name": "humanizer"},
            {"plugins": "humanizer"},
            {"plugins": {"name": "humanizer"}},
            {"plugins": ["humanizer"]},
            {"plugins": [None]},
            {"plugins": [{"name": "humanizer"}, "other"]},
        ]
        for value in invalid_values:
            with self.subTest(value=value), package_copy() as package:
                write_json(package / ".claude-plugin" / "marketplace.json", value)
                result = run_validator(package)
                self.assertEqual(result.returncode, 1)
                self.assertIn(
                    "List marketplace plugins as JSON objects in .claude-plugin/marketplace.json",
                    result.stderr,
                )
                self.assertNotIn("Traceback", combined_output(result))


class ExistingValidationTests(unittest.TestCase):
    def test_existing_failures_keep_their_messages(self) -> None:
        with package_copy() as package:
            plugin_path = package / ".claude-plugin" / "plugin.json"
            plugin = json.loads(plugin_path.read_text(encoding="utf-8"))
            plugin["version"] = "0.0.1"
            write_json(plugin_path, plugin)
            result = run_validator(package)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Use one package version in all files", result.stderr)
            self.assertNotIn("Traceback", combined_output(result))

        with package_copy() as package:
            (package / "skills" / "humanizer" / "SKILL.md").unlink()
            result = run_validator(package)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Refresh the GitHub CLI copy", result.stderr)
            self.assertNotIn("Traceback", combined_output(result))

        with package_copy() as package:
            readme_path = package / "README.md"
            readme = readme_path.read_text(encoding="utf-8")
            readme = readme.replace("| 1 | **Not X but Y**", "| 1 | **Not X, but Y**", 1)
            readme_path.write_text(readme, encoding="utf-8")
            result = run_validator(package)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Match the README pattern names to SKILL.md", result.stderr)
            self.assertNotIn("Traceback", combined_output(result))

    def test_duplicate_pattern_number_still_fails(self) -> None:
        with package_copy() as package:
            appended = "\n### 1. Not X but Y\n"
            for relative in ("SKILL.md", "skills/humanizer/SKILL.md"):
                path = package / relative
                path.write_bytes(path.read_bytes() + appended.encode("utf-8"))
            result = run_validator(package)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Use each pattern number once in SKILL.md: [1]", result.stderr)
            self.assertNotIn("Traceback", combined_output(result))


if __name__ == "__main__":
    unittest.main()
