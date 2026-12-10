# The Phone app kit: its own actions, the web preview and the phone check

Read only for the Phone app kit. Its actions replace `product`, `gitignore` and `first-save` (`first-save.md`, never read for this kit). Copy every command from `--kit`, which holds the pinned `create-expo` and SDK (never the `create-expo-app` wrapper): never type a version.

**What `create-expo` does:** `git init` and its own "Initial commit"; a `.gitignore` that covers only `.env*.local`; an `AGENTS.md` and `.claude/settings.json`; screens in `src/app/`. Leave Expo's files as it wrote them, apart from the changes below.

## 1. expo-app: the Expo app, with your name on its first save

- Do: stop 1 first, since Expo makes its own first save. Then, from the idea folder, `--kit`'s "Makes the app" line for this shell, with the student's answers in place of `<name>` and `<email>`. Then `git config user.name` and `git config user.email` in `product/` with the same answers.
- Why: "Expo makes the app in its own folder, and your name goes on its first save."

## 2. expo-gitignore: .env files covered, as the second save

- Do: add the lines `.env*` and `**/build-eyes.tsx` (Build's own screen for checking the eyes again, never part of the product) to the end of Expo's `.gitignore`. Then look at `git -C product log --oneline`:
  - **Expo made a commit:** that commit is the first save. Save and rebuild once (the `rules` action), then commit the `.env*` line and Build's files (its receipt included) as the very next commit, before any other change: `git -C product add -A && git -C product commit -m "Cover .env files and add the build rules"`.
  - **Expo made no commit** (no `.git`, or nothing in the log): `git -C product init` if there is no `.git`, save and rebuild once, then `git -C product add -A && git -C product commit -m "First save: rules and .gitignore"`.
- Record `repo` as `{ "folder": "product", "first_commit": "<the output of git -C product rev-list --max-parents=0 HEAD>" }` (the first 7 characters are enough).
- Why: "Expo's own file misses .env, so we add it before any key could exist."

## 3. npm-install: the app's packages

- Do: `--kit`'s "Installs its packages" line, from the idea folder (PowerShell: its `npm.cmd` form). It can take minutes on class Wi-Fi; if it fails, run it again once, then tell the course team.
- Why: "The app's parts download once, so the web preview can start."

## 4. hello and start

`--eyes-start` writes `src/app/index.tsx` and the app's root page, `src/app/+html.tsx`, which carries the product marker: keep it through every step.

The optional phone check, after `/build-check` passes, is in `phone-check.md`.
