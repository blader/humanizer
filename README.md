# Humanizer

An agent skill that rewrites AI-sounding English prose so it reads like you wrote it.

[![Sponsored by cfo.ai. Meet Ari, your AI finance team. Try it free.](assets/cfo-ai.svg)](https://cfo.ai/?utm_source=github&utm_medium=sponsorship&utm_campaign=humanizer)

[![GitHub stars](https://img.shields.io/github/stars/blader/humanizer?style=flat)](https://github.com/blader/humanizer/stargazers) [![skills.sh installs](https://skills.sh/b/blader/humanizer)](https://skills.sh/blader/humanizer)

![Before: We're excited to announce Undo Send. It's not just a 10-second delay — it's a smarter way to catch typos or missing attachments. Send with confidence. After: We added Undo Send. You have 10 seconds after hitting send to pull an email back if you spot a typo or forget an attachment.](assets/undo-send.svg)

```bash
npx skills add blader/humanizer
```

[Claude Code](#claude-code) · [Codex](#codex) · [Cursor](#cursor) · [OpenCode](#opencode) · [Claude Desktop](#claudeai-and-claude-desktop) · [More ways to install](#installation)

If you don't use a terminal, open [SKILL.md](SKILL.md), copy the prompt into your chat, and paste your draft underneath.

## Try it

Paste a draft into your agent after installing the skill:

```text
Humanize this:

We're excited to announce Undo Send. It's not just a 10-second delay — it's
a smarter way to catch typos or missing attachments. Send with confidence.
```

## What changes

Humanizer cuts filler and matches the tone to the person reading.

| Draft | Rewrite |
|---|---|
| An erroneous duplicate charge was refunded today. Processing may take three business days. | Sorry we charged you twice. We refunded the extra charge today, though it may take three business days to show up. |
| I truly appreciate your invaluable assistance in covering my Saturday on-call shift. Your flexibility made a huge difference. | Thanks for covering my Saturday on-call shift. That helped a lot. |
| Offline access is a game changer, empowering you to stay productive wherever life takes you. Your changes sync automatically on reconnection. | You can now edit documents offline, and your changes sync when you reconnect. |
| Absolute cell references remain invariant when formulas are copied. | When you copy a formula, an absolute reference like `$A$1` still points to cell A1. |
| Great question! I'd be happy to help. The Q3 metrics are finalized and ready for review. Let me know if you'd like me to dive deeper! | The Q3 metrics are finalized and ready for review. |

When a draft already works, Humanizer leaves it alone:

> I liked the prototype, though the onboarding still feels a little clunky.

Humanizer checks [26 writing patterns](#the-26-patterns) drawn from Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) and edits to real drafts.

## Match your voice

Say you need to text wedding guests that heavy rain is moving the ceremony indoors, and your draft reads like a notice from the venue:

> We regret to inform you that the outdoor wedding ceremony will take place indoors due to heavy rain. The original start time of 4 pm remains unchanged.

With a writing sample, Humanizer adapts the same message to match how you write:

| Writing sample | Text to the guests |
|---|---|
| We're meeting at 3 instead of 2. Same conference room, bring your laptop. | Heavy rain today, so we're moving the ceremony indoors. Still starts at 4 pm. |
| running about 10 min behind, grab a table without me if you get there first | heavy rain forced us indoors for the ceremony, still starting at 4 pm |
| So glad you made it in safely! Text me when you're settled and we'll grab dinner. | With all this rain, we're moving the ceremony indoors. Still starting at 4 pm, and we're so glad you're here! |

Paste two or three paragraphs of your own writing in the same genre as the draft:

```text
Humanize this in my voice.

Writing sample:
[paste something you wrote]

Draft:
[paste the text to edit]
```

Humanizer uses the sample for style only and takes the facts from your draft.

## Usage

| What you want | What to ask |
|---|---|
| Just the rewrite | `Humanize this:` followed by the text |
| The rewrite and a short explanation | `Humanize this and show the edits.` |
| Feedback only | `Review this for AI writing patterns. Don't rewrite it.` |
| A file edit | `Humanize the prose in docs/launch-post.md.` |

In clients that support skill shortcuts, you can also run `/humanizer`. On files, Humanizer reads the whole file first, leaves code, data, metadata, and link targets untouched, and reports what it covered.

Humanizer can add specific facts that weren't in your draft, so check new details before you publish. For a strict copyedit, ask it to use only the facts you supplied.

## Installation

### Claude Code

```text
/plugin marketplace add blader/humanizer
/plugin install humanizer@humanizer
```

The plugin requires Claude Code 2.1.142 or newer. On older versions, run `npx skills add blader/humanizer --global --agent claude-code`.

### Codex

```bash
npx skills add blader/humanizer --global --agent codex
```

Or install it through the Codex plugin marketplace instead of the standalone skill:

```bash
codex plugin marketplace add blader/humanizer
codex plugin add humanizer@humanizer
```

### Cursor

```bash
npx skills add blader/humanizer --global --agent cursor
```

### OpenCode

The repository includes an OpenCode V2 plugin in `.opencode-plugin/`. It registers the Humanizer skill as `humanizer` and adds the `/humanize` command. The repository's `opencode.json` loads the plugin when you start OpenCode in this checkout.

To use the plugin from another project, add the plugin directory to your OpenCode config with an absolute path:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "plugins": ["/path/to/humanizer/.opencode-plugin"]
}
```

Then mention `@humanizer` in a request or pass a draft to `/humanize`:

```text
/humanize Great question! The shop opens Friday. I hope this helps!
```

OpenCode can also read the skill without the plugin. Add the `skills` directory to your config:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "skills": ["/path/to/humanizer/skills"]
}
```

### GitHub CLI

```bash
gh skill preview blader/humanizer humanizer
gh skill install blader/humanizer humanizer
```

GitHub CLI uses the latest release by default. Add `--scope user` to install across projects.

### pi

```bash
pi install git:github.com/blader/humanizer
```

Add `-l` for the current project. Run `pi update --extensions` for updates.

### Claude.ai and Claude Desktop

[Download the ZIP](https://github.com/blader/humanizer/archive/refs/heads/main.zip) or choose **Code → Download ZIP**. Upload it as a skill in Settings.

### Other agents

```bash
npx skills add blader/humanizer --global --agent '*'
```

This installs Humanizer for every agent the Skills CLI supports, including Gemini CLI, GitHub Copilot, and Windsurf. Omit `--global` to install in the current project. You can also copy [SKILL.md](SKILL.md) into your agent's skill folder.

## How it works

The same export speedup reads differently depending on where it goes:

**Release notes**

> Exporting a 2 GB file now takes 11 minutes, down from 14.

**Blog post**

> Getting a 2 GB export down from 14 minutes to 11 sounds small on paper, until you're the one staring at the progress bar before a client call.

Humanizer reads the full draft before changing anything, keeping specific details that sound like the writer and rewriting passages that feel generic or stiff. Before returning the edit, it checks the rewrite against the original so quotes, numbers, and conclusions stay intact.

## The 26 patterns

The patterns are ordered strongest first. One word or punctuation mark rarely proves much on its own, so the weaker patterns only trigger when other tells show up nearby. Full rules and exceptions are in [SKILL.md](SKILL.md).

### A. Staging instead of stating

| # | Pattern | Before | After |
|---|---|---|---|
| 1 | **Not X but Y** | It's not just a faster build tool. It's a workflow upgrade that saves hours every week. | The new build tool runs faster and saves hours every week. |
| 2 | **One-line closers and dramatic fragments** | We cut cold starts in half. No hacks. No workarounds. That's the real win. | We cut cold starts in half without adding workarounds. |
| 3 | **Sayings that sound deep** | Trust is the currency of remote work. At its core, it's about keeping commitments across time zones. | Remote teams depend on people keeping commitments across time zones. |
| 4 | **Staged run-up before the point** | Here's what you need to know. The migration has to finish before Friday. | The migration has to finish before Friday. |
| 5 | **Arguing with no one** | I'm not saying we should skip testing, but we need to ship the fix today. | We need to ship the fix today. |

### B. Rhythm by rule

| # | Pattern | Before | After |
|---|---|---|---|
| 6 | **Forced triads** | The workshop offers connection, collaboration, and peer feedback on drafts. | You read each other's drafts and give feedback. |
| 7 | **Repeated sentence openings** | We checked the logs. We checked the config. We restarted the worker. | We checked the logs and config, then restarted the worker. |
| 8 | **Dashes as the universal connector** | The rollout — delayed twice already — starts Monday — assuming QA signs off. | The rollout, already delayed twice, starts Monday if QA signs off. |
| 9 | **Stacked qualifiers** | It could potentially cost more if we go over 50 seats. | Going over 50 seats could cost more. |
| 10 | **Hyphenated pairs everywhere** | The process is well-documented. | The process is well documented. |
| 11 | **Passive voice and missing subjects** | Your application was rejected by the board. A new application may be submitted in May. | The board turned down your application. You can apply again in May. |

### C. Inflation and borrowed authority

| # | Pattern | Before | After |
|---|---|---|---|
| 12 | **Overused AI words** | Let's delve into the intricate pricing landscape. Plans start at $9 per seat. | Plans start at $9 per seat. |
| 13 | **Inflated significance** | Opening our Chicago office marks a pivotal moment for our Midwest customers. | We opened an office in Chicago for our Midwest customers. |
| 14 | **Vague connection or association** | He was associated with Acme Corp, which he co-founded in 2021. | He co-founded Acme Corp in 2021. |
| 15 | **Shallow -ing phrases** | Revenue grew 18% in Q3, underscoring strong execution and reflecting growing demand. | Revenue grew 18% in Q3. |
| 16 | **Sales language** | Nestled in the heart of downtown, our boutique hotel offers breathtaking skyline views and an unmatched guest experience. | The hotel is downtown and has skyline views. |
| 17 | **Borrowed authority** | Industry experts say long forms hurt conversion. In our test, 7 of 10 users dropped off at step three. | In our test, 7 of 10 users dropped off at step three of the form. |
| 18 | **Avoiding is, are, and has** | The CLI serves as the main interface and features built-in retries. | The CLI is the main interface and has built-in retries. |

### D. Formatting by rule

| # | Pattern | Before | After |
|---|---|---|---|
| 19 | **Bold as decoration** | Your **link** expires in **24 hours**, and the **host** can send a new one. | Your link expires in 24 hours, and the host can send a new one. |
| 20 | **Decorative headings** | 🚀 Our Exciting Editor Launch Timeline | Editor launch schedule |
| 21 | **Curly quotation marks** | Click “Save”, then "Close". | Click "Save", then "Close". |

### E. Leftovers from the chat and the draft

| # | Pattern | Before | After |
|---|---|---|---|
| 22 | **Chatbot residue** | Great question! The shop opens Friday. I hope this helps. | The shop opens Friday. |
| 23 | **Knowledge-limit disclaimers and guesses** | Little is known about her early career, suggesting she prefers to keep a low profile. | Public sources don't cover her early career. |
| 24 | **A heading repeated in the first sentence** | **Uptime** · Uptime matters. We guarantee 99.9% uptime per 30-day month. | **Uptime** · We guarantee 99.9% uptime per 30-day month (about 43 minutes of downtime). |
| 25 | **Writing about the document instead of its subject** | The table below compares seasonal fares. July tickets cost twice as much as May tickets. | July tickets cost twice as much as May tickets. |

### F. Writing for the wrong reader

| # | Pattern | Before | After |
|---|---|---|---|
| 26 | **Re-explaining what the reader knows** | As you know, we need 99% of requests under 400 ms before launch. Across 41,228 requests, 99.4% finished under 400 ms, so we can ship today. | We can ship today: 99.4% of 41,228 requests finished under 400 ms. |

## Full example

<details>
<summary>An email about a delayed order</summary>

**Before**

> We understand how important timely delivery is to you, and we sincerely apologize for any inconvenience this may have caused. Due to an unexpected delay at our warehouse, your order, originally scheduled to arrive on Friday, will now arrive on Monday.
>
> Your satisfaction is our top priority. If the updated delivery date no longer meets your needs, please don't hesitate to reach out to us by replying to this email by noon tomorrow to request a full refund.

**After**

> Sorry your order is running late. It got held up at our warehouse and will arrive Monday instead of Friday.
>
> If Monday is too late, reply by noon tomorrow and we'll refund it in full.

</details>

## Evidence and limits

In a [community blind comparison](https://github.com/blader/humanizer/issues/229), AI judges preferred an earlier Humanizer rewrite over the original in 16 of 16 pairs, though every judge came from one model family and AI detectors still flagged most of the rewrites.

Humanizer edits English prose for human readers. It isn't built to bypass AI detectors.

## Sources

- [Wikipedia's Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing), maintained by [WikiProject AI Cleanup](https://en.wikipedia.org/wiki/Wikipedia:WikiProject_AI_Cleanup).
- [El Attar et al.](https://arxiv.org/abs/2606.04177) studied which signals vary by model and subject.
- [Rallapalli et al.](https://aclanthology.org/2026.findings-emnlp.1375/) compared style across eight genres and eleven models.

## Version history

[Changelog](CHANGELOG.md)

## License

[MIT](LICENSE)
