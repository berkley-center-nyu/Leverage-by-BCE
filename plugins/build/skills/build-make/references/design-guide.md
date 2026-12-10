# Design guide: how the screens look

A condensed copy, modified for Build, of Anthropic's frontend-design skill (Apache License 2.0; see `shared/licenses/NOTICE.md`). Read it before the first build step that makes or changes a screen, and follow it on every screen after. The student's own words in `brief.look` always win (colours, three words for the feel, a site they like); "pick for me", or no answer, leaves the choices to you, made from the subject. Their colours always stay: where one would make text hard to read (lemon text on aqua), use it where it stays readable (a background, a border, an accent), set the text in a colour that reads on it, and say so in one line. Never swap their colours silently.

## 1. Plan from the subject

Before that step's code, write a short plan in the chat, drawn from what this product is, who uses it and the job its main screen does:
- **Colour:** 4 to 6 named colours with hex values ("harbour blue #1F4E6B").
- **Type:** one or two typefaces and the job of each; two must be clearly different.
- **Layout:** one sentence on how the main screen is arranged, and what lines up where.
- **One memorable element:** the one thing a person remembers. Everything around it stays quiet.

## 2. Check the plan against the AI-default looks

Generated screens fall into a few looks. Unless `brief.look` asks for one, change any part of the plan that lands on one, and say in one line what you changed:
1. a warm cream background, a big serif and a terracotta or clay accent;
2. a near-black background with one acid-green or bright red accent;
3. newspaper columns with hairline rules and square corners;
4. identical rounded cards, each with the same soft grey shadow, and gradient washes as decoration;
5. template chrome: a small all-caps label over every heading, words joined by middle dots, an arrow on every button, a monospace face for small labels.

Also leave out one word picked out in a headline, all-caps labels, and numbered markers (01, 02) on things that aren't a sequence.

## 3. Restraint and the quality floor

Spend boldness in one place, and cut decoration that doesn't help the job. Every screen:
- works at phone width (390 pixels) with no sideways scroll;
- shows where keyboard focus is;
- keeps text readable against its background;
- moves only when the person acts, or once as it loads;
- keeps lines of text under about 80 characters.

## 4. Look at your own screenshot

After a step that changes a screen, look at it with the eyes you check with, at full width and at phone width. When the eyes check failed both ways, check the code against section 3 instead. Name one thing to remove or fix. Fix it in this step when it is inside the step's change; otherwise it goes on the later list. A look the student asks for mid-build (saved in `brief.look`) never goes there: build it in the next step that touches a screen.

## 5. Screen words

Words on a screen help the person use it.
- Name things the way the user would, never by how the code works.
- A button says what happens ("Save the date", not "Submit"), and what follows uses the same word ("Saved").
- An error says what went wrong and how to fix it, without apology. An empty screen says what to do first.
- Sentence case, plain verbs, no filler. Each piece of text does one job.
- The brief's screen words (`shows`) appear exactly as approved.
