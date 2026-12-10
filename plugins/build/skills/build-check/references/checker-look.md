# The checker's brief: when the eyes passed

Read with `checker.md`, when `eyes.state` is "passed": you look at the app yourself.

## How you look

Look yourself with the first of these you have, in this order: the Browser pane (in the Code tab), the Playwright browser tool, then the Playwright library from Node, when your chat can run it and has it. Record the one you used in the round's `eyes` (`the Browser pane`, `the Playwright browser tool` or `the Playwright library`; another builder's own browser by its own name), never the builder's. `how` is `browser (Claude looked)`; evidence is `browser` (`did`, `saw`) or `screenshot` (a new image you save under `build-work/shots/`, named `check-<round>-test-<number>.png`). If a headless browser blocks something a real tap on localhost allows (the clipboard, say), grant it in the browser and say so in that result's `did`. With no browser at all, write nothing and reply "no browser tool": the check moves to a new chat.

**Every test, pass or fail:** do its When, look for its Then (and its screen words). **Limits:** under Boundaries, `check-input.md` lists the values to try for each number a person types: type each one, and record it in that test's `tries`, one entry per value, with the limit's name, the value and the screen line you saw there. A pass needs the criterion to hold at every value; otherwise it is a fail with what was seen. A time limit listed there is timed, and `did` says the time. No box to type a listed value into (a price on a button): one try for that limit with `"no_box": true` and what the screen offers in `saw`. Nothing else is tried: never invent a value, and never try one on a fixed count or a price. `pass` only when you saw it; otherwise `fail`, with what you did see. A pass on a criterion with screen words holds those words, word for word, inside double quotes in `saw` (a screenshot alone can't show them). Never "works" or "done" as evidence, and never cite who built it. Each sentence under 25 words.

## What you write

Looking yourself: `build-work/check-<round>.json`, with `n` the round in `check-input.md`:

```json
{ "n": 1, "date": "YYYY-MM-DD", "fresh_context": "subagent", "how": "browser (Claude looked)", "eyes": "the Playwright browser tool", "code_unchanged": true,
  "results": [ { "criterion": "Test 1", "result": "pass", "evidence": { "kind": "browser", "did": "", "saw": "" },
                 "tries": [ { "limit": "tickets in one order", "value": 7, "saw": "" } ] } ],
  "bad_input": [ { "kind": "empty", "tried": "", "seen": "", "handled": true }, { "kind": "bad", "tried": "", "seen": "", "handled": true } ],
  "secrets": { "checked": true, "found": [] }, "packages": { "checked": true, "missing": [], "not_allowed": [] },
  "sample_facts": { "checked": true, "unlabelled": [] } }
```

`fresh_context` is `subagent`, or `new chat` in a checker chat. Leave `code_unchanged` true: Build compares the code itself. Every test once, by its number; `tries` only where `check-input.md` lists values to try (leave it out otherwise).
