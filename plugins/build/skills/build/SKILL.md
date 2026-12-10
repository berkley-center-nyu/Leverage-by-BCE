---
name: build
description: This skill should be used when a student types "/build", or says "start building", "turn my discovery into a product", "where am I in build", "what's my next build step", "resume my build" or "continue the whole build path". It starts the build kit for session 2 of the AI Build Lab for Founders series at the Berkley Center for Entrepreneurship (NYU Stern), part of Leverage by BCE. It checks the folder first, asks what the student is building, reads their Discover page without changing it (or asks 5 short questions when they skip Discover), makes a first look, reports status and the next command, and runs the whole path when chosen. It never judges the idea.
---

# /build: start, status and the whole-path run

Starts the kit, says where the student is, and drives the whole-path run. Time cap: about 2 minutes, not counting the start's questions and the first look.

**First.** The plugin root is two folders up from this skill's base directory: `<this skill's base directory>/../../`. If you haven't read `<plugin root>/shared/rules.md` in this chat, read it now. Read it with `<plugin root>/shared/folder.md` and `<this skill's base directory>/references/data-build.md`, in one command. The page is built by `<plugin root>/shared/render_page.py`. Run it only as a command, exactly as written. Never import it. If it refuses, fix the data: never edit or weaken it or `page-template.html`.

Work in the student's open folder, their idea folder. Never change `discovery.json`, `discovery.html` or `interviews/`.

## 0. A folder first

Before anything else, the folder check (`shared/folder.md`), unless this chat has passed it: no folder, one not the student's own or one inside a git repository stops, saving nothing; in Cowork it asks once. Then section A or B.

## A. No build.json yet

### 1. The first question, always

Ask exactly this, and wait:

```
What are you building? 1) an app, 2) a website or landing page, 3) an agent (an AI assistant that does a job for someone), 4) a physical product.
```

The answer is the product kind: `app`, `website`, `agent` or `physical product` (unclear: ask again in simpler words). The start saves it with `--kind`, and it picks the run kit later. No practice project: Build works on their own idea.

### 2. A Discover page is here

`discovery.json` is here. Never ask whether they did Discover. Run `python3 <plugin root>/shared/render_page.py build.json build.html --start discover --kind "<kind>"` (it writes `build.json` and `build-lock.json`, the name question open). Say "I found your Discover page. Two quick questions for a first look at your product, then the path." Then questions 4 and 5 of section 4, the first look (section 5) and the welcome (section 6).

### 3. No Discover page

Ask exactly this, and wait:

```
Did you do Discover for this idea?
```

- **Yes.** Save nothing. Send this, and stop:

```
Build reads your Discover page from this folder. Two ways to get it here:
1. Easiest: open the folder that holds your Discover page (discovery.html) instead: in Cowork, + under the chat box, then Add folder; in the Code tab, a new session with Select folder.
2. Or copy your Discover files into this folder: discovery.json, discovery.html and the interviews folder. Mac: select them in Finder, Edit, Copy, open this folder, Edit, Paste. Windows: select them in File Explorer, right-click, Copy, open this folder, right-click, Paste.
Then type /build again (in Codex: type "run /build"). Build never changes your Discover files.
```

- **No.** Ask exactly this, and wait:

```
Two ways to go: 1) Do Discover first (recommended: type /discover), 2) Skip it and build from your answers.
```

  - **1, Discover first.** Save nothing. Say: "Type /discover in this folder (the Discover kit, Session 1). When your Discover page is ready, type /build again." Card: "Start", produced line "Nothing saved yet: Build will start from your Discover page.", "Your call: nothing to decide here", "When you're ready: type /discover".
  - **2, skip it.** Run `python3 <plugin root>/shared/render_page.py build.json build.html --start skip --kind "<kind>"` (it writes `build.json` with question 1 open), then all five questions of section 4.

### 4. The questions

One per message, short, each word for word with its example. Save each answer word for word before the next, `waiting_on_student` naming the next question ("Answer question 2 of 5: what is your solution?"). A person becomes a role ("a classmate"); say so in one line.

1. What problem are you solving? For example: "Dog owners can't find a walker at short notice."
2. What is your solution, in one sentence? For example: "An app that books a checked dog walker within an hour."
3. Who is it for? For example: "students 18 to 22".
4. What is your company called? Give a name, or say "suggest one" and I'll offer 3. For example: "Walkies".
5. How should it look? Name colours or a style you like, or say "pick for me". For example: "navy and orange, playful".

- **Answers 1 to 3** go in `questions.answers`. To 3, "I don't know": "That's what Discover finds out, with real people: you can type /discover any time. For now a simple answer is enough, such as "students 18 to 22". Who is it for?" A second "I don't know" is saved as said.
- **Answer 4** goes in `first_look.name.answer`, the name in `name.name`. For "suggest one" (or "I don't know"), offer 3 names, labelled AI's guess, each with why, saved in `name.ideas` with "Pick one of the 3 names, or give your own." waiting. Their pick, or their own name, is `name.name`.
- **Answer 5** goes in `first_look.look.answer` and in `brief.look`. Colours or a style: draft one look from their words in `look.chosen`. For "pick for me" (or "I don't know"), ask "Three words for how it should feel?" (`look.feel`), then save 2 clearly different looks in `look.options` with "Pick look A or B." waiting: both are drawn in `first-look.html` and on the page. Ask "Open first-look.html to see both looks. Which do you want, A or B?" Save `picked` and `chosen` (that look, copied exactly), and their pick in `brief.look`.
- **A look:** colours `#rrggbb`, font clean, classic, friendly, bold or technical; the page script refuses one that can't be read.
- **"I don't know"** on the skip path: the page script prints the Discover line after the save. Say it, then go on.

