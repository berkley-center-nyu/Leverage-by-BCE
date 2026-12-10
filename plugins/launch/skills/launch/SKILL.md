---
name: launch
description: This skill should be used when a student types "/launch", or says "launch my product", "I'm ready to launch", "help me go public", "where am I in launch", "show me the launch menu" or "what's next for launch". It starts the Launch kit for Session 3 of AI Build Lab for Founders at the Berkley Center for Entrepreneurship (NYU Stern), part of Leverage by BCE. It asks "Are you ready to launch your product?", reads the Discover and Build files without changing them (or asks 5 quick questions), and offers five options the student can run and rerun in any order.
---

# /launch: the question, what Launch knows, and the menu

**First.** If you haven't read `<plugin root>/shared/rules.md` in this chat, read it now (the plugin root is `<this skill's base directory>/../../`). The page script is `<plugin root>/shared/scripts/launch_page.py`.

**A folder to save in.** With no folder open for this chat, save nothing, send this and stop:

```
Launch saves your work in your idea folder, and this chat has no folder open.
In Cowork, click + under the chat box, choose Add folder, and pick your idea folder (the one with your Discover and Build pages), or a new empty folder.
Then type /launch again.
```

In Cowork, ask once first, naming the folder: "Is <folder> the folder for this idea?" On a no, send the message above and stop.

**Python.** The first command checks it. If `python3 --version` and `python --version` both fail, save nothing and say: "Launch needs Python 3 to build your page. Windows: install it from python.org and tick "Add python.exe to PATH". Mac: run xcode-select --install in Terminal. Then type /launch again."

## A. No launch.json yet

Run, in one command: `python3 --version && python3 "<plugin root>/shared/scripts/launch_page.py" start`

### With Discover or Build files

It prints `WHAT LAUNCH READ` and, with interviews, `INTERVIEW COUNTS` (the counts, labels and refs every option copies; never count by hand), and `SAMPLE INTERVIEWS` when the notes say they are made up for practice. From those lines only, write two lines:
- line 1: what the product is and who it is for;
- line 2: where it stands (what they built, the success mark, the last check, the interviews; sample interviews are named as made up for practice, never as real people).

Add nothing the script didn't print. Ask one thing at a time. First send this, filling in the two lines, and wait for the answer:

```
**Launch**
Session 3 of AI Build Lab for Founders, Berkley Center for Entrepreneurship (NYU Stern)

<line 1>
<line 2>

Are you ready to launch your product?
```

Whatever they answer ("not yet" too: see C), send the menu as its own message, and wait:

```
Launch takes it from built to public: how it looks, how it's told, who it's for, what it costs, and the first places to show it. You make every call. Pick one to start; you can come back to any option and run it again with /launch.

1. Branding guide (/launch-brand, about 15 min): your name, two looks to pick from, your story in three lengths, a one-page guide.
2. Ideal customer (/launch-customer, about 10 min): where your first customers are, who they are, what would stop them buying; then places to reach them this week if you want them.
3. Pricing and competitors (/launch-pricing, about 15 min): a price range and a model, competitors with their prices, your business model on one slide.
4. Make it public (/launch-public, about 15 min): domain ideas, your app online, LinkedIn and Instagram ready to paste with images, Shopify if you sell something physical, a smoke test.
5. Pitch deck (/launch-deck, about 20 min): the 10 slides, one at a time, drafted from what you already have; then the kind of money that fits you, and 5 places to get it, if you want them.

They're in the order that saves redoing: each draws on the ones above it. Any order works. Which number?
```

### With no Discover or Build files

It prints `NO DISCOVER OR BUILD FILES` and the five questions. Send the header (the first two lines above) and "Are you ready to launch your product?", and wait. Then send: "First, 5 quick questions so Launch knows what it is. Your answers are saved as your words, not checked." with question 1, and ask the rest one per message, in order, word for word:

1. What is it?
2. Who is it for?
3. What problem does it solve for them?
4. What do they do about it today?
5. What does that cost them today (time, money or hassle)?

Save each answer word for word in `questions[<number - 1>].a` (question 1 is `questions[0]`) before you ask the next, with `waiting_on_student` naming it ("Answer quick question 2 of 5: who is it for?"). "I don't know" is saved as said, with no push back. A private person in an answer becomes a role, and you say so in one line. After question 5, empty `waiting_on_student`, add the log line "Answered the five quick questions.", save, and send your two lines and the menu above as one message (the ready question was asked), with the two lines drawn from the answers (line 2: "Built without Discover or Build: nothing here is checked against real people yet.").

## B. launch.json is here

Run `python3 "<plugin root>/shared/scripts/launch_page.py" status`. Never ask again for anything the file holds. Ask one thing at a time:
- if it prints `OPEN DECISION`: one line on what's done and what isn't, one line naming the decision, and "Pick it up first?", then wait. On a yes, pick it up; on a no, send the menu as below;
- otherwise: one line on what's done and what isn't, then the menu, as in rules.md "Ending every option" (the numbered list with each state), and "Which number?".

A status check saves nothing.

## C. The pick

On a number, a command or the option in words, read `<plugin root>/skills/<launch-public, launch-brand, launch-deck, launch-customer or launch-pricing>/SKILL.md` and follow it in this chat.

- **"Not ready" or "not yet":** say "That's fine. Every option here helps before a launch too, and nothing goes public unless you do it yourself." Then show the menu again.
- **"Which first?"** The menu's order: the branding guide sets the name, look and voice; the customer and pricing feed the public kit; the deck draws on all four. An option done out of order sends the work that used it back for a redo. The choice is theirs.
- **They want to change the product itself:** "That's Build: type /build-make in this folder. Launch works on what you have now."
