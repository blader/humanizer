# Humanizer

**Make AI writing sound like you.** An editing skill for English prose.

[![Sponsored by cfo.ai. Meet Ari, your AI finance team. Try it free.](assets/cfo-ai.svg)](https://cfo.ai/?utm_source=github&utm_medium=sponsorship&utm_campaign=humanizer)

[![GitHub stars](https://img.shields.io/github/stars/blader/humanizer?style=flat)](https://github.com/blader/humanizer/stargazers) [![skills.sh installs](https://skills.sh/b/blader/humanizer)](https://skills.sh/blader/humanizer)

![Before: During its first year, this newsletter’s subscriber base consisted solely of my father. After: For its first year, this newsletter had exactly one subscriber: my father. That made my open rate either 100% or a family emergency. Hi, Dad.](assets/newsletter.svg)

```bash
npx skills add blader/humanizer
```

[Claude Code](#claude-code) · [Codex](#codex) · [Cursor](#cursor) · [Claude Desktop](#claudeai-and-claude-desktop) · [More ways to install](#installation)

**No terminal?** [Open the prompt](SKILL.md), copy it into your chat and paste your draft underneath.

## Try it

Give your agent the same draft and see what it does with the last line.

```text
Humanize the opening of my newsletter. Make it a little funny.
End with a two-word greeting to my only subscriber.

During its first year, this newsletter’s subscriber base
consisted solely of my father.
```

Claude Sonnet 5.5 wrote the joke about the open rate. Another take on the same draft gave me “The subscriber list was my dad, and my dad was the subscriber list.”

## What changes

Sometimes the sentence needs a few more words. A customer wants to know when the money will show up. Someone opening a spreadsheet for the first time could use an example.

| Draft | Rewrite |
|---|---|
| An erroneous duplicate charge was refunded today. Processing may take three business days. | We charged you twice. I’m sorry about that. We refunded the extra charge today, but it may take three business days to show up in your account. |
| Absolute cell references remain invariant when formulas are copied. | When you copy a formula, an absolute reference keeps pointing to the same cell. The dollar signs in `$A$1` tell the spreadsheet to keep both column A and row 1 fixed. |
| I achieved my annual reading goal in January due to a failure to configure the target above one book. | I hit my reading goal for the year in January. Turns out I’d left the goal at one book. |
| I truly appreciate your invaluable assistance in watering the tomatoes during our absence. The first ripe one is yours. | Thanks for watering the tomatoes while we were away. When the first one turns red, go ahead and pick it. It's yours. |
| Great question! We're thrilled to announce that the library now opens on Sundays. I hope this helps! | The library now opens on Sundays. |

Humanizer checks [26 writing patterns](#the-26-patterns) drawn from Wikipedia’s [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) and real edits. [Star Humanizer](https://github.com/blader/humanizer) to keep the examples handy.

## Match your voice

The rain is coming down, the wedding starts in an hour and you need to text the guests. Your draft sounds like it came from the venue.

> We regret to inform you that the outdoor wedding ceremony will take place indoors due to heavy rain. The original start time of 4 pm remains unchanged.

Here's what happens when you give Humanizer three different writing samples.

| Writing sample | Text to the guests |
|---|---|
| For the record, I voted for the blue one. The green one is growing on me. | For the record, the wedding ceremony is still at 4 pm. It's moving indoors because of the heavy rain. |
| bring a fork. or don't. i have, conservatively, a thousand forks. | rain, so much rain. we're sorry, the wedding's moving indoors. still 4 pm. |
| I’m so glad you’re coming all this way. I can’t wait to hug you. | We have to move the wedding ceremony indoors because of the heavy rain, and I’m so sorry. It’s still at 4 pm. I can’t wait to see you. |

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

Humanizer starts by asking who’s reading. Take the same update about a faster export.

**For the release notes**

> Exporting a 2 GB file now takes 11 minutes, down from 14.

**For a personal essay**

> The export dropped from 14 minutes to 11. On Tuesday I used those three minutes to ring my dad back. He was still at the post office.

If that call was in your draft, it belongs in the essay. Humanizer looks for details worth keeping, places where the reader needs more context and sentences that sound out of character. It reads the result back against the original before returning it.

## The 26 patterns

The first five are good places to start. A single word or punctuation mark tells you little about who wrote a sentence. The examples below illustrate edits, with full instructions and exceptions in [SKILL.md](SKILL.md).

### A. Staging instead of stating

| # | Pattern | Before | After |
|---|---|---|---|
| 1 | **Not X but Y** | It’s more than a new key. It’s a milestone. I finally have my own place. | I keep taking this key out of my pocket to look at it. For the first time, the place it opens is mine. |
| 2 | **One-line closers and dramatic fragments** | I opened the envelope. I’d got in. That was the moment everything changed. | I opened the envelope. I’d got in. |
| 3 | **Sayings that sound deep** | Trust is the currency of remote work. We rely on each other across time zones. | If I promise you a draft by the time you wake up in London, you should be able to read it over breakfast. |
| 4 | **Staged run-up before the point** | Here's what you need to know. The last ferry leaves at noon. | Catch the noon ferry. It's the last one of the day. |
| 5 | **Arguing with no one** | Don't get me wrong, I just want a refund. | Could you refund me, please? |

### B. Rhythm by rule

| # | Pattern | Before | After |
|---|---|---|---|
| 6 | **Forced triads** | The workshop offers connection, collaboration and peer feedback. | Bring a draft. You’ll read someone else’s work, and they’ll read yours. |
| 7 | **Repeated sentence openings** | She checked the address. She checked the door number. She knocked. | She checked the address against the number on the door one last time. Then she knocked. |
| 8 | **Dashes as the universal connector** | It rained — the tent leaked — we left. | It rained. The tent leaked, and we left. |
| 9 | **Stacked qualifiers** | It could potentially cost more if we go over 50 seats. | Once we go over 50 seats, we might have to pay more. |
| 10 | **Hyphenated pairs everywhere** | The process is well-documented. | The process is well documented. |
| 11 | **Passive voice and missing subjects** | Your application was rejected by the board. A new application may be submitted in May. | The board turned down your application. You can apply again in May. |

### C. Inflation and borrowed authority

| # | Pattern | Before | After |
|---|---|---|---|
| 12 | **Overused AI words** | Let's delve into the intricate pricing landscape. Plans start at $9 per seat. | Plans start at $9 per person. For a team of five, that’s $45. |
| 13 | **Inflated significance** | Our second shop marks a pivotal moment for customers who used to cross town to reach us. | For years you’ve crossed town to shop with us. Now we’re opening our second shop. This time we’re coming to you. |
| 14 | **Vague connection or association** | My association with the family bakery began at ten, folding boxes. | I was ten when I got my first job at the family bakery. I folded the boxes. |
| 15 | **Shallow -ing phrases** | The last bus now leaves at 11:15, accommodating workers whose shifts end at 11. | If you finish work at 11, you’ve got 15 minutes to catch the last bus. It leaves at 11:15. |
| 16 | **Sales language** | Our charming inn enjoys an unbeatable location opposite the ferry terminal. | When you step out of the ferry terminal, look across the street. That’s our inn. |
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
| 25 | **Writing about the document instead of its subject** | The table below presents seasonal fares. July is twice the price of May. | July fares are double May’s. A $50 ticket in May would cost $100 in July. |

### F. Writing for the wrong reader

| # | Pattern | Before | After |
|---|---|---|---|
| 26 | **Re-explaining what the reader knows** | As you know, entry requires a permit. Apply 48 hours before your Friday noon arrival. | Apply by noon on Wednesday. You need a permit to get in, and applications close 48 hours before you arrive at noon on Friday. |

## Full example

<details>
<summary>How a recital went, according to the pianist</summary>

**Before**

> My first piano recital was a memorable experience. I performed the opening four bars on three separate occasions before proceeding to the fifth. My teacher had encouraged me to continue playing in the event of a mistake. I did eventually complete the piece, and my brother, who had heard me practice it all summer, applauded before I finished.

**After**

> Before my first recital, my piano teacher told me that if I made a mistake, I should just keep going.
>
> I played the first four bars. Then I played them again. And then, for reasons I still can’t explain, I played them a third time.
>
> I did get to bar five, and eventually I got to the end. My brother started clapping a little early. He’d spent the whole summer listening to me practice. He knew how close I was.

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
