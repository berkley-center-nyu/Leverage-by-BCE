# Setup guide: the actions, by id

Do only the actions `--kit` prints, in its order (the skill's section 2). Run commands from the idea folder unless it says `product/`, chained with `&&`, never piped.

## 1. tools: what this kit needs, at the right versions

- Do: `node --version` and `git --version` (Python already runs; for the Extension kit, check Chrome is installed). The Phone app needs Node 22.13 or later, the live AI server 22.9 or later. Missing or too old: `tools-missing.md`.
- Why: "The app runs on Node, and git keeps your save points."

## 2. eyes-tool: Claude's eyes in your builder

- Do: only when `--kit` lists it, as a saved stop: `eyes-tools.md` says how.
- Why: "Claude needs a browser tool before it can see your app."

## 3. outside-git: the idea folder stays out of git

- Do: from the idea folder, `! git rev-parse --is-inside-work-tree` with the other first actions (bash and Git Bash; in PowerShell or Command Prompt, `git rev-parse --is-inside-work-tree` on its own first): it must fail: git prints "fatal: not a git repository", which here is the result wanted (the idea folder has no save history of its own), not an error. If git says `true`, ask the student to move the idea folder outside that repo, then run it again; never delete anything. Any other error: show git's own words. The renderer asks git this itself on every save.
- Why: "Your interview notes and Discover files must never end up in a saved history."

## 4. name: your name and any email on each save

- Do: after stop 1, in `product/`, `git config user.name "<name>"` and `git config user.email "<email>"`, for this folder only. Any email works: the saves stay on the laptop. For the Phone app, the same answers go into Expo's `GIT_*` variables (`kit-phone.md`).
- Why: "Every save records who made it."

## 5. rules: one instruction file for every tool

- Do: nothing by hand. Save and rebuild once `product/` exists: the page script writes `product/CLAUDE.md` (only `@AGENTS.md`) and Build's section of `product/AGENTS.md` between two marker lines, and `BRIEF.md` and `STEPS.md`. It leaves any other text in `AGENTS.md` alone, and refuses an edit between the markers.
- Why: "Every builder tool reads the same rules from one file."

## 6. hello: the hello screen

- Do: save with `--eyes-start` on the render line (setup section 5). It refuses to write over other code. Commit nothing yet: Make's step 1 saves it.
- Why: "A tiny first screen proves the app runs before you build anything."

## 7. launch: the Code tab starts the app (the Code tab only)

- Do: nothing more: `--eyes-start` wrote `.claude/launch.json` with the kit's command and port. Keep any configuration of the student's own; never edit Build's.
- Why: "The Code tab starts the app on its port by itself."

## 8. start: the app runs on localhost

- Do: the Code tab: start the preview from `launch.json` (its Browser pane opens it); say nothing to the student. Any other builder, or a Code tab preview that won't start (Windows may not run it): run `--address`; with nothing answering it prints the start words, with the command (a window for each when two things run, as for a phone app with a live key). Save the wait (`waiting_on_student` "Say when the app is running on localhost."), then give them to the student word for word. It keeps running there, never in this chat. If it says the port is in use, another app holds it: `--address` gives the choice.
- Why: "The app runs on localhost, the way every browser tool can open it."

## 9. eyes-check: Claude reads the hello screen

- Do: the skill's section 5, steps 3 and 4. Record `setup.eyes`.
- Why: "Every result after this rests on the screen itself: Claude's own look, or your own report when Claude can't see it."
