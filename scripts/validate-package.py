#!/usr/bin/env python3
"""Check Humanizer's package files without external dependencies."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path


def _root() -> Path:
    if sys.argv[0].endswith(".py"):
        return Path(sys.argv[0]).resolve().parent.parent
    return Path(os.getcwd())


ROOT: Path = _root()


def read_package_file(rel: str) -> str:
    path: Path = ROOT / rel
    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        raise SystemExit(f"Cannot read {rel}: {error}")
    except RuntimeError as error:
        raise SystemExit(f"Cannot read {rel}: {error}")


def show_strs(items: list[str]) -> str:
    return "[" + ", ".join([repr(item) for item in items]) + "]"


def show_ints(items: list[int]) -> str:
    return "[" + ", ".join([str(item) for item in items]) + "]"


SKILL_PATH = ROOT / "SKILL.md"
SKILL = read_package_file("SKILL.md")
README = read_package_file("README.md")
CHANGELOG = read_package_file("CHANGELOG.md")
try:
    PLUGIN: dict[str, object] = json.loads(read_package_file(".claude-plugin/plugin.json"))
except json.JSONDecodeError as error:
    raise SystemExit(f"Fix the JSON in .claude-plugin/plugin.json: {error}")
try:
    CURSOR_PLUGIN: dict[str, object] = json.loads(
        read_package_file(".cursor-plugin/plugin.json")
    )
except json.JSONDecodeError as error:
    raise SystemExit(f"Fix the JSON in .cursor-plugin/plugin.json: {error}")


def require_match(match: re.Match | None, message: str) -> re.Match:
    if match is None:
        raise SystemExit(message)
    return match


def numbered_patterns(matches: list[tuple[str, str]], where: str) -> dict[int, str]:
    # A dict keeps only the last entry for a number, so check for repeats first.
    numbers: list[int] = []
    for num_text, _name in matches:
        numbers.append(int(num_text))
    repeated_list: list[int] = []
    for number in numbers:
        if numbers.count(number) > 1 and number not in repeated_list:
            repeated_list.append(number)
    repeated = sorted(repeated_list)
    if repeated:
        raise SystemExit("Use each pattern number once in " + where + ": " + show_ints(repeated))
    result: dict[int, str] = {}
    for num_text, pat_name in matches:
        result[int(num_text)] = pat_name
    return result


yaml_metadata: str = str(require_match(
    re.match(r"^---\n(.*?)\n---\n", SKILL, flags=re.S),
    "SKILL.md must begin with YAML metadata",
).group(1))

for unsupported_field in ("version:", "compatibility:", "allowed-tools:"):
    if re.search(rf"^{re.escape(unsupported_field)}", yaml_metadata, flags=re.M):
        raise SystemExit(f"Remove unsupported YAML field: {unsupported_field[:-1]}")

skill_version: str = str(require_match(
    re.search(r'^\s+version:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+)["\']?\s*$', yaml_metadata, flags=re.M),
    "Add metadata.version to SKILL.md as a three-part version",
).group(1))
changelog_version: str = str(require_match(
    re.search(r"^## ([0-9]+\.[0-9]+\.[0-9]+)$", CHANGELOG, flags=re.M),
    "Add a version heading to CHANGELOG.md",
).group(1))

package_versions: set[str] = {str(skill_version), str(changelog_version)}
package_versions.add(str(PLUGIN.get("version", "")))
package_versions.add(str(CURSOR_PLUGIN.get("version", "")))
version_items: list[str] = []
for version_item in package_versions:
    version_items.append(version_item)
if len(package_versions) != 1:
    raise SystemExit(
        "Use one package version in all files: " + show_strs(sorted(version_items))
    )

skill_files: list[str] = []
for dirpath, _dirnames, filenames in os.walk(str(ROOT)):
    for fname in filenames:
        if fname == "SKILL.md":
            skill_files.append(os.path.join(dirpath, fname))
if os.path.islink(str(SKILL_PATH)) or len(skill_files) != 1 or skill_files[0] != str(SKILL_PATH):
    raise SystemExit("Keep one regular SKILL.md at the repo root")
plugin_skills: object = PLUGIN.get("skills")
if not isinstance(plugin_skills, list) or json.dumps(plugin_skills) != '["./"]':
    raise SystemExit("Point the Claude plugin skill loader at the repo root")
cursor_name: object = CURSOR_PLUGIN.get("name")
if not isinstance(cursor_name, str):
    raise SystemExit("Set the Cursor plugin name to humanizer")
if cursor_name != "humanizer":
    raise SystemExit("Set the Cursor plugin name to humanizer")
if "skills" in CURSOR_PLUGIN:
    raise SystemExit("Omit skills from the Cursor plugin so it loads the root SKILL.md")

skill_description = " ".join(
    str(require_match(
        re.search(r"^description: \|\n((?:  .*\n)+)", yaml_metadata + "\n", flags=re.M),
        "Write the SKILL.md description as an indented block",
    ).group(1)).split()
)
MARKETPLACE: dict[str, object] = json.loads(read_package_file(".claude-plugin/marketplace.json"))
package_descriptions: set[str] = {
    str(PLUGIN.get("description", "")),
    str(CURSOR_PLUGIN.get("description", "")),
}
marketplace_plugins: object = MARKETPLACE.get("plugins")
if isinstance(marketplace_plugins, list):
    plugin_index = 0
    while plugin_index < len(marketplace_plugins):
        marketplace_plugin = marketplace_plugins[plugin_index]
        if isinstance(marketplace_plugin, dict):
            package_descriptions.add(
                str(marketplace_plugin.get("description", ""))
            )
        plugin_index += 1
description_items: list[str] = []
for description_item in package_descriptions:
    description_items.append(description_item)
if len(package_descriptions) != 1 or not skill_description.startswith(
    next(iter(package_descriptions))
):
    raise SystemExit(
        "Use the first sentence of the SKILL.md description in every plugin manifest: "
        + show_strs(sorted(description_items))
    )


skill_patterns = numbered_patterns(
    re.findall(r"^### ([0-9]+)\. (.+)$", SKILL, flags=re.M), "SKILL.md"
)
pattern_numbers = list(skill_patterns.keys())
pattern_count = len(pattern_numbers)
if pattern_count == 0 or pattern_numbers != list(range(1, pattern_count + 1)):
    raise SystemExit("Number SKILL.md patterns from 1 upward without gaps: " + show_ints(pattern_numbers))

readme_patterns = numbered_patterns(
    re.findall(r"^\| ([0-9]+) \| \*\*(.+?)\*\*", README, flags=re.M), "the README tables"
)
readme_number_items: list[int] = []
for readme_key in readme_patterns.keys():
    readme_number_items.append(readme_key)
sorted_readme_numbers = sorted(readme_number_items)
if sorted_readme_numbers != pattern_numbers:
    raise SystemExit(
        "List patterns 1 through " + str(pattern_count) + " once each in the README tables: " + show_ints(sorted_readme_numbers)
    )
renamed: list[str] = []
for number, name in skill_patterns.items():
    if readme_patterns[number] != name:
        renamed.append(
            str(number) + ": " + repr(readme_patterns[number]) + " should be " + repr(name)
        )
if renamed:
    raise SystemExit("Match the README pattern names to SKILL.md: " + "; ".join(renamed))
if f"## The {pattern_count} patterns" not in README:
    raise SystemExit(f"Title the README pattern section 'The {pattern_count} patterns'")

# A renumber can leave a section reference pointing at the wrong pattern or at
# nothing. CHANGELOG.md keeps the numbers each release used, so read SKILL.md only.
skill_references_list: list[int] = []
for section_ref in re.findall(r"§([0-9]+)", SKILL):
    skill_references_list.append(int(section_ref))
skill_references = sorted(skill_references_list)
missing_patterns: list[int] = []
for number in skill_references:
    if not 1 <= number <= pattern_count:
        missing_patterns.append(number)
if missing_patterns:
    raise SystemExit(
        "Point every SKILL.md section reference at a pattern from 1 to "
        + str(pattern_count) + ": " + show_ints(missing_patterns)
    )

# Every word of SKILL.md is read on each use, so the budget is in words.
skill_words = len(SKILL.split())
if skill_words > 5500:
    raise SystemExit(f"Keep SKILL.md at 5,500 words or fewer; it has {skill_words}")

print(f"Humanizer package v{skill_version} is valid")
