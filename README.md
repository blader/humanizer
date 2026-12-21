# Humanizer

**Make AI writing sound like you.** An editing skill for English and Bangla prose.

[![Sponsored by cfo.ai. Meet Ari, your AI finance team. Try it free.](assets/cfo-ai.svg)](https://cfo.ai/?utm_source=github&utm_medium=sponsorship&utm_campaign=humanizer)

[![GitHub stars](https://img.shields.io/github/stars/blader/humanizer?style=flat)](https://github.com/blader/humanizer/stargazers) [![skills.sh installs](https://skills.sh/b/blader/humanizer)](https://skills.sh/blader/humanizer)

![Before: 🚀 We’re thrilled to unveil Undo Send! It’s not just a 10-second safety net. It’s a game-changer that empowers you to send with confidence. After: I kept sending emails that said “see attached” with nothing attached, so I built Undo Send. It gives you 10 seconds to take an email back.](assets/undo-send.svg)

```bash
npx skills add blader/humanizer
```

[Claude Code](#claude-code) · [Codex](#codex) · [Cursor](#cursor) · [Claude Desktop](#claudeai-and-claude-desktop) · [More ways to install](#installation)

**No terminal?** [Open the prompt](SKILL.md), copy it into your chat and paste your draft underneath.

## Try it

Give your agent a draft and a little context about who’s writing. Here’s the prompt that produced the example above with Claude Sonnet 5.5.

```text
Humanize this as a casual note from me, the developer. I kept sending
emails that said “see attached” with no attachment. Lead with that.

🚀 We’re thrilled to unveil Undo Send! It’s not just a 10-second safety net.
It’s a game-changer that empowers you to send with confidence.
```

## What changes

A customer waiting on a refund wants to know when the money will show up. A friend watering your tomatoes probably knows how you talk. Humanizer edits for the person on the other end.

| Draft | Rewrite |
|---|---|
| An erroneous duplicate charge was refunded today. Processing may take three business days. | I’m sorry we charged you twice. We refunded the extra charge today, but it may take three business days to show up. |
| I truly appreciate your invaluable assistance in watering the tomatoes during our absence. The first ripe one is yours. | Thanks for watering the tomatoes while we were away. The first ripe one’s yours. |
| Offline access is a game changer, empowering you to stay productive wherever life takes you. Your changes sync automatically on reconnection. | You can now edit documents offline, and your changes sync when you reconnect. |
| Absolute cell references remain invariant when formulas are copied. | When you copy a formula, an absolute reference like `$A$1` keeps pointing to cell A1. |
| Great question! We're thrilled to announce that the library now opens on Sundays. I hope this helps! | The library now opens on Sundays. |

And sometimes the original says it best.

> I’m glad we moved. I still miss the stupid radiator.

Humanizer checks [31 writing patterns](#the-31-patterns) — 26 for English, plus 5 more for Bangla (translated-from-English syntax, stock phrases like "বর্তমান যুগে", register slips between সাধু/চলিত and আপনি/তুমি, Bangla chatbot residue, and over-formal words) drawn from Wikipedia’s [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) and real edits. [Star Humanizer](https://github.com/blader/humanizer) to keep the examples handy.

## Match your voice

The rain is coming down, the wedding starts in an hour and you need to text the guests. Your draft sounds like it came from the venue.

> We regret to inform you that the outdoor wedding ceremony will take place indoors due to heavy rain. The original start time of 4 pm remains unchanged.

Here's what happens when you give Humanizer three different writing samples.

| Writing sample | Text to the guests |
|---|---|
| For the record, I voted for the blue one. The green one is growing on me. | For the record, the wedding ceremony is still at 4 pm. It's moving indoors because of the heavy rain. |
| bring a fork. or don't. i have, conservatively, a thousand forks. | sorry, it's raining hard, so the wedding's moving indoors. still 4 pm. |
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

## The 31 patterns

The first five are good places to start. A single word or punctuation mark tells you little about who wrote a sentence. The examples below illustrate edits, with full instructions and exceptions in [SKILL.md](SKILL.md).

### A. Staging instead of stating

| # | Pattern | Before | After |
|---|---|---|---|
| 1 | **Not X but Y** | It’s more than a new key. It’s a milestone. I finally have my own place. | This key opens the first place I’ve ever had to myself. |
| 2 | **One-line closers and dramatic fragments** | The printer jammed. Again. And again. Three times in ten minutes. | The printer jammed three times in ten minutes. |
| 3 | **Sayings that sound deep** | Trust is the currency of remote work. We rely on each other across time zones. | If I promise you a draft by the time you wake up in London, you should be able to read it over breakfast. |
| 4 | **Staged run-up before the point** | Here's what you need to know. The last ferry leaves at noon. | Catch the noon ferry. It's the last one of the day. |
| 5 | **Arguing with no one** | Don't get me wrong, I just want a refund. | Could you refund me, please? |

### B. Rhythm by rule

| # | Pattern | Before | After |
|---|---|---|---|
| 6 | **Forced triads** | The workshop offers connection, collaboration and peer feedback. | Bring a draft. You’ll read someone else’s work, and they’ll read yours. |
| 7 | **Repeated sentence openings** | She checked the address. She checked the door number. She knocked. | She checked the address against the number on the door before she knocked. |
| 8 | **Dashes as the universal connector** | It rained — the tent leaked — we left. | We left when the tent started leaking in the rain. |
| 9 | **Stacked qualifiers** | It could potentially cost more if we go over 50 seats. | Once we go over 50 seats, we might have to pay more. |
| 10 | **Hyphenated pairs everywhere** | The process is well-documented. | The process is well documented. |
| 11 | **Passive voice and missing subjects** | Your application was rejected by the board. A new application may be submitted in May. | The board turned down your application. You can apply again in May. |

### C. Inflation and borrowed authority

| # | Pattern | Before | After |
|---|---|---|---|
| 12 | **Overused AI words** | Let's delve into the intricate pricing landscape. Plans start at $9 per seat. | Plans start at $9 per person. For a team of five, that’s $45. |
| 13 | **Inflated significance** | Our second shop marks a pivotal moment for customers who used to cross town to reach us. | You used to cross town to shop with us. Now we’re opening our second shop in your neighborhood. |
| 14 | **Vague connection or association** | My association with the family bakery began at ten, folding boxes. | At ten, I folded boxes in the family bakery. |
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

### G. Bangla prose (বাংলা লেখা)

| # | Pattern | Before | After |
|---|---|---|---|
| 27 | **Translated-from-English syntax** | এই অ্যাপটি ব্যবহারকারীদের দ্বারা তাদের দৈনন্দিন কাজগুলোকে সহজে পরিচালনা করার জন্য ব্যবহৃত হতে পারে। | এই অ্যাপ দিয়ে প্রতিদিনের কাজগুলো সহজে গুছিয়ে রাখা যায়। |
| 28 | **Stock Bangla AI phrases** | বর্তমান যুগে প্রযুক্তি আমাদের জীবনে গুরুত্বপূর্ণ ভূমিকা পালন করে। | এখন প্রায় সব কাজই ফোনে হয়ে যায়। |
| 29 | **Register that keeps slipping** | আপনি যদি চাও, তাহলে তুমি এটা ব্যবহার করিয়া দেখতে পারো। | চাইলে এটা ব্যবহার করে দেখতে পারো। |
| 30 | **Bangla chatbot residue** | অবশ্যই! এখানে একটি সুন্দর কবিতা দেওয়া হলো: বৃষ্টি পড়ে টাপুর টুপুর। আশা করি এটি আপনার ভালো লেগেছে! | বৃষ্টি পড়ে টাপুর টুপুর। |
| 31 | **Over-formal words where plain ones exist** | বৃষ্টির হেতু অনুষ্ঠানটি স্থগিত করা হইয়াছে। | বৃষ্টির জন্য অনুষ্ঠানটা পিছিয়ে গেছে। |

## Full example

<details>
<summary>An email about a delayed order</summary>

**Before**

> We understand how important timely delivery is to you, and we sincerely apologize for any inconvenience this may have caused. Due to an unexpected delay at our warehouse, your order, originally scheduled to arrive on Friday, will now arrive on Monday.
>
> Your satisfaction is our top priority. If the updated delivery date no longer meets your needs, please don't hesitate to reach out to us by replying to this email by noon tomorrow to request a full refund.

**After**

> I’m sorry your order will be late. It got held up at our warehouse and will arrive on Monday instead of Friday.
>
> If Monday is too late, reply to this email by noon tomorrow and we’ll give you a full refund.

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
