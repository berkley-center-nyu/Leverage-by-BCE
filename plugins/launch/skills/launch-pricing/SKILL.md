---
name: launch-pricing
description: This skill should be used when a student types "/launch-pricing", or says "what should I charge", "help me price this", "pricing model", "who are my competitors", "competitor analysis" or "my business model". Part of the Launch kit (Berkley Center for Entrepreneurship, NYU Stern). It runs a pricing flow adapted for any product from Nayan Kanaparthi's ai-pricing-strategy skill: honest framing first, the job, 5 to 8 competitors plus doing nothing with live links and dated prices, value against the next best option, what they'll actually pay, a pricing model and a range (never one number), stress tests, and the business model on one slide.
---

# /launch-pricing: pricing and competitors

**First.** Read `<plugin root>/shared/rules.md` if you haven't in this chat (plugin root: `<this skill's base directory>/../../`), then follow its "Starting an option". Read `launch.json` (`read`, `questions`, and `customer` and `brand` if done) and, read only, Discover's `evidence.products` and the interviews' money facts. About 15 minutes, five stops.

**Where this comes from.** The flow is adapted from the ai-pricing-strategy skill by Nayan Kanaparthi, so it works for any product: an app, a service, a physical product, a marketplace, or AI. The business model on one slide and "your biggest competitor may be inertia" are from Adam Weinroth's Marketing Fundamentals and Category Creation talks.

## The data (`pricing`)

```json
{"framing_ok": false, "job": {"text": "", "label": ""}, "student_guess": {"text": "", "label": "your words"},
 "searched": ["the searches you ran"],
 "alternatives": [{"name": "", "kind": "", "cost": "", "quality": "", "label": ""}],
 "competitors": [{"name": "", "link": "", "checked": true, "price": "$12 a month", "price_seen": "Pro: $12 a month, billed monthly",
                  "price_source": "", "price_date": "", "kind": ""}],
 "doing_nothing": {"what": "", "cost": "", "label": ""},
 "value": {"low": "$20", "base": "", "high": "", "per": "", "label": "AI's guess, to test", "basis": "time saved",
           "spend_now": {"text": "", "label": ""},
           "working": {"low": "1 hour x $20 = $20", "base": "", "high": ""}, "assumptions": [{"text": "", "label": ""}]},
 "compressors": [{"factor": "", "impact": "low, medium or high", "label": ""}], "lifters": [], "segments": [{"name": "", "wtp": "", "buying": "", "label": ""}],
 "model": {"name": "", "why": ""},
 "range": {"low": 0, "high": 0, "currency": "USD", "unit": "per letter", "label": "AI's guess, to test", "why": "", "student_pick": ""},
 "tests": [{"test": "", "result": "", "label": ""}], "risks": [], "validate_first": [],
 "business_model": {"headline": "", "who_uses": {"text": "", "label": ""}, "who_buys": {}, "who_pays": {}, "how_sold": {}, "fits": {}},
 "confirmed": false}
```

Every line that states a fact carries its label (rules.md), with `link`, `source` and `checked` when a page says it: the job, each alternative, doing nothing, each pull up or down, each segment, each value assumption, each stress test and the five business-model boxes. A card fee or a hosting price in a stress test is a fact from a page: label it, with its link. Risks and what to test first state a figure only when a labelled fact holds it. A legal rule, a deadline or a fee is written as its page writes it, with the link. `price` holds only the price the page states, in its words and with its unit (a number, or free), or exactly "no public price", and `price_seen` the words around it on the page: the script checks every number and unit in `price` is there. Add `price_note` only when there is more: what the page also says (other plans, "priced by ZIP code") labelled from the checked sources with its link, or what you worked out (a weekly cost) labelled AI's guess. A price read on a page that isn't the competitor's own (a review, a news story) needs `price_page_date`, the date that page shows, or "no date shown"; the page and the deck say where it came from. A product whose page won't open (try the browser tool first) is listed with `checked` false and `price` "not checked": it is shown, marked, and not counted. There is no pricing box in `business_model`: the page writes it from `range`, `model` and the student's pick, so it always matches them. A price in who uses, buys or pays (or in how it's sold) must agree with that box: inside the range, the pick, or the range itself. When the student's own answer names another price ("at maybe $59 to $79" beside a $49 to $69 range), the script names both: ask which is right, in one question, and save their answer where it belongs (the range or the pick, or the box in their words), or leave the figure out of the box and keep the words about who it is.

## Five rules for this option

1. **A range and a model, never one confident number.** The script refuses a range whose low and high are the same.
2. **Never skip what they'll actually pay** (step 4), even when time is short.
3. **Push back on hoped-for advantages.** "We'll have better data" or "people will love it" is not a difference today. Say so kindly, once, and ask what is true now.
4. **Price from value, not from competitors or from cost.** Competitors' prices are a check; cost sets the floor, not the price.
5. **Every number names its assumption.** Use the student's numbers first (`your words`); your estimates are `AI's guess, to test`.

## 1. Honest framing (stop 1)

Say this first, then stop: "This gives you a price range and a pricing model, plus the risks and what to test first. It can't give you one confident price: that takes real customers, in money questions, a test price, or people paying. The job is to make your pricing call one you can defend, not to make it for you. About 15 minutes." **"OK to go on?"** Save `framing_ok` true.

## 2. The job (stop 2)

Propose, from what Launch has: "Your customer is trying to <job> in order to <outcome>, without <pain>." Say who uses it, who buys it and who pays. If those are different people, say plainly that it will pull the price down, because the one paying isn't the one who feels the pain. Stop: **"Is that the job? Change any part."** Save `job`.

## 3. Competitors and the other options (stop 3)

