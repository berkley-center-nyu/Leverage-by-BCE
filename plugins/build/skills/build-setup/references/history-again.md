# Starting the save history again

Read only when the page script says product/'s save history holds a key, a .env file, Discover's files or someone's details (rules P4 and P5), in /build-setup or /build-make.

Nothing rewrites the history. Instead:
1. A key: the student replaces it with the provider first (the old one stops working), and the new one goes only in `product/.env`.
2. Move the thing itself out of product/ (or delete the line), so the files as they are now are clean.
3. `python3 <plugin root>/shared/render_page.py build.json --keep-history`: it moves `product/.git` next to build.json under a name no earlier restart used, where the page script reads its receipts. Never move it by hand.
4. `git -C product init`, then `git -C product config user.name` and `user.email` with the student's answers, then `git -C product add -A && git -C product commit -m "First save, history started again"`. Leave `product/.build-receipt.json` as it is: the new first save carries it, or the page script refuses the history.
5. Save `repo.first_commit` as that save (`git -C product rev-parse --short HEAD`), and rebuild.
