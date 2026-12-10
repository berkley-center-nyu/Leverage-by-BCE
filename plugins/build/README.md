# build

A Claude plugin for Session 2 of the Berkley Center for Entrepreneurship (NYU Stern) workshop series "AI Build Lab for Founders", part of the Leverage by BCE toolkit.

It takes you from what you found in Discover, or from 5 short questions if you skip Discover, to one working feature you can show people. This is the beginner track of Session 2 (the virtual basic track: Discover, then Build). AI drafts and assesses. You make every call. It never tells you whether your idea is good: the people who use what you build will do that.

Version 0.5.0.

Designed and built by Nayan Kanaparthi, AI Graduate Assistant at the Berkley Center for Entrepreneurship, NYU Stern.

## What you need

- Your idea folder (below): the one from Discover, with `discovery.json`, or a new empty folder and 5 minutes for 5 short questions.
- Claude Pro or higher. `/build` to `/build-steps` run anywhere, Cowork included.
- For `/build-setup`, `/build-make` and `/build-check`: a builder on your laptop. The Claude desktop app's Code tab is recommended: its Browser pane lets Claude see your app with nothing to install. Claude Code in a terminal, Cursor and Codex work too. Cowork can't start your app or show it to Claude.

## Before class (pre-work, sent by the Berkley Center)

1. Install Node 24 LTS (nodejs.org), git and Python 3 (your page is built by a small Python script). Mac: `xcode-select --install` gives git and Python (8 minutes or more). Windows: Git for Windows, and Python from python.org with "Add python.exe to PATH" ticked on the first screen of the installer.
2. Install the Claude desktop app and sign in (Pro or higher for the Code tab).
3. Install Chrome.
4. The warm-up, so class Wi-Fi isn't swamped. In a terminal (Windows: Command Prompt), in any folder outside your idea folder (your home folder is fine), type the first line: it downloads the browser tool the plugin starts with Claude Code, once. For a phone app, the second line too: it downloads Expo's packages (about 600 MB) once.

<!-- The warm-up lines: tools/gen_docs.py writes this part from render_page.py (WARMUP_EYES, WARMUP_RUN). -->

   `npx --yes @playwright/mcp@0.0.79 --help`

   `npx --yes create-expo@5.0.4 expo-warm-up --template default@sdk-57 --no-install && npm --prefix expo-warm-up install --prefer-offline`

<!-- End of the warm-up lines. -->

   Then you can delete the `expo-warm-up` folder it made: the packages stay in npm's own cache.

`/build` checks for Python first and gives the plain fix if it's missing; `/build-setup` checks the rest. On Windows, type commands in Command Prompt, not PowerShell.

## Your idea folder: where Build saves

Build keeps everything for one idea in one folder on your laptop: your page (`build.html`), your first look (`first-look.html`) and your product.

- **You did Discover:** use the folder that holds your Discover page (`discovery.html`). Build finds it there and starts from it. If your Discover files are somewhere else, open that folder instead, or copy `discovery.json`, `discovery.html` and the `interviews` folder into this one.
- **You didn't:** make one new folder for this idea, for example "my-idea" in Documents. Mac: open Finder, go to Documents, then choose File, then New Folder. Windows: open File Explorer, go to Documents, right-click, then choose New, then Folder.

Then open that folder in your builder: in Cowork, click + under the chat box, then Add folder; in the Code tab, click Select folder when you start the session; in Claude Code in a terminal, cd into the folder, then run claude. Every command checks the folder first and stops, saving nothing, when no folder is open, when it isn't yours (your whole home folder, a system folder, the plugin's own folder) or when it sits inside a git repository. In Cowork it asks once whether this is the folder for this idea.

## How /build starts

1. **The folder check**, as above.
2. **What are you building?** An app, a website or landing page, an agent (an AI assistant that does a job for someone), or a physical product. Your answer picks the run kit later: an app keeps the usual tree, a website gets the Page kit, an agent the Page kit with the AI part, a physical product a page with a 3D model you can turn and a labelled drawing.
3. **Discover.** With your Discover page in the folder, Build says "I found your Discover page" and starts from it. Without it, Build asks whether you did Discover for this idea. Yes: it shows how to bring your Discover files here, or open that folder instead. No: do Discover first (recommended: type `/discover`), or skip it and answer 5 short questions, one at a time, each with an example: the problem, your solution, who it's for, your company name ("suggest one" gets 3 ideas), and the look ("pick for me" asks three words for the feel and shows two looks).
4. **A first look**, before Solution: `first-look.html`, and on your page, with your name as a wordmark in your look and a quick sketch for your kind (a landing page, a home screen, one sample exchange, or a 3D mockup you can turn in the browser). With a Discover page, Build asks only the name and the look for it.

