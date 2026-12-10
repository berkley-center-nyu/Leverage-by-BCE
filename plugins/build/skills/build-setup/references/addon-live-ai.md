# The Live AI key add-on

Read only when `--kit` prints the Live AI key add-on: the student chose a live model at `/build-mvbp`, for a use case the one table offers. `--kit` printed what Setup needs of that row: the provider, whether its free tier trains on what is sent, where to make the key, and the exact `.env` lines. Use those only; never pick another provider, model or address. Sample answers and by hand need none of this.

**The rules:** never ask for the key, read the file or print it (rule 11). A key pasted into the chat anyway: say so in one line; the student makes a new key with the provider and deletes that one, then puts the new one in `product/.env`. No real customer data goes in when the row says the free tier trains on it. A key ever saved: `history-again.md`, after the student replaces the key.

## 1. key: your key, in product/.env

- Do: make the file yourself, holding exactly the lines `--kit` printed with nothing after each `=` (for example `GROQ_API_KEY=`), named `.env` in `product/`, never `.env.txt`. Check `git -C product check-ignore .env` prints `.env`. Save the stop (`waiting_on_student` "Say when your key is in the key file I opened."), then open the file for the student (Mac: `open -e product/.env`; Windows: `notepad product/.env`, which works in Git Bash, PowerShell and Command Prompt) and tell them: "Make a key at <the sign-up line --kit printed>. Paste it after the = on its line in the file I just opened, save it, and say when it's done. Don't paste the key here."
- The page says "Build checked the file, never what is in it": the renderer checks the file exists and git ignores it, and never reads it.
- Why: "The live model needs your own key, kept out of every save."

## 2. server: the tiny local server

- Do: nothing by hand. `--eyes-start` writes `product/server.js` from the table's row when there is none: it answers `POST /api/ai` on localhost with the key from `product/.env` ("No key yet" before the key is in), and starts as `--kit` printed.
- `/build-make` changes only what the page sends to `/api/ai`, never the provider, the model, the address or where the key lives.
- Why: "Only a tiny local server talks to the model, so the key never reaches the page."
