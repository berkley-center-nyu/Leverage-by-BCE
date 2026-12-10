---
name: build-solution
description: This skill should be used when a student types "/build-solution", or says "pick my problem", "what should I solve first", "show me options", "compare ways to solve this", "generate solutions" or "help me choose a solution". Part of the build kit (Berkley Center for Entrepreneurship, NYU Stern). It scores the pains from the student's evidence as AI's guess, to check, has the student pick one target problem, restates it with its evidence, generates widely with the student's own idea left out, and shows exactly 3 options side by side, each criterion citing its evidence. The student picks one and says why. It never ranks the options.
---

# /build-solution: one target problem, then 3 options side by side

Pick the problem first, then compare ways to solve it. Two stops. Time cap: about 10 minutes. No web search: everything comes from Discover, the student's answers and your labelled guesses.

**First.** The plugin root is two folders up from this skill's base directory: `<this skill's base directory>/../../`. If you haven't read `<plugin root>/shared/rules.md` in this chat, read it now. Then, unless this chat has passed it, the folder check: `<plugin root>/shared/folder.md`. Then read `<this skill's base directory>/references/data-solution.md`, `references/solution-guide.md` and, if this chat hasn't read it, `<plugin root>/shared/citations.md`, in one command. The page is built by `<plugin root>/shared/render_page.py`. Run it only as a command, exactly as written. Never import it. If it refuses, fix the data: never edit or weaken it or `page-template.html`.

## 1. Check the file

Follow "Before a command starts". `steps.solution` `"running"`: pick up at the open stop (no pain is the target yet: stop 1; options shown but no pick or why: stop 2). `"done"`: one line and the card pointing to `/build-mvbp`.

## 2. The pains and their scores

From Discover, run `python3 <plugin root>/shared/render_page.py --counts discovery.json`: the student's own idea, the counts for every possible pain, the workarounds as context, and every citation, word for word. That is all /build-solution reads from Discover: no other read of `build.json` or `discovery.json`. From the student's answers (the skip path, or the 5 questions of a folder Build 0.3 started), run `python3 <plugin root>/shared/render_page.py build.json --show questions,steps,waiting_on_student,solution` for the answers.

List every pain (guide section 1), give each an `ai_score` from the printed counts only, and set `score` to the same. Save `solution.pains` with `steps.solution` `"running"`, `waiting_on_student` "Pick the pain to work on, and change any score you disagree with." and a log line, and rebuild. The renderer prints each pain's counts line: that line is the score's reason.

## 3. Stop 1: the target problem, and any score

Show the pains numbered, one line each: the statement, "score <n> of 10, AI's guess, to check", and the counts line as printed. Workarounds are context, in one line under the list, never pains. Ask, and wait:

```
Reply with the number of the pain to work on. To change a score, add it after, like "2, and pain 3 is a 4".
```

Set `target: true` on their pick and apply any changed score to `score` (keep `ai_score`). A dropped pain is removed and the rest renumbered. With only one pain, ask instead: "There's one pain on your page: "<statement>". Reply "yes" to work on it, or tell me what to change."

## 4. Restate the target, then generate wide and show 3

Fill `solution.restate` (who has it, what they do today, where, how often), each citing its evidence (guide section 2). Unknown is `"unknown"` with the single `unknown` citation. In the 5-question start, an "I don't know" answer becomes AI's guess here, labelled.

If a `future` assumption or answer 1 names a product ("an app that..."), first write the need underneath it in `solution.needs`.

Follow guide sections 3 to 5: raw options from the target's evidence with the student's idea left out, all written into `solution.raw` before you look at the idea again; then 2 shortlisted plus their own idea as the third (`own_idea: true`, `raw: ""`), or 3 shortlisted when they have none. Give their idea the form that fits their words best (a service stays a service). Save the target, the restated parts, the needs, `raw` and `options`, with `waiting_on_student` "Pick one of the 3 options, with a few words on why.", and rebuild.

## 5. Stop 2: the option and why

Show the 3 options by number, one or two lines each, with their form in plain words, and point to the page: "The full comparison, with the evidence for each, is on your page (build.html), section "Pains and options"." Add one line on their own idea, as a statement: "Your idea is option <n>, as a <form in plain words>." On the skip path add: "Your idea, left out while the other options were made: "<answer 2>"." (In a 0.3 folder's 5 questions: `questions.split.idea`.) Never say which option is better. Then one question, and wait:

```
Reply with the option number and a few words on why. <Only in a start from their answers, when they have an idea of their own: If I got your idea's form wrong, say so in the same reply.>
```

The bracketed sentence goes in only in a start from their answers, when an option is their own idea (answer 2 on the skip path; answer 1 in a 0.3 folder's 5 questions, where "or your answer's split" follows "form"). A start from Discover leaves it out.

A number with no why, or a why that only says they don't know ("I don't know", "not sure"), gets one more question: "What makes you lean to that one, in a few words?" If the answer is still no why, save the stop and end with "Decide your option and a few words on why, then type /build-solution" (rule 2). If they correct the form or the split, apply it in the finishing save. If the pick needs large data or model training, or is a physical product, say in one line what happens next (the page shows the referral).

**Rehearsal**, only if the student asks to rehearse with a pretend customer: label it "simulated", save it in `solution.rehearsals` with the questions to ask a real person, and say it never counts.

## 6. Finish

One save: `pick.option` and `pick.why` (word for word), `steps.solution` `"done"`, `waiting_on_student` `""`, a log line (target, scores changed, option picked with a why). Rebuild. Card: the printed title, produced line from the printed counts ("3 pains scored, 1 score changed by you. 3 options, side by side, from 9 raw options across 7 forms. You picked: "<option name>"."), "Your call: nothing to decide here", "When you're ready: type /build-mvbp".

## Never

- Never rank the options, call one the best, or hint at which to pick.
- Never show one option alone, or more or fewer than 3.
- Never cite what Discover doesn't hold, or a quote not copied word for word.
- Never count a simulated answer, or present a guess as evidence.
- Never polish, shorten or fill in the student's why.
