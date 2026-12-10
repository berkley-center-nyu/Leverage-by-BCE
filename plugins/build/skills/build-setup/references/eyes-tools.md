# Setting up a browser tool, the fallback, and the student's report

Read only when `--kit` lists the `eyes-tool` action or the standard eyes fail. `--kit` names this builder's standard eyes and its fallback, and prints the exact way to set each up: copy those lines, never a version or a config from memory.

- **Setting one up** (the `eyes-tool` action): only the lines `--kit` printed. A step that changes the student's settings or restarts the builder is a saved stop first, then the student runs it in their own terminal (Command Prompt on Windows) and types the command `--kit` named. On Windows the lines already start the server with `cmd /c npx`.
- Chrome DevTools needs Node 20.19 or later and Chrome.

## When the eyes fail

1. **The standard fails:** save what happened in one sentence straight away (`standard_failed` alone: what the tool said, naming it by its plain name, such as the Playwright browser tool, never "MCP"), run `--kit eyes` (it prints the fallback's way to set it up), then try the fallback the same way. `used` (the fallback's name) and `state` go in together, after the fallback's look.
2. **Both fail:** save `state` "failed", `used` "a student report", both failures and `waiting_on_student` "Type exactly what the big heading on the hello screen says." first (the heading can stay empty), then ask, and wait:

```
I couldn't see your app myself. Open Chrome and go to <the address --kit printed> (for an extension: click its icon in Chrome's toolbar). Type exactly what the big heading on that page says, every word.
```
