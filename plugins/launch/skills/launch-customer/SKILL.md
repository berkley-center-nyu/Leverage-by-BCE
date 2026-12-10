---
name: launch-customer
description: This skill should be used when a student types "/launch-customer", or says "who is my ideal customer", "build my customer profile", "ICP", "where do my customers hang out" or "build a pipeline of customers". Part of the Launch kit (Berkley Center for Entrepreneurship, NYU Stern). It asks once where the first customers are, builds an ideal customer profile from the Discover interviews (counts, people as roles) and pages it opens, with who uses, buys and pays, asks what would stop them buying and which pillar each objection points to, then offers a list of places to reach them this week, led by places in their area or where they gather online, each re-checked by a fresh checker. No individual's contact details.
---

# /launch-customer: the ideal customer profile

**First.** Read `<plugin root>/shared/rules.md` if you haven't in this chat (plugin root: `<this skill's base directory>/../../`), then follow its "Starting an option". Read `launch.json` (`read`, `questions`, `area`, and `public`, `brand` and `pricing` if done) and, read only, `discovery.json`'s `interviews`, `problems` and `interview_plan.where`. About 10 minutes, three stops (four with the list, one more if `area` is empty). The questions on who uses, buys and pays, and what would stop them buying, are from Adam Weinroth's Marketing Fundamentals and Category Creation talks.

## The data (`customer`)

```json
{"interviews": {"count": 3, "roles": ["Graduate student, moved out in May"]},
 "moment": {"text": "", "label": ""},
 "who": [{"text": "", "label": ""}], "gathers": [], "reads": [], "money": [],
 "uses": {"text": "", "label": ""}, "buys": {"text": "", "label": "", "to_find_out": ""}, "pays": {"text": "", "label": ""}, "same_person_note": "",
 "objections": [{"text": "", "label": "", "pillar": "your story"}], "objections_searched": [{"where": "", "query": ""}],
 "confirmed": false,
 "list": {"asked": "", "kind": "people or businesses",
          "searched": [{"for": "", "query": ""}],
          "places": [{"name": "", "type": "community", "where": "online", "scope": "online", "link": "", "checked": true, "fit": "in the moment",
                      "seen": "", "active": "2026-11-12", "active_seen": "", "active_link": "", "why": "", "reach": "post", "reach_seen": "New post"}],
          "fewer": {}}}
```

The area is not here: it is the top-level `area` (rules.md), shared by every option.

## 0. Where the first customers are (only when `area` is empty)

Stop: **"Where are your first customers? A city or neighbourhood, and any places you'd go first (a campus, the buildings or shops you know), or an online place. Or say not known yet."** Save it in the top-level `area`, in their words: `{"text": "<their words>", "kind": "place", "online" or "not known yet", "label": "your words"}`. Never pick it for them. If `area` is set already, say it in one line ("Starting from <area>, as you said.") and don't ask again.

## 1. The profile (stop 1)

Start from what the student has: Discover's interviews as counts with people as roles, copied with their label and refs from `launch_page.py counts` (sample interviews, made up for practice, are labelled `from sample interviews (made up)` and the profile says so), the problem's checked sources, Build's user, or the five quick questions. Then search the web to fill in, opening every page you use:

- **The moment** (`moment`): when they need this, and what just happened to them (from the interviews, Discover or the quick questions). Everything below aims at people in that moment, not everyone in the wider group.
- **Who they are** (`who`): age range, situation, interests. An age range or income only when a page you opened gives it, for this group.
- **Where they gather** (`gathers`): forums, groups, places, events, in the area first; and **what they read and follow** (`reads`): publications, newsletters, channels.
- **What they spend or earn** (`money`): only where a source or the student gives it, never a guess; when the source covers a wider group, the text names that group. Leave it empty otherwise and say so.
- **Who uses it, who buys it, who pays** (`uses`, `buys`, `pays`): if they're different people, each needs convincing in a different way, so say it plainly in `same_person_note`. One person: say there is no one else to convince. When the student doesn't know yet, keep their "not known yet" and add `to_find_out`: the one question that settles it, to ask the first people they reach this week (for example, "Who would pay for this: you, or someone else?"). The script refuses a "not known" with no question, and the page shows it under the answer.

For a business customer, "who they are" is the kind of company (size, industry, the role that feels the problem) and the person who signs.

Save. A save with a web fact prints `CHECK FIRST`: run the fresh check (rules.md), save again, and say in one line what it corrected or marked. Then send the profile as a short list, each fact with its label and source name. Stop: **"Is this who you mean? Change anything, or say yes."** Apply changes; save `confirmed` true.

## 2. What would stop them buying (stop 2)

Adam's test is to ask the customer "What would stop you from buying this?" before they're polite enough to sugarcoat it (for some products, swap buying for recommending, prescribing or funding). Ask the student: **"When you asked people, or when you imagine asking: what would stop them buying this?"** Add what the interviews already show (labelled `from your interviews`). With no interviews and nothing from the student, look where these customers complain before guessing. Before you search, one rule for every link: a quote, price or fact links to the single review, post, thread or listing it comes from, or the organisation's own page, never a numbered, sorted or offset page of a list or feed (`?page=2`, `/page/3`, `?sort=newest`, `?offset=20`), whose items move as new ones arrive. On most review sites and forums the review's or post's date, title or "share" link opens its own page. The save refuses a list page. Look in low-star reviews of the competitors or of what they use today, and forum threads about the problem. An objection found there is a fact `from the checked sources`, with its link (it gets the fresh check); save each search in `objections_searched` as `{"where", "query"}`. Then add at most two of your own, labelled `AI's guess, to test`. The script refuses objections that are all guesses with no search behind them. Then sort each objection by the part of the business it points to:

