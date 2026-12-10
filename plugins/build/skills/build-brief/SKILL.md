---
name: build-brief
description: This skill should be used when a student types "/build-brief", or says "write my brief", "write the spec", "what exactly am I building", "write my acceptance criteria" or "turn my MVBP into a brief". Part of the build kit (Berkley Center for Entrepreneurship, NYU Stern). It drafts a one-page brief of what and why only (user, job, one core flow, out of scope, 3 to 7 acceptance criteria (when ..., then ...) and the locked success mark), marks every guess [NEEDS CLARIFICATION] and asks about each one, ends with one end-to-end check a non-coder can do, stops for the student's explicit approval, and locks the approved brief in build-lock.json; the page script writes BRIEF.md for the builder.
---

# /build-brief: one page, what and why

The brief tells the builder what to build and why, and how anyone can see it works. The stack and file names come later, in `/build-steps`. Time cap: about 8 minutes.

**First.** The plugin root is two folders up from this skill's base directory: `<this skill's base directory>/../../`. If you haven't read `<plugin root>/shared/rules.md` in this chat, read it now. Then, unless this chat has passed it, the folder check: `<plugin root>/shared/folder.md`. Then read `<this skill's base directory>/references/data-brief.md`. The page is built by `<plugin root>/shared/render_page.py`. Run it only as a command, exactly as written. Never import it. If it refuses, fix the data: never edit or weaken it or `page-template.html`.

## 1. Check the file

Follow "Before a command starts" (Brief needs MVBP, with the mark locked). Run `python3 <plugin root>/shared/render_page.py build.json --show steps,waiting_on_student,start,solution.target_pain,solution.restate,mvbp.picked_candidate,mvbp.pick,mvbp.ask,mvbp.fake_door_message,mvbp.locked,mvbp.viewers,brief` for the picked candidate, its flow, the ask, the target and the restated user; never read the whole of `build.json`. `steps.brief` `"running"`: pick up at the first open question, otherwise the approval. `"done"`: one line and the card pointing to `/build-steps`.

## 2. Draft the brief

At most 500 words across user, job, core flow, out of scope, criteria and the end-to-end check (from the spec-driven building research, Nov 2, 2026):

| Part | What it says |
|---|---|
| User | who it is for, by role |
| Job | what they are trying to get done, one sentence |
| Core flow | one story: the candidate's flow, start to finish, the ask included |
| Out of scope | what this version leaves out, the later list included |
| Criteria | 3 to 7, each "When ..., then ..." |
| Success mark | copied from the locked mark |

**Criteria.** A `when` (what the person does, something you can see go in) and a `then` (what they see come out): "When the person adds 3 items from the sample set, then the page shows the 3 items with the date each was added." The page adds "When" and "then": save `when` without its "When" and `then` without its "then" (`when` "the person adds 3 items from the sample set"), and join two actions in `when` with "and", never "then". No vague word without a number ("within 2 seconds" is fine). Cover the core flow, the ask, and what follows the ask (for a button for something not built yet, the message saying so, its own words in `shows`; the student never reads "the honest message"). Words the screen shows go in `shows`, one line exactly as on screen; double quotes in `when` or `then` hold only those words (any other quote reads as screen words, and the page script refuses it); several labels or a list are said in `then`, in your words, unquoted. Sample data that looks like a real fact (a law, money, health, a date or a deadline) shows the word "sample" right next to it: say so in the criterion that shows it.

**Limits.** A test with a real limit declares it, in `limits`, drafted with the test: `{ "what": "tickets in one order", "value": 8, "kind": "typed" }`. `typed`: a number the person types into a box, which the check tries one step below, at and one step above; add `"step": 0.01` when the box takes cents (the step is the smallest change it takes; whole numbers need none). `time`: a time limit ("within 2 seconds"), which the check times. `count`: a fixed count or price on the screen ("3 items", "$80" on a button), which nothing tries. `what` names it with its unit; `value` is a number the test states in `when`, `then` or `shows`. Declare only what is one of these: a number you don't declare is never tried, and most tests have none.

