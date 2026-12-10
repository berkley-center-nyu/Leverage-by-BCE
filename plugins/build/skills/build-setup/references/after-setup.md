# After Setup: Setup typed again

Read only when Setup is typed again after it was done. Starting product/'s save history again is in `history-again.md`.

## Setup typed again after it was done

In this order:
1. **The phone check:** the Phone app kit, Check done with nothing left to fix, and `setup.phone` empty. Read `phone-check.md` and do only that: record `setup.phone`, a log line, rebuild, card. Setup stays done.
2. **The eyes again:** the student moved to another builder, or the eyes stopped working or work again. Read `eyes-again.md`.
3. **Otherwise a re-run only checks.** Save `steps.setup` `"running"` with `waiting_on_student` "Say whether everything Setup did still looks right." and rebuild with `--all`. Check each action is still in place (below), change nothing that is, say what you found in at most four lines, ask, and on "yes" save it `"done"` again with a log line.

## A re-run: what to check

Check without changing what is in place: `git -C product log --oneline -1`, `git -C product config --local user.name` (product/'s own name, never the laptop's), `git -C product check-ignore .env`, `git -C product remote` (none), that the app still starts and `--address` finds it, and for the Code tab that `.claude/launch.json` still runs it. Fix only what is missing, with the action above, and say which. A new builder, or eyes that stopped working, is `eyes-again.md`, never a re-run.
