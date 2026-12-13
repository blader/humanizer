# Humanizer

**Make AI writing sound like you.** An editing skill for English prose.

[![Sponsored by cfo.ai. Meet Ari, your AI finance team. Try it free.](assets/cfo-ai.svg)](https://cfo.ai/?utm_source=github&utm_medium=sponsorship&utm_campaign=humanizer)

[![GitHub stars](https://img.shields.io/github/stars/blader/humanizer?style=flat)](https://github.com/blader/humanizer/stargazers) [![skills.sh installs](https://skills.sh/b/blader/humanizer)](https://skills.sh/blader/humanizer)

![Before: I'm thrilled to announce that, after careful consideration, I've decided to take Friday off. Let that sink in. After: I’m taking Friday off.](assets/friday.svg)

```bash
npx skills add blader/humanizer
```

[Claude Code](#claude-code) · [Codex](#codex) · [Cursor](#cursor) · [Claude Desktop](#claudeai-and-claude-desktop) · [More ways to install](#installation)

**No terminal?** [Open the prompt](SKILL.md), copy it into your chat and paste your draft underneath.

## Try it

Paste this into your agent after installing Humanizer.

```text
Humanize this:

We're thrilled to announce a pivotal milestone in our journey.
You can finally mute the microwave.
This isn't just a feature. It's a revolution in late-night snacking.
```

Humanizer looks for [26 patterns](#the-26-patterns) drawn from Wikipedia’s [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) and real edits. Give it a sample of your writing to [match your voice](#match-your-voice).

## Once you see it, you can't unsee it

| The habit | Before | After |
|---|---|---|
| The launch announcement | I'm thrilled to announce that I've decided to take Friday off. | I'm taking Friday off. |
| The grand reveal | It’s more than a spreadsheet. It’s a way of thinking. We use it to split the rent. | We split the rent in a spreadsheet. |
| The imaginary argument | I'm not saying meetings are bad. I'm just saying this one could have been an email. | This meeting could have been an email. |
| The forced lesson | I burned the toast. It was a powerful reminder of the importance of being present. | I burned the toast. |
| The narrator | Here's the thing about deadlines. They move. | Deadlines move. |
| The mic drop | Let that sink in. | *Delete.* |

If you just spotted one in your own writing, [star Humanizer](https://github.com/blader/humanizer) so you can find it next time.

## Match your voice

Here's one announcement edited three ways with different writing samples.

> We’re excited to announce that shared drafts are now available. You can edit a document together and see each other’s changes live.

| Sample | Rewrite |
|---|---|
| We missed our date. I should have caught it earlier. You’ll hear from me on Monday. | Shared drafts are here. You can edit a document together. You’ll see each other’s changes live. |
| The client retries once. Both attempts use the same ID. | Shared drafts are now available. You can edit a document together. Changes show up live. |
| omg i just tried it. you have to see this lol | omg shared drafts are here!! you can edit a doc together and see each other's changes live |

Try two or three paragraphs of your own writing in the same genre as your draft.

```text
Humanize this in my voice.

Writing sample:
[paste something you wrote]

Draft:
[paste the text to edit]
```

The sample guides rhythm, punctuation and word choice. The draft supplies the story.

## Usage

| What you want | What to ask |
|---|---|
| Just the rewrite | `Humanize this:` followed by the text |
| The rewrite and a short explanation | `Humanize this and show the edits.` |
| Feedback only | `Review this for AI writing patterns. Don't rewrite it.` |
| A file edit | `Humanize the prose in docs/launch-post.md.` |

You can also use `/humanizer` in clients that support skill shortcuts. When editing files, Humanizer reads each one in full, preserves code, data, metadata and link targets, and reports how much it covered.

Humanizer can add a specific fact even when it’s absent from your draft. Check new details before you publish. If you need a strict copyedit, ask it to use only the facts you supplied.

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

### Install as an agent plugin

For the Codex marketplace, use these commands instead of the standalone skill install.

```bash
codex plugin marketplace add blader/humanizer
codex plugin add humanizer@humanizer
```

### Cursor

```bash
npx skills add blader/humanizer --global --agent cursor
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

This installs Humanizer for every agent the Skills CLI supports, including Gemini CLI, GitHub Copilot and Windsurf. Omit `--global` to install in the current project. You can also copy [SKILL.md](SKILL.md) into your agent’s skill folder.

## How it works

Humanizer starts with the reader. A reply to a teammate can skip the background you both know. A public announcement needs enough context for someone reading it for the first time.

It checks the whole draft for repeated ideas and rhythms, edits the passages that need work, then compares the result with the original. Sometimes the best edit is to leave a sentence alone.

> The export dropped from 14 minutes to 11. On Tuesday I used those three minutes to ring my dad back. He was still at the post office.

The phone call tells you something a generic claim about productivity can't.

## The 26 patterns

The first five are good places to start. A single word or punctuation mark tells you little about who wrote a sentence. The examples below illustrate edits, with full instructions and exceptions in [SKILL.md](SKILL.md).

### A. Staging instead of stating

| # | Pattern | Before | After |
|---|---|---|---|
| 1 | **Not X but Y** | It's not just a patch. It's a fix for lost drafts. | The patch fixes lost drafts. |
| 2 | **One-line closers and dramatic fragments** | We got paid. That is the real win. | We got paid. |
| 3 | **Sayings that sound deep** | At its core, what matters is whether the rent gets paid. | Can we pay the rent? |
| 4 | **Staged run-up before the point** | Let's dive in. Here's what you need to know. The ferry leaves at noon. | The ferry leaves at noon. |
| 5 | **Arguing with no one** | Don't get me wrong, I just want a refund. | I want a refund. |

### B. Rhythm by rule

| # | Pattern | Before | After |
|---|---|---|---|
| 6 | **Forced triads** | It's quick, fast and speedy. | It's fast. |
| 7 | **Repeated sentence openings** | She saw the door. She saw the lock. | She saw the door and its lock. |
| 8 | **Dashes as the universal connector** | It rained — the tent leaked — we left. | It rained. The tent leaked, and we left. |
| 9 | **Stacked qualifiers** | It could potentially cost more. | It could cost more. |
| 10 | **Hyphenated pairs everywhere** | The process is well-documented. | The process is well documented. |
| 11 | **Passive voice and missing subjects** | The vote was delayed by the board. | The board delayed the vote. |

### C. Inflation and borrowed authority

| # | Pattern | Before | After |
|---|---|---|---|
| 12 | **Overused AI words** | Let's delve into the intricate pricing landscape. | What does it cost? |
| 13 | **Inflated significance** | Opening a second store marks a pivotal moment in our journey. | We opened a second store. |
| 14 | **Vague connection or association** | She’s associated with the choir she directs. | She directs the choir. |
| 15 | **Shallow -ing phrases** | We added a ramp, underscoring our dedication to access. | We added a ramp. |
| 16 | **Sales language** | Nestled in the heart of a vibrant city center | Downtown |
| 17 | **Borrowed authority** | Experts say the lake is remarkable for its 900-foot depth. | The lake is 900 feet deep. |
| 18 | **Avoiding is, are, and has** | The inn boasts six rooms. | The inn has six rooms. |

### D. Formatting by rule

| # | Pattern | Before | After |
|---|---|---|---|
| 19 | **Bold as decoration** | The **bus** stops at **every station**. | The bus stops at every station. |
| 20 | **Decorative headings** | 🚀 Our Exciting Launch Timeline | Launch dates |
| 21 | **Curly quotation marks** | Click “Save”, then "Close". | Click "Save", then "Close". |

### E. Leftovers from the chat and the draft

| # | Pattern | Before | After |
|---|---|---|---|
| 22 | **Chatbot residue** | Great question! It's free. I hope this helps. | It's free. |
| 23 | **Knowledge-limit disclaimers and guesses** | Little is known about her childhood, suggesting she values privacy. | The sources don't describe her childhood. |
| 24 | **A heading repeated in the first sentence** | **Cost** · Cost matters. It’s $9 a month. | **Cost** · $9 a month. |
| 25 | **Writing about the document instead of its subject** | The table below shows how fares vary by season. | Fares vary by season. |

### F. Writing for the wrong reader

| # | Pattern | Before | After |
|---|---|---|---|
| 26 | **Re-explaining what the reader knows** | As you know, you asked us to check the refund. It cleared today. | Your refund cleared today. |

## Full example

<details>
<summary>Read a travel diary before and after editing</summary>

**Before (AI-sounding):**
> I recently spent five unforgettable days in Lisbon last October, and let me tell you — this city completely stole my heart. From the moment I checked into my charming hotel perched high in the historic Alfama district, I knew I was somewhere truly special.
>
> Yes, the famous hills are challenging — with countless stairs between my hotel and everything else, my legs certainly felt it! — but every climb rewards you with breathtaking, panoramic views that make it all worthwhile.
>
> No trip would be complete without riding the iconic Tram 28, a roughly forty-minute journey shared with plenty of fellow travelers eager to capture the magic. And the food? Simply divine. While the pastéis de nata at Pastéis de Belém are a beloved national treasure, my absolute favorite came from a hidden gem in Graça, still warm from the oven.
>
> But what truly makes Lisbon special isn't just the sights — it's the feeling. Wander just a block or two above the main squares and you'll discover a quieter, more authentic side of the city, inviting you to slow down and savor every moment.
>
> Of course, the must-see São Jorge Castle offers stunning views over the rooftops below. The queues can be long, but the experience is absolutely worth it for any history buff or curious traveler.
>
> Would I go back? Absolutely — next time in spring, and with better shoes! Lisbon isn't just a place to visit; it's a place to fall in love with, again and again. ✨

**After:**
> I spent five days in Lisbon last October. My hotel was up in Alfama, with a lot of stairs between it and everything else. My legs felt every one of them, but the views from the top made up for it.
>
> Everyone tells you to ride Tram 28, so I did. It took about forty minutes, and most of the car was other tourists taking pictures out the windows.
>
> The custard tarts at Pastéis de Belém are the famous ones. The best one I had came from a place in Graça, still warm from the oven.
>
> I liked Lisbon best a block or two above the main squares, where the streets go quiet and nobody is in a hurry. São Jorge Castle has good views over the rooftops and a long queue to get them.
>
> I'd go back, in spring next time, and with better shoes.

</details>

## Evidence and limits

In a [community blind comparison](https://github.com/blader/humanizer/issues/229), AI judges preferred an earlier Humanizer rewrite to the original in 16 of 16 comparisons. All the judges came from one model family. The study also found that detectors still flagged most of the output.

Humanizer edits English prose for human readers. It doesn't aim to bypass AI detectors.

## Sources

- [Wikipedia’s Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing), maintained by [WikiProject AI Cleanup](https://en.wikipedia.org/wiki/Wikipedia:WikiProject_AI_Cleanup).
- [El Attar et al.](https://arxiv.org/abs/2606.04177) studied which signals vary by model and subject.
- [Rallapalli et al.](https://aclanthology.org/2026.findings-emnlp.1375/) compared style across eight genres and eleven models.

## Version history

[Changelog](CHANGELOG.md)

## License

[MIT](LICENSE)
