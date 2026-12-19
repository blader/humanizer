# Humanizer

An agent skill that rewrites AI-sounding English prose so it reads like you wrote it.

[![Sponsored by cfo.ai. Meet Ari, your AI finance team. Try it free.](assets/cfo-ai.svg)](https://cfo.ai/?utm_source=github&utm_medium=sponsorship&utm_campaign=humanizer)

[![GitHub stars](https://img.shields.io/github/stars/blader/humanizer?style=flat)](https://github.com/blader/humanizer/stargazers) [![skills.sh installs](https://skills.sh/b/blader/humanizer)](https://skills.sh/blader/humanizer)

![Before: 🚀 We’re thrilled to unveil Undo Send! It’s not just a 10-second safety net. It’s a game-changer that empowers you to send with confidence. After: I kept sending emails that said “see attached” with nothing attached, so I built Undo Send. It gives you 10 seconds to take an email back.](assets/undo-send.svg)

```bash
npx skills add blader/humanizer
```

[Claude Code](#claude-code) · [Codex](#codex) · [Cursor](#cursor) · [Claude Desktop](#claudeai-and-claude-desktop) · [More ways to install](#installation)

If you don't use a terminal, open [SKILL.md](SKILL.md), copy the prompt into your chat, and paste your draft underneath.

## Try it

Give your agent a draft and some context on who's writing. The example above came from this prompt in Claude Sonnet 5.5:

```text
Humanize this as a casual note from me, the developer. I kept sending
emails that said “see attached” with no attachment. Lead with that.

🚀 We’re thrilled to unveil Undo Send! It’s not just a 10-second safety net.
It’s a game-changer that empowers you to send with confidence.
```

## What changes

Humanizer cuts filler and matches the tone to the person reading.

| Draft | Rewrite |
|---|---|
| An erroneous duplicate charge was refunded today. Processing may take three business days. | I'm sorry we charged you twice. We refunded the extra charge today, but it may take three business days to show up. |
| I truly appreciate your invaluable assistance in watering the tomatoes during our absence. The first ripe one is yours. | Thanks for watering the tomatoes while we were away. The first ripe one's yours. |
| Offline access is a game changer, empowering you to stay productive wherever life takes you. Your changes sync automatically on reconnection. | You can now edit documents offline, and your changes sync when you reconnect. |
| Absolute cell references remain invariant when formulas are copied. | When you copy a formula, an absolute reference like `$A$1` keeps pointing to cell A1. |
| Great question! We're thrilled to announce that the library now opens on Sundays. I hope this helps! | The library now opens on Sundays. |

When a draft already works, Humanizer leaves it alone:

> I'm glad we moved. I still miss the stupid radiator.

Humanizer checks [26 writing patterns](#the-26-patterns) drawn from Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) and edits to real drafts.

## Match your voice

Say you need to text wedding guests that heavy rain is moving the ceremony indoors, and your draft reads like a notice from the venue:

> We regret to inform you that the outdoor wedding ceremony will take place indoors due to heavy rain. The original start time of 4 pm remains unchanged.

With a writing sample, Humanizer adapts the same message to match how you write:

| Writing sample | Text to the guests |
|---|---|
| For the record, I voted for the blue one. The green one is growing on me. | For the record, the wedding ceremony is still at 4 pm. It's moving indoors because of the heavy rain. |
| bring a fork. or don't. i have, conservatively, a thousand forks. | sorry, it's raining hard, so the wedding's moving indoors. still 4 pm. |
| I'm so glad you're coming all this way. I can't wait to hug you. | We have to move the wedding ceremony indoors because of the heavy rain, and I'm so sorry. It's still at 4 pm. I can't wait to see you. |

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

**Personal essay**

> The export dropped from 14 minutes to 11. On Tuesday I used those three minutes to call my dad back. He was still at the post office.

Humanizer reads the full draft before changing anything, keeping specific details that sound like the writer and rewriting passages that feel generic or stiff. Before returning the edit, it checks the rewrite against the original so quotes, numbers, and conclusions stay intact.

## The 26 patterns

The patterns are ordered strongest first. One word or punctuation mark rarely proves much on its own, so the weaker patterns only trigger when other tells show up nearby. Full rules and exceptions are in [SKILL.md](SKILL.md).

### A. Staging instead of stating

| # | Pattern | Before | After |
|---|---|---|---|
| 1 | **Not X but Y** | It's more than a new key. It's a milestone. I finally have my own place. | This key opens the first place I've ever had to myself. |
| 2 | **One-line closers and dramatic fragments** | The printer jammed. Again. And again. Three times in ten minutes. | The printer jammed three times in ten minutes. |
| 3 | **Sayings that sound deep** | Trust is the currency of remote work. We rely on each other across time zones. | We work across time zones. I count on you to do what you promised while I'm asleep. |
| 4 | **Staged run-up before the point** | Here's what you need to know. The last ferry leaves at noon. | The last ferry leaves at noon. |
| 5 | **Arguing with no one** | Don't get me wrong, I just want a refund. | Could you refund me, please? |

### B. Rhythm by rule

| # | Pattern | Before | After |
|---|---|---|---|
| 6 | **Forced triads** | The workshop offers connection, collaboration, and peer feedback. | Bring a draft. You'll read someone else's work, and they'll read yours. |
| 7 | **Repeated sentence openings** | She checked the address. She checked the door number. She knocked. | She checked the address against the number on the door before she knocked. |
| 8 | **Dashes as the universal connector** | It rained — the tent leaked — we left. | We left when the tent started leaking in the rain. |
| 9 | **Stacked qualifiers** | It could potentially cost more if we go over 50 seats. | Once we go over 50 seats, we might have to pay more. |
| 10 | **Hyphenated pairs everywhere** | The process is well-documented. | The process is well documented. |
| 11 | **Passive voice and missing subjects** | Your application was rejected by the board. A new application may be submitted in May. | The board turned down your application. You can apply again in May. |

### C. Inflation and borrowed authority

| # | Pattern | Before | After |
|---|---|---|---|
| 12 | **Overused AI words** | Let's delve into the intricate pricing landscape. Plans start at $9 per seat. | Plans start at $9 per person. For a team of five, that's $45. |
| 13 | **Inflated significance** | Our second shop marks a pivotal moment for customers who used to cross town to reach us. | You used to cross town to shop with us. Now we're opening our second shop in your neighborhood. |
| 14 | **Vague connection or association** | My association with the family bakery began at ten, folding boxes. | At ten, I folded boxes in the family bakery. |
| 15 | **Shallow -ing phrases** | The last bus now leaves at 11:15, accommodating workers whose shifts end at 11. | If you finish work at 11, you've got 15 minutes to catch the last bus. It leaves at 11:15. |
| 16 | **Sales language** | Our charming inn enjoys an unbeatable location opposite the ferry terminal. | When you step out of the ferry terminal, look across the street. That's our inn. |
| 17 | **Borrowed authority** | Experts say our bill is confusing. Seven of ten testers missed the due date. | We asked ten people to read the bill. Seven of them missed the due date. |
| 18 | **Avoiding is, are, and has** | The inn boasts six rooms. | The inn has six rooms. |

### D. Formatting by rule

| # | Pattern | Before | After |
|---|---|---|---|
| 19 | **Bold as decoration** | Your **link** will **expire** in **24 hours**. The **host** can replace it. | Your link works for 24 hours. If it expires, ask the host to send you a new one. |
| 20 | **Decorative headings** | 🚀 Our Exciting Editor Launch Timeline | When you can start using the new editor |
| 21 | **Curly quotation marks** | Click “Save”, then "Close". | Click "Save", then "Close". |

### E. Leftovers from the chat and the draft

| # | Pattern | Before | After |
|---|---|---|---|
| 22 | **Chatbot residue** | Great question! The shop opens Friday. I hope this helps. | The shop opens Friday. |
| 23 | **Knowledge-limit disclaimers and guesses** | Little is known about her childhood, suggesting she values privacy. | The sources don't describe her childhood. |
| 24 | **A heading repeated in the first sentence** | **Uptime** · Uptime matters. We guarantee 99.9% uptime per 30-day month. | **Uptime** · We guarantee 99.9% uptime. That allows about 43 minutes of downtime in a 30-day month. |
| 25 | **Writing about the document instead of its subject** | The table below presents seasonal fares. July is twice the price of May. | July fares are double May's. A $50 ticket in May would cost $100 in July. |

### F. Writing for the wrong reader

| # | Pattern | Before | After |
|---|---|---|---|
| 26 | **Re-explaining what the reader knows** | As you know, entry requires a permit. Apply 48 hours before your Friday noon arrival. | Apply for your entry permit by noon on Wednesday, 48 hours before Friday's noon arrival. |

## Full example

<details>
<summary>An email about a delayed order</summary>

**Before**

> We understand how important timely delivery is to you, and we sincerely apologize for any inconvenience this may have caused. Due to an unexpected delay at our warehouse, your order, originally scheduled to arrive on Friday, will now arrive on Monday.
>
> Your satisfaction is our top priority. If the updated delivery date no longer meets your needs, please don't hesitate to reach out to us by replying to this email by noon tomorrow to request a full refund.

**After**

> I'm sorry your order will be late. It got held up at our warehouse and will arrive on Monday instead of Friday.
>
> If Monday is too late, reply to this email by noon tomorrow and we'll give you a full refund.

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
