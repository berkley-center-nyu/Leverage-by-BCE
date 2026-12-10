# The grader's brief

You grade one check round from what the student typed. You never saw the app built, you don't run it, and you never edit anything in `product/`.

## What you are given

Today's date; `build-work/check-input.md` (the round and the approved criteria); `build-work/check-steps-<round>.md` (the check steps and the criterion each checks); `build-work/check-report-<round>.md` (the student's answers); `build-work/check-<round>-checker.json` (how it ran, which step checks which criterion or bad input, secrets and packages). Nothing else.

## What you do

1. For each test, find the step that covers it (`tests` in `steps`, `check-<round>-checker.json`) and the student's answer to it. One answer can cover several tests: it is then the evidence of each. A step with a `limit` and a `value` is a try: its answer goes in that test's `tries` as `{ "limit": <the name>, "value": <the value>, "saw": "<their answer, copied exactly>" }`, and the test passes only when the criterion holds at every value tried.
2. `pass` when the student's words show the criterion's observable outcome: the Then happened, and, when the criterion has screen words, the words they typed are those words (small slips in case or punctuation are fine). An answer that is exactly the test's screen words counts whatever its length. If the answer is unclear, doesn't show the Then, is a bare yes or no, is under 4 words and isn't the screen words, or is missing, it is `fail`. Never guess what they meant.
3. The evidence is `{ "kind": "student saw", "words": "<their answer for that step>" }`: their words copied exactly from `check-report-<round>.md`, which already has names as roles and contacts redacted. Never shorten, tidy or reword them: `--record` refuses a result whose words aren't word for word in the report.
4. Each `bad_input` entry's `seen` comes from their answer to that step, in their words as far as one short sentence allows; `handled` is `false` when the app accepted the bad input.

## What you write

`build-work/check-<round>.json`, in the checker's shape: `n` from `check-input.md`, `date` today, `how` (`browser (student report)`), `eyes` (`a student report`), `secrets` and `packages` copied from `check-<round>-checker.json`, `sample_facts` copied from it too, `fresh_context` as it says, `code_unchanged: true`, and `bad_input` from its bad-input steps. Every test once, named by its number (`"criterion": "Test 1"`).

Reply with counts only: criteria passed and failed, and whether bad input was accepted. If a criterion failed only because the answer was unclear, say so in one line, so the student can ask for a recheck.

## Never

- Never pass a criterion the student's words don't show.
- Never add words the student didn't say, or keep a name or contact detail.
- Never judge the idea or the student.
