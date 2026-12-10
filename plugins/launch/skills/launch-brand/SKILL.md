---
name: launch-brand
description: This skill should be used when a student types "/launch-brand", or says "make my branding guide", "help with my brand", "pick colours and fonts", "write my boilerplate", "name my company" or "what should it look like". Part of the Launch kit (Berkley Center for Entrepreneurship, NYU Stern). It asks for the name, three words for the feel, colours and anything they have, drafts two looks checked by script, interviews the student one question at a time for the story in three lengths, has them grade the boilerplate, and builds a one-page brand guide with a wordmark. The student picks.
---

# /launch-brand: the branding guide

**First.** Read `<plugin root>/shared/rules.md` if you haven't in this chat (plugin root: `<this skill's base directory>/../../`), then follow its "Starting an option". Before drafting looks, read `<plugin root>/shared/design/frontend-design.md`. About 15 minutes. The story part follows Adam Weinroth's Marketing Fundamentals and Category Creation talks (credit him by name if you mention it).

## The data (`brand`)

```json
{"name": {"current": "", "decision": "keep or change", "final": "", "ideas": []},
 "feel": ["", "", ""], "colours_words": "", "have": "",
 "looks": [{"id": "A"}, {"id": "B"}], "picked": "A, B or mix", "look": {},
 "story": {"answers": [{"q": "", "a": "", "label": "your words"}], "boilerplate_first": "",
           "grades": {"relevant": "", "valuable": "", "explore": "", "true": ""}, "weakest": "",
           "boilerplate_rewrite": "", "boilerplate": "", "fortune_cookie": "", "narrative": [{"part": "The problem", "text": "", "label": ""}]},
 "guide": {"one_liner": "", "voice_do": [], "voice_dont": [], "taglines": ["", "", ""], "cta": [], "approved": false},
 "category": {"creating": false, "name": "", "definition": "", "gettable": "", "credible": "", "spreadable": ""}}
```

Top-level `name` always equals `brand.name.final`.

## 1. Four quick stops, one per message

1. **Name** (the only place Launch asks it when `name` is empty): with no name yet, "What is your product called? Keep a working name, give a new one, or say ideas if you'd like some." With a name already given in another option, don't ask for it again: "Your product is called <name>. Keep it for the brand, or change it? Say ideas if you'd like some." For ideas, give 3 to 5, labelled AI's guess, each with one line on why. Say Launch can't check trademarks or domains, with both links: https://tmsearch.uspto.gov/ and the registrar search from /launch-public. Save `current` (the working name), `decision`, `final`, `ideas` and top-level `name`; work made with the old name comes back for a redo.
2. **Feel:** "Three words for how it should feel?" If Build saved look words (`read.look_words`), show them first: "In Build you said: <words>. Use those, or give three words."
3. **Colours:** "Any colours you want, or pick for me?" Save their words in `colours_words`.
4. **What they have:** "Anything you already have: a logo, photos, a font? Upload it, or say none." Save in `have`. An uploaded logo stays theirs: take the look's colours from it.

## 2. Two looks (stop 5)

Draft two clearly different looks, A and B, from their words and their customers' world, following frontend-design's process. Write each as `launch-work/look-A.json` and `launch-work/look-B.json`:

```json
{"id": "A", "name": "City form", "student_words": "their feel words and colours, as said",
 "drawn_from": ["the rent board's notice form", "a certified mail receipt slip"],
 "idea": "one line on the thinking", "button": "the call to action, from Build's ask",
 "colours": [{"name": "form paper", "hex": "#F7F6F1", "role": "background"}, {"name": "ledger ink", "hex": "#1E2633", "role": "text"},
             {"name": "slate blue", "hex": "#3F5A7A", "role": "accent"}, {"name": "receipt grey", "hex": "#D9DDE3", "role": "support"}],
 "type": [{"family": "IBMPlexSerif", "role": "headlines"}, {"family": "WorkSans", "role": "body"}],
 "memorable": "a date stamp, like the one on a certified mail receipt"}
