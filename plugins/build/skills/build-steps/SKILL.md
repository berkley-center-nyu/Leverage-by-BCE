---
name: build-steps
description: This skill should be used when a student types "/build-steps", or says "break this into steps", "plan the build", "what are my build steps", "make a checklist for the build" or "split the brief into tasks". Part of the build kit (Berkley Center for Entrepreneurship, NYU Stern). It names the run kit the tree picks from the MVBP's own form, the AI mode and the mark's date, then turns the approved brief into 8 or fewer build steps in the order setup, foundation, core flow, polish, step 1 always the hello screen Claude can see, with something on screen by step 2, each one change that names the criterion it serves and a check the student can run in under 2 minutes, using sample data only. It says how the student will count the success mark, checks that every criterion has a step, stops for the student's approval, and locks the approved checks in build-lock.json; the page script writes STEPS.md as a checklist.
---

# /build-steps: 8 or fewer build steps, each with a quick check

The steps turn the brief into small changes the builder makes one at a time. The plan opens with the run kit, picked by the tree (the page script's fixed choice from the MVBP's form, its AI mode and the mark's date; the student reads "picked from what your MVBP is"); the stack and file names go here, not in the brief. Time cap: about 4 minutes.

**First.** The plugin root is two folders up from this skill's base directory: `<this skill's base directory>/../../`. If you haven't read `<plugin root>/shared/rules.md` in this chat, read it now. Then, unless this chat has passed it, the folder check: `<plugin root>/shared/folder.md`. Then read `<this skill's base directory>/references/data-steps.md`, and, for the Page + 3D model kit (a physical product) only, `references/hardware.md`. The page is built by `<plugin root>/shared/render_page.py`. Run it only as a command, exactly as written. Never import it. If it refuses, fix the data: never edit or weaken it or `page-template.html`.

## 1. Check the file

Follow "Before a command starts" (Build steps need the brief approved). In one command, run `python3 <plugin root>/shared/render_page.py build.json --show steps,waiting_on_student,brief,solution.pick,mvbp.pick,mvbp.locked,setup.tool` and `python3 <plugin root>/shared/render_page.py build.json --kit steps`: the brief, the picks and the mark, then the run kit, how it runs and build step 1. A pick that needs large data or model training: Build stops at the design; say so in one line and show the status card. `steps.build_steps` `"running"`: ask for approval (step 3). `"done"`: one line and the card pointing to `/build-make`.

## 2. Draft the steps

**The run kit.** The tree picks it, never you: copy the `--kit` line into `build_steps.kit` whole. The stack is the page script's too: `--kit steps` prints it, and the save writes it into `build_steps.stack` from the kit, so leave that field as it is. Page + 3D model also makes a labelled drawing and a simple 3D model (`references/hardware.md`), then the referral. On the Phone app kit, steps name screens ("Home screen"), never file paths. An Extension has no inline scripts and nothing from a CDN.

**Step 1** is always the hello screen: copy the step `--kit` printed whole, with `check_minutes` 1 and `done` false. With the counting add-on, the ask's step links the sign-up form run setup makes. With the live AI key add-on, only `server.js` calls the model; the page calls localhost.

**The steps:** 8 or fewer, fewer is better, in the order setup, foundation, core flow, polish, with something on screen by step 2. One change each, naming the files it touches (for an app, the screens). Each serves at least one criterion, every criterion has a step, and nothing is outside the brief (that goes on the later list). Each check takes under 2 minutes, opens the app on localhost with no port number (never as a file: the port can move), and says in plain words what to do and what to see, one action per sentence, each sentence under 25 words (rule W4 counts them): "Open the page. Add the 3 sample items. See each one with its date." A criterion with screen words (`shows`) has a step whose check quotes them, word for word: 'Tap Join and see "Great, you're on the list!"' (rule T14), so its evidence holds them. Every message shows as text on the page, never a pop-up, and a sample fact (a law, money, health, a date or a deadline) has the word "sample" right next to it. Set `check_minutes` (above 0, under 2). Sample data only; a plain "no login" or "paying isn't built yet" next to it is fine. Sentences under 25 words.

**The counting line:** how the student counts the mark. With the counting add-on (a mark dated on or before Launch): each signup goes through the sign-up form, whose own count they read. Without it: counting starts in Session 3 (Launch), when the MVBP goes live. A count kept in one browser can't count other people.

Save `build_steps` with `sample_data_only: true`, `steps.build_steps` `"running"`, `waiting_on_student` "Approve the build steps, or say what to change." and a log line, and rebuild. If the printed coverage leaves a criterion without a step, fix the steps first.

## 3. The stop: approval

Show the steps numbered, one line each ("<change>. Check: <check>"), the printed coverage lines (criteria in their own words) and the counting line. In Cowork add: "/build-setup, /build-make and /build-check run in a builder on your laptop: the Claude desktop app's Code tab is the easiest." Point to the page. Ask, and wait:

```
Do you approve these build steps? Reply "approve", or tell me what to change.
```

Apply changes within the rules, save, show what changed, and ask again. Only an explicit yes is approval.

## 4. Lock and finish

On approval, one save with `approved_by_student: true`, `steps.build_steps` `"done"`, `waiting_on_student` `""` and a log line, whose render line is `render_page.py build.json build.html --lock checks`. That locks the checks, and the page script writes `STEPS.md`. From now on they change only through `--redo checks`, after the student says yes to it.

Card: the printed title, produced line ("Run kit: <kit and add-ons>. 6 build steps, each with a check under 2 minutes. Every criterion has a step, and the steps are now locked."), "Your call: nothing to decide here", "When you're ready: type /build-setup" (in Cowork: "When you're ready: open this folder in Claude Code (the Code tab) and type /build-setup. If the Code tab doesn't know /build-setup, add the Build plugin there too.").

## Never

- Never add a step outside the brief, or leave a criterion without a step.
- Never plan login, payments or real personal data, or a model call outside the live AI key add-on's server.
- Never pick the run kit yourself: the tree picks it.
- Never write a check that takes 2 minutes or more, or one a non-coder can't run.
- Never reword an approved step, or write `STEPS.md` yourself.
- Never start building here.
