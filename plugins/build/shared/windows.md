# Commands on Windows without Git Bash

Read once per chat, before the first command, when Claude's shell has no `<<'EOF'`: Command Prompt, or PowerShell (Cursor, Codex on Windows). Windows PowerShell 5.1 has no `&&`, and its default policy blocks `npx.ps1` and `npm.ps1`.

- **The save** (rules, Saving): write the Python to `build-work/save.py` (it writes `build-work/next.json`, as the rules show). Command Prompt: `python build-work/save.py && python <plugin root>/shared/render_page.py build.json build.html`.
- **PowerShell:** `npx.cmd` and `npm.cmd` for `npx` and `npm`, and each command after the first goes on only if the one before worked: `a; if ($LASTEXITCODE -eq 0) { b }`. The first save makes the folder: `New-Item -ItemType Directory -Force build-work | Out-Null`. Write `build-work/save.py` with this command, the Python between its first and last lines (never `>`: it writes UTF-16):

```
Set-Content -Encoding utf8 -Path build-work/save.py -Value @'
<the Python of the save>
'@
```

  Then `python build-work/save.py; if ($LASTEXITCODE -eq 0) { python <plugin root>/shared/render_page.py build.json build.html }`.
- In PowerShell, every `&&` chain the skills write (a save and its render line, a pass and its commit, a round and its commit) takes the same form, and every `npx` or `npm` in it is `npx.cmd` or `npm.cmd`. `--kit` prints the PowerShell form of the commands it holds.
