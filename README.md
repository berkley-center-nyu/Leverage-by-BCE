<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/bce-logo-white.png">
    <img alt="NYU Stern Berkley Center for Entrepreneurship. Ideas Never Sleep." src="assets/bce-logo-black.png" width="560">
  </picture>
</p>

# Leverage by BCE

Ready-to-run Claude skills and workflows that help non-technical founders validate ideas, build working MVPs, collect user feedback, launch and scale with no coding required.

Three AI tools take a founder from an idea to a launched product, one step at a time.

Built for the **AI Build Lab for Founders** at the **Berkley Center for Entrepreneurship, NYU Stern**.

| Tool | Session | What it does | Start with |
|---|---|---|---|
| **Discover** | 1 | Checks your idea against real evidence for and against, and plans the customer interviews that decide it | `/discover` |
| **Build** | 2 | Turns your idea into a first working version people can see and try | `/build` |
| **Launch** | 3 | Branding, your ideal customer, pricing and competitors, going public, and a 10-slide pitch deck | `/launch` |

**How they all work:**

- You make every decision. The tools propose, and you choose.
- Every fact gets a source link, or a label saying it's a guess.
- They never judge your idea. Real customers do that.
- Everything is saved as pages in your own folder that you keep.

---

## Install (5 minutes, no coding)

**The pictures:** [Install guide (PDF)](install-guide/Install%20guide.pdf) shows every step with screenshots.

**You need:**

- Claude Pro or higher;
- the Claude desktop app (Mac or Windows);
- Python 3:
  - Mac: open Terminal and run `xcode-select --install`.
  - Windows: install it from python.org and tick "Add python.exe to PATH".

**Steps:**

1. **Make one folder for your idea**, for example "my-idea" in Documents. All three tools use this same folder.
2. **Download the tool** from the `downloads` folder above, for example `discover-v2.3.1.plugin`. **Don't unzip it.**
3. **Add it to Claude:** open Settings, click Plugins, then Browse plugins. Click Add, then Upload plugin, and pick the file.
4. **Open your folder in a new task:** in Cowork, click **+** under the chat box, choose **Add folder**, and pick your idea folder. (Don't use "Try in chat": it opens a chat with no folder.)
5. **Type the start command:** `/discover`, `/build` or `/launch`.

Claude's menus can change a little between versions. If something looks different, look for Plugins in Settings.

## Install for technical users (Claude Code)

```
/plugin marketplace add berkley-center-nyu/Leverage-by-BCE
/plugin install discover@leverage-by-bce
/plugin install build@leverage-by-bce
/plugin install launch@leverage-by-bce
```

Or load one tool for a single session: unzip its `.plugin` file into a folder of its own, then run `claude --plugin-dir <that folder>` from your idea folder.

## See a full example

[`examples/coldstart`](examples/coldstart) is one made-up founder taken through all three tools. The idea is ColdStart, a one-person overnight cold-brew maker. Open `Start here.html`. It links:

- the Discover, Build and Launch pages;
- the pitch deck;
- the full chat history.

The interviews in that example were made up for the test, and are marked so.

## What each tool needs

| | Time | Notes |
|---|---|---|
| Discover | about 30 to 45 minutes, plus your interviews | Uses web search. Talking to real people is the step that matters. |
| Build | about 90 minutes | Works best in the desktop app's Code tab, which lets Claude see your app. If you skip Discover, Build reminds you that nothing is validated yet. |
| Launch | about 10 to 20 minutes per option | Never signs up, posts or pays for you. It gives you the exact steps. |

## If you get stuck

| Message | What to do |
|---|---|
| "must contain a plugin.json manifest" | The file was unzipped. Download it again and upload it as it is. |
| The command isn't recognised | Check the tool shows under Plugins, then start a new task. |
| "I can't save your work here yet" | No folder is open. Do install step 4. |
| "needs Python 3" | Install Python as above, then quit and reopen Claude. |

## Credits

Designed and built by Nayan Kanaparthi for the Berkley Center for Entrepreneurship, NYU Stern.

**Frameworks:**

- the Berkley Center customer interview guide;
- Adam Weinroth's marketing fundamentals;
- Guy Kawasaki's 10-slide pitch deck;
- an AI pricing strategy method by Nayan Kanaparthi.

**Licence:** to be decided by the Berkley Center before this repository is made public.
