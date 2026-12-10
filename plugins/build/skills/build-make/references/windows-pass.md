# A step's pass on Windows without Git Bash

Read with `shared/windows.md`, in /build-make only, when Claude's shell has no `<<'EOF'` (Command Prompt, or PowerShell in Cursor and Codex).

Make's step 4, in full: two save files around the commit. `build-work/save.py` saves the pass and the tick; `build-work/save2.py` reads the commit id itself (`subprocess.run(["git", "-C", "product", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()`) and saves `commit` and `state: "done"`. With `R` for `python <plugin root>/shared/render_page.py build.json build.html`: `python build-work/save.py; if ($LASTEXITCODE -eq 0) { R }; if ($LASTEXITCODE -eq 0) { git -C product add -A }; if ($LASTEXITCODE -eq 0) { git -C product commit -m "Step <n>: <change>" }; if ($LASTEXITCODE -eq 0) { python build-work/save2.py }; if ($LASTEXITCODE -eq 0) { R }`. Command Prompt: the same parts joined with `&&`.
