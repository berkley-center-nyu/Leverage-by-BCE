# A folder first

Build saves in the folder this chat has open. The first command in a chat checks it before anything is saved, until the chat has passed the check. Stop, save nothing and send the folder message when:

1. **No folder is open** for this chat (Cowork with no folder added).
2. **The page script stops it.** Run, in the open folder: `python3 --version && python3 <plugin root>/shared/render_page.py --folder` (`python` if `python3` is missing). It stops on the whole home folder, a system folder, the plugin's own folder, a folder inside a git repository or one it can't write in, printing "Folder check:" and the message.
3. **It is clearly not the student's own** in a way you can see (another project's code, an app's own folder).

**In Cowork,** with neither `build.json` nor `discovery.json` in the folder, ask once, and wait: "Is <folder name> the folder for this idea? It's the right one if it holds your Discover page, or if it's a new empty folder you made for this idea, one you can open in Finder or File Explorer." Nothing is saved before the answer. On a no, send the folder message and stop. Anywhere else, the open folder is the idea folder.

**No Python** (both `python3 --version` and `python --version` fail): save nothing, send this, and stop:

```
Build needs Python 3, and this laptop doesn't have it yet (it's in the pre-work).
- Windows: install Python from python.org. On the first screen, tick "Add python.exe to PATH", then click Install Now.
- Mac: open Terminal and run xcode-select --install (it takes 8 minutes or more).
Then quit your builder app fully (Quit in its menu, not only the window), open it again in this folder, and type /build (in Codex: type "run /build").
```

**The folder message**, word for word:

```
I can't save your work here yet. Build keeps your page and your product in one folder of their own. Here's how to set it up:

1. Make one new folder for this idea, for example "my-idea" in Documents.
   - Mac: open Finder, go to Documents, then choose File, then New Folder.
   - Windows: open File Explorer, go to Documents, right-click, then choose New, then Folder.
2. If you did Discover for this idea, use the folder that holds your Discover page (discovery.html) instead.
3. Open that folder here.
   - Cowork: click + under the chat box, then Add folder, and pick it.
   - Code tab: click Select folder when you start the session, and pick it.
   - Claude Code in a terminal: cd into the folder, then run claude.
   - Cursor or Codex: File, then Open Folder.
4. Type /build again in that chat (in Codex: type "run /build").
```
