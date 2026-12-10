---
name: build-make
description: This skill should be used when a student types "/build-make", or says "build it", "start building", "build the next step", "fix what the check found" or "carry on building". Part of the build kit (Berkley Center for Entrepreneurship, NYU Stern). It builds the product one step at a time from product/STEPS.md, after run setup: it says what done means before coding, runs the step's check exactly as written, and Claude looks at the running app itself for the evidence (the student types what the screen shows only if Claude's eyes failed), then ticks and commits the step before the next one starts. It never edits, deletes or skips a check, puts new ideas on the later list, lets the student decide any cut, and after two failed fixes stops, goes back to the last commit and asks for a fresh session.
---

# /build-make: one step at a time, checked and saved

Build the steps in `product/STEPS.md` (read it once per chat, before the first step still to do: `cat product/STEPS.md`; a chat that only fixes gaps skips it), in order. Each step's check passes and a commit is made before the next starts. Time cap: about 40 to 45 minutes.

**First.** The plugin root is two folders up from this skill's base directory: `<this skill's base directory>/../../`. If you haven't read `<plugin root>/shared/rules.md` in this chat, read it now. Then, unless this chat has passed it, the folder check: `<plugin root>/shared/folder.md`. Then read `<this skill's base directory>/references/data-make.md` and, if this chat hasn't read it, `<plugin root>/shared/evidence.md`, in one command. The page is built by `<plugin root>/shared/render_page.py`. Run it only as a command, exactly as written. Never import it. If it refuses, fix the data: never edit or weaken it or `page-template.html`.

## 1. Check the file

Follow "Before a command starts" (Make needs Build steps and Setup). Run `python3 <plugin root>/shared/render_page.py build.json --show steps,waiting_on_student,brief.look,build_steps.kit,setup.tool,setup.eyes,make,check.next,check.decision,check.last_gaps` for what Make needs. Then:

- The mark isn't locked, or the pick needs large data or model training: finish /build-mvbp first, or say Build stopped at the design (status card).
- `make.restart_needed` `true`: if this chat wrote code for this run, say "This chat already tried that step twice. Open a new chat in this same folder and type /build-make." and stop, with no card. In a new chat, read `references/restart.md` and follow it.
- `steps.make` `"running"`: pick up at the first step or fix not done.
- `steps.make` `"done"` with gaps to fix: section 4.
- `"done"` with nothing to fix: one line and the card pointing to `/build-check`.

## 2. How you look at the app

Run setup proved this chat's eyes (`setup.eyes`): start the app as `--kit` printed (the Code tab from `launch.json`, by itself; elsewhere the student's own terminal, still running from Setup), then open it on its address, never as a file. The eyes are fixed once Setup recorded them; if they stopped working or work again after failing, the student moved to another builder or another app took the port, read `<plugin root>/skills/build-setup/references/eyes-again.md` and follow it.

- **The eyes check passed:** every check is Claude's own look, with the eyes `setup.eyes.used` names, recorded as `shared/evidence.md` says (`did` and `saw`, or a new screenshot); the screen words a check quotes go in `saw`, inside double quotes, exactly as seen.
- **It failed both ways:** save the stop first (`waiting_on_student` exactly "Type exactly what the screen shows for step <n>.", for a fix "for fix <n>."), then ask the student, and wait: "Open <the address> in Chrome. Do this: <the check>. Then type exactly what the screen shows, every word." Record `student saw` with their words; words the renderer refuses (`shared/evidence.md`) get one more ask for the screen's own words.

## 3. Build each step

1. **Before coding:** one sentence on what done means, in what the student will see. Save `make.steps[n-1]` with `done_means`, the build step's `check` word for word, and `state: "running"`; the first step's save also sets `steps.make` `"running"`. **Step 1** is the hello screen run setup wrote: change nothing, open it, read its heading word for word into the evidence, and commit it.
2. **The change:** only this step's change, in `product/`. In a fresh session (a restart or a fix included), read `product/AGENTS.md` and `product/BRIEF.md` first; the look is `brief.look` as `--show` printed it. Before the first step that makes or changes a screen, read `references/design-guide.md` once and follow it for every screen. A new idea goes on `later` (from make, kind new idea) and the build carries on. Add a package only when the step needs it, after `npm view <name> version` (PowerShell: `npm.cmd view`) shows it exists.
3. **The check:** run it exactly as written, on the running app (section 2), and show the evidence in chat.
4. **Pass:** in one command, each part joined with `&&` and nothing piped (a pipe hides a refusal, and the commit would follow it; without Git Bash: `<plugin root>/shared/windows.md` and `references/windows-pass.md`): save `check_result: "passed"`, the evidence and the tick (`build_steps.list[n-1].done: true`) with the step still running, which rewrites `STEPS.md`; `git add -A` and `git commit -m "Step <n>: <change>"` in `product/`; then save `commit` (`git rev-parse --short HEAD`) and `state: "done"`. After that last save `git status` in `product/` is clean; the commit changes a file of the product (step 1's holds the hello screen files Setup wrote). A step an earlier step's change already did has nothing new to commit: save its own look as above, run the commit line the page script then prints for Build's files, and save it done with `"same_change_as": <that step's number>` and that step's `commit`. Then the next step.
5. **Fail:** say what failed in one line, fix, and check again. Each fix that still fails adds 1 to `failed_fixes`; the second is saved together with the stop (section 4), never alone.

**Never edit, delete, weaken or skip a check or a test**, and never write code that only makes a check pass. A check that can't pass as written is the student's call (section 4).

## 4. A step that can't pass, and fixing gaps

- **Two failed fixes on a step, or a step that can't pass its check as written or won't fit the time left:** read `references/when-a-step-stops.md` and follow it. Only the student cuts.
- **Gaps a check found** (`check.next` is fix, or a secret or package keeps Check running): read `references/fixes.md` and follow it, with the same loop as section 3. **The last fix's save also sets Make done** (section 5), in that same save.

## 5. Finish

When every step is done or cut and every fix done, one save: `steps.make` `"done"`, `waiting_on_student` `""`, a log line. With no sub-agent tool, the same save sets `steps.check` `"running"`, `check.checker` `"new chat"` and `waiting_on_student` "Open a new chat in this folder and type /build-check. That chat checks the build afresh."

Card: the one printed title (Make's), produced line from the printed Make line ("6 of 6 steps built, each checked and saved; 1 idea from Make on the later list."), for a physical product the referral line printed with that title, word for word, "Your call: nothing to decide here", "When you're ready: type /build-check" (with no sub-agent tool: "When you're ready: open a new chat in this same folder and type /build-check").

## Never

- Never start a step before the one before it passed its check and was committed, or count the builder's "done" as evidence.
- Never change what a criterion says, or cut anything without the student's say.
- Never break a rule of Build's section in `product/AGENTS.md`, run a server that keeps running from this chat (the Code tab's own preview aside), or grade the code this chat wrote.
