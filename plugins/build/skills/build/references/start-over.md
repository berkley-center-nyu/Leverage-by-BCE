# /build: Discover changed, a missing page, a mode switch, starting over

Read only on one of these branches of `/build` section B. Section A is the start, in `SKILL.md`.

## Discover changed or appeared

**When** `start` is discover and the `updated` date in `discovery.json` differs from `discovery.discovery_updated`, or `start` is skip or questions and a `discovery.json` is now here, ask "Your Discover page is new or changed since Build last read it. Do you want to redo Solution with it? Reply "yes" or "no"." and wait.
   - **Yes, no mark locked yet:** keep the files exactly as starting over does (below, `--keep-old`), run `--start discover --kind "<the kind it had>"`, save the name, the look and the sketch again from the kept file (`--show first_look`), word for word, without asking, then the mode it had and a log line (`Switched to the Discover page; the earlier file is kept as <the kept name>.`), and say "Saved. Type /build-solution to redo it with your Discover page."
   - **Yes, mark locked:** the mark can't change. Offer starting over (below).
   - **No:** set `discovery.discovery_updated` to the new date (Discover start) and add a log line.

**A missing page.** If the rebuild says build.html is missing but build-lock.json holds its receipt (rule N8), run `--rebuild-page` in place of the plain render line: it writes the page again from `build.json`, only when `build.json` is the state last saved.

**Mode or starting over.** To switch mode: change `mode`, add a log line, rebuild, show the status card. To start over (or change a locked mark), ask once: "Should I keep your current work as old copies and start a fresh one? Your app's code is kept exactly as it is, in a folder of its own next to the new one, and its save history stays." On a clear yes, run `python3 <plugin root>/shared/render_page.py build.json --keep-old`: it keeps `build.json`, `build.html`, `build-lock.json`, `first-look.html` and the whole `build-work/` folder under names no earlier start over used (a second one the same day gets a number), moves the old product's own files to `product-old-<day>` (product/ keeps its save history and Build's rule files, so the new hello screen has a clean folder), and prints them; never rename or move them by hand. Then `/build` section A, carrying forward what the kept file holds (`render_page.py <the kept build file> --show kind,questions,first_look`): the start with its kind, then each answer and the first look saved again, word for word, one save per answer as if just given (each naming the next question), without asking again; say so in one line. A kept file from Build 0.3 has no kind: ask the first question and show its old answers as a reminder. Never delete the student's files.
