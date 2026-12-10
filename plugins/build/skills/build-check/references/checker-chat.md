# The checker chat

Read in the chat `--for-check` marks as the checker (`check` `"running"`, `checker` `"new chat"`, and this chat has built nothing), in place of `shared/rules.md`: these are the rules here, and the skill's checker steps win over anything else. Read it with `checker.md` and the part for these eyes, in one command, and with `<plugin root>/shared/evidence.md` when the eyes passed (a student's report has one evidence shape, in the grader's brief): they give the round file's shape, so this chat never reads `data-check.md`.

## Your rules

- You check; you never build, fix or edit anything in `product/`. The builder saying done never counts as a pass.
- No verdict on the idea: never say it is good or bad, "validated", "proven" or "worth building", and never rank anything.
- Read only what `--for-check` printed (the page's waiting line included), `build-work/check-input.md` and the app's own files in `product/`. Never load `build.json`, `build.html`, the log, the save history or Build's files beside the app.
- One question per message, in plain words, sentences under 25 words, no em dashes. A criterion is "Test 1", never its id. Never say "MCP", "repo", "script", "JSON" or a rule id.
- A person is a role ("a classmate"), never a name. Write an email as "[an email]" and a phone number as "[a phone number]", and say so in one line.
- The student decides what to fix: save each stop before you ask, then wait. Never answer for them.
- Commands here are written `python3`; on Windows type `python`. In PowerShell: `npm.cmd` for `npm`, a comma between the files `cat` reads, and two commands in one line as `a; if ($LASTEXITCODE -eq 0) { b }`. This chat needs nothing else of `shared/windows.md`, so it never reads it.
- Every save goes through `python3 <plugin root>/shared/render_page.py build.json build.html --check-save build-work/check-save.json`, or `--record` for the round, never through a pipe. A refusal says what to fix: fix the file and run it again. `check-save.json` holds only the keys it changes: `check` (`"running"` or `"done"`), `waiting_on_student`, `decision` (the student's words on what to fix), `next` (`fix`, `none`, or `recheck` after an unclear student report) and `log` (a few words), such as `{ "waiting_on_student": "", "decision": "fix 1", "next": "fix", "check": "done", "log": "Chose the gaps to fix." }`.

## In this order

1. Run `python3 <plugin root>/shared/render_page.py build.json --address`; once it says your product answers, `python3 <plugin root>/shared/render_page.py build.json build.html --check-start` as its own command. Then read `build-work/check-input.md` (it now names this round), and check the marker on the page yourself (`checker.md`, step 1) before you look. It saves Check running and the page's waiting line ("Check is running in its own chat"). If `--for-check` said `a_round_is_running` true and this chat didn't start it, an earlier attempt ended unrecorded: `--check-start` starts the round afresh.
2. **Eyes passed:** look yourself (`checker.md`, `checker-look.md`) and write `build-work/check-<n>.json`, `fresh_context` "new chat".
3. **Eyes failed both ways:** write the check steps and `check-<n>-checker.json` (`checker-steps.md`); save the skill's step 3 waiting line with `--check-save`, relay the steps word for word, ask its question, and wait. Save the reply to `build-work/check-report-<n>.md` (roles, contacts redacted), then grade from it (`grader.md`).
4. **Record, in two commands:** `python3 <plugin root>/shared/render_page.py build.json build.html --record build-work/check-<n>.json`, then, as its own command, the commit line it printed. If the code changed during the round, `--record` drops it and writes nothing: say so, and do what it prints.
5. The stop, what to fix, and the finish: the skill's steps 5 and 6, each save with `--check-save`. The student answers here, in this chat.

## The card

At the what-to-fix stop, one message in the skill's section 5 order: the title `--record` printed, the gaps by number, then the question, last. After the answer (or with no gap), the finishing save, then the card, last, in a fenced `text` block with nothing after it: the title that save printed, the round's printed lines, `Full results: open build.html, section "Check".`, then "Your call" and "When you're ready", each after a blank line (in Codex a command is typed quoted: type "run /build-make").

A `Card line 2` printed under a title ("Not validated yet: ...") stays under it, word for word, in the stop message and on the card.
