---
name: build-check
description: This skill should be used when a student types "/build-check", or says "check my build", "does it meet the brief", "test my app", "verify what I built" or "check it again". Part of the build kit (Berkley Center for Entrepreneurship, NYU Stern). It runs a check in a fresh context that sees only the approved criteria, the build steps and the app: a sub-agent where the tool has one, otherwise a new chat in the same folder. It looks at the running app with the same eyes run setup proved (the student reports what the screen shows only if those eyes failed), tries empty and bad input, looks for secrets and packages that don't exist, and gives pass or fail for every acceptance criterion with evidence. It never edits code: the student decides what to fix, /build-make fixes it, and /build-check runs again.
---

# /build-check: a fresh check against the approved criteria

The one who builds never grades. The check runs where nobody saw the building, against the approved criteria in `build-work/check-input.md`, which the page script writes from the lock for each round, with the eyes run setup proved. Time cap: about 8 minutes (11 when the student reports the screen).

**First.** The plugin root is two folders up from this skill's base directory: `<this skill's base directory>/../../`. Unless this chat has passed it, the folder check in `<plugin root>/shared/folder.md` first. Then run `--for-check` (section 1) before anything else. The checker chat reads `references/checker-chat.md` in place of the shared rules, and never `shared/rules.md`. In any other chat: If you haven't read `<plugin root>/shared/rules.md` in this chat, read it now. Then read `<this skill's base directory>/references/data-check.md`, and, where this tool has sub-agents, `references/sub-agents.md` in the same command. The checker's brief is `references/checker.md`, with `references/checker-look.md` when the eyes passed or `references/checker-steps.md` when they failed, and the grader's is `references/grader.md`: hand them to sub-agents, and read them yourself only in the checker chat. The page is built by `<plugin root>/shared/render_page.py`. Run it only as a command, exactly as written. Never import it. If it refuses, fix the data: never edit or weaken it or `page-template.html`.

## 1. Which chat this is

Run `python3 <plugin root>/shared/render_page.py build.json --for-check`: the only fields /build-check may read (Check's own state, whether a round can start, the run kit, how it runs and where it is seen, the eyes and whether they passed, and each step's check with no tick), never the builder's status. Never read the rest of `build.json`, the log, `product/STEPS.md` or the builder's evidence.

- **The checker chat:** `--for-check` prints `check` `"running"` and `checker` `"new chat"`, and this chat has built nothing. Read `references/checker-chat.md`, `references/checker.md` and the part for these eyes in one command (with `<plugin root>/shared/evidence.md` when the eyes passed), and follow step 4. The field, not the waiting line, marks it: the checker's own stops change `waiting_on_student`, never `checker`.
- **This chat wrote code for this build** (it ran /build-make or changed `product/`) and the tool has no sub-agents: it never grades, whatever the file says. Read `references/hand-over.md` and follow it.
- In Cowork: /build-check needs the laptop. Say so and stop.
- Otherwise follow "Before a command starts" (Check needs Make). Large data or model training: Build stopped at the design. Then: Check running with an open question (the check steps, what to fix, a recheck): pick up there. `a_round_can_start` true: a new round. Done with nothing new: one line and the card from step 6.

