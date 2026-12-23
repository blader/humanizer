#!/usr/bin/env python3
"""Check Humanizer's package files without external dependencies."""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def display_path(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def read_package_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise SystemExit(f"Cannot read {display_path(path)}: {error}")


def read_package_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as error:
        raise SystemExit(f"Cannot read {display_path(path)}: {error}")


def read_json_object(path: Path) -> dict:
    try:
        data = json.loads(read_package_file(path))
    except json.JSONDecodeError as error:
        raise SystemExit(f"Fix the JSON in {display_path(path)}: {error}")
    if not isinstance(data, dict):
        raise SystemExit(f"{display_path(path)} must contain a JSON object")
    return data


def read_plugin(directory: str) -> dict:
    return read_json_object(ROOT / directory / "plugin.json")


SKILL_PATH = ROOT / "SKILL.md"
SKILL = read_package_file(SKILL_PATH)
README = read_package_file(ROOT / "README.md")
CHANGELOG = read_package_file(ROOT / "CHANGELOG.md")
PLUGIN = read_plugin(".claude-plugin")
CURSOR_PLUGIN = read_plugin(".cursor-plugin")
CODEX_PLUGIN = read_plugin(".codex-plugin")


def require_match(match: re.Match[str] | None, message: str) -> re.Match[str]:
    if match is None:
        raise SystemExit(message)
    return match


def numbered_patterns(matches: list[tuple[str, str]], where: str) -> dict[int, str]:
    # A dict keeps only the last entry for a number, so check for repeats first.
    numbers = [int(number) for number, _ in matches]
    repeated = sorted({number for number in numbers if numbers.count(number) > 1})
    if repeated:
        raise SystemExit(f"Use each pattern number once in {where}: {repeated}")
    return {int(number): name for number, name in matches}


yaml_metadata = require_match(
    re.match(r"\A---\n(.*?)\n---\n", SKILL, re.DOTALL),
    "SKILL.md must begin with YAML metadata",
).group(1)

for unsupported_field in ("version:", "compatibility:", "allowed-tools:"):
    if re.search(rf"(?m)^{re.escape(unsupported_field)}", yaml_metadata):
        raise SystemExit(f"Remove unsupported YAML field: {unsupported_field[:-1]}")

skill_version = require_match(
    re.search(r'(?m)^\s+version:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+)["\']?\s*$', yaml_metadata),
    "Add metadata.version to SKILL.md as a three-part version",
).group(1)
changelog_version = require_match(
    re.search(r"(?m)^## ([0-9]+\.[0-9]+\.[0-9]+)$", CHANGELOG),
    "Add a version heading to CHANGELOG.md",
).group(1)

package_versions = {
    skill_version,
    changelog_version,
    str(PLUGIN.get("version", "")),
    str(CURSOR_PLUGIN.get("version", "")),
    str(CODEX_PLUGIN.get("version", "")),
}
if len(package_versions) != 1:
    raise SystemExit(
        f"Use one package version in all files: {sorted(package_versions)}"
    )

# GitHub CLI reads blobs directly, so a symlink would install its target path as text.
# Download ZIP omits the CLI copy through .gitattributes.
cli_skill = ROOT / "skills" / "humanizer" / "SKILL.md"
expected = {SKILL_PATH}
if (ROOT / ".git").exists() or (ROOT / "skills").exists():
    expected.add(cli_skill)
    if (
        not cli_skill.is_file()
        or cli_skill.is_symlink()
        or read_package_bytes(cli_skill) != read_package_bytes(SKILL_PATH)
    ):
        raise SystemExit("Refresh the GitHub CLI copy: cp SKILL.md skills/humanizer/SKILL.md")
if SKILL_PATH.is_symlink() or set(ROOT.rglob("SKILL.md")) != expected:
    raise SystemExit("Keep only the root SKILL.md and its GitHub CLI copy")
if PLUGIN.get("skills") != ["./"]:
    raise SystemExit("Point the Claude plugin skill loader at the repo root")
if CURSOR_PLUGIN.get("name") != "humanizer":
    raise SystemExit("Set the Cursor plugin name to humanizer")
if "skills" in CURSOR_PLUGIN:
    raise SystemExit("Omit skills from the Cursor plugin so it loads the root SKILL.md")

skill_description = " ".join(
    require_match(
        re.search(r"(?m)^description: \|\n((?:  .*\n)+)", yaml_metadata + "\n"),
        "Write the SKILL.md description as an indented block",
    ).group(1).split()
)
MARKETPLACE = read_json_object(ROOT / ".claude-plugin" / "marketplace.json")
MARKETPLACE_PLUGINS = MARKETPLACE.get("plugins")
if not isinstance(MARKETPLACE_PLUGINS, list) or not all(
    isinstance(plugin, dict) for plugin in MARKETPLACE_PLUGINS
):
    raise SystemExit(
        "List marketplace plugins as JSON objects in .claude-plugin/marketplace.json"
    )
package_descriptions = {
    str(PLUGIN.get("description", "")),
    str(CURSOR_PLUGIN.get("description", "")),
    str(CODEX_PLUGIN.get("description", "")),
    *(str(plugin.get("description", "")) for plugin in MARKETPLACE_PLUGINS),
}
if len(package_descriptions) != 1 or not skill_description.startswith(
    next(iter(package_descriptions))
):
    raise SystemExit(
        "Use the first sentence of the SKILL.md description in every plugin manifest: "
        f"{sorted(package_descriptions)}"
    )


skill_patterns = numbered_patterns(
    re.findall(r"(?m)^### ([0-9]+)\. (.+)$", SKILL), "SKILL.md"
)
pattern_numbers = list(skill_patterns)
pattern_count = len(pattern_numbers)
if pattern_count == 0 or pattern_numbers != list(range(1, pattern_count + 1)):
    raise SystemExit(f"Number SKILL.md patterns from 1 upward without gaps: {pattern_numbers}")

readme_patterns = numbered_patterns(
    re.findall(r"(?m)^\| ([0-9]+) \| \*\*(.+?)\*\*", README), "the README tables"
)
if sorted(readme_patterns) != pattern_numbers:
    raise SystemExit(
        f"List patterns 1 through {pattern_count} once each in the README tables: {sorted(readme_patterns)}"
    )
renamed = [
    f"{number}: {readme_patterns[number]!r} should be {name!r}"
    for number, name in skill_patterns.items()
    if readme_patterns[number] != name
]
if renamed:
    raise SystemExit("Match the README pattern names to SKILL.md: " + "; ".join(renamed))
if f"## The {pattern_count} patterns" not in README:
    raise SystemExit(f"Title the README pattern section 'The {pattern_count} patterns'")

# A renumber can leave a section reference pointing at the wrong pattern or at
# nothing. CHANGELOG.md keeps the numbers each release used, so read SKILL.md only.
skill_references = sorted({int(number) for number in re.findall(r"§([0-9]+)", SKILL)})
missing_patterns = [
    number for number in skill_references if not 1 <= number <= pattern_count
]
if missing_patterns:
    raise SystemExit(
        f"Point every SKILL.md section reference at a pattern from 1 to "
        f"{pattern_count}: {missing_patterns}"
    )

# Every word of SKILL.md is read on each use, so the budget is in words.
skill_words = len(SKILL.split())
if skill_words > 5500:
    raise SystemExit(f"Keep SKILL.md at 5,500 words or fewer; it has {skill_words}")

print(f"Humanizer package v{skill_version} is valid")