Search the web and open every page you use. **Link the page that keeps the words:** a quote, price or fact links to the single review, post, thread or listing it comes from, or the organisation's own page, never a numbered, sorted or offset page of a list or feed (`?page=2`, `/page/3`, `?sort=newest`, `?offset=20`), whose items move as new ones arrive. On most review sites and forums the review's or post's date, title or "share" link opens its own page. The save refuses a list page. Start with what is made for exactly this job, since that is what an investor will ask about: the job's own words plus "tool", "app" or "service"; "free" plus the job; the job plus "template" or "generator"; the job plus the student's area; and news or reviews about tools for it (a story names tools a search misses). Save each search in `searched`. Find 5 to 8 opened `competitors`: products that do the same job directly, free ones included, and other ways people get it done. For each: `name`, `link`, `checked`, `price` as the page states it (or "no public price"), `price_source` (the pricing page's link), `price_date` (today) and `kind` (direct competitor, another way to do it, hire someone, free or open tools). Then `doing_nothing`: what they keep doing today, and what that costs them. Adam's warning: inertia may be the biggest competitor.

Also fill `alternatives`, what they'd do if this didn't exist, with what each costs them in money, time and hassle, and how it compares: do it themselves (with general tools, or an AI chat tool for software), hire someone (a real hourly rate from a page you opened), free or open tools, and doing nothing. Mark the most threatening one.

Save the competitors, the alternatives, doing nothing and `searched` together: the searches are checked in this save, not at the end. The save prints `CHECK FIRST`: run the fresh check (rules.md), then save again; it corrects a price the page states differently and marks one it doesn't show. Say in one line what changed. Then show both as short tables. Stop: **"Anything missing, or wrong?"** Apply and save.

## 4. What they'd pay, value, then what they'll actually pay (stop 4, two questions)

Ask first, and save the answer as said in `student_guess`: **"What do you think they would pay for this, and how often? A guess is fine, and so is I don't know yet."**

**Value against the next best option**, not in a vacuum: time saved x a real hourly rate, money saved, money made, risk avoided. Only the gap over the next best option counts. Ask first: **"Do they pay for this job today, and how much? (a service, a product, a fee)"** If they do, the product replaces money already spent: `basis` is "replaces spending", `spend_now` is that money as a labelled fact (their words, an interview count or a page), and the base value starts from it ("$15 a week + 1 hour x $16 = $31"). Otherwise `basis` is "time saved", "money saved", "money made" or "risk avoided". Then ask: **"Compared with <next best option>, how much time or money does this save them? Your best guess is fine."** Then give `value` low, base and high, `per` customer, use or year, its `label`, and in `working` the sum behind each one ("2 hours x $45 = $90"; the script checks it), each number in it from an assumption below. A rate from a page applies to the people it covers (a household income is not one person's pay).

**What they'll actually pay** is lower than the value. Go through every one of these and score its pull as low, medium or high:
- pulling it down (`compressors`): nobody knows the name yet, no proof or reviews; the one paying isn't the one who benefits; a slow way of buying; the effort of switching; a "good enough" option from step 3; a free option; they don't know they need it yet;
- holding it up (`lifters`): a clear difference that's real today; something urgent or required; trust that carries over (the founder, a partner); a recent event that makes it pressing.

Early and unknown, people pay about 20 to 40% of the value; with some trust, 40 to 60%. That share is for time saved and the like. **When it replaces spending,** price against what they pay now instead: a little under it to switch them, about the same when yours saves time on top, more only for a clear difference. Name 2 or 3 `segments`, groups that would pay differently, with how they buy (on their own, with some help, through a sales conversation).

## 5. Model, range, tests and the business model on one slide (stop 5)

**Pick the model from how they buy and what one more customer costs you:** one-off or per unit (needed once, or a physical product: the price must leave a margin after making, shipping and payment fees); subscription (value every month, low cost per user); per seat (value grows with each person on a team); by use (cost and value rise with use, and buyers accept a bill that varies); tiers (segments that differ); a commission (a marketplace); by result only if results are easy to measure and both sides agree who caused them.

**The range** comes from what they'll actually pay, then checked against step 3's prices. Give `range` low and high with currency and unit, its label and a one-line `why`; a fee or rule in it is stated with the condition its page gives (up to which amount, for whom).

**Stress tests**, each in one line in `tests`, each labelled: the cost floor (the lowest price that still covers one more customer, including a heavy user at 10 times the average); a competitor at half the price; who would game this price; and could they raise it 20% in 18 months.

Then `risks` (the top 3), `validate_first` (what to test first with real customers, in order, such as asking 10 people to pay a set price before they see it), and the **business model on one slide** (Adam): a one-line `headline` and six boxes: who uses it, who buys it, who pays (when one person does all three, save the same words, with the same label, in each: the page and slide 5 draw them as one box, "Who uses it, buys it and pays", so never reword the student's answer to make the boxes differ), how it's sold (direct, a partner, a reseller or a licence), the pricing (written by the page from the range and the pick), and how it fits the way they already buy. "Fits" names a real habit, labelled: a fee they already pay with its page, or AI's guess.

Save, show the range, the model, the tests and the one-slide business model. Stop: **"Here's the range and the model. Which price would you test first? Or change anything."** Save in `student_pick` only the price they chose, with its unit ("$65 a week"), never the yes, no or other words around it. If the reply names no price ("yes", "I don't know yet"), ask again, one question: **"Which price would you test first? Name one."** Then save it and `confirmed` true. The range stays a range; the business model and deck slide 5 show both the range and their pick. Then end as in rules.md, "Ending every option": if the deck was agreed before this, the save names the slides to redo.