When you skip Discover, the top of your page and every card say: "Not validated yet: this is built from your answers only. Run /discover to test it with real evidence and get a better result."

## Install

**Claude desktop app (Code tab) or Claude Code:** start Claude Code in your idea folder with `claude --plugin-dir <path to the unzipped build folder>`, or add `build-0.5.0.plugin` through the app's plugin settings. The plugin brings its own browser tool for Claude Code in a terminal, so nothing else to install. If your instructor set up a plugin marketplace for the course, install it in one step instead, with the plugin and marketplace names your instructor gives you.

**Cowork:** add the `build-0.5.0.plugin` file through the app's plugin settings (Customize, then Plugins, then upload a plugin file). Where the upload asks for a .zip, use `build-0.5.0.zip`: the same file under another name. Upload it as it is, never unzipped and zipped again. Open your idea folder in a Cowork task (+ under the chat box, then Add folder). Menu names can differ between app versions.

**Codex, Cursor, Gemini CLI (or Antigravity CLI), GitHub Copilot:** put `build-0.5.0-other-tools.zip` in your idea folder and, from a terminal in that folder, run `unzip -o build-0.5.0-other-tools.zip -d .` (on Windows, in Command Prompt: `tar -xf build-0.5.0-other-tools.zip`). It adds `AGENTS.build.md`, a `.agents/` folder with the same commands, and a `.cursorignore` that keeps your interviews, Discover's files, `build.json` and your page out of Cursor's index. `.agents` starts with a dot, so it is a hidden folder: on a Mac, press Cmd+Shift+. in Finder to see it. Double-clicking the zip in Finder (or "Extract All" on Windows) makes a new subfolder, `build-0.5.0-other-tools`, instead: move `AGENTS.build.md` and `.agents` out of it into your idea folder, then delete the empty subfolder. It never replaces a file called `AGENTS.md`. Then point your tool at it:

1. If the idea folder has no `AGENTS.md`, create one that holds this one line: `Read AGENTS.build.md and follow it for the Build commands.`
2. If it already has one (Discover's kit, or your own), add that same line at its end. Keep everything else in it.

Open the folder in your tool and type the command. In Codex, type `run /build` (a slash on its own starts Codex's own commands). Gemini CLI reads `AGENTS.md` only if you add it to `context.fileName`; test there before class. Web chat with no terminal (ChatGPT, Gemini on the web) can't build code: not in this version.

Type `/build` to start.

## The commands

| Command | What it does | Where it stops for you | About |
|---|---|---|---|
| `/build` | Checks your folder, asks what you're building, reads your Discover page (never changes it) or asks 5 short questions, and makes a first look. Sets up your page, tells you where you are, runs the whole path if you want. | What you're building; the name and the look (or the 5 questions); step by step or the whole path. | 2 min, plus the questions |
| `/build-solution` | Scores the pains from your evidence (AI's guess, to check), then generates widely and shows exactly 3 options side by side, each citing its evidence. | Change scores, pick the problem, pick an option and say why. | 10 min |
| `/build-mvbp` | 2 or 3 candidates: the one key feature in the smallest end-to-end flow, each saying what it is (a page, a phone app, an extension, or a page with a 3D model) and citing evidence. How an AI part is done: sample answers or by hand (no key), or live with the free service the tool names for that use. Aulet's three conditions, met or not yet. | Pick one and say why; the AI mode; the ask and the success mark (then it locks); who sees it. | 8 min |
| `/build-brief` | A one-page brief: user, job, one core flow, out of scope, 3 to 7 criteria (when ..., then ...), the success mark, one end-to-end check. A criterion with a real limit says so (a number someone types, a time limit, a fixed count), and the check tries one below, at and one above a typed limit. Saved as `product/BRIEF.md`. | Each open question, how it should look (colours, a feel, a site you like, or "pick for me"; never locked), then your approval. | 8 min |
| `/build-steps` | The run kit for your kind of app, picked by a tree (below), and 8 or fewer build steps, each one change with a check under 2 minutes. Step 1 is always the hello screen. Saved as `product/STEPS.md`. | Your approval. | 4 min |
| `/build-setup` | Required, and short: only what your kit needs to run on your laptop, each with one line on why. Your name and any email on each save, `product/` with its own save history (git) and `.gitignore` in the first save, a hello screen on localhost, then the eyes check: Claude opens it and reads its heading back. No GitHub: that's Session 3. | Your name and email for saves; any step you do by hand (a sign-up form, a key, starting the app). | 8 min (20 for a phone app, 12 with the warm-up done; 5 more with a live key) |
| `/build-make` | Builds one step at a time; Claude looks at the running app for each check and saves (commits) each step. Never edits a check. Stops after two failed fixes. | Anything cut to the later list. | 40 to 45 min |
| `/build-check` | A fresh check that sees only the approved criteria, the steps and the app, with the same eyes: pass or fail per criterion, with evidence. Never edits code. Saved as `product/CHECK.md`. | What to fix. | 8 min |

Every command ends with a short card: what it produced, your call, and the next command. Going live (GitHub, hosting, a domain, payments, sharing) is Session 3, Launch, on 2026-12-02.

## The tree: your run kit

The page script picks it from what you already decided, never Claude: what you're building (the first question at `/build`: a website or an agent makes your MVBP a page, an agent's with its AI part, and a physical product a page + 3D model, whatever option you pick; an app follows the option), what your MVBP is (its own form: a phone-app idea whose MVBP is a sign-up page gets the Page kit), the MVBP's AI mode, and whether your success mark is dated on or before Launch.

| Kit | For | Runs with | Seen at |
|---|---|---|---|
| Page | an MVBP that is a page | `npx serve` on port 3000, this laptop only (if another app holds the port, the next free one) | localhost:3000 |
| Page + 3D model | a physical product | as Page, plus a labelled drawing and a simple 3D model (three.js from one pinned link) | localhost:3000 |
| Phone app | an MVBP that is a phone app | Expo's web preview, at the pinned SDK | localhost:8081 |
| Extension | a Chrome extension | Load unpacked in Chrome, Developer mode on | inside Chrome |

Add-ons: **Live AI key**, only when you pick a live model at `/build-mvbp`, never in an extension, and only for students 18 or over (a tiny local server is the only part that talks to the model; the key stays in `product/.env`); **Counting before Launch**, only when your mark is dated on or before 2026-12-02 and counts something a form records: an email given, a booking or a pre-order (sign-ups go through a free Tally or Google Forms form other people can reach).

Live AI, by what the AI has to do (one table in the page script, checked 2026-11-09, checked again before class): writing or summarizing, reading a photo or a document, and speech to text use Groq's free tier; search over your own text and making images use Cloudflare Workers AI's free tier. Anything else stays sample answers or by hand.

## Claude's eyes

`/build-setup` sets up one browser tool for your builder and proves it: the Code tab's Browser pane, the Playwright browser tool for Claude Code in a terminal (it comes inside the plugin), Cursor's own browser, the Codex app's own browser, and the Chrome DevTools browser tool for an extension. Each has a fallback. Before Claude looks, the page script checks that the address shows your app and not another one. After the eyes check passes, every result in `/build-make` and `/build-check` is Claude's own look. Only if both ways fail do you type what the screen shows: exactly its words, never a bare yes or no. No tool can see a phone, so the optional phone check is always yours to report.

## Your folder

```
discovery.json, discovery.html, interviews/   from Discover, read only
build.json        your saved work
build-lock.json   the locked success mark, ask and picks, the approved brief and steps, and the page's receipt
build.html        your page, rebuilt after every step
first-look.html   your first look: your name as a wordmark and a quick sketch for what you're building
build-work/       working files: the eyes note, the address note, the check input, check rounds and receipts, screenshots
.claude/launch.json   for the Code tab: how to start your app
product/          your code, with its own save history (git): AGENTS.md, CLAUDE.md, BRIEF.md, STEPS.md, CHECK.md, .gitignore,
                  and .build-receipt.json (Build's receipt, kept in every save)
```

Interview notes and `discovery.json` never go into `product/` or any save history; the page script checks every save with git itself. Your own rules for the builder go in `product/AGENTS.md` (outside Build's section) or the idea folder's `AGENTS.md`; a `CLAUDE.md` in either holds only `@AGENTS.md`. Bring `build.html` and your product folder to Session 3.

## For teachers: about how long it takes

An estimate, not a measurement: the timed run per kit comes next. It is worked out from each command's honest path, call by call (`tools/tool-calls.md` in the source, which `tests/check_package.py` counts), at about 25 seconds a tool call, about a minute for the student at each stop, and about 2 minutes of the builder writing code per build step.

| Command | Tool calls | Stops | Estimate | Cap |
|---|---|---|---|---|
| `/build`, from Discover (the folder check, the name, the look, the first look) | 4 | 3 | 4 to 5 min | 5 min |
| `/build`, skipping Discover (the 5 questions and the first look) | 7 | 6 | 6 to 8 min | 8 min |
| `/build-solution` | 6 | 2 | 6 to 8 min | 10 min |
| `/build-mvbp` | 7 (8 with an AI part) | 3 (4) | 6 to 8 min | 8 min |
| `/build-brief`, one open question | 6 | 3 | 4 to 6 min | 8 min |
| `/build-steps` | 4 | 1 | 3 to 4 min | 4 min |
| `/build-setup`, Page kit | 11 | 1 to 2 | 6 to 8 min | 8 min |
| `/build-setup`, Phone app kit | 14 | 2 | 12 to 20 min, more on slow Wi-Fi (12 with the warm-up done) | 20 min |
| `/build-setup`, live AI key on top | 3 more | 1 more | about 5 min more, plus the sign-up | 5 min more |
| `/build-make`, 6 steps | 34 | 0 (one per step if the eyes failed) | 25 to 32 min | 40 to 45 min |
| `/build-check`, with a sub-agent | 5, plus the checker's own | 0 to 1 | 5 to 7 min | 8 min |
| `/build-check`, the student reports the screen (both eyes failed) | 9, plus the checker's and the grader's own | 1 to 2 | 9 to 11 min, one report per screen state | 11 min |
| One fix with `/build-make`, then `/build-check` again | about 11 | 1 | 6 to 9 min | |
| **The whole web path, one fix loop** | | | **about 64 to 85 min** | **110 min** |

The first command in a new chat reads the shared rules once (one more call). What Claude reads, counted honestly by `tests/check_package.py` on every run (instructions read once each, plus what the page script prints and each `--show` of `build.json` at its real size on the sample build): the whole web path in one chat is about 126 KB of instructions (limit 150 KB) plus about 28 KB of the student's own data read back (limit 36 KB), about 154 KB in all (about 39K tokens) when a sub-agent checks, and about 137 KB when the check runs in its own new chat, which then reads about 30 KB of its own (limit 40 KB). The phone path is about 127 KB of instructions and 29 KB of data. The heaviest path a student can take, with every branch, reads about 150 KB of instructions and 36 KB of data. The folder check and the shared rules are read once per chat. Each command reads only the parts of `build.json` it needs (`--show`, `--kit`, `--for-check`), never the whole file.

## For instructors

- `shared/rules.md` holds the rules every command follows, the stop pattern, the end card and the checker precedence; a chat reads it once. Each skill reads its own short `references/data-<step>.md`, generated by `tools/gen_docs.py` in the source repo. Setup's kit detail is in references read only on that kit's path (`kit-phone.md`, `kit-extension.md`, `addon-live-ai.md`). `shared/data.md` is the complete reference for maintainers and reviewers; no skill reads it.
- `render_page.py` checks every citation against `discovery.json` word for word, works out the counts itself, and refuses bad data with a numbered list and each rule's full text. It picks the run kit (`--kit`), writes the starting file (`--start`), the lock (`--lock`), the redo path (`--redo`), the hello screen and eyes note (`--eyes-start`), and check rounds (`--check-start`, then `--record`, which leaves a receipt per round). It writes `product/BRIEF.md`, `STEPS.md`, `CHECK.md`, `CLAUDE.md`, its own marked section of `product/AGENTS.md` and `build-work/check-input.md` itself, and refuses any of them edited by hand. It asks git itself whether the idea folder is outside git, whether `.gitignore` was in the first save, and whether anything of Discover's or anyone's contact details sit in `product/`. What structure can't hold is published once, in `shared/data.md`, "Known limits".
- Not checked on a real laptop or phone yet (check before Nov 18): the Page and Phone app kits end to end on a clean Mac and a clean Windows laptop, pre-work included; the Code tab's Browser pane on localhost:3000 and Expo's localhost:8081, and the `.claude/launch.json` format it reads; which SDK the iPhone's Expo Go opens, the Expo login, and the phone on NYU Wi-Fi; the plugin's own Playwright browser tool loading in Claude Code (and what it does in Cowork).
- Check before class, each pinned once in `render_page.py`, and every line that shows it printed from there (`--kit`, `.mcp.json`, this README's warm-up, `tests/check_package.py` refuses a copy anywhere else): the Playwright browser tool (`PLAYWRIGHT_MCP`), the Chrome DevTools tool (`DEVTOOLS_MCP`), Expo's creator and SDK (`CREATE_EXPO` and `EXPO_SDK`, switched together if the store's Expo Go has moved to a newer SDK by the Nov 13 to 15 device check), and every row of the live AI table (`LIVE_AI`, below), with one test call each, within 2 days of class.
- In class: when the builder first asks to run the page script (`render_page.py`), students choose "always allow" (or the tool's "don't ask again" for it) for that command. Every step runs it, and a prompt on each could double the class time. The pre-work's warm-up line downloads the browser tool the plugin starts with each Claude Code session, so class Wi-Fi isn't asked for it at the start.
- On native Windows terminals the plugin's Playwright browser tool may not start (its `.mcp.json` runs `npx`, which works on macOS, Linux and WSL): Claude then uses the fallback, Claude in Chrome, as a saved stop. The Nov 13 to 15 Windows check confirms it.
### The live AI table

<!-- The live AI table for teachers: tools/gen_docs.py writes this part from render_page.py (LIVE_AI). -->

Checked 2026-11-09 from each provider's own pages; live only for students 18 or over. Each row is to be checked again within 2 days of class.

| What the AI does | Provider and model | Free tier limits | Trains on what is sent | Check before class |
|---|---|---|---|---|
| writing or summarizing | Groq, `openai/gpt-oss-120b` | 30 requests a minute, 1,000 a day, 8,000 tokens a minute, 200,000 tokens a day | no: Groq's terms say it may not use what you send to train | re-check the limits page and make one test call within 2 days of class |
| reading a photo or a document | Groq, `qwen/qwen3.8-27b` | 30 requests a minute, 1,000 a day, 8,000 tokens a minute; at most 3 images a request; no PDF files, so a document goes in as a picture of the page | no: Groq's terms say it may not use what you send to train | a preview model that may be pulled at short notice: re-check it still exists within 2 days of class |
| speech to text | Groq, `whisper-large-v3-turbo` | 20 requests a minute, 2,000 a day, 7,200 audio seconds an hour, 28,800 a day, 25 MB a file | no: Groq's terms say it may not use what you send to train | re-check within 2 days of class; record people only with their OK |
| search over your own text | Cloudflare Workers AI, `@cf/baai/bge-m3` | 10,000 neurons a day shared across Cloudflare's models (about 9M tokens a day for this model), 3,000 requests a minute; resets at 00:00 UTC | no: Cloudflare says it doesn't use what Workers AI processes to train models | re-check within 2 days of class |
| making images | Cloudflare Workers AI, `@cf/black-forest-labs/flux-1-schnell` | the same shared 10,000 neurons a day (about 170 images a day at 1024x1024, an estimate), 720 requests a minute | no: Cloudflare says it doesn't use what Workers AI processes to train models | re-check within 2 days of class; the images-a-day figure is an estimate |
| something else | not offered | | | no free option was checked for it, so the AI part stays sample answers or by hand |

<!-- End of the live AI table. -->

- Launch (Session 3) is on the date `render_page.py` holds in one place, `LAUNCH_DATE` (2026-12-02). The Expo SDK (`EXPO_SDK`), the ports and the run commands are each set in one place there too.
- Hardware and large data or model training get the referral line "talk to the Berkley Center team". No email address appears anywhere in the tool.