- "It's too expensive": **your story** (they don't see the value yet);
- "There's no budget for it": **your business model**;
- "It doesn't fit how we do things": **your go-to-market**;
- "Not right now": **timing, or a polite no**.

Save `objections`, each with its `pillar`, and show them as a table. Say in one line which pillar comes up most, as a count, without judging.

## 3. The customer list (stop 3, optional)

Stop: **"Do you want a list of places to find these customers?"** Save `asked`. On a no, end.

On a yes, search from `area` (stop 0 asked it), and save each search in `searched` as `{"for", "query"}`. For people, `for` covers all five: **the organisations that run or represent the place** where these customers are (a campus's councils and offices, a building's or neighbourhood's association, and their own sub-groups, such as one council per building), **groups and boards in the area**, **events in the next 7 days**, **where they post online**, and **the moment's own words** (what just happened to them, where they are when it does, with the area's own names). For businesses: the moment's own words, company types in the area, named companies, industry groups and events. The list is for reaching people this week, so look for places that are active now and that a founder can join, post in, go to or contact: local groups and boards, campus and neighbourhood organisations, upcoming events, the threads and groups where these people post now. For people: the threads, forums, groups, clubs, offices, meetups and organisations where these customers themselves talk or meet (`kind` "people"); publications only on top. For a business customer: kinds of company, and named companies with public pages (`kind` "businesses"). Open each page. Each place gets:
- `name`, `type` (community, organisation, event, publication, company type or company), `where` ("online", or the place), `link` (its own public page) and `checked`;
- `scope`: "local" (in or near `area`), "online", or "national" (a national body or one far from the area: it comes after the others, marked);
- `reach` and `reach_seen`, how the founder can reach it this week: "post" (a group or board they can join and post in), "attend" (an event in the next 7 days) or "contact" (the organisation's own contact form, inbox page or office hours; never a person's details), with the words on the page that show it ("New post", "Join group", "Contact us", the event's date and place). A guide page nobody can post on, attend or contact gets no reach: it is not a place to reach people;
- `fit`: "in the moment" when the page shows people at that moment, "wider group" otherwise; `seen`: the few words on the page that show who is there (a thread title, a group's description), 200 characters at most;
- `active`: the latest or next date the place shows, as YYYY-MM-DD, with `active_seen` (the words around it, day and month as shown). Open the events or posts page, not just the home page. When its own page shows no date, look for its latest dated sign of life elsewhere: its events or news page, its own social account, a news story that names it; give that page as `active_link` (the fresh check opens it too and looks for the place's name and the date). Only when none shows a date: exactly "no date shown". A page that wouldn't open (try the browser tool first): `checked` false and exactly "not checked"; it stays on the list, marked;
- `why` in one line, stating only what the page shows, as it shows it (a time printed beside one service belongs to that service).

Save; the save prints `CHECK FIRST`: run the fresh check, then save again (a place the page doesn't show goes to "not checked"). The script drops nothing for you but refuses an event already past, a place quiet for over a year, `attend` for an event more than 7 days away, and a number in `why` that isn't in `seen`. **The list leads with places the founder can reach this week:** opened, local or online, with a date of activity in the last 90 days (or meeting in the next 90), and a `reach`. Right after them come the places reachable this week whose pages show no recent date (the page says to ask whether they are active). Then the rest, national bodies, marked, and pages that didn't open.

**What a founder needs, and when the search finds less.** The aim is 4 places to reach this week (2 local when `area` is a place), 5 opened in all, 3 where they talk or meet and 2 that reach them in the moment. When the list falls short, the save names what is short. Search again for what is missing first. If it is still short once `searched` covers every kind, tell the student plainly what is short and what the search covered, and stop: **"Keep looking, or finish with these?"** On finish, save `fewer` as `{"decision": "finish with these", "said": "<their words>", "label": "your words"}`; the page shows what is short. A short list is never a dead end. Never an individual's contact details or personal profile: places and organisations only. If a group is private, link its public page and say how to ask to join (that is its reach). Show the list as a table, places to reach this week first, and say: "Read each place's rules before you post, and say you're a student founder."

Then end as in rules.md, "Ending every option": if the deck was agreed before this, the save names slide 6 to redo.
