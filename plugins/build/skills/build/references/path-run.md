# The whole-path run

The student chose to run every step in order, stopped only when they decide something (`mode: "path"`).

## Order

| Step | Skill file | Runs when |
|---|---|---|
| Solution | `<plugin root>/skills/build-solution/SKILL.md` | always |
| MVBP | `<plugin root>/skills/build-mvbp/SKILL.md` | always |
| Brief | `<plugin root>/skills/build-brief/SKILL.md` | always |
| Build steps | `<plugin root>/skills/build-steps/SKILL.md` | unless the pick needs large data or model training |
| Setup | `<plugin root>/skills/build-setup/SKILL.md` | unless large data or model training (required: the run kit's setup) |
| Make | `<plugin root>/skills/build-make/SKILL.md` | unless large data or model training |
| Check | `<plugin root>/skills/build-check/SKILL.md` | unless large data or model training |

## How to run a step

1. Find the first step above that isn't `"done"` (the last save's output says).
2. Read that step's `SKILL.md` and follow it exactly, as if the student had typed its command. Don't read `shared/rules.md` again, or a shared file this chat has read. A step's `--show` prints parts this chat saved itself: skip it while this chat holds those saves (still run `--counts`, `--kit` and `--for-check`, which print what it didn't write); in a new chat, run it.
3. Every stop happens as in the single command: save first, one question per message, wait. Never answer for the student, pick a default or skip a stop to save time.
4. A step with a stop ends with its full card, last line `Next: <next step name>, starting now.` The next step starts in a new message. A step without a stop gets one progress line ("Starting the brief."), no card.

## Check, and where Make runs

Setup, Make and Check need a builder on the laptop: the Claude desktop app's Code tab (recommended), Claude Code, Cursor or Codex. In Cowork the run pauses after Build steps with the Build steps card, last line "When you're ready: open this folder in Claude Code (the Code tab) and type /build-setup. If the Code tab doesn't know /build-setup, add the Build plugin there too.": never ask Setup's questions in Cowork. With no sub-agent tool, Make ends by saving Check as running with the new-chat line, and the run pauses on the Make card; in the new chat `/build-check` runs as the checker and the run ends with its card.

A pick that needs large data or model training ends after Brief with its special last line. Otherwise the run ends after Check, with its card.

## Never

- Never ask two questions in one message, or carry on past a stop because the answer "seems obvious".
- Never run Check in the chat that built the code when there is no sub-agent tool.
