# launch

A Claude plugin for Session 3 of "AI Build Lab for Founders" at the Berkley Center for Entrepreneurship (NYU Stern), part of the Leverage by BCE toolkit.

Launch takes you from a built product to going public: how it looks, how it's told, who it's for, what it costs, and the first places to show it. It is a guided menu you can rerun in any order; the menu lists the options in the order that saves redoing, since each draws on the ones above it. AI drafts; you make every call. It never tells you whether your idea is good.

Version 0.2.1. Built for the Berkley Center for Entrepreneurship by Nayan Kanaparthi.

## What you need

- Your idea folder from Discover and Build (with `discovery.json` and `build.json`), or a product and 2 minutes for 5 quick questions.
- Claude Pro or higher, in Cowork, the Claude desktop app's Code tab or Claude Code, with web search on.
- Python 3 (your page is built by a small script that uses only Python's standard library). Mac: `xcode-select --install`. Windows: python.org, with "Add python.exe to PATH" ticked.

## Install

See `INSTALL.md`, next to the plugin file on the release page. In short: add `launch-0.2.1.plugin` through the app's plugin settings (where it asks for a .zip, use `launch-0.2.1.zip`, the same file under another name), or start Claude Code in your idea folder with `claude --plugin-dir <the unzipped launch folder>`. Then type `/launch`.

## The commands

| Command | What it does | Where it stops for you | About |
|---|---|---|---|
| `/launch` | Asks "Are you ready to launch your product?", reads your Discover and Build pages (never changes them) or asks 5 quick questions, says in two lines what it knows, and shows the menu. Rerun it any time for where you are. | Which option. | 2 min |
| `/launch-brand` | Two looks drawn from your words and your customers' world, checked by script; your story in three lengths (one line, two sentences, one page) built by interviewing you; a one-page brand guide with a wordmark; a category test if you're creating one. | Name, feel, colours, what you have, look A or B, each story question, the grade, approval, category. | 15 min |
| `/launch-customer` | Asks once where your first customers are (every option uses it). Your ideal customer from your interviews and pages Claude opens: who they are, where they gather, what they read, what they spend (only with a source), who uses, buys and pays; what would stop them buying, sorted by pillar. Then places to reach them this week: in your area or where they gather online, active in the last 90 days, each with how to post, go or get in touch; then places you can reach whose pages show no recent date; national bodies after, marked. If the search finds fewer than a founder needs, it says what is short and you decide: keep looking or finish. | Where your customers are, the profile, the objections, whether you want a list. | 10 min |
| `/launch-pricing` | A price range and a model (never one number) with the honest framing first, 5 to 8 competitors plus doing nothing with live links and dated prices, value that counts money they already spend, labelled stress tests, and your business model on one slide. | OK to go on, the job, the competitor list, what you think they'd pay, what they pay today, your value guess, the price to test first. | 15 min |
| `/launch-public` | 3 to 5 domain ideas with Namecheap and GoDaddy links, and what a domain is, how to connect it to your site and what happens after (renewal, auto-renew, the padlock), in plain words; the exact free steps to put your web app online (Netlify Drop first, GitHub Pages second), then Claude opens it and checks it loads; what a stranger would meet there, with the Build fixes on your checklist before your posts; LinkedIn and Instagram kits (names, handles, bio, about, three posts each) with the logo, cover, profile picture and post images at the exact sizes; Shopify steps if you sell something physical; a smoke test; a checklist. | Your domain pick, the live address, changes to the kits, Shopify, the smoke test. | 15 min |
| `/launch-deck` | Guy Kawasaki's 10 slides, one at a time, drafted from what you have, every fact labelled, gaps marked (never invented numbers), no exit slide. The deck as `launch-deck.html` in your look (prints to PDF) and `launch-deck.txt` to paste into Google Slides. Then the kind of money that fits you (angels, accelerators and incubators, grants and competitions, loans and community lenders, industry programmes or venture funds) and 5 of that kind you can apply to now (a round open today, or a deadline still ahead, with its date): each one's rules on who can apply, read against you, what ties it to your product, and dated evidence. A past deadline waits under "Check when it opens next", with the last date seen on its own page and who can apply read against you. When fewer fit, the page shows every one opened and ruled out with its page's words, each search and what it found, and the next step you pick. | Who presents, each slide, whether you want a money list, which kind, and who is applying. | 20 min |

## What it saves

Everything goes in your idea folder: `launch.json` (the record), `launch.html` (one page with every option's results, their labels and sources, and Save PNG buttons for the images), `launch-deck.html` and `launch-deck.txt` once the deck is done, `launch-site/` (the web files ready to publish, without your build notes) and `launch-work/` (working files). Your Discover and Build files and your `product/` folder are never changed.

## How it works

- **You decide.** Every option stops for you; nothing goes ahead on its own.
- **Every fact is labelled:** your words; your words, not checked; from your interviews; from sample interviews (made up); from the checked sources (a page Claude opened); from your Launch work; AI's guess, to test; not checked. Every number has a label or a link, and every label shows as a chip on your page and word for word on your slides. An AI's guess is never shown as sourced: the page it started from reads "based on".
- **Practice interviews stay practice.** If your interview notes say they are made up for practice, every fact from them keeps that label, and your posts, images and slides never present them as real: they say so, or leave the number out.
- **Slide numbers agree.** A figure in a slide headline is one its points hold, a saving or a payback is worked out from your saved numbers, shown on the slide, and a slide shows one price: the headline's price agrees with its points and with the business-model boxes it draws from your pricing.
- **Every web fact is checked twice.** Before anything from a web page is saved, a checker in a fresh context (or a separate pass, labelled as such) re-opens the page and confirms each number, unit, date, name and quoted phrase. A date is read the way pages write it ("Friday, February 19" under "Spring '21"), never as bare figures. What the page doesn't say is corrected from the page, marked not checked, or dropped. For a source of money, the checker also reads the page's whole rules on who can apply against you, and its round's date. Old evidence shows its date. The check never loops: a source it can't confirm after two tries is saved as "not checked: couldn't confirm", and you carry on.
- **You act.** Launch never signs up, posts, registers, publishes or pays for you. It gives the exact steps and links.
- **Privacy.** Interviewees are roles, never names. Investor and customer lists name firms, organisations and public pages only, never a person's contact details. No interview quote goes public without that person's OK.
- **Type that fits its typeface.** Headlines on your slides and page, and the words on your images, are spaced by the letters' own height in the typeface you picked, so no line runs into the next, and each image checks itself before you save it.
- **Your public pieces are yours.** The credit line appears only in `launch.html`'s footer, never on your posts, images, deck or site.

## Credits

- The story questions, the four-question boilerplate grade, who uses, buys and pays, "what would stop you from buying this?" and its four pillars, the business model on one slide and the category test are paraphrased from Adam Weinroth's Marketing Fundamentals and Category Creation talks.
- The 10 slides: Guy Kawasaki, The Art of the Start 2.0, via Khoa Ma's guide.
- The pricing flow is adapted, for any product, from the ai-pricing-strategy skill by Nayan Kanaparthi.
- The look check, the typefaces, the QR code writer and the design guidance come from the Berkley Center's Smoke Test skill. Third-party licences: `shared/licenses/NOTICE.md`.

Built for the Berkley Center for Entrepreneurship by Nayan Kanaparthi.
