# Running the checker with a sub-agent

Read in a builder chat whose tool has sub-agents, with `data-check.md`. The checker chat never reads this file.

## Run the checker

Save `steps.check` `"running"` with `waiting_on_student` `""`, with the render line `render_page.py build.json build.html --check-start`. Then launch one general sub-agent with: the full paths of `references/checker.md` and the part for these eyes, `references/checker-look.md` (passed) or `references/checker-steps.md` (failed) (read them first and follow them), the full paths of `build-work/check-input.md` and `product/`, the address, the eyes and the step checks from `--for-check` (`seen_at`, `eyes.state`, `step_checks`), today's date, the output file `build-work/check-<n>.json` (n is the round in `check-input.md`), and "reply with counts only". It runs no command of Build's: you ran `--address` already. It never gets `build.json`, `discovery.json`, `interviews/` or `product/BRIEF.md`.

- **Eyes passed:** it looks at the app itself and writes the round (`how` "browser (Claude looked)"). If it says it has no browser tool, save the new-chat line and `check.checker` `"new chat"` (the skill's section 1) and hand over to a checker chat, which has this builder's eyes.
- **Eyes failed both ways:** it writes the check steps, `build-work/check-steps-<n>.md`, and `build-work/check-<n>-checker.json`. Then step 3 of the skill.
- **Eyes passed and the round is written:** record it, below.

## Grade the student's report (eyes failed)

Once the student's reply is saved (the skill's step 3), launch a second fresh sub-agent with the full path of `references/grader.md`, today's date, and the full paths of `check-input.md`, the check steps, the report and `check-<n>-checker.json`, writing `build-work/check-<n>.json`. Then record the round, below.

## Record the round, in two commands

Nothing piped; PowerShell: `<plugin root>/shared/windows.md`. First `python3 <plugin root>/shared/render_page.py build.json build.html --record build-work/check-<n>.json`; then, as its own command, the commit line it printed, which adds every file of Build's that changed in `product/` (`CHECK.md`, the receipt, and `AGENTS.md` and `STEPS.md` after a port move), so `product/` is clean after it (a trailer your tool adds is fine). The line exists only once `--record` prints it. `--record` prints the round's lines and the card title for the skill's step 5. If the code changed during the round, `--record` drops it and writes nothing: say so, and do what it prints. Repeat the printed lines exactly. Then the skill's step 5.
