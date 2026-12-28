# Guide for agents

This file explains how to change Humanizer without breaking its package or prompt.

## What this repo contains

Humanizer is an agent skill written in Markdown. `SKILL.md` is the prompt that agents read. The repo has no build step.

Keep the skill portable. Do not write instructions that limit it to one or two agent tools.

## Key files

- `SKILL.md` at the repo root is the source of truth. It contains portable YAML metadata, editing instructions and 26 patterns grouped in six sections.
- GitHub CLI reads a copy at `skills/humanizer/SKILL.md`. After editing the root prompt, run `cp SKILL.md skills/humanizer/SKILL.md`. Keep the copy out of ZIP downloads via `.gitattributes`.
- `README.md` explains installation, use, and patterns.
- `CHANGELOG.md` holds the release notes, newest first. Old notes keep the pattern numbers their release used.
- `.claude-plugin/plugin.json` describes the Claude plugin and points its skill loader at the root `SKILL.md`.
- `.claude-plugin/marketplace.json` lets users add this repo as a Claude marketplace.
- `.cursor-plugin/plugin.json` describes the Cursor plugin. Omit a `skills` path so Cursor loads the root `SKILL.md`.
- `package.json` makes the repo a pi package. Its `pi.skills` entry points at the repo root so pi loads the root `SKILL.md`. Do not add a `version` field; pi installs from git.
- `agents/openai.yaml` holds the display name, short description, and default prompt for OpenAI-compatible agents.
- [Editing checks](tests/edits.md) describe what a good rewrite should preserve.

## Rules for changes

Keep `SKILL.md` and `README.md` in sync.

- Number patterns consecutively from 1, strongest and most frequent first. Add a pattern only when existing ones miss the tell. Keep the README tables, section title and § references in sync with the pattern names and numbers.
- Keep `metadata.version` in `SKILL.md` in sync with the first numbered release in `CHANGELOG.md` and the Claude, Cursor and Codex plugin manifests. Do not add a top-level `version` field to the skill.
- Keep install and use instructions neutral across agents. Use Claude Code, Cursor, OpenCode and Codex as examples.
- Use the first sentence of the `SKILL.md` description in each plugin manifest.
- Keep `SKILL.md` at 5,500 words or fewer. Agents read every word on each use.
- Add a short `CHANGELOG.md` note for any behavior change or non-obvious fix.
- Before publishing from a checkout, run `cmp SKILL.md skills/humanizer/SKILL.md`, `npx skills add . --list`, `claude plugin validate .`, and `gh skill publish ./skills --dry-run`.

## Writing style

Use Plain Language in code comments, prompts, documentation, descriptions, validation messages, and progress reports.

- Lead with the main point.
- Use common words and active voice.
- Keep sentences and paragraphs short.
- Use one term for the same item.
- Use `must` for requirements.
- Use headings, lists, and tables when they help the reader.
- Remove repeated or unnecessary words.
- Limit acronyms and explain technical terms.
- Avoid double negatives.
- Keep exact identifiers, commands, paths, schema fields, quotations, watched phrases, and behavior-bearing examples.
- Keep the full technical meaning.

## Editing the skill

- Keep the YAML metadata valid.
- Treat the prompt below the metadata as the product.
- Prefer a short, clear instruction over another exception or repeated explanation.
