# A tool missing or too old

Read only when the `tools` action finds Node or git missing, or too old for this kit.

Save the stop first (`waiting_on_student` "Install what's missing, quit your builder app fully, open it again here and type /build-setup."), and give the pre-work's fix: Node 24 LTS from nodejs.org; git on a Mac with `xcode-select --install` (8 minutes or more), on Windows with Git for Windows. Then: "Quit your builder app fully (Quit in its menu, not only the window) and open it again in this folder, so it sees the new install. Then type /build-setup." The student's own terminal on Windows is Command Prompt (PowerShell blocks `npx`; there, `npx.cmd` works).
