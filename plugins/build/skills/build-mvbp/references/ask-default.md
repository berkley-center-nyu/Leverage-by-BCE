# The default ask, when the student doesn't know

Read only after "I don't know" at the ask (`/build-mvbp`, stop 2).

## The default for the picked type

Offer the default below for the picked type as AI's guess: "Then my guess is <ask in plain words>. Reply "yes" to use it, or "no"." If the default is the same as your draft, say "My draft already is the usual ask for this kind of feature." instead, and ask for yes or a change. A yes is their call. A no to that one question: save `waiting_on_student` "Decide your ask, then type /build-mvbp." and end with that line. Never loop.

| Picked type | Default ask (rung) | Mark act |
|---|---|---|
| `fake door` | `fake door click` | `clicked the button for what isn't built yet` |
| `pre-order` | `pre-order` | `placed a pre-order` |
| `concierge` | `booking a call` | `booked a time` |
| `real feature`, `Wizard of Oz` | `waitlist or email signup` | `gave an email to join the list` |
