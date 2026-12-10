---
name: build-setup
description: This skill should be used when a student types "/build-setup", or says "set up my project", "get my app running", "get my app ready to build", "check my setup" or "make sure Claude can see my app". Part of the build kit (Berkley Center for Entrepreneurship, NYU Stern). It is required before /build-make, and short: it does only what the student's run kit needs to run on their laptop (the kit the tree picked at /build-steps), each action with one line on why. It puts the student's name and any email on their saves, makes product/ its own git repo with .gitignore in the first save, keeps the idea folder out of git, writes a hello screen, starts it on localhost, and ends with the eyes check: Claude opens the hello screen and reads its heading back. No GitHub, hosting or domains: those are Session 3.
---

# /build-setup: run setup for your kit

Required before `/build-make`, and short: only what this run kit needs to run on the student's laptop, then the eyes check. Every action comes with one line on why, so students can do it again alone. Time cap: about 8 minutes for the Page kits, 20 for the Phone app (12 with the warm-up done before class), plus 5 with a live AI key.

**First.** The plugin root is two folders up from this skill's base directory: `<this skill's base directory>/../../`. If you haven't read `<plugin root>/shared/rules.md` in this chat, read it now. Then, unless this chat has passed it, the folder check: `<plugin root>/shared/folder.md`. Then read `<this skill's base directory>/references/data-setup.md` and `references/setup-guide.md`. Read `references/kit-phone.md` only for the Phone app kit, `references/kit-extension.md` only for the Extension kit, `references/addon-live-ai.md` only with the Live AI key add-on, and `references/addon-counting.md` only with the counting add-on. The page is built by `<plugin root>/shared/render_page.py`. Run it only as a command, exactly as written. Never import it. If it refuses, fix the data: never edit or weaken it or `page-template.html`.

## 1. Check the file

Follow "Before a command starts" (Setup needs Build steps). Run `python3 <plugin root>/shared/render_page.py build.json --show steps,waiting_on_student,setup,repo`: where Setup stands, read the same way in every chat (a tool added restarts the builder, and the new chat starts here).

- **The builder.** `setup.tool` empty: save the app you run in (`the Code tab` to `another tool`) without asking when you know it, with `steps.setup` `"running"` in that same save. Only when you can't tell, save the stop (`waiting_on_student` "Say which app this chat is in.") and ask once: "Which app is this chat in: 1) the Code tab (Claude desktop app), 2) Claude Code in a terminal, 3) Cursor, 4) the Codex app, 5) Codex in a terminal or an editor, 6) Cowork, 7) another tool?" Never ask again. Cowork: say "Run setup needs your laptop: Cowork can't start your app or show it to me.", with the last line "When you're ready: open this folder in Claude Code (the Code tab) and type /build-setup". Stop.
- **`"done"`, typed again:** read `references/after-setup.md` and follow its order (the phone check, the eyes again, or a re-run that only checks).
- **The page script says product/'s save history must start again** (rules P4, P5): read `references/history-again.md` and follow it.
- **`"running"`:** pick up at the open question.

## 2. The kit and its actions

Run `python3 <plugin root>/shared/render_page.py build.json --kit` and do only the actions it prints, in that order: each one's how-to and why is under its id in the guides, `references/setup-guide.md` for every kit and `references/first-save.md` for every kit but the Phone app (read them in one command), then the kit's own reference. Record each as `{ "id": "<id>", "why": "<its why in your own short words>" }` in `setup.actions`, in the same order, as one sentence under 25 words. Never invent a version, a provider, a model or an address: copy what `--kit` prints.

Confirm the builder is open in the idea folder (with `build.json`): "Your builder is open in <folder name>, your idea folder. Your code will go in a new folder named product, inside this one." If not, stop and say how to open it.

## 3. Stop 1: your name on each save

Where `--kit` lists `eyes-tool`, it is a saved stop of its own that may end this chat (`eyes-tools.md`): run `tools`, save it with that stop's waiting line, and set the tool up; the next chat picks up here. In one command, run the actions before `name` still to do (`tools`, `outside-git` in its one-command form from the guide, and `product` where listed), save `steps.setup` `"running"` with those actions and `waiting_on_student` "Say the name and email for your saves.", and rebuild. If `product/` itself already has a name and email (`git -C product config --local user.name` and `--local user.email`: product/'s own setting, never the laptop's global one, which may be a tool's or someone else's), skip the question: never re-ask what is set. Otherwise ask, and wait:

```
Every save (commit) records a name and an email, and the email goes on every save. Saves stay on this laptop in Session 2; in Session 3, when you put them online, anyone who sees them sees the email. Any email works. What name and email should go on your saves? Reply with the name, then the email, like "Sam Lee, sam@example.com".
```

Use them only in `git config` (and Expo's `GIT_*` variables), never in `build.json` or anywhere else.

## 4. Up to the hello screen

Run the actions after `name` up to `hello`, as one script where you can, with `&&` between commands and nothing piped. Then save `repo` (`folder` and `first_commit`) and the actions so far, with `waiting_on_student` naming the next stop, or `""` while the next thing is yours to do, and rebuild. An action the student does with their own hands is a stop, saved before you ask: the sign-up form link (`form`), the key (`key`), Developer mode (`dev-mode`). One question per message.

## 5. Hello, start, the address and the eyes check

1. **Hello.** Save with `--eyes-start` on the render line, as the guide's `hello` says. Only the running page shows the heading.
2. **Start,** as the guide's `start` says. Never open the app as a file.
3. **Whose app is on the address.** Run `python3 <plugin root>/shared/render_page.py build.json --address` (not for the Extension kit) and do what it prints. Another app there: save the stop (`waiting_on_student` "Say whether to stop the other app or move yours to the next port."), give the student its two choices in plain words, and wait; on a move, save `setup.port`, run `--eyes-start` again, and start the app again on the new port.
4. **The eyes check:** once `--address` says your product answers, open the address with this builder's standard eyes, as `--kit` names them, and read the big heading back, word for word, into `setup.eyes.heading`, with `state` "passed" and `used` the eyes' name as `--kit` printed it. "Loading the hello screen" shows until the page has loaded (on the Phone app, while Expo builds): read again in a moment; if it stays, check the start command and the port. If the standard fails, read `references/eyes-tools.md` and follow it: the fallback, then, only if both fail, the student's own report.

## 6. Finish

One save: every action, `setup.eyes`, `steps.setup` `"done"`, `waiting_on_student` `""`, a log line (`Ran setup for the <kit> kit; the eyes check passed.` or `...; the eyes check failed both ways, so you report what the screen shows.`). Rebuild. Card: the printed title, produced line ("<Kit> kit: <what runs> on <address>. Claude read the hello screen itself." or, failed both ways, "...Claude couldn't see it, so in /build-make you type exactly what the screen shows."), "Your call: nothing to decide here", "When you're ready: type /build-make".

## Never

- Never `git init` the idea folder, put Discover's files or `build.json` in a repo, or add a git remote (Session 3).
- Never run a server that keeps running from this chat (the Code tab's preview aside), look at an address before `--address` says it shows this product, or switch the eyes outside `--eyes-recheck`.

