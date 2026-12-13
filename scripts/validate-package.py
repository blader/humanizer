#!/usr/bin/env python3
"""Check Humanizer's package files without external dependencies."""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def read_package_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        raise SystemExit(f"Cannot read {path.relative_to(ROOT)}: {error}")


SKILL_PATH = ROOT / "SKILL.md"
SKILL = read_package_file(SKILL_PATH)
README = read_package_file(ROOT / "README.md")
CHANGELOG = read_package_file(ROOT / "CHANGELOG.md")
try:
    PLUGIN = json.loads(read_package_file(ROOT / ".claude-plugin" / "plugin.json"))
except json.JSONDecodeError as error:
    raise SystemExit(f"Fix the JSON in .claude-plugin/plugin.json: {error}")
try:
    CURSOR_PLUGIN = json.loads(
        read_package_file(ROOT / ".cursor-plugin" / "plugin.json")
    )
except json.JSONDecodeError as error:
    raise SystemExit(f"Fix the JSON in .cursor-plugin/plugin.json: {error}")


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
}
if len(package_versions) != 1:
    raise SystemExit(
        f"Use one package version in all files: {sorted(package_versions)}"
    )

persian_skill = Path("skills/persian-humanizer/SKILL.md")
expected_skills = {Path("SKILL.md"), persian_skill}
skill_files = {path.relative_to(ROOT) for path in ROOT.rglob("SKILL.md")}
if skill_files != expected_skills or any((ROOT / path).is_symlink() for path in expected_skills):
    raise SystemExit("Keep the root and Persian skill entry points as regular files")
if SKILL_PATH.read_bytes() != (ROOT / persian_skill).read_bytes():
    raise SystemExit("Keep the two Persian SKILL.md files identical")
if PLUGIN.get("skills") != ["./"]:
    raise SystemExit("Point the Claude plugin skill loader at the repo root")
if "skills" in CURSOR_PLUGIN:
    raise SystemExit("Omit skills from the Cursor plugin so it loads the root SKILL.md")

skill_description = " ".join(
    require_match(
        re.search(r"(?m)^description: \|\n((?:  .*\n)+)", yaml_metadata + "\n"),
        "Write the SKILL.md description as an indented block",
    ).group(1).split()
)
MARKETPLACE = json.loads(read_package_file(ROOT / ".claude-plugin" / "marketplace.json"))
package_name = "persian-humanizer"
pi_package = json.loads(read_package_file(ROOT / "package.json"))
plugins = MARKETPLACE.get("plugins", [])
if (
    not re.search(rf"(?m)^name: {package_name}$", yaml_metadata)
    or len(plugins) != 1
    or any(
        manifest.get("name") != package_name
        for manifest in (PLUGIN, CURSOR_PLUGIN, MARKETPLACE, pi_package, *plugins)
    )
):
    raise SystemExit("Use persian-humanizer in the skill and all package manifests")

package_descriptions = {
    str(PLUGIN.get("description", "")),
    str(pi_package.get("description", "")),
    str(CURSOR_PLUGIN.get("description", "")),
    *(str(plugin.get("description", "")) for plugin in MARKETPLACE.get("plugins", [])),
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
if pattern_numbers != list(range(1, 27)):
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
if "## ۲۶ الگوی بازنویسی" not in README:
    raise SystemExit("Include the Persian pattern index in README.md")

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

print(f"Persian Humanizer package v{skill_version} is valid")
