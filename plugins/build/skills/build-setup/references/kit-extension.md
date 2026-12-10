# The Extension kit: Developer mode and the eyes inside Chrome

Read only for the Extension kit. The setup guide's and `first-save.md`'s actions come first; these are the Extension's own.

**What is different.** A Chrome extension runs inside Chrome, loaded from `product/`, with no server: it is seen on its own page inside Chrome, never on localhost and never as a file. So it has no address, no port, and no live AI (a key in an extension is readable by anyone who installs it). Manifest V3 runs no inline scripts and no code from a CDN, so everything the extension uses sits in `product/`. Managed Chrome (some work or school laptops) can switch Developer mode off: then this kit can't run there.

## 1. dev-mode: Developer mode and Load unpacked

- Do: after `--eyes-start` wrote `manifest.json`, `popup.html` and `popup.js`, save the stop first (`waiting_on_student` "Say when the extension is loaded in Chrome."), then tell the student: "In Chrome, open chrome://extensions, turn on Developer mode (top right), click Load unpacked, and pick the product folder inside your idea folder. Then say when it's loaded." After each change in `/build-make`, the reload button on its card picks the change up; errors show behind its Errors button.
- Why: "Chrome runs an extension from your folder only in Developer mode."

## 2. The eyes inside Chrome

- Do: the standard eyes are Chrome DevTools MCP with its extension tools, set up with the lines `--kit` printed (`eyes-tools.md`). Open the extension's popup page (`chrome-extension://<its id>/popup.html`, the id on its card in chrome://extensions) and read the big heading. The fallback is a student report: "Click the extension's icon (the puzzle piece, then Build hello), and type exactly what the big heading says."
- `popup.html` carries the product marker (the `build-id` line): keep it through every step, and every other page the extension adds carries it too.
- Why: "Claude reads the extension's own page, so every result after this is its own look."
