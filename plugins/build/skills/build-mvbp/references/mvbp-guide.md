# The MVBP guide: candidates, the ask, the mark, the conditions

## 2. Drafting candidates

- **2 or 3, side by side.** Never one.
- **A flow, not a part:** steps a person goes through and finishes ("open the page, add one sample item, see what it makes, tap the ask"). A lone component gives no usable feedback.
- **Evidence:** at least one line. A firm basis is a "did" fact or something raised on their own; the page flags a candidate without one. With no interviews, every candidate is a weak basis: say once that the ask and the mark become the first real evidence.
- **What it tests:** the riskiest assumption still open, with its citation (from Discover the assumption, or the target or an AI guess when none covers it; from the student's answers, the answer it rests on or an AI guess).
- **Effort and value apart:** one line on build effort, one on what it would prove. Easy, visible parts first give false progress.
- **Type matches risk** (field values; with the student, say what the person sees):

| The risk | Types that test it |
|---|---|
| demand, or paying | `fake door` (a button for something not built yet), `pre-order`, `concierge` (done by hand for them) |
| quality, or trust | `real feature`, `Wizard of Oz` (done by hand behind the screen) |

- **Fits the class build time:** about 40 minutes, 8 build steps at most, sample data only. Cut until it fits, and list every cut.
- **Its own form** (`form`): what this MVBP has to be, which picks the run kit (what the MVBP needs decides the setup). A phone-app idea whose MVBP is a sign-up page is a `page`.

| The option's form | The MVBP's form can be |
|---|---|
| any but a physical product | `page` |
| mobile app | `page` or `phone app` |
| browser extension | `page` or `extension` |
| physical product | `page + 3D model` only |

  The kind comes first: a website or an agent takes `page`, a physical product `page + 3D model`.
- **No scoring method decides** (RICE, ICE, Kano): the evidence on the page is what to weigh, and the pick is theirs. Hardware and large data or model training: as rules.md (rule 12) says, with the referral.

## 3. The ask and the mark

- One ask from the ladder (section 5) that fits the candidate, strength copied word for word, `takes_money` false. Its rung says what kind of act it is; its text is the button's or the line's own plain words ("Save this plan"), with no emoji or symbol to tap.
- **The honest message:** a button for something not built yet, a pre-order and any money rung say right after the click that it isn't there yet ("This isn't built yet.", "Reservations aren't open yet."), never that anything happened. The ask and the message say only what the person gets on screen: never that something is sent, a reminder or a charge, unless the counting add-on's form keeps their contact (a charge never). No money is taken in Session 2.
- **The mark** counts one act from the ladder's last column for the rung, or `finished the core flow` or `came back and used it again`. `metric` describes it in plain words, a present-tense verb phrase that reads after "people who see it" ("give an email to join the list"). A threshold, out of how many will see it (`out_of`), and a date. Never a count alone, never saying, liking or rating. Locked in `build-lock.json` with the rung, handed to Launch.
- **The date and Launch.** The renderer prints the Launch date at the first MVBP save. Most marks count once the MVBP can go live, so draft the date after Launch (a date on or before it: `early-mark.md`). A page on localhost can't count other people: never draft a mark that only the student's own browser could count.

## 4. Aulet's three conditions

Aulet's Step 22: the smallest set of functions that tests three things at once. Until a buyer pays, it is a test of the MVBP, and the page says so.

| Condition | In Build | What would meet it (example) |
|---|---|---|
| The customer gets value | not yet | "<The user> uses <the MVBP> to <get their job done>." |
| The buyer pays more than zero | always not yet | "<The buyer> pays for <what the MVBP does>." (Session 3) |
| A feedback loop starts | not yet | "Signups leave an email to follow up with." |

"Met" cites only `use` citations from after the first check round, by someone not close to the student: for value, `finished the core flow` or `came back and used it again`; for feedback, any mark act. Interview facts predate the MVBP and never meet one. In Build this is rare.

## 5. The signal ladder

`ask.strength` is the strength text, word for word. Sources: Strategyzer's evidence scale (2026), Morwitz on stated intentions, Learning Loop on clicks for features not built yet, Vohra on waitlists, a Kickstarter post on deposits, Unusual VC on commitment currencies, Pear VC on paid pilots. `finished the core flow` and `came back and used it again` fit any rung. The rung says what kind of act the ask is; the ask's own words are the student's ("Save this plan").

<!-- The ladder: tools/gen_docs.py writes this table from render_page.py (LADDER, ACTS_FOR_RUNG). -->
| `rung` | Strength (`ask.strength`, word for word) | Acts the mark can count |
|---|---|---|
| `compliment` | Level 1 of 5: people say something. Never counts as success. | none: never counts |
| `reaction to a demo` | Level 2 of 5: people react to a demo or a mockup. Never counts as success. | none: never counts |
| `fake door click` | A click on something not built yet. Some people click only to see what it is, so a click shows less than a signup. | `clicked the button for what isn't built yet` |
| `waitlist or email signup` | Level 3 of 5: a small act. In one report about 3 in 100 waitlist signups later paid. | `gave an email to join the list` |
| `booking a call` | Level 3 of 5: a small act that costs the person time. | `booked a time` |
| `intro to a boss or peer` | Costs the person some reputation. The sources give it no level. | `introduced someone they work with` |
| `letter of intent` | Level 4 of 5. Sources disagree on how much it shows. | `signed a letter of intent` |
| `small refundable deposit` | A deposit button with no money taken yet. A paid, refundable deposit shows far more than an email signup, in one report. | `placed a pre-order`; `paid a deposit` |
| `pre-order` | A pre-order button with no money taken yet: less than a paid pre-order, which is level 4 of 5. | `placed a pre-order` |
| `paid pilot` | A pilot request with no money taken yet. One source says a person who won't pay for a pilot rarely pays later. | `paid` |
| `real purchase` | A buy button with no money taken yet: less than a real purchase, which is level 5 of 5. | `paid` |
<!-- End of the ladder. -->

Say the rung in plain words ("a click on something not built yet"). Ten compliments are still compliments. The waitlist and deposit figures are self-reported: say "in one report". Report an ask against how many saw it.
