# The AI part: its use case, and the AI mode stop

Read only when a candidate has an AI part (`ai_part` true): for its use case, and for the AI mode stop before the ask.

## The use case and the modes

It picks how that part is done in Session 2, in the stop below (`pick.ai_mode`). Sample answers or by hand is the default: no key, no account, and no one's data at risk; live adds a key, an account and a tiny local server, about 10 extra minutes. Offer `live` only when the candidate's risk is `quality` (the bet is that the AI's answers are good enough), its use case has a live row, and its form isn't an extension (the key would end up inside it). Live adds the Live AI key add-on to the run kit, with its rules.

**The use case** (`ai_use`), for every candidate with an AI part: what the AI has to do. The one table lives in the renderer (`LIVE_AI`, checked 2026-11-09, to check again before class), and the renderer prints one line for each candidate: "live would be:" and what live uses, or "live isn't offered:" and why. Copy it; never name a provider, model, address or limit yourself.

The values: `writing or summarizing`, `reading a photo or a document` (a document goes in as a picture of the page; no PDF files), `speech to text` (record people only with their OK), `search over your own text`, `making images`, and `something else`, for which live isn't offered.

Live is only for students 18 or over. Interview notes, names and contact details never go into any AI service.

## The stop: the AI mode

One save first: the pick, cuts and message as stop 1's save lists them, and `waiting_on_student` "Pick how the AI part is done." Rebuild, ask one question, and wait. When the printed line says live would use a provider:

```
The AI part can be done three ways in class: 1) sample answers, prepared to show what it would say, 2) by hand, you write each answer behind the screen, or 3) live: <the printed words after "live would be:", word for word> Live needs a key and about 10 extra minutes. Your choice locks with your success mark: switching later means starting over. Reply 1, 2 or 3.
```

When it says live isn't offered:

```
The AI part can be done two ways in class: 1) sample answers, prepared to show what it would say, or 2) by hand, you write each answer behind the screen. A live model isn't offered for this one: <the printed words after "live isn't offered:", word for word> Your choice locks with your success mark: switching later means starting over. Reply 1 or 2.
```

Their 3 is their yes to that provider and its terms: no extra stop. Save `pick.ai_mode` with the drafted ask and mark (step 4). Another candidate named here is a new pick: save it first (stop 1's save), then ask again.
