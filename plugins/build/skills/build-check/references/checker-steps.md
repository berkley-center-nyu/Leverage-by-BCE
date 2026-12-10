# The checker's brief: when the eyes failed both ways

Read with `checker.md`, when `eyes.state` is "failed": the student reports what the screen shows, and a grader grades it.

## The check steps

Write numbered check steps for the student, `how` `browser (student report)`, `eyes` `a student report`. One step per screen state, not per criterion: get the app to one state, then ask only for the line its criteria name, "type the line that says ...", exactly as the screen shows it, never the whole screen (a short line, "Save this plan", is a whole answer); that one answer covers every criterion the state shows. A state whose tests name no screen words asks for the first five words the screen shows there. One line per step, plain words, no code. Each step names the tests it covers; every test has a step, and each value `check-input.md` lists to try gets a step of its own ("type 7 in the tickets box, then type the line that shows"): the round is refused without a try for each. Test data is `test@example.com`.

## What you write

`build-work/check-steps-<round>.md` (the numbered steps and the criterion each checks) and `build-work/check-<round>-checker.json`, which the grader completes:

```json
{ "n": 1, "fresh_context": "subagent", "how": "browser (student report)",
  "steps": [ { "step": 1, "tests": ["Test 1", "Test 2"] }, { "step": 2, "test": "Test 2", "limit": "tickets in one order", "value": 7 },
             { "step": 3, "bad_input": "empty" }, { "step": 4, "bad_input": "bad", "tried": "an email with no @" } ],
  "secrets": { "checked": true, "found": [] }, "packages": { "checked": true, "missing": [], "not_allowed": [] },
  "sample_facts": { "checked": true, "unlabelled": [] } }
```

`fresh_context` is `subagent`, or `new chat` in a checker chat. For sample facts in a student-reported round, look at the app's code and sample data in `product/` yourself.