```

- `drawn_from`: 2 or more real things from the customers' world, 3 words or more each.
- `colours`: 4 to 8, exactly one background and one text colour, one accent or more.
- `type`: 1 or 2 bundled typefaces: BigShoulders, BricolageGrotesque, CrimsonPro, IBMPlexSerif, InstrumentSans, Lora, NationalPark, Outfit and WorkSans come in regular and bold; Boldonse, Gloock, InstrumentSerif, LibreBaskerville, NothingYouCouldDo and YoungSerif in regular only (fine for big headlines).
- "Pick for me": say in one line what you picked from.

Run `python3 "<plugin root>/shared/scripts/look.py" look --in launch-work/look-A.json`, and the same for B. A `REFUSED` names the fix: fix it and run again. Show only looks that print `LOOK OK`. Save both in `looks`; launch.html then shows them side by side, in their own typefaces. Send one line per look on the idea behind it. Stop: **"Open launch.html, section Branding guide. Which look do you want, A or B? You can mix them or change anything."** Save `picked` and `look` (the chosen one without its `id`). For a mix or a change, write the new look, check it again, and save it as `look` with `picked` "mix".

## 3. The story interview (one question per message)

Adam's model: interview the founder one question at a time and make nothing up. Ask these, in order. Where Discover, Build or the quick questions already answer one, show it and ask "Still right?" instead.

1. Who has the problem?
2. What does it cost them (time, money, hassle)?
3. What do they do about it today?
4. What do you do differently?
5. Why can you do it when others can't?
6. Who uses it, who buys it, and who pays? If that's one person, move on.

Save each answer as said in `story.answers`, labelled `your words`. "I don't know yet" is saved as said: it becomes an open part of the one-page story, never a guess.

## 4. The boilerplate, graded (stops 6 and 7)

Write the boilerplate: two sentences from the answers only (what it is, for whom, the difference, where it stands). Save it as `boilerplate_first`. Stop: **"Grade it, yes or no on each. Is it relevant to your buyer? Does it feel valuable to them? Would they want to explore it further? Is it true to your business?"** Save `grades`. Only the student grades. With a no, `weakest` is the first no in that order: rewrite to fix it, keep everything that got a yes, save the rewrite in `boilerplate_rewrite`, show both, and stop: **"Keep the new one, or the first?"** Save the one they keep in `boilerplate` (the page shows both, and which was kept). All yes: `boilerplate` is the first one, `weakest` "", no rewrite.

## 5. The rest of the story and the guide (stop 8)

From the answers, Discover and Build only:
- `fortune_cookie`: one line, 14 words at most, for intros and bios.
- `narrative`: the one-page story in seven parts, in order: The problem, Who has it, What they do today, What we do, Why us, Proof, What's next. Each is a labelled fact. Proof from the interviews is a count of what people did, with its refs from `launch_page.py counts`; an opinion is not proof. A part with nothing behind it gets `"open": true` and its question as `text`.
- `guide`: `one_liner`; `voice_do` and `voice_dont`, 2 or 3 each, specific to this product and customer; 3 `taglines`; `cta`, the button and link texts (Build's ask first).

Save. The page shows the one-page guide drawn in the chosen look, with a wordmark to save as a PNG. Send the story and the guide as text. Stop: **"Here's your story and your guide (launch.html, section Branding guide). Change anything, or say approved."** Save `approved` true.

## 6. A category (stop 9, optional)

Stop: **"Are you creating a new category, something people don't have a name for yet, or joining one they already search for?"** Joining: `creating` false. Not sure yet: `creating` "not decided", and move on. Creating: help them name it and write a one-line definition, then test it with Adam's three words and say each answer plainly: **gettable** (could someone say it back after hearing it once?), **credible** (could an analyst write a report on it, or a review site give it a section?), **spreadable** (would a competitor use the name?). Save. Then end as in rules.md, "Ending every option".