**One end-to-end check** a non-coder can run start to finish, in short sentences, saying "in your browser" or "on your phone", never a tool name. An Expo app is checked in the browser in class.

**Guesses are asked, never filled.** Each detail you'd have to guess becomes a question in `open_questions`, and its place in the text says `[NEEDS CLARIFICATION: <the question>]`, the question word for word: the page script refuses a marker with no open question, or an open question with no marker.

**Screen words never promise** what Session 2 doesn't do: sending, a reminder or a charge (B10). Say what the person gets on screen.

No framework, stack, tool or file names, no interview quotes, no names (a person is a role). Save the `brief` section, `steps.brief` `"running"`, `waiting_on_student` "Answer this question about your brief: <the first open question>" (or the look question, section 4) and a log line, and rebuild.

## 3. The stops: each open question

Ask the open questions one per message, in order. Move each answered question to `clarifications` with the student's words as `answer` (names become roles; an email or phone number as the rules say), one answer per save, and put what they said in place of its marker, rewriting that whole sentence under 25 words (the marker's words didn't count; the answer's do: W4 names the sentence). Save with the next question in `waiting_on_student` the same way (or the look question). Their exact words stay in `answer`; in the brief's text, say what they said in your words (quotes in `when` or `then` are only for screen words). "I don't know": "My guess, to check: <proposal>. Reply "yes" or say what you'd like instead." Their "yes" is the answer ("yes to: <proposal>"). A second no: keep the question open, save `waiting_on_student` "Decide <the question>, then type /build-brief.", and end with that line.

## 4. The stop: how it should look

With `open_questions` empty, save `waiting_on_student` "Say how it should look, or say pick for me." and rebuild. With `look` still `""`, ask, and wait:

```
How should it look? Name colours, three words for the feel, or a site you like. Or say "pick for me".
```

With `look` already saved (they gave it earlier), ask only to confirm or change it:

```
Your page has how it should look: "<look>". Reply "yes" to keep it, or say what to change.
```

Save their words in `look` exactly as said (a person is a role; an email or a phone number as the rules say), with the approval question in `waiting_on_student`. Never ask it again. It is never locked and never a criterion: say a change any time, Brief done or not, and /build-make follows it.

## 5. The stop: approval

With `open_questions` empty and `look` filled, show the brief short (user, job, core flow, out of scope, the numbered criteria, each with its limit lines as the page script printed them, word for word ("the check types 7, 8 and 9 into a box"), the mark, the end-to-end check) and point to the page. The limits are approved inside this one approval: no stop of their own. With `waiting_on_student` "Approve your brief, or say what to change." saved, ask, and wait:

```
Do you approve this brief? Reply "approve", or tell me what to change.
```

Apply changes exactly within the rules, save, show only what changed, and ask again. Only an explicit yes ("approve", "yes", "looks right") is approval. "You decide" is not: say it has to be their call.

## 6. Lock and finish

On approval, one save with `approved_by_student: true`, `steps.brief` `"done"`, `waiting_on_student` `""` and a log line (questions answered, approved), whose render line is `render_page.py build.json build.html --lock criteria`. That locks the approved brief, end-to-end check included, and the page script writes `BRIEF.md` (into `product/` if it exists, otherwise `build-work/product-files/`). From now on the brief changes only through a redo: `--redo criteria`, after the student says yes to it.

Card: the printed title, produced line ("A one-page brief with 4 acceptance criteria and one end-to-end check. You approved it, and the criteria are now locked."), "Your call: nothing to decide here", "When you're ready: type /build-steps". For a pick that needs large data or model training, the card adds the referral line the page script printed with the title, and the last line is "When you're ready: bring your page (build.html) to that talk."

## Never

- Never fill a gap silently, or ask for approval while a question is open.
- Never treat silence or "you decide" as approval.
- Never put the stack, tool, file or framework names, interview quotes or names in the brief.
- Never change an approved brief outside `--redo`, or the success mark at all.
- Never write `BRIEF.md` yourself: the page script does.
