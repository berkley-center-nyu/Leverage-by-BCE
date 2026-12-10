# The product folder, .gitignore and the first save

Read for every kit but the Phone app (`--kit` lists `first-save`), with `setup-guide.md`. The Phone app's own actions, in `kit-phone.md`, replace these three. Each has its why in your own short words (one sentence under 25 words).

## 1. product: the product folder and git init

- Do: create an empty `product/` inside the idea folder and run `git init -q` in it (quiet: git's hint lines mean nothing to the student) (Page and Extension kits: before the name stop, so the name goes in its git settings).
- Why: "Your code lives in its own folder with its own save history, apart from your notes."

## 2. gitignore: .gitignore before anything is saved

- Do: copy `<plugin root>/shared/templates/gitignore` to `product/.gitignore`, so it covers `.env*` and `node_modules/` from the first save. The renderer checks the first save with `git show` and `git check-ignore`.
- Why: "It keeps secrets and installed packages out of every save, from the very first one."

## 3. first-save: the first save (commit)

- Do: in `product/`, `git add -A && git commit -m "First save: rules and .gitignore"`. Nothing for the product is in it yet; Build's receipt (`.build-receipt.json`) is, and every later save keeps it. If `product/` already has saves from an earlier Build (after starting over), make one save of the files as they are instead (`git add -A && git commit -m "Build started again"`), so its latest save holds this Build's receipt. Record `repo` as `{ "folder": "product", "first_commit": "<git -C product rev-list --max-parents=0 HEAD>" }` (product/'s very first save, the earlier Build's after starting over; the first 7 characters are enough). Never add a remote.
- Why: "A commit is a save point you can always come back to."
