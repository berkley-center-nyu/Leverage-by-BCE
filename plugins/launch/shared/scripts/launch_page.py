#!/usr/bin/env python3
"""Launch's page script: keeps launch.json and builds launch.html (and the deck files) from it.

Run it in the student's idea folder, always as a command, never imported:

    python3 launch_page.py start     reads discovery.json and build.json (never changes them), writes launch.json
    python3 launch_page.py save      checks launch-work/next.json, then puts it in launch.json and rebuilds the pages
    python3 launch_page.py page      rebuilds the pages from launch.json
    python3 launch_page.py status    where the student is, and the menu
    python3 launch_page.py site      copies product/'s web files into launch-site/, then checks what a stranger would meet
    python3 launch_page.py counts    the interview counts, with the refs a fact "from your interviews" cites
    python3 launch_page.py claims    lists the web facts in launch-work/next.json that need a fresh check (claims.json)

What it checks is small on purpose: structure, labels, links present, no em dashes, no personal contact details in
lists, interview counts against Discover, and the few lines the contract fixes (5 money sources the student can apply
to, each read against them rule by rule, 5 to 8 competitors, a price range never one number). A list the search can't
fill ends on the student's call, never in a dead end. Line spacing is read from each typeface's own letters.
Every web fact gets a fresh check before it is saved: a checker in a fresh context re-opens its page and the save applies the verdicts (holds, corrected, marked not checked, dropped). A number on a
saved item needs a link or a label, and every label shows as a chip. What is written in a save is checked in that
save; what is complete is checked when the option is done. When an option is done or the name changes, earlier work that now points the wrong way goes back
for a redo. A refusal changes nothing and says the way out. Python standard library only.

Since 0.2.1: interviews marked as made up keep their own label everywhere and never pass as real in anything public; a
slide headline's figure agrees with its points, and a saving is worked out from saved numbers; an AI's guess shows
what it was based on, never a source; "apply now" means a round open today; the fresh check never loops (quotes match
however they are spaced or split, a renamed source is checked again, and a verdict refused twice is saved as "not
checked: couldn't confirm"); and the domain part says in plain words what a domain is and what happens after buying one.

Built for the Berkley Center for Entrepreneurship by Nayan Kanaparthi. Launch 0.2.1, Session 3 of AI Build Lab for
Founders, part of Leverage by BCE.
"""
import ast
import base64
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import look as lookcheck  # noqa: E402
import postkit  # noqa: E402

VERSION = "0.2.1"
TODAY = os.environ.get("LAUNCH_TODAY") or datetime.date.today().isoformat()   # the tests fix the date
OPTIONS = ["public", "brand", "deck", "customer", "pricing"]
# The menu's order: each option draws only on the ones above it, so going down the list never sends work back.
MENU = ["brand", "customer", "pricing", "public", "deck"]
# Another option's work this one is written from. When that option is done after this one, this one is redone.
OPTION_DEPENDS = {"public": ["brand"]}
NAMES = {"public": ("Make it public", "/launch-public", "A domain, your app online, LinkedIn and Instagram, Shopify if you sell something physical, a smoke test."),
         "brand": ("Branding guide", "/launch-brand", "Your name, a look in two options, your story in three lengths, and a one-page guide."),
         "deck": ("Pitch deck", "/launch-deck", "Ten slides, one at a time, then the kind of money that fits and 5 places to get it, if you want them."),
         "customer": ("Ideal customer", "/launch-customer", "Where your first customers are and who they are, then places to reach them this week, if you want them."),
         "pricing": ("Pricing and competitors", "/launch-pricing", "A price range and model, the competitors with their prices, and your business model on one slide.")}
STATES = ["not started", "running", "done"]
SAMPLE_LABEL = "from sample interviews (made up)"
LABELS = ["your words", "your words, not checked", "from your interviews", SAMPLE_LABEL, "from the checked sources",
          "from your Launch work", "AI's guess, to test", "not checked"]
INTERVIEW_LABELS = ("from your interviews", SAMPLE_LABEL)
GUESS = "AI's guess, to test"
# Interviews made up for practice: Discover's "Sample note" marking (on a note in interviews/ or on a fact's quote), or
# a sample flag in its data. Every fact drawn from them carries SAMPLE_LABEL, and a line that isn't a labelled fact
# (a post, an image's words, speaker notes) draws on them only when it says so in its own words (says_sample).
SAMPLE_MARK = re.compile(r"^\W*sample (?:note|interview)s?\b|made[- ]up for (?:this|an?|the) (?:example|exercise|practice|class)"
                         r"|\bnot a real interview\b", re.I)
# Saying so means saying it of the interviews: Discover's own term ("sample interviews", "sample notes"), or a made-up
# word said of the interviews, the people in them or what came from them ("made-up interviews", "interviews (made up)",
# "these numbers are not real"). The same words in another sense say nothing: "a free sample", "sample cups", "a sample
# of 10", "we made up our minds", "made up the difference", "made up a third of buyers", "made-up interview questions".
_SAMPLE_NOUN = r"(?:interview(?:s|ees?)?|conversations?|notes?|respondents?)"
_MADE_OF = (r"(?:interview(?:s|ees?)?|conversations?|chats?|notes?|respondents?|answers?|responses?|people|persons?|customers?|"
            r"users?|students?|quotes?|data|figures?|numbers?|results?|findings?|stats?|statistics|counts?|samples?)")
_KIND = (r"(?:(?:sample|practi[cs]e|customer|user|discovery|research|class|example|mock|test|demo|student|problem|market|founder|"
         r"interview)\s+){0,2}")
_FAKE = r"(?:made[\s\-\u2010\u2011]*up|fictional|fictitious|imaginary|invented|pretend|not\s+real)"
_HEAD = (r"(?!\s+(?:questions?|guides?|scripts?|plans?|templates?|schedules?|slots?|forms?|tips|skills?|process|techniques?|"
         r"methods?|times?|invites?|requests?|links?)\b)")
_SAID_AFTER = (r"\s*[,(:\[\u2013\u2014-]?\s*(?:(?:which|that|here|there|they|these|those|it|all|both|each|were|are|is|was|have|has|"
               r"had|been|being|entirely|completely|wholly|fully|just|only|also|still)\s+){0,4}")
_SAID_IS = (r"[^.!?;:\n]{0,60}?\b(?:are|is|were|was|been)\s+(?:(?:all|both|entirely|completely|wholly|fully|just|only|also|still)\s+)?"
            r"(?:(?:practi[cs]e\s+)?samples?,?\s+)?")
_FAKE_ENDS = (r"(?=\s*(?:$|[).,;:!?\]\"'\u2019\u201d\u2013\u2014-]|for\s+(?:(?:this|that|an?|the|our|my|your)\s+)?(?:practi[cs]e|examples?|"
              r"exercises?|class|course|demo|demonstration|workshop|lesson|assignment|session|illustration|training|post|homework)\b|"
              r"by\s+(?:me|us|AI|Claude|the AI|an AI)\b|to\s+practi[cs]e\b|as\s+(?:an?\s+)?(?:examples?|exercises?|practi[cs]e)\b))")
SAMPLE_SAYS = re.compile(rf"\bsample\s+{_KIND}{_SAMPLE_NOUN}\b{_HEAD}"
                         rf"|\b{_FAKE}\s+{_KIND}{_MADE_OF}\b{_HEAD}"
                         rf"|\b{_MADE_OF}\b{_SAID_AFTER}{_FAKE}{_FAKE_ENDS}"
                         rf"|\b{_MADE_OF}\b{_SAID_IS}{_FAKE}{_FAKE_ENDS}", re.I)


def says_sample(t):
    """The words in t say that the interviews (or what came from them) are samples, made up: never "sample" or "made up"
    in another sense."""
    return bool(SAMPLE_SAYS.search(re.sub(r"n[\u2019']t\b", " not", t or "")))


# Words that say people were interviewed (a claim about what happened, not a plan to interview next week).
INTERVIEW_WORDS = re.compile(r"\binterviewed\b|\binterviewees?\b|\b(?:in|from|across)\s+(?:our|my|the|these|those|all|\d+)\s+(?:\w+\s+)?interviews\b|"
                             r"\b(?:talked|spoke|spoken)\s+(?:to|with)\b|\b(?:we|I)\s+asked\b|\btold\s+(?:us|me)\b|\bsurveyed\b", re.I)
QUESTIONS = ["What is it?", "Who is it for?", "What problem does it solve for them?",
             "What do they do about it today?", "What does that cost them today (time, money or hassle)?"]
KAWASAKI = ["Title", "Problem or opportunity", "Value proposition", "Underlying magic", "Business model",
            "Go-to-market plan", "Competitive analysis", "Management team", "Financial projections and key metrics",
            "Status, timeline and use of funds"]
PILLARS = ["your story", "your business model", "your go-to-market", "timing, or a polite no"]
STORY_PARTS = ["The problem", "Who has it", "What they do today", "What we do", "Why us", "Proof", "What's next"]
GRADES = [("relevant", "Is it relevant to your buyer?"), ("valuable", "Does it feel valuable to them?"),
          ("explore", "Would they want to explore it further?"), ("true", "Is it true to your business?")]
ALT_KINDS = ["direct competitor", "another way to do it", "do it yourself", "hire someone", "free or open tools", "doing nothing"]
# The deck slides that draw on another option. When that option is done (again), the script un-agrees them for a redraft.
DEPENDS = {1: ["brand", "public"], 3: ["pricing"], 4: ["public"], 5: ["pricing"], 6: ["customer", "public"], 7: ["pricing"],
           9: ["pricing"], 10: ["public"]}
BM_FACTS = ["who_uses", "who_buys", "who_pays", "how_sold", "fits"]
PLACE_TYPES = ["community", "organisation", "event", "publication", "company type", "company"]
GATHER_TYPES = {"community", "organisation", "event"}
NUM = r"\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve"
NUMS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
COUNT = re.compile(rf"\b({NUM})\s+(?:out\s+)?of\s+(?:the\s+|our\s+)?({NUM})\b|\ball\s+({NUM})\b", re.I)
STAGE_WORDS = re.compile(r"pre-?seed|seed|early|series [a-d]|first (?:check|round|money)|idea stage|stage|accelerat|incubat", re.I)
READY_DECISIONS = ["fix in Build first", "publish as is"]
# Ready check findings that would spend the first audience: posting waits for their fix, whatever the decision.
BLOCKS_POSTING = {"signup": "the signup keeps every email", "sample": "the page shows no sample wording",
                  "backend": "the page reaches its real backend and keeps every signup"}
# The checklist's fixed order; the script sorts it. "fix in Build" items are written by the script from the ready check.
CHECK_KINDS = ["domain", "put it online", "smoke test", "profiles", "posts", "shop", "other"]
CHECK_ORDER = ["fix in Build first", "domain", "put it online", "smoke test", "fix before posting", "profiles", "posts", "shop", "other"]
PLACE_FIT = ["in the moment", "wider group"]
NOT_KNOWN = re.compile(r"not known|don'?t know|not sure|not decided|undecided|no idea", re.I)
RANGE = re.compile(r"([$€£])?\s?(\d[\d,]*(?:\.\d+)?)\s?(?:to|-|and)\s?([$€£])?\s?(\d[\d,]*(?:\.\d+)?)\s?(dollars?\b|usd\b|euros?\b|pounds?\b|%)?", re.I)
MONEY = re.compile(r"([$€£])\s?(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?)\s?(?:dollars?|usd|euros?|pounds?)\b|(\d+(?:\.\d+)?)\s?%", re.I)
PLACEHOLDER = re.compile(r"<[^<>\n]{2,80}>|\[(?:your|add|insert|link|url|address|name)[^\]\n]{0,60}\]", re.I)
THE_STUDENT = re.compile(r"\bthe student\b", re.I)
ADDRESS = "{address}"     # written in posts, about and bio where the web address goes; the page fills it in
KEYS = ["kit_version", "created", "updated", "start", "name", "old_names", "read", "questions", "options", "waiting_on_student",
        "area", "public", "brand", "deck", "customer", "pricing", "log"]
# Where the first customers are: asked once (by /launch-customer when it isn't known) and shared by every option.
AREA_KINDS = ["place", "online", "not known yet"]
# The customer list: where a place is, and how the founder can reach it this week.
PLACE_SCOPES = ["local", "online", "national"]
REACH = {"post": "post there", "attend": "go to it", "contact": "contact the organisation"}
LEAD_DAYS = 90          # a place leads the list when it shows activity within this many days
# The kinds of money the deck's list can look for, each with its plain line. The student picks one.
MONEY_KINDS = {
    "angels": "people who invest their own money in very early companies; Launch lists angel groups and networks, never a person",
    "accelerators and incubators": "programmes that give coaching, a place to work and sometimes a small check, often for a share",
    "grants and competitions": "money you don't pay back, won by applying or pitching",
    "small business loans and community lenders": "money you borrow and repay; community lenders and microloans lend to new and local businesses",
    "industry programmes": "help for one industry, such as kitchen incubators for food or makerspaces for hardware",
    "venture funds": "firms that invest for a share in companies that could grow very large, very fast"}
# Who the student is, as an application asks it: saved once, before the search, and every money source is read against
# it rule by rule. A source counts toward the five only when the student meets every rule its page states today.
APPLICANT_STAGES = ["an idea, nothing running yet", "running, no sales yet", "selling"]
APPLICANT_SELLS = ["a service", "a physical product", "software or an app", "food", "something else"]
APPLICANT_KEYS = ["what", "sells", "stage", "registered", "where", "school"]
RULE_ABOUT = ["place", "school or who", "stage", "kind of business", "membership or fee", "other"]
MEETS = ["yes", "after a step", "no"]
# What ties a source to this product, and the words on its page that show the tie.
TIES = {"same field": "sector_seen", "a business like this one": "portfolio_seen", "this place": "stage_seen", "this school": "stage_seen"}
MONEY_TARGET = 5
MONEY_SEARCHES = ["the student's school", "the student's city or area", "the product's field", "lists of this kind"]
# A source opened and not kept is recorded with the page's words that rule the student out, so the page shows why
# (and when it could fit), and the fresh check confirms the reason: a wrong "no" would hide a source the student has.
RULED_ABOUT = RULE_ABOUT + ["deadline or round"]
# The applicant facts the search starts from: only the student can give them, so "not known" is never an answer.
APPLICANT_ASKED = {"school": "Which school do you go to, if any? (\"none\" is an answer)",
                   "where": "Which city or area are you starting in?",
                   "registered": "Is there a registered business yet (an LLC or similar)? Yes or no."}
FEWER = "finish with these"
# The customer list's searches, so a short list says plainly what was looked for.
LIST_SEARCHES = {"people": ["the moment's own words", "groups and boards in the area", "organisations that run or represent the place",
                            "events in the next 7 days", "where they post online"],
                 "businesses": ["the moment's own words", "company types in the area", "named companies", "industry groups and events"]}
LIST_TARGETS = {"lead": 4, "local": 2, "opened": 5, "meet": 3, "moment": 2}
# The fresh check: verdicts a checker in a fresh context gives each claim, and how long a check may be reused.
VERDICTS = ["holds", "fix", "not on page", "wouldn't open"]
CHECKERS = ["a fresh checker", "a separate pass"]
FRESH_REUSE_DAYS = 30
OLD_DAYS = 365          # evidence older than this shows its date as old
EM_DASH = chr(0x2014)  # the long dash, written as a number so this file has none
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# A phone number: 10 to 14 digits in the shapes phones are written in ("(212) 555-0147", "+44 20 7946 0958").
PHONE = re.compile(r"(?<![\w-])(?:\+\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)\s?|\d{2,4}[\s.-]?)\d{3,4}[\s.-]?\d{3,4}(?![\w-])")
# Dates and times are never phone numbers: they are taken out before the phone check ("2026-11-12 10:30", "12/11/2026").
DATE_TIME = re.compile(r"\b\d{4}-\d{1,2}-\d{1,2}(?:[T ]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?\b"
                       r"|\b\d{1,2}[/.]\d{1,2}[/.]\d{2,4}\b|\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:[ap]\.?m\.?)?|\b(?:19|20)\d{2}\s*[-/]\s*(?:19|20)?\d{2}\b", re.I)
DOMAIN = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z]{2,})+$")
IG_HANDLE = re.compile(r"^[a-z0-9._]{1,30}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
EXIT = re.compile(r"\bIPO\b|exit strateg|\bexit slide\b|\b(?:get|be|being|getting) acquired\b", re.I)
CREDIT = "Built for the Berkley Center for Entrepreneurship by Nayan Kanaparthi"
PLAIN_LOOK = {"name": "Plain", "colours": [
    {"name": "white", "hex": "#FFFFFF", "role": "background"}, {"name": "ink", "hex": "#16191F", "role": "text"},
    {"name": "signal blue", "hex": "#2348C4", "role": "accent"}, {"name": "mist", "hex": "#E6EAF1", "role": "support"}],
    "type": [{"family": "InstrumentSans", "role": "everything"}]}
WORK = "launch-work"
# Deck numbers agree: a money, percent or time figure in a headline is one its points (or pricing's saved working) hold,
# and a derived claim (a saving, a payback) is the result of a sum worked out from saved numbers.
TIME_UNIT = r"seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|nights?|weeks?|months?|years?"
NUM_WORD = r"\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve"
TIME = re.compile(rf"\b({NUM_WORD})(?:\s*(?:to|-|and)\s*({NUM_WORD}))?[\s-]*({TIME_UNIT})\b", re.I)
DERIVED = re.compile(r"\bsav(?:e|es|ed|ing|ings)\b|\bpockets?\b|\bpays?\s+(?:for\s+)?itself\b|\bpay(?:s|ing)?\s*back\b|\bpayback\b|"
                     r"\bbreak(?:s|ing)?[\s-]even\b|\bcheaper by\b|\bearns? (?:it )?back\b", re.I)
WORK_CONSTANTS = {7.0, 12.0, 24.0, 30.0, 52.0, 60.0, 100.0, 365.0}   # a sum may turn days into weeks, months into years
# "Apply now" means open now: what a source's own page shows about its round.
ROUNDS = ["open now", "deadline", "closed", "none found"]
# Words that say applications are open. Each ends on a word boundary, so "closed" is never read as "close", and
# "open to" (who may apply) is not an open round.
OPEN_WORDS = re.compile(r"\bopen\b(?!\s+to\b)|\baccepting\b|\brolling\b|\bany ?time\b|\bapply now\b|"
                        r"\bapplications? (?:are |is )?(?:open|due|close)\b(?!\s+to\b)", re.I)
ROLLING_WORDS = re.compile(r"\brolling\b|\bany ?time\b|\byear[\s-]round\b|\bongoing\b|\bcontinuous(?:ly)?\b", re.I)
# Words that say the round is not open today: closed, ended, passed, paused, not (yet) open, or opening later. Any of
# them keeps a source out of "You can apply to these now", whatever round it was saved with.
NOT_OPEN_WORDS = re.compile(
    r"\bclosed\b|\bno longer\b|\bnot\s+(?:\w+\s+){0,2}?(?:open|accepting|taking|available)\b|"
    r"\b(?:isn|aren|wasn|weren|won|don|doesn|didn|hasn|haven)['’]?t\s+(?:\w+\s+){0,2}?(?:open|accepting|taking|available)\b|"
    r"\b(?:has|have|had|is|are|was|were)\s+(?:now\s+|already\s+)?(?:ended|passed|expired|finished)\b|(?<![-\w])ended\b|\bexpired\b|"
    r"\b(?:deadline|date|round|window|period|cycle|call)s?\s+(?:now\s+)?passed\b|\bpaused\b|\bon hold\b|\bsuspended\b|"
    r"\bwill\s+(?:re)?open\b|\breopen(?:s|ed|ing)?\b|\bopen(?:s|ing)?\s+(?:again|soon|later|next)\b|\bopens?\s+(?:in|on)\s+(?:the\s+)?"
    r"(?:spring|summer|fall|autumn|winter|early|late|mid)\b|\bcoming soon\b", re.I)
MONTH_RE = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
# A date as a page writes it is read by date_mentions (MENTION_FORMS, below): 2026-11-01, Friday, February 19(th)(, 2021
# or '21), 19 February 2021, 02/19/2021, February 2021, a month on its own, and a year from a term near it (Spring '21).
# Just before a date, words that make it the day the round opens ("opens January 5, 2027", "accepting applications
# from", "since"), not another date on the page ("the cohort starting").
OPENS_BEFORE = re.compile(r"(?:\b(?:re)?open(?:s|ed|ing)?\s+(?:again\s+)?|\b(?:applications?|accepting|accepted|apply)\s+(?:\w+\s+)?"
                          r"(?=starting|beginning|from))(?:on\s+|from\s+|in\s+|as of\s+|(?:starting|beginning)\s+(?:on\s+)?)?$|"
                          r"\bsince\s+$", re.I)
# Just before a date, words that make it the day applications close ("Apply by Friday,", "Deadline:", "close on", "are due",
# "open until"; never "hosted by" or "won't open until"): a closing date still ahead means the round is open, so the
# source isn't one to wait for.
CLOSES_BEFORE = re.compile(
    r"(?:\b(?:apply|submit|register|enter|nominate|applications?|entries|submissions?)\b(?:\s+[^\s.;!?]+){0,4}?\s+(?:by|before)"
    r"|\b(?:deadline|due|closes?|closing date)\b(?:\s+(?:is|on|at|date))?:?"
    r"|(?<!n't)(?<!not)(?<!n’t)\s(?:open|accepted|accepting\s+\w+)\s+until)(?:\s+[^\s.;!?]+){0,3}?\s*$", re.I)
# A year in a page's address ("/news/2025/...", "spring-2025-event"): a page dated to a year before this one is a story,
# post or event page about that year's round. It can't show whether a round is open today, so a round is never read on it.
ADDRESS_YEAR = re.compile(r"(?<!\d)20\d{2}(?!\d)")
# The fresh check never loops: a verdict refused this many times for the same source is saved as "not checked:
# couldn't confirm", and the option carries on.
MAX_REFUSALS = 2
PAGE_WORDS_MAX = 1500
# The registrars the domain part links to, for every name idea. The student buys; Launch never does.
REGISTRARS = (("Namecheap", "https://www.namecheap.com/domains/registration/results/?domain={}"),
              ("GoDaddy", "https://www.godaddy.com/domainsearch/find?domainToCheck={}"))


# ---------------- small helpers ----------------

def e(x):
    return html.escape(str(x if x is not None else ""), quote=True)


def refuse(problems, notes=()):
    print("REFUSED: nothing was saved and the page was not rebuilt. launch.json is exactly as it was.")
    for p in problems:
        print("- " + p)
    print("Way out: fix each line above in the data and run the same command again. If the student can't give what "
          "a line needs, say so plainly to them, leave that part empty and keep the option \"running\".")
    for n in notes:
        print(n)
    sys.exit(1)


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as err:
        refuse([f"{path} can't be read as JSON ({err}). Way out: write it again as one JSON object."])


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def text(x):
    return x.strip() if isinstance(x, str) else ""


def stop(x):
    """x as the end of a sentence: one full stop, never two. A saved answer may already end in one (or in ! ? or an
    ellipsis), so a template never adds its own stop after saved text without this."""
    t = text(x)
    return t if not t or re.search(r"[.!?\u2026][\"'\u201d\u2019)]*$", t) else t + "."


def clause(x):
    """x inside a sentence: a full stop it ends with is dropped (an ellipsis, ! or ? is kept), so saved text can be
    joined to more words ("near NYU." + " or online")."""
    return re.sub(r"(?<!\.)\.\s*$", "", text(x))


def is_link(x):
    return isinstance(x, str) and re.match(r"^https?://[^\s]+\.[^\s]+", x) is not None


# A quote, price or fact links to the page that keeps it: the single review, post, thread or listing, or the
# organisation's own page. A numbered, sorted or offset page of a list or feed moves as new items arrive, so the words
# a check saw there are on another page next week. These are the marks of one, on any site.
LIST_QUERY = re.compile(r"^(?:page|pg|paged|pagenum|page_?no|page_?number|offset|skip|start|limit|cursor|before|after|"
                        r"sort|sort_?by|sort_?order|order|order_?by|stars)$", re.I)
LIST_PATH = re.compile(r"/pages?[/-]\d+/?$|/page-\d+/?$|/(?:newest|latest|recent|top|hot|rising|controversial)/?$", re.I)
QUOTE_LINKS = ("link", "price_source", "stage_link", "portfolio_link", "sector_link", "round_link", "active_link", "aka_link")
QUOTE_HOLDERS = ("label", "checked", "text", "price", "seen", "price_seen", "stage_seen", "sector_seen", "portfolio_seen",
                 "round_seen", "active_seen", "reach_seen")     # an item that states something a page says


def list_page(link):
    """Why a link is a numbered, sorted or offset page of a list or feed, or "" when it isn't."""
    m = re.match(r"^https?://[^/?#]+([^?#]*)(?:\?([^#]*))?", link or "")
    if not m:
        return ""
    for part in (m.group(2) or "").split("&"):
        key = part.split("=", 1)[0]
        if key and LIST_QUERY.match(key):
            return f"its address has \"{part}\""
    hit = LIST_PATH.search(m.group(1) or "")
    return f"its address ends \"{hit.group(0)}\"" if hit else ""


def host(link):
    m = re.match(r"^https?://(?:www\.)?([^/?#]+)", link or "")
    return m.group(1) if m else link


def site_of(link):
    """The site a link is on, without its subdomain: shop.example.com and example.com are one site."""
    return ".".join(host(link or "").lower().split(".")[-2:])


def num(s):
    return float(s.replace(",", ""))


def amounts(s):
    """The money amounts and percentages in a line, as ("$", 5.0) or ("%", 40.0), so a figure can be traced."""
    out = set()
    for m in RANGE.finditer(s or ""):     # "35 to 60 dollars", "$5-$12", "20 to 40%": both ends are amounts
        if m.group(5) == "%":
            out |= {("%", num(m.group(2))), ("%", num(m.group(4)))}
        elif m.group(1) or m.group(3) or m.group(5):
            out |= {("$", num(m.group(2))), ("$", num(m.group(4)))}
    for m in MONEY.finditer(s or ""):
        if m.group(2):
            out.add(("$", num(m.group(2))))
        elif m.group(3):
            out.add(("$", num(m.group(3))))
        elif m.group(4):
            out.add(("%", num(m.group(4))))
    return out


def show_amount(a):
    v = int(a[1]) if a[1].is_integer() else a[1]
    return f"{v}%" if a[0] == "%" else f"${v}"


def arithmetic(working):
    """'2 hours x $45 = $90' -> (90.0, 90.0): what the left side works out to, and the number after the last =.
    None when the line isn't numbers joined by x, /, + or -."""
    if "=" not in working:
        return None
    left, right = working.rsplit("=", 1)
    res = re.search(r"\d[\d,]*(?:\.\d+)?", right)
    toks = re.findall(r"\d[\d,]*(?:\.\d+)?%?|(?<![A-Za-z])[x×*/÷+\-](?![A-Za-z])|[()]", left)
    pct = lambda t: f"({t[:-1].replace(',', '')}/100)" if t.endswith("%") else t.replace(",", "")
    expr = "".join({"x": "*", "×": "*", "÷": "/"}.get(t, pct(t)) for t in toks)
    if not res or not re.fullmatch(r"[\d.()]+(?:[*/+\-][\d.()]+)*", expr or "-"):
        return None
    try:
        node = ast.parse(expr, mode="eval")
        if not all(isinstance(n, (ast.Expression, ast.BinOp, ast.Constant, ast.Mult, ast.Div, ast.Add, ast.Sub)) for n in ast.walk(node)):
            return None
        return float(eval(compile(node, "<working>", "eval"), {"__builtins__": {}})), num(res.group(0))
    except (SyntaxError, ZeroDivisionError, ValueError):
        return None


MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


MONTH_NAMES = "January February March April May June July August September October November December".split()


def split_date(date):
    """A date as Launch saves it or asks for it, as (y, m, d), None where it is not given: 2026-11-01, 2026-11, 2026,
    or --11-01 and --11 for a day or month whose year a line doesn't give."""
    m = re.fullmatch(r"(\d{4}|-)-?(\d{2})?(?:-(\d{2}))?", text(date))
    if not m or (m.group(1) == "-" and not m.group(2)):
        return None
    return (None if m.group(1) == "-" else int(m.group(1)), int(m.group(2)) if m.group(2) else None, int(m.group(3)) if m.group(3) else None)


def date_in(words, date):
    """True when the words show the date as a page writes it (date_mentions): its day and month as numbers or by the
    month's name or abbreviation, with or without a weekday; a month and year for a date on the 1st ("November 2026
    issue"); or a relative date that lands on it ("3 days ago"). Its year must agree where the words show one: written
    (2021, '21) or from a term near the date ("Spring '21 ... Applications Due: Friday, February 19" is 2021-02-19).
    Where the words show no year, the day and month are all a page can show, so they are all that is asked. A year on
    its own (2021) is shown by any date, term or year in it, written either way, or by the plain number."""
    want = split_date(date)
    if not want:
        return False
    y, m, dd = want
    low = (words or "").lower()
    rel = re.search(r"\b(\d+|a|an|one)\s+(day|week|month)s?\s+ago\b|\b(yesterday|today)\b", low)
    if rel and y and m and dd:
        n = 1 if rel.group(1) in ("a", "an", "one") else int(rel.group(1) or 0)
        days = {"day": 1, "week": 7, "month": 30}.get(rel.group(2), 1) * n if rel.group(2) else (1 if rel.group(3) == "yesterday" else 0)
        slack = {"day": 1, "week": 7, "month": 31}.get(rel.group(2), 1)
        if abs((datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=days) - datetime.date(y, m, dd)).days) <= slack:
            return True
    for x in date_mentions(words):
        if x["kind"] != "date" or m is None:
            if (m is None or dd is None) and y in x["years"]:     # a year, or a month and year where the page shows only its year
                return True
            continue
        if x["m"] != m or (y is not None and x["y"] is not None and x["y"] != y):
            continue
        if dd is None or x["d"] == dd or (x["d"] is None and dd == 1 and x["y"] is not None):
            return True
    return m is None and y is not None and float(y) in page_values(words)


WEEKDAYS = r"(?:mon|tue|tues|wed|weds|thu|thur|thurs|fri|sat|sun)(?:day|sday|nesday|rsday|urday)?"
YEAR_2 = r"['’‘](\d{2})\b"
# A day or a day range after a month's name ("February 19", "Feb. 19th", "Dec 13-14"), with its year when written
# ("February 19, 2021", "Feb 19 '21"); and the same with the day first ("19 February 2021", "the 19th of Feb").
MENTION_FORMS = (
    ("ymd", re.compile(r"\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)")),
    ("ym", re.compile(r"\b(\d{4})-(\d{2})\b(?![-/.]\d)")),
    ("mdy", re.compile(rf"\b{MONTH_RE}\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?:\s*(?:-|–|to|through|and)\s*(\d{{1,2}})(?:st|nd|rd|th)?\b(?!:))?"
                       rf"(?:,?\s+(?:(\d{{4}})\b|{YEAR_2}))?", re.I)),
    ("dmy", re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?(?:\s*(?:-|–|to|and)\s*(\d{{1,2}})(?:st|nd|rd|th)?)?\s+(?:of\s+)?{MONTH_RE}\b\.?"
                       rf"(?:,?\s+(?:(\d{{4}})\b|{YEAR_2}))?", re.I)),
    ("num", re.compile(r"(?<![\d.])(\d{1,2})([/.-])(\d{1,2})\2(\d{4}|\d{2})\b(?![./]\d)")),
    ("my", re.compile(rf"\b{MONTH_RE}\.?,?\s+(?:(\d{{4}})\b|{YEAR_2})", re.I)),
    ("md", re.compile(r"(?<![\d/.,$€£])(\d{1,2})/(\d{1,2})(?![\d/])")),
    ("term", re.compile(rf"\b(spring|summer|fall|autumn|winter)(?:\s+(?:semester|term|quarter|session|cohort|round|intake|cycle))?"
                        rf"(?:\s+of)?\s*,?\s*(?:(\d{{4}})\b|{YEAR_2})", re.I)),
    ("ay", re.compile(r"(?<![\d$€£,.])((?:19|20)\d{2})\s*[-–/]\s*((?:19|20)?\d{2})(?![\d,])")),
    ("year", re.compile(r"(?<![\d$€£,.])((?:19|20)\d{2})(?![\d,]|\.\d)")),
    ("year2", re.compile(r"(?<![\w'’‘])['’‘](\d{2})(?![\w'’‘%])")),
    ("month", re.compile(rf"\b{MONTH_RE}\b\.?", re.I)))
# Before a month's name with no day, the words that make it a date ("due in February", "until mid-March"); without them
# only a capitalised name that is no other word counts ("Feb", "October"), never "may" or "march".
MONTH_CUE = re.compile(r"(?:\b(?:in|by|until|till|before|after|since|from|of|early|mid|late|end of|during|through|throughout)\s+(?:the\s+)?|mid-)$", re.I)
# A term with its year gives a date written without one its year: the twelve months the term's round falls in.
TERM_START = {"spring": 6, "summer": 9, "fall": 1, "autumn": 1, "winter": 4}


def year_2(v):
    y = 2000 + int(v)
    return y if y <= int(TODAY[:4]) + 10 else y - 100


def date_mentions(words):
    """Every date, term and year the words show, as pages write them. Each is {"said", "start", "end", "kind", "form",
    "y", "m", "d", "years", "alt"}: kind "date" (a day, a month and year, or a month on its own), "term" (Spring 2021,
    Spring '21, Fall 2025), "ay" (an academic year, 2020-21) or "year" (2021 or '21). A date whose year isn't written
    takes it from the nearest term or academic year before it (300 characters) or just after it (150), as the months
    that term's round falls in ("Spring '21 ... Friday, February 19" is 2021-02-19; "Spring 2027 ... November 15" is
    2026-11-15); with none, its year stays unknown (None). A numeric date both ways round (11/12) is read both ways,
    the second marked alt. A year and month written as numbers (2026-03) is a month; 2025-26 is an academic year."""
    out, rest = [], words or ""
    for form, rx in MENTION_FORMS:
        for mt in list(rx.finditer(rest)):
            g_ = mt.groups()
            found = []
            try:
                if form == "ymd":
                    found = [("date", int(g_[0]), int(g_[1]), int(g_[2]), False)]
                elif form == "ym":
                    found = [("date", int(g_[0]), int(g_[1]), None, False)] if 1 <= int(g_[1]) <= 12 else []
                elif form in ("mdy", "dmy"):
                    mon, d1, d2 = (g_[0], g_[1], g_[2]) if form == "mdy" else (g_[2], g_[0], g_[1])
                    y = int(g_[3]) if g_[3] else (year_2(g_[4]) if g_[4] else None)
                    m = MONTHS.index(mon[:3].lower()) + 1
                    found = [("date", y, m, int(d1), False)] + ([("date", y, m, int(d2), False)] if d2 and int(d2) > int(d1) else [])
                elif form == "num":
                    a, b, y = int(g_[0]), int(g_[2]), int(g_[3]) if len(g_[3]) == 4 else year_2(g_[3])
                    if g_[1] in ".-" and len(g_[3]) != 4:
                        continue
                    found = [("date", y, b, a, False)] if a > 12 else [("date", y, a, b, False)] + ([("date", y, b, a, True)] if b <= 12 and a != b else [])
                elif form == "md":
                    a, b = int(g_[0]), int(g_[1])
                    found = [("date", None, b, a, False)] if a > 12 else [("date", None, a, b, False)] + ([("date", None, b, a, True)] if b <= 12 and a != b else [])
                elif form == "my":
                    found = [("date", int(g_[1]) if g_[1] else year_2(g_[2]), MONTHS.index(g_[0][:3].lower()) + 1, None, False)]
                elif form == "term":
                    found = [("term", int(g_[1]) if g_[1] else year_2(g_[2]), None, None, False)]
                elif form == "ay":
                    y1, y2 = int(g_[0]), int(g_[1]) if len(g_[1]) == 4 else int(g_[0][:2] + g_[1])
                    if y2 != y1 + 1:
                        continue
                    found = [("ay", y1, None, None, False)]
                elif form == "year":
                    found = [("year", int(g_[0]), None, None, False)]
                elif form == "year2":
                    found = [("year", year_2(g_[0]), None, None, False)]
                else:
                    said = mt.group(0)
                    cue = MONTH_CUE.search(rest[max(0, mt.start() - 20):mt.start()])
                    if not cue and not (said[:1].isupper() and said[:3].lower() not in ("may", "mar")):
                        continue
                    found = [("date", None, MONTHS.index(g_[0][:3].lower()) + 1, None, False)]
                for kind, y, m, d, alt in found:
                    if kind == "date":
                        datetime.date(y or 2000, m, d or 1)
            except (ValueError, IndexError):
                continue
            for kind, y, m, d, alt in found:
                out.append({"said": mt.group(0).strip(), "start": mt.start(), "end": mt.end(), "kind": kind, "form": form,
                            "y": y, "m": m, "d": d, "alt": alt, "term": (g_[0].lower() if form == "term" else ""), "y_from": ""})
            if found:
                rest = rest[:mt.start()] + " " * (mt.end() - mt.start()) + rest[mt.end():]   # a date is read once
    terms = [x for x in out if x["kind"] in ("term", "ay")]
    for x in out:
        if x["kind"] != "date" or x["y"] is not None or not terms:
            continue
        before = [t for t in terms if t["end"] <= x["start"] and x["start"] - t["end"] <= 300]
        after = [t for t in terms if t["start"] >= x["end"] and t["start"] - x["end"] <= 150]
        t = max(before, key=lambda t: t["end"]) if before else (min(after, key=lambda t: t["start"]) if after else None)
        if t:
            first = 8 if t["kind"] == "ay" else TERM_START[t["term"]]
            base = t["y"] + 1 if t["kind"] == "ay" else t["y"]
            x["y"], x["y_from"] = (base - 1 if x["m"] >= first and first > 1 else base), t["said"]
    for x in out:
        x["years"] = {x["y"], x["y"] + 1} if x["kind"] == "ay" else ({x["y"]} if x["y"] is not None else set())
    return sorted(out, key=lambda x: (x["start"], x["alt"]))


CLOCK = re.compile(r"\b(\d{1,2})(?::([0-5]\d))?\s*([ap])\.?\s?m\b\.?|\b(noon|midday|midnight)\b|\b([01]?\d|2[0-3]):([0-5]\d)\b", re.I)
AGO = re.compile(r"\b(?:\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s+(?:day|week|month|year)s?\s+ago\b", re.I)


def clock_times(s):
    """The times of day a line shows, as minutes after midnight ("5 pm", "5:00 p.m.", "17:00" and "noon"), with where."""
    out = []
    for mt in CLOCK.finditer(s or ""):
        if mt.group(3):
            h, mm = int(mt.group(1)), int(mt.group(2) or 0)
            if not 1 <= h <= 12:
                continue
            v = (h % 12 + (12 if mt.group(3).lower() == "p" else 0)) * 60 + mm
        elif mt.group(4):
            v = 0 if mt.group(4).lower() == "midnight" else 720
        else:
            v = int(mt.group(5)) * 60 + int(mt.group(6))
        out.append((v, mt.start(), mt.end()))
    return out


def show_clock(v):
    h, mm = divmod(v, 60)
    return f"{h % 12 or 12}{':%02d' % mm if mm else ''} {'pm' if h >= 12 else 'am'}"


def page_values(words):
    """Every number the words show, as a value: "$25.50" and "25.5" are one figure, "1,250" is 1250, "$5K" is 5 and
    5000, "1.2 million" 1.2 and 1200000, and "twelve" is 12."""
    out = set()
    for mt in re.finditer(r"(\d[\d,]*(?:\.\d+)?)\s*(k\b|thousand\b|m\b|mn\b|million\b|bn\b|billion\b)?", words or "", re.I):
        v = num(mt.group(1))
        out.add(v)
        if mt.group(2):
            out.add(v * {"k": 1e3, "thousand": 1e3, "m": 1e6, "mn": 1e6, "million": 1e6, "bn": 1e9, "billion": 1e9}[mt.group(2).lower()])
    out |= {float(NUMS[w]) for w in re.findall(r"[a-z]+", (words or "").lower()) if w in NUMS}
    return out


def needs_of(said):
    """What a line states that its page must show, read the way pages write it: {"nums", "dates", "times", "units"}.
    A date is asked for as a date (2021-02-19, 2021-02, the year 2021, --02-19 when the line gives no year), never as its
    figures, so "closed on 2021-02-19" asks for February 19 in 2021, which a page may write "Friday, February 19" under
    "Spring '21", not for the numbers 2021, 02 and 19. A time of day is asked for as a time ("5 pm" is "5:00 p.m.").
    An age worked out against today ("closed 5 years ago") is not on any page, so it is not asked for; the date is.
    A number keeps its multiplier ("$5K" is 5000)."""
    s = said or ""
    blank = list(s)

    def out_of(a, b):
        blank[a:b] = " " * (b - a)
    dates = []
    for x in date_mentions(s):
        out_of(x["start"], x["end"])
        if x["alt"]:
            continue
        if x["kind"] == "date":
            dates.append(f"{x['y']:04d}" if x["y"] is not None else "-")
            dates[-1] += f"-{x['m']:02d}" + (f"-{x['d']:02d}" if x["d"] else "")
            if x["form"] == "month" and x["y"] is None:
                dates.pop()                 # a month on its own, with no year: nothing a figure can be checked against
        else:
            dates += [str(y) for y in sorted(x["years"])]
    times = []
    for v, a, b in clock_times("".join(blank)):
        times.append(v)
        out_of(a, b)
    for mt in AGO.finditer("".join(blank)):
        out_of(mt.start(), mt.end())
    rest = "".join(blank)
    nums = set()
    for mt in re.finditer(r"(\d[\d,]*(?:\.\d+)?)\s*(k\b|thousand\b|m\b|mn\b|million\b|bn\b|billion\b)?", rest, re.I):
        if not mt.group(2):
            nums.add(mt.group(1).replace(",", ""))
            continue
        v = num(mt.group(1)) * {"k": 1e3, "thousand": 1e3, "m": 1e6, "mn": 1e6, "million": 1e6, "bn": 1e9, "billion": 1e9}[mt.group(2).lower()]
        nums.add(str(int(v)) if float(v).is_integer() else str(v))
    return {"nums": nums, "dates": list(dict.fromkeys(dates)), "times": sorted(set(times)), "units": unit_words(rest)}


def date_label(r):
    """A date asked for, in words: 2021-02-19, February 19 (no year), the year 2021, February 2021."""
    y, m, d = split_date(r)
    if m is None:
        return f"the year {y}"
    if y is None:
        return f"the date {MONTH_NAMES[m - 1]}{' ' + str(d) if d else ''} (day and month: no year is asked)"
    return f"the date {r}"


def date_ask(r, quotes=()):
    """A date as the fresh check asks for it: only what a page can show. Its day and month as the page writes them, and
    its year only where the page shows one; when the page's words saved for this item show the day and month with no
    year, and no term near them, the year isn't asked at all."""
    y, m, d = split_date(r)
    if m is None:
        return f"the year {y}"
    if y is None:
        return date_label(r)
    seen = [x for _, w in quotes for x in date_mentions(w) if x["kind"] == "date" and x["m"] == m and x["d"] == d]
    if d and seen and all(x["y"] is None for x in seen):
        return f"the date {r}, day and month only ({MONTH_NAMES[m - 1]} {d}): the words saved here show no year, so no year is asked"
    return f"the date {r}"


def unshown(need, words):
    """What a page's words don't show of what a line needs (needs_of): each number by its value, each date as pages
    write it (date_in), each time of day."""
    vals = page_values(words)
    out = [f"the number {n}" for n in sorted(need["nums"]) if num(n) not in vals]
    out += [date_label(r) for r in need["dates"] if not date_in(words, r)]
    shown = {v for v, _, _ in clock_times(words)}
    out += [f"the time {show_clock(v)}" for v in need["times"] if v not in shown]
    return out


def contact_like(v):
    """True when a line holds an email address or a phone number. Web addresses, dates and times are taken out first,
    so a forum timestamp ("2026-11-12 10:30") or a date range is never read as a phone number."""
    if EMAIL.search(v):
        return True
    words = DATE_TIME.sub(" ", re.sub(r"https?://\S+", " ", v))
    return any(10 <= len(re.sub(r"\D", "", m.group(0))) <= 15 for m in PHONE.finditer(words))


def word_seq(s):
    """A line as its words, for matching a quote against a page: case, spacing, line breaks, quote marks, apostrophes
    and other punctuation don't count; a number keeps its decimals and thousands ("$1,250.50")."""
    s = re.sub(r"[’‘`´']", "", (s or "").lower())
    return re.findall(r"[a-z0-9$€£%]+(?:[.,:][0-9]+)*", s)


ELLIPSIS = re.compile(r"\.\s*\.\s*\.|…|\s\|\s")


def pieces(s):
    """A quote split where it skips words (an ellipsis, " ... ", or " | "): each piece is matched on its own."""
    return [p for p in ELLIPSIS.split(s or "") if word_seq(p)]


def has_words(hay, needle):
    """True when every piece of needle stands, word for word, somewhere in hay. Whitespace, line breaks, quote marks,
    punctuation and ellipses in either don't count, and the pieces may sit in any order (several from one page)."""
    parts = pieces(needle)
    if not parts:
        return not word_seq(needle)
    joined = " " + " ".join(word_seq(ELLIPSIS.sub(" ", hay or ""))) + " "
    return all(" " + " ".join(word_seq(p)) + " " in joined for p in parts)


def word_num(v):
    return float(NUMS[v.lower()]) if v.lower() in NUMS else num(v)


def times(s):
    """The time figures in a line, as ("hour", 12.0): a number (or a number word) beside a unit of time."""
    out = set()
    for m in TIME.finditer(DATE_TIME.sub(" ", s or "")):
        unit = m.group(3).lower().rstrip("s")
        unit = {"sec": "second", "min": "minute", "hr": "hour"}.get(unit, unit)
        out |= {(unit, word_num(v)) for v in (m.group(1), m.group(2)) if v}
    return out


def figures(s):
    """Money, percent and time figures in a line: what a headline must agree on with its points."""
    return amounts(s) | times(s)


def show_fig(a):
    if a[0] in ("$", "%"):
        return show_amount(a)
    v = int(a[1]) if float(a[1]).is_integer() else a[1]
    return f"{v} {a[0]}{'' if v == 1 else 's'}"


def near(a, pool):
    """a is a figure in pool, or a whole number that rounds one (a result of $4.75 may be said as $5; $9.99 is never $10)."""
    def rounds(x, r):
        return abs(x - r) < 0.005 or (float(x).is_integer() and abs(x - r) <= 0.5 + 1e-9)
    return any((b[0] == a[0] or "?" in (a[0], b[0])) and rounds(a[1], b[1]) for b in pool)


def fam_has(fam, style):
    return os.path.exists(os.path.join(lookcheck.FONT_DIR, f"{fam}-{style}.ttf"))


# ---------------- reading Discover and Build (read only) ----------------

def g(d, *path, default=""):
    for p in path:
        if isinstance(d, dict):
            d = d.get(p)
        elif isinstance(d, list) and isinstance(p, int) and -len(d) <= p < len(d):
            d = d[p]
        else:
            return default
    return default if d is None else d


def facts_from_discovery(disc):
    """Every interview fact, with a ref to cite: I1.who (who they are), I1.1 (a tagged fact), I2.n1 (raised on their own)."""
    out = []
    if not isinstance(disc, dict) or not isinstance(disc.get("interviews"), list):
        return out
    about = {text(a.get("id")): text(a.get("statement")) for a in disc.get("assumptions") or [] if isinstance(a, dict)}
    for i in disc["interviews"]:
        if not isinstance(i, dict) or not text(i.get("id")):
            continue
        iid, role = text(i["id"]), text(i.get("who"))
        out.append({"ref": f"{iid}.who", "interview": iid, "role": role, "about": "who", "about_text": "who they are",
                    "side": "", "kind": "who they are", "note": role})
        for k, f in enumerate(x for x in i.get("facts") or [] if isinstance(x, dict)):
            a = text(f.get("assumption"))
            out.append({"ref": f"{iid}.{k + 1}", "interview": iid, "role": role, "about": a, "about_text": about.get(a, ""),
                        "side": text(f.get("side")), "kind": text(f.get("kind")), "note": text(f.get("quote"))})
        for k, f in enumerate(x for x in i.get("new_findings") or [] if isinstance(x, dict)):
            grp = text(f.get("group")) or text(f.get("about"))
            out.append({"ref": f"{iid}.n{k + 1}", "interview": iid, "role": role, "about": grp, "about_text": text(f.get("about")),
                        "side": "", "kind": "raised on their own", "note": text(f.get("quote"))})
    return out


def interview_facts(d):
    """The facts saved at the start; a launch.json from before they were saved reads them from discovery.json."""
    r = d.get("read") or {}
    if isinstance(r.get("interview_facts"), list):
        return r["interview_facts"]
    return facts_from_discovery(load_json("discovery.json")) if r.get("interviews") else []


_SCAN = {}


def note_is_sample(body):
    """A note that says it is made up: "Sample note" (or the like) in its first lines, or "sample: true" up top."""
    head = [ln.strip() for ln in (body or "").splitlines() if ln.strip() and ln.strip() != "---"][:3]
    return any(SAMPLE_MARK.search(ln) for ln in head) or re.search(r"^sample:\s*(?:true|yes)\s*$", (body or "")[:600], re.I | re.M) is not None


def note_owner(name, body, ivs):
    """Which interview a note in interviews/ is: its number in the file name ("interview-3"), else its date, else a
    fact Discover copied from it."""
    ids = {text(i.get("id")) for i in ivs}
    m = re.search(r"interview[\s_-]*0*(\d+)", name, re.I)
    if m and f"I{m.group(1)}" in ids:
        return {f"I{m.group(1)}"}
    m = re.search(r"\d{4}-\d{2}-\d{2}", name)
    same = {text(i.get("id")) for i in ivs if m and text(i.get("date")) == m.group(0)}
    if same:
        return same
    flat = " " + " ".join(word_seq(body)) + " "
    for i in ivs:
        for x in i.get("facts") or []:
            q = " ".join(word_seq(text(x.get("quote")) if isinstance(x, dict) else ""))[:160]
            if len(q) >= 30 and f" {q} " in flat:
                return {text(i.get("id"))}
    return set()


def sample_scan():
    """Which interviews in this folder are marked as made up, read from discovery.json and interviews/ (never changed):
    Discover's "Sample note" marking on a note or on a fact's quote, or a sample flag in its data. Returns (ids, why).
    A sample note that can't be matched to one interview marks them all: a made-up note never passes as real."""
    key = os.getcwd()
    if key in _SCAN:
        return _SCAN[key]
    disc = load_json("discovery.json") if os.path.isfile("discovery.json") else None
    ivs = [i for i in disc.get("interviews") or [] if isinstance(i, dict) and text(i.get("id"))] if isinstance(disc, dict) else []
    ids = {text(i["id"]) for i in ivs}
    marked, why = set(), []
    if ivs and (disc.get("sample") is True or disc.get("sample_interviews") is True):
        marked |= ids
        why.append("discovery.json marks its interviews as sample")
    flagged = set()
    for i in ivs:
        notes = [x for x in (i.get("facts") or []) + (i.get("new_findings") or []) if isinstance(x, dict)]
        if (i.get("sample") is True or i.get("made_up") is True or note_is_sample(text(i.get("note")))
                or any(x.get("sample") is True or SAMPLE_MARK.search(text(x.get("quote"))[:200]) for x in notes)):
            flagged.add(text(i["id"]))
    if flagged:
        marked |= flagged
        why.append("their notes in discovery.json are marked \"Sample note\"")
    found, unmatched = 0, []
    if ivs and os.path.isdir("interviews"):
        for name in sorted(os.listdir("interviews")):
            path = os.path.join("interviews", name)
            if not (os.path.isfile(path) and os.path.splitext(name)[1].lower() in (".md", ".txt", ".markdown")):
                continue
            try:
                with open(path, encoding="utf-8", errors="replace") as fh:
                    body = fh.read(6000)
            except OSError:
                continue
            if not note_is_sample(body):
                continue
            found += 1
            who = note_owner(name, body, ivs)
            marked |= who
            if not who:
                unmatched.append(name)
    if found:
        why.append(f"{found} note(s) in interviews/ say they are made up")
    if unmatched:
        marked |= ids
        why.append(f"{', '.join(unmatched[:3])} can't be matched to one interview, so every interview counts as sample")
    _SCAN[key] = (marked, "; ".join(why))
    return _SCAN[key]


def samples(d):
    """The interviews marked as made up: those start saved in read, any saved interview note marked "Sample note", and
    what the folder's own Discover files say now (a launch.json from 0.2.0 or earlier saved none of this)."""
    r = (d.get("read") or {}) if isinstance(d, dict) else {}
    if not r.get("interviews"):
        return set()
    out = {text(x) for x in r.get("sample_interviews") or [] if text(x)}
    out |= {f["interview"] for f in interview_facts(d) if f.get("sample") is True or SAMPLE_MARK.search(text(f.get("note"))[:200])}
    return out | sample_scan()[0]


def sample_why(d):
    r = d.get("read") or {}
    return text(r.get("sample_why")) or sample_scan()[1] or "their notes say they are made up"


def count_lines(facts, total, fake=frozenset()):
    """Ready-made counts: one line per (what it is about, side, kind), with the label to use and the refs to cite.
    Facts from sample interviews are counted apart, under their own label."""
    groups = {}
    for f in facts:
        groups.setdefault((f["about"], f["side"], f["kind"], f["interview"] in fake), []).append(f)
    lines = []
    for (about, side, kind, made_up), fs in groups.items():
        people = sorted({f["interview"] for f in fs})
        what = fs[0]["about_text"] or about
        lines.append(f"  {len(people)} of {total}: {kind}{', ' + side if side else ''}, about {about} ({what[:90]}). "
                     f"label: {SAMPLE_LABEL if made_up else 'from your interviews'}. refs: {', '.join(f['ref'] for f in fs)}")
    return lines


def read_sources():
    disc, build = load_json("discovery.json"), load_json("build.json")
    r = {"read_on": TODAY, "discovery_updated": "", "build_updated": "", "idea": "", "who": "", "problem": "",
         "today": "", "feature": "", "form": "", "web_page": False, "ask": "", "success_mark": "", "check": "",
         "interviews": 0, "roles": [], "interview_facts": [], "sample_interviews": [], "sample_why": "", "look_words": "", "products": []}
    if isinstance(disc, dict):
        r["interview_facts"] = facts_from_discovery(disc)
        r["discovery_updated"] = text(disc.get("updated"))
        r["idea"] = text(g(disc, "idea", "sentence"))
        r["who"] = text(g(disc, "idea", "who"))
        r["problem"] = text(g(disc, "idea", "problem"))
        r["today"] = text(g(disc, "idea", "today"))
        interviews = disc.get("interviews") if isinstance(disc.get("interviews"), list) else []
        r["interviews"] = len(interviews)
        r["roles"] = [text(i.get("who")) for i in interviews if isinstance(i, dict) and text(i.get("who"))]
        prods = g(disc, "evidence", "products", default=[])
        r["products"] = [{"name": text(p.get("name")), "link": text(p.get("link")), "fact": text(p.get("fact"))}
                         for p in prods if isinstance(p, dict)] if isinstance(prods, list) else []
        fake, why = sample_scan()
        fake |= {f["interview"] for f in r["interview_facts"] if SAMPLE_MARK.search(f["note"][:200])}
        for f in r["interview_facts"]:
            f["sample"] = f["interview"] in fake
        r["sample_interviews"] = sorted(fake, key=lambda x: (len(x), x))
        r["sample_why"] = why if fake else ""
        if fake and not why:
            r["sample_why"] = "their notes in discovery.json are marked \"Sample note\""
    if isinstance(build, dict):
        r["build_updated"] = text(build.get("updated"))
        r["idea"] = r["idea"] or text(g(build, "discovery", "idea")) or text(g(build, "questions", "answers", 0, "answer"))
        r["who"] = text(g(build, "brief", "user")) or r["who"]
        pick = text(g(build, "mvbp", "pick", "candidate"))
        for c in g(build, "mvbp", "candidates", default=[]) or []:
            if isinstance(c, dict) and c.get("id") == pick:
                r["feature"], r["form"] = text(c.get("feature")), text(c.get("form"))
        r["ask"] = text(g(build, "mvbp", "ask", "text"))
        lk = g(build, "mvbp", "locked", default={})
        if isinstance(lk, dict) and lk.get("threshold") and lk.get("out_of"):
            r["success_mark"] = f"{lk['threshold']} of {lk['out_of']} people {text(lk.get('metric'))}, by {text(lk.get('date'))}"
        rounds = g(build, "check", "rounds", default=[])
        if isinstance(rounds, list) and rounds and isinstance(rounds[-1], dict):
            res = [x for x in rounds[-1].get("results", []) if isinstance(x, dict)]
            if res:
                r["check"] = f"{sum(1 for x in res if x.get('result') == 'pass')} of {len(res)} criteria passed in the last check"
        r["look_words"] = text(g(build, "brief", "look"))
    r["web_page"] = os.path.isfile(os.path.join("product", "index.html"))
    if r["form"] == "page" or (r["web_page"] and not r["form"]):
        r["form"] = "web page"
    return r


def empty_data(start, read):
    return {
        "kit_version": VERSION, "created": TODAY, "updated": TODAY, "start": start, "name": "", "old_names": [], "read": read,
        "questions": [{"q": q, "a": ""} for q in QUESTIONS] if start == "questions" else [],
        "options": {k: "not started" for k in OPTIONS}, "waiting_on_student": "", "area": {},
        "public": {}, "brand": {}, "deck": {}, "customer": {}, "pricing": {}, "log": []}


# ---------------- the check ----------------

def walk(x, path=""):
    if isinstance(x, dict):
        yield path, x
        for k, v in x.items():
            yield from walk(v, f"{path}.{k}" if path else k)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from walk(v, f"{path}[{i}]")
    else:
        yield path, x


def check_general(d, P, frozen=None):
    """The whole file's shape, then every value in it. frozen: options waiting for a redo, whose labels aren't checked
    until they are rewritten (so data from an earlier Launch opens as it is)."""
    check_shape(d, P)
    if not P:
        check_values(d, P, frozen or ())


def check_shape(d, P):
    if not isinstance(d, dict):
        return P.append("the file must be one JSON object. Way out: start again from launch.json.")
    missing = [k for k in KEYS if k not in d]
    extra = [k for k in d if k not in KEYS]
    if missing:
        P.append(f"keys missing: {', '.join(missing)}. Way out: copy them back from launch.json.")
    if extra:
        P.append(f"keys Launch doesn't know: {', '.join(extra)}. Way out: put that content in its option's section.")
    if missing:
        return
    opts = d.get("options")
    if not isinstance(opts, dict) or sorted(opts) != sorted(OPTIONS) or any(opts[k] not in STATES for k in opts):
        P.append(f"options must hold {', '.join(OPTIONS)}, each \"not started\", \"running\" or \"done\".")
    if d.get("start") not in ("discover", "build", "questions"):
        P.append("start must be \"discover\", \"build\" or \"questions\".")
    for k in OPTIONS:
        if not isinstance(d.get(k), dict):
            P.append(f"{k} must be an object ({{}} when not started).")
    if not isinstance(d.get("log"), list) or any(not isinstance(x, dict) or set(x) != {"date", "option", "student_decision"}
                                                 for x in d.get("log", [])):
        P.append("log entries need exactly date, option and student_decision.")


def check_values(d, P, frozen=()):
    for path, v in walk(d):
        if isinstance(v, dict) and frozen and re.match(r"^(\w+)", path or "") and re.match(r"^(\w+)", path).group(1) in frozen:
            continue
        if isinstance(v, str):
            if EM_DASH in v:
                P.append(f"{path} has an em dash. Way out: use a comma, a colon or a full stop instead.")
            if path != "deck.contact" and contact_like(v):
                P.append(f"{path} holds an email address or a phone number. Way out: remove it. Lists name firms, "
                         "organisations and public pages only; the student's own contact line goes only in deck.contact.")
        if isinstance(v, dict):
            if "label" in v and v["label"] not in LABELS and (text(v.get("label")) or text(v.get("text"))):   # an empty template fact is no fact
                P.append(f"{path}.label is \"{v['label']}\". Way out: use one of: {'; '.join(LABELS)}.")
            if v.get("label") == "from the checked sources" and not (is_link(v.get("link")) and v.get("checked") is True):
                P.append(f"{path} says \"from the checked sources\" but has no opened link. Way out: open the page and add "
                         "its link with checked true, or label it \"not checked\" if it wouldn't open.")
            if v.get("label") == "not checked" and not (is_link(v.get("link")) and v.get("checked") is False):
                P.append(f"{path} is \"not checked\": it needs the link that wouldn't open, with checked false.")
            if text(v.get("link")) and not is_link(v.get("link")):
                P.append(f"{path}.link isn't a web address. Way out: give the full address starting with https://.")
            for key in QUOTE_LINKS if ".fresh" not in (path or "") and any(k in v for k in QUOTE_HOLDERS) else ():
                why = list_page(v.get(key)) if is_link(v.get(key)) else ""
                if why:
                    P.append(f"{path}.{key} is {v[key]}, a page of a list or feed ({why}). Its items move as new ones arrive, so "
                             "the words saved from it won't be there next week, and the fresh check can't stand behind them. Way "
                             "out: open the single review, post or thread the words come from (on most sites its date, title or "
                             "a \"share\" or \"link\" button opens its own page) and link that, or leave the quote out.")
            if v.get("label") in INTERVIEW_LABELS:
                check_count(d, path, v, P)
            if v.get("label") == "from your Launch work":
                src = v.get("from")
                if src not in OPTIONS or not made_it(d, src):
                    P.append(f"{path} says \"from your Launch work\": it needs \"from\" naming the option it came from "
                             f"({', '.join(OPTIONS)}), and that option done. Way out: name it, or label the line as what it is.")


def made_it(d, k):
    """The option is done, or was done and is back for a redo (what it made still stands until it is rewritten)."""
    st = (d.get("options") or {}).get(k)
    return st == "done" or (st == "running" and text((d.get(k) or {}).get("redo")) != "")


def check_area(d, P):
    """Where the first customers are: asked once, kept at the top level, shared by every option."""
    a = d.get("area")
    if a in ({}, None):
        return
    if not isinstance(a, dict) or not text(a.get("text")) or a.get("kind") not in AREA_KINDS or a.get("label") not in ("your words", "your words, not checked"):
        P.append("area holds where the first customers are, in the student's words: {\"text\", \"kind\", \"label\"}, kind one of "
                 f"{', '.join(AREA_KINDS)}, label \"your words\". Way out: ask \"Where are your first customers?\" once and save the answer.")
    for path, v in walk({k: d.get(k) for k in OPTIONS}):
        if re.search(r"\.area$", path):
            P.append(f"{path}: the area is asked once and kept at the top level (launch.json area), shared with every option. "
                     "Way out: move it to area and take it out here.")


def need(P, cond, msg):
    if not cond:
        P.append(msg)


COUNT_SKIP = {"label", "link", "source", "checked", "refs", "pillar", "part", "kind", "impact", "from", "open", "fresh"}


def check_count(d, path, v, P):
    """A fact "from your interviews" is a count, "N of M", and names the interview facts it counts in refs.
    The script checks the arithmetic and that one count counts one kind of fact about one thing."""
    total = (d.get("read") or {}).get("interviews") or 0
    way = " Run launch_page.py counts and copy a count and its refs from it."
    if not total:
        return P.append(f"{path} says \"{v.get('label')}\", but Discover has no interviews. Way out: label it "
                        "\"your words\" if the student said it, or \"AI's guess, to test\".")
    blob = " | ".join(str(x) for k, x in v.items() if k not in COUNT_SKIP and isinstance(x, str))
    num = lambda s: int(s) if s.isdigit() else NUMS[s.lower()]
    found = [(m.group(0), num(m.group(3) or m.group(1)), num(m.group(3) or m.group(2))) for m in COUNT.finditer(blob)]
    refs = v.get("refs")
    groups = refs if isinstance(refs, list) and refs and all(isinstance(x, list) for x in refs) else ([refs] if isinstance(refs, list) and refs else [])
    if not found:
        return P.append(f"{path} says \"from your interviews\" but holds no count. Way out: write it as \"N of {total}\" "
                        f"({total} is the number of interviews) with the refs it counts.{way}")
    if len(groups) != len(found):
        return P.append(f"{path} holds {len(found)} count(s) but refs for {len(groups)}. Way out: give refs, a list of the "
                        f"interview facts each count counts (one list per count, in order).{way}")
    known = {f["ref"]: f for f in interview_facts(d)}
    for (said, n, m), grp in zip(found, groups):
        unknown = [r for r in grp if r not in known]
        if unknown:
            P.append(f"{path} cites refs Discover doesn't have: {', '.join(map(str, unknown))}.{way}")
            continue
        if m != total:
            P.append(f"{path} says \"{said}\", but Discover has {total} interviews. Way out: count out of {total}.{way}")
        kinds = {(known[r]["about"], known[r]["side"], known[r]["kind"]) for r in grp}
        if len(kinds) > 1:
            P.append(f"{path} counts different kinds of fact together ({'; '.join(f'{k} {s} about {a}'.replace('  ', ' ') for a, s, k in sorted(kinds))}). "
                     f"Way out: one count counts one kind (did, said would, opinion, raised on their own, who they are) about one thing: "
                     f"split it, or drop the refs that don't match and lower the count.{way}")
        people = sorted({known[r]["interview"] for r in grp})
        if n != len(people):
            P.append(f"{path} says \"{said}\", but its refs come from {len(people)} interview(s) ({', '.join(people)}). "
                     f"Way out: write {len(people)} of {total}, or cite the facts that make it {n}.{way}")
    fake = samples(d)
    cited = sorted({known[r]["interview"] for grp in groups for r in grp if r in known}, key=lambda x: (len(x), x))
    if v.get("label") == "from your interviews" and any(i in fake for i in cited):
        P.append(f"{path} counts {', '.join(i for i in cited if i in fake)}, which are sample interviews, made up for practice "
                 f"({sample_why(d)}). Way out: label it \"{SAMPLE_LABEL}\", keeping its count and refs, so it never shows as real.")
    if v.get("label") == SAMPLE_LABEL:
        real = [i for i in cited if i not in fake]
        if not fake:
            P.append(f"{path} says \"{SAMPLE_LABEL}\", but no interview here is marked as made up. Way out: label it \"from your interviews\".")
        elif real:
            P.append(f"{path} says \"{SAMPLE_LABEL}\" but counts {', '.join(real)}, which aren't marked as made up. Way out: split "
                     f"it into a count \"from your interviews\" and a count \"{SAMPLE_LABEL}\", each with its own refs.{way}")


def words_ok(path, t, P):
    """Copy that goes out under the student's name: no placeholder left in it, and never "the student"."""
    m = PLACEHOLDER.search(t)
    need(P, m is None, f"{path} has a placeholder (\"{m.group(0) if m else ''}\"). Way out: write {ADDRESS} where the web "
         "address goes (the page fills it in once the address is known); anything else, ask the student or leave it out.")
    need(P, not THE_STUDENT.search(t), f"{path} says \"the student\". Way out: write it the way the student says it "
         "(I, we, or their name, once they give it).")


def public_texts(s):
    li, ig, shop = s.get("linkedin") or {}, s.get("instagram") or {}, s.get("shopify") or {}
    out = [(f"public.linkedin.{k}", text(li.get(k))) for k in ("name", "tagline", "about")]
    out += [(f"public.linkedin.posts[{i}]", text(p)) for i, p in enumerate(li.get("posts") or []) if isinstance(p, str)]
    out += [(f"public.instagram.{k}", text(ig.get(k))) for k in ("name", "bio")]
    for i, p in enumerate(ig.get("posts") or []):
        if isinstance(p, dict):
            out += [(f"public.instagram.posts[{i}].{k}", text(p.get(k))) for k in ("caption", "image_line")]
    out += [(f"public.shopify.{k}", text(shop.get(k))) for k in ("product_title", "product_description")]
    return [(p, t) for p, t in out if t]


def check_public(d, s, final, P):
    for i, x in enumerate(s.get("domains") or []):
        need(P, DOMAIN.match(text(x.get("name")).lower() or "-") is not None and is_link(x.get("search_link")) and text(x.get("why")),
             f"public.domains[{i}] needs a name like keepit.com, a why, and the registrar's search link.")
        need(P, not amounts(text(x.get("why"))), f"public.domains[{i}].why states a price. Way out: a typical price goes only in "
             "public.domain_cost, a labelled fact (\"from the checked sources\" with the registrar's page, or \"AI's guess, to test\"); "
             "each name's registrar links show its real price.")
    cost = s.get("domain_cost")
    if cost not in (None, {}):
        need(P, isinstance(cost, dict) and text(cost.get("text")) and cost.get("label") in ("from the checked sources", GUESS, "not checked"),
             "public.domain_cost is a typical price for a domain, shown only with its source or as a guess: {\"text\", \"label\"}, label "
             "\"from the checked sources\" (with the registrar's page as link) or \"AI's guess, to test\". Way out: label it, or leave it out.")
    app = s.get("app") or {}
    if text(app.get("address")):
        need(P, is_link(app.get("address")) and app.get("loads") in (True, False) and DATE.match(text(app.get("checked_on"))),
             "public.app.address is set: open it, then record loads (true or false) and checked_on.")
        if app.get("loads") is True:
            need(P, text(app.get("seen")) != "", "public.app.loads is true: write in seen what the page showed (its heading).")
    li, ig = s.get("linkedin") or {}, s.get("instagram") or {}
    for path, t in public_texts(s):
        words_ok(path, t, P)
    need(P, len(text(li.get("tagline"))) <= postkit.LIMITS["linkedin_tagline"], "public.linkedin.tagline is over LinkedIn's 120 characters.")
    need(P, len(text(li.get("about"))) <= postkit.LIMITS["linkedin_about"], "public.linkedin.about is over LinkedIn's 2,000 characters.")
    for h in ig.get("handles") or []:
        need(P, IG_HANDLE.match(text(h)) is not None, f"Instagram handle \"{h}\" can only use a to z, 0 to 9, full stops and underscores, 30 at most.")
    need(P, len(text(ig.get("bio"))) <= postkit.LIMITS["instagram_bio"], f"public.instagram.bio is {len(text(ig.get('bio')))} characters; Instagram allows 150.")
    posts = ig.get("posts") or []
    for i, p in enumerate(posts):
        need(P, isinstance(p, dict) and len(text(p.get("image_line"))) <= 90, f"public.instagram.posts[{i}].image_line is long for an image: keep it to 90 characters.")
    check_ready(app, final, P)
    for i, x in enumerate(s.get("checklist") or []):
        need(P, isinstance(x, dict) and text(x.get("item")) and x.get("done") in (True, False) and x.get("kind") in CHECK_KINDS,
             f"public.checklist[{i}] needs item, done (true or false) and kind, one of: {', '.join(CHECK_KINDS)}. The page puts them "
             "in that order (fixes in Build first, the smoke test before the profiles and posts).")
    if not final:
        return
    doms = s.get("domains") or []
    need(P, 3 <= len(doms) <= 5, f"public.domains has {len(doms)} names; it needs 3 to 5. Way out: draft more from the brand, or ask the student.")
    need(P, text(app.get("form")) != "", "public.app.form is empty. Way out: say what the product is (web page, phone app, no product yet).")
    if app.get("form") == "web page":
        need(P, len(app.get("steps") or []) >= 3, "public.app.steps needs the exact steps to put the page online (3 or more).")
    need(P, text(li.get("name")) and li.get("handles") and text(li.get("tagline")) and text(li.get("about")),
         "public.linkedin needs a name, handle ideas, a tagline and the about text.")
    need(P, len([p for p in li.get("posts") or [] if text(p)]) == 3, "public.linkedin.posts needs three first posts.")
    need(P, text(ig.get("name")) and ig.get("handles") and text(ig.get("bio")), "public.instagram needs a name, handle ideas and a bio.")
    need(P, len(posts) == 3 and all(isinstance(p, dict) and text(p.get("caption")) and text(p.get("image_line")) for p in posts),
         "public.instagram.posts needs three posts, each with a caption and the short line drawn on its image.")
    shop = s.get("shopify") or {}
    need(P, shop.get("applies") in (True, False), "public.shopify.applies must be true (a physical product) or false.")
    if shop.get("applies") is True:
        need(P, len(shop.get("steps") or []) >= 3 and text(shop.get("product_title")) and text(shop.get("product_description")),
             "public.shopify applies: it needs the steps, a product title and the product description.")
    smoke = (s.get("smoke_test") or {}).get("choice")
    need(P, smoke in ("yes", "later", "no"), "public.smoke_test.choice must be the student's yes, later or no.")
    kinds = {x.get("kind") for x in s.get("checklist") or [] if isinstance(x, dict)}
    want = ["profiles", "posts"] + (["put it online"] if app.get("form") == "web page" else []) + (["smoke test"] if smoke in ("yes", "later") else [])
    need(P, len(s.get("checklist") or []) >= 3 and all(k in kinds for k in want),
         f"public.checklist needs 3 or more items, with at least one of each kind: {', '.join(want)}.")


def check_ready(app, final, P):
    """The ready check's findings each carry what a stranger would meet and the Build request. Nothing asks the student
    to decide before anything is published: a finding that would spend the first audience (a signup that loses emails,
    sample wording) puts its fix before the profiles and posts on the checklist, and the rest go on it as "when you can"."""
    ready = [x for x in app.get("ready") or [] if isinstance(x, dict)]
    for x in ready:
        need(P, text(x.get("what")) and text(x.get("build_request")) and x.get("decision", READY_DECISIONS[1]) in READY_DECISIONS,
             f"public.app.ready \"{x.get('id')}\" needs what a stranger would meet and the build_request to paste into /build-make "
             "(the checklist places it). Leave decision out: nothing is asked before the page is published.")
    if not final:
        return
    rec = load_json(os.path.join(WORK, "site-check.json")) if app.get("form") == "web page" else None
    have = {x.get("id") for x in ready}
    for f in (rec or {}).get("findings") or []:
        need(P, f.get("id") in have, f"public.app.ready is missing the ready check's \"{f.get('id')}\" finding. Way out: save it "
             "with its id, what and build_request (no decision: nothing is asked), and tell the student it is on their checklist.")


def check_brand(d, s, final, P):
    cat = s.get("category") or {}
    need(P, cat.get("creating") in (None, True, False, "not decided"), "brand.category.creating is true, false or \"not decided\" (the student's answer).")
    if not final:
        return
    nm = s.get("name") or {}
    need(P, text(nm.get("final")) != "" and nm.get("decision") in ("keep", "change"), "brand.name needs the student's keep or change and the final name.")
    need(P, text(nm.get("final")) == text(d.get("name")), "the top-level name must be the brand's final name.")
    need(P, len([w for w in s.get("feel") or [] if text(w)]) == 3, "brand.feel needs the student's three words.")
    looks = s.get("looks") or []
    need(P, len(looks) == 2 and [x.get("id") for x in looks] == ["A", "B"], "brand.looks needs two looks, A and B.")
    need(P, s.get("picked") in ("A", "B", "mix"), "brand.picked needs the student's pick: A, B or mix.")
    story = s.get("story") or {}
    need(P, len(story.get("answers") or []) >= 4, "brand.story.answers needs the interview answers (4 or more), in the student's words.")
    grades = story.get("grades") or {}
    need(P, all(grades.get(k) in ("yes", "no") for k, _ in GRADES), "brand.story.grades needs the student's yes or no on all four questions.")
    need(P, text(story.get("boilerplate_first")) and text(story.get("boilerplate")) and text(story.get("fortune_cookie")),
         "brand.story needs the first boilerplate, the kept boilerplate and the fortune cookie line.")
    if any(grades.get(k) == "no" for k, _ in GRADES):
        rw = text(story.get("boilerplate_rewrite"))
        need(P, rw and rw != text(story.get("boilerplate_first")) and text(story.get("boilerplate")) in (rw, text(story.get("boilerplate_first"))),
             "brand.story got a no, so boilerplate_rewrite holds the rewrite (fixing the weakest, keeping what got a yes), and "
             "boilerplate holds the one the student kept: the first or the rewrite.")
    elif grades:
        need(P, text(story.get("boilerplate")) == text(story.get("boilerplate_first")), "brand.story got four yeses, so the boilerplate "
             "kept is the first one.")
    need(P, len(re.findall(r"[.!?](?:\s|$)", text(story.get("boilerplate")))) <= 2, "brand.story.boilerplate is longer than two sentences.")
    need(P, len(text(story.get("fortune_cookie")).split()) <= 14, "brand.story.fortune_cookie is one line: 14 words at most.")
    parts = [p.get("part") for p in story.get("narrative") or []]
    need(P, parts == STORY_PARTS, f"brand.story.narrative needs the seven parts in order: {', '.join(STORY_PARTS)}.")
    guide = s.get("guide") or {}
    need(P, text(guide.get("one_liner")) and len(guide.get("voice_do") or []) >= 2 and len(guide.get("voice_dont") or []) >= 2
         and len(guide.get("taglines") or []) == 3 and guide.get("cta") and guide.get("approved") is True,
         "brand.guide needs a one-liner, 2 or more voice do and don't lines, 3 taglines, call-to-action text and the student's approval.")
    need(P, cat.get("creating") in (True, False, "not decided"), "brand.category.creating must be the student's answer: true, false or \"not decided\".")
    if cat.get("creating") is True:
        need(P, all(text(cat.get(k)) for k in ("name", "gettable", "credible", "spreadable")),
             "brand.category needs the name and its gettable, credible and spreadable answers.")


def slide_said(x):
    return " ".join([text(x.get("headline")), text(x.get("gap")), text(x.get("notes"))] + [text(p.get("text")) for p in x.get("points") or [] if isinstance(p, dict)])


def third_party(c):
    """A price read on a page that isn't the competitor's own site (a review, a news story)."""
    return is_link(c.get("price_source")) and is_link(c.get("link")) and site_of(c["price_source"]) != site_of(c["link"])


def table_amounts(d, n):
    """The figures slide 5's and slide 7's tables show, and those that come from a page other than the competitor's own."""
    pr = d.get("pricing") or {}
    shown, third, first = set(), set(), set()
    if d["options"].get("pricing") != "done":
        return shown, third
    if n == 5:
        for _, v, _ in bm_cells(pr):
            shown |= amounts(v)
    if n == 7:
        for c in [c for c in pr.get("competitors") or [] if isinstance(c, dict) and c.get("checked") is True][:DECK_ROWS]:
            a = amounts(text(c.get("price")))
            shown |= a
            if third_party(c):
                third |= a
            else:
                first |= a
        shown |= amounts(text(g(pr, "doing_nothing", "cost")))
    return shown, third - first




def check_slide(d, x, P):
    """A drafted slide is checked as it is written, since the student sees it next."""
    n = x.get("n")
    pts = [p for p in x.get("points") or [] if isinstance(p, dict)]
    need(P, 0 < len(text(x.get("headline"))) <= 100, f"deck slide {n} needs a headline of 100 characters or fewer.")
    need(P, len(pts) <= 5 and all(len(text(p.get("text"))) <= 220 for p in pts),
         f"deck slide {n} has too much on it (5 points of 220 characters at most). Way out: move the rest to its notes.")
    need(P, pts or text(x.get("gap")) or n == 1, f"deck slide {n} has no points and no gap line.")
    blob = " ".join([text(x.get("headline"))] + [text(p.get("text")) for p in pts])
    need(P, not EXIT.search(blob), f"deck slide {n} talks about an exit. \"IPO or acquisition\" is not an exit strategy: leave it out.")
    for j, pt in enumerate(pts):
        if repeats(text(pt.get("text")), text(x.get("headline"))):
            P.append(f"deck slide {n}: point {j + 1} says what the headline says (\"{text(pt.get('text'))[:70]}\"). Way out: the headline is "
                     "the message; the points are the facts under it. Give the fact that backs it, or drop the point.")
    words_ok(f"deck slide {n}", blob, P)
    if n == 1 and len(beyond_name(d, text(x.get("headline")))) < 3:
        line = text(g(d, "brand", "guide", "one_liner"))
        P.append(f"deck slide 1's headline is \"{text(x.get('headline'))}\", which says little besides the name, and the title slide already shows "
                 f"the name above its headline, so the name would show twice and the one-liner not at all. Slide 1's headline is the "
                 "one-liner: what it is and who it is for" + (f" (the brand guide's: \"{line}\")" if line else "") + ". Way out: put the "
                 "one-liner in the headline, show the slide to the student again, and keep the points for facts under it.")
    labelled = [p for p in pts if p.get("label") in LABELS and p.get("label") != "not checked"]
    backed = set().union(*[figures(text(p.get("text"))) for p in labelled]) if labelled else set()
    shown, third = table_amounts(d, n)
    works = slide_working(x)
    check_working(d, n, works, labelled, P)
    pw = pricing_working(d)
    worked = results_of(works) | results_of(pw)       # what a sum on the slide, or pricing's saved working, comes to
    saved_work = set().union(*[figures(w) for w in pw]) if pw else set()
    on_points = ", ".join(show_fig(a) for a in sorted(backed)) or "no figure"
    from_pricing = f"; your pricing's value working has {', '.join(show_fig(a) for a in sorted(saved_work))}" if saved_work else ""
    head = text(x.get("headline"))
    claim = DERIVED.search(head)
    for a in sorted(figures(head)):
        if claim and not near(a, worked) and not said_as_saving(a, labelled):
            P.append(f"deck slide {n}'s headline says {show_fig(a)} (\"{claim.group(0)}\": a saving or a payback, which is worked out, "
                     f"not restated), but no sum on the slide or in your pricing's value working comes to {show_fig(a)}. Its labelled points "
                     f"say {on_points}{from_pricing}. Way out: work it out from those saved numbers in the slide's working, one sum per "
                     "figure (\"$6 - $1.50 = $4.50\"), and put the result in the headline; or leave the figure out.")
            continue
        if a in backed or a in saved_work or (claim and near(a, worked)):
            continue
        if a in third:
            P.append(f"deck slide {n}'s headline states {show_amount(a)}, a price read on a page that isn't the competitor's own "
                     "(its date and source show only in the table). Way out: say it on a point with its source, or make the headline "
                     "the comparison without the figure.")
        elif a not in shown:
            P.append(f"deck slide {n}'s headline says {show_fig(a)}, but no point or table on the slide holds it, so its label and "
                     f"source can't show: its labelled points say {on_points}{from_pricing}. Way out: make the headline say the figure "
                     "a point holds, put the figure on a labelled point, or leave it out of the headline.")
    for j, pt in enumerate(labelled):
        said = text(pt.get("text"))
        if pt.get("label") in (GUESS, "from your Launch work") and DERIVED.search(said):
            for a in sorted(figures(said)):
                if not near(a, worked):
                    P.append(f"deck slide {n}: point \"{said[:60]}\" says {show_fig(a)} is saved or paid back, but no sum on the slide or "
                             f"in your pricing's value working comes to {show_fig(a)}. Way out: work it out in the slide's working from "
                             "saved numbers (\"$6 - $1.50 = $4.50\"), and use the result.")
    one_price(d, x, labelled, P)


# One price on a slide (F2): the product's price in a headline agrees with every price the slide draws, from its points
# and from a box it pulls from another option. A figure with no unit, or the price's own unit, in a box about who uses,
# buys or pays is that price; elsewhere a line says it is ("price range", "priced at", "test first at", "would pay").
RANGE_FIG = re.compile(r"([$€£])?\s?(\d[\d,]*(?:\.\d+)?)\s?(to|-|–|and)\s?([$€£])?\s?(\d[\d,]*(?:\.\d+)?)\s?(dollars?\b|usd\b|euros?\b|pounds?\b|%)?", re.I)
PER_UNIT = re.compile(r"\s*,?\s*(?:(?:per|a|an|each|every)\s+|/\s*)([a-z]+)|\s*,?\s*(once|one[\s-]?off|one[\s-]?time)\b", re.I)
PRICE_SAID = re.compile(r"\bprice range\b|\b(?:our|its|the|first|test|launch|starting|introductory)\s+price\b(?!\s+of\b)|"
                        r"\bpric(?:e|ed|ing)\s+(?:it\s+)?(?:at|from|between)\b|\bprice to test\b|\btest(?:ed|ing|s)?\s+(?:first\s+|it\s+)?at\b|"
                        r"\bsell(?:s|ing)?\s+it\s+(?:for|at)\b|\b(?:we|I|you)\s+(?:would\s+|will\s+|could\s+)?charge\b|"
                        r"\b(?:would|will|willing to)\s+pay\b|['’]d\s+pay\b|\bat\s+(?:maybe|about|around|roughly|most|least|only)\s+[$€£]", re.I)
NO_PRICE_LABELS = ("from the checked sources", "from your interviews", SAMPLE_LABEL, "not checked")


def unit_word(w):
    w = (w or "").lower()
    return "once" if re.fullmatch(r"once|one[\s-]?(?:off|time)", w) else (w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w)


def fig_statements(s):
    """The money and percent figures a line states, each a range or one figure with the unit after it: [{"sym", "lo",
    "hi", "per", "said"}]. "$49 to $69 per maker" is one range per maker; "at maybe $59 to $79" a range with no unit."""
    s, out, taken = s or "", [], []

    def per(m, sym, lo, hi):
        u = PER_UNIT.match(s, m.end())
        said = m.group(0).strip() + (" " + u.group(0).strip(" ,") if u else "")
        return {"sym": sym, "lo": lo, "hi": hi, "per": unit_word(u.group(1) or u.group(2)) if u else None, "said": said, "start": m.start()}
    for m in RANGE_FIG.finditer(s):
        if not (m.group(1) or m.group(6)) or (m.group(3).lower() == "and" and not ((m.group(1) and m.group(4)) or m.group(6))):
            continue
        out.append(per(m, "%" if (m.group(6) or "").startswith("%") else "$", *sorted((num(m.group(2)), num(m.group(5))))))
        taken.append(m.span())
    for m in MONEY.finditer(s):
        if any(a <= m.start() < b for a, b in taken):
            continue
        v, sym = (num(m.group(2)), "$") if m.group(2) else (num(m.group(3)), "$") if m.group(3) else (num(m.group(4)), "%")
        out.append(per(m, sym, v, v))
    return sorted(out, key=lambda f: f["start"])


def price_units(d):
    """The units the product's price is in, from pricing's range ("per maker, once": maker and once)."""
    u = text(g(d, "pricing", "range", "unit")) if isinstance(g(d, "pricing", "range", default={}), dict) else ""
    out = {unit_word(m.group(1)) for m in re.finditer(r"(?:\bper\b|\ba\b|\ban\b|\beach\b|\bevery\b|/)\s*([a-z]+)", u.lower())}
    return out | ({"once"} if re.search(r"\bonce\b|one[\s-]?(?:off|time)", u, re.I) else set())


def price_figures(s, units, said_price=True):
    """The figures a line gives for the product's price: those with no unit or the price's own unit, when the line is
    about its price (a box about who pays always is)."""
    if not said_price:
        return []
    return [f for f in fig_statements(s) if f["per"] is None or f["per"] in units]


def fig_agrees(f, heads):
    """A figure agrees with the price figures it is read against: one figure is one of theirs or sits inside a range of
    theirs; a range is the same range (or, when they state no range, holds their figure)."""
    def same(a, b):
        return abs(a - b) < 0.005 or ((float(a).is_integer() or float(b).is_integer()) and abs(a - b) <= 0.5 + 1e-9)
    rngs = [h for h in heads if h["lo"] != h["hi"]]
    ones = [h for h in heads if h["lo"] == h["hi"]]
    if f["lo"] == f["hi"]:
        return any(same(f["lo"], h["lo"]) for h in ones) or any(h["lo"] - 0.5 <= f["lo"] <= h["hi"] + 0.5 for h in rngs)
    if rngs:
        return any(same(f["lo"], h["lo"]) and same(f["hi"], h["hi"]) for h in rngs)
    return any(f["lo"] - 0.5 <= h["lo"] <= f["hi"] + 0.5 for h in ones)


def price_boxes(pr):
    """The business-model boxes that state the product's price, as (title, text, said_price): who uses, buys or pays
    (one box when one person does all three), how it's sold when it says a price, and the pricing box. "Fits how they
    buy" is what they already pay for something else, never this price."""
    bm = pr.get("business_model") or {}
    out = []
    for (k, title), (_, t, _) in zip(bm_boxes(pr), bm_cells(pr)):
        if k == "fits":
            continue
        out.append((title, t, k != "how_sold" or bool(PRICE_SAID.search(t))))
    return out if bm else []


def one_price(d, x, labelled, P):
    """A slide's headline price agrees with every price the slide draws (F2): its points that state the price, and the
    business-model boxes slide 5 draws from pricing. When they disagree the save names both; the way out is to make them
    agree at the source, with the student's OK, or to leave the figure out of the box or point."""
    n, head = x.get("n"), text(x.get("headline"))
    if DERIVED.search(head):        # a saving or a payback is worked out from saved numbers (check_slide), not a price
        return
    units = price_units(d)
    heads = [f for f in fig_statements(head) if f["per"] is None or f["per"] in units]
    if not heads:
        return
    drawn = [(f"point {j + 1} (\"{text(p.get('text'))[:60]}\", {p.get('label')})", "point", f)
             for j, p in enumerate(labelled) if p.get("label") not in NO_PRICE_LABELS
             for f in price_figures(text(p.get("text")), units, bool(PRICE_SAID.search(text(p.get("text")))))]
    if n == 5 and pricing_done(d):
        drawn += [(f"its \"{title}\" box (drawn from your pricing)", "box", f)
                  for title, t, said in price_boxes(d.get("pricing") or {}) for f in price_figures(t, units, said)]
    said = ", ".join(h["said"] for h in heads)
    for where, kind, f in drawn:
        same_kind = [h for h in heads if h["sym"] == f["sym"]]
        if not same_kind or fig_agrees(f, same_kind):
            continue
        fix = ("change it at its source, pricing (the range or the pick, or that box's words), with the student's OK, and save pricing "
               "again; or leave the figure out of the box, keeping the words about who it is" if kind == "box"
               else "change the point or the headline with the student's OK; or leave the figure out of the point")
        P.append(f"deck slide {n}'s headline says {said} for the price, but {where} says {f['said']}: two different prices on one slide. "
                 f"Way out: ask the student which is right, then make them agree: {fix}. Then show the slide again.")


def beyond_name(d, line):
    """The words of a line besides the product's name. Slide 1 shows the name above its headline, so the headline (the
    one-liner) says at least 3 words more than the name; a headline that is only the name never shows twice."""
    name = set(tokens(text(d.get("name"))))
    return [t for t in tokens(line) if t not in name] if name else tokens(line)


def slide_working(x):
    w = x.get("working")
    return [text(v) for v in (w if isinstance(w, list) else [w]) if isinstance(v, str) and text(v)] if w else []


def pricing_working(d):
    w = g(d, "pricing", "value", "working", default={})
    return [text(w.get(k)) for k in ("low", "base", "high") if text(w.get(k))] if isinstance(w, dict) else []


def results_of(lines):
    """What each sum comes to, as a figure with the unit after its = ($, %, a unit of time; "?" when it names none)."""
    out = set()
    for w in lines:
        res = arithmetic(w)
        if res is not None:
            out |= figures(w.rsplit("=", 1)[1]) or {("?", res[1])}
    return out


def said_as_saving(a, labelled):
    """A sourced point states the saving itself (the student's words, an interview, a page): it is quoted, not worked out."""
    return any(p.get("label") not in (GUESS, "from your Launch work") and DERIVED.search(text(p.get("text"))) and a in figures(text(p.get("text")))
               for p in labelled)


def saved_numbers(d, labelled):
    """Every number Launch has saved: on the slide's labelled points, in any labelled fact, pricing's working, range and
    pick, a checked price, and the quick questions. A sum on a slide works only from these."""
    out = set()
    for p in labelled:
        out |= {num(v) for v in numbers(text(p.get("text")))}
    for k in OPTIONS:
        for _, x in walk(d.get(k) or {}, k):
            if isinstance(x, dict) and x.get("label") in LABELS and x.get("label") != "not checked":
                out |= {num(v) for s in fact_fields(x).values() for v in numbers(s)}
    pr = d.get("pricing") or {}
    for s in pricing_working(d) + [text(pr.get("range", {}).get("student_pick")) if isinstance(pr.get("range"), dict) else ""]:
        out |= {num(v) for v in numbers(s)}
    rng = pr.get("range") if isinstance(pr.get("range"), dict) else {}
    out |= {float(v) for v in (rng.get("low"), rng.get("high")) if isinstance(v, (int, float)) and not isinstance(v, bool)}
    for c in pr.get("competitors") or []:
        if isinstance(c, dict) and c.get("checked") is True:
            out |= {num(v) for v in numbers(text(c.get("price")))}
    for q in d.get("questions") or []:
        if isinstance(q, dict):
            out |= {num(v) for v in numbers(text(q.get("a")))}
    return out


def check_working(d, n, works, labelled, P):
    """A slide's working: each line a sum that adds up, worked from numbers Launch has saved (and unit conversions)."""
    have = None
    for j, w in enumerate(works):
        res = arithmetic(w)
        if res is None:
            P.append(f"deck slide {n}'s working[{j}] (\"{w[:80]}\") isn't a sum. What would pass: numbers joined by x, /, + or -, "
                     "then = and the result, with its unit (\"$6 - $1.50 = $4.50\").")
            continue
        calc, said = res
        if abs(calc - said) > max(0.01, 0.01 * abs(said)):
            P.append(f"deck slide {n}'s working[{j}] (\"{w[:80]}\") comes to {round(calc, 2)}, not {said}. Way out: fix the sum, then the "
                     "headline that uses it.")
        have = saved_numbers(d, labelled) if have is None else have
        used = [num(v) for v in re.findall(r"\d[\d,]*(?:\.\d+)?", w.rsplit("=", 1)[0])]
        loose = sorted({u for u in used if u not in have and u not in WORK_CONSTANTS})
        if loose:
            P.append(f"deck slide {n}'s working[{j}] (\"{w[:80]}\") uses {', '.join(f'{v:g}' for v in loose)}, which no labelled point "
                     "on the slide or saved fact holds. Way out: work only from saved numbers (the slide's points, your pricing, your "
                     "interview counts), and put any other number on a labelled point first.")


def tokens(s):
    return re.findall(r"[a-z0-9$%]+(?:[.,][0-9]+)?", (s or "").lower())


def repeats(a, b):
    """True when two lines say the same thing: the same words, or one holds nearly all of the other's."""
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return False
    if ta == tb:
        return True
    sa, sb = set(ta), set(tb)
    small = min(len(sa), len(sb))
    return small >= 4 and len(sa & sb) / small >= 0.8 and len(sa & sb) / max(len(sa), len(sb)) >= 0.6


def sentences(s):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", s or "") if len(tokens(x)) >= 4]


def deck_repeats(d, slides, P):
    """No sentence appears twice in the deck: headlines, points and what the script draws on the slides."""
    seen = {}
    for x in slides:
        n = x.get("n")
        parts = [text(x.get("headline"))] + [text(p.get("text")) for p in x.get("points") or [] if isinstance(p, dict)]
        if n == 5 and pricing_done(d):
            parts += [v for _, v, _ in bm_cells(d.get("pricing") or {})]
        for part in parts:
            for snt in sentences(part):
                if NOT_KNOWN.search(snt) and len(tokens(snt)) <= 8:    # an honest "I don't know yet" may stand in two boxes
                    continue
                key = " ".join(tokens(snt))
                if key in seen:
                    P.append(f"deck: the sentence \"{snt[:80]}\" appears twice (slide {seen[key][0]} and slide {n}). Way out: say it "
                             "once, where it belongs, and give the other slide its own point.")
                seen.setdefault(key, (n, part))


def check_deck(d, s, final, P):
    slides = [x for x in s.get("slides") or [] if isinstance(x, dict)]
    for x in slides:
        if text(x.get("headline")) or x.get("agreed") is True:
            check_slide(d, x, P)
    deck_repeats(d, [x for x in slides if text(x.get("headline"))], P)
    one = [x for x in slides if x.get("n") == 1 and x.get("agreed") is True]
    need(P, not one or text(s.get("presenter")) != "", "deck slide 1 is agreed, but deck.presenter is empty, so slide 1 says nobody "
         "presents it. Way out: slide 1's stop asks \"Who presents it? Your name and title as slide 1 should show them\"; save the "
         "answer in deck.presenter, then the slide.")
    pic = text(s.get("picture"))
    if pic:
        ok = (not os.path.isabs(pic) and ".." not in pic.replace("\\", "/").split("/") and os.path.isfile(pic)
              and os.path.splitext(pic)[1].lower() in (".png", ".jpg", ".jpeg", ".webp") and os.path.getsize(pic) <= 3_000_000)
        need(P, ok, f"deck.picture \"{pic}\" must be an image in this folder (png, jpg or webp, 3 MB at most), such as one of Build's "
             "screenshots in build-work/shots/.")
    contact_ok(d, text(s.get("contact")), P)
    inv = s.get("investors") or {}
    firms = [f for f in inv.get("firms") or [] if isinstance(f, dict)]
    ruled = [r for r in inv.get("ruled_out") or [] if isinstance(r, dict)]
    searched = [x for x in inv.get("searched") or [] if isinstance(x, dict) and text(x.get("query"))]
    begun = bool(firms or ruled or searched or (isinstance(inv.get("fewer"), dict) and inv["fewer"]))
    if begun or inv.get("kind"):
        odd = [f"{k} is \"{text(inv.get(k))}\"" for k in ("kind", "suggested") if text(inv.get(k)) and inv.get(k) not in MONEY_KINDS]
        if odd:
            P.append(f"deck.investors: {'; '.join(odd)}, which isn't one of the six kinds of money (capitals don't matter). What would "
                     f"pass: one of {'; '.join(MONEY_KINDS)}. Way out: save the student's pick, and your suggestion, as one of those.")
        else:
            need(P, inv.get("kinds_shown") is True and inv.get("suggested") in MONEY_KINDS and inv.get("kind") in MONEY_KINDS,
                 "deck.investors needs the kind of money first: show the student the six kinds, one plain line each, save kinds_shown "
                 f"true, your suggestion in suggested (with suggested_why), and the student's pick in kind. Kinds: {'; '.join(MONEY_KINDS)}.")
    if begun:      # the search starts from who is applying, so the applicant comes before any search, source or ruling out
        applicant_ok(inv.get("applicant"), P)
    for i, r in enumerate(ruled):
        check_ruled(i, r, P)
    both = sorted({name_core(text(f.get("name"))) for f in firms} & {name_core(text(r.get("name"))) for r in ruled} - {""})
    need(P, not both, f"deck.investors names {', '.join(both)} both as a source and as ruled out. Way out: keep it in one of the two: "
         "a source when the student meets every rule (or all but one step), ruled out when a condition on its page rules them out.")
    for i, f in enumerate(firms):
        need(P, text(f.get("name")) and is_link(f.get("link")) and f.get("checked") is True and text(f.get("stage"))
             and text(f.get("sector")) and text(f.get("portfolio")) and text(f.get("why")) and f.get("kind") == inv.get("kind"),
             f"deck.investors.firms[{i}] needs a name, its own public page opened (checked true), its kind (the student's pick, "
             f"\"{inv.get('kind') or 'not picked yet'}\"), who it backs (stage), what it backs (sector), one business it backed and why "
             "it fits. A source whose page won't open is dropped.")
        check_firm_evidence(i, f, P)
        check_round(f"deck.investors.firms[{i}] ({text(f.get('name'))})", f, P)
    if not final:
        return
    need(P, [x.get("n") for x in slides] == list(range(1, 11)), "deck.slides needs the 10 slides, numbered 1 to 10. There is no exit slide.")
    done = [k for k in OPTIONS if d["options"].get(k) == "done" and k != "deck"]
    for x in slides:
        n = x.get("n")
        need(P, x.get("agreed") is True, f"deck slide {n} isn't agreed yet. Way out: show it and ask the student to agree or edit.")
        need(P, not text(x.get("redo")), f"deck slide {n} still has redo (\"{text(x.get('redo'))}\"). Way out: redraft it from that "
             "option, show it, and on the student's agree save it with redo empty.")
        stale = [NAMES[k][1] for k in done if re.search(re.escape(NAMES[k][1]) + r"(?![\w-])", slide_said(x))]
        need(P, not stale, f"deck slide {n} still says to run {', '.join(stale)}, which is done. Way out: redraft the slide from "
             "what that option made, show it, and ask the student to agree it.")
    need(P, text(s.get("presenter")) != "", "deck.presenter is empty, so slide 1 says nobody is presenting. Way out: ask the student "
         "for their name (and title) as it should appear on slide 1.")
    shots = build_shots()
    need(P, pic or not shots, f"deck.picture is empty, but Build saved {len(shots)} screenshot(s) of the product in build-work/shots/, "
         "and slide 4 should show it working. Way out: look at them, show the student the one that shows it best, and save its path in deck.picture.")
    need(P, inv.get("asked") in ("yes", "no"), "deck.investors.asked must be the student's yes or no.")
    if inv.get("asked") == "yes":
        now = [f for f in firms if can_apply_now(f)]
        if len(now) < MONEY_TARGET:
            school = text(g(inv, "applicant", "school")).lower()
            wanted = [k for k in MONEY_SEARCHES if not (k == "the student's school" and school in ("", "none", "no school"))]
            fewer_ok(inv, wanted, f"deck.investors has {len(now)} source(s) the student can apply to now (every rule met, and a round "
                     f"open today or a deadline on or after {TODAY}); it needs {MONEY_TARGET} of the kind they picked, or the student's "
                     "call to finish with fewer", P, next_step=True)
            searches_account(searched, firms, ruled, P)


def searches_account(searched, firms, ruled, P):
    """On a short money list every search says which sources of the kind it led to opening, and each one is on the
    page: a source, or ruled out with its page's words. Nothing found and dismissed can leave the record unseen."""
    known = {name_core(text(x.get(k))) for x in firms + ruled for k in ("name", "aka") if text(x.get(k))}
    for j, x in enumerate(searched):
        op = x.get("opened")
        if not (isinstance(op, list) and all(text(n) for n in op)):
            P.append(f"deck.investors.searched[{j}] (\"{text(x.get('query'))[:60]}\") needs opened: the sources of this kind it led you "
                     "to open, by name, or [] when it turned up none. Way out: add them; each one is then a source or in ruled_out.")
            continue
        lost = [n for n in op if name_core(n) not in known]
        need(P, not lost, f"deck.investors.searched[{j}] opened {', '.join(lost)}, which is neither a source nor in ruled_out. Way out: "
             "put each one in ruled_out with the words on its page that rule the student out (or in firms if it fits), under the same name.")


def build_shots():
    folder = os.path.join("build-work", "shots")
    if not os.path.isdir(folder):
        return []
    return sorted(os.path.join(folder, f) for f in os.listdir(folder) if os.path.splitext(f)[1].lower() in (".png", ".jpg", ".jpeg", ".webp"))


def contact_ok(d, contact, P):
    """Slide 1's contact must work today: not a domain, LinkedIn Page or Instagram account the kit only suggested."""
    if not contact:
        return
    pub = d.get("public") or {}
    low = contact.lower()
    live = site_of(g(pub, "app", "address")) if g(pub, "app", "loads") is True else ""
    done_items = " ".join(text(x.get("item")).lower() for x in pub.get("checklist") or [] if isinstance(x, dict) and x.get("done") is True)
    for dom in [text(x.get("name")).lower() for x in pub.get("domains") or [] if isinstance(x, dict)]:
        if dom and dom in low and dom != live and dom not in done_items:
            P.append(f"deck.contact names {dom}, which the kit only suggested: nothing shows it is bought and live. Way out: use "
                     "something that works today (the live address, an email the student owns) or mark that checklist item done once it is.")
    for platform, shown in (("linkedin", "LinkedIn"), ("instagram", "Instagram")):
        hs = [text(h).lower() for h in g(pub, platform, "handles", default=[]) or [] if text(h)]
        if platform in low and any(re.search(rf"(?<![\w.]){re.escape(h)}(?![\w])", low) for h in hs) and platform not in done_items:
            P.append(f"deck.contact points to a {shown} handle the kit only suggested; the checklist doesn't show that "
                     "account made yet. Way out: use something that works today, or mark that checklist item done once it is.")


def size(v, most):
    """The length of a field against its limit, for a refusal that says what would pass."""
    return f"it is {len(text(v))} characters; up to {most} fit"


def check_rule_list(where, stage_seen, rules, P, checking=False, waiting=False):
    """Each condition a money source's page puts on who can apply, read against the student: the page's own words (as
    they stand in stage_seen), what it is about, the applicant fact it is read against, whether they meet it and why.
    waiting: a source ruled out only on its round, which the page lists to check when it opens next."""
    for j, r in enumerate(r for r in rules if isinstance(r, dict)):
        rw, rule = f"{where}.rules[{j}]", text(r.get("rule"))
        if not (rule and has_words(stage_seen, rule) and r.get("about") in RULE_ABOUT and r.get("meets") in MEETS
                and r.get("against") in APPLICANT_KEYS and text(r.get("because"))):
            bad = [k for k, ok in (("rule (its words aren't in stage_seen)", rule and has_words(stage_seen, rule)),
                                   (f"about ({', '.join(RULE_ABOUT)})", r.get("about") in RULE_ABOUT),
                                   (f"against ({', '.join(APPLICANT_KEYS)})", r.get("against") in APPLICANT_KEYS),
                                   (f"meets ({', '.join(MEETS)})", r.get("meets") in MEETS), ("because (one line)", text(r.get("because"))))
                   if not ok]
            P.append(f"{rw}: a rule is the page's own words, as they stand in stage_seen, with about, against, meets and because. "
                     f"Not yet right: {'; '.join(bad)}. Way out: copy the condition from stage_seen word for word (case, spacing and "
                     "quote marks don't matter).")
        elif r["meets"] == "no" and not checking and waiting:
            P.append(f"{where}: the student can't apply: \"{rule}\" ({text(r.get('because'))}), so it is ruled out on that rule, "
                     "not on its round, and isn't one to check when it opens next. Way out: save it in ruled_out on that rule: about "
                     f"\"{r.get('about')}\", against \"{r.get('against')}\", seen (that rule's words, from stage_link's page, and link that "
                     "page) and why_not (one line for this student); keep next only when the page says how it could fit.")
        elif r["meets"] == "no" and not checking:
            P.append(f"{where}: the student can't apply: \"{rule}\" ({text(r.get('because'))}). Way out: put it in ruled_out, with "
                     "that rule's words in seen, so the page shows why; then drop it and look for one this student can apply to: "
                     "start from their school, their city and their field.")
        elif r["meets"] == "after a step" and not text(r.get("step")):
            P.append(f"{rw} is \"after a step\": step says what the student does first (join, pay the fee, register the "
                     "business), as the page says it.")


def check_firm_evidence(i, f, P, checking=False):
    """Who it backs, what it backs and one business it backed each rest on a page that says so, with the words seen on
    it; the business it backed is dated, and a second name needs a page that links the two. Words are matched as words:
    case, spacing, quote marks and ellipses don't count. checking: a fix from the fresh check, which may turn a rule to "no"."""
    where = f"deck.investors.firms[{i}] ({text(f.get('name'))})"
    stage_seen, port_seen, port = text(f.get("stage_seen")), text(f.get("portfolio_seen")), text(f.get("portfolio"))
    staged = f.get("kind") not in ("venture funds", "angels", "accelerators and incubators") or STAGE_WORDS.search(stage_seen)
    need(P, is_link(f.get("stage_link")) and stage_seen and len(stage_seen) <= 800 and staged,
         f"{where}: stage needs stage_link (the page that says who can apply, or who it backs) and stage_seen, its words on "
         "that, whole sentences with every condition the page puts there (a place, a school, a stage, a kind of business, a "
         f"membership or fee), joined by \" ... \" when they sit apart ({size(stage_seen, 800)}; for funds, angels and "
         "accelerators they name the stage: pre-seed, seed, early stage...). Way out: open its eligibility or rules page, or drop it.")
    rules = f.get("rules") if isinstance(f.get("rules"), list) else []
    need(P, rules and all(isinstance(r, dict) for r in rules), f"{where} needs rules: each condition its page puts on who can "
         f"apply, read against the student (deck.investors.applicant): {{\"rule\" (the page's words, from stage_seen), \"about\" "
         f"({', '.join(RULE_ABOUT)}), \"against\" (the applicant fact it is read against: {', '.join(APPLICANT_KEYS)}), \"meets\" "
         f"({', '.join(MEETS)}), \"because\" (one line)}}, plus \"step\" when meets is \"after a step\".")
    check_rule_list(where, stage_seen, rules, P, checking)
    tie, tie_seen = f.get("tie"), text(f.get("tie_seen"))
    held = tie in TIES and tie_seen and has_words(text(f.get(TIES[tie])), tie_seen)
    if held and tie in ("this place", "this school"):       # the page's own words about who can apply, and a rule the student meets there
        held = any(isinstance(r, dict) and r.get("meets") == "yes" and r.get("about") in ("place", "school or who") for r in rules)
    need(P, held, f"{where} needs tie, what ties it to this product, and tie_seen, the page's words that show it: \"same field\" "
         "(words in sector_seen that name the product's own field), \"a business like this one\" (words in portfolio_seen about a "
         "business that sells the same thing or to the same customers), \"this place\" or \"this school\" (the page's own words "
         "about who can apply, in stage_seen, that name their place or school, with a rule about the place or school the student "
         "meets). A general group (small businesses, startups, students, any industry) is no tie. Way out: find the words on its "
         "pages, or drop it and look for a source tied to this product.")
    sector_seen = text(f.get("sector_seen"))
    need(P, is_link(f.get("sector_link")) and 0 < len(sector_seen) <= 400,
         f"{where}: sector needs sector_link (the page that says what it backs: its focus, its portfolio headings, the programme's "
         f"industry) and sector_seen, the words there ({size(sector_seen, 400)}). Way out: copy them, or write the sector as the page does.")
    pd = text(f.get("portfolio_date"))
    need(P, re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", pd) is not None and pd[:4] <= TODAY[:4],
         f"{where}: portfolio_date is the date the evidence of fit shows (the deal, the cohort, the award: YYYY-MM-DD, YYYY-MM or "
         "YYYY), so the page and the deck can show how recent it is. Way out: copy it from the page; if the page shows no date, "
         "find a dated one (a news page about the round, the cohort page) or drop it.")
    aka = text(f.get("aka"))
    if aka:
        both = text(f.get("aka_seen"))
        need(P, is_link(f.get("aka_link")) and has_words(both, name_core(aka)) and has_words(both, name_core(text(f.get("name")))),
             f"{where}: aka \"{aka}\" needs aka_link, an opened page that links the two names, and aka_seen, the words on it that "
             "name both. Way out: open the firm's about page or a news page that says both names, or leave aka out.")
    if not (is_link(f.get("portfolio_link")) and port_seen and len(port_seen) <= 400):
        return P.append(f"{where}: the portfolio company needs portfolio_link, a page that names the firm and the company "
                        "(the firm's portfolio page, or a news page about the round), and portfolio_seen, the words on it "
                        f"({size(port_seen, 400)}). The company's own homepage doesn't count unless it names the firm.")
    need(P, has_words(port_seen, port), f"{where}: portfolio_seen doesn't name {port}. Way out: copy the words on the page "
         "that name it, or pick a business the page names. The portfolio field holds its name only (what it does goes in portfolio_what).")
    if site_of(f.get("portfolio_link")) != site_of(f.get("link")):
        names = [n for n in (text(f.get("name")), aka) if n]
        need(P, any(has_words(port_seen, name_core(n)) for n in names), f"{where}: portfolio_link isn't on its own site, so "
             "portfolio_seen must name it too (a news page about the round does), by either of its names. Way out: use its own portfolio page, "
             "or, when the page calls it by another name (its school's name in front, a former name), give aka with aka_link and aka_seen, "
             "a page that names both; never swap it for a source that fits the student less.")


def dates_in_words(words):
    """Every date the words show with its day, or a month with its year, as the page writes it (date_mentions):
    {"said", "start", "y", "m", "d", "y_from"}, y None when no year is written or given by a term near it ("Spring '21"
    gives "February 19" its year), and d None for a month and year ("November 2026"). A day and month written only as
    numbers with no year (2/19), or a month on its own, isn't read as a round's date."""
    return [x for x in date_mentions(words) if x["kind"] == "date" and not x["alt"] and x["form"] in ("ymd", "mdy", "dmy", "num", "my")]


def date_vs_today(x):
    """-1 when a date as the page writes it is before today, 0 today (or this month, for a month and year), 1 after, and
    None when it can't tell (no year)."""
    ty, tm, td = (int(v) for v in TODAY.split("-"))
    if x["y"] is None:
        return None
    a, b = ((x["y"], x["m"]), (ty, tm)) if x["d"] is None else ((x["y"], x["m"], x["d"]), (ty, tm, td))
    return (a > b) - (a < b)


def opening_date(words, x):
    """The words just before a date make it the day the round opens: "opened" or "since" (it opened then), or "opens",
    "open from", "starting" (it opens then)."""
    m = OPENS_BEFORE.search(words[max(0, x["start"] - 40):x["start"]])
    return "" if not m else ("opened" if re.search(r"\bopened\b|\bsince\b", m.group(0), re.I) else "opens")


def opens_later(words):
    """The date the words give for a round that opens after today ("Applications open January 5, 2027"), or "". With no
    year written, the date nearest today is read."""
    for x in dates_in_words(words):
        if opening_date(words, x) != "opens":
            continue
        when = date_vs_today(x)
        if when is None:
            ty = int(TODAY[:4])
            near = min((datetime.date(y, x["m"], min(x["d"] or 1, 28 if x["m"] == 2 else 30)) for y in (ty - 1, ty, ty + 1)),
                       key=lambda dt: abs((dt - datetime.date.fromisoformat(TODAY)).days))
            when = 1 if near.isoformat() > TODAY else 0
        if when == 1:
            return x["said"]
    return ""


def round_open_problem(seen, dl):
    """Why a round's page words don't show it open today, or "" when they do: words that say so (open, accepting,
    rolling, any time), none that say it closed, ended, passed or opens later, and a deadline the words show. A date in
    the words that has passed, or has no year, must be the saved deadline, so a closing date already gone is never read as open."""
    shut = NOT_OPEN_WORDS.search(seen)
    if shut:
        return f"round_seen says the round isn't open today (\"{shut.group(0)}\")"
    later = opens_later(seen)
    if later:
        return f"round_seen says the round opens later ({later})"
    if not OPEN_WORDS.search(seen):
        return "round_seen has no words that say applications are open"
    if DATE.match(dl):
        return "" if date_in(seen, dl) else (f"deadline {dl} isn't in round_seen: its day and month as the page writes them, and its "
                                             "year where the words show one, written (2021, '21) or by a term near it (\"Spring '21\" is 2021)")
    if dl not in ("", "rolling"):
        return f"deadline is \"{dl}\""
    if dl == "rolling" and not ROLLING_WORDS.search(seen):
        return "deadline is \"rolling\", but round_seen doesn't say rolling, any time or year-round"
    for x in dates_in_words(seen):
        if opening_date(seen, x):
            continue
        when = date_vs_today(x)
        if when is None:
            return f"round_seen shows {x['said']} without its year, and deadline is {dl or 'empty'}"
        if when < 0:
            return f"round_seen shows {x['said']}, which has passed, and deadline is {dl or 'empty'}"
    return ""


def open_now(f):
    """An opened page shows a round open today: "open now" (its words say so, no word says it closed or opens later, and
    no date past), or a deadline on or after today whose words don't say the round closed or opens later. The round's
    words decide, not only the round it was saved as."""
    dl, seen = text(f.get("deadline")), text(f.get("round_seen"))
    if f.get("round") == "open now":
        return not round_open_problem(seen, dl) and not (DATE.match(dl) and dl < TODAY)
    return (f.get("round") == "deadline" and DATE.match(dl) is not None and dl >= TODAY
            and not NOT_OPEN_WORDS.search(seen) and not opens_later(seen))


def past_year_page(link):
    """The year a page's address dates it to, when that is before this year ("/news/2025/...", "spring-2025-event"), or
    None. Such a page is a story, post or event page about a past round: it shows that round, not today's."""
    rest = re.sub(r"^https?://[^/?#]+", "", link or "")
    years = [int(y) for y in ADDRESS_YEAR.findall(rest)]
    return max(years) if years and max(years) < int(TODAY[:4]) else None


def closing_ahead(words):
    """A date in the words that applications close by and that is today or later ("Apply by Friday, January 29, 2027"), or ""."""
    for x in dates_in_words(words):
        when = date_vs_today(x)
        if when is not None and when >= 0 and not opening_date(words, x) and CLOSES_BEFORE.search(words[max(0, x["start"] - 40):x["start"]]):
            return x["said"]
    return ""


def waiting_open(r):
    """Why a source saved to wait for its next round shows a round open today, or "": a last date seen that is today or
    later, a closing date still ahead in its words, or words that say applications are open with no date gone."""
    seen, dl = text(r.get("seen")), text(r.get("deadline"))
    if DATE.match(dl) and dl >= TODAY:
        return f"its deadline, {dl}, is today or later"
    ahead = closing_ahead(seen)
    if ahead:
        return f"seen shows applications close {ahead}, which is still ahead"
    if not round_open_problem(seen, ""):
        return "seen says applications are open"
    return ""


def check_waiting(where, r, P, checking=False):
    """A source ruled out only on its round waits under "Check when it opens next", which tells the student they could
    apply to its next round. So who can apply is read against them first, as for a source (a condition they can't meet
    rules it out on that condition instead), and its round is read on its own apply or dates page as it stands today:
    never a page dated to a past year, and never a round that is open. checking: a fix from the fresh check, which may
    find a rule they can't meet, or a round open today (both are moved by the save)."""
    yr = past_year_page(r.get("link"))
    need(P, yr is None, f"{where} is ruled out on its round, read on {text(r.get('link'))}, a page whose address dates it to {yr}: a "
         "news story, post or event page about a past round shows that round, not whether a later one is open today. Way out: open "
         f"{text(r.get('name'))}'s own apply or dates page (its own site) and save what it shows today: a round open now or a deadline "
         "still ahead makes it a source (firms, once its rules are read); otherwise link that page, with its words and the last date seen there.")
    why = waiting_open(r)
    if why and not checking:
        P.append(f"{where} is saved to check when it opens next, but {why}: its round is open today. Way out: read its rules against "
                 "the student and save it in firms (it counts when every rule is met), or, if those words are about another round or "
                 "event, quote only the words about the round that closed, with its last date.")
    stage_seen = text(r.get("stage_seen"))
    rules = r.get("rules") if isinstance(r.get("rules"), list) else []
    if not (is_link(r.get("stage_link")) and 0 < len(stage_seen) <= 800 and rules and all(isinstance(x, dict) for x in rules)):
        return P.append(f"{where} waits for its next round, so the page tells the student they could apply then: who can apply is "
                        "read against them first, as for a source. It needs stage_link (the page that says who can apply), stage_seen "
                        "(its words on that, whole sentences with every condition the page puts there: a place, a school, a stage, a "
                        f"kind of business, a membership or fee; joined by \" ... \" when they sit apart; {size(stage_seen, 800)}) and "
                        "rules, one per condition: {\"rule\" (its words, from stage_seen), \"about\", \"against\" (the applicant fact), "
                        "\"meets\" (yes or after a step), \"because\"}. Way out: open its eligibility or rules page and read it against "
                        "deck.investors.applicant; a condition the student can't meet rules it out on that condition instead.")
    check_rule_list(where, stage_seen, rules, P, checking, waiting=True)


def check_round(where, x, P, ruled=False):
    """What a money source's own page shows about applying now, with the date: only a round open today, or a deadline on
    or after today, puts it under "You can apply to these now"; the rest wait under "Check when it opens next"."""
    dl, seen = text(x.get("deadline")), text(x.get("round_seen" if not ruled else "seen"))
    if ruled:
        if x.get("about") == "deadline or round" and x.get("checked") is True:
            need(P, (DATE.match(dl) and date_in(seen, dl)) or dl == "no date found",
                 f"{where} is ruled out on its deadline or round, so deadline is the last date seen on its page, YYYY-MM-DD, with that date "
                 "in seen (day and month as the page shows them; its year where seen shows one, written or by a term near it, "
                 "\"Spring '21\" being 2021), or exactly \"no date found\". Way out: copy it from the page, as the page writes it, "
                 "never with a year it doesn't show.")
        return
    r = x.get("round")
    way = ("Way out: open its apply or dates page and save round: \"open now\" (its words say applications are open, rolling or "
           "accepted any time: in round_seen), \"deadline\" (deadline is the date, YYYY-MM-DD, as round_seen shows it), \"closed\" "
           "(the last round has passed: deadline is the last date seen) or \"none found\" (no open round or date on any page opened), "
           "with round_link, the page that shows it. Only an open round, or a deadline on or after today, counts as apply now.")
    if r not in ROUNDS:
        return P.append(f"{where} needs round, what its own page shows about applying now (it is \"{text(r) or 'missing'}\"). {way}")
    if r == "none found":
        return need(P, not dl or dl == "no date found" or re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", dl),
                    f"{where}: round is \"none found\", so deadline is empty, \"no date found\", or the last date seen (YYYY, YYYY-MM or YYYY-MM-DD). {way}")
    if not (is_link(x.get("round_link")) and 0 < len(seen) <= 400):
        return P.append(f"{where}: round is \"{r}\", so it needs round_link (the page that shows it) and round_seen, the page's words "
                        f"with the date or the open round ({size(seen, 400)}). {way}")
    yr = past_year_page(x.get("round_link"))
    if yr is not None:
        return P.append(f"{where}: its round is read on {text(x.get('round_link'))}, a page whose address dates it to {yr}: a news "
                        "story, post or event page about a past round shows that round, not whether one is open today. Way out: read "
                        "the round on its own apply or dates page as it stands today (its own site), and save what that page shows.")
    if r == "open now":
        why = round_open_problem(seen, dl)
        need(P, not why, f"{where}: round is \"open now\", so round_seen holds the page's words that say so (open, accepting, rolling, "
             f"any time), with no word that the round closed, ended, passed or opens later, and deadline is empty, \"rolling\" (the words "
             f"say so) or the closing date as round_seen shows it. Here {why}. A date in the words that has passed, or has no year, goes "
             "in deadline when it is when applications close (a date before today waits under \"Check when it opens next\"); if it is "
             "about something else, or the page shows more than one round, quote only the page's words about the round you save. "
             f"Words that say the round closed or opens later are round \"closed\" or \"none found\". {way}")
    else:
        need(P, DATE.match(dl) and date_in(seen, dl), f"{where}: round is \"{r}\", so deadline is {'the date' if r == 'deadline' else 'the last date seen'}, "
             f"YYYY-MM-DD (it is \"{dl or 'missing'}\"), and round_seen shows it, day and month as the page writes them (its year "
             f"where the words show one, written or by a term near it). {way}")


def applicant_ok(ap, P):
    """Who the student is, as an application asks it, in their words and confirmed, before any source is saved."""
    ap = ap if isinstance(ap, dict) else {}
    need(P, text(ap.get("what")) and ap.get("sells") in APPLICANT_SELLS and ap.get("stage") in APPLICANT_STAGES
         and text(ap.get("registered")) and text(ap.get("where")) and text(ap.get("school"))
         and ap.get("label") == "your words" and ap.get("confirmed") is True,
         "deck.investors.applicant comes before any source or search: who the student is, as an application asks it, confirmed by them: "
         f"what (the product and who it is for, one line), sells (one of: {'; '.join(APPLICANT_SELLS)}), stage (one of: {'; '.join(APPLICANT_STAGES)}), "
         "registered (yes or no: is there a registered business), where (their city or area), school (theirs, or "
         "\"none\"), label \"your words\", confirmed true. Way out: ask each fact launch.json doesn't hold as its own question, "
         "then show the whole of it and save it on their yes.")
    unknown = [k for k in APPLICANT_ASKED if text(ap.get(k)) and (NOT_KNOWN.search(text(ap[k])) or (k == "registered" and ap[k] not in ("yes", "no")))]
    need(P, not unknown, "deck.investors.applicant: " + "; ".join(f"{k} is \"{text(ap.get(k))}\"" for k in unknown) + ". Only the student "
         "can say this, and the search starts from it (their school's own money first, then their city). Way out: ask them, one "
         "question each: " + " ".join(f"\"{APPLICANT_ASKED[k]}\"" for k in unknown) + " Save their answers, then search.")


def rules_met(f):
    rules = [r for r in f.get("rules") or [] if isinstance(r, dict)]
    return bool(rules) and all(r.get("meets") == "yes" for r in rules)


def can_apply_now(f):
    """Every rule met today, and a round open today (or a deadline on or after today) on an opened page."""
    return rules_met(f) and open_now(f)


def fewer_ok(s, wanted, said, P, next_step=False):
    """A list short of its target ends only on the student's call, after a search that covered what it should. A short
    money list also ends with the first step the student picked for this week, so even an empty list leaves one."""
    covered = {x.get("for") for x in s.get("searched") or [] if isinstance(x, dict) and text(x.get("query"))}
    missing = [k for k in wanted if k not in covered]
    fewer = s.get("fewer") if isinstance(s.get("fewer"), dict) else {}
    ruled = " (each one opened and not kept is in ruled_out, with its page's words)" if next_step else ""
    if missing:
        return P.append(f"{said}. Way out: search for what is missing ({'; '.join(missing)}) and save each search in searched, "
                        "{\"for\", \"query\"}; then, if it is still short, tell the student how many fit, what the search covered and "
                        f"why the others were ruled out{ruled}, and ask: keep looking, or finish with these?")
    step = (", \"next\": the first step they picked for this week (from what the search found: a source's date, the step an "
            "\"after a step\" source asks, the next round of one ruled out, the office that runs this kind of money, or another kind)"
            if next_step else "")
    need(P, fewer.get("decision") == FEWER and text(fewer.get("said")) and fewer.get("label") == "your words" and (text(fewer.get("next")) or not next_step),
         f"{said}. Way out: tell the student how many fit, what the search covered and why the others were ruled out{ruled}, and ask: "
         f"keep looking, or finish with these? On finish, save fewer: {{\"decision\": \"{FEWER}\", \"said\": their words{step}, \"label\": \"your words\"}}.")


def check_ruled(i, r, P, checking=False):
    """A money source opened and not kept: the page's own words that rule the student out, read against them, and when
    or how it could fit if the page says. The page lists it, so the student sees why; the fresh check confirms it.
    checking: a fix from the fresh check, which may find the student meets it (REOPENED)."""
    where = f"deck.investors.ruled_out[{i}] ({text(r.get('name')) or 'no name'})"
    if not (text(r.get("name")) and is_link(r.get("link")) and isinstance(r.get("checked"), bool)):
        return P.append(f"{where} needs name, link (its own page that says who can apply, or when) and checked (true once opened, "
                        "false when it wouldn't open).")
    if r["checked"] is False:
        return
    seen, why, nxt = text(r.get("seen")), text(r.get("why_not")), text(r.get("next"))
    shape = [k for k, ok in ((f"seen, the page's words that rule this student out, whole sentences joined by \" ... \" ({size(seen, 800)})", 0 < len(seen) <= 800),
                             (f"about ({', '.join(RULED_ABOUT)})", r.get("about") in RULED_ABOUT), ("meets \"no\"", r.get("meets") in MEETS),
                             (f"why_not, one line for this student ({size(why, 300)})", 0 < len(why) <= 300),
                             (f"next, only when the page says when or how it could fit ({size(nxt, 300)})", len(nxt) <= 300),
                             (f"against, the applicant fact it is read against ({', '.join(APPLICANT_KEYS)}; not needed for a deadline or round)",
                              r.get("against") in APPLICANT_KEYS or r.get("about") == "deadline or round")) if not ok]
    if shape:
        return P.append(f"{where}: a source opened and ruled out says why, from its page. Not yet right: {'; '.join(shape)}. Way out: "
                        "copy the words from its eligibility, rules or dates section.")
    check_round(where, r, P, ruled=True)
    if r.get("about") == "deadline or round":
        check_waiting(where, r, P, checking)
    if r["meets"] != "no" and not checking:
        P.append(f"{where}: meets is \"{r['meets']}\": its page doesn't rule the student out on \"{seen[:120]}\". Way out: read every "
                 "rule its page states against the student and save it in firms (it counts when every rule is met; one step "
                 "first lists it apart), or, when another condition on its page does rule them out, put that condition's words in seen.")


def numbers(s):
    return {x.replace(",", "") for x in re.findall(r"\d[\d,]*(?:\.\d+)?", s or "")}


def check_place(i, p, P):
    """One place on the customer list, checked as it is written: the page was opened, the date is the page's own and
    current, and every number in the why is on the page."""
    where = f"customer.list.places[{i}] ({text(p.get('name')) or 'no name'})"
    if not (text(p.get("name")) and p.get("type") in PLACE_TYPES and text(p.get("where")) and is_link(p.get("link"))
            and p.get("checked") in (True, False) and text(p.get("why")) and p.get("fit") in PLACE_FIT):
        return P.append(f"{where} needs name, type ({', '.join(PLACE_TYPES)}), where (\"online\" or the place), link (its public page), "
                        f"checked (true or false), why, and fit: \"{PLACE_FIT[0]}\" (people at the moment they need this, as the "
                        f"profile's moment says) or \"{PLACE_FIT[1]}\".")
    act = text(p.get("active"))
    if p.get("checked") is False:
        return need(P, act == "not checked", f"{where} wasn't opened (checked false), so active is exactly \"not checked\". It stays "
                    "on the list, marked, and doesn't count toward the mix.")
    seen = text(p.get("seen"))
    need(P, 0 < len(seen) <= 300, f"{where} needs seen: the few words on its page that show these customers are there "
         f"(a thread title, a group's description, an event's name; {size(seen, 300)}).")
    al = text(p.get("active_link"))
    if al:
        need(P, is_link(al) and DATE.match(act), f"{where}: active_link is the page that shows its latest dated sign of life when "
             "its own page shows none (its events or news page, its own social account, a news story that names it), so it goes "
             "with a date in active and the words around it in active_seen. Way out: give the date, or leave active_link out.")
    if act == "no date shown":
        pass
    elif DATE.match(act):
        need(P, date_in(text(p.get("active_seen")), act), f"{where}: active is {act}, so active_seen needs the words on the page "
             "around that date, with its day and month. Way out: open the events or posts page and copy the latest (or next) date as it shows.")
        if p.get("type") == "event":
            need(P, act >= TODAY, f"{where} is an event dated {act}, which has passed. Way out: give its next date from the page, or drop it.")
        else:
            year_ago = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=365)).isoformat()
            need(P, act >= year_ago, f"{where} shows nothing since {act}, over a year ago. Way out: drop it, or find where these people talk now.")
    else:
        P.append(f"{where}: active is \"{act}\". Way out: the latest or next date the page shows, as YYYY-MM-DD with active_seen, "
                 "or exactly \"no date shown\".")
    extra = unshown(needs_of(text(p.get("why"))), seen + " ... " + text(p.get("active_seen")))
    need(P, not extra, f"{where}: why says {', '.join(extra)}, which isn't in seen or active_seen (a date is read as the page "
         "writes it). Way out: state only what the page shows, as it shows it (a time listed beside one service belongs to that service).")
    need(P, p.get("scope") in PLACE_SCOPES, f"{where} needs scope: \"local\" (in the area the student named), \"online\" (where they "
         "gather online) or \"national\" (a national body, listed after the places they can reach this week).")
    if p.get("scope") in ("local", "online"):
        rs = text(p.get("reach_seen"))
        need(P, p.get("reach") in REACH and 0 < len(rs) <= 300, f"{where} needs reach, how the founder can reach it this week "
             f"({'; '.join(f'{k}: {v}' for k, v in REACH.items())}), and reach_seen, the words on the page that show it (\"New post\", "
             f"\"Join the group\", \"Contact us\", the event's date and place; {size(rs, 300)}). A page nobody can post on, "
             "attend or contact is a guide, not a place: drop it or mark it national.")
        if p.get("reach") == "attend" and DATE.match(act):
            soon = (datetime.date.fromisoformat(TODAY) + datetime.timedelta(days=7)).isoformat()
            need(P, TODAY <= act <= soon, f"{where}: reach is attend, but its date {act} isn't in the next 7 days. Way out: reach is "
                 "contact (the organiser's public page or form) when the event is later, or pick a sooner event.")


def reachable_undated(p):
    """Opened, in the area or online, reachable this week, but no dated sign of life found on any of its pages."""
    return p.get("checked") is True and p.get("scope") in ("local", "online") and p.get("reach") in REACH and text(p.get("active")) == "no date shown"


def leads(p):
    """A place the list leads with: opened, in the area or online, active in the last 90 days (or meeting in the next 90),
    and reachable this week."""
    act = text(p.get("active"))
    if not (p.get("checked") is True and p.get("scope") in ("local", "online") and p.get("reach") in REACH and DATE.match(act)):
        return False
    today = datetime.date.fromisoformat(TODAY)
    return (today - datetime.timedelta(days=LEAD_DAYS)).isoformat() <= act <= (today + datetime.timedelta(days=LEAD_DAYS)).isoformat()


def check_customer(d, s, final, P):
    for f in s.get("money") or []:
        need(P, isinstance(f, dict) and f.get("label") != "AI's guess, to test", "customer.money only holds what a source or the student gives, never a guess.")
    for i, o in enumerate(s.get("objections") or []):
        need(P, isinstance(o, dict) and o.get("pillar") in PILLARS, f"customer.objections[{i}] needs its pillar: {'; '.join(PILLARS)}.")
    lst = s.get("list") or {}
    places = [p for p in lst.get("places") or [] if isinstance(p, dict)]
    for i, p in enumerate(places):
        check_place(i, p, P)
    if not final:
        return
    for k in ("who", "gathers"):
        need(P, isinstance(s.get(k), list) and s.get(k), f"customer.{k} needs at least one labelled fact.")
    need(P, isinstance(s.get("moment"), dict) and text(s["moment"].get("text")) and s["moment"].get("label") in LABELS,
         "customer.moment needs the moment they need this (when, and what just happened), as a labelled fact. The list looks for "
         "people in that moment first.")
    for k in ("uses", "buys", "pays"):
        need(P, isinstance(s.get(k), dict) and text(s[k].get("text")), f"customer.{k} needs an answer (Adam's who uses, who buys, who pays).")
        if isinstance(s.get(k), dict) and NOT_KNOWN.search(text(s[k].get("text"))):
            need(P, text(s[k].get("to_find_out")), f"customer.{k} is not known yet, so it needs to_find_out: the one question that "
                 "settles it, to ask the first people reached this week (for example, who would pay for it: you, or someone else?). "
                 "Way out: draft it, show it with the profile, and save it.")
    need(P, bool(s.get("objections")), "customer.objections needs what would stop them buying, each with its pillar.")
    objs = [o for o in s.get("objections") or [] if isinstance(o, dict)]
    if objs and not any(o.get("label") in ("your words", "from your interviews", "from the checked sources") for o in objs):
        looked = [x for x in s.get("objections_searched") or [] if isinstance(x, dict) and text(x.get("where")) and text(x.get("query"))]
        need(P, len(looked) >= 2, "customer.objections are all AI's guesses. Before guessing, look where these customers complain: "
             "low-star reviews of the competitors or of what they use today, forum threads about the problem. An objection found "
             "there is a fact from the checked sources (with its link). Way out: search, and save each search in "
             "objections_searched, {\"where\", \"query\"} (2 or more), with what it found.")
    need(P, s.get("confirmed") is True, "customer.confirmed: the student hasn't confirmed the profile yet.")
    need(P, lst.get("asked") in ("yes", "no"), "customer.list.asked must be the student's yes or no.")
    if lst.get("asked") != "yes":
        return
    area = d.get("area") or {}
    need(P, text(area.get("text")) != "", "area is empty, so the list can't start where the customers are. Way out: ask the student once "
         "where their first customers are (a city or area, or an online place, or \"not known yet\") and save it in area.")
    kind = lst.get("kind", "people") if lst.get("kind", "people") in LIST_SEARCHES else "people"
    short = list_short(d, places, kind)
    covered = {x.get("for") for x in lst.get("searched") or [] if isinstance(x, dict) and text(x.get("query"))}
    missing = [k for k in LIST_SEARCHES[kind] if k not in covered]
    need(P, not missing, f"customer.list needs searched, the searches done, each {{\"for\", \"query\"}}, covering: "
         f"{'; '.join(LIST_SEARCHES[kind])}. Missing: {'; '.join(missing)}. Way out: run those searches (the organisations that run or "
         "represent the place where these customers are come first: their councils, associations, offices and their sub-groups) and save each.")
    if short and not missing:
        fewer_ok(lst, LIST_SEARCHES[kind], f"customer.list is short of what a founder needs this week: {'; '.join(short)}", P)


def list_short(d, places, kind):
    """What the customer list is short of: places to reach this week (opened, local or online, a dated sign of life in
    the last 90 days, a way in), local ones when the area is a place, opened places, where they meet, in the moment."""
    area = d.get("area") or {}
    checked = [p for p in places if p.get("checked") is True]
    lead = [p for p in checked if leads(p)]
    t, out = LIST_TARGETS, []
    if len(lead) < t["lead"]:
        out.append(f"{len(lead)} of {t['lead']} places to reach this week with a dated sign of life in the last {LEAD_DAYS} days")
    if area.get("kind") == "place" and len([p for p in lead if p.get("scope") == "local"]) < t["local"]:
        out.append(f"{len([p for p in lead if p.get('scope') == 'local'])} of {t['local']} of them in {text(area.get('text'))}")
    if len(checked) < t["opened"]:
        out.append(f"{len(checked)} of {t['opened']} opened places")
    if kind == "people":
        meet = [p for p in checked if p.get("type") in GATHER_TYPES]
        if len(meet) < t["meet"]:
            out.append(f"{len(meet)} of {t['meet']} where they talk or meet")
        moment = [p for p in checked if p.get("fit") == PLACE_FIT[0]]
        if len(moment) < t["moment"]:
            out.append(f"{len(moment)} of {t['moment']} that reach them in the moment")
    return out


def check_competitor(i, c, P):
    """One competitor, checked as it is written: a price only as its page states it, and where it came from."""
    where = f"pricing.competitors[{i}] ({text(c.get('name')) or 'no name'})"
    need(P, text(c.get("name")) and is_link(c.get("link")) and c.get("checked") in (True, False),
         f"{where} needs a name, its link and checked (true when the page opened, false when it wouldn't).")
    note = c.get("price_note")
    if isinstance(note, dict) and (text(note.get("text")) or text(note.get("label"))):
        need(P, text(note.get("text")) and note.get("label") in LABELS, f"{where}.price_note is a labelled fact: {{\"text\", \"label\"}}, "
             "\"from the checked sources\" with the link when the page says it, \"AI's guess, to test\" when you worked it out. Or leave it out.")
    elif note is not None and not isinstance(note, dict):
        P.append(f"{where}.price_note is a labelled fact: {{\"text\", \"label\"}}, plus the link if it is from a page. Or leave it out.")
    price = text(c.get("price"))
    if c.get("checked") is False:
        return need(P, price in ("", "not checked"), f"{where} wasn't opened (checked false), so its price is \"not checked\": no price "
                    "can come from a page nobody opened. It is listed, marked, and doesn't count toward the 5 to 8.")
    need(P, is_link(c.get("price_source")), f"{where} needs price_source, the page the price (or \"no public price\") was read on.")
    if price.lower().startswith("no public price"):
        return need(P, price.lower() == "no public price", f"{where}.price is \"{price}\". Way out: write exactly "
                    "\"no public price\", and put anything else (a trial, how they price) in price_note, labelled.")
    if not (price and len(price) <= 100 and re.search(r"\d|\bfree\b", price, re.I)):
        return P.append(f"{where}.price is \"{price[:60]}\": it holds only the price the page states (a number or free, 100 characters "
                        "at most), or exactly \"no public price\". Way out: move the rest to price_note, labelled.")
    need(P, DATE.match(text(c.get("price_date"))) is not None, f"{where} needs price_date, the date you saw the price.")
    seen = text(c.get("price_seen"))
    if not (0 < len(seen) <= 300):
        return P.append(f"{where} needs price_seen: the words on the page around the price, as it shows them ({size(seen, 300)}).")
    missing = unshown(needs_of(price), seen)
    need(P, not missing, f"{where}.price has {', '.join(missing)}, which isn't in price_seen. Way out: copy the price as the page states it.")
    units = {u.rstrip("s") for u in re.findall(r"(?:\bper\b|\ba\b|\ban\b|/|\beach\b)\s*([a-z]{2,})", price.lower())}
    lost = [u for u in sorted(units) if u not in seen.lower()]
    need(P, not lost, f"{where}.price says per {', '.join(lost)}, but price_seen doesn't. Way out: give the price with the unit the page "
         "gives, and nothing more (a range on the page is not per person unless the page says so).")
    if third_party(c):
        need(P, page_date_ok(text(c.get("price_page_date"))),
             f"{where}: the price is from {host(c['price_source'])}, not {host(c['link'])}, so it needs price_page_date: the date that page "
             "shows (published or updated: YYYY-MM-DD, or YYYY-MM or YYYY when it shows only those, as \"Spring '21\" is 2021), or "
             "exactly \"no date shown\". The page and the deck say where it came from and how old it is.")


def check_value(s, P):
    val = s.get("value") or {}
    if not any(text(str(val.get(k, ""))) for k in ("low", "base", "high")):
        return
    need(P, val.get("label") in LABELS, "pricing.value needs its own label: \"AI's guess, to test\" when you worked it out, "
         "\"your words\" when the student gave it.")
    need(P, val.get("basis") in VALUE_BASES, f"pricing.value.basis says what the value is: {'; '.join(VALUE_BASES)}. Ask whether they "
         "pay for this job today: if they do, it is \"replaces spending\".")
    if val.get("basis") == "replaces spending":
        now = val.get("spend_now")
        spent = own_amounts(now) if isinstance(now, dict) else set()
        need(P, isinstance(now, dict) and now.get("label") in LABELS and spent, "pricing.value.spend_now is what they already pay for this "
             "job today, a labelled fact with its amount (\"$15 a week at the laundromat\", with its page or the student's words).")
        base = text(g(val, "working", "base"))
        left = base.rsplit("=", 1)[0] if "=" in base else base
        need(P, not spent or amounts(left) & spent, "pricing.value replaces money they already spend, so the base value counts that "
             "money: pricing.value.working.base starts from spend_now's amount (\"$15 a week + 1 hour x $16 = $31\"). The price is "
             "then set against what they pay now, not as a share of time saved.")
    if val.get("label") == "your words":
        return
    work = val.get("working") or {}
    for k in ("low", "base", "high"):
        got = amounts(text(str(val.get(k, ""))))
        res = arithmetic(text(work.get(k))) if isinstance(work, dict) else None
        if res is None:
            P.append(f"pricing.value.working.{k} needs the sum behind the {k} value, as numbers joined by x, /, + or -, then = and "
                     "the result (\"2 hours x $45 = $90\"). Every number in it comes from an assumption below it.")
            continue
        calc, shown = res
        ok = abs(calc - shown) <= max(0.5, 0.02 * abs(shown)) and (not got or any(abs(a[1] - shown) <= max(0.5, 0.02 * shown) for a in got))
        need(P, ok, f"pricing.value.working.{k} works out to {round(calc, 2)}, but it says {shown} and the {k} value is "
             f"\"{text(str(val.get(k, '')))}\". Way out: fix the sum or the value so they match.")


VALUE_BASES = ["time saved", "money saved", "money made", "risk avoided", "replaces spending"]
BASIS_LINE = {"time saved": "The value is the time it saves them.", "money saved": "The value is the money it saves them.",
              "money made": "The value is the money it makes them.", "risk avoided": "The value is the risk it takes away.",
              "replaces spending": "The value is what they already spend on this, which it replaces."}


def value_line(val):
    """Low, base and high value as one English sentence, whatever words the per-what was saved in ("customer, over one
    semester", "per customer per week", "a letter"): a bare noun gets "per", and the sentence ends in one full stop."""
    per = clause(val.get("per"))
    if per and not re.match(r"(?:per|a|an|each|every|for|over|in|across)\b|/", per, re.I):
        per = "per " + per
    return stop(f"Low {text(str(val.get('low', '')))}, base {text(str(val.get('base', '')))}, high {text(str(val.get('high', '')))}"
                + (f" {per}" if per else ""))


def searched_ok(s, P):
    """Checked when the competitors are saved (the competitor stop), not only at the end."""
    searched = [text(q) for q in s.get("searched") or [] if text(q)]
    need(P, len(searched) >= 4 and any(re.search(r"\bfree\b", q, re.I) for q in searched)
         and any(re.search(r"\b(template|generator|tool|app|software|service|kit|maker)s?\b", q, re.I) for q in searched),
         "pricing.searched needs the searches you ran for competitors (4 or more), including one for a free way to do the job and one "
         "for a tool, app, template or service made for exactly this job. Way out: run them, add what they find, and save them "
         "with the competitors.")


# A reply around a pick ("Yes: $65 a week", "OK, go with $60", "Sure, $5"): the pick saves only the price chosen.
REPLY_LEAD = re.compile(r"^\s*(?:(?:yes|yeah|yep|yup|no|nope|ok(?:ay)?|sure|agreed|correct|fine|great|perfect|sounds good|that one|"
                        r"maybe|probably|i think|(?:let'?s|i'?ll|i'?d|we'?ll|we'?d)\s+(?:go with|test|try|pick|take)|go with)\b[\s,:;.!-]*)+", re.I)


def pick_text(x):
    """The student's pick as the page shows it: the price they chose, never the yes or no it came in (older saves too)."""
    t = text(x)
    m = REPLY_LEAD.match(t)
    return t[m.end():].strip() or t if m else t


def pick_problem(pick):
    """What is wrong with a saved pick, or "": it must name a price, and hold only the price the student chose."""
    if not any(a[0] == "$" for a in amounts(pick)):
        return (f"pricing.range.student_pick is \"{pick}\", which names no price. Way out: ask again, one question: \"Which price "
                "would you test first? Name one.\" Save only that price, with its unit (\"$65 a week\").")
    lead = REPLY_LEAD.match(pick)
    if lead and lead.group(0).strip():
        return (f"pricing.range.student_pick is \"{pick}\", which starts with the student's reply (\"{lead.group(0).strip()}\"). "
                "Way out: save only the price they chose, with its unit (\"$65 a week\", \"$5 per letter\"), not their yes, no or "
                "other words.")
    return ""


def check_pricing(d, s, final, P):
    comps = [c for c in s.get("competitors") or [] if isinstance(c, dict)]
    for i, c in enumerate(comps):
        check_competitor(i, c, P)
    if comps:
        searched_ok(s, P)
    check_value(s, P)
    labelled = lambda x: isinstance(x, dict) and x.get("label") in LABELS
    for key in ("compressors", "lifters"):
        for i, x in enumerate(s.get(key) or []):
            need(P, labelled(x) and text(x.get("factor")) and x.get("impact") in ("low", "medium", "high"),
                 f"pricing.{key}[{i}] needs factor, impact (low, medium or high) and a label (with the link when a page says it).")
    for i, x in enumerate(s.get("segments") or []):
        need(P, labelled(x) and text(x.get("name")), f"pricing.segments[{i}] needs a name, what they'd pay, how they buy, and a label.")
    for i, x in enumerate(s.get("tests") or []):
        need(P, labelled(x) and text(x.get("test")) and text(x.get("result")), f"pricing.tests[{i}] needs test, result and a label "
             "(with the link when a page gives a figure in it, such as a card fee).")
    for i, x in enumerate(s.get("alternatives") or []):
        need(P, labelled(x) and text(x.get("name")), f"pricing.alternatives[{i}] needs a name, what it costs them, and a label "
             "(with the link when a page gives the cost).")
    for i, x in enumerate(g(s, "value", "assumptions", default=[]) or []):
        need(P, labelled(x) and text(x.get("text")), f"pricing.value.assumptions[{i}] is a labelled fact: {{\"text\", \"label\"}}.")
    bm = s.get("business_model") or {}
    pick = text(g(s, "range", "student_pick")) if isinstance(s.get("range"), dict) else ""
    if pick:
        need(P, not pick_problem(pick), pick_problem(pick))
    need(P, "pricing" not in bm, "pricing.business_model.pricing: leave it out. The page writes the pricing box from range, "
         "model and the student's pick, so it always matches them.")
    bm_price_agrees(s, P)
    if not final:
        return
    need(P, s.get("framing_ok") is True, "pricing.framing_ok: say the honest framing first and get the student's OK.")
    need(P, isinstance(s.get("job"), dict) and text(s["job"].get("text")), "pricing.job needs the one-sentence job.")
    searched_ok(s, P)
    guess = s.get("student_guess")
    need(P, isinstance(guess, dict) and text(guess.get("text")) and guess.get("label") == "your words",
         "pricing.student_guess needs the student's own answer to \"what would they pay, and how often?\", in their words "
         "(\"I don't know yet\" is an answer).")
    rng = s.get("range") or {}
    lo, hi = rng.get("low"), rng.get("high")
    ok = isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and 0 <= lo < hi
    need(P, ok and text(rng.get("unit")) and text(rng.get("currency")),
         "pricing.range needs low below high, a currency and a unit (\"per letter\"). Launch never gives one confident number.")
    need(P, isinstance(s.get("model"), dict) and text(s["model"].get("name")) and text(s["model"].get("why")), "pricing.model needs a name and why.")
    opened = [c for c in comps if c.get("checked") is True]
    need(P, 5 <= len(opened) <= 8, f"pricing.competitors has {len(opened)} opened; it needs 5 to 8, plus doing nothing (pages that "
         "wouldn't open are listed, marked, and don't count). Way out: search again, or tell the student how many exist and keep it running.")
    need(P, isinstance(s.get("value"), dict) and text(str(g(s, "value", "base"))), "pricing.value needs low, base and high, with its label and working.")
    nothing = s.get("doing_nothing") or {}
    need(P, text(nothing.get("what")) and text(nothing.get("cost")) and labelled(nothing),
         "pricing.doing_nothing needs what doing nothing looks like, what it costs them, and the label for where that comes from "
         "(with the link when a page says it).")
    need(P, text(bm.get("headline")) and all(labelled(bm.get(k)) and text(bm[k].get("text")) for k in BM_FACTS),
         f"pricing.business_model needs the one-line headline and {', '.join(BM_FACTS)}, each a labelled fact {{\"text\", \"label\"}}.")
    need(P, (s.get("risks") or []) and (s.get("validate_first") or []), "pricing needs its top risks and what to test first.")
    need(P, s.get("confirmed") is True and text(rng.get("student_pick")),
         "pricing.confirmed: the student hasn't picked the price to test first (range.student_pick) and confirmed yet.")


def bm_price_agrees(s, P):
    """The business model on one slide shows one price: a price in who uses, buys or pays (or in how it's sold, when it
    says a price) agrees with the range and the pick, the pricing box beside it. When one doesn't, the save names both;
    the student says which is right, and their answer goes where it belongs, or the figure leaves the box. Their words are
    never relabelled, and the same words in the three who boxes stay one answer, said once."""
    rng = s.get("range") if isinstance(s.get("range"), dict) else {}
    lo, hi = rng.get("low"), rng.get("high")
    if not (isinstance(lo, (int, float)) and isinstance(hi, (int, float))) or isinstance(lo, bool) or isinstance(hi, bool):
        return
    units = price_units({"pricing": s})
    pick = text(rng.get("student_pick"))
    heads = [{"sym": "$", "lo": float(lo), "hi": float(hi), "per": None, "said": f"{lo:g} to {hi:g}"}] + \
            [f for f in fig_statements(pick) if f["sym"] == "$" and (f["per"] is None or f["per"] in units)]
    cur = rng.get("currency", "USD")
    shown = f"{money(lo, cur)} to {money(hi, cur)} {text(rng.get('unit'))}".strip() + (f", and the pick to test first is {pick_text(pick)}" if pick else "")
    for title, t, said in price_boxes(s):
        if title == "Pricing":
            continue
        for f in price_figures(t, units, said):
            if f["sym"] == "$" and not fig_agrees(f, heads):
                P.append(f"pricing.business_model: the \"{title}\" box says {f['said']}, but the range is {shown}: the business model "
                         "on one slide (and slide 5 of the deck) would show two prices for one thing. Way out: ask the student, in one "
                         "question, which is right; then save their answer where it belongs: in range (or the pick) when the box's "
                         "figure is right, or in that box, in their words with its label, when the range is; or leave the figure out "
                         "of the box and keep the words about who it is (one person who uses, buys and pays keeps the same words in all three).")


META = {"label", "link", "source", "checked", "refs", "from", "pillar", "kind", "impact", "open", "price_source", "price_date",
        "price_page_date", "search_link", "fresh", "shows", "basis"}


def own_amounts(x):
    out = set()
    for _, v in walk({k: v for k, v in x.items() if k not in META}):
        if isinstance(v, str):
            out |= amounts(v)
    return out


SOURCES = {"your words", "your words, not checked", "from your interviews", "from the checked sources"}


def guess_carry(d, P):
    """A figure only an AI's guess holds keeps its guess label when a line carries it from another option (a line
    "from your Launch work", or any line with "from"), so a slide never shows an estimate as fact. A figure counts as
    sourced when a fact from the student, the interviews or a checked page holds it."""
    guess, sure, carried = {}, set(), []
    for k in OPTIONS:
        for path, x in walk(d.get(k) or {}, k):
            if not isinstance(x, dict) or x.get("label") not in LABELS:
                continue
            if x["label"] == "AI's guess, to test":
                for a in own_amounts(x):
                    guess.setdefault(a, path)
            elif x["label"] == "from your Launch work" or "from" in x:
                carried.append((path, x))
            elif x["label"] in SOURCES or x["label"] == SAMPLE_LABEL:
                sure |= own_amounts(x)
    pr = d.get("pricing") or {}
    rng = pr.get("range") or {}
    for v in (rng.get("low"), rng.get("high")):
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            if rng.get("label") == "AI's guess, to test":
                guess.setdefault(("$", float(v)), "pricing.range")
            else:
                sure.add(("$", float(v)))
    sure |= amounts(text(rng.get("student_pick")))
    for c in pr.get("competitors") or []:
        if isinstance(c, dict) and c.get("checked") is True:
            sure |= amounts(text(c.get("price")))
    for path, x in carried:
        if x["label"] == "not checked":
            continue
        for a in sorted((own_amounts(x) & set(guess)) - sure):
            P.append(f"{path} carries {show_amount(a)}, which only an AI's guess holds ({guess[a]}), but it is labelled "
                     f"\"{x['label']}\". Way out: label it \"AI's guess, to test\" (keep from), so it shows as an estimate; "
                     "or use a figure the student or a source gave.")


def sample_figures(d):
    """Money and percent figures only the sample interviews hold: in a fact Launch drew from them (labelled so), and in no
    fact from the student, a real interview or a checked page, no checked price, the range or the student's pick. (Their
    raw notes hold many numbers; a figure reaches a post or a slide only through a labelled fact, which the number rule
    asks for, so the labelled facts are what count.)"""
    fake_ids = samples(d)
    if not fake_ids:
        return set()
    fake, sure = set(), set()
    for k in OPTIONS:
        for _, x in walk(d.get(k) or {}, k):
            if isinstance(x, dict) and x.get("label") == SAMPLE_LABEL:
                fake |= own_amounts(x)
            elif isinstance(x, dict) and x.get("label") in SOURCES:
                sure |= own_amounts(x)
    pr = d.get("pricing") or {}
    rng = pr.get("range") if isinstance(pr.get("range"), dict) else {}
    sure |= {("$", float(v)) for v in (rng.get("low"), rng.get("high")) if isinstance(v, (int, float)) and not isinstance(v, bool)}
    sure |= amounts(text(rng.get("student_pick")))
    for c in pr.get("competitors") or []:
        if isinstance(c, dict) and c.get("checked") is True:
            sure |= amounts(text(c.get("price")))
    for q in d.get("questions") or []:
        if isinstance(q, dict):
            sure |= amounts(text(q.get("a")))
    return fake - sure


def interview_count(t, total):
    """A count out of every interview ("2 of 3", "all 3"), the shape a fact from the interviews takes."""
    for m in COUNT.finditer(t or ""):
        of = m.group(3) or m.group(2)
        if of and (int(of) if of.isdigit() else NUMS[of.lower()]) == total:
            return m.group(0)
    return ""


def sample_notes(d):
    """The sample interviews' own notes, as Discover saved them: a phrase quoted from them is drawn from them."""
    fake = samples(d)
    return " | ".join(text(f.get("note")) for f in interview_facts(d) if f.get("interview") in fake)


def sample_draws(t, figs, total, words=True, notes=""):
    """What in a line draws on the sample interviews: a figure only they hold, a count out of every interview, words
    that say people were interviewed, or a phrase quoted from their notes."""
    out = []
    for a, b in re.findall(r'"([^"]{6,200})"|“([^”]{6,200})”', t or ""):
        q = a or b
        if notes and len(word_seq(q)) >= 3 and has_words(notes, q):
            out.append(f"quotes \"{q[:60]}\" from their notes")
            break
    loose = sorted(amounts(t) & figs)
    if loose:
        out.append("states " + ", ".join(show_amount(a) for a in loose))
    c = interview_count(t, total)
    if c:
        out.append(f"counts \"{c}\"")
    w = INTERVIEW_WORDS.search(t or "") if words else None
    if w:
        out.append(f"says \"{w.group(0)}\"")
    return out


def free_lines(d, frozen=()):
    """Lines that aren't labelled facts but reach the student's public pieces, the deck text or the page: the posts,
    bios and captions, the words drawn on the images, the brand's story lines, speaker notes, gaps and the like."""
    out = []
    if "public" not in frozen and isinstance(d.get("public"), dict):
        out += public_texts(d["public"])
    b = d.get("brand") if isinstance(d.get("brand"), dict) else {}
    if "brand" not in frozen and b:
        st, gd = b.get("story") if isinstance(b.get("story"), dict) else {}, b.get("guide") if isinstance(b.get("guide"), dict) else {}
        out += [(f"brand.story.{k}", text(st.get(k))) for k in ("fortune_cookie", "boilerplate_first", "boilerplate_rewrite", "boilerplate")]
        out += [("brand.guide.one_liner", text(gd.get("one_liner")))]
        out += [(f"brand.guide.{k}[{i}]", text(v)) for k in ("taglines", "cta") for i, v in enumerate(gd.get(k) or []) if isinstance(v, str)]
    for path, v in walk({k: d.get(k) for k in ("deck", "pricing", "customer") if k not in frozen}):
        if isinstance(v, str) and NUM_TRACE.search(path):
            out.append((path, v))
    return [(p, x) for p, x in out if text(x)]


def sample_check(d, P, frozen=()):
    """Sample interviews stay labelled (F1). A fact drawn from them carries their label; a line that isn't a labelled
    fact (a post, an image's words, notes) says so in its own words, or leaves the number out; a fact labelled as the
    student's or as carried from another option never holds their counts or their figures as its own."""
    if not samples(d):
        return
    total = (d.get("read") or {}).get("interviews") or 0
    figs, notes = sample_figures(d), sample_notes(d)
    way = (" Way out: say so of the interviews in the line itself (for example \"in 3 sample interviews, made up for practice\"), or "
           "leave the number out. \"Sample\" or \"made up\" in another sense (\"a free sample\", \"we made up our minds\") doesn't say "
           "so. Nothing public presents made-up interviews as real.")
    for path, words in free_lines(d, frozen):
        if says_sample(words):
            continue
        what = sample_draws(words, figs, total, notes=notes)
        if what:
            P.append(f"{path} draws on your sample interviews, which are made up ({'; '.join(what)}), but doesn't say so.{way}")
    for k in OPTIONS:
        if k in frozen:
            continue
        for path, x in walk(d.get(k) or {}, k):
            if not (isinstance(x, dict) and x.get("label") in ("your words", "your words, not checked", "from your Launch work", GUESS)):
                continue
            said = " ".join(fact_fields(x).values())
            if says_sample(said):
                continue
            what = []
            w = INTERVIEW_WORDS.search(said)
            if w:
                what.append(f"says \"{w.group(0)}\"" + (f" and counts \"{interview_count(said, total)}\"" if interview_count(said, total) else ""))
            if x["label"] in ("from your Launch work",) or (x["label"] == GUESS and "from" in x):
                loose = sorted(own_amounts(x) & figs)
                if loose:
                    what.append("carries " + ", ".join(show_amount(a) for a in loose) + ", which only the sample interviews hold")
            if what:
                P.append(f"{path} is labelled \"{x['label']}\" but draws on your sample interviews ({'; '.join(what)}). Way out: label it "
                         f"\"{SAMPLE_LABEL}\" with its count and refs (launch_page.py counts), or say \"sample interviews, made up\" in it.")


def sample_headline(d, x):
    """A slide headline drawn from the sample interviews: a figure only they hold, a count of every interview, words
    that say people were interviewed, or every labelled point under it from them. The deck and the page then show
    their label beside it, so the headline never passes as real."""
    if not samples(d) or not isinstance(x, dict):
        return False
    h = text(x.get("headline"))
    if not h or says_sample(h):
        return False
    pts = [p for p in x.get("points") or [] if isinstance(p, dict) and p.get("label") in LABELS]
    fake = set().union(*[own_amounts(p) for p in pts if p["label"] == SAMPLE_LABEL]) if pts else set()
    sure = set().union(*[own_amounts(p) for p in pts if p["label"] in SOURCES]) if pts else set()
    total = (d.get("read") or {}).get("interviews") or 0
    if sample_draws(h, (sample_figures(d) | fake) - sure, total, notes=sample_notes(d)):
        return True
    return bool(pts) and all(p["label"] == SAMPLE_LABEL for p in pts)


def slide_has_sample(d, x):
    return sample_headline(d, x) or any(isinstance(p, dict) and p.get("label") == SAMPLE_LABEL for p in x.get("points") or [])


def migrate(d, old=None):
    """Data written by Launch 0.1: the area moves from the customer list to the top level, where every option shares it."""
    if not isinstance(d, dict):
        return
    if "area" not in d:
        d["area"] = dict((old or {}).get("area") or {}) if isinstance((old or {}).get("area"), dict) else {}
    lst = g(d, "customer", "list", default={})
    if isinstance(lst, dict) and "area" in lst and not d["area"]:
        said = text(lst.pop("area"))
        if said:
            kind = "not known yet" if NOT_KNOWN.search(said) else ("online" if said.lower() in ("online", "online only") else "place")
            d["area"] = {"text": said, "kind": kind, "label": "your words"}
    inv = g(d, "deck", "investors", default={})       # the kind of money is matched without regard to case
    if isinstance(inv, dict):
        for k in ("kind", "suggested"):
            if isinstance(inv.get(k), str):
                inv[k] = money_kind(inv[k])
        for f in inv.get("firms") or []:
            if isinstance(f, dict) and isinstance(f.get("kind"), str):
                f["kind"] = money_kind(f["kind"])


def money_kind(v):
    """One of the six kinds, however it is capitalised or spaced ("Grants and Competitions", "industry programs")."""
    k = re.sub(r"\s+", " ", v.strip().lower().replace("&", "and")).replace("programs", "programmes")
    return k if k in MONEY_KINDS else v


# Every number on a saved item needs a link or a label (contract L2). A string that states a digit is fine inside a
# labelled fact or a record with its own page (a competitor, a place, a firm). Lines written around the facts (speaker
# notes, risks, what to test first) may state a money figure or a percentage only when a labelled fact holds it.
NUM_SCOPE = ("customer", "pricing", "deck", "brand.story.narrative")
LINK_KEYS = ("link", "price_source", "stage_link", "portfolio_link", "sector_link")
NUM_EXEMPT = re.compile(r"(?:^|\.)(?:fresh|refs|shows|redo|from)(?:\.|\[|$)|_date$|\.active$|searched_on$|^deck\.(?:presenter|contact|picture)$|"
                        r"^deck\.slides\[\d+\]\.(?:headline|working(?:\[\d+\])?)$|^pricing\.searched\[\d+\]$|^customer\.interviews\b|^deck\.investors\.(?:asked|kind|suggested)$|"
                        r"^(?:deck\.investors|customer\.list)\.searched\[\d+\]\.|^customer\.objections_searched\[\d+\]")
NUM_TRACE = re.compile(r"^deck\.slides\[\d+\]\.(?:notes|gap)$|^pricing\.(?:risks|validate_first)\[\d+\]$|^pricing\.model\.(?:why|name)$|"
                       r"^pricing\.business_model\.headline$|^customer\.same_person_note$|^deck\.investors\.suggested_why$")


def held_amounts(d):
    """Every money figure and percentage a labelled fact (or a checked price, the range or the student's pick) holds."""
    out = set()
    for k in OPTIONS:
        for _, x in walk(d.get(k) or {}, k):
            if isinstance(x, dict) and x.get("label") in LABELS:
                out |= own_amounts(x)
    pr = d.get("pricing") or {}
    rng = pr.get("range") or {}
    out |= {("$", float(v)) for v in (rng.get("low"), rng.get("high")) if isinstance(v, (int, float)) and not isinstance(v, bool)}
    out |= amounts(text(rng.get("student_pick")))
    for c in pr.get("competitors") or []:
        if isinstance(c, dict) and c.get("checked") is True:
            out |= amounts(text(c.get("price")))
    for q in d.get("questions") or []:
        if isinstance(q, dict):
            out |= amounts(text(q.get("a")))
    return out


def number_rule(d, P, frozen=()):
    held = None

    def visit(x, path, sourced):
        nonlocal held
        if isinstance(x, dict):
            here = sourced or x.get("label") in LABELS or any(is_link(x.get(k)) for k in LINK_KEYS)
            for k, v in x.items():
                visit(v, f"{path}.{k}", here)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                visit(v, f"{path}[{i}]", sourced)
        elif isinstance(x, str) and re.search(r"\d", x) and not sourced and not NUM_EXEMPT.search(path):
            if NUM_TRACE.search(path):
                if held is None:
                    held = held_amounts(d)
                loose = sorted(amounts(x) - held)
                if loose:
                    P.append(f"{path} states {', '.join(show_amount(a) for a in loose)}, which no labelled fact holds. Way out: put the "
                             "figure on a labelled fact (with its link when a page says it), or leave it out of this line.")
            else:
                P.append(f"{path} states a number (\"{x[:60]}\") with no label and no link. Way out: make it a labelled fact "
                         "{\"text\", \"label\"} (with its link when a page says it), or leave the number out.")

    for scope in NUM_SCOPE:
        top = scope.split(".")[0]
        if top in frozen:
            continue
        visit(g(d, *scope.split(".")), scope, False)
    if "public" not in frozen and isinstance(d.get("public"), dict):     # posts, bios and captions: no figure a labelled fact doesn't hold
        for path, words in public_texts(d["public"]):
            loose = amounts(words) - (held if held is not None else held_amounts(d))
            if loose:
                P.append(f"{path} states {', '.join(show_amount(a) for a in sorted(loose))}, which no labelled fact holds. Way out: use a "
                         "figure your pricing, customer or the student gave, or leave it out of the post.")


def launch_work_figures(d, P, frozen=()):
    """A line "from your Launch work" states only figures the option it names holds, so nothing is added on the way."""
    for k in OPTIONS:
        if k in frozen:
            continue
        for path, x in walk(d.get(k) or {}, k):
            if not (isinstance(x, dict) and x.get("label") == "from your Launch work" and x.get("from") in OPTIONS):
                continue
            src = {x["from"]: d.get(x["from"]) or {}}
            have = held_amounts(dict({o: {} for o in OPTIONS}, **src, questions=[]))
            loose = sorted(own_amounts(x) - have)
            if loose:
                P.append(f"{path} is \"from your Launch work\" ({x['from']}) but states {', '.join(show_amount(a) for a in loose)}, which "
                         f"your {NAMES[x['from']][0].lower()} doesn't hold. Way out: use the figure as that option saved it, or label the line as what it is.")


def carried_source(d, x):
    """The page behind a line "from your Launch work" that carries a checked figure, so the deck can footnote it."""
    if not (isinstance(x, dict) and x.get("from") in OPTIONS) or is_link(x.get("link")):
        return None
    mine = own_amounts(x)
    if not mine:
        return None
    for _, y in walk(d.get(x["from"]) or {}, x["from"]):
        if isinstance(y, dict) and y.get("label") == "from the checked sources" and is_link(y.get("link")) and mine & own_amounts(y):
            return y
    for c in g(d, "pricing", "competitors", default=[]) or [] if x["from"] == "pricing" else []:
        if isinstance(c, dict) and c.get("checked") is True and mine & amounts(text(c.get("price"))) and is_link(c.get("price_source")):
            return {"link": c["price_source"], "source": text(c.get("name")), "fresh": c.get("fresh")}
    return None


def option_checks():
    return {"public": check_public, "brand": check_brand, "deck": check_deck, "customer": check_customer, "pricing": check_pricing}


def plain(x):
    """An option's data without what the script writes itself (stamps, slide fingerprints, redo notes)."""
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items() if k not in ("fresh", "shows", "redo")}
    if isinstance(x, list):
        return [plain(v) for v in x]
    return x


def untouched(d, old, k):
    if old is None:
        return True
    was = json.loads(json.dumps(old))
    migrate(was)
    return plain(d.get(k)) == plain(was.get(k))


def frozen_options(d, old):
    """Options sent back for a redo and untouched by this save: what they hold is waiting to be rewritten, so it doesn't
    refuse a save of another option."""
    return [k for k in OPTIONS if text((d.get(k) or {}).get("redo")) and untouched(d, old, k)]


def option_problems(d, k):
    P = []
    option_checks()[k](d, d[k], d["options"][k] == "done", P)
    number_rule(d, P, [o for o in OPTIONS if o != k])
    launch_work_figures(d, P, [o for o in OPTIONS if o != k])
    sample_check(d, P, [o for o in OPTIONS if o != k])
    cg = []
    check_general(d, cg)
    P += [x for x in cg if re.match(rf"^{k}[.\[]", x)]       # a label this version asks for (a sample interview's own label)
    return P


def upgrade(d, old):
    """Data saved by an earlier Launch: an option that meets this version's bar stays as it is; one that doesn't goes back
    for a redo, saying what this version asks for, instead of refusing every save."""
    out = {}
    for k in OPTIONS:
        if d["options"].get(k) == "not started" or not d.get(k) or not untouched(d, old, k):
            continue
        P = option_problems(d, k)
        if P:
            d[k]["redo"] = (f"Launch {VERSION} asks more of this part: " + " ".join(x.split(" Way out")[0].rstrip(".") + "." for x in P[:3])
                            + (f" And {len(P) - 3} more." if len(P) > 3 else ""))
            if d["options"][k] == "done":
                d["options"][k] = "running"
            out[k] = d[k]["redo"]
    return out


def validate(d, stale=(), old=None):
    P = []
    check_shape(d, P)
    if P:
        return P
    frozen = frozen_options(d, old)
    check_values(d, P, frozen)
    if P:
        return P
    check_area(d, P)
    brand = d["brand"]
    for lk in (brand.get("looks") or []) + ([brand["look"]] if brand.get("look") else []):
        problems, _ = lookcheck.check_look(lk)
        for p in problems:
            P.append(f"look {lk.get('id') or lk.get('name') or ''}: {p}")
    if brand.get("picked") and not brand.get("look"):
        P.append("brand.picked is set, so brand.look needs the chosen look (for a mix, the new look, checked again).")
    if d["start"] == "questions":
        qs = d.get("questions") or []
        need(P, [q.get("q") for q in qs] == QUESTIONS, "questions must keep the five quick questions, in order.")
    need(P, isinstance(d.get("old_names"), list), "old_names must be a list (the script keeps it).")
    checks = option_checks()
    for k in OPTIONS:
        if k in frozen:
            continue
        final = d["options"][k] == "done"
        checks[k](d, d[k], final, P)
        if final:
            need(P, not text(d[k].get("redo")), f"{k}.redo is \"{text(d[k].get('redo'))}\". Way out: rewrite what it names, show the "
                 "student the changed parts, and save it with redo empty.")
    number_rule(d, P, frozen)
    launch_work_figures(d, P, frozen)
    guess_carry(d, P)
    sample_check(d, P, frozen)
    P.extend(stale)
    return P


# ---------------- the fresh check: web facts re-checked in a fresh context before they're saved ----------------
#
# A save that holds a web fact that is new or changed since its check stops with CHECK FIRST and writes
# launch-work/claims.json: one claim per page, with what to confirm. A checker in a fresh context (a sub-agent, or a
# separate pass labelled as such) re-opens each page and writes launch-work/verdicts.json. The next save reads the
# verdicts into launch-work/fresh.json, a store keyed by what each item claims, so a rewritten next.json still finds
# them: a claim that holds gets a stamp, a correction is applied, and a claim the page doesn't show is marked "not
# checked" (a firm is dropped). The verdicts are checked too: the page's words the checker copied must show every
# number, unit, date, name and quoted phrase the claim states.

CLAIMS, VERDICTS_FILE, STORE, CHECK_LOG = (os.path.join(WORK, n) for n in ("claims.json", "verdicts.json", "fresh.json", "fresh-log.json"))
FACT_SKIP = {"label", "link", "source", "checked", "refs", "from", "pillar", "kind", "impact", "open", "fresh", "part", "redo", "unconfirmed"}
KIND_FIELDS = {"price": ["name", "link", "price", "price_seen", "price_source", "price_page_date"],
               "place": ["name", "link", "where", "scope", "seen", "active", "active_link", "active_seen", "why", "reach", "reach_seen"],
               "firm": ["name", "kind", "link", "stage", "stage_link", "stage_seen", "rules", "tie", "tie_seen", "sector", "sector_link",
                        "sector_seen", "portfolio", "portfolio_what", "portfolio_link", "portfolio_seen", "portfolio_date", "aka", "aka_link",
                        "aka_seen", "why", "round", "round_link", "round_seen", "deadline"],
               "ruled": ["name", "link", "seen", "about", "against", "meets", "why_not", "next", "deadline", "stage_link", "stage_seen", "rules"]}
# Fields added in 0.2.1: part of a claim only when they are written, so a source checked by 0.2.0 keeps its check. A source
# ruled out only on its round also carries who can apply (stage_link, stage_seen, rules), read against the student.
NEW_FIELDS = {"round", "round_link", "round_seen", "deadline"}
NEW_RULED = {"stage_link", "stage_seen", "rules"}
STUDENT_KINDS = ("firm", "ruled")      # read against the student: their claims carry the applicant
# Who the student is, as the money list reads it (deck.investors.applicant): part of each money source's claim, so a
# source is checked again when the student's facts change, and the checker reads every rule against the student.
CTX = {"applicant": {}}


def set_context(d):
    ap = g(d, "deck", "investors", "applicant", default={}) if isinstance(d, dict) else {}
    CTX["applicant"] = {k: text(ap.get(k)) for k in APPLICANT_KEYS} if isinstance(ap, dict) else {}


def applicant_line():
    ap = CTX["applicant"]
    return "; ".join(f"{k}: {ap.get(k) or 'not given'}" for k in APPLICANT_KEYS)
UNIT_WORDS = (r"second|minute|hour|day|night|week|month|year|person|people|student|renter|member|user|customer|household|letter|"
              r"load|pound|lb|kg|mile|km|meal|item|unit|order|seat|session|visit|report|form|bag|box|shift|ride|class")
# A unit beside a number: "per <anything>" or "/<anything>", or "a", "an", "each" or nothing before a common unit word.
UNIT = re.compile(rf"\d[\d,]*(?:\.\d+)?\s*(?:%|percent\b|(?:per|/)\s*([a-z]{{2,}})|(?:(?:a|an|each)\s+)?({UNIT_WORDS})s?\b)", re.I)


def version_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v or "0"))[:3]) or (0,)


def fact_fields(x):
    return {k: v.strip() for k, v in x.items() if k not in FACT_SKIP and isinstance(v, str) and v.strip()}


def web_items(d):
    """Every item whose words come from a web page, as (path, item, kind): a fact labelled "from the checked sources",
    an opened competitor, an opened place on the customer list, and every source on the deck's money list."""
    out = []
    for k in OPTIONS:
        for path, x in walk(d.get(k) or {}, k):
            if isinstance(x, dict) and x.get("label") == "from the checked sources" and is_link(x.get("link")) and fact_fields(x):
                out.append((path, x, "fact"))
    for i, c in enumerate(g(d, "pricing", "competitors", default=[]) or []):
        if isinstance(c, dict) and c.get("checked") is True:
            out.append((f"pricing.competitors[{i}]", c, "price"))
    for i, p in enumerate(g(d, "customer", "list", "places", default=[]) or []):
        if isinstance(p, dict) and p.get("checked") is True:
            out.append((f"customer.list.places[{i}]", p, "place"))
    for i, f in enumerate(g(d, "deck", "investors", "firms", default=[]) or []):
        if isinstance(f, dict):
            out.append((f"deck.investors.firms[{i}]", f, "firm"))
    for i, r in enumerate(g(d, "deck", "investors", "ruled_out", default=[]) or []):
        if isinstance(r, dict) and r.get("checked") is True:
            out.append((f"deck.investors.ruled_out[{i}]", r, "ruled"))
    return out


def claim_core(x, kind):
    if kind == "fact":
        return dict(fact_fields(x), link=x.get("link"), source=text(x.get("source")))
    optional = NEW_FIELDS | (NEW_RULED if kind == "ruled" else set())
    core = {k: x.get(k) for k in KIND_FIELDS[kind] if k not in optional or x.get(k) not in (None, "", [])}
    if kind in STUDENT_KINDS:
        core["applicant"] = CTX["applicant"]
    return core


def fingerprint(x, kind):
    return kind + ":" + hashlib.sha256(json.dumps(claim_core(x, kind), sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def flat_words(s):
    """Words compared as words: case, spacing, curly quotes and dashes don't count."""
    s = (s or "").lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[‐-―-]", "-", s)
    return re.sub(r"\s+", " ", s).strip()


def unit_words(s):
    return {(m.group(1) or m.group(2) or "%").lower().rstrip("s") for m in UNIT.finditer(s or "")}


def name_core(x):
    return re.sub(r"(\s+(ventures?|capital|partners|vc|fund|labs?|group|llc|inc\.?|network|foundation))+$", "", flat_words(x), flags=re.I)


def claims_for(x, kind):
    """What a checker confirms for one item, one claim per page: the claim in words, the words that must be on the
    page word for word (each with the field it comes from), the numbers, units and date it must show, the names one of
    which it must show, and the fields the checker may correct."""
    out = {}

    def add(page, say, words=(), need=None, date="", names=(), fields=()):
        c = out.setdefault(page, {"page": page, "say": [], "words": [], "nums": set(), "units": set(), "dates": [], "times": set(),
                                  "names": [], "fields": []})
        c["say"].append(say)
        c["words"] += [(f, text(w)) for f, w in words if text(w)]
        need = need or needs_of("")
        c["nums"] |= need["nums"]
        c["units"] |= need["units"]
        c["times"] |= set(need["times"])
        c["dates"] += [r for r in dict.fromkeys(need["dates"] + ([date] if split_date(date) else [])) if r not in c["dates"]]
        c["names"] += [n for n in names if text(n)]
        c["fields"] += [f for f in fields if f not in c["fields"]]

    def done():
        return [dict(c, say=" ".join(c["say"]), nums=sorted(c["nums"]), units=sorted(c["units"]), times=sorted(c["times"]))
                for c in out.values() if is_link(c["page"])]

    if kind == "fact":
        fields = fact_fields(x)
        quotes = [(k, a or b) for k, v in fields.items() for a, b in re.findall(r'"([^"]{3,200})"|“([^”]{3,200})”', v)]
        add(x["link"], f"{text(x.get('source')) or host(x['link'])} says: " + "; ".join(fields.values()), quotes,
            needs_of(" ; ".join(fields.values())), fields=sorted(fields) + ["source"])
    elif kind == "price":
        name = text(x.get("name"))
        if is_link(x.get("link")) and x.get("link") != x.get("price_source"):
            add(x["link"], f"This page is {name}'s own page.", fields=["name"])
        date = text(x.get("price_page_date")) if split_date(text(x.get("price_page_date"))) else ""
        add(text(x.get("price_source")), f"{name}'s price, as this page states it: {text(x.get('price'))}. The words around it: "
            f"\"{text(x.get('price_seen'))}\"" + (f". The page's own date: {date}" if date else ""), [("price_seen", x.get("price_seen"))],
            needs_of(text(x.get("price"))), date, fields=["price", "price_seen", "price_page_date"])
    elif kind == "place":
        act, al = text(x.get("active")), text(x.get("active_link"))
        apart = is_link(al) and al != x["link"]
        add(x["link"], f"{text(x.get('name'))} ({text(x.get('type'))}, {text(x.get('where'))}): the page shows \"{text(x.get('seen'))}\"; "
            + ("" if apart else f"its latest or next date is {act} (\"{text(x.get('active_seen'))}\"); ")
            + f"a founder can {REACH.get(x.get('reach'), x.get('reach') or '?')} this week (\"{text(x.get('reach_seen'))}\"); why it fits: {text(x.get('why'))}",
            [("seen", x.get("seen")), ("reach_seen", x.get("reach_seen"))] + ([] if apart else [("active_seen", x.get("active_seen"))]),
            needs_of(text(x.get("why"))), "" if apart or not DATE.match(act) else act,
            fields=["seen", "why", "reach", "reach_seen", "where", "scope"] + ([] if apart else ["active", "active_seen"]))
        if apart:
            add(al, f"This page shows {text(x.get('name'))}'s latest or next dated sign of life: {act} (\"{text(x.get('active_seen'))}\").",
                [("active_seen", x.get("active_seen"))], date=act if DATE.match(act) else "", names=[text(x.get("name"))], fields=["active", "active_seen"])
    elif kind == "ruled":
        name, against = text(x.get("name")), x.get("against")
        said = " ".join(t for t in (text(x.get("why_not")), text(x.get("next"))) if t)
        you = (f", read against the student's {against}: {CTX['applicant'].get(against) or 'not given'}" if against in APPLICANT_KEYS
               else f", read against today's date, {TODAY}")
        dl = text(x.get("deadline"))
        if x.get("about") == "deadline or round":      # it waits for its next round: the round as its own page shows it today, and who can apply
            nxt = text(x.get("next"))
            add(text(x.get("link")), f"{name}'s round, as its own apply or dates page shows it today ({TODAY}): no round open today and no "
                f"deadline on or after {TODAY}; " + (f"the last date seen: {dl}" if DATE.match(dl) else "no date found")
                + f". The words: \"{text(x.get('seen'))}\". Why it waits, for this student: {text(x.get('why_not'))}"
                + (f". When it could open next, as the page says: {nxt}" if nxt else "")
                + f". Confirm this is {name}'s own apply or dates page as it stands today, not a news story, post or event page about "
                f"a past round, and that it shows no later round: none open on {TODAY}, and no deadline on or after {TODAY}. If it "
                "shows a later round, give \"fix\" with deadline (its newest date, YYYY-MM-DD) and seen (its words with that date). "
                "If the page is only about a past round, give \"not on page\" with note \"a past round's page\".",
                [("seen", x.get("seen"))], needs_of(said), dl if DATE.match(dl) else "", names=[name],
                fields=["seen", "deadline", "next", "why_not", "meets"])
            if is_link(x.get("stage_link")):
                marks = "; ".join(f"\"{text(r.get('rule'))}\": {r.get('meets')} (read against the student's {r.get('against')}: "
                                  f"{CTX['applicant'].get(r.get('against')) or 'not given'})" + (f", step: {text(r.get('step'))}" if text(r.get("step")) else "")
                                  for r in x.get("rules") or [] if isinstance(r, dict))
                add(text(x.get("stage_link")), f"Who can apply to {name}, read against the student before it is listed to check when "
                    f"it opens next. Every condition this page states on that, in its words: \"{text(x.get('stage_seen'))}\". Each "
                    f"condition and whether this student meets it, as marked: {marks}. The student, in their own words: {applicant_line()}. "
                    "Confirm the page states no other condition on who can apply (a place, a school, a stage, a kind of business, a "
                    "membership or fee), and that each mark is right for this student as described. A condition they can't meet is "
                    "\"fix\" with that rule's meets \"no\".", [("stage_seen", x.get("stage_seen"))], fields=["stage_seen", "rules"])
            return done()
        add(text(x.get("link")), f"This page is {name}'s own, and its words rule this student out today: \"{text(x.get('seen'))}\" "
            f"({x.get('about')}{you}). Why not, for this student: {text(x.get('why_not'))}"
            + (f". When or how it could fit, as the page says: {text(x.get('next'))}" if text(x.get("next")) else "")
            + (f". The last date seen on the page: {dl}" if DATE.match(dl) else "")
            + f". The student, in their own words: {applicant_line()}. Read the page's whole eligibility, rules and dates: confirm "
            "these words are there, nothing is added, and they rule this student out as said. If the student in fact meets them, "
            "or one step of theirs would, give \"fix\" with meets \"yes\" or \"after a step\" and why_not saying so.",
            [("seen", x.get("seen"))], needs_of(said), dl if DATE.match(dl) else "", names=[name],
            fields=["seen", "about", "against", "meets", "why_not", "next"] + (["deadline"] if dl else []))
    else:
        name, aka = text(x.get("name")), text(x.get("aka"))
        you = applicant_line()
        add(text(x.get("link")), f"This page is {name}'s own page" + (f" (also known as {aka})" if aka else "") + ". Why it fits the "
            f"student, which the pages here must bear out with nothing added and no limit left out: {text(x.get('why'))}", names=[name, aka],
            fields=["name", "why"])
        marks = "; ".join(f"\"{text(r.get('rule'))}\": {r.get('meets')} (read against the student's {r.get('against')}: "
                          f"{CTX['applicant'].get(r.get('against')) or 'not given'})" + (f", step: {text(r.get('step'))}" if text(r.get("step")) else "")
                          for r in x.get("rules") or [] if isinstance(r, dict))
        add(text(x.get("stage_link")), f"Who can apply to {name} (who it backs): {text(x.get('stage'))}. Every condition this page states "
            f"on that, in its words: \"{text(x.get('stage_seen'))}\". Each condition and whether this student meets it, as marked: {marks}. "
            f"The student, in their own words: {you}. Confirm the page states no other condition on who can apply (a place, a school, "
            "a stage, a kind of business, a membership or fee), and that each mark is right for this student as described.",
            [("stage_seen", x.get("stage_seen"))], needs_of(text(x.get("stage"))), fields=["stage", "stage_seen", "rules"])
        tie, tie_seen = text(x.get("tie")), text(x.get("tie_seen"))
        if tie in TIES:
            page = {"sector_seen": "sector_link", "portfolio_seen": "portfolio_link", "stage_seen": "stage_link"}[TIES[tie]]
            add(text(x.get(page)), f"What ties {name} to this student's product ({CTX['applicant'].get('what') or 'not given'}): {tie}, "
                f"in the page's words: \"{tie_seen}\". Confirm these words name the product's own field, place or school, or a business "
                "that sells the same thing or to the same customers, not only a general group (small businesses, startups, students).",
                [("tie_seen", tie_seen)], fields=["tie", "tie_seen"])
        add(text(x.get("sector_link")), f"What {name} backs: {text(x.get('sector'))}. The words: \"{text(x.get('sector_seen'))}\"",
            [("sector_seen", x.get("sector_seen"))], fields=["sector", "sector_seen"])
        pd = text(x.get("portfolio_date"))
        add(text(x.get("portfolio_link")), f"{name} backed {text(x.get('portfolio'))} ({text(x.get('portfolio_what'))}), dated {pd}. "
            f"The words: \"{text(x.get('portfolio_seen'))}\"", [("portfolio_seen", x.get("portfolio_seen"))], date=pd,
            fields=["portfolio", "portfolio_what", "portfolio_seen", "portfolio_date"])
        if aka:
            add(text(x.get("aka_link")), f"This page links the names {name} and {aka}: \"{text(x.get('aka_seen'))}\"",
                [("aka_seen", x.get("aka_seen"))], names=[name], fields=["aka", "aka_seen"])
        rd, dl = x.get("round"), text(x.get("deadline"))
        if rd in ("open now", "deadline", "closed") and is_link(x.get("round_link")):
            ask = {"open now": f"that they say applications are open on {TODAY} (not closed, ended, paused or opening later), ",
                   "deadline": "that applications close on that date (not a round that already closed, or one that opens later), "}
            ask = f"Confirm the page shows these words today, {ask.get(rd, '')}and no later round or changed date."
            add(text(x.get("round_link")), f"{name}'s round, as this page shows it today ({TODAY}): {rd}" + (f", {dl}" if dl else "")
                + f". The words: \"{text(x.get('round_seen'))}\". " + ask,
                [("round_seen", x.get("round_seen"))], date=dl if DATE.match(dl) else "", fields=["round", "round_seen", "deadline"])
    return done()


def shows_claim(c, words):
    """What a claim states that the page's words, as the checker copied them, don't show. Words are matched as words:
    case, spacing, line breaks, quote marks and ellipses don't count, and a quote may be several pieces of the page."""
    missing = [f"{f} \"{w}\"" if f else f"the words \"{w}\"" for f, w in c["words"] if not has_words(words, w)]
    missing += unshown(c, words)
    shown_units = unit_words(words)
    missing += [f"the unit \"{u}\" beside its number" for u in c["units"] if u != "%" and u not in shown_units]
    names = [n for n in c["names"] if text(n)]
    if names and not any(has_words(words, name_core(n)) for n in names):
        missing.append(f"the name {' or '.join(names)}")
    return missing


def page_date_ok(v):
    return isinstance(v, str) and (v == "no date shown" or re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", v) is not None)


def iso_date(v, context=""):
    """A date written the way a page writes it ("Friday, February 19, 2021", "Feb '21", "Spring 2021") as Launch saves
    it: YYYY-MM-DD, YYYY-MM or YYYY, its year written or given by a term in context (the page's words around it). v as it
    was when it already is one, holds no one date, or its year can't be known."""
    v = text(v)
    if page_date_ok(v) or not v:
        return v
    xs = [x for x in date_mentions(v) if not x["alt"]]
    dated = [x for x in xs if x["kind"] == "date"] or xs
    if len({(x["y"], x["m"], x["d"]) for x in dated}) != 1:
        return v
    x = dated[0]
    if x["kind"] == "date" and x["y"] is None and context:
        inferred = [z for z in date_mentions(f"{context} ... {v}") if z["kind"] == "date" and z["m"] == x["m"] and z["d"] == x["d"] and z["y"]]
        x = dict(x, y=inferred[-1]["y"]) if inferred else x
    if x["y"] is None:
        return v
    if x["kind"] == "ay":
        return str(x["y"] + 1)
    return f"{x['y']:04d}" + (f"-{x['m']:02d}" if x["m"] else "") + (f"-{x['d']:02d}" if x["m"] and x["d"] else "")


# The fields a checker's fix may give as a date: written as the page writes it, they are saved as YYYY-MM-DD (or YYYY-MM
# and YYYY where those fit), the year from the page or the term near the date.
DATE_FIELDS = ("deadline", "active", "portfolio_date", "price_page_date", "price_date")


def load_store():
    s = load_json(STORE) or {}
    return {k: s.get(k) if isinstance(s.get(k), dict) else {} for k in ("stamps", "fixes", "drops", "refusals")}


def refusal_key(grp):
    """One source across saves, even when the checker's words change: its kind and name (a fact: its place and page)."""
    it = grp.get("item") or {}
    nm = name_core(text(it.get("name")))
    return f"{grp['kind']}:{nm}" if nm else f"{grp['kind']}:{grp['path']}:{text(it.get('link'))}"


def fixed_problems(kind, path, after):
    """A correction from the checker must leave the item whole (a price still in its own words, a rule still the page's
    words), or the save would refuse it again on every try. A rule turned to "no" or a ruled-out source reopened is allowed:
    the save moves it."""
    P = []
    m = re.search(r"\[(\d+)\]$", path)
    i = int(m.group(1)) if m else 0
    if kind == "price":
        check_competitor(i, after, P)
    elif kind == "place":
        check_place(i, after, P)
    elif kind == "firm":
        check_firm_evidence(i, after, P, checking=True)
        check_round(path, after, P)
    elif kind == "ruled":
        check_ruled(i, after, P, checking=True)
    return P


def retry_claims(cl, grps):
    """claims.json again, with only the claims whose verdicts were refused: the checker re-opens those pages and nothing else."""
    items = [x for x in cl.get("items") or [] if any(x is grp for grp in grps)]
    batch = hashlib.sha256(json.dumps([i["fp"] for i in items] + [TODAY, cl.get("batch")]).encode()).hexdigest()[:10]
    ids = {c["id"] for i in items for c in i["claims"]}
    write_json(CLAIMS, dict(cl, batch=batch, claims=[c for c in cl.get("claims") or [] if c.get("id") in ids], items=items))


def read_verdicts(current=None):
    """Reads launch-work/verdicts.json against claims.json into the store. Returns (problems, lines for the student).
    It never loops: verdicts for items changed since their claims were written (a source renamed to its page's name)
    are set aside and the item is checked again; verdicts that hold are kept even when another is refused; only the
    refused claims go back to the checker; and a verdict refused a second time is saved as "not checked: couldn't confirm"."""
    vd, cl = load_json(VERDICTS_FILE), load_json(CLAIMS)
    if vd is None:
        return [], []
    way = (" Way out: give the checker launch-work/claims.json (it now holds only these) and shared/fact-check.md again, "
           "let it write verdicts.json as fact-check.md shows, then run the same save.")
    if not isinstance(cl, dict) or not isinstance(vd, dict) or vd.get("batch") != cl.get("batch"):
        os.remove(VERDICTS_FILE)
        return [], [f"SET ASIDE: launch-work/verdicts.json answered batch {g(vd, 'batch') or 'missing'}, not the claims now in "
                    f"launch-work/claims.json ({g(cl, 'batch') or 'none'}), so none of it was used. The save lists what still needs the "
                    "fresh check."]
    if vd.get("by") not in CHECKERS:
        return [f"launch-work/verdicts.json needs \"by\": \"a fresh checker\" (a sub-agent did it) or \"a separate pass\" (no "
                "sub-agent; a pass in this chat, labelled as such). It says \"" + text(str(vd.get("by"))) + "\"." + way], []
    got = {v.get("id"): v for v in vd.get("verdicts") or [] if isinstance(v, dict)}
    problems, store, lines, log = [], load_store(), [], load_json(CHECK_LOG) or []
    held = fixed = dropped = stale = gave_up = 0
    retry = []
    for grp in cl.get("items") or []:
        item, kind, fp = grp["item"], grp["kind"], grp["fp"]
        if current is not None and fp not in current:
            stale += 1          # changed since its claims were written: the save writes a new claim for it
            continue
        vs = [(c, got.get(c["id"])) for c in grp["claims"]]
        errs = []
        lost = [c["id"] for c, v in vs if v is None]
        bad = [c["id"] for c, v in vs if v is not None and v.get("verdict") not in VERDICTS]
        if lost:
            errs.append(f"verdicts.json has no verdict for {', '.join(lost)} ({grp['path']}). What would pass: one verdict per claim id.")
        if bad:
            errs.append(f"{', '.join(bad)} ({grp['path']}): verdict is one of: {'; '.join(VERDICTS)}.")
        gone = [] if errs else [(c, v) for c, v in vs if v["verdict"] in ("not on page", "wouldn't open")]
        if gone:
            c, v = gone[0]
            store["drops"][fp] = {"on": TODAY, "by": vd["by"], "page": c["page"], "why": "the page wouldn't open" if v["verdict"] == "wouldn't open"
                                  else "the page doesn't show it" + (f": {text(v.get('note'))}" if text(v.get("note")) else "")}
            store["refusals"].pop(refusal_key(grp), None)
            dropped += 1
            log.append({"on": TODAY, "by": vd["by"], "item": grp["path"], "verdict": v["verdict"], "page": c["page"],
                        "page_words": text(v.get("page_words"))[:PAGE_WORDS_MAX]})
            continue
        fix = {}
        for c, v in ([] if errs else vs):
            pw = text(v.get("page_words"))
            if not pw or len(pw) > PAGE_WORDS_MAX:
                errs.append(f"{c['id']} ({grp['path']}) needs page_words: the page's own words that show the claim, copied as they are, "
                            f"several pieces joined by \" ... \" when they sit apart ({size(pw, PAGE_WORDS_MAX)})")
            if isinstance(v.get("page_date"), str):
                v["page_date"] = iso_date(v["page_date"], pw)
            if not page_date_ok(v.get("page_date")):
                errs.append(f"{c['id']} ({grp['path']}) needs page_date: the date the page shows, as YYYY-MM-DD, YYYY-MM or YYYY, or as the "
                            "page writes it with its year (\"February 19, 2021\", \"Spring '21\"), or exactly \"no date shown\" when the "
                            "page shows no date or no year")
            if v["verdict"] == "fix":
                f = v.get("fix")
                if not (isinstance(f, dict) and f and all(k in c["may_fix"] for k in f)):
                    errs.append(f"{c['id']} ({grp['path']}) is \"fix\": fix holds the corrected fields from the page's words, only these: "
                                f"{', '.join(c['may_fix'])}" + (f" (it has {', '.join(k for k in f if k not in c['may_fix'])})" if isinstance(f, dict) else ""))
                else:
                    fix.update({k: iso_date(x, pw) if k in DATE_FIELDS and isinstance(x, str) else x for k, x in f.items()})
        after = dict(item, **fix)
        if not errs and kind == "fact" and isinstance(fix.get("text"), str) and not fix["text"].strip():
            errs.append(f"{grp['path']}: a fix can't empty the claim; give \"not on page\" instead")
        if not errs:
            pages = {c["page"]: c for c in claims_for(after, kind)}
            for c, v in vs:
                cc = pages.get(c["page"])
                miss = shows_claim(cc, text(v.get("page_words"))) if cc else []
                if miss:
                    errs.append(f"{c['id']} ({grp['path']}, {host(c['page'])}) says \"{v['verdict']}\", but the page words the checker copied "
                                f"don't show {', '.join(miss)}. What would pass: page_words that hold each of those (case, spacing, quote marks "
                                "and ellipses don't matter, and pieces may be joined by \" ... \"), or \"fix\" with the page's own figures and "
                                "words in those fields, or \"not on page\"")
        if not errs and fix:
            errs += [f"{grp['path']}: the fix leaves it failing its own check: {x.split(' Way out')[0]}" for x in fixed_problems(kind, grp["path"], after)]
        if errs:
            key = refusal_key(grp)
            n = (store["refusals"].get(key) or {}).get("n", 0) + 1
            if n >= MAX_REFUSALS:
                c = grp["claims"][0] if grp["claims"] else {"page": text(item.get("link"))}
                store["drops"][fp] = {"on": TODAY, "by": vd["by"], "page": c["page"], "couldnt": True,
                                      "why": "couldn't confirm: the checker's verdict was refused twice (" + errs[0][:200] + ")"}
                store["refusals"].pop(key, None)
                gave_up += 1
                log.append({"on": TODAY, "by": vd["by"], "item": grp["path"], "verdict": "couldn't confirm", "page": c["page"], "why": errs[0][:300]})
            else:
                store["refusals"][key] = {"n": n, "on": TODAY}
                problems += [x + f". This is refusal {n} of {MAX_REFUSALS} for {grp['path']}: if the next verdict is refused too, it is "
                             "saved as \"not checked: couldn't confirm\" and the option carries on." + way for x in errs]
                retry.append(grp)
            continue
        store["refusals"].pop(refusal_key(grp), None)
        fp_after = fingerprint(after, kind)
        stamp = {"on": TODAY, "by": vd["by"], "verdict": "corrected" if fix else "holds", "fp": fp_after,
                 "pages": [{"link": c["page"], "date": v["page_date"]} for c, v in vs]}
        store["stamps"][fp_after] = stamp
        if fix:
            store["fixes"][fp] = {"fields": fix, "fp_after": fp_after, "on": TODAY}
            fixed += 1
        else:
            held += 1
        log += [{"on": TODAY, "by": vd["by"], "item": grp["path"], "verdict": v["verdict"], "page": c["page"], "page_date": v["page_date"],
                 "page_words": text(v["page_words"]), "fix": v.get("fix") or {}} for c, v in vs]
    write_json(STORE, store)
    write_json(CHECK_LOG, log)
    os.remove(VERDICTS_FILE)
    if retry:
        retry_claims(cl, retry)
    elif os.path.exists(CLAIMS):
        os.remove(CLAIMS)
    lines.append(f"FRESH CHECK READ ({vd['by']}): {held} held, {fixed} corrected, {dropped} not shown on their page"
                 + (f", {gave_up} saved as not checked: couldn't confirm" if gave_up else "")
                 + (f", {len(retry)} sent back to the checker" if retry else "")
                 + (f", {stale} set aside because they changed since their claims were written (RE-ISSUED: the save checks them again)" if stale else "")
                 + ". The save applies them; tell the student in one line what changed.")
    return problems, lines


def ruled_from_check(d, x, rule, stamp):
    """A source the fresh check found the student can't apply to doesn't vanish: it moves to ruled_out with the rule
    the checker read on its page, stamped by that same check (the checker read that page against this student)."""
    inv = g(d, "deck", "investors", default={})
    if not (isinstance(inv, dict) and isinstance(stamp, dict)):
        return False
    r = {"name": text(x.get("name")), "link": x.get("stage_link") if is_link(x.get("stage_link")) else x.get("link"), "checked": True,
         "seen": text(x.get("stage_seen"))[:800], "about": rule.get("about") if rule.get("about") in RULED_ABOUT else "other",
         "against": rule.get("against"), "meets": "no", "why_not": (text(rule.get("because")) or f"Its page says: {text(rule.get('rule'))}")[:300],
         "next": ""}
    r["fresh"] = dict(stamp, fp=fingerprint(r, "ruled"), pages=[p for p in stamp.get("pages") or [] if isinstance(p, dict) and p.get("link") == r["link"]])
    if not isinstance(inv.get("ruled_out"), list):
        inv["ruled_out"] = []
    inv["ruled_out"] = [y for y in inv["ruled_out"] if not (isinstance(y, dict) and name_core(text(y.get("name"))) == name_core(r["name"]))] + [r]
    return True


def waiting_to_ruled(x, rule, stamp):
    """A source saved to wait for its next round that the fresh check found the student can't apply to: it is ruled out on
    that rule (its words, on the page that says who can apply), stamped by that same check, which read the page against
    this student. It no longer shows as one to check when it opens next."""
    x.update(link=x["stage_link"] if is_link(x.get("stage_link")) else x.get("link"), seen=text(x.get("stage_seen"))[:800],
             about=rule.get("about") if rule.get("about") in RULED_ABOUT else "other", against=rule.get("against"), meets="no",
             why_not=(text(rule.get("because")) or f"Its page says: {text(rule.get('rule'))}")[:300])
    for k in ("stage_link", "stage_seen", "rules", "deadline"):
        x.pop(k, None)
    if isinstance(stamp, dict):
        x["fresh"] = dict(stamp, fp=fingerprint(x, "ruled"),
                          pages=[p for p in stamp.get("pages") or [] if isinstance(p, dict) and p.get("link") == x["link"]])


def found_line(why, couldnt):
    """What the fresh check found, in one line the student reads beside a source it didn't confirm."""
    if couldnt:
        return "the check couldn't confirm it"
    return (text(why) or "the page didn't open, or the check couldn't confirm why")[:300]


def unconfirmed_to_ruled(d, x):
    """A money source whose check couldn't be confirmed stays on the page, marked: it moves to ruled_out as not checked,
    so the student reads who can apply on its page themselves, and the list carries on."""
    inv = g(d, "deck", "investors", default={})
    if not isinstance(inv, dict):
        return
    r = {"name": text(x.get("name")), "link": x.get("link") if is_link(x.get("link")) else x.get("stage_link"), "checked": False, "unconfirmed": True}
    inv["ruled_out"] = [y for y in inv.get("ruled_out") or [] if not (isinstance(y, dict) and name_core(text(y.get("name"))) == name_core(r["name"]))] + [r]


def attach_checks(d, old):
    """Puts the fresh check's results on the items in d: a stamp where the claim held (or the same claim was checked on
    the same page in the last 30 days), the correction where it was corrected, "not checked" where the page didn't
    show it. Returns (lines for the student, items still to check)."""
    store, lines, todo, drop_firms = load_store(), [], [], []
    legacy = set()
    if isinstance(old, dict) and old and version_tuple(old.get("kit_version")) < (0, 2, 0):
        legacy = {fingerprint(x, kind) for _, x, kind in web_items(old)}
    fresh_from = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=FRESH_REUSE_DAYS)).isoformat()
    reuse = {}
    for _, x, kind in web_items(old or {}) + web_items(d):
        st = x.get("fresh")
        if isinstance(st, dict) and st.get("fp") == fingerprint(x, kind) and text(st.get("on")) >= fresh_from:
            reuse.setdefault(st["fp"], st)
    for path, x, kind in web_items(d):
        fp = fingerprint(x, kind)
        if isinstance(x.get("fresh"), dict) and x["fresh"].get("fp") == fp:
            continue
        if fp in store["fixes"]:
            fx = store["fixes"][fp]
            was = {k: x.get(k) for k in fx["fields"]}
            x.update(fx["fields"])
            fp = fingerprint(x, kind)
            if kind == "firm" and any(isinstance(r, dict) and r.get("meets") == "no" for r in x.get("rules") or []):
                rule = next(r for r in x["rules"] if isinstance(r, dict) and r.get("meets") == "no")
                drop_firms.append(x)
                moved = ruled_from_check(d, x, rule, store["stamps"].get(fp))
                lines.append(f"DROPPED by the fresh check: {path} (the student can't apply: \"{text(rule.get('rule'))}\", "
                             f"{text(rule.get('because'))})." + (" It is listed under ruled_out, with that rule." if moved else ""))
                continue
            barred = (next((r for r in x.get("rules") or [] if isinstance(r, dict) and r.get("meets") == "no"), None)
                      if kind == "ruled" and x.get("about") == "deadline or round" else None)
            if barred is not None:
                waiting_to_ruled(x, barred, store["stamps"].get(fp))
                lines.append(f"RULED OUT by the fresh check: {path} ({text(x.get('name'))}): the student can't apply: \"{text(barred.get('rule'))}\" "
                             f"({text(barred.get('because'))}). It is listed as ruled out on that rule, not as one to check when it opens next.")
                continue
            if kind == "ruled" and x.get("about") == "deadline or round" and waiting_open(x):
                lines.append(f"REOPENED by the fresh check: {path} ({text(x.get('name'))}): its page shows a round open today "
                             f"({waiting_open(x)}). Read its rules against the student and save it in firms before the list is shown.")
            elif kind == "ruled" and x.get("meets") != "no":
                lines.append(f"REOPENED by the fresh check: {path} ({text(x.get('name'))}): its page doesn't rule the student out as saved "
                             f"(meets: {x.get('meets')}; {text(x.get('why_not'))}). Read its rules against the student before the list is shown.")
            else:
                lines.append(f"CORRECTED by the fresh check: {path}: " + "; ".join(f"{k} \"{text(str(was[k]))[:60]}\" is now \"{text(str(v))[:60]}\""
                                                                                for k, v in fx["fields"].items()))
        if fp in store["stamps"]:
            x["fresh"] = dict(store["stamps"][fp])
            x.pop("check_found", None)
        elif fp in reuse:
            x["fresh"] = dict(reuse[fp])
            x.pop("check_found", None)
        elif fp in store["drops"]:
            why, couldnt = store["drops"][fp]["why"], store["drops"][fp].get("couldnt") is True
            if couldnt:
                x["unconfirmed"] = True
            if kind == "fact":
                x.update(label="not checked", checked=False)
                x.pop("fresh", None)
            elif kind == "price":
                x.update(checked=False, price="not checked")
                x.pop("fresh", None)
            elif kind == "place":
                x.update(checked=False, active="not checked")
                x.pop("fresh", None)
            elif kind == "ruled":          # the reason isn't confirmed: it stays listed, marked, so the student reads that page themselves
                x.update(checked=False, check_found=found_line(why, couldnt))
                x.pop("fresh", None)
            else:
                drop_firms.append(x)
                if couldnt:
                    unconfirmed_to_ruled(d, x)
            if couldnt:
                lines.append(f"NOT CHECKED, COULDN'T CONFIRM: {path} ({text(x.get('name')) or text(x.get('text'))[:60]}): the checker's verdict "
                             "was refused twice, so it is saved as \"not checked: couldn't confirm\" and the option carries on. Tell the "
                             "student in one line.")
            else:
                lines.append(f"{'DROPPED' if kind == 'firm' else 'MARKED NOT CHECKED'} by the fresh check: {path} ({why}).")
            if kind == "ruled":
                lines.append(f"NOT CONFIRMED: {path} ({text(x.get('name'))}) is listed under \"Opened, not confirmed\", with its link and "
                             f"what the check found ({x['check_found']}). Tell the student just that, and to read who can apply on its "
                             "page: never the words or the reason you drafted for it, on the page or in chat.")
        elif fp not in legacy:
            todo.append((path, x, kind))
    if drop_firms:
        inv = d["deck"]["investors"]
        inv["firms"] = [f for f in inv["firms"] if not any(f is z for z in drop_firms)]
        todo = [(p, x, k) for p, x, k in todo if k != "firm"] + [(f"deck.investors.firms[{i}]", f, "firm") for i, f in enumerate(inv["firms"])
                                                              if not (isinstance(f.get("fresh"), dict) and f["fresh"].get("fp") == fingerprint(f, "firm"))
                                                              and fingerprint(f, "firm") not in legacy]
    return lines, todo


OWN_PAGE = ("that this address is the item's own page, which keeps these words (the single review, post, thread or listing, or "
            "the organisation's own page), not a numbered, sorted or offset page of a list or feed whose items move")


def write_claims(todo):
    items, n = [], 0
    for path, x, kind in todo:
        cs = []
        for c in claims_for(x, kind):
            n += 1
            confirm = [f"the words, word for word: \"{w}\"" for _, w in c["words"]] + [f"the number {v}" for v in c["nums"]]
            confirm += [f"the unit \"{u}\" with its number" for u in c["units"]] + [date_ask(r, c["words"]) for r in c["dates"]]
            confirm += [f"the time {show_clock(v)}" for v in c["times"]]
            confirm += [f"the name {' or '.join(c['names'])}"] if c["names"] else []
            confirm.append(OWN_PAGE)
            cs.append({"id": f"c{n}", "page": c["page"], "claim": c["say"], "confirm": confirm, "may_fix": c["fields"],
                       "now": {k: x.get(k) for k in c["fields"] if x.get(k) not in (None, "")}})
        items.append({"path": path, "kind": kind, "fp": fingerprint(x, kind), "item": {k: v for k, v in x.items() if k != "fresh"}, "claims": cs})
    batch = hashlib.sha256(json.dumps([i["fp"] for i in items] + [TODAY]).encode()).hexdigest()[:10]
    write_json(CLAIMS, {"batch": batch, "made": TODAY, "how": "Read shared/fact-check.md. Write launch-work/verdicts.json.",
                        "student": CTX["applicant"] if any(k in STUDENT_KINDS for _, _, k in todo) else {},
                        "claims": [dict(c, item=i["path"]) for i in items for c in i["claims"]], "items": items})
    return n


def check_first(todo):
    n = write_claims(todo)
    paths = [p for p, _, _ in todo]
    print(f"CHECK FIRST: nothing was saved yet. {len(todo)} web fact(s) are new, or changed since their check: "
          f"{', '.join(paths[:6])}{' and more' if len(paths) > 6 else ''}.")
    print(f"launch-work/claims.json lists them: {n} page(s) to re-open.")
    print("Next: a checker in a fresh context re-opens each page (rules.md, \"The fresh check\": a sub-agent given "
          "shared/fact-check.md and launch-work/claims.json, or a separate pass labelled as such) and writes "
          "launch-work/verdicts.json. Then run the same save again: it applies the verdicts. Show this part to the student "
          "only after that save.")
    return 3


def cmd_claims():
    d = load_json(os.path.join(WORK, "next.json")) or load_json("launch.json")
    if not isinstance(d, dict):
        refuse(["there's no launch-work/next.json or launch.json to read. Way out: write the change to launch-work/next.json first."])
    old = load_json("launch.json") or {}
    migrate(d, old)
    set_context(d)
    lines, todo = attach_checks(d, old)
    for x in lines:
        print(x)
    if not todo:
        print("CLAIMS: nothing new to check. Every web fact here holds a fresh check.")
        return 0
    return check_first(todo)


def fresh_note(x):
    """The fresh check, as the page shows it after a source: when, by whom, and the page's own date when it is old."""
    st = x.get("fresh") if isinstance(x, dict) else None
    if not isinstance(st, dict):
        return ""
    old = [p.get("date") for p in st.get("pages") or [] if isinstance(p, dict) and is_old(p.get("date"))]
    who = "in a separate pass" if st.get("by") == "a separate pass" else "by a fresh checker"
    out = f"re-checked {st.get('on')} {who}" + (", corrected" if st.get("verdict") == "corrected" else "")
    if old:
        out += f"; the page is dated {old[0]}, old evidence"
    return out


def is_old(date):
    m = re.fullmatch(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", text(date))
    if not m:
        return False
    when = datetime.date(int(m.group(1)), int(m.group(2) or 12), int(m.group(3) or 28))
    return (datetime.date.fromisoformat(TODAY) - when).days > OLD_DAYS


# ---------------- drawing plans (launch.html draws them, the student saves PNGs) ----------------

def look_in_use(d):
    b = d.get("brand") or {}
    return (b["look"], True) if b.get("picked") and b.get("look") else (PLAIN_LOOK, False)


def cta_colour(look):
    """The colour of every button and link in the brand: the look's first accent that stands out on its background
    (contrast 3 or more), so the guide, the page request and the deck never disagree."""
    bg, _, acc, _, _ = postkit.look_parts(look)
    if not acc:
        return postkit.look_parts(look)[1]
    ok = [a for a in acc if postkit.contrast(a, bg) >= 3]
    return (ok or [max(acc, key=lambda c: postkit.contrast(c, bg))])[0]


def best_on(panel, look):
    bg, ink, acc, sup, _ = postkit.look_parts(look)
    options = [ink, bg] + acc + sup
    return max(options, key=lambda c: postkit.contrast(c, panel))


def faces(look):
    fams = [k["family"] for k in look.get("type", [])] or ["InstrumentSans"]
    head, body = fams[0], fams[-1]
    return head, (700 if fam_has(head, "Bold") else 400), body


def pretty(fam):
    """The typeface's own name, as Google Fonts and Google Slides list it."""
    return {"IBMPlexSerif": "IBM Plex Serif"}.get(fam, re.sub(r"(?<=[a-z])(?=[A-Z])", " ", fam or ""))


def spacing(fam, weight, chars, design):
    """The line height (in em) and the padding above and below (in em) for text in one typeface that may run to two
    lines or more, read from the typeface's own letters (look.py line_fit): no line's ink touches the next line's, and
    the first and last lines' ink stays inside the box, so a headline never runs into what sits around it."""
    return lookcheck.line_fit(fam, weight, chars, design)


def spacing_vars(prefix, fam, weight, chars, design):
    lh, top, bottom = spacing(fam, weight, chars, design)
    return f"--{prefix}lh:{lh};--{prefix}pt:{top}em;--{prefix}pb:{bottom}em"


def monogram(name):
    words = [w for w in re.findall(r"[A-Za-z0-9]+", name)]
    if not words:
        return "?"
    return (words[0][0] + (words[1][0] if len(words) > 1 else "")).upper()


def T(s, x, y, w, h, fam, wt, size, c, al="left", va="top", lh=1.1, mn=None):
    return {"t": "text", "s": s, "x": x, "y": y, "w": w, "h": h, "fam": fam, "wt": wt, "size": size,
            "min": mn or max(14, int(size * 0.45)), "c": c, "al": al, "va": va, "lh": lh}


def plans_for(d):
    look, branded = look_in_use(d)
    bg, ink, acc, sup, _ = postkit.look_parts(look)
    accent = cta_colour(look)
    support = sup[0] if sup else accent
    head, hw, body = faces(look)
    name = text(d.get("name")) or "Your product"
    pub = d.get("public") or {}
    li, ig = pub.get("linkedin") or {}, pub.get("instagram") or {}
    brand = d.get("brand") or {}
    line = text(g(brand, "guide", "one_liner")) or text(li.get("tagline"))
    mono = monogram(name)
    plans = []

    def plan(pid, title, size_key, layers, why, safe=None):
        w, h = postkit.SIZES[size_key]
        for L in layers:      # a full-size rect is the background; any other rect is a mark (a bar, a rule) the words never touch
            if L["t"] == "rect":
                L["role"] = "bg" if (L["x"], L["y"], L["w"], L["h"]) == (0, 0, w, h) else "mark"
        plans.append({"id": pid, "title": title, "w": w, "h": h, "file": f"{pid}.png", "why": why, "layers": layers, "safe": safe})

    if branded:
        W, H = postkit.SIZES["wordmark"]
        plan("wordmark", "Wordmark", "wordmark", [
            {"t": "rect", "x": 0, "y": 0, "w": W, "h": H, "c": bg},
            T(name, 80, 90, W - 160, 190, head, hw, 150, ink, "center", "middle", 1.0),
            {"t": "rect", "x": W / 2 - 80, "y": 300, "w": 160, "h": 12, "c": accent}],
            "For the guide, the deck and anywhere the name appears on its own.")
    if text(li.get("name")):
        on = best_on(accent, look)
        plan("linkedin-logo", "LinkedIn Page logo", "linkedin-logo", [
            {"t": "rect", "x": 0, "y": 0, "w": 400, "h": 400, "c": accent},
            T(mono, 40, 60, 320, 280, head, hw, 230, on, "center", "middle", 1.0)],
            "Upload as the Page logo. Bold and simple, so it reads at small sizes.")
        plan("linkedin-cover", "LinkedIn Page cover", "linkedin-cover", [
            {"t": "rect", "x": 0, "y": 0, "w": 1128, "h": 191, "c": bg},
            {"t": "poly", "p": [[0, 0], [250, 0], [196, 191], [0, 191]], "c": accent},
            {"t": "rect", "x": 0, "y": 183, "w": 1128, "h": 8, "c": support},
            T(name, 300, 26, 790, 80, head, hw, 64, ink, "left", "bottom", 1.0),
            T(line or name, 300, 112, 790, 56, body, 400, 28, best_on(bg, look), "left", "top", 1.15)],
            "Upload as the cover image. The left end sits behind the logo on the Page, so the words start to its right.")
    if text(ig.get("name")):
        on = best_on(accent, look)
        plan("instagram-profile", "Instagram profile picture", "instagram-profile", [
            {"t": "rect", "x": 0, "y": 0, "w": 320, "h": 320, "c": accent},
            T(mono, 60, 70, 200, 180, head, hw, 170, on, "center", "middle", 1.0)],
            "Instagram shows it in a circle, so everything sits inside the middle.", safe={"x": 160, "y": 160, "r": 144})
        panels = [bg, accent, ink]
        for i, p in enumerate((ig.get("posts") or [])[:3]):
            panel = panels[i % 3]
            fg = best_on(panel, look)
            mark = accent if panel != accent and postkit.contrast(accent, panel) >= 3 else fg
            line_text = text(p.get("image_line"))
            if i == 0:      # the words sit low, above the rule
                words, bar = T(line_text, 90, 230, 900, 900, head, hw, 140, fg, "left", "bottom", 1.04, 48), (90, 130)
            elif i == 1:    # one statement, centred
                words, bar = T(line_text, 90, 230, 900, 860, head, hw, 150, fg, "center", "middle", 1.04, 48), (470, 130)
            else:           # big and high
                words, bar = T(line_text, 90, 200, 900, 760, head, hw, 168, fg, "left", "top", 1.0, 48), (90, 130)
            layers = [{"t": "rect", "x": 0, "y": 0, "w": 1080, "h": 1350, "c": panel},
                      {"t": "rect", "x": bar[0], "y": bar[1], "w": 140, "h": 16, "c": mark}, words,
                      {"t": "rect", "x": 90, "y": 1170, "w": 900, "h": 3, "c": mark},
                      T(name, 90, 1200, 900, 70, body, 700 if fam_has(body, "Bold") else 400, 40, fg, "left", "middle", 1.1)]
            plan(f"instagram-post-{i + 1}", f"Instagram post {i + 1}", "instagram-post", layers,
                 "Post it with caption " + str(i + 1) + " below.")
    return plans, branded


# ---------------- fonts as data, so pages work from a file and offline ----------------

def font_css(families):
    out = []
    for fam in dict.fromkeys(families):
        for style, weight in (("Regular", 400), ("Bold", 700)):
            path = os.path.join(lookcheck.FONT_DIR, f"{fam}-{style}.ttf")
            if os.path.exists(path):
                with open(path, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("ascii")
                out.append(f'@font-face{{font-family:"{fam}";src:url(data:font/ttf;base64,{b64}) format("truetype");'
                           f'font-weight:{weight};font-style:normal;font-display:block}}')
    return "\n".join(out)


# ---------------- the page ----------------

CSS = """
:root{--paper:#F4F5F7;--card:#FFFFFF;--ink:#15181E;--muted:#555C69;--line:#DADEE5;--violet:#57068C;--violet-soft:#F2EAF8;
--ok:#1D6A44;--ok-soft:#E5F3EB;--warn:#8A4A00;--warn-soft:#FBF0DF;--bad:#A3242C;--bad-soft:#FBE7E8;--teal:#0E5E6F;--teal-soft:#E2F1F4}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 "InstrumentSans",system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:var(--violet);text-underline-offset:2px}a:hover{text-decoration-thickness:2px}
.wrap{max-width:1080px;margin:0 auto;padding:0 16px}
header.top{background:var(--ink);color:#FFFFFF;padding:40px 0 32px}
header.top .kicker{margin:0 0 6px;color:#CDB6E0;font-weight:700;letter-spacing:.02em}
header.top h1{font-family:"InstrumentSerif",Georgia,serif;font-weight:400;font-size:clamp(40px,7vw,72px);line-height:var(--serlh);padding:var(--serpt) 0 var(--serpb);margin:0 0 12px}
header.top .line{margin:0;max-width:62ch;color:#E9EAEE;font-size:18px}
header.top .meta{margin:14px 0 0;color:#AEB3BD;font-size:14px}
.menu{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:-18px auto 0;position:relative}
.menu a{display:block;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;color:var(--ink);text-decoration:none;min-height:96px}
.menu a:hover{border-color:var(--violet)}
.menu .n{font-weight:700;display:block}.menu code{font-size:13px;color:var(--muted)}
.state{display:inline-block;margin-top:6px;font-size:12px;font-weight:700;border-radius:99px;padding:2px 8px;background:#EEF0F3;color:var(--muted)}
.state.done{background:var(--ok-soft);color:var(--ok)}.state.running{background:var(--warn-soft);color:var(--warn)}
.waiting{margin:18px 0 0;background:var(--warn-soft);border:1px solid #EBCB97;border-radius:10px;padding:10px 14px}
.nextstep{margin:12px 0 0;background:var(--ok-soft);border:1px solid var(--line);border-radius:10px;padding:10px 14px}
section.opt{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:28px 28px 20px;margin:22px 0}
section.opt>h2{font-family:"InstrumentSerif",Georgia,serif;font-weight:400;font-size:clamp(30px,4.4vw,42px);line-height:var(--serlh);padding:var(--serpt) 0 var(--serpb);margin:0 0 4px}
section.opt>.sub{margin:0 0 18px;color:var(--muted)}
h3{font-size:19px;margin:26px 0 8px}h4{font-size:16px;margin:16px 0 6px}
p{margin:0 0 10px;max-width:75ch}ul,ol{margin:0 0 12px;padding-left:22px}li{margin:4px 0}
.empty{color:var(--muted);background:#F7F8FA;border:1px dashed var(--line);border-radius:10px;padding:14px 16px}
.chip{display:inline-block;font-size:12px;font-weight:700;border-radius:6px;padding:1px 7px;margin-left:4px;vertical-align:1px;white-space:nowrap}
.l-you{background:#ECEEF2;color:#3A404B}.l-unchecked{background:var(--warn-soft);color:var(--warn)}.l-int{background:var(--teal-soft);color:var(--teal)}
.l-web{background:var(--ok-soft);color:var(--ok)}.l-launch{background:var(--violet-soft);color:var(--violet)}.l-guess{background:var(--warn-soft);color:var(--warn)}.l-nc{background:var(--bad-soft);color:var(--bad)}
.l-sample{background:var(--bad-soft);color:var(--bad)}
.src{font-size:13px;margin-left:4px;word-break:break-word}.basis{font-size:13px;margin-left:4px;color:var(--muted);font-style:italic;word-break:break-word}
.samplenote{margin:18px 0 0;background:var(--bad-soft);border:1px solid #EBC0C3;border-radius:10px;padding:10px 14px}
.domainhelp li{margin:8px 0}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.box{border:1px solid var(--line);border-radius:10px;padding:14px 16px;background:#FCFCFD}
.box h4{margin-top:0}
.table{width:100%;border-collapse:collapse;font-size:15px}
.table th,.table td{text-align:left;vertical-align:top;border-top:1px solid var(--line);padding:9px 8px}
.table th{font-size:13px;color:var(--muted);border-top:0}
.scroll{overflow-x:auto}.table td{overflow-wrap:anywhere}
.lead-row td{background:#FBFCF9}.sep td{font-weight:700;color:var(--muted);background:#F7F8FA}
.copy{font:inherit;font-size:13px;font-weight:700;border:1px solid var(--line);background:#FFFFFF;border-radius:6px;padding:3px 10px;cursor:pointer;color:var(--ink)}
.copy:hover{border-color:var(--violet);color:var(--violet)}
.pastebox{position:relative;margin:6px 0 14px}.pastebox .copy{position:absolute;top:8px;right:8px}
.paste{white-space:pre-wrap;background:#F7F8FA;border:1px solid var(--line);border-radius:8px;padding:12px 76px 12px 14px}
.count{font-size:13px;color:var(--muted)}
.imgs{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px}
.img{border:1px solid var(--line);border-radius:10px;padding:12px;background:#FCFCFD}
.img canvas{display:block;width:100%;height:auto;border-radius:4px;background:#EEF0F3}
.img.wide{grid-column:1/-1}.imgs.li{grid-template-columns:minmax(180px,1fr) 3fr;align-items:start}.img p{font-size:13px;color:var(--muted);margin:6px 0}
.save{font-weight:700;font-size:14px}.warn{color:var(--bad);font-weight:700}
.big{font-family:"InstrumentSerif",Georgia,serif;font-size:clamp(34px,5vw,52px);line-height:var(--serlh);padding:var(--serpt) 0 var(--serpb);margin:4px 0 6px}
.bm{display:grid;grid-template-columns:1fr 1fr;gap:0;border:1px solid var(--line);border-radius:10px;overflow:hidden}
.bm div{padding:12px 14px;border-top:1px solid var(--line)}.bm div:nth-child(odd){border-right:1px solid var(--line)}
.bm div:nth-child(-n+2){border-top:0}.bm b{display:block;font-size:13px;color:var(--muted)}
.swatches{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.sw{width:118px;border:1px solid var(--line);border-radius:8px;overflow:hidden;font-size:12px;background:#FFFFFF}
.sw i{display:block;height:54px}.sw span{display:block;padding:5px 7px}
.lookcard{border-radius:12px;padding:22px;border:1px solid var(--line)}
.lookcard .h{font-size:40px;margin:0 0 8px}.lookcard .btn{display:inline-block;padding:10px 18px;border-radius:8px;font-weight:700;margin-top:8px}
.qr{display:block;width:160px;height:160px}
.gsheet{background:var(--gbg);color:var(--gink);font-family:var(--gbody),sans-serif;border:1px solid var(--line);border-radius:14px;padding:36px 32px}
.gbar{width:72px;height:8px;background:var(--gacc);margin:0 0 22px}
.gname{font-family:var(--ghead),serif;font-weight:var(--ghw);font-size:clamp(46px,8vw,88px);line-height:var(--gnlh);padding:var(--gnpt) 0 var(--gnpb);margin:0 0 12px}
.gline{font-size:21px;line-height:1.35;max-width:36ch;margin:0}
.ggrid{display:grid;grid-template-columns:1fr 1fr;gap:26px 36px;margin-top:30px;border-top:2px solid var(--gink);padding-top:24px}
.gsheet h5{font-size:14px;font-weight:700;margin:0 0 10px}.gsheet h5.gm{margin-top:18px}.gsheet ul,.gsheet ol{padding-left:20px;margin:0}
.gsws{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:10px}
.gsw{font-size:13px;line-height:1.3}.gsw i{display:block;height:56px;border-radius:6px;border:1px solid var(--gink);margin-bottom:6px}.gsw b,.gsw span{display:block}
.gtype{font-size:30px;line-height:1.1;margin:0 0 2px}.gsmall{font-size:13px;margin:0 0 12px}
.gbtn{display:inline-block;background:var(--gacc);color:var(--gon);padding:10px 18px;border-radius:6px;font-weight:700;margin:0 8px 8px 0}
.live{display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.slides li{margin:10px 0}.slides .hl{font-weight:700}
.gap{background:var(--warn-soft);border-radius:8px;padding:6px 10px;display:block;margin-top:4px}
ul.rules{margin:6px 0 0;padding-left:18px;font-size:14px}
.check{list-style:none;padding:0}.check li{padding-left:28px;position:relative}
.check li::before{content:"";position:absolute;left:0;top:4px;width:16px;height:16px;border:2px solid var(--muted);border-radius:4px}
.check li.done::before{background:var(--ok);border-color:var(--ok)}
footer{color:var(--muted);font-size:14px;padding:10px 0 48px}footer p{max-width:none}
@media (max-width:820px){.menu{grid-template-columns:1fr 1fr}.grid2,.ggrid{grid-template-columns:1fr}.gsheet{padding:26px 18px}section.opt{padding:20px 16px 14px}}
@media (max-width:640px){.table.stack thead{display:none}.table.stack,.table.stack tbody,.table.stack tr,.table.stack td{display:block;width:100%}
.table.stack tr{border-top:1px solid var(--line);padding:8px 0}.table.stack td{border:0;padding:2px 0}
.table.stack td[data-label]::before{content:attr(data-label);display:block;font-size:12px;font-weight:700;color:var(--muted)}
.table.stack td[data-label=""]::before{content:none}}
@media (max-width:480px){.imgs.li{grid-template-columns:1fr}.menu{grid-template-columns:1fr}.menu a{min-height:0}.bm{grid-template-columns:1fr}.bm div:nth-child(odd){border-right:0}.bm div:nth-child(2){border-top:1px solid var(--line)}}
@media print{.menu,.copy,.save{display:none}section.opt{break-inside:auto;border:0}}
"""

JS = r"""
(function(){
  var GAP=0.08;   /* clear space between one line's lowest ink and the next line's highest, as a share of the size (look.py INK_GAP) */
  function wrap(ctx, words, maxW){var lines=[],cur='';words.forEach(function(w){var t=cur?cur+' '+w:w;if(!cur||ctx.measureText(t).width<=maxW){cur=t;}else{lines.push(cur);cur=w;}});if(cur)lines.push(cur);return lines;}
  function ink(ctx,s){var m=ctx.measureText(s);return {a:m.actualBoundingBoxAscent||0,d:m.actualBoundingBoxDescent||0,l:m.actualBoundingBoxLeft||0,r:(m.actualBoundingBoxRight==null?m.width:m.actualBoundingBoxRight)};}
  function overlap(a,b){return a.x<b.x+b.w-0.5&&b.x<a.x+a.w-0.5&&a.y<b.y+b.h-0.5&&b.y<a.y+a.h-0.5;}
  function inCircle(b,c){return [[b.x,b.y],[b.x+b.w,b.y],[b.x,b.y+b.h],[b.x+b.w,b.y+b.h]].every(function(p){var dx=p[0]-c.x,dy=p[1]-c.y;return dx*dx+dy*dy<=c.r*c.r;});}
  /* Lines are spaced by their own ink: the tallest letter above the baseline and the deepest below it, measured in
     this typeface, plus a gap. The block is placed by its ink too, so it sits inside its box, never on the edge. */
  function place(ctx,L,size){ctx.font=L.wt+' '+size+'px "'+L.fam+'"';
    var lines=wrap(ctx,String(L.s).split(/\s+/).filter(Boolean),L.w);if(!lines.length)return {size:size,lines:[],ok:true};
    var ms=lines.map(function(x){return ink(ctx,x);}),A=0,D=0;ms.forEach(function(m){A=Math.max(A,m.a);D=Math.max(D,m.d);});
    var pitch=Math.max(size*L.lh,A+D+size*GAP),first=ms[0].a,height=first+(lines.length-1)*pitch+ms[ms.length-1].d;
    var top=L.va==='middle'?L.y+(L.h-height)/2:(L.va==='bottom'?L.y+L.h-height:L.y);
    var out=lines.map(function(s,i){var m=ms[i],base=top+first+i*pitch,w=m.l+m.r;
      var x=L.al==='center'?L.x+(L.w-w)/2+m.l:(L.al==='right'?L.x+L.w-m.r:L.x+m.l);
      return {s:s,x:x,base:base,box:{x:x-m.l,y:base-m.a,w:w,h:m.a+m.d}};});
    var ok=out.every(function(b){return b.box.x>=L.x-0.5&&b.box.x+b.box.w<=L.x+L.w+0.5&&b.box.y>=L.y-0.5&&b.box.y+b.box.h<=L.y+L.h+0.5;});
    return {size:size,lines:out,ok:ok};}
  function fit(ctx,L,safe){var size=L.size;for(;;){var r=place(ctx,L,size);
    if(safe)r.ok=r.ok&&r.lines.every(function(b){return inCircle(b.box,safe);});
    if(r.ok||size<=L.min)return r;size=Math.max(L.min,Math.floor(size*0.94));}}
  function draw(p){var cv=document.getElementById('cv-'+p.id);if(!cv)return;var ctx=cv.getContext('2d'),fits=true,texts=[],marks=[];
    p.layers.forEach(function(L,li){
      if(L.t==='rect'){ctx.fillStyle=L.c;ctx.fillRect(L.x,L.y,L.w,L.h);if(L.role==='mark')marks.push({x:L.x,y:L.y,w:L.w,h:L.h});}
      else if(L.t==='poly'){ctx.fillStyle=L.c;ctx.beginPath();L.p.forEach(function(pt,i){if(i)ctx.lineTo(pt[0],pt[1]);else ctx.moveTo(pt[0],pt[1]);});ctx.closePath();ctx.fill();
        var xs=L.p.map(function(q){return q[0];}),ys=L.p.map(function(q){return q[1];});
        marks.push({x:Math.min.apply(null,xs),y:Math.min.apply(null,ys),w:Math.max.apply(null,xs)-Math.min.apply(null,xs),h:Math.max.apply(null,ys)-Math.min.apply(null,ys)});}
      else if(L.t==='text'){var r=fit(ctx,L,p.safe);fits=fits&&r.ok;ctx.fillStyle=L.c;ctx.textBaseline='alphabetic';
        r.lines.forEach(function(b){ctx.fillText(b.s,b.x,b.base);texts.push({layer:li,s:b.s,x:b.x,base:b.base,font:ctx.font,box:b.box});});}
    });
    /* The drawing checks itself: no line's ink on another's or on a bar or rule, all of it on the image (and inside the circle a profile picture is cropped to). */
    var clash=[];texts.forEach(function(t,i){var b=t.box;
      if(b.x<-0.5||b.y<-0.5||b.x+b.w>p.w+0.5||b.y+b.h>p.h+0.5)clash.push('"'+t.s+'" runs off the image');
      if(p.safe&&!inCircle(b,p.safe))clash.push('"'+t.s+'" sits outside the circle the platform crops it to');
      texts.slice(i+1).forEach(function(u){if(overlap(b,u.box))clash.push('"'+t.s+'" touches "'+u.s+'"');});
      marks.forEach(function(m){if(overlap(b,m))clash.push('"'+t.s+'" touches a bar or rule');});});
    if(clash.length)fits=false;
    cv.setAttribute('data-boxes',JSON.stringify({w:p.w,h:p.h,safe:p.safe||null,texts:texts,marks:marks,clash:clash}));
    cv.setAttribute('data-ready','1');cv.setAttribute('data-fits',fits?'1':'0');
    if(!fits){var n=document.getElementById('warn-'+p.id);if(n)n.textContent=clash.length?'The words don\'t sit cleanly ('+clash[0]+'). Shorten them and rebuild the page.':'Some words were too long to fit at a readable size. Shorten them and rebuild the page.';}
    var a=document.getElementById('save-'+p.id);
    if(a&&cv.toBlob){cv.toBlob(function(b){if(b){a.href=URL.createObjectURL(b);a.removeAttribute('aria-disabled');}},'image/png');}
  }
  var el=document.getElementById('draw-plans');
  if(el){var plans=JSON.parse(el.textContent),want={};
    plans.forEach(function(p){p.layers.forEach(function(L){if(L.t==='text')want[L.wt+' 40px "'+L.fam+'"']=1;});});
    var loads=Object.keys(want).map(function(f){return document.fonts&&document.fonts.load?document.fonts.load(f):Promise.resolve();});
    Promise.all(loads).then(function(){plans.forEach(draw);},function(){plans.forEach(draw);});}
  document.addEventListener('click',function(ev){var b=ev.target.closest?ev.target.closest('[data-copy]'):null;if(!b)return;
    var src=document.getElementById(b.getAttribute('data-copy'));if(!src)return;var t=src.innerText;
    function done(){var old=b.textContent;b.textContent='Copied';setTimeout(function(){b.textContent=old;},1400);}
    function fallback(){var ta=document.createElement('textarea');ta.value=t;document.body.appendChild(ta);ta.select();try{document.execCommand('copy');done();}catch(x){}document.body.removeChild(ta);}
    if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(done,fallback);}else{fallback();}});
})();
"""

LABEL_CLASS = {"your words": "l-you", "your words, not checked": "l-unchecked", "from your interviews": "l-int", SAMPLE_LABEL: "l-sample",
               "from the checked sources": "l-web", "from your Launch work": "l-launch", "AI's guess, to test": "l-guess", "not checked": "l-nc"}


def chip(label):
    return f'<span class="chip {LABEL_CLASS.get(label, "l-you")}">{e(label)}</span>' if label else ""


def link(href, label=None):
    return f'<a href="{e(href)}" target="_blank" rel="noopener">{e(label or host(href))}</a>' if is_link(href) else e(label or "")


def checked_tag(x):
    return "" if x.get("checked") is not False else ' <span class="chip l-nc">not checked</span>'


def unconfirmed(x):
    return ' <span class="count">(couldn\'t confirm)</span>' if isinstance(x, dict) and x.get("unconfirmed") is True else ""


def fact(f, d=None):
    if not isinstance(f, dict) or not text(f.get("text")):
        return ""
    return f'{e(f["text"])} {chip(f.get("label"))}{unconfirmed(f)}{source_html(f, d)}'


def basis_of(d, f):
    """Where an AI's guess started, if it has a starting point: its own link, or the page behind a figure it carries.
    It is never shown as a source: no footnote number, no "Sources" line, only "based on"."""
    if not isinstance(f, dict) or f.get("label") != GUESS:
        return None
    return f if is_link(f.get("link")) else (carried_source(d, f) if d else None)


def basis_name(b):
    return text(b.get("source")) or host(b["link"])


def source_html(f, d=None):
    """The page behind a fact, with its fresh check and, for old evidence, the page's own date. A line "from your
    Launch work" that carries a checked figure shows the page it came from. An AI's guess never shows a source: what
    it started from reads "based on", in plain text, apart from the sources."""
    if isinstance(f, dict) and f.get("label") == GUESS:
        b = basis_of(d, f)
        return f' <span class="basis">based on: {e(basis_name(b))} ({e(host(b["link"]))}), a starting point, not proof</span>' if b else ""
    src = f if is_link(f.get("link")) else (carried_source(d, f) if d else None)
    if not src:
        return ""
    note = fresh_note(src)
    via = "" if src is f else "from "
    return f' <span class="src">{via}{link(src["link"], text(src.get("source")) or None)}{" (" + e(note) + ")" if note else ""}</span>'


def facts(lst, d=None):
    items = [fact(f, d) for f in lst or [] if isinstance(f, dict)]
    return "<ul>" + "".join(f"<li>{x}</li>" for x in items if x) + "</ul>" if any(items) else ""


def table(heads, rows, cls=""):
    """A table that stacks into one card per row on a phone, each cell under its own heading."""
    head = "".join(f"<th>{h}</th>" for h in heads)
    body = "".join("<tr>" + "".join(f'<td data-label="{e(re.sub("<[^>]+>", "", h))}">{c}</td>' for h, c in zip(heads, r)) + "</tr>" for r in rows)
    return f'<div class="scroll"><table class="table stack {cls}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def copyable(cid, body):
    return (f'<div class="pastebox"><div class="paste" id="{cid}">{e(body)}</div>'
            f'<button class="copy" type="button" data-copy="{cid}" aria-label="Copy this text">Copy</button></div>')


def empty(option):
    name, cmd, what = NAMES[option]
    return f'<p class="empty">Not started yet. Type <code>{cmd}</code> to do this: {e(what)}</p>'


def sec_read(d):
    r = d.get("read") or {}
    rows = []
    if d["start"] == "questions":
        rows.append("<p>No Discover or Build page in this folder, so Launch started from five quick questions.</p>")
        rows.append("<ul>" + "".join(f"<li><b>{e(q.get('q'))}</b> {e(q.get('a')) or '<i>not answered yet</i>'} {chip('your words, not checked') if text(q.get('a')) else ''}</li>"
                                     for q in d.get("questions") or []) + "</ul>")
    else:
        src = " and ".join(x for x, k in (("your Discover page", "discovery_updated"), ("your Build page", "build_updated")) if r.get(k))
        rows.append(f"<p>Launch read {e(src)} on {e(r.get('read_on'))}, and never changes them.</p><ul>")
        for label, key in (("The idea", "idea"), ("Who it's for", "who"), ("The problem", "problem"), ("What they do today", "today"),
                           ("What you built", "feature"), ("The ask", "ask"), ("Your success mark", "success_mark"), ("The last check", "check")):
            if text(r.get(key)):
                rows.append(f"<li><b>{label}:</b> {e(r[key])} {chip('your words') if key in ('idea', 'ask', 'success_mark') else ''}</li>")
        if r.get("interviews"):
            fake = samples(d)
            if fake:
                real = r["interviews"] - len(fake)
                rows.append(f"<li><b>Interviews:</b> {r['interviews']} ({e('; '.join(r.get('roles') or []))}). {len(fake)} of them are sample "
                            f"interviews, made up for practice ({e(sample_why(d))}){f', {real} real' if real > 0 else ''}. {chip(SAMPLE_LABEL)}</li>")
            else:
                rows.append(f"<li><b>Interviews:</b> {r['interviews']} ({e('; '.join(r.get('roles') or []))}) {chip('from your interviews')}</li>")
        rows.append("</ul>")
    return ('<section class="opt" id="read"><h2>What Launch knows</h2><p class="sub">The starting point every option builds on.</p>'
            + "".join(rows) + "</section>")


def fill(d, t):
    """Posts, about and bio carry {address} where the web address goes: the page puts in the address once Claude saw it load."""
    app = g(d, "public", "app", default={}) or {}
    live = text(app.get("address")) if app.get("loads") is True else ""
    return (t or "").replace(ADDRESS, live or "(your web address, once it's online)")


def checklist_items(s):
    """The checklist in its fixed order: fixes in Build first, then the domain, putting it online, the smoke test, any fix
    that must come before posting, the profiles and the posts."""
    app = s.get("app") or {}
    ready = [x for x in app.get("ready") or [] if isinstance(x, dict) and text(x.get("build_request"))]
    first, after = [], []
    for x in ready:
        if x.get("decision") == "fix in Build first":
            first.append({"kind": "fix in Build first", "item": "First, in Build (/build-make): " + text(x["build_request"]), "done": False})
        elif x.get("id") in BLOCKS_POSTING:
            first.append({"kind": "fix before posting", "done": False, "item": f"Before the profiles and posts, so {BLOCKS_POSTING[x['id']]}, "
                          f"paste into Build (/build-make): {text(x['build_request'])} Then run /launch-public again to copy the page."})
        else:
            after.append({"kind": "other", "done": False, "item": f"When you can, paste into Build (/build-make): {text(x['build_request'])} "
                          "Then run /launch-public again to copy the page."})
    signup = [x for x in ready if x.get("id") == "signup"]
    if signup and "netlify" in text(app.get("host")).lower():
        kind = "put it online" if signup[0].get("decision") == "fix in Build first" else "fix before posting"
        after.append({"kind": kind, "done": False, "link": "https://app.netlify.com/",
                      "item": "Once the signup is fixed: in Netlify, open your project's Forms page and choose Enable form detection, "
                              "then drag the launch-site folder onto the project's deploys page again so Netlify finds the form. "
                              "Signups then show under Forms."})
    items = first + [x for x in s.get("checklist") or [] if isinstance(x, dict)] + after
    return sorted(items, key=lambda x: CHECK_ORDER.index(x.get("kind")) if x.get("kind") in CHECK_ORDER else len(CHECK_ORDER))


def registrar_links(x):
    """Each name idea at two registrars, so the student can compare: the link the kit saved, then any registrar it doesn't cover."""
    name = text(x.get("name")).lower()
    have = [link(x.get("search_link"), f"Check on {host(x.get('search_link')).split('.')[0].capitalize() or 'the registrar'}")] if is_link(x.get("search_link")) else []
    for label, pattern in REGISTRARS:
        if label.lower() not in text(x.get("search_link")).lower() and DOMAIN.match(name or "-"):
            have.append(link(pattern.format(name), f"Check on {label}"))
    return "<br>".join(have)


def domain_help(d, s):
    """What a domain is, where to buy one, how to connect it to the site that is online and what happens after, in plain
    words for someone who has never bought one. No price unless one is labelled (public.domain_cost). Launch never buys."""
    app = s.get("app") or {}
    hostname = text(app.get("host")).lower()
    names = [text(x.get("name")) for x in s.get("domains") or [] if isinstance(x, dict) and text(x.get("name"))]
    pick = text(s.get("domain_pick")) or (names[0] if names else "yourname.com")
    live = text(app.get("address")) if app.get("loads") is True else ""
    if "netlify" in hostname:
        connect = ("In Netlify, open your project, then Domain management, then Add a domain, and type " + e(pick) + ". Netlify then "
                   "shows what to copy into your registrar's DNS settings (its name servers, or a record). Netlify's own steps are on that screen.")
        padlock = "Netlify sets it up for you, free, once the domain points to it."
        redo = "drag the new launch-site folder onto your project's Deploys page in Netlify"
    elif "github" in hostname:
        connect = ("On GitHub, open your repository's Settings, then Pages, then Custom domain, type " + e(pick) + " and save. GitHub's "
                   "guide lists the records to add in your registrar's DNS settings: " + link("https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site", "Configuring a custom domain") + ".")
        padlock = "GitHub sets it up once the domain points to it: then tick Enforce HTTPS under Settings, Pages."
        redo = "upload the new files to your repository again"
    else:
        connect = ("Your host's own \"add a domain\" or \"custom domain\" steps say what to type there and what to copy into your "
                   "registrar's DNS settings.")
        padlock = "Most hosts set it up for you once the domain points to them; your host's domain page says."
        redo = "put the new files online the same way you did the first time"
    cost = s.get("domain_cost") if isinstance(s.get("domain_cost"), dict) and text(s["domain_cost"].get("text")) else None
    price = f"<li><b>What it costs.</b> {fact(cost, d)}</li>" if cost else ""
    return ('<h4>Your own domain, in plain words</h4><ul class="domainhelp">'
            '<li><b>What it is.</b> A domain is your own web address, such as ' + e(pick) + '. You rent it by the year from a company '
            'called a registrar. Your site stays where you put it online; the domain only points people to it. You don\'t need one to '
            'start: ' + (f'{link(live, host(live))} works today.' if live else 'the free address your host gives you works today.') + '</li>'
            '<li><b>Where to buy one.</b> At a registrar, such as Namecheap or GoDaddy: each name above has a link to both, and the '
            'registrar shows its price and whether it is taken. You buy it yourself, in your own account. Launch never buys anything.</li>'
            + price +
            f'<li><b>Connecting it to your site.</b> {connect} It may take a while before the new address works everywhere: if it '
            'doesn\'t open at once, try again later.</li>'
            '<li><b>What happens after.</b> You pay by the year. Your registrar account shows the renewal date and the renewal price, '
            'which can differ from the first year\'s: check both before you pay. Turn on auto-renew, or put the renewal date in your '
            'calendar: a domain that lapses can be bought by someone else.</li>'
            f'<li><b>The padlock.</b> The padlock beside the address (SSL, the s in https) shows the site is secure. {padlock}</li>'
            '<li><b>Changing the site later.</b> Change it in Build (/build-make), run /launch-public again to copy the page into '
            f'launch-site, then {redo}. The domain stays the same.</li></ul>')


def sec_public(d):
    s = d.get("public") or {}
    if not s:
        return empty("public"), []
    out = []
    doms = s.get("domains") or []
    if doms:
        out.append('<h3>A domain</h3><p>Launch can\'t see whether a name is free. Open each link to check, and buy it yourself if you want it.'
                   + (f' Your pick: <b>{e(clause(s.get("domain_pick")))}</b>.' if text(s.get("domain_pick")) else "") + "</p>")
        out.append(table(["Name", "Why it fits", "Is it free? (a registrar shows the price)"],
                         [[f'<b>{e(x.get("name"))}</b>', e(x.get("why")), registrar_links(x)] for x in doms if isinstance(x, dict)]))
        out.append(domain_help(d, s))
    app = s.get("app") or {}
    if app:
        out.append("<h3>Your app online</h3>")
        if app.get("steps"):
            out.append(f'<p>{e(app.get("host") or "")}{": " if app.get("host") else ""}you do these steps; Launch never signs up or publishes for you.</p><ol>'
                       + "".join(f"<li>{e(x)}</li>" for x in app["steps"]) + "</ol>")
        if text(app.get("note")):
            out.append(f"<p>{e(app['note'])}</p>")
        out.append(ready_html(d, app))
        if text(app.get("address")):
            if app.get("loads") is True:
                qr = postkit.qr_svg(app["address"], 160, "#15181E", "#FFFFFF")
                out.append(f'<div class="live">{qr}<p>Live at {link(app["address"], app["address"])}.<br>Claude opened it on {e(app.get("checked_on"))} and saw: "{e(app.get("seen"))}".<br>The QR code opens it: use it on a slide or a printed card.</p></div>')
            else:
                out.append(f'<p class="warn">{e(app["address"])} didn\'t load when Claude opened it on {e(app.get("checked_on"))}. Check the steps above and give the address again.</p>')
    for key, title in (("linkedin", "LinkedIn company page"), ("instagram", "Instagram")):
        kit = s.get(key) or {}
        if not kit:
            continue
        out.append(f"<h3>{title}</h3><div class=\"grid2\"><div>")
        out.append(f'<h4>Name</h4>{copyable(f"{key}-name", text(kit.get("name")))}')
        out.append("<h4>Handle ideas</h4><p>" + ", ".join(f"<b>{e(h)}</b>" for h in kit.get("handles") or []) + "</p><p class=\"count\">The platform says on sign-up whether a handle is free.</p>")
        if key == "linkedin":
            out.append(f'<h4>Tagline <span class="count">{len(text(kit.get("tagline")))} of 120 characters</span></h4>{copyable("linkedin-tagline", text(kit.get("tagline")))}')
            out.append(f'</div><div><h4>About <span class="count">{len(fill(d, text(kit.get("about"))))} of 2,000 characters</span></h4>{copyable("linkedin-about", fill(d, text(kit.get("about"))))}')
        else:
            out.append(f'</div><div><h4>Bio <span class="count">{len(fill(d, text(kit.get("bio"))))} of 150 characters</span></h4>{copyable("instagram-bio", fill(d, text(kit.get("bio"))))}')
        if text(kit.get("steps_link")):
            out.append(f"<p>Start here: {link(kit['steps_link'])}</p>")
        out.append("</div></div><h4>Three first posts</h4>")
        for i, p in enumerate(kit.get("posts") or []):
            body = p if isinstance(p, str) else text(p.get("caption"))
            extra = "" if isinstance(p, str) else f'<p class="count">On its image: "{e(p.get("image_line"))}" (Instagram post {i + 1} below)</p>'
            out.append(f'<p><b>Post {i + 1}</b></p>{extra}{copyable(f"{key}-post-{i + 1}", fill(d, body))}')
    plans, branded = plans_for(d)
    plans = [p for p in plans if p["id"] != "wordmark"]
    if plans:
        note = "Drawn in your brand look." if branded else "Drawn in a plain look for now: /launch-brand redraws them in your brand."
        out.append(f"<h3>Profile images, banner and post images</h3><p>{note} Each is the exact size the platform asks for. Save each as a PNG and upload it yourself.</p>")
        li_plans = [p for p in plans if p["id"].startswith("linkedin")]
        ig_plans = [p for p in plans if p["id"].startswith("instagram")]
        if li_plans:
            out.append("<h4>For LinkedIn</h4>" + images_html(li_plans, "li"))
        if ig_plans:
            out.append("<h4>For Instagram</h4>" + images_html(ig_plans))
    shop = s.get("shopify") or {}
    if shop.get("applies") is True:
        out.append("<h3>Shopify</h3><ol>" + "".join(f"<li>{e(x)}</li>" for x in shop.get("steps") or []) + "</ol>")
        out.append(f'<h4>Product title</h4>{copyable("shopify-title", text(shop.get("product_title")))}<h4>Product description</h4>{copyable("shopify-desc", fill(d, text(shop.get("product_description"))))}')
    elif shop.get("applies") is False:
        out.append(f'<h3>Shopify</h3><p>Not for this product: {e(text(shop.get("why")).rstrip(".") or "it is not a physical product")}.</p>')
    sm = s.get("smoke_test") or {}
    if sm:
        choice = {"yes": "You chose to run it.", "later": "You chose to run it later.", "no": "You chose not to run one now."}.get(sm.get("choice"), "")
        out.append(f'<h3>A smoke test</h3><p>{e(sm.get("how"))} {choice}</p>')
    items = checklist_items(s)
    if items:
        out.append('<h3>Checklist</h3><p class="count">In this order: fixes first, the smoke test before anything sends people to the page.</p><ul class="check">' + "".join(
            f'<li class="{"done" if x.get("done") else ""}">{e(x.get("item"))}{" " + link(x.get("link"), "open") if is_link(x.get("link")) else ""}{" (done)" if x.get("done") else ""}</li>' for x in items) + "</ul>")
    return "".join(out), plans


def ready_html(d, app):
    """What a stranger would meet on the published page, and what the student decided about each."""
    rows = [x for x in app.get("ready") or [] if isinstance(x, dict)]
    out = []
    if rows:
        out.append("<h4>What a stranger would meet</h4><p>Launch checked the page you'd publish. You can put it online now to try it; "
                   "these fixes are on your checklist, the first ones before your profiles and posts, so the first people they bring aren't lost.</p><ul>")
        for x in rows:
            fix = x.get("decision") == "fix in Build first"
            now = ("Fix in Build first." if fix else "Fix before your profiles and posts." if x.get("id") in BLOCKS_POSTING else "Fix when you can.")
            out.append(f"<li>{e(x.get('what'))} <b>{now}</b></li>")
        out.append("</ul>")
        for x in rows:
            if text(x.get("build_request")):
                out.append(f"<p class=\"count\">Paste into /build-make, in this folder:</p>{copyable('build-' + text(x.get('id')), text(x['build_request']))}")
    b = d.get("brand") or {}
    ids = {x.get("id") for x in rows}
    if (app.get("form") == "web page" and d["options"].get("brand") == "done" and b.get("look") and "look" not in ids
            and os.path.isdir("product") and not uses_look(web_texts("product"), b["look"])):
        out.append(f'<p class="warn">Your page keeps the look it has from Build, while your posts, images and deck use your brand look.</p>'
                   f'<p class="count">To match them, paste into /build-make, then run /launch-public again to copy the page:</p>'
                   f'{copyable("build-look", look_request(b["look"]))}')
    return "".join(out)


def images_html(plans, kind=""):
    cells = []
    for p in sorted(plans, key=lambda p: p["w"] / p["h"]) if kind == "li" else plans:
        wide = " wide" if p["w"] / p["h"] > 3 and kind != "li" else ""
        cells.append(f'<div class="img{wide}"><canvas id="cv-{p["id"]}" width="{p["w"]}" height="{p["h"]}" aria-label="{e(p["title"])}"></canvas>'
                     f'<p><b>{e(p["title"])}</b>, {p["w"]} x {p["h"]} px. {e(p["why"])}</p><p class="warn" id="warn-{p["id"]}"></p>'
                     f'<a class="save" id="save-{p["id"]}" download="{e(p["file"])}" href="#" aria-disabled="true">Save PNG</a></div>')
    return f'<div class="imgs {kind}">' + "".join(cells) + "</div>"


def swatches(look):
    return '<div class="swatches">' + "".join(
        f'<div class="sw"><i style="background:{e(c["hex"])}"></i><span><b>{e(c["name"])}</b><br>{e(c["hex"])}, {e(c["role"])}</span></div>'
        for c in look.get("colours", [])) + "</div>"


def card_spacing(head, line):
    lh, top, bottom = spacing(head, 400, line, 1.05)
    return f"line-height:{lh};padding:{top}em 0 {bottom}em"


def look_card(lk, title, line):
    bg, ink, acc, sup, fams = postkit.look_parts(lk)
    head = fams[0] if fams else "InstrumentSans"
    body = fams[-1] if fams else head
    btn = best_on(cta_colour(lk), lk)
    _, lines = lookcheck.check_look(lk)
    types = ", ".join(f"{pretty(k.get('family'))} for {k.get('role')}" for k in lk.get("type", []))
    return (f'<div class="box"><h4>{e(title)}</h4>'
            f'<div class="lookcard" style="background:{bg};color:{ink};font-family:\'{head}\',serif">'
            f'<p class="h" style="font-family:\'{head}\';{card_spacing(head, line)}">{e(line)}</p>'
            f'<p style="font-family:\'{body}\',sans-serif;max-width:40ch">{e(lk.get("idea") or lk.get("memorable") or "")}</p>'
            f'<span class="btn" style="background:{cta_colour(lk)};color:{btn};font-family:\'{body}\'">{e(lk.get("button") or "Try it")}</span></div>'
            f'{swatches(lk)}<p class="count">Typefaces: {e(types)}. '
            f'{e(stop("Drawn from: " + "; ".join(text(x) for x in lk.get("drawn_from") or [])))} {e(stop("Memorable: " + text(lk.get("memorable"))))}</p>'
            f'<p class="count">{e(" ".join(lines))}</p></div>')


def guide_sheet(d, lk, guide):
    """The one-page guide, drawn in the brand itself."""
    bg, ink, acc, sup, _ = postkit.look_parts(lk)
    head, hw, body = faces(lk)
    accent = cta_colour(lk)
    on_acc = best_on(accent, lk)
    style = (f"--gbg:{bg};--gink:{ink};--gacc:{accent};--gon:{on_acc};--ghead:'{head}';--gbody:'{body}';--ghw:{hw};"
             + spacing_vars("gn", head, hw, text(d.get("name")), 1.0))
    sw = "".join(f'<div class="gsw"><i style="background:{e(c["hex"])}"></i><b>{e(c["name"])}</b><span>{e(c["hex"])}, {e(c["role"])}</span></div>'
                 for c in lk.get("colours", []))
    types = "".join(f'<p class="gtype" style="font-family:\'{e(k["family"])}\';font-weight:{700 if i == 0 and hw == 700 else 400}">{e(pretty(k["family"]))}</p>'
                    f'<p class="gsmall">{e(stop("For " + text(k.get("role"))))} Free on Google Fonts; in Google Slides, More fonts, then search its name.</p>'
                    for i, k in enumerate(lk.get("type", [])))
    lst = lambda xs: "<ul>" + "".join(f"<li>{e(x)}</li>" for x in xs or []) + "</ul>"
    ctas = "".join(f'<span class="gbtn">{e(x)}</span>' for x in guide.get("cta") or [])
    tags = "<ol>" + "".join(f"<li>{e(x)}</li>" for x in guide.get("taglines") or []) + "</ol>"
    return (f'<div class="gsheet" style="{style}"><div class="gbar"></div><p class="gname">{e(d.get("name"))}</p>'
            f'<p class="gline">{e(guide.get("one_liner"))}</p><div class="ggrid">'
            f'<div><h5>Palette</h5><div class="gsws">{sw}</div></div><div><h5>Type</h5>{types}</div>'
            f'<div><h5>Voice: do</h5>{lst(guide.get("voice_do"))}</div><div><h5>Voice: don\'t</h5>{lst(guide.get("voice_dont"))}</div>'
            f'<div><h5>Three tagline options</h5>{tags}</div><div><h5>Call-to-action text</h5>{ctas}'
            f'<h5 class="gm">The one memorable thing</h5><p>{e(lk.get("memorable"))}</p></div></div></div>')


def sec_brand(d):
    s = d.get("brand") or {}
    if not s:
        return empty("brand"), []
    out = []
    nm = s.get("name") or {}
    if nm:
        was, now = text(nm.get("current")), text(nm.get("final") or nm.get("current"))
        how = ("kept" if nm.get("decision") == "keep" else f"changed from {e(was)}" if was and was.lower() != now.lower()
               else "new" if nm.get("decision") else "")
        out.append(f'<p>Name: <b>{e(now)}</b>' + (f" ({how})" if how else "") + "</p>")
    if s.get("feel"):
        out.append(f'<p>The feel, in your words: <b>{e(", ".join(s["feel"]))}</b>. Colours: {e(stop(s.get("colours_words") or "not said yet"))}</p>')
    looks = s.get("looks") or []
    plans = []
    if looks and not s.get("picked"):
        out.append("<h3>Two looks to pick from</h3><p>Both passed the look check: no default AI look, readable contrast, typefaces that come with Launch.</p><div class=\"grid2\">")
        for lk in looks:
            out.append(look_card(lk, f"Look {lk.get('id')}: {lk.get('name', '')}", d.get("name") or nm.get("current") or "Your name"))
        out.append("</div>")
    lk = s.get("look") or {}
    guide = s.get("guide") or {}
    if lk:
        allp, _ = plans_for(d)
        plans = [p for p in allp if p["id"] == "wordmark"]
        out.append("<h3>The brand guide</h3>" + guide_sheet(d, lk, guide))
        out.append(f'<p class="count">{e(" ".join(lookcheck.check_look(lk)[1][1:]))}</p>')
        out.append("<h4>The wordmark as an image</h4>" + images_html(plans))
    story = s.get("story") or {}
    if story:
        out.append('<h3>Your story in three lengths</h3><p class="sub">Built by interviewing you, one question at a time, on the model of Adam Weinroth\'s boilerplate prompt.</p>')
        if text(story.get("fortune_cookie")):
            out.append(f'<h4>One line (the fortune cookie): for intros, bios and the first line of an email</h4>{copyable("story-line", story["fortune_cookie"])}')
        if text(story.get("boilerplate")):
            out.append(f'<h4>Two sentences (the boilerplate): for the deck, the website and press</h4>{copyable("story-boilerplate", story["boilerplate"])}')
        grades = story.get("grades") or {}
        if grades:
            out.append("<p>You graded the first version:</p><ul>" + "".join(f"<li>{q} <b>{e(grades.get(k, ''))}</b></li>" for k, q in GRADES) + "</ul>")
            weak = dict(GRADES).get(story.get("weakest"), "")
            if text(story.get("boilerplate_rewrite")):
                kept = "the rewrite" if story.get("boilerplate") == story.get("boilerplate_rewrite") else "the first one"
                out.append(f'<p class="count">The first version: "{e(story.get("boilerplate_first"))}". '
                           f'{e(f"It got a no on {chr(34)}{weak}{chr(34)}, so Claude rewrote it: ") if weak else "The rewrite: "}"{e(story["boilerplate_rewrite"])}". You kept {kept}.</p>')
            elif text(story.get("boilerplate_first")) and story.get("boilerplate_first") != story.get("boilerplate"):
                why = f' It got a no on "{weak}", so Claude rewrote it and you kept the new one.' if weak else ""
                out.append(f'<p class="count">The first version: "{e(story["boilerplate_first"])}"{e(why)}</p>')
        parts = story.get("narrative") or []
        if parts:
            out.append("<h4>One page: for investors, partners and first hires</h4>")
            for p in parts:
                body = f'<i>Not answered yet: {e(p.get("text"))}</i>' if p.get("open") else fact(p, d)
                out.append(f'<p><b>{e(p.get("part"))}.</b> {body}</p>')
    cat = s.get("category") or {}
    if cat.get("creating") is True:
        out.append(f'<h3>Category: {e(cat.get("name"))}</h3><p>{e(cat.get("definition"))}</p><ul><li><b>Gettable:</b> {e(cat.get("gettable"))}</li>'
                   f'<li><b>Credible:</b> {e(cat.get("credible"))}</li><li><b>Spreadable:</b> {e(cat.get("spreadable"))}</li></ul>')
    elif cat.get("creating") is False:
        out.append("<p>Category: you're not creating a new category, so the guide uses the words your customers already search for.</p>")
    elif cat.get("creating") == "not decided":
        out.append("<p>Category: not decided yet. Until you decide, the guide uses the words your customers already search for.</p>")
    return "".join(out), plans


def sec_deck(d):
    s = d.get("deck") or {}
    if not s:
        return empty("deck")
    out = []
    slides = s.get("slides") or []
    if slides:
        if os.path.exists("launch-deck.html") or d["options"]["deck"] != "not started":
            out.append('<p>Open <a href="launch-deck.html">launch-deck.html</a> to present it or print it to PDF (one slide per page). '
                       '<a href="launch-deck.txt">launch-deck.txt</a> has the slide text, ready to paste into Khoa\'s Google Slides guide.</p>')
            who = " | ".join(text(s.get(k)) for k in ("presenter", "contact") if text(s.get(k)))
            out.append(f'<p class="count">Slide 1: {e(who) or "no presenter yet"}. Slide 4 shows: '
                       f'{e(text(s.get("picture"))) or "no picture yet"}. The "still to build" notes show on screen only and never print.</p>')
        out.append('<ol class="slides">')
        for x in slides:
            agreed = " (agreed)" if x.get("agreed") else " (not agreed yet)"
            if text(x.get("redo")):
                agreed = f' <span class="warn">(to redo: {e(x["redo"])})</span>'
            pts = facts(x.get("points"), d)
            gap = f'<span class="gap">Still to build: {e(x["gap"])}</span>' if text(x.get("gap")) else ""
            tag = " " + chip(SAMPLE_LABEL) if sample_headline(d, x) else ""
            work = (f'<span class="count">Worked out from the saved numbers: {e("; ".join(slide_working(x)))}</span>'
                    if slide_working(x) else "")
            out.append(f'<li><span class="hl">{e(KAWASAKI[x["n"] - 1] if 1 <= x.get("n", 0) <= 10 else "")}: {e(x.get("headline"))}</span>'
                       f'{tag}{agreed}{pts}{work}{gap}</li>')
        out.append("</ol><p class=\"count\">No exit slide: \"IPO or acquisition\" is not an exit strategy.</p>")
    inv = s.get("investors") or {}
    if inv.get("kind") in MONEY_KINDS:
        sugg = (" " + e(stop(f'Launch suggested {clause(inv.get("suggested"))}' + (": " + text(inv["suggested_why"]) if text(inv.get("suggested_why")) else "")))
                if inv.get("suggested") else "")
        out.append(f'<h3>Where the money could come from: {e(inv["kind"])}</h3><p>You picked {e(inv["kind"])}: {e(MONEY_KINDS[inv["kind"]])}.{sugg}</p>')
    if inv.get("asked") == "yes":
        out.append(money_html(inv))
    elif inv.get("asked") == "no":
        out.append("<p>Where the money could come from: you said not now. Type /launch-deck and ask for it any time.</p>")
    return "".join(out)


def round_line(f):
    """When a source can be applied to, as its own page shows it, with the date."""
    dl, r = text(f.get("deadline")), f.get("round")
    if r == "open now":
        said = "Open now" + (", rolling" if dl == "rolling" else f", closes {e(dl)}" if DATE.match(dl) else "")
    elif r == "deadline":
        said = f"Deadline {e(dl)}" + ("" if open_now(f) else ", passed" if DATE.match(dl) and dl < TODAY
                                      else ", but its words don't show a round open today")
    elif r == "closed":
        said = f"Closed; the last date seen: {e(dl) or 'none'}"
    elif r == "none found":
        said = "No open round or date found" + (f"; the last date seen: {e(dl)}" if dl and dl != "no date found" else "")
    else:
        said = "Not looked at yet"
    words = (f'<br><span class="count">&quot;{e(f.get("round_seen"))}&quot; {link(f.get("round_link"))}</span>'
             if text(f.get("round_seen")) else "")
    return f"<b>{said}</b>{words}"


def money_html(inv):
    """The money list as the search left it, whatever it found: the sources the student can apply to now (a round open
    today, or a deadline on or after today, with the date), the short note with their next step, those after a step,
    those to check when they open next (a past deadline, or none found, with the last date seen), every source opened
    and ruled out with its page's words, and the searches. An empty list still says what was looked for, why each one
    was ruled out and what to do this week."""
    firms = [f for f in inv.get("firms") or [] if isinstance(f, dict)]
    ruled = [r for r in inv.get("ruled_out") or [] if isinstance(r, dict)]
    looked = [x for x in inv.get("searched") or [] if isinstance(x, dict) and text(x.get("query"))]
    if not (firms or ruled or looked):
        return ('<p class="waiting">Not searched yet. /launch-deck carries on from here: who is applying first, then the search, '
                'starting from your school and your city.</p>')
    ap = inv.get("applicant") or {}

    def rule_items(f):
        return "".join(f'<li>{e(r.get("rule"))}: <b>{"you meet it" if r.get("meets") == "yes" else "after a step: " + e(r.get("step"))}</b> '
                       f'<span class="count">(you: {e(ap.get(r.get("against")) or "")}; {e(r.get("because"))})</span></li>'
                       for r in f.get("rules") or [] if isinstance(r, dict))

    def who_cell(x):
        """Who can apply, read against the student: every source on the page that isn't ruled out shows it."""
        items = rule_items(x)
        if not items:
            return ('<span class="warn">Who can apply wasn\'t read against you yet: read its rules on its own page before you '
                    'plan on its next round.</span>')
        return (f'{e(x.get("stage"))}' if text(x.get("stage")) else "") + seen(x, "stage") + f'<ul class="rules">{items}</ul>'

    def row(f):
        pd = text(f.get("portfolio_date"))
        when = f'<br><span class="{"warn" if is_old(pd) else "count"}">dated {e(pd)}{", old evidence" if is_old(pd) else ""}</span>' if pd else ""
        aka = f'<br><span class="count">also known as {e(f["aka"])}: &quot;{e(f.get("aka_seen"))}&quot; {link(f.get("aka_link"))}</span>' if text(f.get("aka")) else ""
        note = fresh_note(f)
        rules = rule_items(f)
        tie = f'<b>{e(f.get("tie"))}</b>: &quot;{e(f.get("tie_seen"))}&quot;<br>' if text(f.get("tie")) else ""
        return [f'{link(f.get("link"), f.get("name"))} {chip("from the checked sources")}{aka}<br>{round_line(f)}'
                + (f'<br><span class="count">{e(note)}</span>' if note else ""),
                f'{e(f.get("stage"))}{seen(f, "stage")}<ul class="rules">{rules}</ul>', f'{e(f.get("sector"))}{seen(f, "sector")}',
                f'{e(f.get("portfolio"))}{" (" + e(f["portfolio_what"]) + ")" if text(f.get("portfolio_what")) else ""}{when}{seen(f, "portfolio")}',
                tie + e(f.get("why"))]

    def tag_of(r):
        if r.get("checked") is not True:
            why = text(r.get("check_found")) or ("the check couldn't confirm it" if r.get("unconfirmed") is True
                                                 else "the page didn't open, or the check couldn't confirm why")
            return chip("not checked") + unconfirmed(r) + f'<br><span class="count">{e(clause(why))}: read who can apply yourself</span>'
        note = fresh_note(r)
        return chip("from the checked sources") + (f'<br><span class="count">{e(note)}</span>' if note else "")

    def ruled_row(r):
        against = r.get("against")
        you = (f'you: {e(ap.get(against))}' if against in APPLICANT_KEYS and text(ap.get(against))
               else ("today's date" if r.get("about") == "deadline or round" else ""))
        return [f'{link(r.get("link"), r.get("name"))} {tag_of(r)}', f'&quot;{e(r.get("seen"))}&quot;' if text(r.get("seen")) else "",
                e(r.get("why_not")) + (f'<br><span class="count">({e(r.get("about"))}; {you})</span>' if you else ""),
                e(r.get("next")) or '<span class="count">the page doesn\'t say</span>']

    def waiting_row(x):
        dl = text(x.get("deadline"))
        last = e(dl) if dl and dl != "no date found" else '<span class="count">no date found</span>'
        if not any(x is r for r in shut_ruled):    # a source whose rules the student meets, but no round is open today
            return [f'{link(x.get("link"), x.get("name"))} {chip("from the checked sources")}', who_cell(x),
                    f'&quot;{e(x.get("round_seen"))}&quot; {link(x.get("round_link"))}' if text(x.get("round_seen")) else '<span class="count">no round or date on its pages</span>',
                    last, '<span class="count">the page doesn\'t say: check its page, or ask the office that runs it</span>']
        return [f'{link(x.get("link"), x.get("name"))} {tag_of(x)}', who_cell(x),
                f'&quot;{e(x.get("seen"))}&quot;' if text(x.get("seen")) else "", last,
                e(x.get("next")) or '<span class="count">the page doesn\'t say</span>']

    def unsure_row(r):
        """A source the fresh check didn't confirm: what the check found, never the words or the reason drafted for it."""
        return [f'{link(r.get("link"), r.get("name"))} {tag_of(r)}',
                '<span class="count">The words drafted for it, and why they would rule you out, weren\'t found on its page, so '
                'neither is shown. It isn\'t ruled in or out.</span>']

    heads = ["Who, and when you can apply", "Who can apply, and you", "What it backs", "One business it backed, and when", "Why it fits this product"]
    now = [f for f in firms if can_apply_now(f)]
    shut = [f for f in firms if not open_now(f)]
    later = [f for f in firms if f not in now and f not in shut]
    unsure = [r for r in ruled if r.get("checked") is not True]     # words the check didn't find are never shown as its page's
    ruled = [r for r in ruled if r.get("checked") is True]
    shut_ruled = [r for r in ruled if r.get("about") == "deadline or round"]
    ruled = [r for r in ruled if r not in shut_ruled]
    waiting = shut + shut_ruled
    you = "; ".join(e(text(ap.get(k))) for k in ("what", "sells", "stage", "where") if text(ap.get(k)))
    school = text(ap.get("school"))
    UNSURE_NOTE = "; one the check didn't confirm shows what the check found, never words it didn't find"
    counts = [c for c, n in ((f"{len(ruled)} opened and ruled out", ruled), (f"{len(waiting)} to check when it opens next", waiting),
                             (f"{len(unsure)} opened and not confirmed", unsure)) if n]
    out = [f'<p>Organisations and their public pages only, searched on {e(inv.get("searched_on")) or "no date given"}. Each one listed to '
           f'apply to, or to check when it opens next, was read against you, rule by rule: {you}{"; " + e(school) if school and school.lower() != "none" else ""}; '
           f'a registered business: {e(ap.get("registered"))} {chip(ap.get("label"))}. Each one ruled out shows the words on its own page that rule '
           f'you out{UNSURE_NOTE if unsure else ""}. '
           f'"Apply now" means its own page shows a round open today, or a deadline on or after {e(TODAY)}, with the date. Ask for '
           'more any time. Before you write to one, read how it wants to be contacted on its own site.</p>',
           f'<h4>You can apply to these now ({len(now)})</h4>'
           + (table(heads, [row(f) for f in now]) if now else
              '<p class="waiting">None found yet that you can apply to now.'
              + (" " + ", ".join(counts) + ", below." if counts else "") + '</p>')]
    fewer = inv.get("fewer") if isinstance(inv.get("fewer"), dict) else {}
    if len(now) < MONEY_TARGET:
        if fewer.get("decision") == FEWER:
            out.append(f'<p class="waiting">{len(now)} found that you can apply to now, not {MONEY_TARGET}: {len(later)} after a step first, '
                       f'{len(waiting)} to check when it opens next, {len(ruled)} opened and ruled out'
                       f'{f", {len(unsure)} opened and not confirmed" if unsure else ""}. You chose to finish with these: '
                       f'&quot;{e(fewer.get("said"))}&quot; {chip(fewer.get("label"))}</p>')
        else:
            out.append(f'<p class="waiting">{len(now)} of {MONEY_TARGET} so far: the search is still going.</p>')
        if text(fewer.get("next")):
            out.append(f'<p class="nextstep"><b>Your next step this week:</b> {e(fewer["next"])} {chip(fewer.get("label"))}</p>')
    if later:
        out.append(f'<h4>After a step first ({len(later)})</h4><p class="count">You meet every rule but one, which a step you take '
                   'first would meet (it says which), and its round is open. Not counted in the five.</p>' + table(heads, [row(f) for f in later]))
    if waiting:
        out.append(f'<h4>Check when it opens next ({len(waiting)})</h4><p class="count">Its own page shows a deadline that has passed, '
                   'or no open round or date, so it isn\'t one to apply to now. Who can apply is read against you beside it, rule by rule, '
                   'and the last date seen: put the next round in your calendar. Not counted in the five.</p>'
                   + table(["Who", "Who can apply, and you", "What its page says", "The last date seen", "When it could open"],
                           [waiting_row(x) for x in waiting]))
    if ruled:
        out.append(f'<h4>Opened and ruled out for you today ({len(ruled)})</h4><p class="count">Each one\'s own page, the words on it that '
                   'rule you out, and when it could fit if the page says. Read them: a round reopens, and a step can change a no.</p>'
                   + table(["Who", "What its page says", "Why not, for you today", "When it could fit"], [ruled_row(r) for r in ruled]))
    if unsure:
        out.append(f'<h4>Opened, not confirmed ({len(unsure)})</h4><p class="count">The fresh check didn\'t find on its page what was '
                   'drafted about it, or the page didn\'t open. So it isn\'t ruled in or out: read who can apply on its own page.</p>'
                   + table(["Who", "Its page's words"], [unsure_row(r) for r in unsure]))
    if looked:
        def opened(x):
            op = [text(n) for n in x.get("opened") or [] if text(n)] if isinstance(x.get("opened"), list) else None
            return "" if op is None else (": opened " + ", ".join(e(n) for n in op) if op else ": none of this kind")
        out.append('<p class="count">Searched: ' + "; ".join(f'{e(x.get("for"))} (&quot;{e(x.get("query"))}&quot;){opened(x)}' for x in looked) + ".</p>")
    if firms:
        out.append('<p class="count">Under each: the words Claude saw on the page that says so, with its link, and the date that evidence shows.</p>')
    return "".join(out)


def seen(f, key):
    words, src = text(f.get(f"{key}_seen")), f.get(f"{key}_link")
    if not words and not is_link(src):
        return ""
    return f'<br><span class="count">"{e(words)}" {link(src) if is_link(src) else ""}</span>'


def sec_customer(d):
    s = d.get("customer") or {}
    if not s:
        return empty("customer")
    out = []
    iv = s.get("interviews") or {}
    if iv.get("count"):
        made_up = f" sample interviews, made up for practice {chip(SAMPLE_LABEL)}" if samples(d) else " interviews"
        out.append(f'<p>From {iv["count"]}{made_up} ({e("; ".join(iv.get("roles") or []))}) and pages Claude opened.</p>')
    area = d.get("area") or {}
    if text(area.get("text")):
        out.append(f'<p><b>Where the first customers are:</b> {e(area["text"])} {chip(area.get("label"))}</p>')
    if isinstance(s.get("moment"), dict) and text(s["moment"].get("text")):
        out.append(f'<p><b>The moment they need it:</b> {fact(s["moment"], d)}</p>')
    out.append('<div class="grid2">')
    for key, title in (("who", "Who they are"), ("gathers", "Where they gather"), ("reads", "What they read and follow"), ("money", "What they spend or earn")):
        if s.get(key):
            out.append(f'<div class="box"><h4>{title}</h4>{facts(s[key], d)}</div>')
    out.append("</div>")
    if any(isinstance(s.get(k), dict) for k in ("uses", "buys", "pays")):
        find = lambda k: (f'<br><span class="count">To find out this week: {e(s[k]["to_find_out"])}</span>' if text(s[k].get("to_find_out")) else "")
        out.append('<h3>Who uses, who buys, who pays</h3><div class="bm">' + "".join(
            f'<div><b>{t}</b>{fact(s.get(k), d)}{find(k)}</div>' for k, t in (("uses", "Who uses it"), ("buys", "Who buys it"), ("pays", "Who pays")) if isinstance(s.get(k), dict))
            + "<div><b>One person or three?</b>" + e(s.get("same_person_note") or "") + "</div></div>")
    objs = [o for o in s.get("objections") or [] if isinstance(o, dict)]
    if objs:
        looked = [x for x in s.get("objections_searched") or [] if isinstance(x, dict) and text(x.get("query"))]
        out.append("<h3>What would stop them buying</h3>" + table(["Objection", "It points to"], [[fact(o, d), e(o.get("pillar"))] for o in objs])
                   + (f'<p class="count">Looked for first where these customers complain: '
                      + "; ".join(f'{e(x.get("where"))} (&quot;{e(x.get("query"))}&quot;)' for x in looked) + ".</p>" if looked else ""))
    lst = s.get("list") or {}
    if lst.get("asked") == "yes" and (lst.get("places") or lst.get("searched") or lst.get("fewer")):    # an empty list still shows what was searched and what is short
        out.append(places_html(d, [p for p in lst.get("places") or [] if isinstance(p, dict)]))
    elif lst.get("asked") == "no":
        out.append("<p>Customer list: you said not now. Type /launch-customer and ask for it any time.</p>")
    return "".join(out)


def place_row(p):
    tag = chip("from the checked sources") if p.get("checked") is True else chip("not checked") + unconfirmed(p)
    nat = ' <span class="chip l-nc">national body</span>' if p.get("scope") == "national" else ""
    held = p.get("checked") is True        # words the check didn't confirm are never shown as the page's
    act = e(p.get("active")) + (f'<br><span class="count">&quot;{e(p["active_seen"])}&quot;'
                                + (f' {link(p["active_link"])}' if is_link(p.get("active_link")) else "") + '</span>' if held and text(p.get("active_seen")) else "")
    reach = ((f'{e(REACH.get(p.get("reach"), ""))}<br><span class="count">&quot;{e(p.get("reach_seen"))}&quot;</span>' if held
              else '<span class="count">not confirmed on its page</span>') if p.get("reach") in REACH
             else '<span class="count">no way to reach it shown</span>')
    note = fresh_note(p)
    why = e(p.get("why")) + (f'<br><span class="count">On the page: &quot;{e(p["seen"])}&quot;</span>' if held and text(p.get("seen")) else "") \
        + (f'<br><span class="count">{e(note)}</span>' if note else "")
    where = e(p.get("where")) + (f' <span class="count">({e(p.get("scope"))})</span>' if p.get("scope") in PLACE_SCOPES else "")
    return [f'{link(p.get("link"), p.get("name"))} {tag}{nat}<br><span class="count">{e(p.get("type"))}</span>', e(p.get("fit")), where, act, reach, why]


def places_html(d, ps):
    """The customer list, in its fixed order: the places the founder can reach this week first (in the area, then
    online), then the other opened places, then national bodies, marked, then the pages that didn't open."""
    area = d.get("area") or {}
    lead = sorted([p for p in ps if leads(p)], key=lambda p: (p.get("scope") != "local", p.get("fit") != PLACE_FIT[0]))
    undated = sorted([p for p in ps if reachable_undated(p)], key=lambda p: (p.get("scope") != "local", p.get("fit") != PLACE_FIT[0]))
    rest = [p for p in ps if p.get("checked") is True and p not in lead and p not in undated and p.get("scope") != "national"]
    national = [p for p in ps if p.get("checked") is True and p.get("scope") == "national"]
    shut = [p for p in ps if p.get("checked") is not True]
    heads = ["Place", "Reaches", "Where", "Last sign of life", "How to reach it this week", "Why"]
    where = f" in or near {e(clause(area['text']))}" if area.get("kind") == "place" else ""
    out = [f'<h3>Where to find them</h3><p>Communities, organisations, events, publications and companies with public pages. '
           f'No individual\'s contact details. Read each place\'s rules before you post, and say you\'re a student founder.</p>',
           f'<h4>Reach these this week ({len(lead)})</h4><p class="count">Opened, {("" if not where else "local" + where + " or ") + "online"}, '
           f'active in the last {LEAD_DAYS} days, with a way to post, go or get in touch now.</p>' + table(heads, [place_row(p) for p in lead])]
    if undated:
        out.append(f'<h4>Reachable this week too, no recent date found ({len(undated)})</h4><p class="count">Opened, with a way in now, '
                   'but none of their pages shows a date in the last ' + str(LEAD_DAYS) + ' days: when you write, ask whether they are active.</p>'
                   + table(heads, [place_row(p) for p in undated]))
    if rest:
        out.append(f'<h4>Also opened ({len(rest)})</h4><p class="count">Quieter, further away, or no way in this week.</p>' + table(heads, [place_row(p) for p in rest]))
    if national:
        out.append(f'<h4>National bodies, after those ({len(national)})</h4>' + table(heads, [place_row(p) for p in national]))
    if shut:
        out.append(f'<h4>Pages that didn\'t open ({len(shut)})</h4><p class="count">Listed, marked, and not counted.</p>' + table(heads, [place_row(p) for p in shut]))
    lst = g(d, "customer", "list", default={}) or {}
    short = list_short(d, ps, lst.get("kind", "people") if lst.get("kind", "people") in LIST_SEARCHES else "people")
    looked = "; ".join(f'{e(x.get("for"))} (&quot;{e(x.get("query"))}&quot;)' for x in lst.get("searched") or [] if isinstance(x, dict))
    if looked:
        out.append(f'<p class="count">Searched: {looked}.</p>')
    if short and isinstance(lst.get("fewer"), dict) and lst["fewer"].get("decision") == FEWER:
        out.append(f'<p class="waiting">Short of what a founder needs this week: {e("; ".join(short))}. You chose to finish with these: '
                   f'&quot;{e(lst["fewer"].get("said"))}&quot; {chip(lst["fewer"].get("label"))}</p>')
    return "".join(out)


def money(v, cur):
    sym = {"USD": "$", "EUR": "€", "GBP": "£"}.get(cur, "")
    v = int(v) if float(v).is_integer() else v
    return f"{sym}{v}" if sym else f"{v} {cur}"


def fact_or_text(x, d=None):
    """A labelled fact, or plain text from a launch.json written before these fields were labelled."""
    return fact(x, d) if isinstance(x, dict) else e(x)


def bm_pricing(s):
    """The business model's pricing box, always written from the range, the model and the student's own pick."""
    rng, model = s.get("range") or {}, s.get("model") or {}
    if not (isinstance(rng.get("low"), (int, float)) and isinstance(rng.get("high"), (int, float))):
        return "Not set yet."
    cur = rng.get("currency", "USD")
    how = "an estimate to test" if rng.get("label") == "AI's guess, to test" else text(rng.get("label")) or "an estimate to test"
    name = text(model.get("name"))
    out = f"{name[:1].upper() + name[1:] + ': ' if name else ''}{money(rng['low'], cur)} to {money(rng['high'], cur)} {text(rng.get('unit'))}, {how}."
    if text(rng.get("student_pick")):
        out += " " + stop(f"Your pick to test first: {pick_text(rng['student_pick'])}")
    return out


def price_from(c):
    """Where a price was read, after the page's site: the date seen, and for a page that isn't the competitor's own, its own date."""
    if c.get("checked") is not True:
        return "page not opened"
    out = f", seen {text(c['price_date'])}" if text(c.get("price_date")) else ""
    if third_party(c):
        pd = text(c.get("price_page_date"))
        out += f"; not {text(c.get('name'))}'s own page, and " + (f"that page is dated {pd}" if split_date(pd) else "that page shows no date")
    return out


def sec_pricing(d):
    s = d.get("pricing") or {}
    if not s:
        return empty("pricing")
    out = ['<p class="count">This gives a range and a model, plus the risks and what to test first. It can\'t give one confident '
           'price: that takes real customers paying, or saying no.</p>']
    rng = s.get("range") or {}
    if isinstance(rng.get("low"), (int, float)) and isinstance(rng.get("high"), (int, float)):
        out.append(f'<p class="big">{money(rng["low"], rng.get("currency", "USD"))} to {money(rng["high"], rng.get("currency", "USD"))} {e(rng.get("unit"))}</p>'
                   f'<p>{chip(rng.get("label"))} {e(rng.get("why"))}' + (f' Your pick to try first: <b>{e(clause(pick_text(rng["student_pick"])))}</b>.' if text(rng.get("student_pick")) else "") + "</p>")
    if isinstance(s.get("student_guess"), dict) and text(s["student_guess"].get("text")):
        out.append(f'<p><b>What you said they would pay:</b> {fact(s["student_guess"], d)}</p>')
    if isinstance(s.get("model"), dict):
        out.append(f'<p><b>Model:</b> {e(stop(s["model"].get("name")))} {e(s["model"].get("why"))}</p>')
    if isinstance(s.get("job"), dict):
        out.append(f"<p><b>The job:</b> {fact(s['job'], d)}</p>")
    bm = s.get("business_model") or {}
    if bm:
        out.append(f'<h3>The business model on one slide</h3><p><b>{e(bm.get("headline"))}</b></p><div class="bm">' + "".join(
            f'<div><b>{e(t)}</b>{fact_or_text(bm.get(k), d) if k != "pricing" else e(bm_pricing(s)) + " " + chip(g(s, "range", "label"))}</div>'
            for k, t in bm_boxes(s)) + "</div>")
    comps = [c for c in s.get("competitors") or [] if isinstance(c, dict)]
    if comps:
        dn = s.get("doing_nothing") or {}
        rows = []
        for c in sorted(comps, key=lambda c: c.get("checked") is not True):
            note = fact(c["price_note"], d) if isinstance(c.get("price_note"), dict) and text(c["price_note"].get("text")) else ""
            fresh = fresh_note(c)
            rows.append([f'{link(c.get("link"), c.get("name"))}', e(c.get("kind")),
                         f'{e(c.get("price") or "not checked")} {chip("from the checked sources" if c.get("checked") is True else "not checked")}{unconfirmed(c)}'
                         + (f'<br><span class="count">{note}</span>' if note else ""),
                         (link(c.get("price_source"), host(c["price_source"])) if is_link(c.get("price_source")) and c.get("checked") is True else "")
                         + e(price_from(c)) + (f'<br><span class="count">&quot;{e(c["price_seen"])}&quot;</span>' if c.get("checked") is True and text(c.get("price_seen")) else "")
                         + (f'<br><span class="count">{e(fresh)}</span>' if fresh else "")])
        if dn:
            rows.append(["<b>Doing nothing</b>", "the status quo", f'{e(dn.get("cost"))} {chip(dn.get("label"))}', e(dn.get("what")) + source_html(dn, d)])
        out.append("<h3>Competitors</h3>" + table(["Who", "Kind", "Price", "Price from"], rows)
                   + "<p class=\"count\">Adam Weinroth: your biggest competitor may be inertia."
                   + (" " + e(stop("Searched: " + "; ".join(text(q) for q in s.get("searched") or []))) if s.get("searched") else "") + "</p>")
    alts = [a for a in s.get("alternatives") or [] if isinstance(a, dict)]
    if alts:
        out.append("<h3>What they could do instead</h3>" + table(["Alternative", "Kind", "What it costs them", "Next to yours"],
                   [[f'{e(a.get("name"))} {chip(a.get("label"))}{source_html(a, d)}', e(a.get("kind")), e(a.get("cost")), e(a.get("quality"))] for a in alts]))
    val = s.get("value") or {}
    if val:
        work = val.get("working") if isinstance(val.get("working"), dict) else {}
        basis = " " + e(BASIS_LINE.get(val.get("basis"), "")) if val.get("basis") in BASIS_LINE else ""
        now = f'<p><b>What they already pay for this today:</b> {fact(val["spend_now"], d)}</p>' if isinstance(val.get("spend_now"), dict) and text(val["spend_now"].get("text")) else ""
        out.append(f'<h3>Value against the next best option</h3><p>{e(value_line(val))} {chip(val.get("label"))}{basis}</p>'
                   + now + ("<p class=\"count\">Worked out: " + e("; ".join(f"{k}, {text(work.get(k))}" for k in ("low", "base", "high") if text(work.get(k)))) + "</p>" if work else "")
                   + ("<ul>" + "".join(f"<li>{fact(a, d) if isinstance(a, dict) else e(a)}</li>" for a in val.get("assumptions") or []) + "</ul>"))
    if s.get("compressors") or s.get("lifters"):
        pull = lambda xs: "".join(f"<li>{fact_or_text(dict(x, text=x.get('factor')), d)} <b>({e(x.get('impact'))})</b></li>" for x in xs or [] if isinstance(x, dict))
        out.append(f'<div class="grid2"><div class="box"><h4>What pulls the price down</h4><ul>{pull(s.get("compressors"))}'
                   f'</ul></div><div class="box"><h4>What holds it up</h4><ul>{pull(s.get("lifters"))}</ul></div></div>')
    if s.get("segments"):
        out.append("<h3>Who pays what</h3>" + table(["Group", "Likely to pay", "How they buy"],
                   [[f"{e(x.get('name'))} {chip(x.get('label'))}{source_html(x, d)}", e(x.get('wtp')), e(x.get('buying'))] for x in s["segments"] if isinstance(x, dict)]))
    if s.get("tests"):
        out.append("<h3>Stress tests</h3><ul>" + "".join(f"<li><b>{e(x.get('test'))}:</b> {e(x.get('result'))} {chip(x.get('label'))}{source_html(x, d)}</li>"
                                                       for x in s["tests"] if isinstance(x, dict)) + "</ul>")
    if s.get("risks"):
        out.append("<h3>Top risks</h3><ol>" + "".join(f"<li>{e(x)}</li>" for x in s["risks"]) + "</ol>")
    if s.get("validate_first"):
        out.append("<h3>Test these first</h3><ol>" + "".join(f"<li>{e(x)}</li>" for x in s["validate_first"]) + "</ol>")
    return "".join(out)


def build_page(d):
    name = text(d.get("name")) or text(g(d, "read", "idea")) or "Your product"
    pub_html, plans = sec_public(d)
    brand_html, brand_plans = sec_brand(d)
    plans = plans + brand_plans
    look, branded = look_in_use(d)
    fams = ["InstrumentSans", "InstrumentSerif"] + [k["family"] for k in look.get("type", [])]
    b = d.get("brand") or {}
    if b.get("looks") and not b.get("picked"):
        fams += [k["family"] for lk in b["looks"] for k in lk.get("type", [])]
    menu = "".join(f'<a href="#{k}"><span class="n">{i}. {NAMES[k][0]}</span><code>{NAMES[k][1]}</code><br>'
                   f'<span class="state {d["options"][k].replace(" ", "-")}">{d["options"][k]}</span></a>' for i, k in enumerate(MENU, 1))
    line = text(g(d, "brand", "guide", "one_liner")) or text(g(d, "read", "idea")) or text(g(d, "questions", 0, "a"))
    waiting = f'<p class="waiting"><b>Open decision:</b> {e(d["waiting_on_student"])}</p>' if text(d.get("waiting_on_student")) else ""
    if samples(d):
        waiting += (f'<p class="samplenote"><b>Sample interviews.</b> {len(samples(d))} of your {g(d, "read", "interviews")} interviews are '
                    f'made up for practice ({e(sample_why(d))}). Every fact from them is labelled {chip(SAMPLE_LABEL)}, and your posts, '
                    'images and slides never present them as real. Real interviews would change these facts.</p>')
    made = {"public": pub_html, "brand": brand_html, "deck": sec_deck(d), "customer": sec_customer(d), "pricing": sec_pricing(d)}
    sections = [(k, made[k]) for k in MENU]
    credits = {"brand": "Story questions, the four-question grade and the category test from Adam Weinroth's Marketing Fundamentals and Category Creation talks.",
               "deck": "The ten slides from Guy Kawasaki, The Art of the Start 2.0, via Khoa Ma's guide.",
               "customer": "Who uses, who buys, who pays, and what would stop them buying, from Adam Weinroth's Marketing Fundamentals and Category Creation talks.",
               "pricing": "The pricing flow is adapted from the ai-pricing-strategy skill by Nayan Kanaparthi, for any product. The one-slide business model and the inertia warning are from Adam Weinroth's Marketing Fundamentals and Category Creation talks.",
               "public": "Netlify Drop and GitHub Pages host a web page for free. Sizes checked on 2026-11-20."}
    redo = lambda k: f'<p class="waiting"><b>To redo:</b> {e(d[k]["redo"])}</p>' if text((d.get(k) or {}).get("redo")) else ""
    body = "".join(f'<section class="opt" id="{k}"><h2>{NAMES[k][0]}</h2><p class="sub">{e(NAMES[k][2])} <span class="state {d["options"][k].replace(" ", "-")}">{d["options"][k]}</span></p>'
                   f'{redo(k)}{h}<p class="count">{e(credits[k])}</p></section>' for k, h in sections)
    plans_json = json.dumps(plans, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(name)}: Launch</title>
<style>{font_css(fams)}
:root{{{spacing_vars("ser", "InstrumentSerif", 400, name + line + "".join(v[0] for v in NAMES.values()), 1.05)}}}
{CSS}</style></head>
<body>
<header class="top"><div class="wrap"><p class="kicker">Launch, Session 3 of AI Build Lab for Founders</p><h1>{e(name)}</h1>
<p class="line">{e(line)}</p><p class="meta">Updated {e(d.get("updated"))}. Pick any option, in any order, as often as you like: type /launch for the menu.</p></div></header>
<main class="wrap"><nav class="menu" aria-label="The five options">{menu}</nav>{waiting}
{sec_read(d)}
{body}
</main>
<footer class="wrap"><p>{CREDIT}. Launch {VERSION}, Session 3 of AI Build Lab for Founders, part of Leverage by BCE. Only you can publish, post, sign up or pay: this page never does.</p></footer>
<script type="application/json" id="draw-plans">{plans_json}</script>
<script>{JS}</script>
</body></html>
"""


# ---------------- the deck ----------------

DECK_CSS = """
*{box-sizing:border-box}body{margin:0;background:var(--ink);font-family:var(--body),sans-serif;color:var(--text)}
.slide{--k:1;position:relative;width:min(1280px,calc(100vw - 32px));aspect-ratio:16/9;margin:16px auto;background:var(--bg);color:var(--text);
container-type:inline-size;overflow:hidden;padding:5.5cqw 6.5cqw 4.5cqw;display:flex;flex-direction:column}
.slide .kick{font-family:var(--body),sans-serif;font-size:calc(1.35cqw*var(--k));font-weight:700;color:var(--accent);margin:0 0 calc(1.6cqw*var(--k))}
.slide h2{font-family:var(--head),serif;font-weight:var(--headw);font-size:calc(4.6cqw*var(--k));line-height:var(--h2lh);padding:var(--h2pt) 0 var(--h2pb);margin:0;max-width:86%}
.list{margin:calc(3cqw*var(--k)) 0 0;padding-left:2.4cqw;font-size:calc(2.1cqw*var(--k));line-height:1.38;max-width:86%}.list li{margin:0 0 calc(1.1cqw*var(--k))}
.cards{display:grid;gap:3.2cqw;margin-top:calc(4.4cqw*var(--k))}.cards.c1{grid-template-columns:1fr;max-width:62%}.cards.c2{grid-template-columns:1fr 1fr;max-width:86%}.cards.c3{grid-template-columns:1fr 1fr 1fr}
.card{border-top:0.45cqw solid var(--accent);padding-top:calc(1.7cqw*var(--k));font-size:calc(2.15cqw*var(--k));line-height:1.36}
.two{display:grid;grid-template-columns:1fr 1.35fr;gap:4cqw;margin-top:calc(3cqw*var(--k));align-items:start}.two .list{margin:0;font-size:calc(1.75cqw*var(--k));max-width:none}
.bm6{display:grid;grid-template-columns:1fr 1fr;border-top:0.3cqw solid var(--text)}
.bm6 div{padding:calc(1.1cqw*var(--k)) 1.2cqw calc(1.1cqw*var(--k)) 0;font-size:calc(1.45cqw*var(--k));line-height:1.3;border-bottom:0.12cqw solid var(--text)}.bm6 div:nth-child(even){padding-left:1.4cqw}
.bm6 b{display:block;font-size:calc(1.15cqw*var(--k));margin-bottom:0.3cqw}
.ctab{width:100%;border-collapse:collapse;font-size:calc(1.5cqw*var(--k));line-height:1.25}.ctab th{text-align:left;font-size:calc(1.15cqw*var(--k));padding:0 0.8cqw calc(0.6cqw*var(--k)) 0;border-bottom:0.3cqw solid var(--text)}
.ctab td{padding:calc(0.75cqw*var(--k)) 0.8cqw calc(0.75cqw*var(--k)) 0;border-bottom:0.12cqw solid var(--text)}.ctab td.from{font-size:calc(1.15cqw*var(--k))}
.tnote{font-size:calc(1.15cqw*var(--k));margin:calc(0.8cqw*var(--k)) 0 0}
.tag{font-size:calc(1.15cqw*var(--k));font-weight:700;border:0.12cqw solid currentColor;border-radius:0.5cqw;padding:0 0.6cqw;margin-left:0.6cqw;vertical-align:0.25cqw;color:var(--accent);white-space:nowrap}
.htag{margin:calc(0.8cqw*var(--k)) 0 0}.htag .tag{margin-left:0}
.basis{font-size:calc(1.1cqw*var(--k));font-style:italic;margin-left:0.6cqw}
.gap{margin-top:auto;border-left:0.5cqw solid var(--accent);padding:calc(0.8cqw*var(--k)) 1.4cqw;font-size:calc(1.7cqw*var(--k));background:var(--support);color:var(--suptext)}
.foot{position:absolute;left:6.5cqw;right:6.5cqw;bottom:1.8cqw;display:flex;justify-content:space-between;gap:2cqw;font-size:1.1cqw;color:var(--text);opacity:1}
.foot .src a{color:var(--text)}
.draftnote{position:absolute;top:1.6cqw;right:6.5cqw;margin:0;font-size:1.2cqw;font-weight:700;color:var(--suptext);background:var(--support);padding:0.3cqw 0.9cqw;border-radius:0.5cqw}
.title{justify-content:center}.title .name{font-family:var(--head),serif;font-weight:var(--headw);font-size:calc(8.4cqw*var(--k));line-height:var(--nmlh);padding:var(--nmpt) 0 var(--nmpb);margin:0 0 2cqw;max-width:70%}
.title .one{font-size:calc(2.6cqw*var(--k));line-height:1.3;max-width:62%;margin:0 0 3.4cqw}.title .who{font-size:calc(1.7cqw*var(--k));margin:0;max-width:60%}
.title .pts{list-style:none;padding:0;margin:calc(-1.6cqw*var(--k)) 0 calc(2.6cqw*var(--k));max-width:62%;font-size:calc(1.6cqw*var(--k));line-height:1.35}
.title .pts li{margin:0 0 calc(0.7cqw*var(--k))}.title .gap{margin-top:calc(2.4cqw*var(--k))}
.title .bar{width:10cqw;height:0.8cqw;background:var(--accent);margin:0 0 3cqw}
.qrbox{position:absolute;right:6.5cqw;bottom:6cqw;width:15cqw;text-align:center;font-size:1.15cqw}.qrbox svg{width:15cqw;height:15cqw;display:block}
.slide.warn{outline:0.4cqw solid var(--accent)}
.shot{margin:0}.shot img{display:block;max-width:100%;max-height:calc(27cqw*var(--k));width:auto;border:0.15cqw solid var(--text);border-radius:0.6cqw}
.shot figcaption{display:flex;gap:1.2cqw;align-items:center;margin-top:calc(1cqw*var(--k));font-size:calc(1.15cqw*var(--k))}.shot figcaption svg{width:8cqw;height:8cqw;flex:none}
.tools{max-width:1280px;margin:16px auto 0;padding:10px 16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;background:var(--bg);color:var(--text);border-radius:8px;font-size:15px}
.tools button{font:inherit;font-weight:700;border:2px solid var(--accent);background:var(--bg);color:var(--text);border-radius:6px;padding:4px 12px;cursor:pointer}
body.present .gap{display:none}
@page{size:13.333in 7.5in;margin:0}
@media print{body{background:var(--bg)}.tools,.gap{display:none}.slide{width:13.333in;height:7.5in;margin:0;break-after:page;page-break-after:always}}
"""

# Every size on a slide is a share of its width times --k, so one fit holds at any width and in print. A slide whose
# words don't fit shrinks them step by step, down to 0.6 of the size; one that still doesn't fit is outlined (the tests fail on it).
FIT_JS = ("function fitSlides(){document.querySelectorAll('.slide').forEach(function(s){var k=1;s.style.setProperty('--k',k);"
          "while(s.scrollHeight>s.clientHeight+2&&k>0.6){k=Math.round((k-0.04)*100)/100;s.style.setProperty('--k',k);}"
          "var over=s.scrollHeight>s.clientHeight+2;s.classList.toggle('warn',over);if(over){s.setAttribute('data-overflow','1');}"
          "else{s.removeAttribute('data-overflow');}s.setAttribute('data-fit',String(k));});}"
          "fitSlides();(document.fonts&&document.fonts.ready?document.fonts.ready:Promise.resolve()).then(fitSlides);"
          "window.addEventListener('resize',fitSlides);window.addEventListener('beforeprint',fitSlides);"
          "var nb=document.getElementById('notes');if(nb){nb.addEventListener('click',function(){var on=document.body.classList.toggle('present');"
          "nb.textContent=on?'Show them again':'Hide them to rehearse';fitSlides();});}")
def deck_tag(label):
    """A label on a slide, word for word as in launch.json: a label never changes on the way into the deck."""
    return f'<span class="tag">{e(label)}</span>' if label in LABELS else ""


def pricing_done(d):
    return d["options"].get("pricing") == "done"


def deck_html(d):
    look, branded = look_in_use(d)
    bg, ink, acc, sup, _ = postkit.look_parts(look)
    accent = cta_colour(look)
    support = sup[0] if sup else bg
    suptext = best_on(support, look)
    head, hw, body = faces(look)
    name = text(d.get("name")) or "Your product"
    deck = d.get("deck") or {}
    app = g(d, "public", "app", default={}) or {}
    live = text(app.get("address")) if app.get("loads") is True else ""
    slides = []
    for x in deck.get("slides") or []:
        n = x.get("n", 0)
        foot_src, items = [], []
        for p in x.get("points") or []:
            if not isinstance(p, dict):
                continue
            sup_n, based = "", ""
            if p.get("label") == GUESS:           # a guess is never footnoted: what it started from reads "based on"
                b = basis_of(d, p)
                based = f'<span class="basis">based on: {e(basis_name(b))}</span>' if b else ""
                src = None
            else:
                src = p if is_link(p.get("link")) else carried_source(d, p)
            if src:
                dated = [pg.get("date") for pg in g(src, "fresh", "pages", default=[]) or [] if isinstance(pg, dict) and is_old(pg.get("date"))]
                foot_src.append(f'<a href="{e(src["link"])}">{e(text(src.get("source")) or host(src["link"]))}</a>'
                                + (f" (page dated {e(dated[0])})" if dated else ""))
                sup_n = f"<sup>{len(foot_src)}</sup>"
            items.append(f"{e(p.get('text'))}{sup_n}{deck_tag(p.get('label'))}{based}")
        draft = "" if x.get("agreed") else f'<p class="draftnote">Draft, not agreed yet{": " + e(x["redo"]) if text(x.get("redo")) else ""}</p>'
        gap = f'<div class="gap">Still to build: {e(x["gap"])}</div>' if text(x.get("gap")) else ""
        src = ("Sources: " + "; ".join(f"{i + 1} {s}" for i, s in enumerate(foot_src))) if foot_src else ""
        if n != 1 and slide_has_sample(d, x):
            src = "From sample interviews, made up for practice: not real people." + (" " + src if src else "")
        foot = f'<div class="foot"><span class="src">{src}</span><span>{n}</span></div>'
        if n == 1:
            qr = (f'<div class="qrbox">{postkit.qr_svg(live, 200, ink, bg)}Try it: {e(host(live))}</div>') if live else ""
            who = " | ".join(e(v) for v in (text(deck.get("presenter")), text(deck.get("contact"))) if v)
            one = f'<p class="one">{e(x.get("headline"))}</p>' if beyond_name(d, text(x.get("headline"))) else ""
            pts = f'<ul class="pts">{"".join(f"<li>{it}</li>" for it in items)}</ul>' if items else ""
            tfoot = f'<div class="foot"><span class="src">{src}</span><span></span></div>' if src else ""
            slides.append(f'<section class="slide title">{draft}<div class="bar"></div><p class="name">{e(name)}</p>{one}{pts}'
                          f'<p class="who">{who}</p>{qr}{gap}{tfoot}</section>')
            continue
        visual = deck_visual(d, n)
        qr = (f'<div class="qrbox">{postkit.qr_svg(live, 200, ink, bg)}See it working: {e(host(live))}</div>') if (live and n == 4 and not visual) else ""
        listing = "<ul class=\"list\">" + "".join(f"<li>{it}</li>" for it in items) + "</ul>" if items else ""
        works = slide_working(x)
        worknote = f'<p class="tnote">Worked out from the saved numbers: {e("; ".join(works))}</p>' if works else ""
        htag = f'<p class="htag">{deck_tag(SAMPLE_LABEL)}</p>' if sample_headline(d, x) else ""
        if visual:
            main = f'<div class="two">{listing or "<div></div>"}{visual}</div>'
        elif 1 <= len(items) <= 3 and not qr:
            main = f'<div class="cards c{len(items)}">' + "".join(f'<div class="card">{it}</div>' for it in items) + "</div>"
        else:
            main = listing
        slides.append(f'<section class="slide">{draft}<p class="kick">{e(KAWASAKI[n - 1] if 1 <= n <= 10 else "")}</p><h2>{e(x.get("headline"))}</h2>'
                      f'{htag}{main}{worknote}{gap}{qr}{foot}</section>')
    gaps = any(text(x.get("gap")) for x in deck.get("slides") or [] if isinstance(x, dict))
    tools = ('<div class="tools"><span>On screen, slides show what is still to build. Those notes never print.</span>'
             '<button id="notes" type="button">Hide them to rehearse</button></div>') if gaps else ""
    heads = "".join(text(x.get("headline")) for x in deck.get("slides") or [] if isinstance(x, dict))
    vars_css = (f":root{{--bg:{bg};--text:{ink};--ink:{ink};--accent:{accent};--support:{support};--suptext:{suptext};"
                f"--head:\"{head}\";--headw:{hw};--body:\"{body}\";{spacing_vars('h2', head, hw, heads, 1.06)};"
                f"{spacing_vars('nm', head, hw, name, 1.0)}}}")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(name)}: pitch deck</title>
<style>{font_css([head, body])}
{vars_css}
{DECK_CSS}</style></head>
<body>
{tools}
{"".join(slides)}
<script>{FIT_JS}</script>
</body></html>
"""


BM_BOXES = (("who_uses", "Who uses it"), ("how_sold", "How it's sold"), ("who_buys", "Who buys it"), ("pricing", "Pricing"),
            ("who_pays", "Who pays"), ("fits", "Fits how they buy"))
BM_WHO = {"who_uses": "uses it", "who_buys": "buys it", "who_pays": "pays"}


def bm_boxes(pr):
    """The business model's boxes in order, as (key, title). Who uses, who buys and who pays share one box when they
    say the same thing with the same label (one person who uses it, buys it and pays, said once), so a true answer is
    never drawn two or three times, and the deck's "no sentence twice" rule never makes anyone reword it."""
    bm = pr.get("business_model") or {}

    def said(k):
        v = bm.get(k)
        t, lab = (text(v.get("text")), v.get("label", "")) if isinstance(v, dict) else (text(v), "")
        return (" ".join(tokens(t)), lab) if tokens(t) else None

    out, done = [], set()
    for k, t in BM_BOXES:
        if k in done:
            continue
        ks = [w for w in BM_WHO if w not in done and said(k) is not None and said(w) == said(k)] if k in BM_WHO else []
        ks = ks or [k]
        done |= set(ks)
        verbs = [BM_WHO[w] for w in ks if w in BM_WHO]
        out.append((k, t if len(ks) == 1 else "Who " + ", ".join(verbs[:-1]) + " and " + verbs[-1]))
    return out


def bm_cells(pr):
    """The business model's boxes as (title, text, label): from pricing.business_model, the price from the range; who
    uses, buys and pays in one box when they say the same thing (bm_boxes)."""
    bm = pr.get("business_model") or {}
    out = []
    for k, t in bm_boxes(pr):
        if k == "pricing":
            out.append((t, bm_pricing(pr), g(pr, "range", "label")))
        else:
            v = bm.get(k)
            out.append((t, text(v.get("text")) if isinstance(v, dict) else text(v), v.get("label", "") if isinstance(v, dict) else ""))
    return out


DECK_ROWS = 5   # competitors on slide 7, plus doing nothing; the full list is in launch.html and launch-deck.txt


def picture_uri(path):
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(os.path.splitext(path)[1].lower())
    if not (mime and os.path.isfile(path)):
        return ""
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode("ascii")


def deck_visual(d, n):
    """Slide 4 shows the product working (the picture the student picked), slide 5 the business model on one slide and
    slide 7 the competitors, once pricing is done."""
    pr = d.get("pricing") or {}
    if n == 4:
        uri = picture_uri(text(g(d, "deck", "picture")))
        if not uri:
            return ""
        app = g(d, "public", "app", default={}) or {}
        live = text(app.get("address")) if app.get("loads") is True else ""
        look, _ = look_in_use(d)
        bg, ink = postkit.look_parts(look)[:2]
        cap = f'<figcaption>{postkit.qr_svg(live, 200, ink, bg)}<span>See it working: {e(host(live))}</span></figcaption>' if live else ""
        return f'<figure class="shot"><img src="{uri}" alt="{e(text(d.get("name")) or "The product")}, working">{cap}</figure>'
    if not pricing_done(d):
        return ""
    if n == 5 and pr.get("business_model"):
        cells = "".join(f'<div><b>{e(t)}</b>{e(v)}{deck_tag(lab)}</div>' for t, v, lab in bm_cells(pr))
        return f'<div class="bm6">{cells}</div>'
    opened = [c for c in pr.get("competitors") or [] if isinstance(c, dict) and c.get("checked") is True]
    if n == 7 and opened:
        comps = opened[:DECK_ROWS]
        rows = "".join(f"<tr><td>{e(c.get('name'))}</td><td>{e(c.get('price'))}{deck_tag('from the checked sources')}</td>"
                       f"<td class=from>{e(host(c.get('price_source')) + price_from(c))}</td></tr>" for c in comps)
        dn = pr.get("doing_nothing") or {}
        if dn:
            frm = e(host(dn['link'])) if is_link(dn.get('link')) else ''
            if dn.get("label") == GUESS:      # a guess's page is where it started, never its source
                frm = f"based on: {frm}" if frm else ""
            rows += (f"<tr><td><b>Doing nothing</b></td><td>{e(dn.get('cost'))}{deck_tag(dn.get('label'))}</td>"
                     f"<td class=from>{frm}</td></tr>")
        more = len(opened) - len(comps)
        note = (f'<p class="tnote">Each price as the page in the last column stated it, on the date it was seen'
                f'{f"; {more} more in the full list" if more > 0 else ""}.</p>')
        return f'<div><table class="ctab"><tr><th>Who else they could pick</th><th>Price</th><th>Price from</th></tr>{rows}</table>{note}</div>'
    return ""


def deck_text(d):
    deck = d.get("deck") or {}
    pr = d.get("pricing") or {}
    lines = [f"{text(d.get('name')) or 'Your product'}: pitch deck text, {TODAY}",
             "Ten slides, after Guy Kawasaki, The Art of the Start 2.0, via Khoa Ma's guide. Paste each slide into the Google Slides guide.",
             "Brackets say where a fact comes from: keep them in your notes, or check the fact before you drop them.", ""]
    for x in deck.get("slides") or []:
        n = x.get("n", 0)
        draft = "" if x.get("agreed") else f" (draft, not agreed yet{': ' + text(x['redo']) if text(x.get('redo')) else ''})"
        lines.append(f"Slide {n}. {KAWASAKI[n - 1] if 1 <= n <= 10 else ''}{draft}")
        head = text(x.get("headline")) + (f" [{SAMPLE_LABEL}]" if sample_headline(d, x) else "")
        if n == 1:          # the name once, then the one-liner (unless it only repeats the name), then who presents
            lines += [v for v in (text(d.get("name")) or "Your product", head if beyond_name(d, text(x.get("headline"))) else "",
                                  text(deck.get("presenter")), text(deck.get("contact"))) if v]
        else:
            lines.append(head)
        for p in x.get("points") or []:
            if not isinstance(p, dict):
                continue
            if p.get("label") == GUESS:          # where a guess started is "based on", never its source
                b = basis_of(d, p)
                src = f"; based on: {basis_name(b)}, {b['link']}, a starting point, not proof" if b else ""
            else:
                via = p if is_link(p.get("link")) else carried_source(d, p)
                src = f"; {via['link']}" if via else ""
            lines.append(f"- {text(p.get('text'))} [{p.get('label', '')}{src}]")
        if slide_working(x):
            lines.append("Worked out from the saved numbers: " + "; ".join(slide_working(x)))
        if n != 1 and slide_has_sample(d, x):
            lines.append("Note: from sample interviews, made up for practice: not real people.")
        if n == 5 and pricing_done(d) and pr.get("business_model"):
            lines.append(f"The business model on one slide: {text(g(pr, 'business_model', 'headline'))}")
            lines += [f"- {t}: {v}{' [' + lab + ']' if lab else ''}" for t, v, lab in bm_cells(pr)]
        if n == 4 and text(deck.get("picture")):
            lines.append(f"Picture: {text(deck['picture'])} (the product working; add it to the slide).")
        if n == 7 and pricing_done(d) and pr.get("competitors"):
            lines.append("Who else they could pick (price as the page stated it; the page; the date seen):")
            for c in pr["competitors"]:
                if not isinstance(c, dict):
                    continue
                note = (f" Note: {text(c['price_note'].get('text'))} [{c['price_note'].get('label', '')}]"
                        if isinstance(c.get("price_note"), dict) and text(c["price_note"].get("text")) else "")
                if c.get("checked") is not True:
                    lines.append(f"- {text(c.get('name'))}: not checked, the page didn't open ({text(c.get('link'))}).")
                    continue
                lines.append(f"- {text(c.get('name'))}: {text(c.get('price'))} ({text(c.get('price_source'))}{price_from(c)}).{note}")
            dn = pr.get("doing_nothing") or {}
            if dn:
                via = (f"; based on: {dn['link']}" if dn.get("label") == GUESS else f"; {dn['link']}") if is_link(dn.get("link")) else ""
                lines.append(f"- Doing nothing: {text(dn.get('what'))} Cost: {text(dn.get('cost'))} [{dn.get('label', '')}{via}]")
        if text(x.get("gap")):
            lines.append(f"Still to build: {x['gap']}")
        if text(x.get("notes")):
            lines.append(f"Speaker notes: {x['notes']}")
        lines.append("")
    return "\n".join(lines)


# ---------------- commands ----------------

def build_all(d):
    for path, body in (("launch.html", build_page(d)),):
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)
    made = ["launch.html"]
    if (d.get("deck") or {}).get("slides"):
        with open("launch-deck.html", "w", encoding="utf-8") as f:
            f.write(deck_html(d))
        with open("launch-deck.txt", "w", encoding="utf-8") as f:
            f.write(deck_text(d))
        made += ["launch-deck.html", "launch-deck.txt"]
    return made


def summary(d):
    lines = []
    for i, k in enumerate(MENU, 1):
        lines.append(f"  {i}. {NAMES[k][0]} ({NAMES[k][1]}): {d['options'][k]}" + (" (to redo)" if text((d.get(k) or {}).get("redo")) else ""))
    return "\n".join(lines)


def cmd_start():
    os.makedirs(WORK, exist_ok=True)
    if os.path.exists("launch.json"):
        print("launch.json is already here, so nothing was changed. Status:")
        return cmd_status()
    read = read_sources()
    start = "build" if read["build_updated"] else ("discover" if read["discovery_updated"] else "questions")
    d = empty_data(start, read)
    d["log"].append({"date": TODAY, "option": "launch", "student_decision": {
        "build": "Started from the Build page.", "discover": "Started from the Discover page.",
        "questions": "Started with the five quick questions."}[start]})
    if start == "questions":
        d["waiting_on_student"] = "Answer quick question 1 of 5: what is it?"
    write_json("launch.json", d)
    build_all(d)
    print(f"STARTED from {'the five quick questions' if start == 'questions' else 'your ' + start.capitalize() + ' page'}. Wrote launch.json and launch.html.")
    if start == "questions":
        print("NO DISCOVER OR BUILD FILES: ask the five quick questions, one per message, labelled \"your words, not checked\":")
        for i, q in enumerate(QUESTIONS, 1):
            print(f"  {i}. {q}")
    else:
        print("WHAT LAUNCH READ (use it for the two lines; never change discovery.json or build.json):")
        for k in ("idea", "who", "problem", "today", "feature", "form", "ask", "success_mark", "check", "look_words"):
            if text(read.get(k)):
                print(f"  {k}: {read[k]}")
        print(f"  interviews: {read['interviews']}; product/index.html: {'yes' if read['web_page'] else 'no'}; "
              f"products Discover recorded: {len(read['products'])} (open each page before a slide or a table uses it)")
        if read["interviews"]:
            print_sample(d)
            print_counts(read["interview_facts"], read["interviews"], samples(d))
    return 0


def print_counts(facts, total, fake=frozenset()):
    print(f"INTERVIEW COUNTS, out of {total} (a fact from the interviews copies one count, its label and its refs; never count by hand):")
    for line in count_lines(facts, total, fake):
        print(line)


def print_sample(d):
    fake = samples(d)
    if fake:
        ids = sorted(fake, key=lambda x: (len(x), x))
        print(f"SAMPLE INTERVIEWS: {len(fake)} of {g(d, 'read', 'interviews')} ({', '.join(ids)}) are made up for practice ({sample_why(d)}). "
              f"Every fact from them is labelled \"{SAMPLE_LABEL}\", and nothing public presents them as real: a post, an "
              "image's words or a note that draws on them says so of the interviews in its own words (\"sample\" or \"made up\" in "
              "another sense doesn't), or leaves the number out. Say so in line 2.")


def cmd_counts():
    d = load_json("launch.json")
    if d is None:
        refuse(["there's no launch.json in this folder. Way out: type /launch to start."])
    total = (d.get("read") or {}).get("interviews") or 0
    if not total:
        print("NO INTERVIEWS: Discover has none, so nothing can be labelled \"from your interviews\".")
        return 0
    facts = interview_facts(d)
    print_sample(d)
    print_counts(facts, total, samples(d))
    print("THE FACTS (private: never quote them in anything public):")
    for f in facts:
        print(f"  {f['ref']} ({f['role']}): {f['kind']}{', ' + f['side'] if f['side'] else ''}, about {f['about']}: {f['note'][:120]}")
    return 0


def cmd_status():
    d = load_json("launch.json")
    if d is None:
        print("No launch.json here yet. Run: launch_page.py start")
        return 0
    print(f"{text(d.get('name')) or 'No name yet'}. Started from {d.get('start')}. Updated {d.get('updated')}.")
    print(summary(d))
    if text(d.get("waiting_on_student")):
        print(f"OPEN DECISION: {d['waiting_on_student']}")
    left = [NAMES[k][1] for k in MENU if d["options"][k] != "done"]
    print("Not done yet: " + (", ".join(left) if left else "nothing. Every option can still be rerun."))
    return 0


def cmd_save():
    nxt = os.path.join(WORK, "next.json")
    d = load_json(nxt)
    if d is None:
        refuse([f"there's no {nxt}. Way out: write the changed data to {nxt} first (see rules.md, Saving)."])
    if not isinstance(d, dict):
        refuse([f"{nxt} must be one JSON object. Way out: write it again from launch.json."])
    old = load_json("launch.json") or {}
    d.setdefault("old_names", list(old.get("old_names") or []))
    migrate(d, old)
    set_context(d)
    if old:
        d["created"] = old.get("created", d.get("created"))
        if old.get("read") and d.get("read") != old.get("read"):
            refuse(["read changed. Way out: read holds what Launch read at the start; copy it back from launch.json."])
    current = {fingerprint(x, kind) for _, x, kind in web_items(d)} if isinstance(d.get("options"), dict) else None
    vproblems, notes = read_verdicts(current)
    if vproblems:
        refuse(vproblems, notes)
    upgrading = bool(old) and version_tuple(old.get("kit_version")) < version_tuple(VERSION)
    d["updated"] = TODAY
    d["kit_version"] = VERSION
    todo, ups = [], {}
    if isinstance(d.get("options"), dict) and all(isinstance(d.get(k), dict) for k in OPTIONS):
        more, todo = attach_checks(d, old)
        notes += more
        if upgrading:
            ups = upgrade(d, old)
    slides, opts, stale = mark_stale(old, d)
    opts.update(ups)
    if isinstance(d.get("options"), dict) and isinstance(d.get("deck"), dict):
        slides += [n for n in watch_drawn(old, d) if n not in slides]
    problems = validate(d, stale, old)
    if problems:
        refuse(problems, notes + ([f"Then the fresh check: {len(todo)} web fact(s) here are new or changed since their check."] if todo else []))
    if todo:
        for x in notes:
            print(x)
        sys.exit(check_first(todo))
    pub = d.get("public") or {}
    if isinstance(pub.get("checklist"), list):
        pub["checklist"].sort(key=lambda x: CHECK_ORDER.index(x.get("kind")) if x.get("kind") in CHECK_ORDER else len(CHECK_ORDER))
    write_json("launch.json", d)
    os.remove(nxt)
    made = build_all(d)
    print(f"SAVED. Rebuilt {', '.join(made)}.")
    for x in notes:
        print(x)
    print(summary(d))
    for k, why in opts.items():
        print(f"OPTIONS TO REDO: {NAMES[k][0]} ({NAMES[k][1]}): {why}. It is \"running\" again. Before the menu: rewrite what this "
              "names, show the student the changed parts in one stop, and save it done with redo empty.")
    if slides:
        print(f"DECK SLIDES TO REDO: {', '.join(str(n) for n in slides)}. Each one's redo says why; they are drafts again and the deck is "
              "\"running\". Before the menu: redraft each, show it (with its table, if it has one), and save it agreed with redo "
              "empty, one slide per stop.")
    return 0


def finished(old, d):
    """The options this save turns done (from not started or running)."""
    oo = (old or {}).get("options") or {}
    return [k for k in OPTIONS if k != "deck" and d["options"].get(k) == "done" and oo.get(k, "not started") != "done"]


SKIP_STALE = re.compile(r"^brand\.name\b|^brand\.story\.answers\b|\.redo$")


def stale_hits(d, k):
    """Strings in option k that point the wrong way now: a done option's command ("run /launch-pricing"), or an old name."""
    done = [j for j in OPTIONS if j != k and d["options"].get(j) == "done"]
    cur = text(d.get("name")).lower()
    olds = [o for o in (text(x) for x in d.get("old_names") or []) if o and o.lower() not in cur]
    live = host(text(g(d, "public", "app", "address"))) if g(d, "public", "app", "loads") is True else ""
    hits = []
    for path, v in walk(d.get(k) or {}, k):
        if not isinstance(v, str) or SKIP_STALE.search(path):
            continue
        words = re.sub(r"https?://\S+", " ", v)       # a web address that exists is a fact, whatever it's called
        words = words.replace(live, " ") if live else words
        for j in done:
            if re.search(re.escape(NAMES[j][1]) + r"(?![\w-])", v):
                hits.append((path, f"says {NAMES[j][1]}, which is done"))
        for o in olds:
            squash = re.sub(r"[^a-z0-9]", "", o.lower())
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(o)}(?![A-Za-z0-9])", words, re.I) or (
                    len(squash) >= 4 and re.search(r"domains|handles|domain_pick", path)
                    and squash in re.sub(r"[^a-z0-9]", "", words.lower())):
                hits.append((path, f"uses the old name {o}"))
    return hits


def same(a, b, drop=("redo",)):
    pick = lambda x: json.dumps({k: v for k, v in x.items() if k not in drop} if isinstance(x, dict) else x, sort_keys=True, ensure_ascii=False)
    return pick(a) == pick(b)


def mark_stale(old, d):
    """What this save wrote must be current: a line that points to a done option or uses an old name is refused.
    What was written before and has gone stale (an option done since, a new name) goes back for a redo: a slide is
    un-agreed, an option is "running" again with redo saying why. Returns (slides, options, problems)."""
    if not old or not isinstance(d, dict) or not isinstance(d.get("options"), dict) or any(not isinstance(d.get(k), dict) for k in OPTIONS):
        return [], {}, []
    if not isinstance(d.get("old_names"), list):
        return [], {}, []
    was, now = text(old.get("name")), text(d.get("name"))
    if was and now and was.lower() != now.lower() and was not in d["old_names"]:
        d["old_names"].append(was)
    d["old_names"] = [x for x in d["old_names"] if not (isinstance(x, str) and x.lower() == now.lower())]
    fresh = finished(old, d)
    oo = old.get("options") or {}
    way = (f"Way out: write it from what is current: name a done option by its section (\"your pricing\"), not its command, "
           f"and use the name {now or 'the student gives'}.")
    problems, slides, opts = [], [], {}
    for k in OPTIONS:
        hits = stale_hits(d, k)
        if k == "deck":
            before = {x.get("n"): x for x in g(old, "deck", "slides", default=[]) or [] if isinstance(x, dict)}
            for i, x in enumerate(d["deck"].get("slides") or []):
                if not isinstance(x, dict):
                    continue
                mine = [h for h in hits if h[0].startswith(f"deck.slides[{i}].")]
                prev = before.get(x.get("n"))
                agreeing = x.get("agreed") is True and (prev or {}).get("agreed") is not True
                if prev is None or agreeing or not same(x, prev, ("redo", "agreed", "edited", "shows")):
                    problems += [f"{p} {why}. {way}" for p, why in mine]
                    continue
                uses = [j for j in DEPENDS.get(x.get("n"), []) if j in fresh]
                if x.get("agreed") is True and prev.get("agreed") is True and (uses or mine):
                    x["agreed"] = False
                    why = [" and ".join(NAMES[j][0] for j in uses) + " is done now: redraft this slide from it"] if uses else []
                    x["redo"] = "; ".join(why + sorted({f"it {w}" for _, w in mine})) + "."
                    slides.append(x.get("n"))
            hits = [h for h in hits if not h[0].startswith("deck.slides[")]
        prev = old.get(k) if isinstance(old.get(k), dict) else {}
        changed = {part for part in set(d[k]) | set(prev) if part not in ("redo", "slides") and not same(d[k].get(part), prev.get(part))}
        top = lambda path: re.match(r"^\w+\.(\w+)", path).group(1)
        problems += [f"{p} {why}. {way}" for p, why in hits if top(p) in changed]
        hits = [h for h in hits if top(h[0]) not in changed]
        deps = [j for j in OPTION_DEPENDS.get(k, []) if j in fresh] if (oo.get(k) == "done" and not changed) else []
        if hits or deps:
            why = [f"{NAMES[j][0]} is done now, after this was written: rewrite what draws on it (names, voice, posts)" for j in deps]
            why += [f"{p} {w}" for p, w in hits]
            d[k]["redo"] = "; ".join(why)
            if d["options"][k] == "done":
                d["options"][k] = "running"
            opts[k] = d[k]["redo"]
    if slides and d["options"].get("deck") == "done":
        d["options"]["deck"] = "running"
    return slides, opts, problems


# What the page script draws on a slide from other options, and what to say when it changes after the slide was agreed.
DRAWN = {1: "the name, the presenter, the contact or the web address", 4: "the picture or the web address",
         5: "the business model table", 7: "the competitor table"}


def drawn(d, n):
    deck = d.get("deck") or {}
    app = g(d, "public", "app", default={}) or {}
    live = text(app.get("address")) if app.get("loads") is True else ""
    if n == 1:
        parts = [text(d.get("name")), text(deck.get("presenter")), text(deck.get("contact")), live]
    elif n == 4:
        parts = [text(deck.get("picture")), live]
    elif n == 5:
        parts = [bm_cells(d.get("pricing") or {}) if pricing_done(d) else ""]
    else:
        parts = [deck_visual(d, 7)]
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def watch_drawn(old, d):
    """Nothing on an agreed slide changes without the student seeing it: when what Launch draws on it (the name, the
    presenter, a table, the picture, the address) changes after it was agreed, the slide goes back to be shown again."""
    redo = []
    deck = d.get("deck") if isinstance(d.get("deck"), dict) else {}
    prev = {x.get("n"): x for x in g(old or {}, "deck", "slides", default=[]) or [] if isinstance(x, dict)}
    for x in deck.get("slides") or []:
        if not isinstance(x, dict):
            continue
        n = x.get("n")
        if n not in DRAWN or x.get("agreed") is not True:
            x.pop("shows", None)
            continue
        now = drawn(d, n)
        if (prev.get(n) or {}).get("agreed") is True and text(x.get("shows")) and x["shows"] != now:
            x["agreed"] = False
            x["redo"] = "; ".join(filter(None, [text(x.get("redo")).rstrip("."), f"what Launch draws on it changed ({DRAWN[n]}): show it again"])) + "."
            x.pop("shows", None)
            redo.append(n)
        else:
            x["shows"] = now
    if redo and d["options"].get("deck") == "done":
        d["options"]["deck"] = "running"
    return redo


def cmd_page():
    d = load_json("launch.json")
    if d is None:
        refuse(["there's no launch.json in this folder. Way out: type /launch to start."])
    if isinstance(d, dict):
        d.setdefault("old_names", [])      # a launch.json from before names were tracked
        migrate(d)
        if isinstance(d.get("options"), dict) and all(isinstance(d.get(k), dict) for k in OPTIONS) and \
                version_tuple(d.get("kit_version")) < version_tuple(VERSION):
            upgrade(d, d)
    problems = validate(d)
    if problems:
        refuse(problems)
    made = build_all(d)
    print(f"PAGE OK. Rebuilt {', '.join(made)}.")
    return 0


SITE_EXT = {".html", ".htm", ".css", ".js", ".mjs", ".json", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico",
            ".woff", ".woff2", ".ttf", ".otf", ".webmanifest", ".mp4", ".webm", ".mp3", ".csv"}
SITE_SKIP = {"package.json", "package-lock.json", "tsconfig.json", "jsconfig.json"}


def cmd_site():
    src, dest = "product", "launch-site"
    if not os.path.isfile(os.path.join(src, "index.html")):
        refuse(["there's no product/index.html, so there's no web page to put online. Way out: if the app is a web page in "
                "another folder, copy its files into launch-site/ yourself; a phone app or an extension is shared another way "
                "(/launch-public says how)."])
    pkg = load_json(os.path.join(src, "package.json")) if os.path.exists(os.path.join(src, "package.json")) else None
    if isinstance(pkg, dict) and "build" in (pkg.get("scripts") or {}):
        print("NOTE: this product has a build step. Run npm run build in product/, then publish the folder it makes (often dist/), not launch-site/.")
    record = os.path.join(WORK, "site-files.json")
    if os.path.exists(dest):
        known = set(load_json(record) or [])
        here = {os.path.relpath(os.path.join(r, f), dest) for r, _, fs in os.walk(dest) for f in fs}
        if here - known:
            refuse([f"{dest}/ holds files Launch didn't put there ({', '.join(sorted(here - known)[:3])}). Way out: move them "
                    "somewhere else, or delete the folder yourself, then run this again."])
        shutil.rmtree(dest)
    copied, left = [], []
    for root, dirs, files in os.walk(src):
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x not in ("node_modules", "__pycache__"))
        for f in sorted(files):
            rel = os.path.relpath(os.path.join(root, f), src)
            if f.startswith(".") or f in SITE_SKIP or os.path.splitext(f)[1].lower() not in SITE_EXT:
                left.append(rel)
                continue
            os.makedirs(os.path.join(dest, os.path.dirname(rel)), exist_ok=True)
            shutil.copyfile(os.path.join(src, rel), os.path.join(dest, rel))
            copied.append(rel)
    os.makedirs(WORK, exist_ok=True)
    write_json(record, copied)
    print(f"SITE OK. Copied {len(copied)} web files into {dest}/: {', '.join(copied)}.")
    print(f"Left out {len(left)} (build notes, git, settings: not for the public): {', '.join(left) if left else 'none'}.")
    print(f"Publish the {dest} folder, not product/.")
    findings = ready_check(dest, load_json("launch.json") or {})
    write_json(os.path.join(WORK, "site-check.json"), {"checked_on": TODAY, "findings": findings})
    if findings:
        print(f"READY CHECK: {len(findings)} thing(s) a stranger would meet on the published page. Nothing is published yet, so "
              "don't ask whether to fix or publish. Save each in public.app.ready with its id, what and build_request (no decision), "
              "and tell the student in plain words, with the steps: they can put it online now to try it; before they post about it, "
              "they fix these in Build (each request pasted into /build-make); the checklist places them:")
        for f in findings:
            print(f"- {f['id']}: {f['what']}")
            print(f"  Build request: {f['build_request']}")
    else:
        print("READY CHECK: nothing found (a signup that sends nowhere, a backend address or key left as a placeholder, sample "
              "wording, a look other than the brand's).")
    return 0


def web_texts(folder):
    out = {}
    for root, dirs, files in os.walk(folder):
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x not in ("node_modules", "__pycache__"))
        for f in sorted(files):
            if os.path.splitext(f)[1].lower() in (".html", ".htm", ".js", ".mjs", ".css"):
                try:
                    with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh:
                        out[os.path.relpath(os.path.join(root, f), folder)] = fh.read()
                except OSError:
                    pass
    return out


def uses_look(texts, look):
    """True when the page's own files name one of the look's typefaces or its background colour."""
    blob = "\n".join(texts.values()).lower()
    bg = postkit.look_parts(look)[0].lower()
    fams = [k.get("family", "") for k in look.get("type", [])]
    return bg in blob or any(f and (f.lower() in blob or pretty(f).lower() in blob) for f in fams)


def look_request(look):
    bg, ink, acc, _, fams = postkit.look_parts(look)
    head, body = (fams[0], fams[-1]) if fams else ("InstrumentSans", "InstrumentSans")
    return (f"Restyle the page in my brand look \"{look.get('name', '')}\": background {bg}, text {ink}, buttons and links {cta_colour(look)}, "
            f"headings in {pretty(head)}, body text in {pretty(body)} (both free on Google Fonts). Keep every word and step as it is.")


# A backend address or key the page still holds as a placeholder: every call fails on the published page, so every
# signup is lost. Read from the page's own files (scripts, pages and .json config), for any backend.
PH_WORDS = re.compile(r"\byour[-_ ]?(?:own[-_ ])?(?:project|supabase|firebase|api|anon|public|publishable|form|app|key|url|id|token|"
                      r"endpoint|database|db|backend|server|domain|site|account|workspace|base|table|sheet|webhook|secret)|"
                      r"<[^<>\s][^<>]{0,40}>|\{\{[^{}]{1,40}\}\}|\b[xX]{4,}\b|replace[-_ ]?(?:me|this|with)|change[-_ ]?me|"
                      r"insert[-_ ](?:your|key|url|here)|paste[-_ ](?:your|key|url|here)|enter[-_ ]your|placeholder|_HERE\b|-here\b", re.I)
PH_CAPS = re.compile(r"\bYOUR_|^[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*_(?:KEY|URL|URI|ID|TOKEN|SECRET|REF|ENDPOINT|HOST|DSN)$")
SETTING_NAME = re.compile(r"url|uri|endpoint|api|key|token|secret|project|dsn|host|base|supabase|firebase|anon|publishable|"
                          r"airtable|sheet|webhook|backend|server|database|form", re.I)
SETTING = re.compile(r"""["']?([A-Za-z_$][\w$.-]{0,60})["']?\s*[:=]\s*(["'`])([^"'`\n]{0,400})\2""")
STRING_URL = re.compile(r"""(["'`])(https?://[^"'`\s]{3,300})\1""")


def placeholder_url(u):
    """Why a web address in the page's code is a placeholder, or "": a host in capitals (https://PROJECT.supabase.co),
    or words that stand in for a value (your-project, <project>, xxxx, YOUR_FORM_ID)."""
    m = re.match(r"^https?://([^/?#]*)([^?#]*)", u)
    if not m:
        return ""
    where = m.group(1) + m.group(2)
    return where if (re.search(r"[A-Z]{3,}", m.group(1)) or PH_WORDS.search(where) or PH_CAPS.search(where)) else ""


def backend_placeholders(folder):
    """Settings in the page's files whose backend address or key is a placeholder, as (file, name, shown): an address is
    shown without its query; a key's value is never shown, only its name."""
    found, seen = [], set()
    files = dict(web_texts(folder))
    for root, dirs, fs in os.walk(folder):
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x not in ("node_modules", "__pycache__"))
        for f in sorted(fs):
            if f.lower().endswith(".json"):
                try:
                    with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh:
                        files[os.path.relpath(os.path.join(root, f), folder)] = fh.read()
                except OSError:
                    pass
    for rel, t in sorted(files.items()):
        if rel.endswith(".css"):
            continue
        code = re.sub(r"<!--.*?-->", " ", re.sub(r"(^|[\s;{}])//[^\n]*", r"\1", re.sub(r"/\*.*?\*/", " ", t, flags=re.S)), flags=re.S)
        for m in SETTING.finditer(code):
            name, val = m.group(1), m.group(3).strip()
            if "${" in val:
                continue
            if re.match(r"^https?://", val):
                bad = placeholder_url(val)
                if bad and (rel, bad) not in seen:
                    seen.add((rel, bad))
                    found.append((rel, name, f"the address {re.match(r'^https?://[^?#]*', val).group(0)}"))
            elif SETTING_NAME.search(name) and val and (PH_WORDS.search(val) or PH_CAPS.search(val)) and (rel, name) not in seen:
                seen.add((rel, name))
                found.append((rel, name, "a placeholder in place of the real value"))
        for m in STRING_URL.finditer(code):
            val = m.group(2)
            bad = placeholder_url(val)
            if bad and "${" not in val and (rel, bad) not in seen:
                seen.add((rel, bad))
                found.append((rel, "", f"the address {re.match(r'^https?://[^?#]*', val).group(0)}"))
    return found


def ready_check(folder, d):
    """What a stranger would meet on the published page that the founder may not want: a signup that sends the email
    nowhere, sample wording shown to visitors, and (once the brand is done) a look other than the brand's."""
    texts = web_texts(folder)
    html_t = "\n".join(t for k, t in texts.items() if k.endswith((".html", ".htm")))
    js_t = "\n".join(t for k, t in texts.items() if k.endswith((".js", ".mjs")))
    out = []
    email_box = re.search(r"<input[^>]*type=[\"']?email|<input[^>]*(?:name|id)=[\"'][^\"']*e-?mail", html_t, re.I)
    sends = (re.search(r"<form[^>]*\baction=[\"']\s*(?:https?:|/)[^\"']+", html_t, re.I)
             or re.search(r"data-netlify|netlify-honeypot|formspree|tally\.so|docs\.google\.com/forms|forms\.gle|getform|basin|"
                          r"mailchimp|convertkit|buttondown|airtable", html_t + js_t, re.I)
             or re.search(r"\bfetch\s*\(|XMLHttpRequest|sendBeacon|\baxios\b|\$\.(?:post|ajax)", html_t + js_t))
    if email_box and not sends:
        out.append({"id": "signup", "what": "The page asks for an email, but nothing on it sends the email anywhere (no form "
                    "address, no network call). On the published page every signup is lost, so it can't count toward the mark.",
                    "build_request": "Make the join form send each email to Netlify Forms, since the page goes on Netlify: give the "
                    "<form> name=\"join\", method=\"POST\" and data-netlify=\"true\", give the email box name=\"email\", and add "
                    "<input type=\"hidden\" name=\"form-name\" value=\"join\">. If a script handles the submit, have it POST the "
                    "form's fields, URL-encoded, to \"/\" before it shows the thanks. Change the note under the box to say where "
                    "the email goes. Keep everything else as it is."})
    ph = backend_placeholders(folder)
    if ph:
        where = "; ".join(f"{rel}: {name + ' holds ' if name else ''}{shown}" for rel, name, shown in ph[:4])
        names = sorted({name for _, name, _ in ph if name})
        out.append({"id": "backend", "what": f"The page's backend address or key is still a placeholder ({where}). On the published "
                    "page every call to it fails, so every signup is lost and none can count toward the mark.",
                    "build_request": "The page's backend settings are still placeholders (" + "; ".join(
                        f"{rel}: {name or 'an address'}" for rel, name, _ in ph[:4]) + "). Put in my real project's address and its "
                    "public key, copied from the backend's own settings page (for Supabase: Project Settings, then API; use the "
                    "public anon or publishable key, never the secret or service key). If I have no project yet, make the signup "
                    "send each email to Netlify Forms instead. Then sign up once with a test email and show me it arrived. "
                    + (f"Keep the setting names ({', '.join(names[:4])}) and " if names else "Keep ") + "everything else as it is."})
    spots = []
    for rel, t in texts.items():
        if rel.endswith(".css"):
            continue
        if rel.endswith((".html", ".htm")):
            body = re.sub(r"<!--.*?-->|<script\b.*?</script>|<style\b.*?</style>", " ", t, flags=re.S | re.I)
            chunks = [re.sub(r"\s+", " ", x).strip() for x in re.split(r"<[^>]+>", body)]
        else:   # string literals, after the comments are taken out (visitors never see a comment)
            code = re.sub(r"(^|\s)//[^\n]*", r"\1", re.sub(r"/\*.*?\*/", " ", t, flags=re.S))
            chunks = [m.group(0)[1:-1] for m in re.finditer(r"\"(?:[^\"\\\n]|\\.)*\"|'(?:[^'\\\n]|\\.)*'", code)]
        for c in chunks:
            if re.search(r"\bsample\b", c, re.I) and not re.fullmatch(r"[\w.]*[-_.][\w.-]*", c):   # class names and file names aren't seen
                spots.append((" " not in c.strip(), f"{rel}: \"{c.strip()[:90]}\""))
    spots = [s for _, s in sorted(spots, key=lambda x: x[0])]    # sentences first: they say the most
    if spots:
        out.append({"id": "sample", "what": f"Visitors still see sample wording ({len(spots)} place(s), for example "
                    f"{'; '.join(spots[:2])}). Anything they copy or act on carries the word sample.",
                    "build_request": "Replace the sample wording visitors see (" + "; ".join(spots[:3]) + ") with a real fact "
                    "from a page I checked, or take it out."})
    b = d.get("brand") or {}
    if (d.get("options") or {}).get("brand") == "done" and b.get("look") and not uses_look(texts, b["look"]):
        out.append({"id": "look", "what": "The page keeps the look it has from Build, while the posts, images and deck use "
                    "your brand look.", "build_request": look_request(b["look"])})
    return out


def main():
    cmds = {"start": cmd_start, "save": cmd_save, "page": cmd_page, "status": cmd_status, "site": cmd_site, "counts": cmd_counts,
            "claims": cmd_claims}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        print(__doc__)
        return 2
    return cmds[sys.argv[1]]()


if __name__ == "__main__":
    sys.exit(main())