**The app must be running, and be this product,** at `seen_at` (the Code tab starts it from `launch.json`; elsewhere the student's terminal, as in Setup). Run `python3 <plugin root>/shared/render_page.py build.json --address` first, before any sub-agent: only "Your product answers" lets a round start (`--check-start` asks again). Nothing answering: in the Code tab, start it from `launch.json` yourself and run `--address` again, saving nothing; elsewhere save the wait first, in one save that also sets Check running (`steps.check` `"running"`, `waiting_on_student` "Say when the app is running on localhost."; the checker chat uses `--check-save`), give the start words `--address` printed, word for word, and wait. Another app on the address: say what `--address` printed, in plain words, save the wait the same way, and wait.

## A. With sub-agents

**2. Run the checker, grade and record** as `references/sub-agents.md` says: it saves Check running with `--check-start`, launches the checker sub-agent, the grader when the student reports, and records the round in two commands. Then step 5.

**3. Stop: the student follows the check steps** (eyes failed both ways only). Save `waiting_on_student` "Follow the check steps and type the line each one asks for." and rebuild. Relay the steps word for word, then ask, and wait:

```
Follow these steps and type the line each one asks for, exactly as the screen shows it. Number your answers to match.
```

Save their reply to `build-work/check-report-<n>.md` as they wrote it, except: a person is a role, an email becomes "[an email]" and a phone number "[a phone number]" (say so in one line). `--record` needs all three files (`check-steps-<n>.md`, `check-<n>-checker.json`, `check-report-<n>.md`), and each result's words word for word in the report. Then the grading: with sub-agents, as `references/sub-agents.md` says; in the checker chat, as step 4 says.

## 4. The checker chat (no sub-agents)

This chat is the fresh checker, and `references/checker-chat.md` holds its rules and its order. It never loads `build.json`: it writes the round through `--record`, and its other saves (`check`, `waiting_on_student`, `decision`, `next` and a log line) through `--check-save build-work/check-save.json`. Then step 5.

## 5. Stop: what to fix

Only when the round found a gap: a failed criterion, a limit with no box to type into, bad input the app accepted, a sample fact without its label, a secret, a missing package or a library not allowed. Never fix anything. One message, in this order: the title `--record` printed, the gaps by number, then the question, last. The gaps go tests first (each failed criterion in its own "When ..., then ..." words, with what was seen), then under "The check also noticed" bad input the app accepted and sample facts without a label (even when every test passed; two different things tried are two gaps, each with its own number), then any secret (the file and kind, never the value, and whether it is in the files or only in an earlier save), missing package and library not allowed.

- A limit with no box to type into is a gap in the brief, never a fix: only `--redo criteria` changes it, after the student's yes, in the chat that built the app (/build-brief).
- A secret, a missing package or a library not allowed always goes back to /build-make: save `check.next` `"fix"`, Check `"running"`, `waiting_on_student` "Type /build-make to fix the secret or the package, then type /build-check again." Say so in one line.
- Otherwise save `waiting_on_student` "Say which gaps /build-make should fix, in the chat that ran the check." and rebuild (`--for-check` then says no round can start until the answer). The checker chat makes these saves with `--check-save`. Ask, and wait:

```
Which of these gaps do you want /build-make to fix? Reply here, in this chat, with the numbers, "all", or "none for now".
```

  After a student-reported round only, add to that same question: "If a step failed only because your answer was unclear, reply "recheck" to check every criterion again with no fix." Never offer a recheck after Claude looked itself.

Record their words in `check.decision`, and `check.next`: `fix`, `none`, or `recheck`. A recheck keeps Check `"running"` with the check-steps question open again, and runs a new round (steps 2 and 3, or step 4) with no fix and no commit. A reply that asks for a recheck and for fixes ("recheck 2, fix 1") is `fix`: the fixes go to /build-make and the next round checks everything again anyway.

## 6. Finish

After the answer (or with no gap, straight after the round), one save (the checker chat: `--check-save`): `steps.check` `"done"` and `waiting_on_student` `""` (unless a secret, a package or a recheck keeps it running), a log line. Rebuild. Card: the title printed by this finishing save (never one `--record` printed before it) and any `Card line 2` under it, the printed round lines, and for a physical product the referral line printed with that title, word for word. Then:

- **Gaps to fix:** "Your call: nothing to decide here", "When you're ready: type /build-make".
- **Nothing to fix** (all passed, or "none for now"): "Your call": for the Phone app kit only, "optional: type /build-setup for the phone check, to see it on your phone"; otherwise "nothing to decide here". The card's last line, in place of "When you're ready", is "Bring your page (build.html) and your product folder to Session 3."

## Never

- Never edit code, tests or checks, or fix a gap. Gaps go back to `/build-make`.
- Never count the builder's "done", or anything in `make`, as a pass.
- Never grade in a chat that wrote code for this build.
- Never grade against `product/BRIEF.md`: the criteria come from `check-input.md`.
- Never open the app as a file, or ask the student to report the screen while the eyes check passed.
- Never skip a criterion, or report anything but gaps against the criteria, bad input, secrets and packages.