### 5. The first look

In the save with the look (or its pick), draft `first_look.sketch` from what you know (their answers, or the Discover page), inventing no facts:

- **website:** `headline`, 1 to 3 `lines`, and `button` (the call to action);
- **app:** `headline` and 1 to 4 `lines`, what the home screen lists;
- **agent:** `exchange`, 2 to 4 lines `{ "who": "person" or "agent", "says": "..." }`, a person first: one example, labelled sample;
- **physical product:** `headline`, one line on what it is, and `shape`, the closest of box, cylinder or slab: a 3D mockup in their colours that turns when dragged.

The page script writes `first-look.html` and draws it on the page too: a few minutes at most, no stop of its own. Send "Your first look is ready: open first-look.html (it's on your page, build.html, too). It's a quick sketch from what you've told me, not a design." with one line on what it shows. The start can't end before it.

### 6. The welcome

Send this, every word kept, and wait:

```
**Welcome to Build**
Session 2 of the AI Build Lab for Founders series at NYU Stern's Berkley Center for Entrepreneurship

I found your Discover page. Build takes what you found there to one working feature you can show people.

Building needs your laptop: the Claude desktop app's Code tab (recommended), Claude Code, Cursor or Codex. If you can, carry on in one of them now, so you don't switch apps halfway.

**The path**
- `/build-solution` (about 10 min): pick one pain, then compare 3 ways to solve it, side by side.
- `/build-mvbp` (about 8 min): pick the one key feature, a real ask, and a success mark that gets locked. MVBP means the smallest version of your product, built around the one feature that proves people want it, with a real ask attached.
- `/build-brief` (about 8 min): a one-page brief you approve.
- `/build-steps` (about 4 min): 8 or fewer build steps, each with a quick check, and the run kit for your kind of app.
- `/build-setup` (about 8 min, up to 20 for a phone app, 5 more with a live AI key): only what your app needs to run on your laptop, then Claude checks it can see it.
- `/build-make` (about 40 to 45 min): build one step at a time; Claude looks at each and saves it. It needs the Claude desktop app's Code tab (recommended), Claude Code, Cursor or Codex on your laptop.
- `/build-check` (about 8 min, 11 if you report the screen yourself): a fresh check against your brief, pass or fail for each criterion.

**How it works**
- AI drafts and assesses. You decide, at every stop.
- Nothing here says whether your idea is good. The people who use what you build will tell you.
- Everything goes on your page, build.html, in this folder. Your Discover page and interview notes are never changed.

How do you want to go?
1. Step by step: I do one step, then wait for you to type the next command.
2. The whole path: I run every step in order and stop only when you need to decide something.
```

On the skip path, send it with its line "I found your Discover page. Build takes what you found there to one working feature you can show people." replaced by "Thanks. Build takes your answers to one working feature you can show people." and, on a line of its own, "Not validated yet: this is built from your answers only. Run /discover to test it with real evidence and get a better result." Save the mode question first (`waiting_on_student` "Choose step by step or the whole path."). If the answer is unclear, ask again in simpler words.

### 7. Save the mode and end

In one save: `mode` `"step"` or `"path"`, `steps.start` `"done"`, `waiting_on_student` `""`, and a log line (`Chose step by step.` or `Chose the whole path.`; on the skip path, `Answered the start's questions. Chose ...`).

- **Step by step:** "Your page is ready: build.html. It fills in as you go." Then the Start card: produced line where they started, what they're building and the first look, "Your call: nothing to decide here", next `/build-solution`. On the skip path its first line under the title is the not-validated line, as the page script prints it with the card title.
- **Whole path:** no card. "Saved. Starting with Solution." Then section C.

## B. build.json exists

Never ask again for anything the file holds. A status check writes no log line.

1. **Rebuild once** and read what it prints. If it refuses, fix only format slips; never fill in a student's decision. Refused with F9 (a folder an earlier test version started): say "This folder was started with an earlier test version of Build, which this one can't carry on from." and offer starting over (item 3), which keeps the old files.
2. **The start still running:** pick up at its open question (the page shows the questions and what is answered). A folder Build 0.3 started from its 5 questions carries on with them, as the page lists them, word for word.
3. **Discover changed or appeared** (`start` is discover and the `updated` date in `discovery.json` differs from `discovery.discovery_updated`, or `start` is skip or questions and a `discovery.json` is now here), **a missing page**, **a mode switch** or **starting over**: read `references/start-over.md` and follow it.
4. **Status.** Read `--show steps,waiting_words,make` (`waiting_words` is the waiting line in this builder's words, as the page shows it). Done: steps `"done"`. Running: a step `"running"`, with what it waits on, or for Make the step it is on. Next: a running step's command; else the first step not done (`/build-solution` to `/build-check`, `/build-setup` included); `/build-make` after a check whose `check.next` is fix; nothing when Check is done with nothing to fix.
5. **Tell the student** in at most four plain lines, then the status card, and ask nothing. On the skip path the card's first line under the title is the not-validated line:

```text
✓ Status check done
  Done: <steps done, or "nothing yet">. Running: <or leave out>. Waiting on you: <waiting_words, or "nothing">.

  Your call: nothing to decide here

  When you're ready: type /<command that resolves what's waiting, or the next step>
```

6. **Whole path:** if `mode` is `"path"` and a step up to Check isn't done, say "Picking up where you left off: <step name>." and continue section C, with no status card.

## C. The whole-path run

Read `references/path-run.md` and follow it.

## Never

- Never say whether the idea is good, promising or worth building.
- Never pick for the student, or answer a stop for them.
- Never change `discovery.json`, `discovery.html` or `interviews/`.
- Never offer a practice project, or edit `build.html` or `first-look.html` by hand.
