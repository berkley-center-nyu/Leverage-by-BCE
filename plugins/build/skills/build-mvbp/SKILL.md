---
name: build-mvbp
description: This skill should be used when a student types "/build-mvbp", or says "what should I build first", "pick my key feature", "what's my MVBP", "set my success mark" or "what should my ask be". Part of the build kit (Berkley Center for Entrepreneurship, NYU Stern). From the picked option it drafts 2 to 3 candidates side by side, each the one key feature inside the smallest end-to-end flow, citing its evidence and flagging a weak basis. It stops for the student to pick one with a why, to pick how an AI part is done (sample answers, by hand, or live), to accept or change a drafted ask from the signal ladder and a success mark with a denominator and a date set against Launch (locked before /build-make, in build-lock.json), and to say who will see it. It shows Aulet's three conditions as met or not yet. It never decides for the student.
---

# /build-mvbp: the one key feature, a real ask, a locked success mark

The MVBP is the smallest version of the product, built around the one feature from the solution that proves people want it, with a real ask attached. It is not the whole solution. Three stops, plus the AI mode for a candidate with an AI part. Time cap: about 8 minutes.

**First.** The plugin root is two folders up from this skill's base directory: `<this skill's base directory>/../../`. If you haven't read `<plugin root>/shared/rules.md` in this chat, read it now. Then, unless this chat has passed it, the folder check: `<plugin root>/shared/folder.md`. Then read `<this skill's base directory>/references/data-mvbp.md`, `references/mvbp-guide.md` and, if this chat hasn't read it, `<plugin root>/shared/citations.md`, in one command. The page is built by `<plugin root>/shared/render_page.py`. Run it only as a command, exactly as written. Never import it. If it refuses, fix the data: never edit or weaken it or `page-template.html`.

## 1. Check the file

Follow "Before a command starts" (MVBP needs Solution). Run `python3 <plugin root>/shared/render_page.py build.json --show steps,waiting_on_student,start,kind,solution.target_pain,solution.restate,solution.needs,solution.pick,solution.picked_option,mvbp,later` for the picked option, its evidence and the target; never read the whole of `build.json`. From Discover, a chat that hasn't run /build-solution adds `&& python3 <plugin root>/shared/render_page.py --counts discovery.json --cited` to that command: the citations the candidates can use (the target pain's and the picked option's), word for word. `steps.mvbp` `"running"`: pick up at the first open stop below. `"done"`: the mark is locked; one line and the card pointing to `/build-brief`. A locked mark changes only by starting over (`/build`).

## 2. Draft 2 or 3 candidates

Follow guide section 2 for each candidate, its form included (the run kit comes from it). The `kind` comes first: a website's or an agent's candidates are a `page` (an agent's with an AI part), a physical product's a `page + 3D model`. A candidate with an AI part names its use case (`ai_use`): read `references/ai-mode.md` first. Draft Aulet's three conditions, each "not yet" with what would meet it (guide section 4).

Save `mvbp.candidates` and `mvbp.conditions`, `steps.mvbp` `"running"`, `waiting_on_student` "Pick one candidate for your MVBP, with a few words on why." and a log line, and rebuild. For a candidate with an AI part, copy the line the renderer prints for it (`ai-mode.md`).

## 3. Stop 1: the candidate and why

Open with one line: "MVBP means the smallest version of your product, built around the one feature that proves people want it, with a real ask attached." Then show the candidates by number in plain words, each with what it leaves out to fit the class build time (its cuts, AI's guess) and the printed weak-basis flags, and point to the page. Never say which is better. Ask, and wait:

```
Reply with the number you want to build and a few words on why.
```

A why that only says they don't know gets one more question: "What makes you lean to that one, in a few words?" Anything they say on how it should look (colours, a feel, a site) goes in `brief.look` with your next save, never in `pick.why` (rules, Saving).

**The AI mode** (only when the picked candidate has an AI part, `ai_part` true): read `references/ai-mode.md` and follow its stop before the ask.

Then draft the ask and the mark (step 4) and make **one save**: `pick.candidate` and `pick.why` (word for word); the picked candidate's cuts on `later`; for a fake door, a pre-order or a money rung, `fake_door_message`; the drafted `ask` and `success_mark`; and `waiting_on_student` "Say yes to the ask and the success mark, or say what to change." Rebuild. (With an AI part, the pick, cuts and message are already saved.)

If your reading is that the pick is mainly for ease or a flashy demo, or it can't be tested by a build (`buildable: false`), read `references/pick-flags.md` and follow it.

## 4. Stop 2: the ask and the success mark (AI's guess, to check)

Follow guide sections 3 and 5: one ask from the ladder, never a compliment or a reaction, and a mark that counts one act fitting its rung, dated after the Launch date the renderer printed. Show them (already saved), ask, and wait:

```
Here's my draft (AI's guess, to check):
Ask: "<ask text>". <strength>
Success mark: <threshold> of the <out_of> people who see it <metric>, by <date>. What is counted: <act>.
It locks before you build, so it can't move to fit the result. Reply "yes" to set and lock both, or say what to change.
```

- **Changes:** apply them within the rules (an act, a denominator, a date after today), save, show the lines again and ask the same way.
- **A date on or before Launch** (the student moved it there): read `references/early-mark.md` and follow it.
- **"I don't know":** read `references/ask-default.md` and follow it.
- **"Yes":** one save with the mark copied into `mvbp.locked`, `locked_on` today, and `waiting_on_student` "Say who will see your MVBP first.", whose render line is `render_page.py build.json build.html --lock mark`. It locks the mark and the ask's rung together.

## 5. Stop 3: who will see it

Ask, and wait:

```
Who will see it first? Name them in a few words, for example "<a group drawn from their own idea>" or "people in my class".
```

The first example is drawn from their own idea (the restated user, in a few plain words), never a fixed one.

Record their words in `viewers.who` (roles only) and set `viewers.kind`. If they are friends, classmates or people close to them, say: "Friends and classmates are kind. Their reactions aren't customer evidence, so count only the act in your ask."

## 6. Finish

One save with the viewers: `steps.mvbp` `"done"`, `waiting_on_student` `""`, a log line (the pick with a why, the ask and mark accepted, who sees it). Rebuild. Card: the printed title, produced line from the printed lines ("2 candidates, 1 flagged as a weak basis. You picked: "<feature>". Ask: <rung in plain words>, <strength in a few words>. Success mark locked: <the sentence>."), "Your call: nothing to decide here", "When you're ready: type /build-brief".

## Never

- Never pick a candidate, an ask or a number for the student, or count a compliment, a reaction, a rating or a "said would" as success.
- Never change a locked mark or rung, take money in Session 2, or let a scoring method decide.
