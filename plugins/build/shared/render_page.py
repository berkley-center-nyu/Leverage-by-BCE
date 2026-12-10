#!/usr/bin/env python3
"""Check build.json, write the product files Build owns, and build the page build.html.

Usage (run from the idea folder, the one that holds build.json):
    python3 render_page.py build.json build.html --start discover --kind <kind>   write the starting build.json
    python3 render_page.py build.json build.html --start skip --kind <kind>       (or the skip path's); never overwrites
    python3 render_page.py --folder                                  the folder check: can this folder hold Build's files
    python3 render_page.py build.json build.html                     check, write the files, build the page
    python3 render_page.py build.json build.html --lock mark         also write that part of build-lock.json
    python3 render_page.py build.json build.html --lock criteria     (or checks), once each
    python3 render_page.py build.json build.html --redo criteria     the redo path: keep the old lock, clear
    python3 render_page.py build.json build.html --redo checks         the part, reset the later steps
    python3 render_page.py build.json build.html --eyes-start        write the hello screen and the eyes note
    python3 render_page.py build.json build.html --check-start       note the product code before a check round
    python3 render_page.py build.json build.html --record <round.json>  record a check round
    python3 render_page.py build.json build.html --all               as the first form, printing every line
    python3 render_page.py build.json --kit                          print the run kit the tree picks, and its facts
    python3 render_page.py build.json --kit eyes                     only what the eyes again need
    python3 render_page.py build.json --kit steps                    only what /build-steps copies
    python3 render_page.py build.json --show <part,part>             print parts of build.json, nothing else
    python3 render_page.py build.json --for-check                    print the few fields /build-check may read
    python3 render_page.py build.json --keep-old                     starting over: keep Build's files under new names
    python3 render_page.py build.json --keep-history                 keep product/'s save history next to build.json
    python3 render_page.py --counts discovery.json                   print the pain counts and the citations

The first form reads the build data and checks it against the rules in
shared/data.md. When Build started from Discover, it also reads discovery.json
from the same folder (it never changes that file) and checks every citation
against it, word for word. It reads build-lock.json (the locked success mark,
the ask's rung, and the approved brief and checks) and the earlier build.html
it is about to replace. It works out every count, label and flag itself, picks
the run kit, asks git itself about product/ and the idea folder (never a note),
writes the generated files (product/BRIEF.md, product/STEPS.md, product/CHECK.md,
product/CLAUDE.md, Build's marked section of product/AGENTS.md and
build-work/check-input.md) from build.json and build-lock.json, and writes one
self-contained page from page-template.html, which sits next to this script.
It prints only the lines that changed since the page it replaces (--all prints
every line).

If the data has any problem, nothing is written: every problem is listed,
numbered, with the rule it breaks and that rule's full text, and the script
exits with status 1. Fix the data and run it again. Never edit or weaken this
script or the template. The --lock, --redo and --record forms write their part
only when the whole build then passes, and running one again after it worked
changes nothing.

--counts prints the interview counts for every pain a Discover page holds, the
workarounds as context, and every citation the page can take, word for word.
It writes nothing.

Python 3 standard library only. Run it only as a command; never import it.
"""
import sys

sys.dont_write_bytecode = True  # never leave a cache folder inside the plugin

import datetime  # noqa: E402
import decimal  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import pathlib  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import hashlib  # noqa: E402
import html  # noqa: E402
import secrets  # noqa: E402
import shutil  # noqa: E402
import socket  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
import unicodedata  # noqa: E402
import urllib.error  # noqa: E402
import urllib.request  # noqa: E402

KIT_VERSION = "0.5.0"
# Session 3, Launch: the one place this date lives. A mark counted in Launch is dated after it; a mark dated on or
# before it counts through a form (rules T11, M18).
LAUNCH_DATE = "2026-12-02"

# ---------------------------------------------------------------------------
# The run kits (contract 0.3.1, section 4), set in one place. --kit prints them; the setup references name the same
# values, and tests/check_package.py checks they agree.
# ---------------------------------------------------------------------------
NODE_LTS = "24"
# The live AI server runs with node --env-file-if-exists (AI_RUN): Node's own docs (api/cli, v24.8.0) say the flag was
# added in v22.9.0, so a kit with the live AI key add-on needs at least this (fix list C12).
ENV_FILE_NODE = "22.9"
# Expo, in one place (fix list B5). CHECK BEFORE CLASS: Expo SDK 58 shipped Oct 15; the store's Expo Go moves to SDK 58
# only "within a few weeks", and until then create-expo makes SDK 57. Nayan flips these two together at the Nov 13
# to 15 device check if the store's Expo Go has moved. The creator is create-expo itself (create-expo-app is only a
# wrapper whose create-expo version floats), at the version npm's sdk-57 tag held in a reviewer's cached registry
# data (5.0.4, published Nov 5); the template is passed explicitly from EXPO_SDK.
EXPO_SDK = "57"
CREATE_EXPO = "create-expo@5.0.4"
SERVE = "serve@14.2.4"
THREE_URL = "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js"
# Check before class: these pins were not checked against the registry for this release (no downloads). The
# Playwright MCP and DevTools MCP pins are the release versions research/eyes-how-builders-see-the-app.md names
# (Nov 8, 2026). .mcp.json is written from PLAYWRIGHT_MCP by tools/gen_docs.py, so the pin lives here only.
PLAYWRIGHT_MCP = "@playwright/mcp@0.0.79"
DEVTOOLS_MCP = "chrome-devtools-mcp@1.10.1"
PAGE_PORT = 3000
EXPO_PORT = 8081
AI_PORT = 3001
PORT_SPAN = 9  # an app taken off its port by another app moves to one of the next 9 (setup.port, rule R8)
# Expo's first load (fix list B4): Metro builds the web bundle before it answers, so on the Phone app kit --address
# waits up to this many seconds while the address takes the connection but hasn't answered with this product yet.
FIRST_LOAD_WAIT = 90
# Every command runs from the idea folder; tests/check_package.py checks they name the pins and ports above. They
# are the kits' own ports; setup.port moves the app to another one (kit_runs).
PAGE_RUN = "npx --yes serve@14.2.4 product -l tcp://127.0.0.1:3000 --no-port-switching"
EXPO_RUN = "npm --prefix product run web -- --port 8081"
AI_RUN = "node --env-file-if-exists=product/.env product/server.js"
EXPO_CREATE = f"npx --yes {CREATE_EXPO} product --template default@sdk-{EXPO_SDK} --no-install"
EXPO_INSTALL = "npm --prefix product install --prefer-offline"
# The optional warm-up before class (pre-work): it downloads Expo's packages once into npm's own cache, and the
# plugin's browser tool (PLAYWRIGHT_MCP) once into npx's, so class Wi-Fi isn't swamped at session start.
WARMUP_RUN = (f"npx --yes {CREATE_EXPO} expo-warm-up --template default@sdk-{EXPO_SDK} --no-install && "
              "npm --prefix expo-warm-up install --prefer-offline")
WARMUP_EYES = f"npx --yes {PLAYWRIGHT_MCP} --help"
# Expo's first save carries the student's name: these go in front of EXPO_CREATE (fix list r7 A6).
GIT_NAME_VARS = ["GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"]
KIT_NAMES = ["Page", "Page + 3D model", "Phone app", "Extension"]
# The MVBP's own form picks the kit (contract 0.3.1, section 4): what the MVBP needs decides the setup.
CANDIDATE_FORMS = ["page", "phone app", "extension", "page + 3D model"]
FORM_KIT = {"page": "Page", "phone app": "Phone app", "extension": "Extension", "page + 3D model": "Page + 3D model"}
# Which MVBP forms fit the picked option's form (rule M19). Any idea's MVBP can be a page, except a physical
# product, whose MVBP is the page with the 3D model and the labelled drawing (contract section 7b).
FORMS_FOR_OPTION = {"web app": ["page"], "inside existing tools": ["page"], "service or concierge": ["page"],
                    "marketplace": ["page"], "content or community": ["page"], "mobile app": ["page", "phone app"],
                    "browser extension": ["page", "extension"], "physical product": ["page + 3D model"]}
ADDON_NAMES = ["Live AI key", "Counting before Launch"]
KITS = {
    "Page": {"for": "a web page or web app, a service, a marketplace or content", "needs": "Node and git",
             "port": PAGE_PORT, "seen_at": f"http://localhost:{PAGE_PORT}", "hello": ["index.html"],
             "hello_names": ["index.html"]},
    "Page + 3D model": {"for": "a physical product", "needs": "as Page, plus a labelled SVG drawing and a simple 3D "
                        f"model (three.js from one pinned link, {THREE_URL})", "port": PAGE_PORT,
                        "seen_at": f"http://localhost:{PAGE_PORT}", "hello": ["index.html"], "hello_names": ["index.html"]},
    "Phone app": {"for": "a phone app", "needs": f"Node {NODE_LTS} LTS (Expo needs 22.13 or later), git, and an Expo app "
                  f"made at SDK {EXPO_SDK}", "port": EXPO_PORT, "seen_at": f"http://localhost:{EXPO_PORT}",
                  "hello": ["src/app/index.tsx"], "hello_names": ["Home screen"]},
    "Extension": {"for": "a Chrome extension", "needs": "Chrome with Developer mode on, Node and git", "port": None,
                  "seen_at": "the extension's page inside Chrome (chrome-extension://)",
                  "hello": ["manifest.json", "popup.html", "popup.js"],
                  "hello_names": ["manifest.json", "popup.html", "popup.js"]},
}
# The stack sentence for each kit (fix list r12 A5): the page script writes build_steps.stack itself, from the kit, its
# add-ons and the picked option's form, while the build steps are drafted, so Claude never composes it (a rewording of
# "product/" once broke the skill's own sentence on W4). Each sentence is under 25 words.
KIT_STACK = {
    "Page": "One web page in your product folder: HTML, CSS and JavaScript, with sample data in a file. Anything saved stays "
            "in the browser, served on localhost.",
    "Page + 3D model": "One web page in your product folder: HTML, CSS and JavaScript, with sample data in a file, served on "
                       "localhost. It adds a labelled drawing and a simple 3D model.",
    "Phone app": "React Native with Expo, checked in the web preview on localhost. Steps name screens, never files: Expo makes "
                 "the files. Expo Go on a phone is optional, after the check.",
    "Extension": "A Manifest V3 Chrome extension in your product folder: no inline scripts and nothing from a CDN, seen inside "
                 "Chrome.",
}
STACK_LIVE = "A small local server is the only part that talks to the AI model; the app calls only that server."
STACK_NO_SERVER = "There is no server."
STACK_BY_HAND = "The page is for the first side or the ask: matching, or the service itself, is done by hand."
STACK_BY_HAND_FORMS = ("service or concierge", "marketplace", "inside existing tools")


# The product marker (fix list C1): the hello screen and every page carry this meta tag with the build id, so the
# renderer can tell this product from another app on the same address (--address, --check-start, rule Y7).
MARKER_META = "build-id"

# ---------------------------------------------------------------------------
# Live AI by use case (contract 0.3.1, section 6), the one table. Every model id, address and limit is copied from
# research/live-ai-by-use-case.md (checked 2026-11-09); tests/check_package.py checks each is in that file. A use
# case marked offered False never gets live; every row is to be checked again before class.
# ---------------------------------------------------------------------------
LIVE_AI_CHECKED = "2026-11-09"
LIVE_AI_AGE = "18 or over"
GROQ_CARD = "no card asked for on the free tier (Groq asks for one only to upgrade)"
GROQ_TRAINS = "no: Groq's terms say it may not use what you send to train"
# Each row names its key formats (fix list A4): the key scan (KEY_PATTERNS, rules P5 and V9) takes them from this table,
# with the row's .env names and any value after Bearer, so a provider can't be added without its key's shape. A format
# with a word after it is looked for only in a file that names that word (a token with no prefix of its own).
GROQ_KEYS = [("a Groq key", r"\bgsk_[A-Za-z0-9]{20,}", "")]
CLOUDFLARE_KEYS = [("a Cloudflare token", r"(?<![\w-])[A-Za-z0-9_-]{40}(?![\w-])", "cloudflare")]
GROQ_SIGN_UP = ("at console.groq.com, sign in with email, Google or GitHub, then open console.groq.com/keys and click "
                "Create API Key")
CLOUDFLARE_CARD = "no card mentioned on Cloudflare's own pages (unconfirmed)"
CLOUDFLARE_TRAINS = "no: Cloudflare says it doesn't use what Workers AI processes to train models"
CLOUDFLARE_SIGN_UP = ("at dash.cloudflare.com, sign up with email and verify it, open Workers AI, choose Use REST API, "
                      "then Create a Workers AI API Token, and copy the token and the Account ID")
CLOUDFLARE_RUN = "https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/"
LIVE_AI = {
    "writing or summarizing": {
        "offered": True, "provider": "Groq", "model": "openai/gpt-oss-120b", "call": "chat",
        "base_url": "https://api.groq.com/openai/v1", "env": ["GROQ_API_KEY"], "keys": GROQ_KEYS, "card": GROQ_CARD, "trains": GROQ_TRAINS,
        "limits": "30 requests a minute, 1,000 a day, 8,000 tokens a minute, 200,000 tokens a day",
        "sign_up": GROQ_SIGN_UP,
        "check": "re-check the limits page and make one test call within 2 days of class"},
    "reading a photo or a document": {
        "offered": True, "provider": "Groq", "model": "qwen/qwen3.8-27b", "call": "chat",
        "base_url": "https://api.groq.com/openai/v1", "env": ["GROQ_API_KEY"], "keys": GROQ_KEYS, "card": GROQ_CARD, "trains": GROQ_TRAINS,
        "limits": "30 requests a minute, 1,000 a day, 8,000 tokens a minute; at most 3 images a request; no PDF files, "
                  "so a document goes in as a picture of the page",
        "sign_up": GROQ_SIGN_UP,
        "check": "a preview model that may be pulled at short notice: re-check it still exists within 2 days of class"},
    "speech to text": {
        "offered": True, "provider": "Groq", "model": "whisper-large-v3-turbo", "call": "transcribe",
        "base_url": "https://api.groq.com/openai/v1", "env": ["GROQ_API_KEY"], "keys": GROQ_KEYS, "card": GROQ_CARD, "trains": GROQ_TRAINS,
        "limits": "20 requests a minute, 2,000 a day, 7,200 audio seconds an hour, 28,800 a day, 25 MB a file",
        "sign_up": GROQ_SIGN_UP,
        "check": "re-check within 2 days of class; record people only with their OK"},
    "search over your own text": {
        "offered": True, "provider": "Cloudflare Workers AI", "model": "@cf/baai/bge-m3", "call": "cloudflare",
        "base_url": CLOUDFLARE_RUN + "@cf/baai/bge-m3", "env": ["CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"], "keys": CLOUDFLARE_KEYS,
        "card": CLOUDFLARE_CARD, "trains": CLOUDFLARE_TRAINS,
        "limits": "10,000 neurons a day shared across Cloudflare's models (about 9M tokens a day for this model), "
                  "3,000 requests a minute; resets at 00:00 UTC",
        "sign_up": CLOUDFLARE_SIGN_UP,
        "check": "re-check within 2 days of class"},
    "making images": {
        "offered": True, "provider": "Cloudflare Workers AI", "model": "@cf/black-forest-labs/flux-1-schnell",
        "call": "cloudflare", "base_url": CLOUDFLARE_RUN + "@cf/black-forest-labs/flux-1-schnell",
        "env": ["CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"], "keys": CLOUDFLARE_KEYS, "card": CLOUDFLARE_CARD, "trains": CLOUDFLARE_TRAINS,
        "limits": "the same shared 10,000 neurons a day (about 170 images a day at 1024x1024, an estimate), "
                  "720 requests a minute",
        "sign_up": CLOUDFLARE_SIGN_UP,
        "check": "re-check within 2 days of class; the images-a-day figure is an estimate"},
    "something else": {
        "offered": False,
        "why": "no free option was checked for it, so the AI part stays sample answers or by hand"},
}
AI_USES = list(LIVE_AI)
TOOLS = ["the Code tab", "Claude Code in a terminal", "Cursor", "the Codex app", "Codex in a terminal or an editor",
         "Cowork", "another tool"]
# Claude's eyes (contract 0.3, section 5): the standard and the fallback, by builder. An extension uses DevTools MCP.
EYES = {
    "the Code tab": ("the Browser pane", "Claude in Chrome"),
    "Claude Code in a terminal": ("Playwright MCP", "Claude in Chrome"),
    "Cursor": ("Cursor's browser", "Playwright MCP"),
    "the Codex app": ("the Codex app's browser", "Chrome DevTools MCP"),
    "Codex in a terminal or an editor": ("Playwright MCP", "Chrome DevTools MCP"),
    "another tool": ("Playwright MCP", "a student report"),
}
EXTENSION_EYES = ("Chrome DevTools MCP", "a student report")
STUDENT_REPORT = "a student report"
EYES_NAMES = ["the Browser pane", "Claude in Chrome", "Playwright MCP", "Cursor's browser", "the Codex app's browser",
              "Chrome DevTools MCP", STUDENT_REPORT]
# The eyes in plain words, for the page and the lines the renderer prints (the student never reads "MCP").
EYES_WORDS = {"the Browser pane": "the Code tab's Browser pane", "Claude in Chrome": "Claude in Chrome",
              "Playwright MCP": "the Playwright browser tool", "Cursor's browser": "Cursor's own browser",
              "the Codex app's browser": "the Codex app's own browser",
              "Chrome DevTools MCP": "the Chrome DevTools browser tool", STUDENT_REPORT: "your own report",
              "the Playwright library": "the Playwright browser library"}
# Eyes that need setting up in this builder first. A built-in browser needs nothing, and Playwright MCP ships inside
# the plugin for Claude Code (.mcp.json), so it loads with Build: no install step and no restart.
EYES_TO_SET_UP = ["Playwright MCP", "Chrome DevTools MCP"]
SHIPPED_EYES = {"Claude Code in a terminal": "Playwright MCP"}
# Run setup's actions (contract 0.3.1, section 7): each kit does only its own, in this order. The eyes check's label
# comes from the eyes check's state (action_labels), never this line alone.
ACTIONS = {
    "tools": "Checked that the tools this kit needs are installed, at the versions it needs",
    "eyes-tool": "Set up the browser tool that gives Claude its eyes in your builder",
    "outside-git": "Checked that your idea folder has no save history (git) of its own",
    "product": "Made a folder named product, inside this folder, with its own save history (git)",
    "name": "Put your name and email on every save of your product",
    "expo-app": "Made the Expo app in your product folder, with your name on its first save",
    "gitignore": "Saves leave out secret files and installed packages, from the first save",
    "expo-gitignore": "Saves leave out secret files too, added straight away as the second save",
    "rules": "Build's rules for every builder tool, in your product folder",
    "first-save": "Made the first save (commit)",
    "npm-install": "Installed the app's packages in your product folder",
    "form": "Made the sign-up form other people can reach, and linked it",
    "key": "Your key file is ready, and saves leave it out (Build checked the file, never what is in it)",
    "server": "Added the tiny local server, the only part that talks to the AI model",
    "hello": "Wrote the hello screen",
    "dev-mode": "Turned on Developer mode in Chrome and loaded your product folder into it",
    "launch": "Told the Code tab how to start your app on its port",
    "start": "Started the app on localhost",
    "eyes-check": "The eyes check",
}
EYES_CHECK_LABELS = {"passed": "Claude opened the hello screen itself and read its heading back",
                     "failed": "Claude's eyes failed both ways, so you read the hello screen's heading yourself",
                     "": "The eyes check (not done yet)"}
AI_MODES = ["sample answers", "by hand", "live"]
FORM_HOSTS = ["tally.so", "forms.gle", "docs.google.com/forms"]
HELLO_MARK = "Build hello screen"
HELLO_WORDS = ["amber", "anchor", "apple", "arrow", "bamboo", "basil", "beacon", "birch", "bramble", "breeze", "candle",
               "canyon", "cedar", "cherry", "cinder", "clover", "comet", "copper", "coral", "cotton", "crane", "daisy",
               "delta", "ember", "falcon", "fern", "flint", "garnet", "ginger", "harbor", "hazel", "heron", "indigo",
               "island", "jasper", "juniper", "kettle", "lantern", "lemon", "lilac", "maple", "marble", "meadow",
               "mint", "nectar", "olive", "orchid", "otter", "pebble", "pepper", "pine", "plum", "quartz", "raven",
               "river", "saffron", "sage", "willow", "summit", "thistle", "tulip", "velvet", "walnut", "zephyr"]
EYES_NOTE = "build-work/eyes.json"
LAUNCH_JSON = ".claude/launch.json"
MARKER = "__BUILD_DATA__"
LOCK_FILE = "build-lock.json"
PROBLEM_NOTE = "Interview counts show only for pains that come from an assumption."
PAGE_DATA = re.compile(r'<script id="build-data" type="application/json">(.*?)</script>', re.S)

# ---------------------------------------------------------------------------
# Every refusal, with the id and text that shared/data.md lists under
# "The renderer refuses". check_package.py compares the two exactly.
# ---------------------------------------------------------------------------
# The words that start the app in the student's own terminal (fix list r10 A2): --address prints them when nothing
# answers, and setup-guide.md quotes them with <command> (tests/check_package.py compares), so they are worded once.
START_WORDS = ("Open a new {terminal} window. Type `{cd} ` with a space, drag your idea folder onto the window, press "
               "Enter, then paste this and press Enter: `{command}`. Leave that window open, and say when it's running.")
# Two things to run (a phone app with a live key): the same words once, with a window for each command (fix list r11 A3).
START_WORDS_TWO = ("Open two new {terminal} windows. In each, type `{cd} ` with a space, drag your idea folder onto the "
                   "window and press Enter. Then paste one command in each and press Enter. Window 1, {what1}: "
                   "`{command1}`. Window 2, {what2}: `{command2}`. Leave both windows open, and say when both are running.")
# This laptop's own words (the page script runs on the student's laptop): where the terminal is, and how it changes folder
# (on Windows cd /d, so it can change drive too).
START_ON = {True: {"terminal": "Command Prompt (from Start)", "cd": "cd /d"},
            False: {"terminal": "terminal (on a Mac: Terminal, from Spotlight)", "cd": "cd"}}
# Two rules' texts are written from the constants their checks use (fix list r10 C4), so a text can't say less than the
# check does: the waiting line a report pass is saved under (rule S4), and the saves the product marker is read on (Y7).
REPORT_WAITING = "Type exactly what the screen shows for %s."
MARKER_SAVES = "every save that adds a new pass of a Make step or fix while Make runs, and Make or Check done"
# The honest way out of a refusal. Why: the only instruction used to be "fix the data and run again". When honest data
# couldn't pass (a rule wrong for this student's case), Claude had nowhere honest to go: it looped, or bent a fact to
# fit. Twelve review rounds each found two to six such cases, every time in a rule nobody had suspected, so they can't
# all be found in advance. These lines print under every refusal, so a wrong refusal costs one part of the page and
# never the student's hour.
WAY_OUT = ["If honest data still can't pass after two tries, don't change a fact to make it fit.",
           "Tell the student in one line what Build won't record and why, then carry on with the rest of this step.",
           "That part of the page stays as it is."]
WAY_OUT_DUE = []  # filled when this run refused something by a rule; main() then prints WAY_OUT as the very last line

REFUSALS = {
    "F1": "A required field is missing, at the top level or inside any section or list entry.",
    "F2": "An unknown field, at the top level or inside any section or list entry.",
    "F3": "A value of the wrong type: text, list, object, whole number, number, true/false, or null where the format allows it.",
    "F4": "A value that is not one of its allowed values.",
    "F5": "A date that is not a real date written YYYY-MM-DD.",
    "F6": "A broken character that can't be saved as text, or a control character other than a line break or a tab.",
    "F7": "A kit_version not written as three numbers, such as 0.1.2.",
    "F9": "A build.json started with a kit before 0.3.2 (test runs only): this kit can't carry it on, so the student is offered a start over, which keeps the old files as build-old copies.",
    "F8": "Ids not numbered in order from 1 (PN1, PN2 for pains; R1, R2 for raw options; O1, O2, O3; M1, M2, M3; AC1, AC2 for criteria), or build steps and check rounds not numbered 1, 2, 3 in order.",
    "S1": "A step that has left not_run while what it needs is not done: Solution needs the start, MVBP needs Solution, Brief needs MVBP, Build steps need Brief, Setup needs Build steps (a done Setup stays done while a redo runs Build steps again), Make needs Build steps and Setup (Make stays where it is while Setup runs again, a re-run or an eyes check done again), Check needs Make (a check stays running or done while Make fixes a gap its last round found).",
    "S2": "A step that is not_run whose section is not exactly as in the starting file. Allowed: setup.tool alone, saved before Setup runs, and brief.look, saved whenever the student gives it. Also refused: repo filled in while Setup has not run, or the later list filled in while MVBP has not run.",
    "S3": "waiting_on_student empty while the start, Solution, MVBP, Brief or Build steps is running (Setup may run with it empty while Claude works through its actions, and the page then shows nothing waiting on the student), filled while no step is running, or saying script or naming a file path (the student reads it on the status card).",
    "S4": "A step marked done, or a brief or build steps approved, in a save whose page before it didn't have that step running with waiting_on_student filled (for Setup, which ends with Claude's own eyes check, running is enough): every student decision is a stop, saved before it is asked (compared with the build.html this build would replace). A Make step or fix newly passed on the student's report (evidence of kind student saw) is that report's answer: the page before it has Make running with waiting_on_student exactly \"" + REPORT_WAITING % "step <n>" + "\" (for a fix, \"fix <n>\", its place in make.fixes from 1), that step's or fix's own question, never another open line.",
    "S5": "The pick or the picked option (its form above all) changed while Solution stays done, Solution changed once MVBP has started, or MVBP changed (all but its conditions) once Brief has started, against the build.html this build would replace. A pick is frozen once the next step starts; a redo that sets the next step back to not run may change it.",
    "S6": "A decision saved without the stop that showed it, against the build.html this build would replace, whose step must be running with waiting_on_student filled and hold exactly what was decided on: the target pain only after the pains were saved; the option only after the 3 options were saved; the candidate only after the candidates were saved; the AI mode only after the picked candidate was saved; counting before Launch only after the mark with that date was saved; the locked mark only after that same mark and ask were saved as a draft; the viewers only after the mark was locked; the brief's approval only after that same brief was saved with no open question; the build steps' approval only after those same steps were saved; a cut in Make, and check.decision, only after a save waiting on the student.",
    "A1": "A start from Discover with no discovery.json next to build.json, or one that can't be read as Discover data; or a skip start (--start skip) made while a discovery.json is next to build.json.",
    "A2": "A start from Discover with discovery.read_on or discovery.discovery_updated not a date, discovery.idea empty, the questions section filled in, or the start still running once the mode is chosen or another step has started.",
    "A3": "A start from the student's answers (the skip path, or the 5 questions of a folder Build 0.3 started) with answers not numbered from 1 in order, an empty answer, more answers than its questions or fewer once the start is done (3 in questions.answers on the skip path, the name and the look going in first_look; 5 for the 5 questions), a split of answer 1 whose parts are not word for word in it (or both empty once the start is done) for the 5 questions, a split filled in on the skip path, or the discovery section filled in.",
    "A4": "mode empty once the start is done.",
    "A5": "The product kind, asked first: a start from Build 0.5.0 on without a kind (app, website, agent or physical product), or started from the 5 questions (Build 0.3's start, replaced by the skip path); a kind changed after it was saved; or a kind or a first look in a build.json an earlier Build started.",
    "A6": "The first look: the start done, or a later step started, before first_look holds the name (the student's answer word for word), the look (their answer word for word, and the chosen look) and the sketch the kind needs (a website: a headline, 1 to 3 lines and a button; an app: a headline and 1 to 4 lines; an agent: a sample exchange of 2 to 4 lines, a person first, then the agent; a physical product: a headline and the shape of the 3D mockup). Also refused at any save: suggested names that aren't 3 different ones; looks to pick from that aren't exactly 2, without the student's three words for the feel, or a pick that isn't one of them, word for word; a look without its name and type style, with a colour not written #rrggbb, or that can't be read (the text on the background below 4.5 to 1, the accent below 3 to 1).",
    "C1": "A citation of a kind not allowed where it is: Discover citations in a start from the student's answers (the skip path or the 5 questions); an answer citation in a start from Discover; unknown outside a restated part, an option criterion or the assumption a candidate tests; a use citation outside a condition; a pain basis that is not an assumption, a Find problems problem, a group or an answer; a need whose source is not an assumption or an answer.",
    "C2": "A citation whose interview, assumption, problem, group, idea part or answer number isn't there.",
    "C3": "A cited quote that is not word for word one of that interview's facts, one of its things raised on their own, a web item on that assumption, an item on that problem, or part of that answer.",
    "C4": "A citation of a web or Find problems item that wasn't counted (web items must be counted for or against).",
    "C5": "An unknown citation on text that doesn't say what is unknown (alone, the text is exactly unknown; with other citations, the text says which part is unknown or not known, so it is more than the word unknown), text that is exactly unknown without the unknown citation alone, or an AI guess citation with empty text.",
    "C6": "A restated part or an option criterion with no citation.",
    "W1": "A verdict word in AI-written text, by two word classes chosen by field. Verdicts on the idea are refused in every AI-written field: validated, proven, good idea, good ideas, great idea, great ideas, bad idea, bad ideas, worth building, promising, should build, the one to build. Ranking and recommending words are refused too in the text about the idea (the names of raw options, options and candidates, the candidates' flow and cuts, every field of the brief but its screen words and its end-to-end check, the comparison text, the log and the rest): winner, winners, best, strongest, recommend, recommends, recommended, recommending, clearly the, top choice, top pick, ranked, ranking, ranked first, first choice, obvious choice, right choice, better than, worse than, stronger than, weaker than, should go with, should pick, should choose, you should. The product's own copy takes only the verdicts on the idea, so \"Best match for your budget\" or \"Recommended for you\" passes there: the brief's screen words (shows) and its end-to-end check (a check the student runs, as a build step's check is), the ask and the message after the click, the build steps, Make's and Check's records and the later list. The brief's screen words, once they pass in their own field, are taken out wherever else they appear, quoted or not. The lists are backstops (Known limits).",
    "W2": "Method or tool jargon in AI-written text, the brief's screen words included: RICE or ICE in capitals; MVP in any letter case, with or without dots (M.V.P.); minimum viable product, Kano, fake door, painted door or smoke test in any letter case; MCP in capitals (a browser tool goes by its plain name, such as the Playwright browser tool). Those scores never decide, and the student gets plain words.",
    "W3": "An em dash or a dash look-alike in AI-written text: U+2014, U+2015, U+2E3A, U+2E3B, U+FE58, U+FF0D, or two hyphens with a space on each side.",
    "W4": "A sentence of 25 words or more in AI-written text. The words of an open clarification marker in brackets don't count, and a quote in double quotes counts as one word.",
    "W5": "A word in AI-written text that mixes Latin letters with Cyrillic or Greek ones (a look-alike letter, such as a Cyrillic е inside an English word).",
    "O1": "A pain whose score or AI score is not a whole number from 1 to 10, with no basis, or with a basis that is an assumption not of kind problem (a today assumption is a workaround: context, never a pain), or a group that isn't a new problem.",
    "O2": "The same basis on two pains, two pains with the same statement, or an assumption on one pain and the Find problems problem with the same statement on another: merge them into one pain.",
    "O3": "More than one target pain, or Solution done without exactly one.",
    "O4": "Options shown before a target pain is picked, or Solution done with a restated part (user, workaround, where, how often) empty.",
    "O5": "Options shown from fewer than 8 raw options (near-duplicates, and raw options with the same name, count once), fewer than 5 forms, or none that isn't software (service or concierge, content or community).",
    "O6": "Options shown that are not exactly 3.",
    "O7": "An option that is not the student's own idea without a shortlisted raw option it came from; a shortlisted raw option that no option uses, or that two use; more than one own idea; or an own idea with a raw option.",
    "O8": "An option with an empty name, what, cheapest test before building or by-hand version, or a criterion with empty text.",
    "O9": "In a start from Discover, an option whose riskiest-assumption criterion cites no assumption. When no assumption covers the target pain, a citation of the target itself counts instead (the finding raised on its own, or, when the Discover page holds no assumptions at all, the target's Find problems problem), and so does an AI guess.",
    "O10": "A marketplace option without its narrow first market and which side comes first.",
    "O11": "Solution done without the student's pick naming one of the 3 options and their why, a why with no word in it or that only says they don't know (I don't know, not sure, no idea, idk, dunno), or a pick naming no option.",
    "O12": "Options shown while a future assumption, or the first answer, names a product with no need written for it. Product words: app, apps, application, platform, website, web site, software, tool, tools, chatbot, bot, extension, plugin, plug-in, marketplace, dashboard, device, a service that, a service to.",
    "O13": "A rehearsal not labelled exactly simulated, or without a question to ask a real person.",
    "M1": "Candidates shown that are not 2 or 3.",
    "M2": "A candidate whose feature is empty or whose flow has fewer than 2 steps a person goes through.",
    "M3": "A candidate that cites no evidence.",
    "M4": "A candidate without the assumption it tests (in a start from Discover, citing an assumption, or the target itself or an AI guess as rule O9 allows), or one that no build can test with no test without a build.",
    "M5": "A candidate with an empty build effort or value-proof line, or both lines the same.",
    "M6": "A candidate whose type doesn't match its risk: demand or paying takes a fake door, pre-order or concierge; quality or trust takes the real feature or Wizard of Oz.",
    "M7": "MVBP done without the student's pick naming a candidate and their why, a why with no word in it or that only says they don't know (I don't know, not sure, no idea, idk, dunno), a pick naming no candidate, the picked candidate not marked as fitting in the class build time, or a picked candidate that no build can test once Brief or a later step has started.",
    "M8": "A cut from the picked candidate missing from the later list.",
    "M9": "MVBP done without an ask from the signal ladder; an ask whose strength isn't the ladder's text for its rung (the rung says what kind of act the ask is; its own words are never matched against a list of verbs, so \"Save this plan\" on a button is an honest ask); an ask that is a compliment or a reaction by its rung, or holds an emoji or a symbol (an ask names an act in words); or an ask that takes money in Session 2. The ask's own words are read for nothing else (a reaction asked for in words is published, Known limits).",
    "M10": "A picked candidate of type fake door or pre-order, or an ask on a money rung (small refundable deposit, pre-order, paid pilot, real purchase), without an honest message for after the click: one that says it isn't there yet (isn't, aren't, is not, are not or not, then any one word, then yet; or not built; or comes in Session 3); or a message that also says the action happened (has been, have been, was sent, is on its way, successfully, confirmed). Also refused: an ask or a message after the click that promises what Session 2 never does, as rule B10 reads it (an ask never promises what doesn't happen).",
    "M11": "MVBP done with a condition not marked met or not yet, or without a line on what would meet it; pays marked met; or value or feedback marked met with anything but use citations, or with a use citation whose act (did) doesn't fit (value: finished the core flow or came back and used it again; feedback: any success-mark act), whose date is before the first check round or after today, or whose who names someone close to the student (the viewer warning's words). Discover's interview facts come from before the MVBP and never meet them.",
    "M12": "MVBP done without the planned viewers and their kind.",
    "M13": "A success mark with no denominator once it is set or locked: out_of not a whole number of at least 1, threshold not a whole number from 1 to out_of, the metric or the date empty, or a date not after locked_on (or after updated, while it isn't locked).",
    "M14": "A success mark without an act from the list, or with an act that doesn't fit the ask's rung: clicked the button for what isn't built yet (fake door click), gave an email to join the list (waitlist or email signup), booked a time (booking a call), introduced someone they work with (intro to a boss or peer), signed a letter of intent (letter of intent), placed a pre-order (pre-order, small refundable deposit), paid a deposit (small refundable deposit), paid (paid pilot, real purchase); finished the core flow and came back and used it again fit any rung. As a backstop, a metric description that counts saying or liking: say, says, said, saying, would, like, likes, liked, love, loves, loved, rate, rates, rated, at its start or right after to, and, or, they, who, would, will or then; or rating, ratings, star, stars, thumbs, thumb, feedback score, interested, compliment, compliments, reaction, reactions, positive feedback, upvote, upvotes, excited anywhere in it.",
    "M15": "MVBP done without a locked success mark; a locked copy without locked_on; locked_on after updated or after today, or before the Build was created or before MVBP's first log entry; or a success mark that differs from its locked copy (it can't change after locking).",
    "M16": "A locked success mark or ask rung that differs from the one in the build.html this build would replace, or a build.html from a Build started on another date (keep it as build-old first).",
    "M17": "A candidate with an AI part (ai_part true) and no use case from the live AI table (ai_use), or a use case on a candidate with no AI part; a picked candidate with an AI part and no AI mode, or an AI mode on a pick with no AI part; or live on a candidate whose risk isn't quality (a live model only when the AI's answers are the riskiest thing to test), whose use case the table doesn't offer live for, or whose form is an extension (the key would end up inside it). Sample answers and by hand need no key and no account.",
    "M18": "A success mark dated on or before Launch (the date the renderer holds in LAUNCH_DATE and prints) without mvbp.count_before_launch true (a drafted mark may wait for that question with MVBP's stop open; a locked one never), the student's yes to counting before Launch through a form other people can reach; a mark dated on or before Launch whose act a form can't record (a form records only: gave an email to join the list, booked a time, placed a pre-order), so the date moves after Launch or the act changes; a mark counted through a form whose metric doesn't name its act in the ladder's words for it (an email: email, e-mail, sign up or join; a booking: book, booking, schedule, call or time; a pre-order: pre-order, preorder, order, reserve or deposit); or count_before_launch true with a mark dated after Launch. --lock mark refuses all four.",
    "M19": "A candidate whose form (page, phone app, extension or page + 3D model) doesn't fit what the student is building. The product kind decides first: a website takes a page; an agent a page with an AI part (ai_part true); a physical product a page + 3D model, whatever option was picked. An app, or a folder an earlier Build started with no kind, takes what fits the picked option's form: a page fits any option but a physical product; a phone app only a mobile app; an extension only a browser extension; a page + 3D model only a physical product, which takes nothing else. The kit comes from the picked candidate's form.",
    "N1": "No build-lock.json next to build.json (--start writes it, and the page script keeps it); a build-lock.json that can't be read, has the wrong fields, comes from a Build started on another date, or holds an empty mark; a locked success mark, or MVBP done, while build-lock.json holds no mark; or a --lock or --redo that can't be done from this state (the part already written with other content, its step not done, or a redo while a restart after two failed fixes is pending).",
    "N2": "A success mark in build.json (mvbp.success_mark, mvbp.locked or brief.success_mark) that differs from the mark in build-lock.json, an ask rung that differs from the locked rung, picks (the option and its form, the candidate, its form and its AI use case, the AI mode, counting before Launch) that differ from the ones locked with the mark, or a build-lock.json mark while build.json has none.",
    "N3": "Brief done, or Build steps started, without the approved brief in build-lock.json; or criteria (ids, when, then and the screen words) or brief text (user, job, core flow, out of scope, the end-to-end check) that differ from that snapshot, including a criterion removed or added.",
    "N4": "Build steps done, or Make started, without the approved build steps in build-lock.json; or build steps whose number, phase, change, files, criteria, check, minutes or on-screen mark differ from that snapshot, or a stack, counting line, sample-data mark or run kit that differs from it.",
    "N5": "A snapshot in build-lock.json while its step is not done; or a history entry whose kept file isn't next to build.json, doesn't hold the full snapshot it replaced, or doesn't keep the check rounds and Make (when the redo happens, they must be what the page it replaces showed).",
    "N6": "A file Build writes that differs both from what this build writes and from what the page it replaces recorded, so it was edited by hand: product/BRIEF.md, product/STEPS.md, product/CHECK.md, product/CLAUDE.md (exactly @AGENTS.md), Build's marked section of product/AGENTS.md, build-work/check-input.md, or the copies waiting in build-work/product-files/ (cleared once product/ exists). Also refused: more than one marked Build section in product/AGENTS.md, its marker lines removed once Build wrote them, or a line of Build's section outside the markers. The renderer writes these files itself, every time (a missing one is written again); never write them by hand.",
    "N7": "Approved criteria, brief text or checks that differ from the ones in the build.html this build would replace. They change only through the redo path (--redo), which keeps the old ones in a kept file and clears them first, so the steps after them go back to not run.",
    "N8": "A build-lock.json with no receipt, at any stage: only --start writes a lock, and it holds its first receipt from that same run. build.html missing or unreadable while build-lock.json holds the receipt of a page the page script wrote, or a build.html whose receipt isn't the last one in build-lock.json (an older copy put back, or either file replaced): every comparison with the page it replaces needs that page. Each receipt holds the digests of build.json as saved, of the data the page embeds and of build-lock.json as saved, so also refused: a page whose own data no longer matches its receipt, or a build-lock.json changed by hand since (its dropped rounds included). Every receipt product/'s saves hold (product/.build-receipt.json, in product/'s history and in each old history kept next to build.json, whatever its date) is compared: a build-lock.json older than one of them is refused. Once product/'s first save is recorded, product/'s latest save holds this Build's receipt, and its first save (on the Phone app kit, the first or the second) holds one of this Build or of an earlier Build kept when the student started over, so a history started again carries it. From Setup on (once product/ is a git repo), Build's own mark in product/'s git (refs/build/receipt) is written first by every run and holds that run's receipt: a build-lock.json whose receipt isn't the mark's own, or the one the mark follows when a run stopped before writing its files, is refused (a build.json and lock edited by hand with a receipt worked out again, or older ones put back), and so is a missing mark. The mark also holds what the state locks (the digest of each locked part, of each recorded check round, the dropped rounds and the redo history, and the counters): a run that would change a locked part outside --lock or --redo, remove, change or add a round outside --record, or lower a counter is refused, whatever the files say. --rebuild-page writes the page again from build.json, only when build.json is exactly the state that receipt holds and product/'s saves don't hold a later one.",
    "N9": "An instruction file in product/ besides product/AGENTS.md and product/CLAUDE.md, which every builder reads, or, from Setup on, in the idea folder besides its own top-level AGENTS.md and a top-level CLAUDE.md that holds exactly @AGENTS.md (as product/'s does), which every chat opened there reads, the checker's too: CLAUDE.local.md, AGENTS.override.md, GEMINI.md, .cursorrules, .windsurfrules or copilot-instructions.md anywhere, a CLAUDE.md or AGENTS.md in a folder below (Build's own kit templates aside, known by their content wherever they sit, never an edited copy), a file under a .claude/rules, .cursor/rules or .github/instructions folder, or any file in a .claude folder at the top but its settings (settings.json, settings.local.json, and in the idea folder Build's launch.json): CLAUDE.md, commands, agents and skills there are refused. From Setup on, also a CLAUDE.md, CLAUDE.local.md, AGENTS.md, AGENTS.override.md or GEMINI.md in a folder above the idea folder, up to the home folder (or the drive's root when the idea folder isn't inside it). A rule of your own goes in product/AGENTS.md, outside Build's section, or in the idea folder's AGENTS.md.",
    "B1": "Brief done with the user, job, core flow or end-to-end check empty, no out-of-scope item, or the end-to-end check not set to browser or phone.",
    "B2": "Criteria that are not 3 to 7 once written or once Brief is done, a criterion with an empty when or then, a when that starts with When or holds then (write and), or a then that starts with then: the page adds those words. Or screen words (shows) of more than one line, in a brief still being drafted: shows is one line, exactly as the screen has it, and anything else the screen has is said in then.",
    "B3": "A vague word in a criterion's when or then with no number in it (digits, or a number word such as two or twenty): easy, easily, intuitive, user-friendly, user friendly, nice, nicely, beautiful, seamless, seamlessly, smooth, smoothly, fast, quick, quickly, simple, clean, modern, good, great, better, properly, correctly, appropriate, appropriately, efficient, efficiently. The screen words (shows) are exempt.",
    "B4": "Brief done, or Build steps started, with a question still in brief.open_questions or a clarification without the student's answer; brief.approved_by_student true while a question is open; or, as a backstop, a clarification marker in the brief's text: the kit's own needs clarification (or clarification needed, to be clarified) anywhere, in any letter case, with spaces, hyphens, underscores or nothing between the words; and, inside brackets of any kind, any word starting clarif, to confirm, TODO, TBD, ??? or open question. Placeholders such as [an email] are not markers.",
    "B5": "Brief done without the student's approval.",
    "B6": "Brief done with a success mark that is not the locked mark.",
    "B7": "A brief over 500 words (one page).",
    "B8": "A framework name in the brief or its success mark: RICE, ICE and EARS in capitals; MVBP, MVP, JTBD, minimum viable product, minimum viable business product, jobs to be done, Kano, Lean Canvas, Opportunity Solution Tree, Value Proposition Canvas, Disciplined Entrepreneurship, Wizard of Oz and fake door in any letter case.",
    "B10": "Screen words (a criterion's shows) that promise what Session 2 never does: sending the person something (we'll send, we'll email, email you, you'll get), a reminder or a notification, or a charge (charge you, will be charged), in a clause that doesn't say it won't happen (no, not, never, nothing, a word ending in n't, or not built yet). With the counting add-on a form keeps the person's contact, so sending and reminders are allowed then; a charge never. A backstop (Known limits).",
    "B9": "A file name or a stack name in the brief. File names end in .js, .jsx, .ts, .tsx, .mjs, .html, .htm, .css, .json, .py, .md, .vue, .svelte, .swift, .kt. Stack names, in the letter case shown: React, React Native, Expo, Expo Go, Next.js, Node, Node.js, Vite, HTML, CSS, JavaScript, TypeScript, Python, Flask, Django, Vue, Svelte, Tailwind, Firebase, Supabase, SQL, SQLite, Postgres, MongoDB, localStorage, npm, Playwright.",
    "B11": "A criterion's declared limit (limits) with an empty what, two limits of one criterion with the same what, a value that isn't a number the criterion's when, then or screen words name (in digits, whatever unit is set against them, as \"10MB\", \"30s\", \"the 10th\" or \"$80\", or in words, as \"thirty\"), a value that is no finite number (NaN, Infinity), or a step that isn't above 0 on a typed limit with the value a whole number of steps. A limit is declared, approved and locked with its criterion: typed (a number the person types into a box, tried one step below, at the value and one step above; its step is the smallest change the box takes, 1 for whole dollars or 0.01 for cents, else one unit of the value's last decimal place), time (a time limit, timed) or count (a fixed count or price on the screen, never tried). The page script never reads a limit out of a criterion's words.",
    "B12": "Double-quoted words in a criterion's when or then, while the brief is drafted, that aren't its screen words (shows) or a part of them. Quotes there read as words the screen shows, so a checker grades them literally: say anything else in plain words, with no quotes. The student's own words are kept, word for word, in clarifications (answer).",
    "T1": "More than 8 build steps, or none once Build steps are done.",
    "T2": "Build steps out of order: setup, then foundation, then the core flow, then polish.",
    "T3": "Nothing on screen by step 2.",
    "T4": "A build step with an empty change or check, no criterion (step 1, the hello screen, serves none), or a criterion that isn't in the brief.",
    "T5": "A check that takes 2 minutes or more (check_minutes must be above 0 and under 2).",
    "T6": "A criterion that no build step serves, once Build steps are done.",
    "T7": "Building login, payments or keys, named in the stack, the counting line or a build step: log in, sign in (and logs in, logged in, login, signin and the like), password, OAuth, SSO (single sign-on, sign-on), checkout, charge, charges, charged (not in charge, not of charge), card number, API key, secret key (spaces between the parts of a word are optional). A word is allowed only when the clause says it isn't there: no, not, never, without, none, nor or a word ending in n't comes right before it, with only a, an, any, the, real, or, and, another of these words, or one word just before or or and, in between (a comma breaks it), or the rest of the clause says it isn't built, taken or needed yet, or that it comes in Session 3 or Launch. A clause ends at . ; : ! or ? before a space, at but, or at a line break. Also refused: Build steps done without sample_data_only true. With the live AI key add-on, API key and secret key are allowed (the key lives only in product/.env). A backstop: the scan of product/ (rule V7) is the real check.",
    "T8": "Build steps done without the student's approval.",
    "T9": "The Phone app kit with a stack that doesn't name React Native and Expo.",
    "T10": "A build step ticked done whose Make step hasn't passed its check, or a Make step done whose build step isn't ticked.",
    "T11": "Build steps done without the counting line; with the counting add-on (a locked mark dated on or before Launch), a counting line that doesn't name the form (Tally or Google Forms) or says counting starts in Session 3 or Launch; without it, a counting line that doesn't say counting starts in Session 3 or Launch.",
    "T12": "The Phone app kit with build steps that name file paths: a file name with a code extension, or a path through a code folder (src/, app/, components/, screens/, assets/, lib/, pages/, hooks/, constants/, utils/, ./ or ../), in a step's files, change or check. Expo makes the files when the app is created, so the steps name screens.",
    "T13": "A build step's check that opens the app as a file (file://, double-click, or an .html file named with no localhost address): the app is always opened on localhost, or, for an extension, inside Chrome.",
    "T14": "Build steps done with a criterion whose screen words (shows) no step that serves it names in its check, word for word (letter case and punctuation aside): the step that shows them says so, so its evidence holds them.",
    "R1": "A run kit or add-ons in build_steps.kit that differ from the tree's pick: the kit comes from the picked candidate's form (Page for a page, Phone app for a phone app, Extension for an extension, Page + 3D model for a page + 3D model), with Live AI key when the AI mode is live and Counting before Launch when the locked mark is dated on or before Launch. The same inputs always give the same kit.",
    "R2": "Build step 1 that isn't the hello screen step --kit prints for the kit: its phase, change, files, criteria (none), check and on-screen mark exactly.",
    "R3": "Setup actions that aren't exactly this kit's, in its order (--kit prints them, for the kit, its add-ons and the builder tool): an unknown action, one twice, one out of order, or Setup done with one missing. GitHub, hosting, domains and payments are ship setup, in Session 3.",
    "R4": "Setup done in the Code tab, for a kit that runs on a port, without .claude/launch.json in the idea folder holding a configuration that runs the kit's command on its port.",
    "R5": "With the counting add-on, Setup done without the form link (an https link on tally.so, forms.gle or docs.google.com/forms); or a form link without the add-on.",
    "R6": "With the live AI key add-on, Setup done without product/server.js, without the file product/.env (its content is never read), with product/.env tracked by git or not ignored by it, or with any other file named .env-something in product/ but .env.example (a key saved as .env.txt never reaches the server).",
    "R7": "Setup running or done while the builder tool is Cowork, or unknown once any setup action is recorded: run setup needs a builder on the student's laptop. The tool question may be saved, with Setup running, before it is asked.",
    "R8": "setup.port set to anything but empty (the kit's own port) or one of the 9 ports after the kit's own, or set on the Extension kit, which runs on no port. When another app holds the kit's address, --address names the next free port.",
    "R9": "--eyes-start writing the hello screen into a file of product/ that already holds other code (index.html for a page, the extension's manifest.json, popup.html or popup.js, or Expo's home screen and root page once they aren't Expo's own): an earlier build's page, for one. Starting over (--keep-old) moves the old product's own files to a kept folder next to build.json, product-old-<today>, and leaves product/ its save history and Build's rule files, so the new hello screen has a clean product/. Nothing is overwritten.",
    "P1":"In an answer, an email address or a phone number. In product-bound text (the brief, its success mark and screen words, the build steps, Make, Check and CHECK.md): an email address that isn't a test address (test addresses: example.com, example.org or example.net and names under them; names ending .test, .example or .invalid; or one letter on each side of the @ and of the dot, such as a@b.c, which no real domain has); an email written with [at] and [dot]; a phone number, known by its grouping (dates, times of day and web addresses aside; HTML character references decoded; groups of digits joined by spaces, one line break at most, and up to three marks, a mark being any punctuation or symbol by Unicode category, such as a hyphen, a minus sign, a dot, a middle dot or a slash; a comma, a currency sign or a plus sign ends the run): a plus sign or 00 followed by 8 to 15 digits (the first not 0), read as an international number whatever else it could be (privacy wins a tie: write \"25 million more visits\", never \"+25 000 000 visits\"), a North American number (3-3-4, 3-7 or 10 digits, with 1 before it or not), or a number with its national trunk 0 (10 or 11 digits, such as 020 7946 0958), written as digits, or 7 or more number words in a row (a comma joins only groups of two words or more, so single words in a list are no phone number; a ZIP+4 code, an ISBN, a part number or a version or tracking number has other groups, and a run with letters in it is a code). The page shows each one as \"[a phone number]\" exactly where this rule finds it; a run of 6 or more words copied from an interview's quotes or its who line in discovery.json (number words read as digits); or interview N, interviewee N, interview two, the second interview, or an interview id such as I2 in any letter case, pointing at a person.",
    "P2": "repo filled in with a folder other than product, no product/ folder next to build.json, product/ not its own git repo (git rev-parse --show-toplevel), git not able to run or giving any error but \"not a git repository\" (shown as git's own words: unknown is never \"not in git\"), or first_commit not product/'s root commit; or Setup done, or Make started, without repo filled in.",
    "P3": "The idea folder inside a git repo (git rev-parse --is-inside-work-tree there succeeds), so interviews/ and discovery.json could end up in a save, or git giving any error there but \"not a git repository\" (shown as git's own words: unknown is never \"not in git\"). Checked by git on every save once repo is filled in.",
    "P4": "product/'s first save without a .gitignore that makes git ignore .env, .env.local and node_modules (checked with git show and git check-ignore); for the Phone app kit, whose first save Expo makes, the second save may add it, with no .env file in the first. Also a .env file git tracks. A .env.example whose every line is empty after its = (or a comment) is not a key file.",
    "P5": "product/ holding Discover's or Build's files or a person's details, in what git tracks and in files it doesn't ignore, or in any save of its whole history (every commit git can reach, by file name and by what each save added): interviews/, discovery*.json or discovery*.html, build.json, build.html, build-lock files, build-work/, a .env file (in the history), a JSON file shaped like Discover's (assumptions and interviews), 6 or more words copied from an interview, an email address that isn't a test address, a phone number (by its grouping, as rule P1 reads it, in prose files and in the text inside quotes in code and data), or a known key format (rule V9), each format tested against the whole file as that save holds it; and in every save's message and every annotated tag's message, a known key format, a phone number or 6 words from an interview. History is never rewritten: product/ starts again from its files as they are now, with a new first save.",
    "P6": "A git remote in product/ (git remote names one): saves stay on this laptop in Session 2, and GitHub is Session 3, Launch.",
    "U1": "A setup action that is empty, or without its one line on why (one sentence, under 25 words).",
    "U2": "Setup done without the builder tool or any action.",
    "Y1": "Setup done, or Make started, without the eyes check recorded: setup.eyes.state passed (Claude read the hello screen itself) or failed (both ways for this builder failed, so the student reports what the screen shows). While an eyes check done again (--eyes-recheck) is open, Make stays where it was, paused: nothing new is recorded in Make or Check (rule Y4), and --check-start waits for the eyes.",
    "Y2": "An eyes check that doesn't fit this builder and kit: passed with eyes that are neither the standard nor the fallback --kit prints, or with the fallback while the standard's failure isn't written; failed without the standard's failure and the fallback's (none is needed when the fallback is a student report), or with used not a student report.",
    "Y3": "A recorded eyes check whose heading isn't the heading of the screen the last note asked for, word for word (letter case and punctuation aside), by the note --eyes-start or --eyes-recheck wrote (build-work/eyes.json); or with no note, a note for another kit or another port, or an empty heading once Setup is done or nobody is being asked for it (a failed check may be saved before the student types the heading).",
    "Y4": "Make or Check evidence that doesn't fit the eyes check, for each Make step or fix not done on the page this build would replace and each check round it didn't show: once it passed, only Claude's own look (browser or screenshot; output only for a secret or package fix) and rounds run as browser (Claude looked); once it failed, only the student's report (student saw; output for a secret or package fix) and rounds run as browser (student report); while the eyes check is being done again, none, and nothing else new in Make or Check either (a step, a fix, a stop, a restart, a round, a decision or a later entry), against the page this build would replace. Make step 1's evidence holds the hello screen's heading, the first one the note asked for.",
    "Y5": "A student's report that is a bare yes or no, under 4 words (unless it is exactly the screen words of a test it reports on: a check round's test, or a criterion the step or fix serves), only claim words (yes, no, I, see, saw, it, works, fine and the like), the same words as another step, fix, check result in the same round or the phone check (a fix may repeat the words of a step that serves the criterion it fixes, or of an earlier fix of that criterion: a regression shows that same screen; and results in one round may share the answer to one check step that covers their criteria, as the checker's file lists them: one report per screen state), 6 or more words in a row from the check it answers (the step's check, or the round's check steps), or a web address (http:// or https://, localhost, www., or a machine's address in numbers such as 127.0.0.1:8081): the student types exactly what the screen shows.",
    "Y6": "A phone check recorded on a kit that isn't the Phone app, before Check is done with nothing left to fix, or without the student's own words for what the phone showed (the page marks it student-reported).",
    "Y7": "An eyes check recorded (in the save that records it), on a kit with an address, without the note --address writes when the page script itself found this product at the app's address (build-work/address.json, for the build id and the port the eyes note holds); or, in " + MARKER_SAVES + ", a page in product/ that doesn't carry the product marker on the Page kits (the meta tag build-id with this build's id), or the app's root page without it on the Phone app kit (src/app/+html.tsx). Another app on the address is never looked at as this one.",
    "Y8": "setup.tool, setup.port or setup.eyes changed against the page this build would replace once that page had the eyes check recorded, outside --eyes-recheck: the eyes are switched only by checking them again, with a new note and a log line, never by a silent switch to failed or to a student report.",
    "K1": "Make started without a locked success mark.",
    "K2": "A Make step that is not in the build steps, whose check is not the build step's check word for word, or that started without saying what done means.",
    "K3": "Make steps not numbered 1, 2, 3 in order, a step started before the one before it is done or cut, or more than one step running.",
    "K4": "A Make step or fix done without its check passed, its evidence, or a commit; or a fix for bad input done without the student's answer to what the page should say (student_answer).",
    "K5": "More failed fixes than two in a session (failed_fixes above 2 for each restart, plus 2), or two in a session without stopping and going back to the last good commit: the commit recorded for the last step or fix that is done (its tick is in that commit).",
    "K6": "A Make step cut without a later entry from Make, kind cut, decided by the student, for that step.",
    "K7": "Make done with a build step that is not done or cut, or a fix that is not done.",
    "K8": "A fix that names a check round that isn't there, or a gap that round didn't find: a criterion that failed, a secret it found, a package it found missing or not allowed, or bad input the app accepted.",
    "K9": "A step or fix stopped after two failed fixes without make.restart_needed true and a waiting line; or make.restart_needed true while Make isn't running, nothing is stopped after two failed fixes, or waiting_on_student is empty.",
    "K10": "A failed-fix count or a restart count lower than on the page this build would replace, a Make step or fix removed or no longer done, a done step's or fix's check, evidence, check result or commit changed, or restart_needed cleared without the restart counted (restarts up by one, failed_fixes kept): the counters only go up. A redo (Make back to the starting file, Make as it was kept in the redo file) never clears that stop.",
    "K11": "A Make step or fix newly done whose commit isn't a save in product/'s history, or changes no file of the product: a commit that is empty or touches only the files Build writes (STEPS.md, BRIEF.md, CHECK.md, AGENTS.md, CLAUDE.md, .build-receipt.json) builds nothing.",
    "K12": "A Make step or fix newly done with the commit of another step or fix: each change has its own save. The one exception: a step or fix the same change already did says so (same_change_as: for a step, the number of an earlier build step; for a fix, the number of an earlier fix of the same check round), the one it names done with a commit of its own, and holds that commit and its own look as evidence, making no new commit. Or same_change_as naming a step or fix that isn't earlier, isn't done, is of another round, borrows its commit itself, or has another commit.",
    "E1": "Make or Check evidence with an empty field.",
    "E2": "Evidence that backs a pass with only the builder's word: after symbols and emoji are taken out, nothing but claim words (done, works, work, worked, working, complete, completed, finished, passed, pass, passes, ok, okay, fine, good, great, right, correct, correctly, verified, tested, success, successful, successfully, expected, confirmed, perfect), filler words (it, it's, its, is, was, all, everything, the, this, that, step, a, and, as, yes, looks, look, now, has, been, fully, properly) and digits. Evidence on a failed check result is never refused for this. A backstop (Known limits).",
    "E3": "Evidence of kind output or browser that backs a pass by citing a builder or an AI, in its own words outside double quotes (what the page shows, quoted word for word, is never read as a claim): builder, Claude, ChatGPT, GPT, Codex, Copilot, an AI, the AI or LLM anywhere in it; Cursor, Gemini, agent, assistant, bot or model followed within four words by says, said, say, told, tells, reported, reports, claims, claimed, confirmed, confirms, verified, verifies, states, stated, thinks, marked or output; according to or per one of these; or marked done, marked as done, marked complete, marked as complete, was reported. The student's own words (student saw) are recorded as said. A backstop (Known limits).",
    "E4": "A screenshot that isn't a real image file under build-work/shots/: the path must end .png, .jpg, .jpeg or .webp, the file must be there, not empty, start with that kind's bytes (PNG, JPEG or WebP), and stay inside build-work/shots/ once links are followed. One image, by its contents, backs only one Make step, one fix or one check round.",
    "E5": "A pass that doesn't hold the screen words it rests on, word for word (letter case and punctuation aside), in browser or student saw evidence (a screenshot alone can't show them): a Make step newly done whose check names a criterion's screen words (shows), and a check result passing a criterion that has screen words.",
    "V1": "A check round whose results don't cover every criterion in the brief exactly once; or, in a round recorded now, a result whose tries don't hold one try, as data ({ limit, value, saw }), for each value of each typed limit its criterion declares (one below, the value and one above), or hold a try that names a limit the criterion doesn't declare as typed. Only the tries count: a number mentioned in what was done or seen is never a try. A criterion with no declared limit takes no tries.",
    "V2": "A check result whose evidence kind doesn't fit the round: browser (Claude looked) takes browser or screenshot; browser (student report) takes student saw. Or a round whose eyes don't fit how it ran: a round Claude looked at names the checker's own eyes (never a student report); a student-reported round names a student report.",
    "V3": "A check round where the code changed during the check (--record compares product/'s HEAD, status, stash list and HEAD history with what --check-start noted), build-work/check-input.md changed or was written again after --check-start, the round file is older than that note, or the round is the same as a dropped one (build-lock.json keeps the digest of every dropped round); a --check-start while the app's address doesn't show this product; or a round that didn't try both empty and bad input on the core flow (or say the flow takes no input). A dropped round runs again with the same number, from a new round file.",
    "V4": "A check round that didn't look for secrets in tracked files and in the history, check that every new package exists, and look for sample facts shown without a sample label right next to them (sample_facts).",
    "V6": "Check done with no round; after a last round with a failed criterion, bad input the app accepted or a sample fact without its label, Check done without the student's decision and their choice (check.next fix or none); check.next recheck without a failed criterion in the last round, after a round that wasn't a student report, with Check not running, or with a fix for that round (a reply that fixes some gaps and rechecks others is fix: the next round checks every criterion again); check.next fix with nothing to fix; a decision or choice left in place after a round with nothing to fix; or check.checker (new chat, the mark of a checker chat) while Check isn't running.",
    "V7": "Check done while the last round found a secret in tracked files, a package that doesn't exist or a library not allowed in Session 2; or Make or Check done while product/ uses one, by the renderer's scan of every dependency list in every package.json in product/ (names and npm: aliases), the imports and script tags in its code and HTML (.js, .jsx, .ts, .tsx, .mjs, .cjs, .mts, .cts, .html, .htm, .vue, .svelte, URL imports from esm.sh, esm.run, Skypack, unpkg, jsDelivr and jspm included) and its calls to AI APIs. The families: @firebase/, firebase, @auth/, next-auth, better-auth, @clerk/, auth0 and @auth0/, @supabase/, stripe and @stripe/, paypal and @paypal/, openai, @anthropic-ai/, @google/genai, @google/generative-ai, @ai-sdk/, ai, groq-sdk, @mistralai/, cohere-ai, expo-auth-session, @react-native-firebase/auth, @react-native-google-signin/, expo-apple-authentication, react-native-purchases; the script hosts js.stripe.com, checkout.stripe.com, paypal.com/sdk and gstatic.com/firebasejs; and calls to api.openai.com, api.anthropic.com, generativelanguage.googleapis.com, openrouter.ai, api.groq.com, api.mistral.ai, api.together.xyz, api.cohere.com, api.deepseek.com, api.x.ai and api.cloudflare.com (with the live AI key add-on, allowed only in product/server.js). Check stays running while /build-make fixes it, until a new round finds none. A backstop for the families it lists (Known limits).",
    "V8": "Check rounds changed, removed, or added outside --record: against the page this build would replace, a plain render, --lock or --redo adds no round and --record adds exactly one; and every round needs the receipt --record wrote for it (build-work/check-<n>-receipt.json). The one exception is the redo path, whose kept file holds the rounds exactly as that page showed them.",
    "V9": "Make or Check done while product/ holds a key, in files git tracks or doesn't ignore: a .env file, a known key format (sk-, sk-ant- or sk-proj- then 20 or more letters, digits, - or _; AIza then 35; gsk_, ghp_, github_pat_, xoxb- or xoxp- then 20 or more; AKIA then 16 capitals and digits; a PEM private key block), a key, secret, token or password name set to a quoted value of 12 or more characters, or an EXPO_PUBLIC_ name holding KEY, SECRET or TOKEN. A key goes only in product/.env, with the live AI key add-on. If one leaks: replace the key first, then clean up.",
    "V10": "Make or Check done while product/'s code shows a message as a pop-up: alert(, confirm( or prompt( (with window. or not), Alert.alert(, or a form tag without novalidate (the browser's own bubbles). Every message is text on the page, so every browser tool can read it.",
    "V11": "A student-reported round recorded without its three files (build-work/check-steps-<n>.md, check-<n>-checker.json and check-report-<n>.md), or with a result's words that aren't word for word in the student's report.",
    "L1": "A later entry with an empty item, a cut from Make not decided by the student, or an entry from MVBP that isn't a cut.",
    "L2": "An empty log, or a log entry with an empty decision.",
    "L3": "A log entry that copies the student's own words: a run of 6 or more words from an answer, a why, a clarification answer, the viewers, a report or a decision.",
    "H1": "A pick that needs large data or model training with Build steps, Setup, Make or Check started: Build stops at the design, and the referral is: talk to the Berkley Center team.",
    "H2": "A physical product (the product kind, or the picked option) whose build steps, once drafted, don't include a landing page, a render (or a 3D model) and a schematic (or a labelled diagram or drawing).",
}

# One line per rule, for each skill's references/data-<step>.md. The renderer prints the full text above
# when a rule fires, so a skill never reads the full list in advance. check_package.py checks both cover
# the same ids.
REFUSAL_SHORT = {
    "F1": "a required field is missing", "F2": "an unknown field", "F3": "a value of the wrong type",
    "F4": "a value that isn't allowed", "F5": "a date not written YYYY-MM-DD", "F6": "a broken or control character",
    "F7": "kit_version not three numbers", "F9": "a kit before 0.3.2", "F8": "ids or numbers not in order from 1",
    "S1": "a step started before what it needs is done",
    "S2": "a not-run step whose section isn't the starting file",
    "S3": "waiting_on_student empty during a stop, or filled with no step running",
    "S4": "done or approved without a stop saved first", "S5": "a pick changed after the next step started",
    "S6": "a decision without the stop that showed it",
    "A1": "no readable discovery.json for a Discover start", "A2": "the Discover start's dates, idea or state",
    "A3": "the start's answers: numbering, empty, missing, or the split",
    "A5": "the product kind missing, changed, or on an earlier Build's folder",
    "A6": "the first look not complete, or a name, look or sketch part that doesn't fit",
    "A4": "mode empty once the start is done", "C1": "a citation kind not allowed there",
    "C2": "a citation pointing at nothing", "C3": "a quote not word for word",
    "C4": "a web or Find problems item that wasn't counted", "C5": "unknown or AI guess used wrongly",
    "C6": "a restated part or option criterion with no citation", "W1": "a verdict or ranking word",
    "W2": "method or tool jargon (MVP, RICE, fake door, MCP...)", "W3": "an em dash or a look-alike",
    "W4": "a sentence of 25 words or more", "W5": "a word mixing alphabets", "O1": "a pain's score or basis",
    "O2": "the same pain twice", "O3": "not exactly one target pain",
    "O4": "options before a target, or a restated part empty",
    "O5": "fewer than 8 raw options, 5 forms, or none not software", "O6": "not exactly 3 options",
    "O7": "options and raw options don't match up", "O8": "an option with an empty part",
    "O9": "the riskiest-assumption criterion cites no assumption",
    "O10": "a marketplace without first market and side", "O11": "no pick with a why",
    "O12": "product words with no need written", "O13": "a rehearsal not labelled simulated",
    "M1": "not 2 or 3 candidates", "M2": "a feature without a flow of 2 steps", "M3": "a candidate with no evidence",
    "M4": "no assumption it tests", "M5": "effort and value-proof lines", "M6": "type doesn't match risk",
    "M7": "the pick, its why, the time fit, or an unbuildable pick", "M8": "a cut missing from the later list",
    "M9": "the ask: rung, strength, act, reaction, symbol, money", "M10": "the honest message after the click",
    "M11": "Aulet's conditions", "M12": "no planned viewers",
    "M13": "the mark's denominator, threshold, metric or date",
    "M14": "the mark's act doesn't fit, or counts liking",
    "M15": "the locked mark missing, misdated or changed",
    "M16": "the mark or rung differs from the page before", "M17": "the AI mode",
    "M18": "a mark on or before Launch without a form, or an act no form records",
    "M19": "a candidate's form doesn't fit the kind or the option",
    "N1": "build-lock.json missing or unreadable, or a --lock or --redo not possible",
    "N2": "the mark, the ask rung or the picks differ from build-lock.json",
    "N3": "the brief differs from its locked snapshot", "N4": "the build steps differ from their locked snapshot",
    "N5": "a snapshot too early, or a bad kept redo file", "N6": "a file Build writes was edited by hand",
    "N7": "an approved snapshot changed outside the redo path",
    "N8": "build.html or build-lock.json missing, swapped or edited (--rebuild-page)",
    "N9": "another instruction file in product/ or the idea folder", "B1": "a brief part empty",
    "B2": "not 3 to 7 criteria, a when or then written wrong, or screen words over one line", "B3": "a vague word with no number",
    "B4": "an open question or marker left in the brief", "B5": "the brief not approved",
    "B6": "the brief's mark isn't the locked one", "B7": "a brief over 500 words",
    "B8": "a framework name in the brief", "B9": "a file or stack name in the brief",
    "B10": "screen words promising what Session 2 never does",
    "B11": "a declared limit with no name, a name used twice, or a value the criterion doesn't name",
    "B12": "quoted words in when or then that aren't the screen words",
    "T1": "more than 8 steps, or none", "T2": "steps out of order", "T3": "nothing on screen by step 2",
    "T4": "a step without its change, check or criterion", "T5": "a check of 2 minutes or more",
    "T6": "a criterion no step serves", "T7": "building login, payments or keys", "T8": "the steps not approved",
    "T9": "a mobile app not on React Native with Expo", "T10": "a tick that doesn't match Make",
    "T11": "the counting line doesn't fit the counting add-on", "T12": "file paths in a mobile app's steps",
    "T13": "a check that opens the app as a file", "T14": "screen words no step's check names",
    "R1": "the kit isn't the tree's pick",
    "R2": "step 1 isn't the hello screen step", "R3": "setup actions aren't the kit's",
    "R4": "no launch.json for the Code tab", "R5": "the form link for counting before Launch",
    "R6": "the live AI key add-on's server or .env", "R7": "setup with no builder on the laptop",
    "R8": "setup.port not the kit's or one of the next 9",
    "R9": "the hello screen's file holds other code",
    "P1": "an email, phone number, interview words or a pointer at a person",
    "P2": "repo incomplete, or product/ not its own git repo", "P3": "the idea folder inside a git repo",
    "P4": ".gitignore not in the first save, or a tracked .env",
    "P5": "Discover files, contacts or keys in product/ or its history", "P6": "a git remote in product/",
    "U1": "a setup action without its one-line why", "U2": "Setup done without tool or actions",
    "Y1": "no eyes check before Make", "Y2": "eyes that don't fit the builder and kit",
    "Y3": "the heading read back isn't the hello screen's", "Y4": "evidence that doesn't fit the eyes check, or a Make or Check record during an eyes recheck",
    "Y5": "a student report that isn't the screen's words", "Y6": "the phone check",
    "Y7": "the app not found at its address, or a page without the marker",
    "Y8": "the eyes changed after Setup outside --eyes-recheck",
    "K1": "Make without a locked mark", "K2": "a Make step not matching its build step",
    "K3": "Make steps out of order", "K4": "a step or fix done without a passed check, evidence and commit",
    "K5": "failed fixes past 2, or no stop", "K6": "a cut step without a later entry",
    "K7": "Make done with a step or fix not done", "K8": "a fix for a gap that round didn't find",
    "K9": "restart_needed and the stopped step don't match", "K10": "a counter down, or a done step changed",
    "K11": "a commit that builds nothing", "K12": "a step or fix done with another one's commit",
    "E1": "evidence with an empty field", "E2": "evidence that is only claim words",
    "E3": "evidence citing the builder or an AI",
    "E4": "a screenshot that isn't a real image under build-work/shots/",
    "E5": "a pass without its screen words",
    "V1": "a round that doesn't cover every criterion once, or lacks a try at a declared limit", "V2": "evidence kind doesn't fit the round",
    "V3": "code changed during the check, a dropped round, or no empty and bad input",
    "V4": "secrets, packages or sample labels not checked",
    "V6": "the decision and choice after a round",
    "V7": "a secret, a missing package or a library not allowed",
    "V8": "check rounds changed, removed or added outside --record", "V9": "a key in product/",
    "V10": "a message shown as a pop-up", "V11": "a student-reported round without its files or words",
    "L1": "a later entry", "L2": "an empty log or decision",
    "L3": "a log entry copying the student's words", "H1": "a large-data pick past the brief",
    "H2": "a physical product's steps lack a landing page, render or drawing",
}

# ---------------------------------------------------------------------------
# Words and values (shared/data.md)
# ---------------------------------------------------------------------------
STEP_KEYS = ["start", "solution", "mvbp", "brief", "build_steps", "setup", "make", "check"]
STEP_VALUES = {
    "start": ["running", "done"],
    "solution": ["not_run", "running", "done"],
    "mvbp": ["not_run", "running", "done"],
    "brief": ["not_run", "running", "done"],
    "build_steps": ["not_run", "running", "done"],
    "setup": ["not_run", "running", "done"],
    "make": ["not_run", "running", "done"],
    "check": ["not_run", "running", "done"],
}
# A step saved as "running" while one of these is open is waiting on a student decision.
STOP_STEPS = ["start", "solution", "mvbp", "brief", "build_steps", "setup"]
# Steps that always have a decision open while they run (rule S3). Setup runs its actions with no stop open between its
# own stops (the name, a hand action, a wait), so it may run with an empty waiting line (fix list C1): the page then
# says nothing is waiting on the student.
ASKING_STEPS = ["start", "solution", "mvbp", "brief", "build_steps"]
LOG_STEPS = ["build", "solution", "mvbp", "brief", "steps", "setup", "make", "check"]
# The 5 questions: the start without Discover in Build 0.3. A folder 0.3 started from them still opens and carries on;
# from 0.5.0 on a start without Discover takes the skip path below (contract 0.5.0, C2).
QUESTIONS = [
    "What do you want to build, or what problem do you want to solve?",
    "Who has it (one group)?",
    "How do they cope today?",
    "Have you talked to anyone who has it, and what did they actually do? (\"Not yet\" is fine.)",
    "What are you least sure of that would sink this if it's wrong?",
]
# Build 0.5.0 (contract C2.1): what the student is building, the first question, always. It feeds the run kit tree.
KINDS = ["app", "website", "agent", "physical product"]
KIND_QUESTION = ("What are you building? 1) an app, 2) a website or landing page, 3) an agent (an AI assistant that "
                 "does a job for someone), 4) a physical product.")
KIND_WORDS = {"app": "an app", "website": "a website or landing page",
              "agent": "an agent (an AI assistant that does a job for someone)", "physical product": "a physical product"}
# What the kind makes the MVBP (rule M19): a website is the Page kit, an agent the Page kit with the AI part, a physical
# product the hardware path with the 3D model, whatever option was picked. An app keeps the tree as it was (the picked
# option's forms, FORMS_FOR_OPTION), and so does a folder an earlier Build started, which has no kind.
KIND_FORMS = {"website": ["page"], "agent": ["page"], "physical product": ["page + 3D model"]}
FIRST_LOOK_KIT = (0, 5, 0)  # the kit the kind and the first look came in (rule A5)
# The skip path (contract C2.3): Discover skipped, five short questions, one per message, each with an example answer.
# The problem, the solution and who it's for go in questions.answers; the name and the look in first_look, which a
# start from Discover asks too (the first look needs both).
SKIP_QUESTIONS = [
    'What problem are you solving? For example: "Dog owners can\'t find a walker at short notice."',
    'What is your solution, in one sentence? For example: "An app that books a checked dog walker within an hour."',
    'Who is it for? For example: "students 18 to 22".',
    'What is your company called? Give a name, or say "suggest one" and I\'ll offer 3. For example: "Walkies".',
    'How should it look? Name colours or a style you like, or say "pick for me". For example: "navy and orange, playful".',
]
SKIP_ANSWERS = 3
# The line the start card, every later card and the top of the page carry while the start is the skip path (C2.4).
NOT_VALIDATED = ("Not validated yet: this is built from your answers only. Run /discover to test it with real evidence "
                 "and get a better result.")
CARD_TITLE, CARD_LINE_2 = "Card title: ", "Card line 2: "


def cards_paired(shown, words):
    """On the skip path, every card title a command prints is followed by its line 2 (C2.4). The pairing lives here, at
    the print, and only here (repair 1): the report holds the titles alone, so no command's own choice of titles
    (--record's round title, --check-save's, --eyes-recheck's and the finishing save's Setup title) can drop the line,
    and the line needs no copy of the title it always sits under."""
    out = []
    for line in shown:
        out.append(line)
        if words and line.startswith(CARD_TITLE):
            out.append(CARD_LINE_2 + words)
    return out
# What Claude says after an answer that only says the student doesn't know, on the skip path (C2.4).
DONT_KNOW_DISCOVER = "That's what Discover finds out, with real people: you can type /discover any time."
# The first look (C2.5): the name as a wordmark in the chosen look, and the kind's visual, drawn by the page script into
# first-look.html and onto the page. A look is three colours and one type style, from fonts every laptop has (nothing
# to download).
FONTS = {"clean": '"Helvetica Neue", Helvetica, Arial, system-ui, sans-serif',
         "classic": 'Georgia, "Times New Roman", Times, serif',
         "friendly": '"Trebuchet MS", "Avenir Next", "Segoe UI", system-ui, sans-serif',
         "bold": 'Impact, Haettenschweiler, "Arial Black", "Helvetica Neue", sans-serif',
         "technical": '"Courier New", Menlo, Consolas, ui-monospace, monospace'}
TEXT_CONTRAST = 4.5
ACCENT_CONTRAST = 3.0
SHAPES = ["box", "cylinder", "slab"]
SHAPE_WORDS = {"box": "a box", "cylinder": "a cylinder, like a jar or a bottle", "slab": "a flat slab, like a pad or a card"}
FIRST_LOOK_FILE = "first-look.html"
FIRST_LOOK_LABEL = "A first look: a quick sketch from what you've told Build so far, not a design. It will change as you build."
VISUAL_WORDS = {"website": "a landing page mock", "app": "a home-screen mock",
                "agent": "one example exchange, labelled sample", "physical product": "a 3D mockup you can turn in the browser"}
FORMS = ["web app", "mobile app", "inside existing tools", "browser extension", "service or concierge",
         "marketplace", "physical product", "content or community"]
NOT_SOFTWARE = ["service or concierge", "content or community"]
RAW_STATUS = ["shortlisted", "not shortlisted", "near-duplicate"]
RESTATE = ["user", "workaround", "where", "how_often"]
CRITERIA = ["where_users_work", "how_often", "tech_comfort", "buyer_vs_user", "riskiest_assumption"]
RISKS = ["demand", "paying", "quality", "trust"]
MVP_TYPES = ["fake door", "pre-order", "concierge", "real feature", "Wizard of Oz"]
TYPE_FOR_RISK = {
    "demand": ["fake door", "pre-order", "concierge"],
    "paying": ["fake door", "pre-order", "concierge"],
    "quality": ["real feature", "Wizard of Oz"],
    "trust": ["real feature", "Wizard of Oz"],
}
# The signal ladder (research/mvbp.md section 4). The ask stores its rung's strength word for word.
LADDER = {
    "compliment": "Level 1 of 5: people say something. Never counts as success.",
    "reaction to a demo": "Level 2 of 5: people react to a demo or a mockup. Never counts as success.",
    "fake door click": "A click on something not built yet. Some people click only to see what it is, so a click shows less than a signup.",
    "waitlist or email signup": "Level 3 of 5: a small act. In one report about 3 in 100 waitlist signups later paid.",
    "booking a call": "Level 3 of 5: a small act that costs the person time.",
    "intro to a boss or peer": "Costs the person some reputation. The sources give it no level.",
    "letter of intent": "Level 4 of 5. Sources disagree on how much it shows.",
    "small refundable deposit": "A deposit button with no money taken yet. A paid, refundable deposit shows far more than an email signup, in one report.",
    "pre-order": "A pre-order button with no money taken yet: less than a paid pre-order, which is level 4 of 5.",
    "paid pilot": "A pilot request with no money taken yet. One source says a person who won't pay for a pilot rarely pays later.",
    "real purchase": "A buy button with no money taken yet: less than a real purchase, which is level 5 of 5.",
}
NOT_SUCCESS = ["compliment", "reaction to a demo"]
MONEY_RUNGS = ["small refundable deposit", "pre-order", "paid pilot", "real purchase"]
# The words a mark counted through a form names its act with, in its metric (rule M18). The ask's own words are never
# matched (fix list r11 A6): its rung says what kind of act it is.
FORM_ACT_WORDS = {
    "gave an email to join the list": ["email", "e-mail", "sign up", "join"],
    "booked a time": ["book", "booking", "schedule", "call", "time"],
    "placed a pre-order": ["pre-order", "preorder", "order", "reserve", "deposit"],
}
# What a success mark counts: one act from this list (rule M14). The ask's rung decides which acts fit;
# the last two fit any rung. A met condition's use citation names one of these acts too (rule M11).
ACTS = ["clicked the button for what isn't built yet", "gave an email to join the list", "booked a time",
        "introduced someone they work with", "signed a letter of intent", "placed a pre-order", "paid a deposit",
        "paid", "finished the core flow", "came back and used it again"]
ANY_RUNG_ACTS = ["finished the core flow", "came back and used it again"]
ACTS_FOR_RUNG = {
    "fake door click": ["clicked the button for what isn't built yet"],
    "waitlist or email signup": ["gave an email to join the list"],
    "booking a call": ["booked a time"],
    "intro to a boss or peer": ["introduced someone they work with"],
    "letter of intent": ["signed a letter of intent"],
    "small refundable deposit": ["placed a pre-order", "paid a deposit"],
    "pre-order": ["placed a pre-order"],
    "paid pilot": ["paid"],
    "real purchase": ["paid"],
}
RISK_WORDS = {"demand": "people may not want it", "paying": "people may not pay for it",
              "quality": "it may not work well enough", "trust": "people may not trust it"}
CONDITIONS = ["value", "pays", "feedback"]
VIEWER_KINDS = ["friends or classmates", "people with the problem", "both"]
# The viewer warning also fires when the student's words name people close to them (/build-mvbp rule 10).
VIEWER_WORDS = ["classmate", "classmates", "friend", "friends", "family", "roommate", "roommates", "section",
                "teammate", "teammates", "coworker", "coworkers", "co-worker", "co-workers", "class",
                "my program", "cohort", "study group", "dorm", "sister", "sisters", "brother", "brothers", "partner",
                "parents", "mom", "dad", "cousin", "cousins"]
PHASES = ["setup", "foundation", "core flow", "polish"]
CHECK_HOW = ["browser (Claude looked)", "browser (student report)"]
# The eyes a check round used (fix list r7 C5): the checker's own, in the order checker.md lists them, never the
# builder's. The Playwright library is the checker's last way to look, from Node where its chat has it.
# "the Playwright browser tool" is the name the checker's files give it, with no "MCP" in a file the checker chat reads
# aloud from (fix list r12 C1); "Playwright MCP" stays accepted, as earlier rounds recorded it.
CHECK_EYES = ["the Browser pane", "the Playwright browser tool", "Playwright MCP", "the Playwright library", "Claude in Chrome", "Cursor's browser",
              "the Codex app's browser", "Chrome DevTools MCP", "a student report"]
FRESH = ["subagent", "new chat"]
PHONE_STATES = ["seen by the student"]
DONT_KNOW = ["i don't know", "i dont know", "don't know", "dont know", "not sure", "no idea", "idk", "dunno",
             "i'm not sure", "im not sure", "no clue"]
LATER_FROM = ["mvbp", "brief", "make", "check"]
FIX_KINDS = ["criterion", "secret", "package", "input", "label"]
IDEA_PARTS = ["who", "problem", "today", "who_pays"]
BRIEF_WORD_LIMIT = 500
GAP = r"[\s_\-\u2010\u2011]*"
# Clarification markers (rule B4), looked for only inside brackets of any kind. A backstop: the structural
# guard is brief.open_questions, which must be empty before the brief is approved.
NEEDS_CLARIFICATION = re.compile(r"\bneed(?:s|ed|ing)?" + GAP + r"clarif\w*|\bclarif\w*" + GAP + r"need(?:s|ed)?\b|"
                                 r"\bto" + GAP + r"be" + GAP + r"clarified\b", re.I)
CLARIFY_MARKER = re.compile(NEEDS_CLARIFICATION.pattern + r"|\bclarif\w*|\btbd\b|\btodo\b|\bto-do\b|\bto\s+confirm\b|"
                            r"\?{3,}|\bopen\s+questions?\b", re.I)
BRACKET_PAIRS = {"(": ")", "[": "]", "{": "}", "<": ">", "\u27e6": "\u27e7", "\u27e8": "\u27e9", "\u3008": "\u3009",
                 "\u3010": "\u3011", "\u3014": "\u3015", "\u00ab": "\u00bb", "\u2039": "\u203a", "\u300c": "\u300d",
                 "\u300e": "\u300f"}
BRACKETED = re.compile("|".join(re.escape(o) + "[^" + re.escape(o) + re.escape(c) + "]*" + re.escape(c)
                                for o, c in BRACKET_PAIRS.items()))

# W1's two word classes (fix list r7 A5), chosen by field, never by exceptions to a list. Verdicts about the idea itself
# are refused everywhere Claude writes. Ranking and recommending words are refused in the text about the idea (the
# names of raw options, options and candidates, the brief's prose, the comparison text) but not in the product's own
# copy (PRODUCT_COPY), where "Best match for your budget" or "Recommended for you" is honest screen text.
IDEA_VERDICTS = ["validated", "proven", "good idea", "good ideas", "great idea", "great ideas", "bad idea", "bad ideas",
                 "worth building", "promising", "should build", "the one to build"]
RANKING_WORDS = ["winner", "winners", "best", "strongest", "recommend", "recommends", "recommended", "recommending",
                 "clearly the", "top choice", "top pick", "ranked", "ranking", "ranked first", "first choice",
                 "obvious choice", "right choice", "better than", "worse than", "stronger than", "weaker than",
                 "should go with", "should pick", "should choose", "you should"]
VERDICT_WORDS = IDEA_VERDICTS + RANKING_WORDS
JARGON = [("RICE", True), ("ICE", True), ("Kano", False), ("MVP", False), ("minimum viable product", False),
          ("fake door", False), ("painted door", False), ("smoke test", False),
          ("MCP", True)]  # (words, letter case matters). MCP: a tool's plain name is in EYES_WORDS (fix list A7)
# The product's own copy (fix list r7 A5): the words its screens show and what is said about what they show. The
# brief's screen words, the ask and the message after the click, the build steps, Make's and Check's records and the
# later list, and the brief's end-to-end check, a check the student runs as a build step's is (fix list r12 A5: "You
# should see the thank-you line."). These take only the idea verdicts; every other AI-written field takes both classes, with the brief's
# screen words taken out wherever they appear (they passed in their own field).
PRODUCT_COPY = re.compile(r"^(?:brief\.criteria\[\d+\]\.shows|brief\.end_to_end\.check$|mvbp\.ask\.text|"
                          r"mvbp\.fake_door_message|build_steps\.list\[\d+\]\.|make\.|check\.|later\[\d+\]\.item)")
DASHES = "\u2014\u2015\u2e3a\u2e3b\ufe58\uff0d"
DOUBLE_HYPHEN = re.compile(r"(?<=\s)--(?=\s)")
FRAMEWORK_NAMES = [("MVBP", False), ("MVP", False), ("JTBD", False), ("minimum viable product", False),
                   ("minimum viable business product", False), ("jobs to be done", False), ("RICE", True),
                   ("ICE", True), ("Kano", False), ("EARS", True), ("Lean Canvas", False),
                   ("Opportunity Solution Tree", False), ("Value Proposition Canvas", False),
                   ("Disciplined Entrepreneurship", False), ("Wizard of Oz", False), ("fake door", False)]
FILE_NAME = re.compile(r"[\w-]+\.(?:js|jsx|ts|tsx|mjs|html|htm|css|json|py|md|vue|svelte|swift|kt)\b", re.I)
# A file path in a waiting line (rule S3, fix list C14): a folder and what is in it (product/.env, build-work/x), or a
# file name with a code or data suffix. A command after a space (type /build-setup) is not a path.
WAITING_PATH = re.compile(r"\w/\.?\w|" + FILE_NAME.pattern, re.I)
STACK_NAMES = ["React", "React Native", "Expo", "Expo Go", "Next.js", "Node", "Node.js", "Vite", "HTML", "CSS",
               "JavaScript", "TypeScript", "Python", "Flask", "Django", "Vue", "Svelte", "Tailwind", "Firebase",
               "Supabase", "SQL", "SQLite", "Postgres", "MongoDB", "localStorage", "npm", "Playwright"]
VAGUE_WORDS = ["easy", "easily", "intuitive", "user-friendly", "user friendly", "nice", "nicely", "beautiful",
               "seamless", "seamlessly", "smooth", "smoothly", "fast", "quick", "quickly", "simple", "clean",
               "modern", "good", "great", "better", "properly", "correctly", "appropriate", "appropriately",
               "efficient", "efficiently"]
NUMBER_DIGITS = {"zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
                 "seven": "7", "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12"}
NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
                "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen",
                "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "hundred",
                "thousand", "half", "once", "twice", "dozen"]
# Building login, payments or keys (rule T7): a narrow backstop. The scan of product/ (rule V7) is the real check.
NOT_IN_SESSION_2 = ["log in", "logs in", "logged in", "logging in", "logins", "sign in", "signs in", "signed in",
                    "signing in", "password", "passwords", "oauth", "sso", "single sign on", "sign on", "checkout",
                    "checkouts", "charge",
                    "charges", "charged", "card number", "card numbers", "api key", "api keys", "secret key",
                    "secret keys"]
KEY_TERMS = ["api key", "api keys", "secret key", "secret keys"]
# What Session 2 never does (fix list r8 E6): send the person anything, remind them, or charge them. A promise of it on
# screen is refused in the ask, the message after the click and the brief's screen words, unless its clause says it
# doesn't happen. With the counting add-on a form other people reach keeps their contact, so the student can send
# what the screen promises: sending and reminding are allowed then, charging never.
# A promise is read by what the words promise (fix list r9 C7), never from a list of phrases: an act Session 2 can't do
# (the families below, each a verb with its forms, and the things it sends) in a form that promises it to the person:
# the product as the one who will do it (we, it, they, someone, the app: will, 'll, shall, going to), the person as
# the one it is done to (text you, charge your card), the person getting the thing (get a text, receive an email), or
# the thing done in the passive (is charged, will be sent). A reminder or a notification promises a later message by
# its own meaning. What other words promise (an ask that has the app do something for them later without these
# forms) is the checker's to flag: a backstop (Known limits).
SEND_ACT = (r"(?:send|sends|sending|e ?mail|e ?mails|e ?mailing|text|texts|texting|message|messages|messaging|sms|"
            r"mail|mails|mailing|call|calls|calling|ring|rings|phone|phones|ping|pings|alert|alerts|alerting|"
            r"deliver|delivers|delivering|dm|dms|notify|notifies|notifying|remind|reminds|reminding)")
CHARGE_ACT = r"(?:charge|charges|charging|bill|bills|billing|debit|debits|debiting|invoice|invoices|invoicing|deduct|deducts|deducting)"
DONE_ACT = (r"(?:sent|e ?mailed|texted|messaged|mailed|called|rung|phoned|pinged|alerted|delivered|dmed|notified|reminded|"
            r"charged|billed|debited|invoiced|deducted)")
SENT_THING = r"(?:texts?|e ?mails?|messages?|sms(?:es)?|calls?|notifications?|reminders?|alerts?|pings?|dms?|charges?|bills?|invoices?)"
DOER = r"(?:we|it|they|someone|somebody|this|the \w+|our \w+)"
FUTURE = r"(?:will|'ll|shall|(?:is|are|'re|'s) going to|gonna)"
PROMISE_FORMS = [
    re.compile(r"\b" + DOER + r"\s*" + FUTURE + r"\s+(?:\w+\s+){0,2}?(?P<act>" + SEND_ACT + "|" + CHARGE_ACT + r")\b"),
    re.compile(r"\b" + FUTURE + r"\s+(?:also\s+)?be\s+(?P<act>" + DONE_ACT + r")\b"),
    re.compile(r"\b(?P<act>" + SEND_ACT + r")\s+you\b|\b(?P<act2>" + CHARGE_ACT + r")\s+(?:to\s+)?(?:you|your)\b"),
    re.compile(r"\b(?:get|gets|getting|receive|receives|receiving)\s+(?:(?:a|an|the|your|our|one|daily|weekly|monthly|"
               r"instant|free)\s+){0,2}(?P<act>" + SENT_THING + r")\b"),
    re.compile(r"\b(?:is|are|gets|get|being)\s+(?P<act>" + DONE_ACT + r")\b"),
    re.compile(r"\b(?P<act>remind(?:er|ers)?|notif(?:y|ies|ied|ication|ications))\b"),
]
PROMISE_NEGATIONS = re.compile(r"\b(?:no|not|never|without|none|nor|nothing|nobody|no one)\b|n't\b")


def promise_kind(act):
    """What an act promises, by its family: a charge, a reminder, a notification, or sending."""
    if re.fullmatch(CHARGE_ACT + r"|charged|billed|debited|invoiced|deducted|charges?|bills?|invoices?", act):
        return "a charge"
    if act.startswith("remind"):
        return "a reminder"
    return "a notification" if act.startswith("notif") else "sending"


def promise_in(value, counting):
    """The first promise of something Session 2 doesn't do (PROMISE_FORMS), in a clause that doesn't say it won't
    happen. With the counting add-on, only a charge."""
    body = plain(value).translate(HYPHENS).lower()
    for clause in re.split(r"[.;:!?](?=\s|$)|\n|\bbut\b", body):
        if PROMISE_NEGATIONS.search(clause) or NOT_THERE.search(clause):
            continue
        for form in PROMISE_FORMS:
            for found in form.finditer(clause):
                act = found.group("act") or (found.groupdict().get("act2") or "")
                kind = promise_kind(act.replace(" ", ""))
                if counting and kind != "a charge":
                    continue
                return f'{kind} ("{found.group(0).strip()}")'
    return ""


AS_FILE = re.compile(r"file://|double[\s-]?click", re.I)
FILE_OPEN = re.compile(r"\bopen\s+(?:the\s+file\s+)?[\w./-]+\.html?\b", re.I)
CHARGE_PHRASES = re.compile(r"\b(?:in|of)\s+charge\b")
NEGATIONS = ["no", "not", "never", "without", "none", "nor"]
GOVERN_GAP = ["a", "an", "any", "the", "real", "or", "and"]
NOT_THERE = re.compile(r"\b(?:is|are|was|were)?\s*(?:not|n't|never)\s+(?:yet\s+)?(?:built|ready|available|taken|set up|"
                       r"needed|included|used|asked for|shown)\b|\b(?:in|until|at)\s+(?:session 3|launch)\b")
# Login, payment and AI-key libraries (rule V7). A scoped family ends with "/" and matches every package in that
# scope; a plain name matches itself and its subpaths (firebase/auth), and, where marked, names that start with it.
BANNED_SCOPES = ["@firebase/", "@auth/", "@clerk/", "@auth0/", "@supabase/", "@stripe/", "@paypal/", "@anthropic-ai/",
                 "@ai-sdk/", "@react-native-google-signin/", "@mistralai/"]
BANNED_NAMES = ["firebase", "next-auth", "better-auth", "auth0", "stripe", "openai", "@google/genai",
                "@google/generative-ai", "ai", "expo-auth-session", "@react-native-firebase/auth",
                "expo-apple-authentication", "react-native-purchases", "groq-sdk", "cohere-ai"]
BANNED_STARTS = ["paypal", "auth0-", "stripe-", "firebase-", "openai-"]
BANNED_HOSTS = [("js.stripe.com", "js.stripe.com"), ("checkout.stripe.com", "checkout.stripe.com"),
                ("gstatic.com/firebasejs", "gstatic.com/firebasejs"), ("paypal.com/sdk", "paypal.com/sdk")]
CDN_HOSTS = ["esm.sh", "esm.run", "cdn.skypack.dev", "unpkg.com", "cdn.jsdelivr.net/npm", "ga.jspm.io/npm:", "jspm.dev"]
AI_HOSTS = ["api.openai.com", "api.anthropic.com", "generativelanguage.googleapis.com", "openrouter.ai", "api.groq.com",
            "api.mistral.ai", "api.together.xyz", "api.cohere.com", "api.cohere.ai", "api.deepseek.com", "api.x.ai",
            "api.cloudflare.com"]
DEPENDENCY_KEYS = ["dependencies", "devDependencies", "peerDependencies", "optionalDependencies"]
CODE_SUFFIXES = [".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".mts", ".cts", ".html", ".htm", ".vue", ".svelte"]
METRIC_VERBS = ["say", "says", "said", "saying", "would", "like", "likes", "liked", "love", "loves", "loved",
                "rate", "rates", "rated"]
VERB_AFTER = ["to", "and", "or", "they", "who", "would", "will", "then"]
METRIC_WORDS = ["rating", "ratings", "star", "stars", "thumbs", "thumb", "feedback score", "interested", "compliment",
                "compliments", "reaction", "reactions", "positive feedback", "upvote", "upvotes", "excited"]
NOT_BUILT_YET = re.compile(r"\b(?:(?:is|are)\s+not|isn't|aren't|not)\s+[\w'-]+\s+yet\b|\bnot\s+built\b|"
                           r"\bcomes?\s+in\s+session\s*3\b", re.I)
CLAIMS_DONE = ["has been", "have been", "was sent", "is on its way", "successfully", "confirmed"]
CLAIM_WORDS = ["done", "works", "work", "worked", "working", "complete", "completed", "finished", "passed", "pass",
               "passes", "ok", "okay", "fine", "good", "great", "right", "correct", "correctly", "verified", "tested",
               "success", "successful", "successfully", "expected", "confirmed", "perfect"]
FILLER_WORDS = ["it", "it's", "its", "is", "was", "all", "everything", "the", "this", "that", "step", "a", "and", "as",
                "yes", "looks", "look", "now", "has", "been", "fully", "properly"]
SAY_VERBS = (r"(?:says|said|say|told|tells|reported|reports|claims|claimed|confirmed|confirms|verified|verifies|"
             r"states|stated|thinks|marked|output)")
STRONG_NAMES = r"(?:builder|claude|chatgpt|gpt(?:-?\d[\w.]*)?|codex|copilot|llm|an ai|the ai)"
WEAK_NAMES = r"(?:cursor|gemini|agent|assistant|bot|model)"
BUILDER = re.compile(r"\b" + STRONG_NAMES + r"\b|\b" + WEAK_NAMES + r"\b(?:\W+\w+){0,4}?\W+" + SAY_VERBS + r"\b|"
                     r"\b(?:according to|per)\s+(?:the\s+)?" + WEAK_NAMES + r"\b|"
                     r"\bmarked (?:as )?(?:done|complete)\b|\bwas reported\b", re.I)
IMAGE_SUFFIXES = [".png", ".jpg", ".jpeg", ".webp"]
SHOTS = ("build-work", "shots")
# A pick made mainly for ease or a flashy demo is flagged on the page (contract /build-mvbp rule 5).
EASE_WORDS = ["easy", "easiest", "easier", "quick", "quickest", "quicker", "fastest", "simple", "simplest",
              "flashy", "impressive", "cool", "wow", "demo", "looks good", "looks great"]
PRODUCT_WORDS = ["app", "apps", "application", "platform", "website", "web site", "software", "tool", "tools",
                 "chatbot", "bot", "extension", "plugin", "plug-in", "marketplace", "dashboard", "device",
                 "a service that", "a service to"]
HARDWARE_PARTS = [("landing page", ["landing page"]), ("render", ["render", "3d model"]),
                  ("schematic", ["schematic", "diagram", "drawing"])]
RESERVED_DOMAINS = ["example.com", "example.org", "example.net"]
VALUE_ACTS = ["finished the core flow", "came back and used it again"]
CODE_FOLDERS = ["src", "app", "components", "screens", "assets", "lib", "pages", "hooks", "constants", "utils"]
CODE_PATH = re.compile(r"(?<![\w/.])(?:\.{1,2}/|(?:" + "|".join(CODE_FOLDERS) + r")/)[\w()\[\]./-]*", re.I)
COUNTING_IN_LAUNCH = re.compile(r"\bcount(?:ing|s)?\b[^.!?]*\b(?:starts?|begins?)\s+(?:in|at|with)\s+(?:session\s*3|launch)\b", re.I)
RESERVED_ENDINGS = [".test", ".example", ".invalid"]
ORDINALS = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth"]
DIGIT_WORDS = {"zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
               "seven": "7", "eight": "8", "nine": "9"}
INTERVIEW_POINTER = re.compile(r"\binterview(?:ee)?\s*(?:no\.?|number|#)?\s*(?:\d+|" + "|".join(
    w for w in ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]) + r")\b|\b(?:"
    + "|".join(ORDINALS) + r")\s+(?:interview|interviewee)\b", re.I)
INTERVIEW_ID = re.compile(r"\bI\d{1,3}\b", re.I)
OBFUSCATED_EMAIL = re.compile(r"\b\w[\w.+-]*\s*[\[(]\s*at\s*[\])]\s*\w[\w-]*\s*[\[(]\s*dot\s*[\])]\s*\w+", re.I)
COMMIT = re.compile(r"[0-9a-f]{7,40}")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}$")
EMAIL = re.compile(r"[^\s@<>()\[\],;:\"']+@([^\s@<>()\[\],;:\"'/]+\.[^\W\d_]{2,})")  # a domain never holds "/"
ONE_DATE = r"(?<!\d)(?:\d{4}[-./]\d{1,2}[-./]\d{1,2}|\d{1,2}[-./]\d{1,2}[-./](?:\d{4}|\d{2}))(?!\d)"
DATE_RUN = re.compile(ONE_DATE + r"(?:\s*[-\u2013]?\s*" + ONE_DATE + r")*")
APOSTROPHE_CHARS = ("\u0060\u00b4\u02b9\u02bb\u02bc\u055a\u05f3\u2018\u2019\u201b\u2032\u2035"
                    "\ua78b\ua78c\uff07\uff40")
APOSTROPHES = str.maketrans({ch: "'" for ch in APOSTROPHE_CHARS})
HYPHENS = str.maketrans({ch: " " for ch in "-_/\u2010\u2011\u2012\u2013"})
NGRAM = 6

# Discover's own evidence labels, copied unchanged from Discover's render_page.py (kit 2.2.0).
LABELS = {
    "supported": "The web backs this up",
    "contradicted": "The web points the other way",
    "mixed": "People are split",
    "thin": "Too little to tell",
    "nothing": "Nothing solid found",
}

# ---------------------------------------------------------------------------
# The field shapes (shared/data.md, field by field)
# ---------------------------------------------------------------------------
TEXT, INT, INT_OR_NULL, NUMBER, BOOL, DATE_FIELD, REF, EVIDENCE, EVIDENCE_OR_NULL = (
    "text", "int", "int?", "number", "bool", "date", "ref", "evidence", "evidence?")


class ListOf:
    def __init__(self, item):
        self.item = item


class OneOf:
    def __init__(self, *values):
        self.values = list(values)


class Maybe:
    """A field added in 0.3.4: a check round's eyes (fix list r7 C5) and the brief's look (meeting fix list M7). A
    build.json an earlier 0.3 kit wrote has none, and still renders (meeting fix list M1); where new content must hold
    it, a rule says so (a new round names its eyes, rule V2)."""
    def __init__(self, spec, default):
        self.spec, self.default = spec, default




def with_added(value, spec):
    """value with each Maybe field it lacks at its default, for comparing with the starting file (rule S2): a file an
    earlier 0.3 kit wrote has a not-run section as that kit's starting file had it."""
    if isinstance(spec, dict) and isinstance(value, dict):
        out = {k: with_added(v, spec[k].spec if isinstance(spec.get(k), Maybe) else spec.get(k)) for k, v in value.items()}
        out.update({k: s.default for k, s in spec.items() if isinstance(s, Maybe) and k not in value})
        return out
    if isinstance(spec, ListOf) and isinstance(value, list):
        return [with_added(v, spec.item) for v in value]
    return value


REF_KEYS = {
    "interview": ["interview", "quote"],
    "raised": ["interview", "quote"],
    "group": ["group"],
    "web": ["assumption", "quote"],
    "problem": ["problem"],
    "assumption": ["assumption"],
    "idea": ["part"],
    "answer": ["question"],
    "ai guess": ["text"],
    "unknown": [],
    "use": ["who", "did", "date"],
}
REF_OPTIONAL = {"problem": ["quote"], "answer": ["quote"]}
REF_FIELD = {"interview": TEXT, "quote": TEXT, "group": TEXT, "assumption": TEXT, "problem": TEXT,
             "part": OneOf(*IDEA_PARTS), "question": INT, "text": TEXT, "who": TEXT, "did": TEXT, "date": DATE_FIELD}
DISCOVER_REFS = ["interview", "raised", "group", "web", "problem", "assumption", "idea"]
# The starts without Discover: the skip path (0.5.0) and the 5 questions (a folder 0.3 started). Their answers are cited.
ANSWER_STARTS = ("skip", "questions")
# The answer that holds the student's own idea, the one Solution writes the need under (rule O12).
IDEA_ANSWER = {"skip": 2, "questions": 1}
EVIDENCE_KEYS = {"output": ["command", "printed"], "screenshot": ["path"], "student saw": ["words"],
                 "browser": ["did", "saw"]}
EVIDENCE_MAIN = {"output": "printed", "screenshot": "", "student saw": "words", "browser": "saw"}

PART = {"text": TEXT, "evidence": ListOf(REF)}
# A criterion's declared limits (fix list r11 A1): a limit is data the student approves with the brief, never a number
# read out of the criterion's prose. typed: the person types this number into a box (the checker tries one below, the
# value and one above); time: a time limit (the checker times it); count: a fixed count or price on the screen.
LIMIT_KINDS = ["typed", "time", "count"]
# step (fix list r12 A6): the smallest change the box takes (1 for whole dollars, 0.01 for cents), for a typed limit.
LIMIT = {"what": TEXT, "value": NUMBER, "kind": OneOf(*LIMIT_KINDS), "step": Maybe(NUMBER, None)}
CRITERION = {"id": TEXT, "when": TEXT, "then": TEXT, "shows": TEXT, "limits": Maybe(ListOf(LIMIT), [])}
# A try a check round records for a typed limit, one per value: the limit by its name (what), the value typed and the
# screen line seen there.
# no_box (fix list r12 A7): there was no box to type the value into; saw then says what the screen offers instead.
TRY = {"limit": TEXT, "value": NUMBER, "saw": TEXT, "no_box": Maybe(BOOL, False)}
MARK = {"metric": TEXT, "act": OneOf("", *ACTS), "threshold": INT_OR_NULL, "out_of": INT_OR_NULL, "date": TEXT}
LOOK = {"name": TEXT, "background": TEXT, "text": TEXT, "accent": TEXT, "font": OneOf("", *FONTS)}
FIRST_LOOK = {"name": {"answer": TEXT, "ideas": ListOf(TEXT), "name": TEXT},
              "look": {"answer": TEXT, "feel": TEXT, "options": ListOf(LOOK), "picked": OneOf("", "A", "B"), "chosen": LOOK},
              "sketch": {"headline": TEXT, "lines": ListOf(TEXT), "button": TEXT,
                         "exchange": ListOf({"who": OneOf("person", "agent"), "says": TEXT}), "shape": OneOf("", *SHAPES)}}
EMPTY_LOOK = {"name": "", "background": "", "text": "", "accent": "", "font": ""}
EMPTY_FIRST_LOOK = {"name": {"answer": "", "ideas": [], "name": ""},
                    "look": {"answer": "", "feel": "", "options": [], "picked": "", "chosen": EMPTY_LOOK},
                    "sketch": {"headline": "", "lines": [], "button": "", "exchange": [], "shape": ""}}
SCHEMA = {
    "kit_version": TEXT,
    "created": DATE_FIELD,
    "updated": DATE_FIELD,
    "start": OneOf("discover", "skip", "questions"),
    "kind": Maybe(OneOf("", *KINDS), ""),
    "mode": OneOf("step", "path", ""),
    "steps": {key: OneOf(*STEP_VALUES[key]) for key in STEP_KEYS},
    "waiting_on_student": TEXT,
    "discovery": {"read_on": TEXT, "discovery_updated": TEXT, "idea": TEXT},
    "questions": {"answers": ListOf({"n": INT, "answer": TEXT}), "split": {"problem": TEXT, "idea": TEXT}},
    "first_look": Maybe(FIRST_LOOK, EMPTY_FIRST_LOOK),
    "solution": {
        "pains": ListOf({"id": TEXT, "statement": TEXT, "bases": ListOf(REF), "ai_score": INT, "score": INT,
                         "target": BOOL}),
        "restate": {key: PART for key in RESTATE},
        "needs": ListOf({"source": REF, "need": TEXT}),
        "raw": ListOf({"id": TEXT, "name": TEXT, "form": OneOf(*FORMS), "status": OneOf(*RAW_STATUS)}),
        "options": ListOf({"id": TEXT, "name": TEXT, "form": OneOf(*FORMS), "raw": TEXT, "own_idea": BOOL,
                           "what": TEXT, "criteria": {key: PART for key in CRITERIA}, "cheapest_test": TEXT,
                           "by_hand": TEXT, "first_market": TEXT, "first_side": TEXT,
                           "needs_large_data": BOOL}),
        "pick": {"option": TEXT, "why": TEXT},
        "rehearsals": ListOf({"label": TEXT, "what": TEXT, "ask_real_people": ListOf(TEXT)}),
    },
    "mvbp": {
        "candidates": ListOf({"id": TEXT, "feature": TEXT, "flow": ListOf(TEXT), "evidence": ListOf(REF),
                              "tests": PART, "buildable": BOOL, "no_build_test": TEXT, "effort": TEXT,
                              "value_proof": TEXT, "risk": OneOf(*RISKS), "type": OneOf(*MVP_TYPES),
                              "fits_make_window": BOOL, "cuts": ListOf(TEXT), "ai_part": BOOL,
                              "form": OneOf(*CANDIDATE_FORMS), "ai_use": OneOf("", *AI_USES)}),
        "pick": {"candidate": TEXT, "why": TEXT, "ease_flag": BOOL, "ai_mode": OneOf("", *AI_MODES)},
        "ask": {"text": TEXT, "rung": OneOf("", *LADDER), "strength": TEXT, "takes_money": BOOL},
        "fake_door_message": TEXT,
        "viewers": {"who": TEXT, "kind": OneOf("", *VIEWER_KINDS)},
        "conditions": {key: {"state": OneOf("", "met", "not yet"), "would_meet": TEXT, "evidence": ListOf(REF)}
                       for key in CONDITIONS},
        "success_mark": MARK,
        "locked": dict(MARK, locked_on=TEXT),
        "count_before_launch": BOOL,
    },
    "brief": {
        "user": TEXT, "job": TEXT, "core_flow": TEXT, "out_of_scope": ListOf(TEXT),
        "criteria": ListOf(CRITERION),
        "success_mark": MARK,
        "end_to_end": {"check": TEXT, "where": OneOf("", "browser", "phone")},
        "look": Maybe(TEXT, ""),
        "open_questions": ListOf(TEXT),
        "clarifications": ListOf({"question": TEXT, "answer": TEXT}),
        "approved_by_student": BOOL,
    },
    "build_steps": {
        "kit": {"name": OneOf("", *KIT_NAMES), "addons": ListOf(OneOf(*ADDON_NAMES))},
        "stack": TEXT, "sample_data_only": BOOL, "counting": TEXT,
        "list": ListOf({"n": INT, "phase": OneOf(*PHASES), "change": TEXT, "files": ListOf(TEXT),
                        "criteria": ListOf(TEXT), "check": TEXT, "check_minutes": NUMBER, "on_screen": BOOL,
                        "done": BOOL}),
        "approved_by_student": BOOL,
    },
    "repo": {"folder": TEXT, "first_commit": TEXT},
    "setup": {"tool": OneOf("", *TOOLS), "actions": ListOf({"id": OneOf(*ACTIONS), "why": TEXT}),
              "eyes": {"state": OneOf("", "passed", "failed"), "used": OneOf("", *EYES_NAMES), "heading": TEXT,
                       "standard_failed": TEXT, "fallback_failed": TEXT},
              "port": INT_OR_NULL, "rechecks": INT,
              "form_link": TEXT, "phone": {"state": OneOf("", *PHONE_STATES), "words": TEXT}},
    "make": {
        "steps": ListOf({"n": INT, "done_means": TEXT, "check": TEXT,
                         "state": OneOf("running", "done", "stopped", "cut"),
                         "check_result": OneOf("", "passed", "failed"), "evidence": EVIDENCE_OR_NULL,
                         "commit": TEXT, "failed_fixes": INT, "restarts": INT, "back_to": TEXT,
                         "same_change_as": Maybe(INT, 0)}),
        "fixes": ListOf({"round": INT, "kind": OneOf(*FIX_KINDS), "gap": TEXT, "student_answer": TEXT, "change": TEXT,
                         "state": OneOf("running", "done", "stopped"), "check_result": OneOf("", "passed", "failed"),
                         "evidence": EVIDENCE_OR_NULL, "commit": TEXT, "failed_fixes": INT, "restarts": INT,
                         "back_to": TEXT, "same_change_as": Maybe(INT, 0)}),
        "restart_needed": BOOL,
    },
    "check": {
        "rounds": ListOf({"n": INT, "date": DATE_FIELD, "fresh_context": OneOf(*FRESH), "how": OneOf(*CHECK_HOW),
                          "eyes": Maybe(OneOf(*CHECK_EYES), ""), "code_unchanged": BOOL,
                          "results": ListOf({"criterion": TEXT, "result": OneOf("pass", "fail"),
                                             "evidence": EVIDENCE, "tries": Maybe(ListOf(TRY), [])}),
                          "bad_input": ListOf({"kind": OneOf("empty", "bad", "none"), "tried": TEXT, "seen": TEXT,
                                               "handled": BOOL}),
                          "secrets": {"checked": BOOL, "found": ListOf(TEXT)},
                          "packages": {"checked": BOOL, "missing": ListOf(TEXT), "not_allowed": ListOf(TEXT)},
                          "sample_facts": {"checked": BOOL, "unlabelled": ListOf(TEXT)}}),
        "decision": TEXT,
        "next": OneOf("", "fix", "recheck", "none"),
        "checker": OneOf("", "new chat"),
    },
    "later": ListOf({"item": TEXT, "from": OneOf(*LATER_FROM), "kind": OneOf("cut", "new idea"),
                     "decided_by": OneOf("student", "ai"), "step": INT_OR_NULL}),
    "log": ListOf({"date": DATE_FIELD, "step": OneOf(*LOG_STEPS), "student_decision": TEXT}),
}
LOCK_SCHEMA = {
    "kit_version": TEXT, "created": DATE_FIELD,
    "mark": "mark-or-null",
    "ask": "ask-or-null",
    "pick": "pick-or-null",
    "criteria": "criteria-or-null",
    "brief": "brief-or-null",
    "checks": "checks-or-null",
    "history": ListOf({"replaced": OneOf("criteria", "checks"), "on": DATE_FIELD, "kept_as": TEXT}),
    "dropped_rounds": ListOf(TEXT),
    "receipt": "receipt-or-null",
}
LOCK_MARK = dict(MARK, locked_on=TEXT)
LOCK_ASK = {"rung": OneOf(*LADDER)}
LOCK_PICK = {"option": TEXT, "form": OneOf(*FORMS), "candidate": TEXT, "candidate_form": OneOf(*CANDIDATE_FORMS),
             "ai_use": OneOf("", *AI_USES), "ai_mode": OneOf("", *AI_MODES), "count_before_launch": BOOL}
LOCK_RECEIPT = {"n": INT, "build": TEXT, "head": TEXT, "state": TEXT, "page": TEXT, "lock": TEXT, "files": "files-map"}
LOCK_CRITERIA = ListOf(CRITERION)
LOCK_BRIEF = {"user": TEXT, "job": TEXT, "core_flow": TEXT, "out_of_scope": ListOf(TEXT),
              "end_to_end": {"check": TEXT, "where": OneOf("browser", "phone")}}
LOCK_STEP = {"n": INT, "phase": OneOf(*PHASES), "change": TEXT, "files": ListOf(TEXT), "criteria": ListOf(TEXT),
             "check": TEXT, "check_minutes": NUMBER, "on_screen": BOOL}
LOCK_CHECKS = {"kit": {"name": OneOf(*KIT_NAMES), "addons": ListOf(OneOf(*ADDON_NAMES))}, "stack": TEXT,
               "counting": TEXT, "sample_data_only": BOOL, "steps": ListOf(LOCK_STEP)}

EMPTY_PART = {"text": "", "evidence": []}
EMPTY_MARK = {"metric": "", "act": "", "threshold": None, "out_of": None, "date": ""}
STARTING = {
    "discovery": {"read_on": "", "discovery_updated": "", "idea": ""},
    "questions": {"answers": [], "split": {"problem": "", "idea": ""}},
    "first_look": EMPTY_FIRST_LOOK,
    "solution": {"pains": [], "restate": {key: dict(EMPTY_PART) for key in RESTATE}, "needs": [], "raw": [],
                 "options": [], "pick": {"option": "", "why": ""}, "rehearsals": []},
    "mvbp": {"candidates": [], "pick": {"candidate": "", "why": "", "ease_flag": False, "ai_mode": ""},
             "ask": {"text": "", "rung": "", "strength": "", "takes_money": False}, "fake_door_message": "",
             "viewers": {"who": "", "kind": ""},
             "conditions": {key: {"state": "", "would_meet": "", "evidence": []} for key in CONDITIONS},
             "success_mark": dict(EMPTY_MARK), "locked": dict(EMPTY_MARK, locked_on=""), "count_before_launch": False},
    "brief": {"user": "", "job": "", "core_flow": "", "out_of_scope": [], "criteria": [],
              "success_mark": dict(EMPTY_MARK), "end_to_end": {"check": "", "where": ""}, "look": "",
              "open_questions": [], "clarifications": [], "approved_by_student": False},
    "build_steps": {"kit": {"name": "", "addons": []}, "stack": "", "sample_data_only": False, "counting": "", "list": [],
                    "approved_by_student": False},
    "repo": {"folder": "", "first_commit": ""},
    "setup": {"tool": "", "actions": [], "eyes": {"state": "", "used": "", "heading": "", "standard_failed": "",
                                                   "fallback_failed": ""}, "port": None, "rechecks": 0, "form_link": "",
              "phone": {"state": "", "words": ""}},
    "make": {"steps": [], "fixes": [], "restart_needed": False},
    "check": {"rounds": [], "decision": "", "next": "", "checker": ""},
}
# The parts --show gives their empty value when a file an earlier kit wrote lacks them (Maybe fields): 0.3.4's brief.look,
# 0.5.0's kind and first look.
ADDED_PARTS = {"brief.look": "", "kind": "", "first_look": EMPTY_FIRST_LOOK}
STARTING_LOCK = {"mark": None, "ask": None, "pick": None, "criteria": None, "brief": None, "checks": None, "history": [],
                 "dropped_rounds": [], "receipt": None}
SECTION_OF_STEP = {"solution": "solution", "mvbp": "mvbp", "brief": "brief", "build_steps": "build_steps",
                   "setup": "setup", "make": "make", "check": "check"}
STEP_NAME = {"start": "the start", "solution": "Solution", "mvbp": "MVBP", "brief": "Brief",
             "build_steps": "Build steps", "setup": "Setup", "make": "Make", "check": "Check"}


# ---------------------------------------------------------------------------
# Reading text the same way every time
# ---------------------------------------------------------------------------

def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_date(value):
    if not isinstance(value, str) or not DATE.match(value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def text(value):
    return isinstance(value, str) and value.strip() != ""


# A character with no visible glyph (fix list r9 B1), by Unicode property: the standard library gives each character's
# general category, so every format, control (but whitespace), surrogate and unassigned character goes; Unicode's own
# Default_Ignorable_Code_Point list adds what the categories miss (the combining grapheme joiner, the Hangul fillers,
# the Khmer inherent vowels, the variation selectors, the tag block), from DerivedCoreProperties.txt, since the standard
# library doesn't carry that property; and the blank braille pattern, the one blank glyph with a visible category.
DEFAULT_IGNORABLE = ((0x034F, 0x034F), (0x115F, 0x1160), (0x17B4, 0x17B5), (0x180B, 0x180F), (0x2065, 0x2065),
                     (0x3164, 0x3164), (0xFE00, 0xFE0F), (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0xE0000, 0xE0FFF))
BLANK_GLYPHS = (0x2800,)


_INVISIBLE, _PLAIN = {}, {}  # each character and each text is read once a run: the same answer, kept


def is_invisible(ch):
    known = _INVISIBLE.get(ch)
    if known is None:
        code = ord(ch)
        category = unicodedata.category(ch)
        known = _INVISIBLE[ch] = (category in ("Cf", "Cs", "Cn") or (category == "Cc" and not ch.isspace())
                                  or any(low <= code <= high for low, high in DEFAULT_IGNORABLE) or code in BLANK_GLYPHS)
    return known


def plain(value):
    """NFKC form (full-width and other compatibility letters read as plain ones), invisible characters removed,
    every apostrophe a plain "'", every space one space."""
    known = _PLAIN.get(value)
    if known is None:
        body = unicodedata.normalize("NFKC", value)
        body = "".join(ch for ch in body if not is_invisible(ch)).translate(APOSTROPHES)
        known = _PLAIN[value] = re.sub(r"[^\S\n]+", " ", body)
    return known


def same(one, other):
    """Two texts are the same when they match in NFC form with the ends trimmed."""
    return unicodedata.normalize("NFC", one).strip() == unicodedata.normalize("NFC", other).strip()


def folded(value):
    return re.sub(r"\s+", " ", plain(value)).strip().lower()


def undotted(value):
    """Acronyms written with dots read as one word: M.V.P. is MVP."""
    return re.sub(r"\b((?:[A-Za-z]\.){2,})", lambda m: m.group(1).replace(".", ""), value)


def find_phrase(value, phrase, case_matters=False):
    """Whether the phrase is in the text as whole words. Hyphens, underscores and slashes count as spaces,
    and any spacing matches."""
    body = undotted(plain(value)).translate(HYPHENS)
    target = phrase.translate(HYPHENS)
    if not case_matters:
        body, target = body.lower(), target.lower()
    pattern = r"(?<![\w])" + r"\s+".join(re.escape(part) for part in target.split()) + r"(?![\w])"
    return re.search(pattern, body) is not None


def found_phrases(value, phrases, case_matters=False):
    return [p for p in phrases if find_phrase(value, p, case_matters)]


def words(value):
    return [w for w in plain(value).split() if re.search(r"[^\W_]", w)]


def tokens(value):
    """Lower-case words for the copy checks (6 words in a row). Number words read as digits."""
    found = re.findall(r"[^\W_]+(?:'[^\W_]+)?", folded(value))
    return [NUMBER_DIGITS.get(w, w) for w in found]


def ngrams(value, n=NGRAM):
    t = tokens(value)
    return {" ".join(t[i:i + n]) for i in range(len(t) - n + 1)}


def quote_key(value):
    return folded(value).strip(" .,!?;:\"'\u201c\u201d")


QUOTE_MIN_WORDS = 4


def quote_corpus(student, disc):
    """What a double-quoted part may be, whole, to be skipped by the word checks: an interview's quote, a
    thing raised on its own, a checked source quote from Discover, or a student field. Each whole text and
    each of its sentences counts, when it has 4 or more words; a part of a sentence doesn't."""
    texts = [v for _, v in student if text(v)]
    if disc is not None:
        texts += [v for v in disc.quote_strings() if text(v)]
    corpus = set()
    for value in texts:
        for part in [value] + sentences(value):
            if len(words(part)) >= QUOTE_MIN_WORDS:
                corpus.add(quote_key(part))
    corpus.discard("")
    return corpus


def without_real_quotes(value, corpus):
    """The text with each double-quoted part removed only when that whole part is a real quote or the
    student's own words (quote_corpus). Quotes AI wrote stay in and are checked."""
    def drop(match):
        inner = quote_key(match.group(1))
        real = inner and len(words(match.group(1))) >= QUOTE_MIN_WORDS and inner in corpus
        return " " if real else match.group(0)
    value = re.sub(r"\u201c([^\u201d]*)\u201d", drop, value)
    return re.sub(r'"([^"]*)"', drop, value)


def without_screen_words(value, shows):
    """The text with the brief's screen words (shows) taken out wherever they appear, quoted or not, in any letter
    case: the product's own words, which a check, a criterion or evidence must hold (rules T14 and E5), passed the
    word checks in their own field. The privacy checks still read them."""
    out = plain(value)
    for words_ in sorted(shows, key=len, reverse=True):
        parts = [re.escape(w) for w in re.findall(r"\S+", words_)]
        if parts:
            # The words with their end punctuation, if any, and their quote marks, so no lone mark is left behind.
            out = re.sub(r"[\"\u201c]?" + r"\s+".join(parts) + r"[.!?,;:]*[\"\u201d]?", " ", out, flags=re.I)
    # A quote of 3 words or more that is part of an approved screen line is the product's own words too (fix list r9 A3):
    # 'read "Nothing was charged."' passes where the whole line does. A shorter quote is read as written.
    keys = [" " + question_key(x) + " " for x in shows]

    def quoted(match):
        inner = " " + question_key(match.group(0)) + " "
        return " " if len(inner.split()) >= 3 and any(inner in key for key in keys) else match.group(0)
    # In double, curly or single quotes alike (fix list r10 A8); plain() has made every curly single quote a "'", and a
    # single quote opens and closes only beside a space or punctuation, so an apostrophe inside a word never does.
    return re.sub(r"\"[^\"\n]+\"|\u201c[^\u201d\n]+\u201d|(?<![\w'])'[^'\n]+?'(?![\w'])", quoted, out)


def question_key(value):
    """A question as its words only (fix list r8 E2): letter case, punctuation and spacing aside."""
    return " ".join(re.findall(r"[^\W_]+", plain(value).casefold()))


def open_markers(value):
    """Every bracketed part, of any bracket kind, that holds a clarification marker (rule B4)."""
    return [m.group(0) for m in BRACKETED.finditer(plain(value)) if CLARIFY_MARKER.search(m.group(0))]


def without_markers(value):
    """The text with each open clarification marker in brackets taken out (rule W4)."""
    return BRACKETED.sub(lambda m: " " if CLARIFY_MARKER.search(m.group(0)) else m.group(0), plain(value))


def has_dash(value):
    raw = unicodedata.normalize("NFC", value)
    return any(ch in raw for ch in DASHES) or DOUBLE_HYPHEN.search(raw) is not None


def mixed_script(value):
    """A word that mixes Latin letters with Cyrillic or Greek ones (rule W5)."""
    for word in re.findall(r"[^\W\d_]+", unicodedata.normalize("NFC", value)):
        scripts = {unicodedata.name(ch, "?").split()[0] for ch in word}
        if "LATIN" in scripts and scripts & {"CYRILLIC", "GREEK"}:
            return word
    return ""


def sentences(value):
    """Sentences as data.md splits them: after . ! or ? (a closing bracket or quote may follow) when the
    next word starts with a capital letter, a digit, or an opening bracket or quote; and at a line break."""
    body = plain(value)
    return [part for part in re.split(r"[.!?][)\]\"'\u201d\u2019]*\s+(?=[(\[\"\u201c]?[A-Z0-9])|\n+", body)
            if part.strip()]


QUOTE_SPAN = re.compile(r'"[^"\n]*"|\u201c[^\u201d\n]*\u201d')


def long_sentence(value):
    """A sentence of 25 words or more, a quote in double quotes counting as one word (rules.md: "under 25 words, except
    quotes", fix list r9 D): evidence quoting the page's lines is never split for their sake."""
    value = QUOTE_SPAN.sub("quote", value)
    for sentence in sentences(value):
        if len(words(sentence)) >= 25:
            return sentence
    return ""


def has_number(value):
    return re.search(r"\d", value) is not None or bool(found_phrases(value, NUMBER_WORDS))


def reserved_email(domain, name=""):
    """A test address, exactly: a reserved example domain (or a name under one), a name ending .test, .example
    or .invalid, or one letter on each side of the @ and of each dot, such as a@b.c (no real domain has one-letter
    labels only). Only reserved names count: test.com, for one, is a real, registered domain (fix list, Nov 9)."""
    domain = domain.lower().rstrip(".")
    name = name.lower()
    labels = domain.split(".")
    return (domain in RESERVED_DOMAINS or any(domain.endswith("." + d) for d in RESERVED_DOMAINS)
            or any(domain.endswith(e) for e in RESERVED_ENDINGS) or domain in ("test", "example", "invalid")
            or (len(name) == 1 and all(len(label) == 1 for label in labels)))


# Number words join as digits do (fix list r10 A1): by a space, a dash or a dot. A comma joins two groups of two words
# or more ("nine one seven, five five five, ..."), as a phone number is read out; a comma after single words makes a list
# ("one, two, three, ... eight"), never a phone number.
SPELLED_GROUP = re.compile(r"\b(?:" + "|".join(DIGIT_WORDS) + r")(?:[\s.-]+(?:" + "|".join(DIGIT_WORDS) + r")\b)*", re.I)
PHONE_DIGITS = 7  # a phone number spelled out in number words: 7 of them or more in a row


def mask(pattern, value):
    """The text with each match of the pattern blanked out by as many spaces, so what is left keeps its places."""
    return pattern.sub(lambda m: " " * len(m.group(0)), value)


# A web address's numbers are its own, never a phone number (fix list r8 B1): a map link's coordinates, a page id. A
# tel: or sms: link isn't a web address and is read. A phone number written only inside a web address is a published
# limit (data.md, Known limits).
WEB_LINK = re.compile(r"\bhttps?://[^\s\"'<>()\[\]{}]+", re.I)
PHONE_TOKEN = re.compile(r"[^\W_]+")
# An HTML character reference: named (&nbsp;), decimal (&#160;) or hex (&#x2011;). html.unescape decides what it is.
CHAR_REF = re.compile(r"&(?:#[0-9]{1,7}|#[xX][0-9a-fA-F]{1,6}|[A-Za-z][A-Za-z0-9]{1,31});?")
# A time of day is a time, never a group of a phone number (08:30:00).
PHONE_CLOCK = re.compile(r"(?<![\w.:])\d{1,2}:\d{2}(?::\d{2})?(?![\w:])")
GAP_MARKS = 3  # at most this many marks between two groups ("917 -- 555", "917...555")


def aligned(value, phone=False):
    """A text as the contact scan reads it, with where each of its characters came from, so the scan and the page's
    redaction read the very same thing (fix list r10 A1, r11 A5): every HTML character reference decoded first (&nbsp;,
    &#160;, &minus;), each character then in its compatibility form (full-width digits and signs), every apostrophe a
    plain one, and characters with no visible glyph left out. phone=True also reads, by Unicode category, every dash a
    hyphen (Pd), every space a space (Zs), every opening or closing bracket a space (Ps, Pe) and any script's digits
    plain digits. Returns (body, starts, ends): body[i] came from value[starts[i]:ends[i]]."""
    out, starts, ends = [], [], []

    def add(ch, start, end):
        if is_invisible(ch):
            return
        compat = unicodedata.normalize("NFKC", ch)
        ch = compat if len(compat) == 1 else ch
        if phone:
            category = unicodedata.category(ch)
            if category == "Pd":
                ch = "-"
            elif category == "Zs" or category in ("Ps", "Pe"):
                ch = " "
            elif ch.isdecimal():
                ch = str(unicodedata.decimal(ch))
        else:
            ch = ch.translate(APOSTROPHES)
        out.append(ch)
        starts.append(start)
        ends.append(end)
    pos = 0
    for ref in CHAR_REF.finditer(value):
        for i in range(pos, ref.start()):
            add(value[i], i, i + 1)
        decoded = html.unescape(ref.group(0))
        if decoded == ref.group(0):
            for i in range(ref.start(), ref.end()):
                add(value[i], i, i + 1)
        else:
            for ch in decoded:
                add(ch, ref.start(), ref.end())
        pos = ref.end()
    for i in range(pos, len(value)):
        add(value[i], i, i + 1)
    return "".join(out), starts, ends


def phone_body(value):
    """A text as the phone scan reads it (aligned, phone=True)."""
    return aligned(value, phone=True)


def joins_groups(gap):
    """Whether what sits between two groups of digits joins them into one number (fix list r11 A5), by what each character
    is, never from a list of characters: any run of spaces, one line break at most (a number wrapped onto the next line;
    a blank line ends it), and up to three marks, a mark being any punctuation or symbol by Unicode category (P or S: a
    hyphen, a minus sign, a dot, a middle dot, a slash, an underscore). Three things end the run instead: a comma (a
    list), a currency sign (a price, category Sc) and a plus sign (the start of another number)."""
    if not gap:
        return False
    marks = 0
    for ch in gap:
        if ch.isspace():
            continue
        category = unicodedata.category(ch)
        if ch in ",+" or category == "Sc" or category[0] not in "PS":
            return False
        marks += 1
    return marks <= GAP_MARKS and len(re.findall(r"\r\n|\r|\n", gap)) <= 1


NANP_LEAD = "23456789"


def nanp(groups):
    """A North American number by its groups: an area code and an exchange that start 2 to 9, as 3-3-4, 3-7 or 10
    digits in one, with the country code 1 before it or not."""
    if len(groups) > 1 and groups[0] == "1":
        groups = groups[1:]
    elif len(groups) == 1 and len(groups[0]) == 11 and groups[0][0] == "1":
        groups = [groups[0][1:]]
    lens = [len(g) for g in groups]
    whole = "".join(groups)
    return lens in ([3, 3, 4], [3, 7], [10]) and whole[0] in NANP_LEAD and whole[3] in NANP_LEAD


def national(groups):
    """A number written with its national trunk 0 (020 7946 0958, 07700 900123, 06 1234 5678): 2 to 5 groups of 2 to 8
    digits, 10 or 11 in all, the first of 2 to 5 digits starting with one 0."""
    first = groups[0]
    return (first[:1] == "0" and first[:2] != "00" and 2 <= len(first) <= 5 and 2 <= len(groups) <= 5
            and all(2 <= len(g) <= 8 for g in groups) and 10 <= sum(len(g) for g in groups) <= 11)


def phone_groups(groups, plus):
    """Whether a run of digit groups is a phone number's. With a plus sign before it, or starting 00: 8 to 15 digits
    after the plus or the 00, the first not 0 (no country code starts with 0), is an international number, whatever
    else it could be (fix list r11 A5: privacy wins a tie, so "+25 000 000 visits" and an order number from 00 read as
    one; the refusal says how to write them instead). Else a North American or a national number anywhere in the run."""
    whole = "".join(groups)
    if plus:
        return 8 <= len(whole) <= 15 and whole[0] != "0"
    if whole.startswith("00") and 8 <= len(whole) - 2 <= 15 and whole[2] != "0":
        return True
    for i in range(len(groups)):
        for j in range(i + 1, len(groups) + 1):
            if nanp(groups[i:j]) or national(groups[i:j]):
                return True
    return False  # a local 3-4 alone (555-0134) has a part or room number's shape (450-1200): published, data.md


_PHONE_SPANS = {}


def phone_spans(value):
    """Where the phone numbers are in a text, as (start, end) in the text as given, for the scan (rule P1) and the page's
    redaction alike (fix list r11 A5: one function, so nothing the scan refuses shows unredacted): runs of digit groups
    whose grouping is a phone number's (phone_groups), joined as joins_groups says, read in phone_body's form (entities
    decoded, dashes, spaces and digits by category); and 7 or more number words in a row. Dates, times of day and web
    addresses are blanked first."""
    if value in _PHONE_SPANS:
        return _PHONE_SPANS[value]
    body, starts, ends = phone_body(value)
    words_body = body
    body = mask(PHONE_CLOCK, mask(DATE_RUN, mask(WEB_LINK, body)))
    out, run = [], []

    def flush():
        if run and all(t.group(0).isdigit() for t in run):
            start = before = run[0].start()
            while before > 0 and body[before - 1] in " \t":
                before -= 1
            plus = before > 0 and body[before - 1] == "+"
            if phone_groups([t.group(0) for t in run], plus):
                first = before - 1 if plus else start
                out.append((starts[first], ends[run[-1].end() - 1]))
        run.clear()
    for token in PHONE_TOKEN.finditer(body):
        if not any(ch.isdigit() for ch in token.group(0)):
            flush()
            continue
        if run and not joins_groups(body[run[-1].end():token.start()]):
            flush()
        run.append(token)
    flush()
    # Number words (five five five one two three four): runs joined by a comma between groups of two words or more.
    runs, last = [], None
    for m in SPELLED_GROUP.finditer(words_body):
        n = len(re.findall(r"[A-Za-z]+", m.group(0)))
        if last is not None and n >= 2 and last[1] >= 2 and re.fullmatch(r"\s*,\s*", words_body[last[0]:m.start()]):
            runs[-1] = (runs[-1][0], m.end(), runs[-1][2] + n)
        else:
            runs.append((m.start(), m.end(), n))
        last = (m.end(), n)
    out += [(starts[a], ends[b - 1]) for a, b, n in runs if n >= PHONE_DIGITS]
    merged = []
    for start, end in sorted(out):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    _PHONE_SPANS[value] = merged
    return merged


def phone_like(value):
    """A phone number in the text (rule P1): phone_spans finds one."""
    return bool(phone_spans(value))


def contact_spans(value):
    """Every email address and phone number in a text, as (start, end, kind) in the text as given, for the scan and the
    page's redaction alike: emails (written out, or with [at] and [dot]) read in aligned's form, phone numbers by
    phone_spans. Where two overlap, the earlier one stands."""
    body, starts, ends = aligned(value)
    found = [(starts[m.start()], ends[m.end() - 1], "email", m) for pattern in (EMAIL, OBFUSCATED_EMAIL)
             for m in pattern.finditer(body)]
    found += [(a, b, "phone", None) for a, b in phone_spans(value)]
    out = []
    for item in sorted(found, key=lambda x: (x[0], -x[1])):
        if not out or item[0] >= out[-1][1]:
            out.append(item)
    return out


def has_contact(value):
    """Any email address, or a phone number: for the student's answers."""
    return bool(contact_spans(value))


def redact(value):
    """A student field as the page shows it: every email address "[an email]" and every phone number "[a phone number]"
    (fix list 3.10), exactly where the scan finds them (contact_spans). Everything else stays as written."""
    if not isinstance(value, str) or not value:
        return value
    out = value
    for start, end, kind, _ in reversed(contact_spans(value)):
        if (kind == "phone" and start > 0 and unicodedata.category(out[start - 1]) == "Ps"
                and any(unicodedata.category(ch) == "Pe" for ch in out[start:end])):  # (212) 555-0134 goes whole
            start -= 1
        out = out[:start] + ("[an email]" if kind == "email" else "[a phone number]") + out[end:]
    return out


def product_contact(value):
    """For product-bound text: an email that isn't a test address, an email written with [at] and [dot], or a phone
    number, as contact_spans finds them."""
    for _, _, kind, match in contact_spans(value):
        if kind == "phone":
            return "a phone number"
        if match.re is OBFUSCATED_EMAIL or not reserved_email(match.group(1), match.group(0).split("@", 1)[0]):
            return "an email address"
    return ""


def term_pattern(phrase):
    """A T7 word as a pattern: the spaces between its parts are optional (login, log in, log-in)."""
    target = phrase.translate(HYPHENS).lower()
    return r"(?<![\w])" + r"\s*".join(re.escape(part) for part in target.split()) + r"(?![\w])"


TERM_PATTERNS = None


def is_negation(word):
    return word in NEGATIONS or word.endswith("n't")


def unnegated(value, phrase):
    """Whether the phrase appears without the clause saying it isn't there (rule T7): a negation right
    before it (only GOVERN_GAP words or other T7 words in between), or the rest of the clause saying it
    isn't built, taken or needed yet, or that it comes in Session 3 or Launch."""
    global TERM_PATTERNS
    if TERM_PATTERNS is None:
        TERM_PATTERNS = [re.compile(term_pattern(p) + r"$") for p in NOT_IN_SESSION_2]
    body = plain(value).translate(HYPHENS).lower()
    for match in re.finditer(term_pattern(phrase), body):
        before = re.split(r"[.;:!?](?=\s|$)|\n|\bbut\b", body[:match.start()])[-1]
        after = re.split(r"[.;:!?](?=\s|$)|\n|\bbut\b", body[match.end():])[0]
        if NOT_THERE.search(after):
            continue
        if phrase.startswith("charge") and CHARGE_PHRASES.search(body[max(0, match.start() - 4):match.end()]):
            continue  # "in charge", "free of charge"
        rest = before
        governed = False
        while True:
            rest = rest.rstrip(" ")  # a comma breaks the chain: "Paid or not, the checkout page" is refused
            term = next((m for m in (tp.search(rest) for tp in TERM_PATTERNS) if m), None)
            if term is not None:
                rest = rest[:term.start()]
                continue
            last = re.search(r"([\w']+)$", rest)
            if last is None:
                break
            word = last.group(1)
            if word in GOVERN_GAP:
                rest = rest[:last.start()].rstrip(" ")
                if word in ("or", "and"):  # "no account or password": one listed thing before or, and
                    item = re.search(r"([\w']+)$", rest)
                    if item is not None and not is_negation(item.group(1)) and item.group(1) not in GOVERN_GAP:
                        rest = rest[:item.start()]
                continue
            governed = is_negation(word)
            break
        if not governed:
            return True
    return False


def saying_words(metric):
    """The backstop on a success mark's description (rule M14)."""
    body = plain(metric).translate(HYPHENS).lower()
    toks = re.findall(r"[a-z0-9']+", body)
    hits = [t for i, t in enumerate(toks) if t in METRIC_VERBS and (i == 0 or toks[i - 1] in VERB_AFTER)]
    return hits + found_phrases(metric, METRIC_WORDS)


REPORT_FILLER = set(CLAIM_WORDS + FILLER_WORDS + [
    "yes", "yeah", "yep", "yup", "no", "nope", "nah", "i", "i'm", "im", "see", "saw", "seen", "seeing", "there", "here",
    "shows", "showing", "shown", "show", "page", "screen", "app", "fine", "can", "on", "do", "does", "did", "loaded",
    "loads", "load", "opened", "open", "opens", "appears", "appeared", "came", "up", "me", "my", "to", "of", "what",
    "you", "said", "says", "nothing", "something", "thing", "same", "before", "again", "just", "like", "really"])


# A web address in a student's report (rule Y5): a scheme, localhost, www., or a machine's address written as numbers,
# with or without its port (127.0.0.1:8081, [::1]:3000), so the kit's localhost and the same place by number are
# refused alike (fix list A7).
WEB_ADDRESS = re.compile(r"https?://|\blocalhost\b|\bwww\.|(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?(?![\w.])|"
                         r"\[[0-9a-f:]*:[0-9a-f:]*\](?::\d+)?", re.I)


def unquoted_words(value):
    """The builder's own words in a piece of evidence: what sits inside double quotes (the page's words, quoted
    word for word) is taken out before the builder check (rule E3)."""
    body = plain(value)
    body = re.sub(r"\u201c[^\u201d]*\u201d", " ", body)
    return re.sub(r'"[^"]*"', " ", body)


def report_claim_only(value):
    """A student's report made only of yes, no, seeing and claim words (rule Y5)."""
    toks = re.findall(r"[a-z0-9']+", plain(value).lower())
    return all(t in REPORT_FILLER for t in toks)


def image_key(folder, path):
    """One image by its contents (rule E4): two copies or a link to one image are the same screenshot."""
    try:
        return hashlib.sha256((folder / pathlib.PurePosixPath(path.replace("\\", "/"))).resolve().read_bytes()).hexdigest()
    except OSError:
        return pathlib.PurePath(path).as_posix().lower()


def claim_only(value):
    """Evidence made of nothing but claim words and filler, once symbols and emoji are taken out (rule E2)."""
    toks = re.findall(r"[a-z0-9']+", plain(value).lower())
    if not toks:
        return True
    return all(t in CLAIM_WORDS or t in FILLER_WORDS or t.isdigit() for t in toks) and any(t in CLAIM_WORDS for t in toks)


def only_dont_know(value):
    """A why that only says the student doesn't know (rules O11 and M7)."""
    body = re.sub(r"\s+", " ", re.sub(r"[^\w' ]+", " ", folded(value))).strip()
    return body in DONT_KNOW or body in [f"{a}, {b}" for a in DONT_KNOW for b in DONT_KNOW]


def start_of(value, n=8):
    shown = " ".join(plain(value).split()[:n])
    return shown + (" ..." if len(plain(value).split()) > n else "")


def plural(n, one, many):
    return f"{n} {one if n == 1 else many}"


def page_of(link):
    """Two links to the same page (ignoring #fragment and ?query) are one page (Discover's rule)."""
    return re.sub(r"[#?].*$", "", str(link)).rstrip("/").lower()


def grade(items, needs_number):
    """Discover's own label for an assumption's web findings, copied unchanged from Discover's renderer."""
    sides = {}
    for side in ("for", "against"):
        counted = [i for i in items if i.get("side") == side and i.get("result") == "counts"]
        sides[side] = {
            "voices": len({str(i.get("voice", "")).strip().lower() for i in counted}),
            "pages": len({page_of(i.get("link", "")) for i in counted}),
            "acted": any(text(i.get("did")) or i.get("kind") != "own words" for i in counted),
            "number": any(i.get("kind") == "number" for i in counted),
        }
    f, a = sides["for"], sides["against"]
    if f["voices"] == 0 and a["voices"] == 0:
        status = "nothing"
    elif f["voices"] > 0 and a["voices"] > 0:
        status = "mixed"
    else:
        name, side = ("supported", f) if f["voices"] else ("contradicted", a)
        if side["voices"] < 2 or side["pages"] < 2 or not side["acted"] or (needs_number and not side["number"]):
            status = "thin"
        else:
            status = name
    counted = [i for i in items if i.get("result") == "counts" and i.get("side") in ("for", "against")]
    return {"status": status, "for": f["voices"], "against": a["voices"],
            "pages": len({page_of(i.get("link", "")) for i in counted})}


# ---------------------------------------------------------------------------
# Collecting problems
# ---------------------------------------------------------------------------

class Check:
    def __init__(self):
        self.problems = []

    def refuse(self, rule, message):
        if rule not in REFUSALS:
            raise KeyError(rule)
        self.problems.append(f"{message} (rule {rule})")

    def need(self, condition, rule, message):
        if not condition:
            self.refuse(rule, message)
        return bool(condition)


def shape(c, value, spec, where):
    """Check field shapes: F1 missing, F2 unknown, F3 type, F4 allowed values, F5 dates."""
    if isinstance(spec, dict):
        if not isinstance(value, dict):
            c.refuse("F3", f"{where} must be an object with the fields {', '.join(spec)}.")
            return
        for key in spec:
            if key not in value and not isinstance(spec[key], Maybe):
                c.refuse("F1", f'{where}: the field "{key}" is missing.')
        for key in value:
            if key not in spec:
                c.refuse("F2", f'{where}: unknown field "{key}". Allowed fields: {", ".join(spec)}.')
        for key, sub in spec.items():
            if key in value:
                shape(c, value[key], sub.spec if isinstance(sub, Maybe) else sub, f"{where}.{key}")
    elif isinstance(spec, ListOf):
        if not isinstance(value, list):
            c.refuse("F3", f"{where} must be a list.")
            return
        for index, entry in enumerate(value):
            shape(c, entry, spec.item, f"{where}[{index}]")
    elif isinstance(spec, OneOf):
        if not isinstance(value, str):
            c.refuse("F3", f"{where} must be text.")
        elif value not in spec.values:
            allowed = ", ".join(f'"{v}"' for v in spec.values)
            c.refuse("F4", f'{where} is "{value}", but it must be one of: {allowed}.')
    elif spec == TEXT:
        c.need(isinstance(value, str), "F3", f"{where} must be text.")
    elif spec == INT:
        c.need(is_int(value), "F3", f"{where} must be a whole number.")
    elif spec == INT_OR_NULL:
        c.need(value is None or is_int(value), "F3", f"{where} must be a whole number or null.")
    elif spec == NUMBER:
        c.need(is_number(value), "F3", f"{where} must be a number.")
    elif spec == BOOL:
        c.need(isinstance(value, bool), "F3", f"{where} must be true or false.")
    elif spec == DATE_FIELD:
        if not isinstance(value, str):
            c.refuse("F3", f"{where} must be text.")
        else:
            c.need(is_date(value), "F5", f'{where} is "{value}", but it must be a real date written YYYY-MM-DD.')
    elif spec == REF:
        keyed_shape(c, value, where, "from", REF_KEYS, REF_OPTIONAL, REF_FIELD, "citation")
    elif spec in (EVIDENCE, EVIDENCE_OR_NULL):
        if value is None and spec == EVIDENCE_OR_NULL:
            return
        keyed_shape(c, value, where, "kind", EVIDENCE_KEYS, {}, None, "evidence")


def keyed_shape(c, value, where, key_name, keys_by_kind, optional_by_kind, fields, what):
    """A citation or an evidence object: its kind field picks which other fields it has."""
    if not isinstance(value, dict):
        c.refuse("F3", f'{where} must be {what} object with a "{key_name}" field.')
        return
    if key_name not in value:
        c.refuse("F1", f'{where}: the field "{key_name}" is missing.')
        return
    kind = value[key_name]
    if not isinstance(kind, str):
        c.refuse("F3", f"{where}.{key_name} must be text.")
        return
    if kind not in keys_by_kind:
        allowed = ", ".join(f'"{k}"' for k in keys_by_kind)
        c.refuse("F4", f'{where}.{key_name} is "{kind}", but it must be one of: {allowed}.')
        return
    keys = keys_by_kind[kind]
    optional = optional_by_kind.get(kind, [])
    for key in keys:
        if key not in value:
            c.refuse("F1", f'{where}: the field "{key}" is missing (a "{kind}" {what} needs it).')
    for key in value:
        if key != key_name and key not in keys and key not in optional:
            c.refuse("F2", f'{where}: unknown field "{key}" for a "{kind}" {what}. Allowed: {key_name}, '
                           f'{", ".join(keys + optional) or "nothing else"}.')
    for key in keys + optional:
        if key in value:
            shape(c, value[key], fields[key] if fields else TEXT, f"{where}.{key}")


def broken_characters(c, value, where):
    if isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            c.refuse("F6", f"{where} holds a broken character that can't be saved as text. Retype that part.")
            return
        bad = [ch for ch in value if (ord(ch) < 32 and ch not in "\n\t") or ord(ch) == 127 or ch == "\ufffd"]
        if bad:
            c.refuse("F6", f"{where} holds a control or replacement character (U+{ord(bad[0]):04X}). Remove it.")
    elif isinstance(value, list):
        for index, entry in enumerate(value):
            broken_characters(c, entry, f"{where}[{index}]")
    elif isinstance(value, dict):
        for key, entry in value.items():
            broken_characters(c, entry, f"{where}.{key}")


# ---------------------------------------------------------------------------
# The Discover file, read only
# ---------------------------------------------------------------------------

class Discovery:
    """The parts of discovery.json Build cites. Read defensively: Discover's own page checked the file."""

    def __init__(self, raw):
        self.raw = raw
        self.assumptions = {a["id"]: a for a in raw.get("assumptions", []) if isinstance(a, dict) and "id" in a}
        self.interviews = [i for i in raw.get("interviews", []) if isinstance(i, dict) and "id" in i]
        self.by_interview = {i["id"]: i for i in self.interviews}
        self.problems = {p["id"]: p for p in raw.get("problems", []) if isinstance(p, dict) and "id" in p}
        self.results = {}
        for result in (raw.get("evidence") or {}).get("results", []) or []:
            if isinstance(result, dict) and isinstance(result.get("items"), list):
                self.results[result.get("assumption")] = [i for i in result["items"] if isinstance(i, dict)]
        self.idea = raw.get("idea") if isinstance(raw.get("idea"), dict) else {}
        self.groups = {}
        for interview in self.interviews:
            for finding in interview.get("new_findings", []) or []:
                if isinstance(finding, dict) and isinstance(finding.get("group"), str):
                    group = self.groups.setdefault(finding["group"], {"kind": finding.get("kind"),
                                                                       "about": finding.get("about", ""),
                                                                       "interviews": [], "quotes": []})
                    if interview["id"] not in group["interviews"]:
                        group["interviews"].append(interview["id"])
                    group["quotes"].append(finding.get("quote", ""))
        picked = [p for p in self.problems.values() if p.get("picked") is True]
        self.picked_problem = picked[0] if raw.get("entry") == "area" and len(picked) == 1 else None

    def facts(self, interview_id):
        interview = self.by_interview.get(interview_id) or {}
        return [f for f in interview.get("facts", []) or [] if isinstance(f, dict)]

    def quote_strings(self):
        """Real quotes only: interview facts, things raised on their own, and Discover's checked source quotes."""
        yield from self.interview_quotes()
        for items in self.results.values():
            for item in items:
                if isinstance(item.get("quote"), str):
                    yield item["quote"]
        for problem in self.problems.values():
            for item in problem.get("items", []) or []:
                if isinstance(item, dict) and isinstance(item.get("quote"), str):
                    yield item["quote"]

    def interview_lines(self):
        """Interview text for the 6-word copy check: every quote and each interview's who line."""
        yield from self.interview_quotes()
        for interview in self.interviews:
            if isinstance(interview.get("who"), str):
                yield interview["who"]

    def interview_quotes(self):
        for interview in self.interviews:
            for fact in interview.get("facts", []) or []:
                if isinstance(fact, dict) and isinstance(fact.get("quote"), str):
                    yield fact["quote"]
            for finding in interview.get("new_findings", []) or []:
                if isinstance(finding, dict) and isinstance(finding.get("quote"), str):
                    yield finding["quote"]

    def all_strings(self, value=None):
        value = self.raw if value is None else value
        if isinstance(value, str):
            yield value
        elif isinstance(value, list):
            for entry in value:
                yield from self.all_strings(entry)
        elif isinstance(value, dict):
            for entry in value.values():
                yield from self.all_strings(entry)

    def web_label(self, aid):
        """What Discover's page says about an assumption's web findings, in Discover's words."""
        a = self.assumptions.get(aid, {})
        if aid in self.results:
            g = grade(self.results[aid], bool(a.get("needs_number")))
            return f'{LABELS[g["status"]]} ({g["for"]} for, {g["against"]} against, on {plural(g["pages"], "page", "pages")})'
        problem = self.picked_problem
        if problem is not None and folded(str(problem.get("statement", ""))).rstrip(".") == folded(str(a.get("statement", ""))).rstrip("."):
            voices, pages = problem_voices(problem)
            return f'Checked in Find problems: {plural(voices, "person or source", "people or sources")} on {plural(pages, "page", "pages")}'
        return "Not searched on the web"


def problem_voices(problem):
    items = [i for i in problem.get("items", []) or [] if isinstance(i, dict)
             and i.get("side") == "for" and i.get("result") == "counts"]
    return len({str(i.get("voice", "")).strip().lower() for i in items}), len({page_of(i.get("link", "")) for i in items})


def read_discovery(folder):
    path = folder / "discovery.json"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    if not (isinstance(raw, dict) and isinstance(raw.get("assumptions"), list)
            and isinstance(raw.get("interviews"), list) and isinstance(raw.get("problems"), list)
            and isinstance(raw.get("evidence"), dict) and isinstance(raw.get("idea"), dict)
            and isinstance(raw["evidence"].get("results"), list)):
        return None
    return Discovery(raw)


def interview_number(interview_id):
    return str(interview_id)[1:] if str(interview_id).startswith("I") else str(interview_id)


FACT_KIND = {"did": "Something they did", "said would": "Said they would", "opinion": "Opinion"}
FACT_SIDE = {"for": "backs it", "against": "points the other way", "context": "background"}
SOURCE_LABEL = {"student": "Your words", "checked sources": "From the checked sources",
                "ai guess": "AI's guess, to test", "interviews": "From your interviews"}


def resolve(c, ref, where, start, disc, answers, allowed=None):
    """Check one citation and return what the page shows for it, or None when it doesn't resolve."""
    kind = ref["from"]
    if allowed is not None and kind not in allowed:
        c.refuse("C1", f'{where} is a "{kind}" citation, which isn\'t allowed here. Allowed: {", ".join(allowed)}.')
        return None
    if start in ANSWER_STARTS and kind in DISCOVER_REFS:
        c.refuse("C1", f'{where} cites Discover ("{kind}"), but this Build started from the student\'s answers, not Discover.')
        return None
    if start == "discover" and kind == "answer":
        c.refuse("C1", f"{where} cites an answer, but this Build started from Discover.")
        return None
    if kind == "ai guess":
        if not c.need(text(ref["text"]), "C5", f"{where} is an AI guess with empty text."):
            return None
        return {"tags": ["AI's guess, to test"], "text": ref["text"], "where": "", "link": "", "firm": False,
                "kind": kind}
    if kind == "unknown":
        return {"tags": ["Unknown"], "text": "unknown", "where": "", "link": "", "firm": False, "kind": kind}
    if kind == "use":
        return {"tags": ["Used the MVBP"], "text": ref["did"], "where": f'{ref["who"]} \u00b7 {ref["date"]}',
                "link": "", "firm": True, "kind": kind}
    if kind == "answer":
        n = ref["question"]
        if not c.need(n in answers, "C2", f"{where} cites answer {n}, which isn't there."):
            return None
        shown = answers[n]
        if "quote" in ref:
            ok = text(ref["quote"]) and unicodedata.normalize("NFC", ref["quote"].strip()) in unicodedata.normalize("NFC", answers[n])
            if not c.need(ok, "C3", f'{where}: the quote "{start_of(ref["quote"])}" is not part of answer {n} word for word.'):
                return None
            shown = ref["quote"]
        return {"tags": ["Your words, not checked"], "text": shown, "where": f"Your answer to question {n}",
                "link": "", "firm": False, "kind": kind}
    if disc is None:
        return None  # A1 already says why
    if kind in ("interview", "raised"):
        interview = disc.by_interview.get(ref["interview"])
        if not c.need(interview is not None, "C2", f'{where} cites interview "{ref["interview"]}", which isn\'t on your Discover page.'):
            return None
        place = f'Interview {interview_number(interview["id"])}: {interview.get("who", "")}'.rstrip(": ")
        if kind == "interview":
            for fact in disc.facts(interview["id"]):
                if isinstance(fact.get("quote"), str) and same(fact["quote"], ref["quote"]):
                    reply = bool(fact.get("reply_to_flag"))
                    tags = [FACT_KIND.get(fact.get("kind"), str(fact.get("kind"))),
                            "reply to a flagged question: background" if reply else FACT_SIDE.get(fact.get("side"), ""),
                            str(fact.get("tag", ""))]
                    firm = fact.get("kind") == "did" and fact.get("side") == "for" and not reply
                    return {"tags": [t for t in tags if t], "text": fact["quote"], "where": place, "link": "",
                            "firm": firm, "kind": kind, "assumption": fact.get("assumption", "")}
            c.refuse("C3", f'{where}: the quote "{start_of(ref["quote"])}" is not word for word one of '
                           f'interview {interview_number(interview["id"])}\'s facts.')
            return None
        for finding in interview.get("new_findings", []) or []:
            if isinstance(finding, dict) and isinstance(finding.get("quote"), str) and same(finding["quote"], ref["quote"]):
                firm = finding.get("kind") != "solution idea"
                return {"tags": ["Raised on their own", str(finding.get("kind", ""))], "text": finding["quote"],
                        "where": place, "link": "", "firm": firm, "kind": kind, "group": finding.get("group")}
        c.refuse("C3", f'{where}: the quote "{start_of(ref["quote"])}" is not word for word one of the things '
                       f'interview {interview_number(interview["id"])} raised on their own.')
        return None
    if kind == "group":
        group = disc.groups.get(ref["group"])
        if not c.need(group is not None, "C2", f'{where} cites the group "{ref["group"]}", which isn\'t on your Discover page.'):
            return None
        return {"tags": [f'Raised on their own in {plural(len(group["interviews"]), "interview", "interviews")}',
                         str(group["kind"])], "text": group["about"], "where": "", "link": "",
                "firm": group["kind"] != "solution idea", "kind": kind, "group_kind": group["kind"],
                "group": ref["group"]}
    if kind == "web":
        aid = ref["assumption"]
        if not c.need(aid in disc.results, "C2", f'{where} cites web findings on "{aid}", but Discover has none for it.'):
            return None
        for item in disc.results[aid]:
            if isinstance(item.get("quote"), str) and same(item["quote"], ref["quote"]):
                if not c.need(item.get("result") == "counts" and item.get("side") in ("for", "against"), "C4",
                              f'{where}: that web item was not counted for or against ({item.get("result")}, '
                              f'{item.get("side")}). Cite only counted items.'):
                    return None
                return {"tags": ["Web, counted " + item["side"], str(item.get("kind", ""))], "text": item["quote"],
                        "where": " \u00b7 ".join(x for x in [item.get("who", ""), item.get("where", "")] if x),
                        "link": item.get("link", ""), "firm": False, "kind": kind}
        c.refuse("C3", f'{where}: the quote "{start_of(ref["quote"])}" is not word for word a web item on {aid}.')
        return None
    if kind == "problem":
        problem = disc.problems.get(ref["problem"])
        if not c.need(problem is not None, "C2", f'{where} cites the problem "{ref["problem"]}", which isn\'t on your Discover page.'):
            return None
        items = [i for i in problem.get("items", []) or [] if isinstance(i, dict)]
        if "quote" in ref:
            for item in items:
                if isinstance(item.get("quote"), str) and same(item["quote"], ref["quote"]):
                    if not c.need(item.get("result") == "counts", "C4",
                                  f"{where}: that Find problems item was not counted. Cite only counted items."):
                        return None
                    return {"tags": ["Find problems, counted"], "text": item["quote"],
                            "where": " \u00b7 ".join(x for x in [item.get("who", ""), item.get("where", "")] if x),
                            "link": item.get("link", ""), "firm": False, "kind": kind}
            c.refuse("C3", f'{where}: the quote "{start_of(ref["quote"])}" is not word for word an item on {ref["problem"]}.')
            return None
        voices, pages = problem_voices(problem)
        return {"tags": [f'Find problems: {plural(voices, "person or source", "people or sources")} on '
                         f'{plural(pages, "page", "pages")}'], "text": problem.get("statement", ""),
                "where": "", "link": "", "firm": False, "kind": kind, "statement": problem.get("statement", "")}
    if kind == "assumption":
        a = disc.assumptions.get(ref["assumption"])
        if not c.need(a is not None, "C2", f'{where} cites the assumption "{ref["assumption"]}", which isn\'t on your Discover page.'):
            return None
        tags = [SOURCE_LABEL.get(a.get("source"), "From your Discover page")]
        if a.get("riskiest"):
            tags.append("Riskiest")
        tags.append(disc.web_label(ref["assumption"]))
        return {"tags": tags, "text": a.get("statement", ""), "where": "", "link": "", "firm": False,
                "kind": kind, "assumption_kind": a.get("kind"), "statement": a.get("statement", "")}
    if kind == "idea":
        part = ref["part"]
        value = disc.idea.get(part)
        if not c.need(text(value), "C2", f'{where} cites the idea part "{part}", which is empty on your Discover page.'):
            return None
        sources = disc.idea.get("sources") if isinstance(disc.idea.get("sources"), dict) else {}
        return {"tags": [SOURCE_LABEL.get(sources.get(part), "From your Discover page")], "text": value,
                "where": "", "link": "", "firm": False, "kind": kind}
    return None


# ---------------------------------------------------------------------------
# Which text is whose
# ---------------------------------------------------------------------------

def evidence_fields(ev, where):
    if not isinstance(ev, dict):
        return []
    return [(f"{where}.{key}", ev[key]) for key in EVIDENCE_KEYS.get(ev.get("kind"), []) if isinstance(ev.get(key), str)]


def student_texts(d):
    """The student's own words: never checked for verdicts, em dashes or sentence length (rule J)."""
    out = [(f"questions.answers[{i}].answer", a["answer"]) for i, a in enumerate(d["questions"]["answers"])]
    out += [("discovery.idea", d["discovery"]["idea"]), ("questions.split.problem", d["questions"]["split"]["problem"]),
            ("questions.split.idea", d["questions"]["split"]["idea"]),
            ("solution.pick.why", d["solution"]["pick"]["why"]), ("mvbp.pick.why", d["mvbp"]["pick"]["why"]),
            ("mvbp.viewers.who", d["mvbp"]["viewers"]["who"]), ("check.decision", d["check"]["decision"]),
            ("setup.phone.words", d["setup"]["phone"]["words"]), ("brief.look", d["brief"].get("look", ""))]
    fl = d.get("first_look", EMPTY_FIRST_LOOK)
    out += [("first_look.name.answer", fl["name"]["answer"]), ("first_look.name.name", fl["name"]["name"]),
            ("first_look.look.answer", fl["look"]["answer"]), ("first_look.look.feel", fl["look"]["feel"])]
    out += [(f"brief.clarifications[{i}].answer", q["answer"]) for i, q in enumerate(d["brief"]["clarifications"])]
    out += [(f"make.fixes[{i}].student_answer", f["student_answer"]) for i, f in enumerate(d["make"]["fixes"])]
    for where, ev in all_evidence(d):
        if isinstance(ev, dict) and ev.get("kind") == "student saw":
            out.append((f"{where}.words", ev["words"]))
    return out


def all_evidence(d):
    for i, step in enumerate(d["make"]["steps"]):
        yield f"make.steps[{i}].evidence", step["evidence"]
    for i, fix in enumerate(d["make"]["fixes"]):
        yield f"make.fixes[{i}].evidence", fix["evidence"]
    for i, rnd in enumerate(d["check"]["rounds"]):
        for j, res in enumerate(rnd["results"]):
            yield f"check.rounds[{i}].results[{j}].evidence", res["evidence"]


def ai_texts(d):
    """Every AI-written text field, with its location. The student's own words (student_texts) and the
    quotes inside citations are not in this list."""
    out = [("waiting_on_student", d["waiting_on_student"])]
    fl = d.get("first_look", EMPTY_FIRST_LOOK)
    out += [(f"first_look.name.ideas[{i}]", x) for i, x in enumerate(fl["name"]["ideas"])]
    out += [(f"first_look.look.options[{i}].name", o["name"]) for i, o in enumerate(fl["look"]["options"])]
    out += [("first_look.look.chosen.name", fl["look"]["chosen"]["name"]),
            ("first_look.sketch.headline", fl["sketch"]["headline"]), ("first_look.sketch.button", fl["sketch"]["button"])]
    out += [(f"first_look.sketch.lines[{i}]", x) for i, x in enumerate(fl["sketch"]["lines"])]
    out += [(f"first_look.sketch.exchange[{i}].says", x["says"]) for i, x in enumerate(fl["sketch"]["exchange"])]
    s = d["solution"]
    for i, pain in enumerate(s["pains"]):
        out.append((f"solution.pains[{i}].statement", pain["statement"]))
    for key in RESTATE:
        out.append((f"solution.restate.{key}.text", s["restate"][key]["text"]))
    for i, need in enumerate(s["needs"]):
        out.append((f"solution.needs[{i}].need", need["need"]))
    for i, raw in enumerate(s["raw"]):
        out.append((f"solution.raw[{i}].name", raw["name"]))
    for i, o in enumerate(s["options"]):
        for key in ("name", "what", "cheapest_test", "by_hand", "first_market", "first_side"):
            out.append((f"solution.options[{i}].{key}", o[key]))
        for key in CRITERIA:
            out.append((f"solution.options[{i}].criteria.{key}.text", o["criteria"][key]["text"]))
    for i, r in enumerate(s["rehearsals"]):
        out.append((f"solution.rehearsals[{i}].what", r["what"]))
        out.extend((f"solution.rehearsals[{i}].ask_real_people[{j}]", q) for j, q in enumerate(r["ask_real_people"]))
    m = d["mvbp"]
    for i, cand in enumerate(m["candidates"]):
        for key in ("feature", "no_build_test", "effort", "value_proof"):
            out.append((f"mvbp.candidates[{i}].{key}", cand[key]))
        out.append((f"mvbp.candidates[{i}].tests.text", cand["tests"]["text"]))
        out.extend((f"mvbp.candidates[{i}].flow[{j}]", step) for j, step in enumerate(cand["flow"]))
        out.extend((f"mvbp.candidates[{i}].cuts[{j}]", cut) for j, cut in enumerate(cand["cuts"]))
    out += [("mvbp.ask.text", m["ask"]["text"]), ("mvbp.fake_door_message", m["fake_door_message"]),
            ("mvbp.success_mark.metric", m["success_mark"]["metric"]), ("mvbp.locked.metric", m["locked"]["metric"])]
    for i, rnd in enumerate(d["check"]["rounds"]):
        out += [(f"check.rounds[{i}].packages.not_allowed[{j}]", x) for j, x in enumerate(rnd["packages"]["not_allowed"])]
    for key in CONDITIONS:
        out.append((f"mvbp.conditions.{key}.would_meet", m["conditions"][key]["would_meet"]))
    out += brief_texts(d)
    # The open questions are AI-written brief text too (fix list r8 A4): a verdict there is refused like anywhere else.
    out += [(f"brief.open_questions[{i}]", q) for i, q in enumerate(d["brief"]["open_questions"])]
    for i, q in enumerate(d["brief"]["clarifications"]):
        out.append((f"brief.clarifications[{i}].question", q["question"]))
    out += steps_texts(d)
    for i, action in enumerate(d["setup"]["actions"]):
        out.append((f"setup.actions[{i}].why", action["why"]))
    out += [("setup.eyes.standard_failed", d["setup"]["eyes"]["standard_failed"]),
            ("setup.eyes.fallback_failed", d["setup"]["eyes"]["fallback_failed"])]
    out += [(w, v) for w, v in make_check_texts(d) if not w.endswith(".words")]
    for i, entry in enumerate(d["later"]):
        out.append((f"later[{i}].item", entry["item"]))
    for i, entry in enumerate(d["log"]):
        out.append((f"log[{i}].student_decision", entry["student_decision"]))
    for where, ref in all_refs(d):
        if ref.get("from") == "ai guess":
            out.append((f"{where}.text", ref["text"]))
        if ref.get("from") == "use":
            out += [(f"{where}.who", ref["who"]), (f"{where}.did", ref["did"])]
    return out


def brief_texts(d):
    b = d["brief"]
    out = [("brief.user", b["user"]), ("brief.job", b["job"]), ("brief.core_flow", b["core_flow"]),
           ("brief.end_to_end.check", b["end_to_end"]["check"])]
    out += [(f"brief.out_of_scope[{i}]", t) for i, t in enumerate(b["out_of_scope"])]
    for i, crit in enumerate(b["criteria"]):
        out += [(f"brief.criteria[{i}].when", crit["when"]), (f"brief.criteria[{i}].then", crit["then"]),
                (f"brief.criteria[{i}].shows", crit["shows"])]
        out += [(f"brief.criteria[{i}].limits[{j}].what", limit["what"]) for j, limit in enumerate(crit.get("limits") or [])]
    return out


def steps_texts(d):
    out = [("build_steps.stack", d["build_steps"]["stack"]), ("build_steps.counting", d["build_steps"]["counting"])]
    for i, step in enumerate(d["build_steps"]["list"]):
        out += [(f"build_steps.list[{i}].change", step["change"]), (f"build_steps.list[{i}].check", step["check"])]
        out += [(f"build_steps.list[{i}].files[{j}]", f) for j, f in enumerate(step["files"])]
    return out


def make_check_texts(d):
    out = []
    for i, step in enumerate(d["make"]["steps"]):
        out += [(f"make.steps[{i}].done_means", step["done_means"]), (f"make.steps[{i}].check", step["check"])]
        out += evidence_fields(step["evidence"], f"make.steps[{i}].evidence")
    for i, fix in enumerate(d["make"]["fixes"]):
        out += [(f"make.fixes[{i}].gap", fix["gap"]), (f"make.fixes[{i}].change", fix["change"])]
        out += evidence_fields(fix["evidence"], f"make.fixes[{i}].evidence")
    for i, rnd in enumerate(d["check"]["rounds"]):
        for j, res in enumerate(rnd["results"]):
            out += evidence_fields(res["evidence"], f"check.rounds[{i}].results[{j}].evidence")
        for j, tried in enumerate(rnd["bad_input"]):
            out += [(f"check.rounds[{i}].bad_input[{j}].tried", tried["tried"]),
                    (f"check.rounds[{i}].bad_input[{j}].seen", tried["seen"])]
        out += [(f"check.rounds[{i}].secrets.found[{j}]", t) for j, t in enumerate(rnd["secrets"]["found"])]
        out += [(f"check.rounds[{i}].packages.missing[{j}]", t) for j, t in enumerate(rnd["packages"]["missing"])]
    return out


def product_texts(d):
    """Everything that goes into product/: BRIEF.md (with its success mark), STEPS.md, and Make and Check
    (CHECK.md is written from check)."""
    return (brief_texts(d) + [("brief.success_mark.metric", d["brief"]["success_mark"]["metric"])]
            + steps_texts(d) + make_check_texts(d))


def all_refs(d):
    """Every citation in the file, with its location."""
    s, m = d["solution"], d["mvbp"]
    for i, pain in enumerate(s["pains"]):
        for j, ref in enumerate(pain["bases"]):
            yield f"solution.pains[{i}].bases[{j}]", ref
    for key in RESTATE:
        for j, ref in enumerate(s["restate"][key]["evidence"]):
            yield f"solution.restate.{key}.evidence[{j}]", ref
    for i, need in enumerate(s["needs"]):
        yield f"solution.needs[{i}].source", need["source"]
    for i, o in enumerate(s["options"]):
        for key in CRITERIA:
            for j, ref in enumerate(o["criteria"][key]["evidence"]):
                yield f"solution.options[{i}].criteria.{key}.evidence[{j}]", ref
    for i, cand in enumerate(m["candidates"]):
        for j, ref in enumerate(cand["evidence"]):
            yield f"mvbp.candidates[{i}].evidence[{j}]", ref
        for j, ref in enumerate(cand["tests"]["evidence"]):
            yield f"mvbp.candidates[{i}].tests.evidence[{j}]", ref
    for key in CONDITIONS:
        for j, ref in enumerate(m["conditions"][key]["evidence"]):
            yield f"mvbp.conditions.{key}.evidence[{j}]", ref


# ---------------------------------------------------------------------------
# Counts the page works out
# ---------------------------------------------------------------------------

def basis_counts(basis, disc):
    """How many interviews raised a pain, and how many of those were things people did (/build-solution rule 1)."""
    total = len(disc.interviews)
    kind = basis.get("from")
    if kind == "group":
        group = disc.groups.get(basis.get("group"), {"interviews": []})
        raised = len(group["interviews"])
        line = (f"Raised on their own in {raised} of {plural(total, 'interview', 'interviews')}." if total
                else "No interviews sorted yet.")
        return {"interviews": total, "raised": raised, "did": 0, "against": 0, "line": line}
    if kind == "problem":
        voices, pages = problem_voices(disc.problems.get(basis.get("problem"), {}))
        line = (f"From Find problems: {plural(voices, 'person or source', 'people or sources')} on "
                f"{plural(pages, 'page', 'pages')}.")
        return {"interviews": total, "raised": 0, "did": 0, "against": 0, "line": line, "note": PROBLEM_NOTE}
    aid = basis.get("assumption")
    raised = did = against = 0
    for interview in disc.interviews:
        facts = [f for f in disc.facts(interview["id"]) if f.get("assumption") == aid and not f.get("reply_to_flag")]
        if any(f.get("side") == "for" for f in facts):
            raised += 1
            if any(f.get("side") == "for" and f.get("kind") == "did" for f in facts):
                did += 1
        if any(f.get("side") == "against" for f in facts):
            against += 1
    if not total:
        line = "No interviews sorted yet."
    elif not raised:
        line = (f"Not raised in any of the {plural(total, 'interview', 'interviews')}." if total > 1
                else "Not raised in the 1 interview.")
    else:
        did_part = ("none of those were things people did" if did == 0 else
                    f"{did} of those {'was something the person' if did == 1 else 'were things people'} did")
        line = f"Raised in {raised} of {plural(total, 'interview', 'interviews')}; {did_part}."
    if against:
        line += f" {plural(against, 'interview', 'interviews')} pointed the other way."
    return {"interviews": total, "raised": raised, "did": did, "against": against, "line": line}


def pain_counts(bases, disc, start):
    if start in ANSWER_STARTS or disc is None:
        return {"interviews": 0, "raised": 0, "did": 0, "against": 0,
                "line": "From your answers. No interviews yet, so there are no counts."}
    parts = [basis_counts(b, disc) for b in bases if b.get("from") in ("assumption", "group", "problem")]
    if not parts:
        return {"interviews": len(disc.interviews), "raised": 0, "did": 0, "against": 0, "line": ""}
    line = " ".join(p["line"] for p in parts)
    if all(p.get("note") for p in parts):
        line += " " + PROBLEM_NOTE
    return {"interviews": parts[0]["interviews"], "raised": max(p["raised"] for p in parts),
            "did": max(p["did"] for p in parts), "against": max(p["against"] for p in parts), "line": line}


def mark_set(mark):
    return (text(mark["metric"]) or mark["act"] != "" or mark["threshold"] is not None or mark["out_of"] is not None
            or text(mark["date"]))


def mark_fields(mark):
    return {key: (mark[key].strip() if isinstance(mark[key], str) else mark[key]) for key in EMPTY_MARK}


def check_mark(c, mark, where, after, after_what, rung):
    out_of, threshold = mark["out_of"], mark["threshold"]
    c.need(is_int(out_of) and out_of >= 1, "M13",
           f"{where}.out_of is {json.dumps(out_of)}: the mark needs a denominator, out of how many people saw it (a whole number of at least 1).")
    c.need(is_int(threshold) and threshold >= 1 and (not is_int(out_of) or threshold <= out_of), "M13",
           f"{where}.threshold is {json.dumps(threshold)}: it must be a whole number from 1 to out_of.")
    c.need(text(mark["metric"]), "M13", f"{where}.metric is empty: name what you will count.")
    if c.need(is_date(mark["date"]), "M13", f'{where}.date is "{mark["date"]}": write the date YYYY-MM-DD.') and is_date(after):
        c.need(mark["date"] > after, "M13", f'{where}.date is {mark["date"]}, which is not after {after_what} ({after}).')
    fits = ACTS_FOR_RUNG.get(rung, []) + ANY_RUNG_ACTS
    c.need(mark["act"] in fits, "M14", f'{where}.act is "{mark["act"]}": count one act that fits the ask '
                                       f'({rung or "no rung yet"}): {"; ".join(fits)}.')
    hits = saying_words(mark["metric"])
    c.need(not hits, "M14", f'{where}.metric counts saying or liking ("{hits[0] if hits else ""}"). '
                            f"Count an act, such as a signup or a booked call.")


def previous_page(target):
    """What the page this build would replace holds: the Build's start date, the locked mark and the ask's
    rung, the approved snapshots, the check rounds (as the page shows them, redacted) and the hashes of the
    files Build wrote. None when there is no readable page."""
    try:
        page = target.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    match = PAGE_DATA.search(page)
    if not match:
        return None
    try:
        return previous_from(json.loads(match.group(1)))
    except (ValueError, RecursionError):
        return None


def previous_from(payload):
    """The page a payload stands for (previous_page), or None. --rebuild-page builds one from build.json itself."""
    try:
        old = payload["data"]
        computed = payload.get("computed") or {}
        locked = old["mvbp"]["locked"]
        steps = old.get("steps", {})
        criteria = crit_snapshot(old["brief"]["criteria"]) if steps.get("brief") == "done" else None
        brief = brief_snapshot(old["brief"]) if steps.get("brief") == "done" else None
        checks = check_snapshot(old["build_steps"]) if steps.get("build_steps") == "done" else None
        files = computed.get("files") if isinstance(computed.get("files"), dict) else {}
        lines = computed.get("report_lines") if isinstance(computed.get("report_lines"), list) else []
        return {"created": old.get("created"), "kit_version": old.get("kit_version"),
                "locked": locked if text(locked.get("locked_on")) else None,
                "rung": old["mvbp"]["ask"].get("rung", ""), "criteria": criteria, "brief": brief, "checks": checks,
                "rounds": old["check"]["rounds"] if isinstance(old["check"].get("rounds"), list) else [],
                "files": {k: v for k, v in files.items() if isinstance(k, str) and isinstance(v, str)},
                "steps": dict(steps), "waiting": old.get("waiting_on_student", ""), "data": old,
                "report_lines": [x for x in lines if isinstance(x, str)],
                "receipt": computed.get("receipt") if isinstance(computed.get("receipt"), dict) else None}
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return None


def read_lock(folder):
    """build-lock.json: None when it isn't there, or (data, problems) when it is."""
    path = folder / LOCK_FILE
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as error:
        return None, [f"{LOCK_FILE} can't be read: {error}"]
    return check_lock(data)


def picks_of(d):
    """The picks locked with the mark (rule N2): frozen once the mark is locked."""
    chosen = picked_candidate(d)
    return {"option": d["solution"]["pick"]["option"], "form": picked_option(d).get("form", ""),
            "candidate": d["mvbp"]["pick"]["candidate"], "candidate_form": chosen.get("form", "page"),
            "ai_use": chosen.get("ai_use", ""), "ai_mode": d["mvbp"]["pick"]["ai_mode"],
            "count_before_launch": d["mvbp"]["count_before_launch"]}


def starting_lock(created):
    """build-lock.json as --start writes it: nothing locked yet, and no page written yet (rule N8)."""
    return dict({"kit_version": KIT_VERSION, "created": created}, **json.loads(json.dumps(STARTING_LOCK)))


def check_lock(data):
    """(data, problems) for a lock object read from build-lock.json or made by --lock or --redo."""
    c = Check()
    if not isinstance(data, dict):
        return None, [f"{LOCK_FILE} must hold one JSON object"]
    problems = [f'{LOCK_FILE}: the field "{k}" is missing' for k in LOCK_SCHEMA if k not in data]
    problems += [f'{LOCK_FILE}: unknown field "{k}"' for k in data if k not in LOCK_SCHEMA]
    if problems:
        return None, problems
    nullable = {"criteria-or-null": LOCK_CRITERIA, "checks-or-null": LOCK_CHECKS, "brief-or-null": LOCK_BRIEF,
                "mark-or-null": LOCK_MARK, "ask-or-null": LOCK_ASK, "pick-or-null": LOCK_PICK,
                "receipt-or-null": LOCK_RECEIPT}
    for key, spec in LOCK_SCHEMA.items():
        if spec == "receipt-or-null" and data[key] is not None:
            r = data[key]
            ok = (isinstance(r, dict) and set(r) == set(LOCK_RECEIPT) and is_int(r["n"])
                  and all(isinstance(r[k], str) for k in ("build", "head", "state", "page", "lock"))
                  and isinstance(r["files"], dict)
                  and all(isinstance(k, str) and isinstance(v, str) for k, v in r["files"].items()))
            c.need(ok, "N1", f"{LOCK_FILE}.receipt must hold n, build, head, state, page, lock and files, as the page "
                             f"script writes them")
        elif isinstance(spec, str) and spec in nullable:
            if data[key] is not None:
                shape(c, data[key], nullable[spec], f"{LOCK_FILE}.{key}")
        else:
            shape(c, data[key], spec, f"{LOCK_FILE}.{key}")
    if not c.problems and len({data[k] is None for k in ("mark", "ask", "pick")}) > 1:
        c.refuse("N1", f"{LOCK_FILE}: mark, ask and pick are locked together, so all three are filled or none is")
    return data, [p.split(" (rule ")[0] for p in c.problems]


def crit_snapshot(criteria):
    """The approved criteria as the lock holds them: id, when, then and the screen words, and each criterion's declared
    limits when it has any (fix list r11 A1). A criterion with none is written as kits before 0.3.8 wrote it, so their
    locks read the same."""
    out = []
    for x in criteria:
        snap = {"id": x["id"], "when": x["when"].strip(), "then": x["then"].strip(), "shows": x.get("shows", "").strip()}
        limits = [dict({"what": l["what"].strip(), "value": l["value"], "kind": l["kind"]},
                       **({"step": l["step"]} if l.get("step") is not None else {})) for l in x.get("limits") or []]
        if limits:
            snap["limits"] = limits
        out.append(snap)
    return out


def test_name(cid):
    """A criterion as the student sees it (fix list C14): "Test 1" for AC1. Its id stays in the data and in the round
    file the checker writes, never on the page or in the files the student reads."""
    found = re.fullmatch(r"AC(\d+)", str(cid))
    return f"Test {found.group(1)}" if found else str(cid)


def criterion_of(gap):
    """A fix's gap as the criterion it names (fix list r10 A6): the student only ever sees "Test 3", so a gap saved that
    way is read as AC3; any other gap is read as written."""
    found = re.fullmatch(r"\s*test\s+(\d+)\s*", str(gap), re.I)
    return f"AC{found.group(1)}" if found else gap


def last_gaps(d):
    """The last check round's gaps, numbered as the what-to-fix question numbers them (the tests, then what the check also
    noticed, then a secret or a package), each with what a fix saves: its round, kind and gap, and a failed test's name
    (Make's --show, fix list r10 A6: a fresh fix chat names its gaps from here)."""
    rounds = (d.get("check") or {}).get("rounds") or []
    if not rounds or not isinstance(rounds[-1], dict):
        return []
    rnd, out = rounds[-1], []

    def add(kind, gap, **more):
        out.append(dict({"n": len(out) + 1, "round": rnd.get("n"), "kind": kind, "gap": gap}, **more))
    for r in rnd.get("results") or []:
        if isinstance(r, dict) and r.get("result") == "fail":
            add("criterion", r.get("criterion"), test=test_name(r.get("criterion")))
    for cid in no_box_tests(rnd):  # a gap in the brief (fix list r12 A7): only --redo criteria clears it, never a fix
        add("brief", cid, test=test_name(cid))
    for x in rnd.get("bad_input") or []:
        if isinstance(x, dict) and not x.get("handled", True):
            add("input", x.get("tried"))
    for gap in (rnd.get("sample_facts") or {}).get("unlabelled") or []:
        add("label", gap)
    for gap in (rnd.get("secrets") or {}).get("found") or []:
        add("secret", gap)
    for gap in ((rnd.get("packages") or {}).get("missing") or []) + ((rnd.get("packages") or {}).get("not_allowed") or []):
        add("package", gap)
    return out


def criterion_line(x):
    """How a criterion is written in BRIEF.md and check-input.md (data.md, "The product files"): by its test number,
    never its id (fix list r11 C1: the round file names it "Test 1" too)."""
    line = f'When {x["when"].strip()}, then {x["then"].strip()}.'
    shows = x.get("shows", "").strip()
    if shows:
        line += f' The screen shows "{shows}"' + ("" if shows[-1:] in ".!?" else ".")
    return f'{line} ({test_name(x["id"])})'


def criterion_named(name, criteria):
    """The id of the criterion a round file names (fix list r11 C1): by its test number ("Test 1"), as every file the
    student can open writes it, or by its id; anything else is kept as written (rule V1 then says it covers no test)."""
    said = folded(str(name))
    for x in criteria:
        if said in (folded(str(x.get("id"))), folded(test_name(x.get("id")))):
            return x.get("id")
    return name


def kept_snapshot_ok(old, part):
    """A kept redo file holds the full snapshot it replaced (with the brief's text for criteria), the check
    rounds as they were and Make as it was (rule N5)."""
    if not isinstance(old, dict) or old.get(part) in (None, [], {}):
        return False
    if not isinstance(old.get("check_rounds"), list) or not isinstance(old.get("make"), dict):
        return False
    c = Check()
    shape(c, old[part], LOCK_CRITERIA if part == "criteria" else LOCK_CHECKS, part)
    shape(c, old["make"], SCHEMA["make"], "make")
    if part == "criteria":
        shape(c, old.get("brief"), LOCK_BRIEF, "brief")
    return not c.problems


STEP_LOCKED = ["n", "phase", "change", "files", "criteria", "check", "check_minutes", "on_screen"]


def check_snapshot(bs):
    """The approved build steps, every part but the ticks (fix list r4 4): kit, stack, counting, sample data, and
    each step's number, phase, change, files, criteria, check, minutes and on-screen mark."""
    if isinstance(bs, dict) and "steps" in bs and "list" not in bs:  # already a snapshot (from build-lock.json)
        steps = bs["steps"]
        head = bs
    else:
        steps = bs["list"]
        head = bs
    return {"kit": {"name": head["kit"]["name"], "addons": list(head["kit"]["addons"])},
            "stack": head["stack"].strip(), "counting": head["counting"].strip(),
            "sample_data_only": head["sample_data_only"],
            "steps": [{k: (x[k].strip() if isinstance(x[k], str) else
                           list(x[k]) if isinstance(x[k], list) else x[k]) for k in STEP_LOCKED} for x in steps]}


def brief_snapshot_of_lock(value):
    return value if isinstance(value, dict) else None


def redacted_rounds(rounds):
    """Check rounds as the page shows them: the student's words redacted (fix list 3.10)."""
    out = json.loads(json.dumps(rounds))
    for rnd in out if isinstance(out, list) else []:
        for res in (rnd.get("results") or []) if isinstance(rnd, dict) else []:
            ev = res.get("evidence") if isinstance(res, dict) else None
            if isinstance(ev, dict) and ev.get("kind") == "student saw":
                ev["words"] = redact(ev.get("words"))
    return out


def report_waiting(part, i, entry):
    """The one waiting line a pass on the student's report is saved under: "... for step 3." or "... for fix 2."."""
    what = (f"step {entry.get('n')}" if part == "steps" and is_int(entry.get("n"))
            else f"{'fix' if part == 'fixes' else 'step'} {i + 1}")
    return REPORT_WAITING % what


def pass_key(part, i, entry):
    """A Make step's or fix's pass as the page shows it: where it is, and its evidence (redacted, fix list 3.10)."""
    shown = redacted_make({"steps": [entry], "fixes": []})["steps"][0]
    return json.dumps([part, i, shown.get("evidence")], sort_keys=True, ensure_ascii=False)


def passes_of(make):
    """Every pass a page's Make holds, as pass_key gives it."""
    make = make if isinstance(make, dict) else {}
    return {pass_key(part, i, x) for part in ("steps", "fixes") for i, x in enumerate(make.get(part) or [])
            if isinstance(x, dict) and x.get("check_result") == "passed"}


def redacted_make(make):
    """Make as the page shows it: the student's words redacted."""
    out = json.loads(json.dumps(make))
    for entry in (out.get("steps") or []) + (out.get("fixes") or []) if isinstance(out, dict) else []:
        ev = entry.get("evidence") if isinstance(entry, dict) else None
        if isinstance(ev, dict) and ev.get("kind") == "student saw":
            ev["words"] = redact(ev.get("words"))
    return out


def brief_snapshot(brief):
    """The approved brief's text, locked with its criteria (fix list 2.6): user, job, core flow, out of scope
    and the end-to-end check."""
    return {"user": brief["user"].strip(), "job": brief["job"].strip(), "core_flow": brief["core_flow"].strip(),
            "out_of_scope": [x.strip() for x in brief["out_of_scope"]],
            "end_to_end": {"check": brief["end_to_end"]["check"].strip(), "where": brief["end_to_end"]["where"]}}


# ---------------------------------------------------------------------------
# The tree: the run kit, its add-ons, the hello step and run setup's actions (contract 0.3, sections 4 and 7)
# ---------------------------------------------------------------------------

def picked_option(d):
    return next((o for o in d["solution"]["options"] if o["id"] == d["solution"]["pick"]["option"]), {})


def picked_candidate(d):
    return next((x for x in d["mvbp"]["candidates"] if x["id"] == d["mvbp"]["pick"]["candidate"]), {})


FORM_ACTS = ["gave an email to join the list", "booked a time", "placed a pre-order"]


def act_words(act):
    """The words that name an act a form can record, in a mark's metric (rule M18)."""
    return list(FORM_ACT_WORDS.get(act, []))


def counting_addon(d):
    """Counting before Launch applies when the locked mark is dated on or before Launch (rule M18)."""
    date = d["mvbp"]["locked"]["date"] if text(d["mvbp"]["locked"]["locked_on"]) else d["mvbp"]["success_mark"]["date"]
    return is_date(date) and date <= LAUNCH_DATE


def tree_kit(d):
    """The run kit and its add-ons, picked from what is already decided (rule R1): the picked candidate's form, the
    MVBP's AI mode and the locked mark's date, never the solution's form. ("", []) until the candidate is picked and
    the mark is locked."""
    name = FORM_KIT.get(picked_candidate(d).get("form", ""), "")
    if not name or not text(d["mvbp"]["locked"]["locked_on"]):
        return "", []
    addons = []
    if d["mvbp"]["pick"]["ai_mode"] == "live" and name != "Extension":  # rule M17 refuses live in an extension
        addons.append("Live AI key")
    if counting_addon(d):
        addons.append("Counting before Launch")
    return name, addons


def stack_sentence(d):
    """build_steps.stack as the page script writes it (fix list r12 A5): the kit's own sentence, the live AI server's or
    "no server", and, for a service, a marketplace or a tool inside existing tools, what is done by hand. "" until the
    tree has picked the kit."""
    name, addons = tree_kit(d)
    if not name:
        return ""
    parts = [KIT_STACK[name]]
    if "Live AI key" in addons:
        parts.append(STACK_LIVE)
    elif name != "Extension":
        parts.append(STACK_NO_SERVER)
    if name == "Page" and picked_option(d).get("form") in STACK_BY_HAND_FORMS:
        parts.append(STACK_BY_HAND)
    return " ".join(parts)


def stack_written(data):
    """Write build_steps.stack from the kit while the build steps are drafted (fix list r12 A5). Returns True when it
    changed. A malformed file is left for the shape check to refuse; approved steps keep the stack they locked."""
    try:
        bs = data["build_steps"]
        if data["steps"]["build_steps"] != "running" or bs["approved_by_student"] is not False:
            return False
        sentence = stack_sentence(data)
    except (KeyError, TypeError, AttributeError, IndexError):
        return False
    if not sentence or bs.get("stack") == sentence:
        return False
    bs["stack"] = sentence
    return True


def actions_placed(data, previous):
    """The finishing save of the eyes again (fix list r12 A10): setup.actions in the kit's order for this builder, placed
    by the page script itself, so the order lives in one place. Each action keeps the why it was recorded with (in this
    save or on the page before); one this builder needs that was never recorded (a kit 0.3.8 or earlier cleared it at
    --eyes-recheck, or the new builder adds it) gets its label. Returns True when it changed."""
    try:
        su, was = data["setup"], previous["data"]["setup"]
        finishing = (previous["created"] == data["created"] and previous["steps"].get("setup") == "running"
                     and su["rechecks"] > 0 and su["rechecks"] == was.get("rechecks") and data["steps"]["setup"] == "done"
                     and su["eyes"]["state"] in ("passed", "failed"))
        if not finishing:
            return False
        kit = data["build_steps"]["kit"]
        want = kit_actions(kit["name"], kit["addons"], su["tool"], name_first=data.get("kit_version") in NAME_FIRST_KITS)
        recorded = {}
        for a in list(was.get("actions") or []) + list(su["actions"]):
            if isinstance(a, dict) and isinstance(a.get("id"), str) and text(a.get("why")):
                recorded[a["id"]] = a
    except (KeyError, TypeError, AttributeError):
        return False
    placed = [{"id": x, "why": recorded[x]["why"]} if x in recorded else {"id": x, "why": ACTIONS[x] + "."} for x in want]
    if placed == su["actions"]:
        return False
    su["actions"] = placed
    return True


def app_port(name, port=None):
    """The port the app is served on: the kit's own, or setup.port when another app holds it (rule R8)."""
    if name not in KITS or KITS[name]["port"] is None:
        return None
    return port if is_int(port) else KITS[name]["port"]


def seen_at(name, port=None):
    at = app_port(name, port)
    return f"http://localhost:{at}" if at else KITS.get(name, {}).get("seen_at", "")


def kit_runs(name, addons, port=None):
    """What runs, as (what, command run from the idea folder, port or None). The kit's own port unless setup.port
    moved it; the AI server beside the Phone app always uses AI_PORT."""
    live = "Live AI key" in addons
    at = app_port(name, port)
    runs = []
    if name in ("Page", "Page + 3D model"):
        page = PAGE_RUN.replace(f":{PAGE_PORT} ", f":{at} ")
        runs.append(("the app and its AI server", f"{AI_RUN} {at}", at) if live else ("the app", page, at))
    elif name == "Phone app":
        runs.append(("the app's web preview", EXPO_RUN.replace(f"--port {EXPO_PORT}", f"--port {at}"), at))
        if live:
            runs.append(("the AI server", f"{AI_RUN} {AI_PORT} {at}", AI_PORT))
    return runs


def eyes_for(name, tool):
    """(standard, fallback) eyes for this kit and builder (contract 0.3.1, section 5)."""
    if name == "Extension":
        return EXTENSION_EYES
    return EYES.get(tool, ("", ""))


def needs_eyes_tool(name, tool):
    """Whether this builder's standard eyes need setting up first: Playwright MCP or Chrome DevTools MCP, except
    Playwright MCP in Claude Code, which ships inside the plugin."""
    standard, _ = eyes_for(name, tool)
    return standard in EYES_TO_SET_UP and SHIPPED_EYES.get(tool) != standard


# Folders a 0.3.2 or 0.3.3 kit started may hold Setup's actions in that kit's order, the name before product (fix list
# r8 B3): Setup is accepted in the order of the kit that ran it. Kits before 0.3.2 were test runs only: unsupported.
NAME_FIRST_KITS = ("0.3.2", "0.3.3")
FIRST_KIT = (0, 3, 2)


def version_of(value):
    """A kit_version as three numbers, or None."""
    return tuple(int(x) for x in value.split(".")) if isinstance(value, str) and re.fullmatch(r"\d+\.\d+\.\d+", value) else None


def old_kit(data):
    """The plain line for a build.json an unsupported kit started (fix list r8 B3), or ""."""
    made = version_of(data.get("kit_version")) if isinstance(data, dict) else None
    if made is None or made >= FIRST_KIT:
        return ""
    return (f"This folder was started with Build {data['kit_version']}, a test version this one can't carry on from. "
            f"Offer to start over (/build, Starting over): the old files are kept as build-old copies.")


def kit_actions(name, addons, tool, name_first=False):
    """Run setup's actions for this kit, its add-ons and the builder, in order (rule R3). name_first: the order a 0.3.2
    or 0.3.3 kit used (the name before product)."""
    if not name:
        return []
    out = ["tools"]
    if needs_eyes_tool(name, tool):
        out.append("eyes-tool")
    out.append("outside-git")
    if name == "Phone app":  # Expo makes its own first save, so the name comes before the app (fix list r7 B9)
        out += ["name", "expo-app", "expo-gitignore", "rules", "npm-install"]
    elif name_first:
        out += ["name", "product", "gitignore", "rules", "first-save"]
    else:  # git config needs product/ first
        out += ["product", "name", "gitignore", "rules", "first-save"]
    if "Counting before Launch" in addons:
        out.append("form")
    if "Live AI key" in addons:
        out += ["key", "server"]
    out.append("hello")
    if name == "Extension":
        out.append("dev-mode")
    if tool == "the Code tab" and any(port for _, _, port in kit_runs(name, addons)):
        out.append("launch")
    if kit_runs(name, addons):
        out.append("start")
    out.append("eyes-check")
    return out


def hello_step(name):
    """Build step 1, always the hello screen (contract 0.3.1, /build-steps). The renderer refuses any other step 1 (rule
    R2). Its check names no port: the app's address can move when another app holds the kit's port (rule R8)."""
    kit = KITS[name]
    where = "the extension's page inside Chrome" if name == "Extension" else "the app at its localhost address"
    return {"n": 1, "phase": "setup", "change": "The hello screen runs, and Claude can see it",
            "files": list(kit["hello_names"]), "criteria": [],
            "check": f"Open {where} and read the hello screen's heading, word for word.", "on_screen": True}


def heading_key(value):
    """A heading compared word for word, letter case and punctuation aside (rule Y3)."""
    return " ".join(re.findall(r"[a-z0-9]+", plain(value).lower()))


HELLO_KEY = re.compile(r"\bhello your app runs [a-z]+ [a-z]+ \d+\b")


def hello_shift(name, port=None):
    """What the hello screen's code adds to each letter: worked out from where the page runs, so it reads right
    only on the kit's own address (http on its port, or inside Chrome for an extension)."""
    protocol, at = ("chrome-extension:", 0) if name == "Extension" else ("http:", app_port(name, port))
    return (len(protocol) * 31 + at) % 89 + 7


def hello_codes(heading, name, port=None):
    shift = hello_shift(name, port)
    return [ord(ch) + shift + (i % 7) for i, ch in enumerate(heading)]


BUILD_ID = re.compile(r"build-[a-z]{10}")  # letters only: a run of digits would read as a phone number (rule P5)


def new_build_id():
    return "build-" + "".join(secrets.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(10))


def build_id(folder):
    """The product marker's id (fix list C1): made once, at random, by --eyes-start and kept in the eyes note, so it
    stays the same for this product (a new first save included) and differs for any other. "" before the note."""
    note = read_eyes_note(folder)
    value = note.get("build_id") if note else ""
    return value if isinstance(value, str) and BUILD_ID.fullmatch(value) else ""


def launch_configs(name, addons, port=None):
    return [{"name": f"Build: {what}", "runtimeExecutable": cmd.split()[0], "runtimeArgs": cmd.split()[1:],
             "port": at} for what, cmd, at in kit_runs(name, addons, port) if at]


def launch_problem(folder, name, addons, port=None):
    """Why .claude/launch.json doesn't run the kit (rule R4), or ""."""
    try:
        data = json.loads((folder / LAUNCH_JSON).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return f"there is no readable {LAUNCH_JSON} in the idea folder"
    configs = data.get("configurations") if isinstance(data, dict) else None
    if not isinstance(configs, list):
        return f"{LAUNCH_JSON} has no configurations list"
    for want in launch_configs(name, addons, port):
        found = any(isinstance(c, dict) and c.get("runtimeExecutable") == want["runtimeExecutable"]
                    and c.get("runtimeArgs") == want["runtimeArgs"] and c.get("port") == want["port"] for c in configs)
        if not found:
            return f'{LAUNCH_JSON} doesn\'t run "{want["runtimeExecutable"]} {" ".join(want["runtimeArgs"])}" on port {want["port"]}'
    return ""


# ---------------------------------------------------------------------------
# What git says (rules P2 to P5, B17): never taken from a note
# ---------------------------------------------------------------------------

def form_link(url):
    """The counting add-on's form: an https link on Tally or Google Forms (rule R5)."""
    return isinstance(url, str) and re.fullmatch(r"https://(?:tally\.so|forms\.gle|docs\.google\.com/forms)/\S+",
                                                 url.strip()) is not None


def read_eyes_note(folder):
    """build-work/eyes.json: {kit, port, build_id, checks: [{kind, page, salt, hash, made_on}]}. The first check is
    the hello screen (--eyes-start); each --eyes-recheck adds one for its own page."""
    try:
        note = json.loads((folder / EYES_NOTE).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(note, dict) or not isinstance(note.get("checks"), list) or not note["checks"]:
        return None
    if not all(isinstance(x, dict) and isinstance(x.get("salt"), str) and isinstance(x.get("hash"), str)
               for x in note["checks"]):
        return None
    return note


def eyes_note_problem(folder, kit_name, heading, port=None):
    """Why the heading read back isn't the heading of the screen the last note asked for (rule Y3), or ""."""
    if not text(heading):
        return "setup.eyes.heading is empty: record the hello screen's heading exactly as it was read."
    note = read_eyes_note(folder)
    if note is None:
        return f"There is no eyes note ({EYES_NOTE}). Run --eyes-start, then read the hello screen again."
    if note.get("kit") != kit_name:
        return f"The eyes note is for the {note.get('kit')} kit, not {kit_name or 'this build'}. Run --eyes-start again."
    if note.get("port") != app_port(kit_name, port):
        return (f"The eyes note is for port {note.get('port')}, but the app runs on {app_port(kit_name, port)} now. Write "
                f"the hello screen for the new port: --eyes-start before the eyes check, --eyes-recheck after Setup.")
    last = note["checks"][-1]
    if digest(last["salt"] + heading_key(heading)) != last["hash"]:
        where = seen_at(kit_name, port) + (last.get("page") or "") if kit_name in KITS else "the hello screen"
        return (f'setup.eyes.heading is "{start_of(heading)}", which isn\'t the heading of the screen the eyes note asks '
                f"for. Open {where} again and read the heading exactly as it shows.")
    return ""


def holds_hello(folder, value):
    """Whether a text holds the hello screen's heading, the first one the eyes note asked for (rule Y4, step 1)."""
    note = read_eyes_note(folder)
    if note is None:
        return False
    first = note["checks"][0]
    return any(digest(first["salt"] + m.group(0)) == first["hash"] for m in HELLO_KEY.finditer(heading_key(value)))


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None


def round_digest(rnd):
    """A check round's receipt (rule V8): the digest of the round as --record added it."""
    return digest(json.dumps(rnd, sort_keys=True, ensure_ascii=False, separators=(",", ":")))


def git_env():
    env = dict(os.environ)
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR"):
        env.pop(key, None)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return env


def git_run(*args, timeout=60):
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True, timeout=timeout, env=git_env(),
                              encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return None


# What a refusal for a phone number adds (fix list r11 A5): privacy wins a tie, so digits that only look like one are
# refused too, and the refusal says how to write them instead.
NOT_A_PHONE = ('If those digits aren\'t a phone number, write them so they don\'t read as one: a big number in words '
               '("25 million more visits"), or a word or a comma between the numbers ("250, 500 and 1000").')
IGNORE_PROBES = [".env", ".env.local", "node_modules/a.js"]
_IGNORE_CACHE = {}


def ignores_secrets(gitignore):
    """Whether a .gitignore's text makes git ignore .env, .env.local and node_modules, asked of git itself in an
    empty repo with no other ignore file (rule P4)."""
    if gitignore in _IGNORE_CACHE:
        return _IGNORE_CACHE[gitignore]
    ok = False
    if gitignore.strip():
        tmp = tempfile.mkdtemp(prefix="build-ignore-")
        try:
            if (git_run("init", "-q", tmp) or subprocess.CompletedProcess([], 1)).returncode == 0:
                pathlib.Path(tmp, ".gitignore").write_text(gitignore, encoding="utf-8")
                empty = pathlib.Path(tmp, ".git", "build-empty-excludes")
                empty.write_text("", encoding="utf-8")
                run = git_run("-c", f"core.excludesFile={empty}", "-C", tmp, "check-ignore", "--no-index", *IGNORE_PROBES)
                ok = run is not None and set(run.stdout.split()) == set(IGNORE_PROBES)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    _IGNORE_CACHE[gitignore] = ok
    return ok


ENV_EXAMPLE = ".env.example"


def is_env_file(path, body=None):
    """A .env file: any name starting .env, except a .env.example whose every line is empty after its = (or a
    comment), which holds no key (fix list D). body is its text when known; a .env.example of unknown text counts."""
    name = pathlib.PurePosixPath(path).name
    if not name.startswith(".env"):
        return False
    if name == ENV_EXAMPLE and body is not None:
        return not empty_env(body)
    return True


def empty_env(body):
    """Every line a comment, blank, or NAME= with nothing after the = (a .env.example with no values)."""
    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if not re.fullmatch(r"(?:export\s+)?[A-Za-z_][A-Za-z0-9_]*\s*=\s*(?:\"\"|'')?", line):
            return False
    return True


def git_problem(run):
    """git's own words when it failed for any reason but "not a git repository" (fix list B12): unknown, never
    "not in git". "" when it ran, or when it only said the folder isn't in a repo."""
    if run is None:
        return "git could not run"
    if run.returncode == 0:
        return ""
    said = (run.stderr or run.stdout or "").strip()
    if "not a git repository" in said.lower():
        return ""
    return said.splitlines()[0][:200] if said else f"git stopped with code {run.returncode}"


def repo_facts(folder):
    """What git itself says about the idea folder and product/ (rules P2 to P6)."""
    product = folder / "product"
    facts = {"git": True, "idea_in_git": False, "idea_error": "", "own_repo": False, "product_error": "", "chain": [],
             "gitignore_from": "", "env_in_first": False, "tracked": [], "untracked": [], "env_tracked": [],
             "remotes": []}
    idea = git_run("-C", str(folder), "rev-parse", "--is-inside-work-tree")
    if idea is None:
        facts["git"] = False
        return facts
    facts["idea_error"] = git_problem(idea)
    facts["idea_in_git"] = idea.returncode == 0 and idea.stdout.strip() == "true"
    if not product.is_dir():
        return facts
    top = git_run("-C", str(product), "rev-parse", "--show-toplevel")
    facts["product_error"] = git_problem(top)
    try:
        facts["own_repo"] = (top is not None and top.returncode == 0
                             and pathlib.Path(top.stdout.strip()).resolve() == product.resolve())
    except OSError:
        facts["own_repo"] = False
    if not facts["own_repo"]:
        return facts
    remotes = git_run("-C", str(product), "remote")
    facts["remotes"] = remotes.stdout.split() if remotes is not None and remotes.returncode == 0 else []
    chain = git_run("-C", str(product), "rev-list", "--first-parent", "--reverse", "HEAD")
    facts["chain"] = chain.stdout.split() if chain is not None and chain.returncode == 0 else []
    roots = git_run("-C", str(product), "rev-list", "--max-parents=0", "HEAD")
    facts["roots"] = roots.stdout.split() if roots is not None and roots.returncode == 0 else []

    def shown(commit, path):
        run = git_run("-C", str(product), "show", f"{commit}:{path}")
        return run.stdout if run is not None and run.returncode == 0 else None

    def at(commit):
        names = git_run("-C", str(product), "ls-tree", "-r", "--name-only", commit)
        files = names.stdout.splitlines() if names is not None and names.returncode == 0 else []
        env = [f for f in files if is_env_file(f, shown(commit, f) if pathlib.PurePosixPath(f).name == ENV_EXAMPLE else None)]
        return shown(commit, ".gitignore") or "", env
    if facts["chain"]:
        first_ignore, first_env = at(facts["chain"][0])
        facts["env_in_first"] = bool(first_env)
        if ignores_secrets(first_ignore) and not facts["env_in_first"]:
            facts["gitignore_from"] = "the first save"
        elif len(facts["chain"]) > 1 and not facts["env_in_first"]:
            second_ignore, second_env = at(facts["chain"][1])
            if ignores_secrets(second_ignore) and not second_env:
                facts["gitignore_from"] = "the second save"
    tracked = git_run("-C", str(product), "ls-files", "-z")
    others = git_run("-C", str(product), "ls-files", "-z", "--others", "--exclude-standard")
    facts["tracked"] = [f for f in (tracked.stdout.split("\0") if tracked is not None and tracked.returncode == 0 else []) if f]
    facts["untracked"] = [f for f in (others.stdout.split("\0") if others is not None and others.returncode == 0 else []) if f]
    facts["env_tracked"] = [f for f in facts["tracked"] if is_env_file(f, read_product_text(folder, f))]
    return facts


def discover_name(path):
    """Why a path in product/ is Discover's or Build's own file, or "" (rule P5)."""
    parts = pathlib.PurePosixPath(path).parts
    base = parts[-1].lower() if parts else ""
    if any(p.lower() == "interviews" for p in parts[:-1]):
        return "an interview notes file"
    if any(p.lower() == "build-work" for p in parts[:-1]) or base in ("build.json", "build.html") or base.startswith("build-lock"):
        return "a Build file"
    if base.startswith("discovery") and base.endswith((".json", ".html")):
        return "a Discover file"
    return ""


PROSE_SUFFIXES = (".md", ".markdown", ".txt", ".text", ".csv", ".tsv", ".rtf")
STRING_LITERAL = re.compile(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'|`(?:[^`\\]|\\.)*`')
TAG_TEXT = re.compile(r">([^<>]+)<")
JSX_EXPRESSION = re.compile(r"\{[^{}]*\}")


COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/|<!--.*?-->", re.S)
# A drawing's geometry is all numbers (fix list r8 B1): the values of SVG geometry attributes inside a tag, or set with
# setAttribute or attr, are never read for phone numbers (viewBox="0 0 320 200", points="100 200 300 400", a JSX
# {"0 0 24 24"} too). A variable of the same name outside a tag is read as before.
GEOMETRY_ATTR = re.compile(r"(?<![\w-])(?:viewBox|d|points|transform|x|y|x1|y1|x2|y2|cx|cy|r|rx|ry|dx|dy|fx|fy|width|height|"
                      r"offset|stroke-dasharray|stroke-dashoffset|path|gradientTransform|patternTransform|"
                      r"preserveAspectRatio|refX|refY|markerWidth|markerHeight|viewbox|strokeDasharray|"
                      r"strokeDashoffset)\s*=\s*(?:\"[^\"]*\"|'[^']*'|\{[^{}]*\})")
GEOMETRY_CALL = re.compile(r"\b(?:setAttribute|attr)\(\s*[\"'](?:viewBox|d|points|transform)[\"']\s*,\s*(?:\"[^\"]*\"|'[^']*')")
OPEN_TAG = re.compile(r"<[A-Za-z][^<>]*>")


def without_geometry(body):
    """A code file's text with SVG geometry values taken out (fix list r8 B1)."""
    return GEOMETRY_CALL.sub(" ", OPEN_TAG.sub(lambda m: GEOMETRY_ATTR.sub(" ", m.group(0)), body))
# How a file is read for phone numbers (fix list A7), by structure: the whole text of every file, except the code itself
# in code files (only its quoted strings, the text between tags and its comments: a number in the code is no one's
# phone), the attributes of drawings (only the text between tags and the comments: an SVG path is all numbers), and
# files whose bytes aren't text (never read for words). Prose, data such as YAML, and files with no suffix: all of it.
CODE_TEXT_SUFFIXES = tuple(CODE_SUFFIXES) + (".json", ".css", ".scss", ".less")
MARKUP_SUFFIXES = (".svg", ".xml")
BINARY_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".avif", ".heic", ".tif", ".tiff", ".pdf",
                   ".zip", ".gz", ".tgz", ".bz2", ".7z", ".woff", ".woff2", ".ttf", ".otf", ".eot", ".mp3", ".mp4",
                   ".m4a", ".wav", ".mov", ".webm", ".ogg", ".glb", ".wasm", ".jar", ".bin", ".lockb")


def phone_in(name, body):
    """A phone number in a product file (rule P5), read as CODE_TEXT_SUFFIXES and the rest say. Only the lock files
    package managers write at product/'s own root are skipped (a file named like one anywhere else is read)."""
    suffix = pathlib.PurePosixPath(name).suffix.lower()
    if name in LOCK_FILES or suffix in BINARY_SUFFIXES:
        return False
    if suffix in CODE_TEXT_SUFFIXES:
        body = without_geometry(body)
        # Text between tags, with each {expression} taken out first (fix list r7 A7): "Ask {owner} on <a number>".
        texts = ([m.group(0)[1:-1] for m in STRING_LITERAL.finditer(body)]
                 + [JSX_EXPRESSION.sub(" ", t) for t in TAG_TEXT.findall(body)] + COMMENT.findall(body))
        return any(phone_like(t) for t in texts)
    if suffix in MARKUP_SUFFIXES:
        return any(phone_like(t) for t in [JSX_EXPRESSION.sub(" ", t) for t in TAG_TEXT.findall(body)] + COMMENT.findall(body))
    return phone_like(body)


def real_email_in(body):
    for match in EMAIL.finditer(plain(body)):
        local = match.group(0).split("@", 1)[0]
        if not reserved_email(match.group(1), local) and not re.search(r"@\d+(?:\.\d+)*$", match.group(0)):
            return True
    return False


def key_in(body, whole=None):
    """The kind of the first key found in a text, or "". whole: the whole file the text comes from, which says
    whether a format tied to a word (a token with no prefix) applies there."""
    lower = (whole if whole is not None else body).lower()
    return next((label for label, pattern, near in KEY_PATTERNS
                 if (not near or near in lower) and pattern.search(body)), "")


def files_at(repo, pairs):
    """{(save, path): the file's text as that save holds it}, read in one git call (git cat-file --batch)."""
    if not pairs:
        return {}
    feed = "".join(f"{commit}:{path}\n" for commit, path in pairs)
    try:
        run = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"], input=feed.encode("utf-8"),
                             capture_output=True, timeout=120, env=git_env())
    except (OSError, subprocess.TimeoutExpired):
        return {}
    out, data, pos = {}, run.stdout, 0
    for pair in pairs:
        end = data.find(b"\n", pos)
        if end < 0:
            break
        head = data[pos:end].split()
        pos = end + 1
        if len(head) == 3 and head[1] == b"blob":
            size = int(head[2])
            out[pair] = data[pos:pos + size].replace(b"\0", b"").decode("utf-8", errors="ignore")
            pos += size + 1
    return out


def ref_only_files(product, revs):
    """The files a ref of product/ reaches that no save's own tree holds (fix list r11 B2): a tag or any other ref that
    points at a file or a folder itself (git tag keep <a file's id>, a ref to a tree), through any chain of tags. Every
    object a ref reaches (git rev-list --objects, every ref and every stash entry), less the objects the saves hold,
    which the scan of each save's changes reads. As [(path, text)], the path as git names it there ("" for a file a ref
    points at itself); a file whose bytes aren't text by its name, or under node_modules, is left out as in a save."""
    def objects(args, feed=None):
        try:
            run = subprocess.run(["git", "-C", str(product), "rev-list", *args], input=feed, capture_output=True, text=True,
                                 timeout=120, env=git_env(), encoding="utf-8", errors="replace")
        except (OSError, subprocess.TimeoutExpired):
            return []
        return [line.split(" ", 1) for line in run.stdout.splitlines() if line.strip()] if run.returncode == 0 else []
    every = objects(["--objects", *revs])
    saves = [x[0] for x in objects(list(revs))]
    held = {x[0] for x in objects(["--objects", "--stdin"], "\n".join(saves) + "\n")} if saves else set()
    extra = [(x[0], x[1] if len(x) > 1 else "") for x in every if x[0] not in held]
    extra = [(oid, path) for oid, path in extra if "node_modules" not in pathlib.PurePosixPath(path).parts
             and pathlib.PurePosixPath(path).suffix.lower() not in BINARY_SUFFIXES]
    if not extra:
        return []
    try:
        run = subprocess.run(["git", "-C", str(product), "cat-file", "--batch"],
                             input="".join(oid + "\n" for oid, _ in extra).encode("utf-8"), capture_output=True, timeout=120,
                             env=git_env())
    except (OSError, subprocess.TimeoutExpired):
        return []
    out, data, pos = [], run.stdout, 0
    for oid, path in extra:
        end = data.find(b"\n", pos)
        if end < 0:
            break
        head = data[pos:end].split()
        pos = end + 1
        if len(head) != 3:
            continue
        size = int(head[2])
        if head[1] == b"blob":
            out.append((path, data[pos:pos + size].replace(b"\0", b"").decode("utf-8", errors="ignore")))
        pos += size + 1
    return out


def history_scan(folder, interview_grams):
    """Every save git can reach in product/ (fix list B2): file names (Discover's and Build's files, .env files)
    and what each save added (6 words from an interview, an email, a phone number, a known key format). Returns
    "<what> (<path>, save <id>)" lines. History is never rewritten: the fix is a new first save."""
    product = folder / "product"
    hits = []
    # Only the lock files at product/'s own root are left out, and files whose bytes aren't text; everything else is
    # read as text even with a NUL byte in it (--text). Merge commits show what they changed (-m), and every stash
    # entry is a save to scan too (fix list A7).
    excludes = ([f":(exclude,literal){name}" for name in LOCK_FILES] + [":(exclude,glob)**/node_modules/**"]
                + [f":(exclude,glob)**/*{suffix}" for suffix in BINARY_SUFFIXES])
    stashes = git_run("-C", str(product), "stash", "list", "--format=%H")
    revs = ["--all"] + (stashes.stdout.split() if stashes is not None and stashes.returncode == 0 else [])
    names = git_run("-C", str(product), "log", *revs, "-m", "--no-renames", "--name-status", "--format=%x01%H")
    commit = ""
    for line in (names.stdout.splitlines() if names is not None and names.returncode == 0 else []):
        if line.startswith("\x01"):
            commit = line[1:].strip()
            continue
        status, _, path = line.partition("\t")
        if not path or status[:1] not in ("A", "M"):
            continue
        why = discover_name(path)
        if why:
            hits.append(f"{why} ({path}, save {commit[:7]})")
        elif pathlib.PurePosixPath(path).name.startswith(".env"):
            run = git_run("-C", str(product), "show", f"{commit}:{path}")
            if is_env_file(path, run.stdout if run is not None and run.returncode == 0 else None):
                hits.append(f"a .env file ({path}, save {commit[:7]})")
    patch = git_run("-C", str(product), "log", *revs, "-m", "-p", "--text", "--no-color", "--no-ext-diff", "--no-renames",
                    "--unified=0", "--diff-filter=AM", "--format=%x01%H", "--", ".", *excludes)
    added, commit, path = {}, "", ""
    for line in (patch.stdout.splitlines() if patch is not None and patch.returncode == 0 else []):
        if line.startswith("\x01"):
            commit, path = line[1:].strip(), ""
        elif line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else ""
        elif line.startswith("+") and path and commit:
            added.setdefault((commit, path), []).append(line[1:].replace("\0", ""))
    wholes = files_at(product, list(added))
    for (commit, path), lines in added.items():
        body = "\n".join(lines)
        where = f"({path}, save {commit[:7]})"
        if interview_grams and ngrams(body) & interview_grams:
            hits.append(f"6 or more words from an interview {where}")
        if real_email_in(body):
            hits.append(f"an email address {where}")
        if phone_in(path, body):
            hits.append(f"a phone number {where}")
        # Each key format is tested against the whole file as that save holds it (fix list r7 A4), so a token added
        # in one save to a file that named its provider in an earlier save is found.
        label = key_in(wholes.get((commit, path), body))
        if label:
            hits.append(f"{label} {where}")
    # Every other file a ref reaches (fix list r11 B2): a file or a folder a tag or another ref points at itself, which no
    # save's changes show. Read whole, for the same things.
    for path, body in ref_only_files(product, revs):
        where = f"({path or 'a file'}, kept under a tag or another ref, outside the saves)"
        why = discover_name(path) if path else ""
        if why:
            hits.append(f"{why} {where}")
        if path and pathlib.PurePosixPath(path).name.startswith(".env") and is_env_file(path, body):
            hits.append(f"a .env file {where}")
        if interview_grams and ngrams(body) & interview_grams:
            hits.append(f"6 or more words from an interview {where}")
        if real_email_in(body):
            hits.append(f"an email address {where}")
        if phone_in(path, body):
            hits.append(f"a phone number {where}")
        label = key_in(body)
        if label:
            hits.append(f"{label} {where}")
    # Commit messages and annotated tag messages go online with the saves in Session 3 (fix list r7 A7): keys,
    # phone numbers and interview words are looked for there too. Not emails: a builder adds its own address as a
    # trailer (data.md, Known limits).
    messages = git_run("-C", str(product), "log", *revs, "--format=%x01%H%n%B")
    tags = tag_objects(product)
    # git writes save ids into the messages it makes itself (a stash's "index on main: 1a2b3c4 ..."): an id of one of
    # product/'s own saves is git's, never a phone number, so it is taken out before the message is read.
    listed = git_run("-C", str(product), "rev-list", *revs)
    ids = set(listed.stdout.split()) if listed is not None and listed.returncode == 0 else set()

    def without_ids(body):
        return re.sub(r"\b[0-9a-f]{7,40}\b", lambda m: " " if any(i.startswith(m.group(0)) for i in ids) else m.group(0), body)
    said = []
    for part in (messages.stdout.split("\x01") if messages is not None and messages.returncode == 0 else []):
        name, _, body = part.partition("\n")
        if name.strip() and body.strip():
            said.append((f"(the message of save {name.strip()[:7]})", without_ids(body)))
    for tag in tags:
        if tag["message"].strip():
            said.append((f"(the message of tag {tag['name']})", without_ids(tag["message"])))
    # The names git keeps go online with the saves too (fix list r8 A5, r9 B2): every ref's name (branches, tags, notes and
    # any other), and every name and email on a save or an annotated tag (author, committer, tagger), read for keys and
    # phone numbers. An email address there is the student's own, which any address may be (a published limit).
    refs = git_run("-C", str(product), "for-each-ref", "--format=%(refname)")
    for ref in (refs.stdout.splitlines() if refs is not None and refs.returncode == 0 else []):
        if ref != ANCHOR_REF:
            kind = ("a branch" if ref.startswith("refs/heads/") else "a tag" if ref.startswith("refs/tags/")
                    else "a note" if ref.startswith("refs/notes/") else "a ref")
            said.append((f"(the name of {kind})", ref))
    people = git_run("-C", str(product), "log", *revs, "--format=%an%n%ae%n%cn%n%ce")
    names_ = set(people.stdout.splitlines()) if people is not None and people.returncode == 0 else set()
    for tag in tags:
        names_ |= {tag["tagger"], tag["email"]}
    for name in sorted(n for n in names_ if n.strip()):
        said.append(("(a name or email on a save or a tag)", name))
    for where, body in said:
        label = key_in(body)
        if label:
            hits.append(f"{label} {where}")
        if phone_like(body):
            hits.append(f"a phone number {where}")
        if interview_grams and ngrams(body) & interview_grams:
            hits.append(f"6 or more words from an interview {where}")
    return list(dict.fromkeys(hits))


def tag_objects(product):
    """Every annotated tag object a ref of product/ reaches (fix list r10 B1): under any ref, refs/tags or not, and each
    tag a tag points to in turn (a tag of a tag), peeled to the end, so a message or tagger an inner tag holds is read
    even when no ref names it. Each as {"name", "tagger", "email", "message"}, read with git cat-file."""
    refs = git_run("-C", str(product), "for-each-ref", "--format=%(objectname) %(objecttype)")
    queue = [line.split()[0] for line in (refs.stdout.splitlines() if refs is not None and refs.returncode == 0 else [])
             if line.split()[1:] == ["tag"]]
    seen, out = set(), []
    while queue:
        batch = [oid for oid in dict.fromkeys(queue) if oid not in seen]
        queue = []
        if not batch:
            break
        seen |= set(batch)
        try:
            run = subprocess.run(["git", "-C", str(product), "cat-file", "--batch"], input="\n".join(batch).encode() + b"\n",
                                 capture_output=True, timeout=120, env=git_env())
        except (OSError, subprocess.TimeoutExpired):
            break
        data, pos = run.stdout, 0
        for _ in batch:
            end = data.find(b"\n", pos)
            if end < 0:
                break
            head = data[pos:end].split()
            pos = end + 1
            if len(head) != 3:
                continue
            size = int(head[2])
            body = data[pos:pos + size].decode("utf-8", errors="ignore")
            pos += size + 1
            if head[1] != b"tag":
                continue
            header, _, message = body.partition("\n\n")
            fields = dict(line.split(" ", 1) for line in header.splitlines() if " " in line)
            tagger = re.match(r"(.*?)\s*<([^>]*)>", fields.get("tagger", "")) or None
            out.append({"name": fields.get("tag", ""), "tagger": tagger.group(1) if tagger else "",
                        "email": tagger.group(2) if tagger else "", "message": message})
            if fields.get("type") == "tag" and fields.get("object"):
                queue.append(fields["object"])
    return out


def env_ignored(folder):
    """Whether git ignores product/.env and doesn't track it (rule R6)."""
    product = folder / "product"
    ignored = git_run("-C", str(product), "check-ignore", "-q", ".env")
    tracked = git_run("-C", str(product), "ls-files", "--error-unmatch", ".env")
    return ignored is not None and ignored.returncode == 0 and tracked is not None and tracked.returncode != 0


SKIP_SCAN = ("node_modules", ".git", ".expo", "dist", "build", "web-build", ".next")
LOCK_FILES = ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb")
BASE_KEY_PATTERNS = [
    ("an API key (sk-)", r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_\-]{20,}", ""),
    ("a Google API key", r"\bAIza[0-9A-Za-z_\-]{35}", ""),
    ("a GitHub token", r"\b(?:ghp_|github_pat_)[A-Za-z0-9_]{20,}", ""),
    ("a Slack token", r"\bxox[bp]-[A-Za-z0-9\-]{20,}", ""),
    ("an AWS key", r"\bAKIA[0-9A-Z]{16}\b", ""),
    ("a private key block", r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----", ""),
    ("a key set to a value", r"""(?i)\b[\w]*(?:api[_\-]?key|secret|token|password)[\w]*["']?\s*[:=]\s*["'][^"'\s]{12,}["']""", ""),
    ("an EXPO_PUBLIC_ key name", r"\bEXPO_PUBLIC_\w*(?:KEY|SECRET|TOKEN)\w*", ""),
    # Any value written after Bearer (fix list A4): a template such as "Bearer " + process.env... holds none.
    ("a value after Bearer", r"(?i)\bBearer\s+[A-Za-z0-9_\-.~+/]{16,}=*", ""),
]


def key_patterns():
    """The key scan's patterns (rules P5 and V9): the base families, then each live AI row's own key formats and its
    .env names set to a value outside .env (fix list A4), all from the one table."""
    out, seen = [], set()
    for label, pattern, near in BASE_KEY_PATTERNS:
        out.append((label, re.compile(pattern), near))
    names = []
    for row in LIVE_AI.values():
        if not row.get("offered"):
            continue
        if not row.get("keys"):
            raise SystemExit("render_page.py: a live AI row has no key formats (keys): the scan can't cover its key.")
        for label, pattern, near in row["keys"]:
            if (label, pattern) not in seen:
                seen.add((label, pattern))
                out.append((label, re.compile(pattern), near))
        names += [n for n in row["env"] if n not in names]
    out.append(("a live AI key name set to a value", re.compile(
        r"\b(?:" + "|".join(map(re.escape, names)) + r""")\b["']?\s*[:=]\s*["']?[A-Za-z0-9_\-]{12,}"""), ""))
    return out


KEY_PATTERNS = key_patterns()
POPUPS = re.compile(r"(?<![\w.$])(?:window\.)?(?:alert|confirm|prompt)\s*\(|\bAlert\.alert\s*\(")
FORM_TAG = re.compile(r"<form\b[^>]*>", re.I)


def product_files(folder, facts):
    """The files in product/ that a scan reads: what git tracks and what it doesn't ignore (no installed packages)."""
    names = facts["tracked"] + facts["untracked"] if facts.get("own_repo") else []
    if not facts.get("own_repo") and (folder / "product").is_dir():
        names = [p.relative_to(folder / "product").as_posix() for p in sorted((folder / "product").rglob("*")) if p.is_file()]
    out = []
    for name in sorted(set(names)):
        if any(part in SKIP_SCAN for part in pathlib.PurePosixPath(name).parts):
            continue
        out.append(name)
    return out[:3000]


def read_product_text(folder, name):
    path = folder / "product" / name
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 1_000_000:
            return None
        raw = path.read_bytes()
    except OSError:
        return None
    if pathlib.PurePosixPath(name).suffix.lower() in BINARY_SUFFIXES:
        return None
    return raw.replace(b"\0", b"").decode("utf-8", errors="ignore")  # a NUL byte no longer hides a text file (A7)


def scan_product(folder, facts, interview_grams, live):
    """What the renderer finds in product/ itself (rules P5, V7, V9, V10)."""
    found = {"discover": [], "contacts": [], "keys": [], "popups": [], "ai_calls": [], "pages": []}
    for name in product_files(folder, facts):
        parts = pathlib.PurePosixPath(name).parts
        base = parts[-1].lower()
        if discover_name(name):
            found["discover"].append(f"{name} ({discover_name(name)})")
            continue
        body = read_product_text(folder, name)
        if is_env_file(name, body if base == ENV_EXAMPLE else None):
            found["keys"].append(f"a .env file ({name})")
            continue
        if body is None:
            continue
        if base.endswith((".html", ".htm")) or name.endswith("+html.tsx"):
            found["pages"].append((name, body))
        if base.endswith(".json"):
            try:
                data = json.loads(body)
            except (ValueError, RecursionError):
                data = None
            if isinstance(data, dict) and "assumptions" in data and "interviews" in data:
                found["discover"].append(f"{name} (shaped like discovery.json)")
                continue
        if name in LOCK_FILES:  # only at product/'s own root, where the package manager writes them
            continue
        if interview_grams and ngrams(body) & interview_grams:
            found["discover"].append(f"{name} (6 or more words from an interview)")
        if real_email_in(body):
            found["contacts"].append(f"{name} (an email address)")
        if phone_in(name, body):
            found["contacts"].append(f"{name} (a phone number)")
        label = key_in(body)
        if label:
            found["keys"].append(f"{label} ({name})")
        if pathlib.PurePosixPath(name).suffix.lower() in CODE_SUFFIXES:
            if POPUPS.search(body):
                found["popups"].append(f"{name} (a pop-up)")
            elif any("novalidate" not in tag.lower() for tag in FORM_TAG.findall(body)):
                found["popups"].append(f"{name} (a form without novalidate)")
            for host in AI_HOSTS:
                if host in body.lower() and not (live and name == "server.js"):
                    found["ai_calls"].append(f"a call to {host} ({name})")
    return found


# ---------------------------------------------------------------------------
# Whose app is on the address (fix list C1): the page script asks the address itself, never a note
# ---------------------------------------------------------------------------
ADDRESS_NOTE = "build-work/address.json"
META_TAGS = re.compile(r"<meta\b[^>]*>", re.I)


def marker_ids(html):
    """The build ids in a page's build-id meta tags."""
    out = []
    for tag in META_TAGS.findall(html or ""):
        if re.search(r"""\bname\s*=\s*["']?""" + MARKER_META + r"""["'\s/>]""", tag, re.I):
            found = re.search(r"""\bcontent\s*=\s*["']([^"']*)["']""", tag, re.I)
            if found:
                out.append(found.group(1).strip())
    return out


def fetch_page(port, path="/", timeout=4):
    """(status, html) from http://localhost:<port><path>, the way a browser on this laptop asks, with no proxy.
    (None, "") when nothing answers in time."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"http://localhost:{port}{path}", timeout=timeout) as reply:
            return reply.status, reply.read(2_000_000).decode("utf-8", errors="ignore")
    except urllib.error.HTTPError as error:
        return error.code, error.read(200_000).decode("utf-8", errors="ignore") if error.fp else ""
    except (OSError, ValueError):
        return None, ""


def port_taken(port):
    for host in ("127.0.0.1", "::1"):
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return True
        except OSError:
            continue
    return False


def whose_address(name, port, wanted):
    """"yours" when the app's address shows a page with this build's marker, "another app" when something else
    answers there, "nothing" when nothing does. On the Phone app kit, Expo's dev server takes the connection and builds
    the web bundle before it answers (fix list B4): while it takes the connection without showing this product, this
    waits up to FIRST_LOAD_WAIT seconds, and says "building" if it still hasn't answered by then."""
    at = app_port(name, port)
    wait = FIRST_LOAD_WAIT if name == "Phone app" else 0
    deadline = time.monotonic() + wait
    while True:
        left = deadline - time.monotonic()
        status, html = fetch_page(at, timeout=max(4.0, min(left, 30.0)) if wait else 4)
        if status is not None and wanted and wanted in marker_ids(html):
            return "yours"
        if wait and deadline - time.monotonic() > 0 and port_taken(at):
            time.sleep(1)
            continue
        if status is None:
            return "building" if wait and port_taken(at) else "nothing"
        return "another app"


def next_free_port(name):
    base = KITS[name]["port"]
    return next((p for p in range(base + 1, base + PORT_SPAN + 1) if not port_taken(p)), None)


def address_problem(folder, d, name):
    """Why the eyes check can't count yet on a kit with an address (rule Y7), or ""."""
    if app_port(name, d["setup"]["port"]) is None:
        return ""
    note = read_json(folder / ADDRESS_NOTE)
    want = build_id(folder)
    if not isinstance(note, dict) or note.get("seen") != "yours":
        return (f"The page script hasn't found this product at its address yet ({ADDRESS_NOTE}). Run "
                f"render_page.py build.json --address with the app running, before the eyes check.")
    if note.get("build_id") != want or note.get("port") != app_port(name, d["setup"]["port"]):
        return (f"{ADDRESS_NOTE} is for another build or another port. Run render_page.py build.json --address again "
                f"with the app running on {seen_at(name, d['setup']['port'])}.")
    return ""


# ---------------------------------------------------------------------------
# The receipt chain (fix list B4): build-lock.json and build.html each hold the last receipt, so neither can be
# swapped or deleted alone
# ---------------------------------------------------------------------------

def state_digest(data):
    return digest(json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")))


def page_digest(shown):
    """The digest of the data a page embeds (redacted_data), which every comparison with the page before reads (fix
    list A1): the receipt holds it, so a page whose data was edited by hand no longer matches."""
    return state_digest(shown)


def lock_digest(lock):
    """The digest of build-lock.json as saved, its receipt aside (fix list A1 and A3): the dropped rounds, the picks
    and the snapshots are covered, so emptying the dropped list, or any hand edit, no longer matches the receipt."""
    return state_digest({k: v for k, v in lock.items() if k != "receipt"})


LETTERS = str.maketrans("0123456789", "ghijklmnop")


def new_chain_id():
    """A new receipt chain's id, in letters only (a run of digits in product/ would read as a phone number, rule P5)."""
    return secrets.token_hex(8).translate(LETTERS)


def next_receipt(old, data, files, lock):
    """The next receipt in the chain (rule N8): the digests of build.json as saved (state), of the data the page embeds
    (page) and of build-lock.json as saved (lock), chained into head, with the digests of the files Build wrote. build
    names the chain, from the first receipt on."""
    old = old or {"n": 0, "head": "", "build": ""}
    state, page, locked = state_digest(data), page_digest(redacted_data(data)), lock_digest(lock)
    return {"n": old["n"] + 1, "build": old.get("build") or new_chain_id(), "head": digest(old["head"] + state + page + locked),
            "state": state, "page": page, "lock": locked, "files": dict(sorted(files.items()))}


def restamped(old, lock):
    """The next receipt for a run that changed build-lock.json only (a round dropped by --record): build.json and the
    page's data are as the last receipt holds them."""
    locked = lock_digest(lock)
    return dict(old, n=old["n"] + 1, head=digest(old["head"] + old["state"] + old["page"] + locked), lock=locked)


# The receipt in product/ (fix list A2): a tracked file the page script writes at every run, so every save of product/
# (each step, fix and check round commit, and the first save) keeps a copy git holds. Once product/'s history holds one
# for this Build, a lock written afresh, a lock or page put back from before, or a missing one, no longer matches it.
RECEIPT_FILE = ".build-receipt.json"
RECEIPT_ABOUT = "Build's receipt for this save: the page script writes it at every save. Never edit it."


def write_product_receipt(folder, receipt, created):
    """product/.build-receipt.json (fix list r7 B8): the receipt goes into product/ when a save of product/ is coming
    (other changes are waiting, or its latest save holds no receipt of this Build), so the next commit carries it.
    When nothing else is waiting, the file is left as product/'s latest save holds it, so git status stays clean
    after a save that only records a commit."""
    product = folder / "product"
    if not product.is_dir():
        return
    body = receipt_file_body(receipt, created)
    if (product / ".git").exists():
        status = git_run("-C", str(product), "status", "--porcelain", "--untracked-files=all")
        others = [line for line in (status.stdout.splitlines() if status is not None and status.returncode == 0 else ["?"])
                  if line[3:].strip().strip('"') != RECEIPT_FILE]
        at_head = git_run("-C", str(product), "show", f"HEAD:{RECEIPT_FILE}")
        held = parse_receipt(at_head.stdout) if at_head is not None and at_head.returncode == 0 else None
        if not others and held is not None and held["build"] == receipt["build"]:
            body = at_head.stdout
    try:
        if (product / RECEIPT_FILE).read_text(encoding="utf-8") == body:
            return
    except (OSError, UnicodeError):
        pass
    write_atomic(product / RECEIPT_FILE, body)


def receipt_file_body(receipt, created, held=None, before=None):
    """product/.build-receipt.json, one line, digests in letters only. held: what this state locks (held_of), carried
    by every receipt this kit writes; before: the receipt it follows, as {"head", "held"} (fix list r11 B1)."""
    body = {"about": RECEIPT_ABOUT, "created": created, "build": receipt["build"], "n": receipt["n"],
            "head": receipt["head"].translate(LETTERS), "lock": receipt["lock"].translate(LETTERS), "anchored": True}
    if held is not None:
        body["held"] = held_letters(held)
        body["before"] = {"head": str((before or {}).get("head") or "").translate(LETTERS),
                          "held": held_letters((before or {}).get("held"))}
    return json.dumps(body, ensure_ascii=False) + "\n"


# What an anchored receipt holds of its state (fix list r11 B1): the digest of every locked part (the mark, the ask, the
# picks, the criteria with their limits, the brief's text, the step checks), each recorded check round's digest, the
# dropped rounds and the redo history (how many, and the digest of the list), and the counters that only go up. A run
# compares the state it would write with what the anchor holds, and refuses what the step rules forbid, whatever
# build.json, the lock and the page say: they can be edited by hand together, the anchor can't without git.
LOCKED_PARTS = ("mark", "ask", "pick", "criteria", "brief", "checks")
LOCKED_BY = {"mark": ("mark", "ask", "pick"), "criteria": ("criteria", "brief"), "checks": ("checks",)}
CLEARED_BY_REDO = {"criteria": ("criteria", "brief", "checks"), "checks": ("checks",)}
PART_WORDS = {"mark": "success mark", "ask": "ask", "pick": "picks", "criteria": "approved criteria (their limits "
              "included)", "brief": "approved brief", "checks": "approved build steps and their checks"}


def held_of(data, lock):
    """What a receipt holds of build.json and build-lock.json as a run writes them (see above)."""
    def part(value):
        return "" if value is None else state_digest(value)

    def listed(items):
        return [len(items), state_digest(list(items))]
    make = data.get("make") if isinstance(data, dict) and isinstance(data.get("make"), dict) else {}

    def counts(key):
        return [[x.get("failed_fixes", 0), x.get("restarts", 0)] for x in make.get(key) or [] if isinstance(x, dict)]
    rounds = ((data.get("check") or {}).get("rounds") or []) if isinstance(data, dict) else []
    setup = (data.get("setup") or {}) if isinstance(data, dict) else {}
    return {"parts": {k: part(lock.get(k)) for k in LOCKED_PARTS},
            "rounds": [round_digest(r) for r in rounds],
            "dropped": listed(lock.get("dropped_rounds") or []), "history": listed(lock.get("history") or []),
            "counters": {"steps": counts("steps"), "fixes": counts("fixes"), "rechecks": setup.get("rechecks", 0)}}


def held_letters(held):
    """held_of's value with every digit a letter (a run of digits in product/ would read as a phone number, rule P5):
    digests and numbers alike, as text. None stays None."""
    def text_(value):
        return str(value).translate(LETTERS)
    if not isinstance(held, dict):
        return None
    return {"parts": {k: text_(v) for k, v in held["parts"].items()}, "rounds": [text_(x) for x in held["rounds"]],
            "dropped": [text_(x) for x in held["dropped"]], "history": [text_(x) for x in held["history"]],
            "counters": {"steps": [[text_(n) for n in pair] for pair in held["counters"]["steps"]],
                         "fixes": [[text_(n) for n in pair] for pair in held["counters"]["fixes"]],
                         "rechecks": text_(held["counters"]["rechecks"])}}


def held_read(value):
    """held_letters' value read back (numbers as numbers, digests in hex), or None when it isn't one."""
    def text_(x):
        return str(x).translate(UNLETTERS)
    try:
        return {"parts": {k: text_(value["parts"][k]) for k in LOCKED_PARTS},
                "rounds": [text_(x) for x in value["rounds"]],
                "dropped": [int(text_(value["dropped"][0])), text_(value["dropped"][1])],
                "history": [int(text_(value["history"][0])), text_(value["history"][1])],
                "counters": {"steps": [[int(text_(n)) for n in pair] for pair in value["counters"]["steps"]],
                             "fixes": [[int(text_(n)) for n in pair] for pair in value["counters"]["fixes"]],
                             "rechecks": int(text_(value["counters"]["rechecks"]))}}
    except (KeyError, IndexError, TypeError, ValueError):
        return None


def held_problems(base, now, mode, arg, lock):
    """What the state a run would write changes that the anchor holds fast (fix list r11 B1), as plain lines. base: what
    the anchor holds (held_read); now: held_of the new state; mode and arg: this run's command, the only way a held part
    changes (--lock fills a part once, --redo clears its parts and resets Make and Check, --record adds one round)."""
    out = []
    for key in LOCKED_PARTS:
        was, new = base["parts"][key], now["parts"][key]
        if was == new:
            continue
        if was == "" and mode == "--lock" and key in LOCKED_BY.get(arg, ()):
            continue
        if new == "" and mode == "--redo" and key in CLEARED_BY_REDO.get(arg, ()):
            continue
        out.append(f"The {PART_WORDS[key]} in {LOCK_FILE} "
                   + ("were locked" if was == "" else "were cleared" if new == "" else "differ from the locked ones")
                   + " outside the one command that does it. " + ("A part is locked by --lock, once."
                                                                   if was == "" else "A locked part changes only "
                                                                   "through --redo, after the student says yes; the "
                                                                   "mark, the ask and the picks never change."))
    was, new = base["rounds"], now["rounds"]
    if not (new == was or (mode == "--record" and new[:-1] == was) or (mode == "--redo" and new == [])):
        out.append("A recorded check round was removed, changed or added outside --record: the rounds no longer match the "
                   "ones recorded. A recorded round is never changed or removed.")
    for key, what in (("dropped", "dropped check rounds"), ("history", "redo history")):
        count, held = base[key]
        items = lock.get("dropped_rounds" if key == "dropped" else "history") or []
        grew_ok = key == "dropped" or mode == "--redo" or len(items) == count
        if len(items) < count or state_digest(list(items[:count])) != held or not grew_ok:
            out.append(f"The list of {what} in {LOCK_FILE} lost or changed an entry"
                       + ("" if grew_ok else ", or gained one outside --redo") + ". It only grows, through its own command.")
    cleared = mode == "--redo"
    for key, what in (("steps", "step"), ("fixes", "fix")):
        was, new = base["counters"][key], now["counters"][key]
        if cleared and new == []:
            continue
        if len(new) < len(was) or any(n[0] < w[0] or n[1] < w[1] for w, n in zip(was, new)):
            out.append(f"A Make {what}'s failed-fix or restart count is lower than recorded, or a {what} was removed. The "
                       f"counters only go up.")
    if now["counters"]["rechecks"] < base["counters"]["rechecks"]:
        out.append("setup.rechecks is lower than recorded. The count of eyes rechecks only goes up.")
    return out


def parse_receipt(body):
    """A product/.build-receipt.json's content as a dict, or None when it isn't one."""
    try:
        held = json.loads(body) if isinstance(body, str) else None
    except ValueError:
        return None
    if isinstance(held, dict) and is_int(held.get("n")) and all(isinstance(held.get(k), str) for k in ("created", "build", "head")):
        return held
    return None


# The anchor (fix list r8 A1): every run's receipt is also kept in product/'s git, outside the work tree, under a ref of
# Build's own that every run moves on (git log --all reads it, so held_receipts does). An older build.json, lock and page
# put back between saves of product/ no longer match it; only putting back product/'s save history too (the whole folder
# as it was) or running every command again from scratch gets past it, which is the deliberate rewrite (data.md, Known
# limits). Each receipt file a 0.3.5 kit writes says "anchored", so a save of product/ that holds one needs the anchor.
ANCHOR_REF = "refs/build/receipt"
ANCHOR_WHO = {"GIT_AUTHOR_NAME": "Build", "GIT_AUTHOR_EMAIL": "build@example.com", "GIT_COMMITTER_NAME": "Build",
              "GIT_COMMITTER_EMAIL": "build@example.com"}
UNLETTERS = str.maketrans("ghijklmnop", "0123456789")


def git_feed(args, body, extra_env=None):
    """git with text on its standard input; its first line of output, or "" when it failed."""
    env = dict(git_env(), **(extra_env or {}))
    try:
        run = subprocess.run(["git", *args], input=body, capture_output=True, text=True, timeout=60, env=env,
                             encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return run.stdout.strip() if run.returncode == 0 else ""


def write_anchor(folder, receipt, created, held=None, before=None):
    """Keep this run's receipt in product/'s git under ANCHOR_REF (fix list r8 A1): a save object of Build's own, with
    product/.build-receipt.json as its one file, outside the work tree and HEAD's history (git status, the student's
    saves and a push of a branch never show it). Written before the lock, build.json and the page (fix list r11 B1), so
    those files are never ahead of it. Returns "" when written, or git's trouble in plain words."""
    product = folder / "product"
    if not (product / ".git").exists():
        return ""
    where = ["-C", str(product)]
    blob = git_feed(where + ["hash-object", "-w", "--stdin"], receipt_file_body(receipt, created, held, before))
    tree = git_feed(where + ["mktree"], f"100644 blob {blob}\t{RECEIPT_FILE}\n") if blob else ""
    commit = git_feed(where + ["-c", "commit.gpgsign=false", "commit-tree", tree, "-m", "Build's receipt for this save"],
                      "", ANCHOR_WHO) if tree else ""
    moved = git_run(*where, "update-ref", ANCHOR_REF, commit) if commit else None
    if moved is None or moved.returncode != 0:
        return "git couldn't keep this save's receipt in product/'s history"
    return ""


def anchor_receipts(folder):
    """The receipt ANCHOR_REF holds in product/'s git and in each old history kept next to build.json."""
    out = []
    for where in history_dirs(folder):
        run = git_run(*where, "show", f"{ANCHOR_REF}:{RECEIPT_FILE}")
        held = parse_receipt(run.stdout) if run is not None and run.returncode == 0 else None
        if held is not None:
            out.append(held)
    return out


def follows(anchor, receipt):
    """Whether the receipt is the anchor's own, or the very next one in its chain (the run before this one wrote its lock
    and page but git couldn't move the anchor): its head is the anchor's head chained with its own digests."""
    head = str(anchor.get("head", "")).translate(UNLETTERS)
    if anchor["n"] == receipt["n"]:
        return head == receipt["head"]
    return anchor["n"] == receipt["n"] - 1 and digest(head + receipt["state"] + receipt["page"] + receipt["lock"]) == receipt["head"]


def anchor_place(anchor, receipt):
    """Where build-lock.json's receipt stands against Build's own mark in product/'s git (fix list r11 B1):
    "same": the mark holds this very receipt (the last run finished);
    "ahead": the mark holds the next receipt, written by a run that stopped before its files were (the mark is written
    first), and names this receipt as the one it follows: only that same save, run again, is accepted (half_saved);
    "old": a mark a kit before 0.3.8 wrote (no held parts), at this receipt or the one just before it, as those kits
    left it (they wrote the mark last);
    "": none of these: the lock's receipt was worked out by hand, or older files were put back."""
    head = receipt["head"].translate(LETTERS)
    if "held" not in anchor:
        return "old" if anchor["n"] > receipt["n"] or follows(anchor, receipt) else ""
    if anchor["n"] == receipt["n"] and anchor.get("head") == head:
        return "same"
    before = anchor.get("before") if isinstance(anchor.get("before"), dict) else {}
    if anchor["n"] == receipt["n"] + 1 and before.get("head") == head:
        return "ahead"
    return ""


HALF_SAVED = ("The save before this one stopped before its files were written: Build's own mark in product/'s save history "
              "already holds it, and build.json, the lock and the page are as they were before it. Run that same save again, "
              "exactly as it was (the same changes, the same command); nothing else is accepted until it is done. If the "
              "files were put back from before on purpose, they stay refused.")


def half_saved(folder, old_receipt, new_receipt):
    """Whether the mark is one receipt ahead of the files (a save that stopped after writing the mark) and this run isn't
    that same save again: it must write the very receipt the mark holds (fix list r11 B1). An older build.json, lock
    and page put back after a save look the same as a save that stopped half-way, so neither goes on to anything else."""
    if not isinstance(old_receipt, dict) or not old_receipt.get("build"):
        return False
    best, place, _ = anchor_of(folder, old_receipt)
    return place == "ahead" and not (best["n"] == new_receipt["n"] and best.get("head") == new_receipt["head"].translate(LETTERS))


def anchor_of(folder, receipt):
    """Build's own mark for this receipt's chain, as (the mark or None, its place, what it holds for the state on disk):
    the held parts of this receipt ("same"), or of the receipt the mark follows ("ahead"); None where it holds none."""
    marks = [h for h in anchor_receipts(folder) if h["build"] == receipt["build"]]
    best = max(marks, key=lambda h: h["n"], default=None)
    if best is None:
        return None, "", None
    place = anchor_place(best, receipt)
    held = None
    if place == "same":
        held = held_read(best.get("held"))
    elif place == "ahead":
        held = held_read((best.get("before") or {}).get("held"))
    return best, place, held


def named_saves(data):
    """Every save of product/ a page's data names, in order: the first save, each step's and each fix's."""
    if not isinstance(data, dict):
        return []
    out = [((data.get("repo") or {}).get("first_commit") or "")]
    out += [x.get("commit") or "" for x in (data.get("make") or {}).get("steps") or [] if isinstance(x, dict)]
    out += [x.get("commit") or "" for x in (data.get("make") or {}).get("fixes") or [] if isinstance(x, dict)]
    return [x for x in out if isinstance(x, str) and COMMIT.fullmatch(x)]


def kept_history_holds(folder, saves):
    """Whether one old history kept next to build.json (product-old-history-*) holds every one of these saves."""
    for old in sorted(folder.glob(OLD_HISTORY + "*")):
        if not (old.is_dir() and (old / "HEAD").is_file()):
            continue
        if all((git_run("--git-dir", str(old), "rev-parse", "--verify", "--quiet", f"{x}^{{commit}}")
                or subprocess.CompletedProcess([], 1)).returncode == 0 for x in saves):
            return True
    return False


OLD_HISTORY = "product-old-history-"


def history_dirs(folder):
    """Where product/'s saves are kept: its own git folder, and each old history the restart path moved next to
    build.json (setup reference history-again.md), as git --git-dir arguments."""
    out = []
    if (folder / "product" / ".git").exists():
        out.append(["-C", str(folder / "product")])
    for old in sorted(folder.glob(OLD_HISTORY + "*")):
        if old.is_dir() and (old / "HEAD").is_file():
            out.append(["--git-dir", str(old)])
    return out


def held_receipts(folder):
    """Every receipt product/'s saves hold (any save git can reach, in product/ and in each old history kept next to
    build.json), as [(save id, receipt)]. Never filtered by the Build's date (fix list r7 A1)."""
    out = []
    for where in history_dirs(folder):
        run = git_run(*where, "log", "--all", "-p", "--no-color", "--no-ext-diff", "--no-renames", "--unified=0",
                      "--diff-filter=AM", "--format=%x01%H", "--", RECEIPT_FILE)
        commit = ""
        for line in (run.stdout.splitlines() if run is not None and run.returncode == 0 else []):
            if line.startswith("\x01"):
                commit = line[1:].strip()
            elif line.startswith("+{") and commit:
                held = parse_receipt(line[1:])
                if held is not None:
                    out.append((commit, held))
    return out


def receipt_at(folder, commit):
    """The receipt a save of product/ holds (product/.build-receipt.json at that save), or None."""
    run = git_run("-C", str(folder / "product"), "show", f"{commit}:{RECEIPT_FILE}")
    return parse_receipt(run.stdout) if run is not None and run.returncode == 0 else None


def earlier_chains(folder):
    """The receipt chains of earlier Builds kept next to build.json when the student started over (build-old-<day>-
    lock.json): product/'s first save may hold one of theirs."""
    out = set()
    for kept in folder.glob("build-old-*-lock.json"):
        held = read_json(kept)
        if isinstance(held, dict) and isinstance(held.get("receipt"), dict) and isinstance(held["receipt"].get("build"), str):
            out.add(held["receipt"]["build"])
    return out


def chain_problems(folder, lock, previous, d, mode, new_lock=None, arg=""):
    """Why build-lock.json and build.html can't be the files the page script last wrote (rule N8), as (rule, message):
    a lock with no receipt (only --start writes a lock, and it holds its receipt from its first run), the lock edited
    since its receipt, the page's own data edited since its receipt, or a lock product/'s saves don't confirm."""
    out = []
    receipt = lock.get("receipt")
    if receipt is None:
        if mode != "--start":  # --start writes the lock and its first receipt in the same run (fix list r7 A1)
            out.append(("N8", f"{LOCK_FILE} holds no receipt. Only --start writes a lock, and the page script adds a receipt "
                              f"in that same run, so this lock wasn't written by Build. Put back the {LOCK_FILE} Build wrote, "
                              f"or start Build over (/build, Starting over)."))
        return out
    if lock_digest(lock) != receipt["lock"]:
        out.append(("N8", f"{LOCK_FILE} changed after the page script last wrote it (its dropped rounds, picks or snapshots "
                          f"were edited by hand), so it no longer matches its own receipt. Put back the file Build wrote."))
    page_receipt = (previous or {}).get("receipt")
    if mode != "--rebuild-page" and previous is not None and page_receipt is not None:
        shown = previous.get("data")
        if page_receipt.get("page") != page_digest(shown) or page_receipt.get("files") != previous.get("files"):
            out.append(("N8", "build.html's own data was changed after the page script wrote it (it no longer matches its "
                              "receipt), so it can't be the page every check compares with. Put back the page Build wrote, "
                              "or run --rebuild-page."))
    # Every receipt product/'s saves hold, whatever its date (fix list r7 A1), the anchor's included (fix list r8 A1):
    # none of this chain may be newer.
    mine = [(c, h) for c, h in held_receipts(folder) if h["build"] == receipt["build"]]
    best, place, base = anchor_of(folder, receipt)
    later = mine
    if place == "ahead":  # the mark of a run that stopped before its files were written isn't a later save's receipt
        later = [(c, h) for c, h in mine if not (h["n"] == best["n"] and h.get("head") == best.get("head"))]
    newest = max(later, key=lambda x: x[1]["n"], default=None)
    if newest is not None and (newest[1]["n"] > receipt["n"] or (newest[1]["n"] == receipt["n"] and
                                                                  newest[1]["head"] != receipt["head"].translate(LETTERS))):
        out.append(("N8", f"product/'s save history holds a later receipt of this Build than {LOCK_FILE} does: "
                          f"an older {LOCK_FILE}, page or build.json were put back. Put back the files Build last wrote."))
    # The anchor (fix list r8 A1): once a save of product/ holds a receipt a 0.3.5 kit wrote, Build's own mark of the
    # last run is there too, at this receipt or the one just before it. Gone, or older: product/'s git was put back or
    # its mark moved by hand.
    # From this kit on the mark is written first and holds this very receipt (fix list r11 B1): a lock and a build.json
    # edited by hand, with a receipt worked out again, hold another one, and are refused with no git command involved.
    # The mark also holds the locked parts, the rounds and the counters: the state this run would write is compared with
    # them, whatever the files say.
    if mode != "--start" and any(h.get("anchored") is True for _, h in mine):
        if best is None:
            out.append(("N8", f"product/'s save history no longer holds Build's own mark of the last run: product/'s git "
                              f"was put back or changed by hand. Put back the product/.git Build last saved with, or "
                              f"start Build over (/build, Starting over)."))
        elif place == "":
            out.append(("N8", f"{LOCK_FILE} doesn't hold the receipt Build's own mark in product/'s save history holds "
                              + ("(the mark is missing or older than the lock)" if "held" not in best else
                                 "(build.json and the lock were edited by hand with a receipt worked out again, or older "
                                 "ones were put back)")
                              + f". Put back the build.json, {LOCK_FILE} and page Build last wrote, or start Build over "
                                f"(/build, Starting over)."))
        elif base is not None and isinstance(d, dict):
            for line in held_problems(base, held_of(d, new_lock if new_lock is not None else lock), mode, arg,
                                      new_lock if new_lock is not None else lock):
                out.append(("N8", line + " Build's own mark in product/'s save history holds what was locked and "
                                         "recorded: put back the files Build last wrote."))
    # A history started again (fix list r8 A2): the old one is kept next to build.json, holding every save the page
    # before named. Throwing it away, or keeping it anywhere else, is refused; only the deliberate rewrite (every Build
    # record gone) starts from nothing.
    before = (previous or {}).get("data") if isinstance(previous, dict) else None
    was_first = ((before or {}).get("repo") or {}).get("first_commit") or ""
    if mode not in ("--start", "--rebuild-page") and text(was_first) and isinstance(d, dict):
        now_first = (d.get("repo") or {}).get("first_commit") or ""
        root = git_run("-C", str(folder / "product"), "rev-list", "--max-parents=0", "HEAD") if (folder / "product" / ".git").exists() else None
        roots = root.stdout.split() if root is not None and root.returncode == 0 else []
        moved = now_first != was_first or (roots and not any(r.startswith(was_first) for r in roots))
        if moved and not kept_history_holds(folder, named_saves(before)):
            out.append(("N8", f"product/'s save history started again (its first save was {was_first[:7]}), but no "
                              f"{OLD_HISTORY}<today> folder next to build.json holds the saves the page named. The old "
                              f"history is moved there, never deleted or moved elsewhere: put it back, or start Build over "
                              f"(/build, Starting over)."))
    # Once product/'s first save is recorded, its saves carry this Build's receipt (fix list r7 A1): its latest save
    # (HEAD) holds one of this chain, and its first save (on the Phone app kit, Expo's first or the second) holds one,
    # of this chain or of an earlier Build kept when the student started over. A history started again carries it too.
    product = folder / "product"
    rp = d.get("repo") if isinstance(d, dict) else None
    if isinstance(rp, dict) and text(rp.get("first_commit")) and (product / ".git").exists():
        chain = git_run("-C", str(product), "rev-list", "--first-parent", "--reverse", "HEAD")
        saves = chain.stdout.split() if chain is not None and chain.returncode == 0 else []
        if saves:
            head = receipt_at(folder, saves[-1])
            if head is None or head["build"] != receipt["build"]:
                out.append(("N8", f"product/'s latest save ({saves[-1][:7]}) doesn't hold this Build's receipt "
                                  f"(product/{RECEIPT_FILE}): every save of product/ keeps it. Save product/ with it "
                                  f"(git add -A, then git commit, in product/), or put back the files Build wrote."))
            firsts = saves[:2] if (d.get("build_steps") or {}).get("kit", {}).get("name") == "Phone app" else saves[:1]
            held = [h for h in (receipt_at(folder, x) for x in firsts) if h is not None]
            ok = any(h["build"] == receipt["build"] or h["build"] in earlier_chains(folder) for h in held)
            if not ok:
                out.append(("N8", f"product/'s first save ({saves[0][:7]}) holds no receipt of this Build"
                                  + (" (nor does the second save, straight after Expo's)" if len(firsts) > 1 else "")
                                  + f". The first save, and a first save after the history starts again, keeps "
                                    f"product/{RECEIPT_FILE} as the page script wrote it: start the history again with it."))
    return out


ROUND_GRADED = ("n", "how", "results", "bad_input", "secrets", "packages", "sample_facts")


def graded_words(value, letters=True):
    """A round's graded content as the letters and digits it holds (fix list r7 A3, r10 B2), read the way the word checks
    read text (plain(): NFKC form, every character with no visible glyph taken out by its property; fix list r8 A3),
    letter case folded, and then only its letters and digits kept, in order, by Unicode category (L and N): every space
    (any Zs: a hair, thin or no-break space), punctuation, symbol (U+1D159, the blank braille pattern), mark (U+16FE4)
    and invisible character goes, wherever it sits, a word's inside included, so none of them makes another round.
    Lists whose order says nothing (the results, the bad input, what was found) are sorted; results by criterion.
    letters=False reads text as kits up to 0.3.6 did (words of letters, digits and marks), for their dropped rounds."""
    if isinstance(value, str):
        if letters:
            return "".join(ch for ch in plain(value).casefold() if unicodedata.category(ch)[0] in "LN")
        return " ".join(re.findall(r"[^\W_]+", plain(value).casefold()))
    if isinstance(value, dict):
        return {k: graded_words(v, letters) for k, v in value.items()}
    if isinstance(value, list):
        items = [graded_words(v, letters) for v in value]
        return sorted(items, key=lambda x: (str(x.get("criterion", "")) if isinstance(x, dict) else "",
                                            json.dumps(x, sort_keys=True, ensure_ascii=False)))
    return value


def round_file_digest(rnd, letters=True):
    """A round file's graded content, for the dropped-round list (rule V3): the number, how it was run, each result
    (criterion, result, evidence), the bad input, secrets, packages and sample facts, as the letters and digits they hold
    (graded_words). Its date, its context label, the eyes it used and --record's own code_unchanged are left out
    (fix list A3), so a dropped round with only those changed, or the same words spaced, cased, marked or ordered
    otherwise, is the same round."""
    return digest(json.dumps(graded_words({k: rnd.get(k) for k in ROUND_GRADED}, letters), sort_keys=True,
                             ensure_ascii=False, separators=(",", ":")))


def round_digests(rnd):
    """Every digest a dropped round may be kept under: this kit's, and the one kits up to 0.3.6 wrote into their locks."""
    return [round_file_digest(rnd), round_file_digest(rnd, letters=False)]


def page_payload(template_text, payload):
    """The page: the template with the payload in its one marker, made safe inside a script tag, and the first look's
    drawing script in its own marker (put in first, so nothing in the payload is ever read as the marker)."""
    template_text = template_text.replace(FIRST_LOOK_JS_MARKER, first_look_js(), 1)
    return template_text.replace(MARKER, script_json(payload), 1)


def keep_dropped(folder, target, lock, created):
    """A dropped round's digest goes into build-lock.json with the next receipt (fix list A3): the page keeps its data
    and takes the same receipt, and product/'s receipt follows. Without a receipt yet, only the lock is written."""
    old = lock.get("receipt")
    if old is not None:
        lock = dict(lock, receipt=restamped(old, lock))
        if half_saved(folder, old, lock["receipt"]):
            return HALF_SAVED
        # The mark first (fix list r11 B1), holding the same state with the longer dropped list.
        data = read_json(folder / "build.json")
        _, _, base = anchor_of(folder, old)
        trouble = write_anchor(folder, lock["receipt"], created, held_of(data if isinstance(data, dict) else {}, lock),
                               {"head": old["head"], "held": base})
        if trouble:
            return trouble
    write_atomic(folder / LOCK_FILE, json.dumps(lock, ensure_ascii=False, indent=2) + "\n")
    if old is None:
        return ""
    try:
        page = target.read_text(encoding="utf-8")
        match = PAGE_DATA.search(page)
        payload = json.loads(match.group(1)) if match else None
        template = (pathlib.Path(__file__).resolve().parent / "page-template.html").read_text(encoding="utf-8")
    except (OSError, ValueError, UnicodeError, RecursionError):
        payload = None
    if isinstance(payload, dict) and isinstance(payload.get("computed"), dict) and payload["computed"].get("receipt") == old:
        payload["computed"]["receipt"] = lock["receipt"]
        write_atomic(target, page_payload(template, payload))
    write_product_receipt(folder, lock["receipt"], created)
    return ""


INSTRUCTION_NAMES = ("claude.local.md", "agents.override.md", "gemini.md", ".cursorrules", ".windsurfrules",
                     "copilot-instructions.md")
INSTRUCTION_FOLDERS = ((".claude", "rules"), (".cursor", "rules"), (".github", "instructions"))


# What a .claude folder may hold (fix list A5), by structure: in product/, only the settings Expo's template writes;
# in the idea folder, Build's launch.json and Claude Code's own settings. Anything else under .claude (CLAUDE.md,
# commands, agents, skills, rules) is an instruction a builder reads, and it is refused like any other.
CLAUDE_FOLDER_OK = {"product": ("settings.json", "settings.local.json"),
                    "idea": ("launch.json", "settings.json", "settings.local.json")}


def kit_template_digests():
    """The digests of the files Build's kit ships as templates (fix list r7 B2): a copy of the kit anywhere in the idea
    folder (the other-tools kit's .agents/shared/templates/, say) holds them unchanged, and is never another rule
    file. Known by content, not by path: an edited copy is checked like any other rule file."""
    out = set()
    for path in (pathlib.Path(__file__).resolve().parent / "templates").rglob("*"):
        try:
            if path.is_file():
                out.add(hashlib.sha256(path.read_bytes()).hexdigest())
        except OSError:
            continue
    return out


KIT_OWN = kit_template_digests()


def instruction_files(root, where, skip=()):
    """Instruction files under root besides its own top-level AGENTS.md and CLAUDE.md (rule N9), found on disk, ignored
    or not: a builder reads them whether git saves them or not. where: "product" or "idea". node_modules, .git and the
    folders in skip are never walked."""
    found = []
    for path_now, dirs, files in os.walk(root):
        here = pathlib.Path(path_now)
        dirs[:] = sorted(x for x in dirs if x not in ("node_modules", ".git") and (here / x).resolve() not in skip)
        for name in sorted(files):
            rel = (here / name).relative_to(root)
            parts = [p.lower() for p in rel.parts]
            nested = len(parts) > 1 and parts[-1] in ("claude.md", "agents.md")
            under = any(tuple(parts[i:i + 2]) == pair for pair in INSTRUCTION_FOLDERS for i in range(len(parts) - 1))
            claude = parts[0] == ".claude" and not (len(parts) == 2 and parts[1] in CLAUDE_FOLDER_OK[where])
            if parts[-1] in INSTRUCTION_NAMES or nested or under or claude:
                try:
                    if hashlib.sha256((here / name).read_bytes()).hexdigest() in KIT_OWN:
                        continue  # Build's own kit template, unchanged, wherever the kit sits (fix list r7 B2)
                except OSError:
                    pass
                found.append(rel.as_posix())
            if len(found) >= 20:
                return found
    return found


def extra_instructions(folder):
    """Instruction files in product/ (rule N9): see instruction_files."""
    product = folder / "product"
    return instruction_files(product, "product") if product.is_dir() else []


PARENT_NAMES = ("claude.md", "claude.local.md", "agents.md", "agents.override.md", "gemini.md")


def parent_instructions(folder):
    """Rule files in the folders above the idea folder (fix list r7 A7), which Claude Code and Gemini CLI read too:
    from its parent up to the home folder, or to the drive's root when the idea folder isn't inside the home folder.
    Each is named by its full path. User-level files (~/.claude/CLAUDE.md and the like) are a published limit."""
    found = []
    try:
        here, home = folder.resolve(), pathlib.Path.home().resolve()
    except (OSError, RuntimeError):
        return found
    for parent in here.parents:
        try:  # by name first: only a rule file's own name is looked at on disk, however many files the folder holds
            names = {n.lower(): parent / n for n in os.listdir(parent) if n.lower() in PARENT_NAMES and (parent / n).is_file()}
        except OSError:
            names = {}
        found += [str(names[n]) for n in PARENT_NAMES if n in names]
        # Claude Code also reads a project's .claude/CLAUDE.md (fix list r8 A5); the home folder's own is the user's
        # settings, a published limit.
        if parent != home:
            try:
                inner = {p.name.lower(): p for p in (parent / ".claude").iterdir() if p.is_file()}
            except OSError:
                inner = {}
            found += [str(inner[n]) for n in ("claude.md", "claude.local.md") if n in inner]
        if parent == home:
            break
    return found


def idea_instructions(folder):
    """Instruction files in the idea folder (fix list A5), which every chat in it reads, the checker's too: the same
    treatment as product/'s, with product/ itself checked on its own. Its CLAUDE.md, as product/'s, holds only
    @AGENTS.md, so the student's own rules sit in one place, its AGENTS.md (with Discover's, and the other-tools kit's
    pointer line): what that file says is a published limit (data.md, Known limits)."""
    found = instruction_files(folder, "idea", skip={(folder / "product").resolve()})
    found += parent_instructions(folder)
    top = folder / "CLAUDE.md"
    try:
        if top.is_file() and top.read_text(encoding="utf-8", errors="ignore").strip() != CLAUDE_MD.strip():
            found.insert(0, "CLAUDE.md (it holds more than @AGENTS.md)")
    except OSError:
        pass
    return found


def stops_tied(c, d, red, old, before, prev_waiting):
    """Each decision rests on the stop that showed it (rule S6): the page before this save had that step running,
    waiting on the student, and holding exactly what was decided on."""
    def waited(key):
        return before.get(key) == "running" and prev_waiting
    s, m, b, bs = red["solution"], red["mvbp"], red["brief"], red["build_steps"]
    os_, om, ob, obs = (old.get(k) or {} for k in ("solution", "mvbp", "brief", "build_steps"))

    def shown(entry, keys):
        return {k: entry.get(k) for k in keys}
    target = next((p for p in s["pains"] if p["target"]), None)
    old_target = next((p for p in os_.get("pains") or [] if p.get("target")), None)
    if target is not None and (old_target is None or shown(old_target, ("statement", "bases")) != shown(target, ("statement", "bases"))):
        was_shown = any(shown(p, ("statement", "bases")) == shown(target, ("statement", "bases")) for p in os_.get("pains") or [])
        c.need(waited("solution") and was_shown, "S6",
               "The target pain is saved, but the page before it wasn't waiting on the student with that pain shown. "
               "Save the pains with stop 1 open first, then the student's pick.")
    if text(s["pick"]["option"]) and s["pick"]["option"] != (os_.get("pick") or {}).get("option", ""):
        now = next((o for o in s["options"] if o["id"] == s["pick"]["option"]), {})
        was_shown = len(os_.get("options") or []) == 3 and any(
            shown(o, ("id", "name", "what")) == shown(now, ("id", "name", "what")) for o in os_.get("options") or [])
        c.need(waited("solution") and was_shown, "S6",
               "The option is picked, but the page before it wasn't waiting on the student with the 3 options shown. "
               "Save the options with stop 2 open first, then the pick.")
    mp, omp = m["pick"], om.get("pick") or {}
    if text(mp["candidate"]) and mp["candidate"] != omp.get("candidate", ""):
        now = next((x for x in m["candidates"] if x["id"] == mp["candidate"]), None)
        was_shown = now is not None and now in (om.get("candidates") or [])
        c.need(waited("mvbp") and was_shown, "S6",
               "The candidate is picked, but the page before it wasn't waiting on the student with that candidate "
               "shown. Save the candidates with stop 1 open first, then the pick.")
    if mp["ai_mode"] and mp["ai_mode"] != omp.get("ai_mode", ""):
        c.need(waited("mvbp") and omp.get("candidate") == mp["candidate"] and text(mp["candidate"]), "S6",
               "The AI mode is saved, but the page before it wasn't waiting on the AI mode question with this candidate "
               "picked. Save the pick with the AI mode stop open first.")
    if m["count_before_launch"] and not om.get("count_before_launch"):
        c.need(waited("mvbp") and (om.get("success_mark") or {}).get("date") == m["success_mark"]["date"], "S6",
               "count_before_launch is saved, but the page before it wasn't waiting on that question with the mark dated "
               "that day. Save the drafted mark first, then ask about counting before Launch.")
    locked, old_locked = m["locked"], om.get("locked") or {}
    if text(locked["locked_on"]) and not text(old_locked.get("locked_on")):
        drafted = {k: (om.get("success_mark") or {}).get(k) for k in EMPTY_MARK}
        c.need(waited("mvbp") and mark_fields(dict(EMPTY_MARK, **drafted)) == mark_fields(locked)
               and om.get("ask") == m["ask"] and bool(om.get("count_before_launch")) == bool(m["count_before_launch"]), "S6",
               "The mark is locked, but the page before it wasn't waiting on the student with this same mark and ask "
               "drafted. Save the draft with stop 2 open, ask, and lock only after their yes.")
    if text(m["viewers"]["who"]) and not text((om.get("viewers") or {}).get("who")):
        c.need(waited("mvbp") and text(old_locked.get("locked_on")), "S6",
               "The viewers are saved, but the page before it wasn't waiting on stop 3 with the mark locked.")
    if b["approved_by_student"] and not ob.get("approved_by_student"):
        same = (ob.get("criteria") == b["criteria"] and ob.get("open_questions") == []
                and {k: ob.get(k) for k in ("user", "job", "core_flow", "out_of_scope", "end_to_end")}
                == {k: b[k] for k in ("user", "job", "core_flow", "out_of_scope", "end_to_end")})
        c.need(waited("brief") and same, "S6", "The brief is approved, but the page before it wasn't waiting on the "
                                               "approval with this same brief and no open question.")
    if bs["approved_by_student"] and not obs.get("approved_by_student"):
        same = all(obs.get(k) == bs[k] for k in ("kit", "stack", "sample_data_only", "counting"))
        same = same and [{k: x.get(k) for k in STEP_LOCKED} for x in obs.get("list") or []] == [
            {k: x[k] for k in STEP_LOCKED} for x in bs["list"]]
        c.need(waited("build_steps") and same, "S6", "The build steps are approved, but the page before it wasn't "
                                                     "waiting on the approval with these same steps.")
    old_cut = {x.get("n") for x in (old.get("make") or {}).get("steps") or [] if x.get("state") == "cut"}
    for x in red["make"]["steps"]:
        if x["state"] == "cut" and x["n"] not in old_cut:
            c.need(waited("make"), "S6", f"Make step {x['n']} is cut, but the page before it wasn't waiting on the "
                                         f"student's say: save the question first, then their cut.")
    ock = old.get("check") or {}
    if text(red["check"]["decision"]) and red["check"]["decision"] != ock.get("decision", ""):
        c.need(waited("check"), "S6", "check.decision is saved, but the page before it wasn't waiting on the student "
                                      "with the gaps shown. Save the question first, then their answer.")


# ---------------------------------------------------------------------------
# The product kind and the first look (contract 0.5.0, C2.1 and C2.5)
# ---------------------------------------------------------------------------

def hex_colour(value):
    return isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value) is not None


def luminance(value):
    """The relative luminance of a #rrggbb colour (WCAG 2)."""
    parts = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in parts]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def look_problems(look):
    """What keeps a look from being drawn readably (rule A6), as plain words; [] when it can be."""
    out = []
    if not text(look["name"]):
        out.append("it has no name")
    if not look["font"]:
        out.append(f'it has no type style (one of {", ".join(FONTS)})')
    bad = [k for k in ("background", "text", "accent") if not hex_colour(look[k])]
    if bad:
        out.append(f'its {" and ".join(bad)} colour{"s are" if len(bad) > 1 else " is"} not written #rrggbb')
    else:
        ratio = contrast(look["text"], look["background"])
        if ratio < TEXT_CONTRAST:
            out.append(f"its text on its background is {ratio:.1f} to 1, below {TEXT_CONTRAST} to 1: hard to read")
        ratio = contrast(look["accent"], look["background"])
        if ratio < ACCENT_CONTRAST:
            out.append(f"its accent on its background is {ratio:.1f} to 1, below {ACCENT_CONTRAST} to 1")
    return out


SKETCH_NEEDS = {"website": "a headline, 1 to 3 lines and a button", "app": "a headline and 1 to 4 lines",
                "agent": "a sample exchange of 2 to 4 lines, a person first, then the agent",
                "physical product": "a headline and the shape of the 3D mockup (box, cylinder or slab)"}


def sketch_ready(kind, sk):
    """Whether the sketch holds what this kind's visual needs (rule A6)."""
    lines = sk["lines"]
    if kind == "website":
        return text(sk["headline"]) and 1 <= len(lines) <= 3 and all(text(x) for x in lines) and text(sk["button"])
    if kind == "app":
        return text(sk["headline"]) and 1 <= len(lines) <= 4 and all(text(x) for x in lines)
    if kind == "agent":
        ex = sk["exchange"]
        return (2 <= len(ex) <= 4 and ex[0]["who"] == "person" and any(x["who"] == "agent" for x in ex)
                and all(text(x["says"]) for x in ex))
    if kind == "physical product":
        return text(sk["headline"]) and sk["shape"] in SHAPES
    return False


def look_model(look, label=""):
    return {"label": label, "name": look["name"], "background": look["background"], "text": look["text"],
            "accent": look["accent"], "font": FONTS.get(look["font"], FONTS["clean"]), "font_name": look["font"]}


def first_look_model(d, kind, fl, state):
    """What first-look.html and the page draw (one model, one drawing script: shared/first-look.js)."""
    if not state:
        return None
    sk = fl["sketch"]
    return {"state": state, "kind": kind, "kind_words": KIND_WORDS[kind], "name": fl["name"]["name"],
            "label": FIRST_LOOK_LABEL, "file": FIRST_LOOK_FILE, "visual": VISUAL_WORDS[kind],
            "from": "your Discover page and your answers" if d["start"] == "discover" else "your answers",
            "options": [look_model(o, "Look " + "AB"[i]) for i, o in enumerate(fl["look"]["options"][:2])],
            "look": look_model(fl["look"]["chosen"]) if state == "made" else None,
            "sketch": ({"headline": sk["headline"], "lines": list(sk["lines"]), "button": sk["button"],
                        "exchange": [dict(x) for x in sk["exchange"]], "shape": sk["shape"]} if state == "made" else None),
            "shape_words": SHAPE_WORDS.get(sk["shape"], "")}


def first_look_state(d):
    """(state, what is missing): "made" when the first look can be drawn whole, "pick" while 2 looks wait for the
    student's pick, "" before either; what the start still needs, in plain words."""
    kind = d.get("kind", "") if isinstance(d, dict) else ""
    if kind not in KINDS:
        return "", []
    fl = d.get("first_look", EMPTY_FIRST_LOOK)
    name, look, sk = fl["name"], fl["look"], fl["sketch"]
    opts = look["options"]
    chosen = any(text(v) for v in look["chosen"].values())
    missing = []
    if not (text(name["name"]) and text(name["answer"])):
        missing.append("the name")
    if not (chosen and not look_problems(look["chosen"]) and text(look["answer"]) and (not opts or look["picked"])):
        missing.append("the look, picked from the two" if opts and not look["picked"] else "the look")
    if not sketch_ready(kind, sk):
        missing.append(f"the sketch for {KIND_WORDS[kind]}: {SKETCH_NEEDS[kind]}")
    pick = (text(name["name"]) and len(opts) == 2 and not look["picked"] and text(look["feel"])
            and not any(look_problems(o) for o in opts))
    return ("made" if not missing else "pick" if pick else ""), missing


PAGE_CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; "
            "form-action 'none'")
FIRST_LOOK_JS_MARKER = "/*__FIRST_LOOK_JS__*/"


def first_look_js():
    """The one drawing script for the first look, shared/first-look.js: first-look.html and the page both carry it."""
    return (pathlib.Path(__file__).resolve().parent / "first-look.js").read_text(encoding="utf-8")


def script_json(payload):
    """JSON made safe inside a script tag, as the page's payload is."""
    body = json.dumps(payload, ensure_ascii=False)
    body = body.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return body.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def first_look_html(model):
    """first-look.html: the first look on a page of its own, drawn by shared/first-look.js from the model (C2.5)."""
    title = html.escape(model["name"] or "your product")
    return ("<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<meta http-equiv=\"Content-Security-Policy\" content=\"{PAGE_CSP}\">\n"
            f"<title>First look: {title}</title>\n"
            "<style>\nbody { margin: 0; background: #f4f2ee; }\n"
            "main { max-width: 980px; margin: 0 auto; padding: 24px 16px 48px; }\n"
            "h1 { font: 700 22px/1.3 -apple-system, BlinkMacSystemFont, \"Segoe UI\", Roboto, Helvetica, Arial, sans-serif; "
            "color: #1c1b1f; margin: 0 0 12px; }\n"
            "footer { font: 13px/1.5 system-ui, sans-serif; color: #4a4854; margin-top: 24px; }\n</style>\n"
            "</head>\n<body>\n<main>\n"
            f"<h1>First look: {title}</h1>\n<div id=\"first-look\"></div>\n"
            "<footer>Made by Build, from the AI Build Lab for Founders at the Berkley Center for Entrepreneurship. Build "
            "writes this page again from build.json: to change it, tell Build, never edit it by hand.</footer>\n"
            "</main>\n"
            f"<script id=\"first-look-data\" type=\"application/json\">{script_json(model)}</script>\n"
            "<script>\n" + first_look_js() + "\nBuildFirstLook.draw(document.getElementById(\"first-look\"), "
            "JSON.parse(document.getElementById(\"first-look-data\").textContent));\n</script>\n"
            "</body>\n</html>\n")


def kind_and_first_look(c, d, steps, old, computed):
    """The product kind, asked first, and the first look, made before Solution (rules A5 and A6). A build.json an
    earlier Build started has neither, and carries on as that Build had it."""
    kind = d.get("kind", "")
    fl = d.get("first_look", EMPTY_FIRST_LOOK)
    made = version_of(d["kit_version"])
    computed.update({"kind": kind, "kind_words": KIND_WORDS.get(kind, ""), "first_look": None, "first_look_missing": []})
    if made is None:
        return  # a kit_version that isn't a version: rule F7 refuses it, and nothing here can be read against it
    if made < FIRST_LOOK_KIT:
        c.need(kind == "" and fl == EMPTY_FIRST_LOOK, "A5",
               f"kind or first_look is filled in, but Build {d['kit_version']} started this folder, before they came "
               f"(Build 0.5.0): leave them empty, and this folder carries on as it was.")
        return
    c.need(kind in KINDS, "A5", f'kind is "{kind}": a start from Build 0.5.0 on saves what the student is building, '
                                f'asked first, one of: {", ".join(KINDS)}. --start writes it.')
    c.need(d["start"] != "questions", "A5", "start is questions, Build 0.3's 5-question start. From Build 0.5.0 on, a start "
                                            "without Discover is the skip path (start skip), written by --start skip.")
    if isinstance(old, dict) and old.get("kind") in KINDS:
        c.need(kind == old["kind"], "A5", f'kind is "{kind}", but it was saved as "{old["kind"]}". What the student is '
                                          f"building is asked once, first: to change it, start over (/build, Starting over).")
    if kind not in KINDS:
        return
    name, look, sk = fl["name"], fl["look"], fl["sketch"]
    ideas = name["ideas"]
    if ideas:
        c.need(len(ideas) == 3 and all(text(x) for x in ideas) and len({folded(x) for x in ideas}) == 3, "A6",
               f"first_look.name.ideas holds {len(ideas)}: when the student asks for ideas, suggest exactly 3 different names.")
    if text(name["name"]):
        c.need(text(name["answer"]), "A6", "first_look.name.name is filled, but name.answer is empty: save the student's "
                                           "answer to the name question word for word.")
    opts = look["options"]
    if opts:
        c.need(len(opts) == 2, "A6", f"first_look.look.options holds {len(opts)} looks: show exactly 2, A and B.")
        c.need(text(look["feel"]), "A6", "first_look.look.options is filled, but look.feel is empty: ask for three words "
                                         "for the feel first, and save them word for word.")
        for i, o in enumerate(opts):
            for problem in look_problems(o):
                c.refuse("A6", f"first_look.look.options[{i}]: {problem}.")
    if look["picked"]:
        index = "AB".index(look["picked"])
        c.need(index < len(opts) and look["chosen"] == opts[index], "A6",
               f"first_look.look.picked is {look['picked']}, but look.chosen isn't that look exactly as shown: copy it "
               f"from look.options.")
    chosen = any(text(v) for v in look["chosen"].values())
    if chosen:
        for problem in look_problems(look["chosen"]):
            c.refuse("A6", f"first_look.look.chosen: {problem}.")
        c.need(text(look["answer"]), "A6", "first_look.look.chosen is filled, but look.answer is empty: save the "
                                           "student's answer to the look question word for word.")
        if opts:
            c.need(look["picked"] != "", "A6", "first_look.look.chosen is filled while 2 looks wait for the student's "
                                               "pick: save picked, A or B, with it.")
    state, missing = first_look_state(d)
    later = [k for k in STEP_KEYS[1:] if steps[k] != "not_run"]
    if steps["start"] == "done" or later:
        c.need(not missing, "A6", f"{'The start is done' if steps['start'] == 'done' else 'A later step has started'}, but "
                                  f"the first look isn't complete: it needs {'; '.join(missing)}. The first look comes "
                                  f"before Solution.")
    computed["first_look"] = first_look_model(d, kind, fl, state)
    computed["first_look_missing"] = missing


def semantics(c, d, disc, previous, lock, folder, pending=None, mode="", arg=""):
    pending = pending or {}
    steps = d["steps"]
    start = d["start"]
    s, m, b, bs, rp, su, mk, ck = (d["solution"], d["mvbp"], d["brief"], d["build_steps"], d["repo"], d["setup"],
                                   d["make"], d["check"])
    computed = {"refs": {}, "pains": {}, "candidates": {}, "coverage": {}, "option_referral": {}}
    today = datetime.date.today().isoformat()
    product_kind = d.get("kind", "")

    def done(key):
        return steps[key] == "done"

    def active(key):
        return steps[key] in ("running", "done")

    c.need(re.fullmatch(r"\d+\.\d+\.\d+", d["kit_version"]) is not None, "F7",
           f'kit_version is "{d["kit_version"]}": write three numbers, such as {KIT_VERSION}.')

    # ---- ids in order ----
    def ids_in_order(entries, prefix, where):
        for index, entry in enumerate(entries):
            want = f"{prefix}{index + 1}"
            if not c.need(entry["id"] == want, "F8", f'{where}[{index}].id is "{entry["id"]}": it must be "{want}".'):
                break
    ids_in_order(s["pains"], "PN", "solution.pains")
    ids_in_order(s["raw"], "R", "solution.raw")
    ids_in_order(s["options"], "O", "solution.options")
    ids_in_order(m["candidates"], "M", "mvbp.candidates")
    ids_in_order(b["criteria"], "AC", "brief.criteria")
    for index, step in enumerate(bs["list"]):
        if not c.need(step["n"] == index + 1, "F8", f"build_steps.list[{index}].n is {step['n']}: it must be {index + 1}."):
            break
    for index, rnd in enumerate(ck["rounds"]):
        if not c.need(rnd["n"] == index + 1, "F8", f"check.rounds[{index}].n is {rnd['n']}: it must be {index + 1}."):
            break

    # ---- steps ----
    redone = lock is not None and lock[0] is not None and bool(lock[0].get("history"))
    same_build = previous is not None and previous["created"] == d["created"]
    needs = [("solution", "start"), ("mvbp", "solution"), ("brief", "mvbp"), ("build_steps", "brief"),
             ("make", "build_steps")]
    for key, need in needs:
        if active(key):
            c.need(done(need), "S1", f"steps.{key} is {steps[key]}, but {STEP_NAME[need]} is not done.")
    if active("make"):
        rerun = steps["setup"] == "running" and (su["eyes"]["state"] in ("passed", "failed") or su["rechecks"] > 0)
        c.need(done("setup") or rerun, "S1", f"steps.make is {steps['make']}, but Setup is not done: run setup, with the "
                                             f"eyes check, comes before Make.")
    if active("setup"):
        kept = steps["setup"] == "done" and redone and steps["build_steps"] in ("not_run", "running")
        c.need(done("build_steps") or kept, "S1", f"steps.setup is {steps['setup']}, but Build steps are not done: "
                                                  f"run setup does the actions of the kit the build steps name.")
    last_round = ck["rounds"][-1]["n"] if ck["rounds"] else None
    if active("check"):
        fixing = (steps["make"] == "running" and last_round is not None
                  and any(f["round"] == last_round and f["state"] != "done" for f in mk["fixes"]))
        c.need(done("make") or fixing, "S1",
               f"steps.check is {steps['check']}, but Make is not done (and isn't fixing a gap from the last check).")
    for key, section in SECTION_OF_STEP.items():
        if key == "setup" and steps["setup"] == "not_run":
            only_tool = dict(STARTING["setup"], tool=su["tool"])
            c.need(su == only_tool, "S2", "steps.setup is not_run, so setup holds at most the builder tool "
                                          "(setup.tool, saved when you ask which app this is).")
            continue
        if steps[key] == "not_run":
            # A look the student gives before Brief runs is saved in brief.look with the next save (fix list r8 B6).
            held = with_added(d[section], SCHEMA[section])
            if key == "brief":
                held = dict(held, look="")
            c.need(held == STARTING[section], "S2",
                   f"steps.{key} is not_run, so {section} must be exactly as in the starting file"
                   + (" (brief.look aside)." if key == "brief" else "."))
    if steps["setup"] == "not_run":
        c.need(rp == STARTING["repo"], "S2", "repo is filled in, but Setup has not run.")
    if steps["mvbp"] == "not_run":
        c.need(d["later"] == [], "S2", "later holds entries, but MVBP has not run.")
    running = [k for k in STEP_KEYS if steps[k] == "running"]
    waiting = text(d["waiting_on_student"])
    stops = [k for k in running if k in ASKING_STEPS]
    if stops:
        c.need(waiting, "S3", f"steps.{stops[0]} is running, so waiting_on_student must name the open decision.")
    if not running:
        c.need(not waiting, "S3", "waiting_on_student is filled, but no step is running.")
    c.need(not find_phrase(d["waiting_on_student"], "script"), "S3",
           "waiting_on_student says \"script\". The student reads it on the status card: say \"check steps\" instead.")
    path = WAITING_PATH.search(plain(d["waiting_on_student"]))
    c.need(path is None, "S3", f'waiting_on_student names a file path ("{path.group(0) if path else ""}"). The student reads it '
                               f'on the status card: say what to do in plain words ("the key file I opened").')
    if same_build and mode != "--redo":
        before, prev_waiting = previous["steps"], text(previous["waiting"])
        for key in STOP_STEPS:
            if steps[key] == "done" and before.get(key) != "done":
                c.need(before.get(key) == "running" and (prev_waiting or key == "setup"), "S4",
                       f"steps.{key} is done, but on the page before it {STEP_NAME[key]} wasn't running with a waiting line. "
                       f"Save the stop first (running, waiting_on_student filled), ask, then save the answer.")
        old = previous["data"]
        # A pass on the student's report is their answer to a stop (fix list r9 A7): the page before it had the question
        # saved, Make running with waiting_on_student filled, before it was asked.
        said_before = passes_of(old.get("make"))
        for part in ("steps", "fixes"):
            for i, x in enumerate(d["make"][part]):
                ev = x.get("evidence") if isinstance(x, dict) else None
                if not (isinstance(ev, dict) and ev.get("kind") == "student saw" and x.get("check_result") == "passed"):
                    continue
                # Only under that step's or fix's own question (fix list r10 B3), never under another open waiting line.
                asked = report_waiting(part, i, x)
                if pass_key(part, i, x) not in said_before:
                    c.need(before.get("make") == "running" and same(previous["waiting"] or "", asked), "S4",
                           f"make.{part}[{i}] passed on the student's report, but on the page before it Make wasn't waiting "
                           f'on that report. Save the question first (waiting_on_student exactly "{asked}"), ask, then '
                           f"save their words.")
        for key, section in (("brief", "brief"), ("build_steps", "build_steps")):
            was = bool(((old.get(section) or {}).get("approved_by_student")))
            if d[section]["approved_by_student"] and not was:
                c.need(before.get(key) == "running" and prev_waiting, "S4",
                       f"{section}.approved_by_student is true, but on the page before it {STEP_NAME[key]} wasn't "
                       f"waiting on the student's approval.")
        red = redacted_data(d)
        if before.get("solution") == "done" and steps["solution"] == "done":
            # Once Solution is done, the pick and the picked option (its form above all: the run kit comes from it) are
            # frozen, MVBP started or not (fix list C4). A redo sets Solution running first.
            old_s = old.get("solution") or {}
            old_pick = old_s.get("pick") or {}
            old_opt = next((o for o in old_s.get("options") or [] if o.get("id") == old_pick.get("option")), None)
            now_opt = next((o for o in red["solution"]["options"] if o["id"] == red["solution"]["pick"]["option"]), None)
            c.need(red["solution"]["pick"] == old_pick and now_opt == old_opt, "S5",
                   "The picked option (its form, name or what it is) or the pick changed after Solution was done. To change "
                   "it, redo Solution: save it running with the options stop open, then the student's new pick.")
        if before.get("mvbp", "not_run") != "not_run" and steps["mvbp"] != "not_run":
            c.need(red["solution"] == old.get("solution"), "S5",
                   "solution changed after MVBP started. The pick is frozen: to change it, redo Solution (MVBP goes "
                   "back to not run) or start over.")
        if before.get("brief", "not_run") != "not_run" and steps["brief"] != "not_run":
            now_m = {k: v for k, v in red["mvbp"].items() if k != "conditions"}
            old_m = {k: v for k, v in (old.get("mvbp") or {}).items() if k != "conditions"}
            c.need(now_m == old_m, "S5", "mvbp changed after Brief started. Only its conditions may change now.")
        stops_tied(c, d, red, old, before, prev_waiting)
        old_su = old.get("setup") or {}
        old_eyes = old_su.get("eyes") or {}
        if old_eyes.get("state") and text(old_eyes.get("heading")) and mode != "--eyes-recheck":
            for key in ("tool", "port", "eyes"):
                c.need(red["setup"][key] == old_su.get(key, STARTING["setup"][key]), "Y8",
                       f"setup.{key} changed after the eyes check was recorded. The eyes are switched only by checking "
                       f"them again: run --eyes-recheck (it writes a new note and a log line), then the eyes check.")

    # ---- the start ----
    answers = {}
    split = d["questions"]["split"]
    if start == "discover":
        c.need(disc is not None, "A1", "start is discover, but there is no discovery.json next to build.json, "
                                       "or it can't be read as Discover data.")
        c.need(is_date(d["discovery"]["read_on"]), "A2", f'discovery.read_on is "{d["discovery"]["read_on"]}": write the date Build read discovery.json.')
        c.need(is_date(d["discovery"]["discovery_updated"]), "A2",
               f'discovery.discovery_updated is "{d["discovery"]["discovery_updated"]}": copy the "updated" date of discovery.json.')
        c.need(text(d["discovery"]["idea"]), "A2", "discovery.idea is empty: copy the idea sentence from discovery.json.")
        c.need(d["questions"] == STARTING["questions"], "A2", "questions must stay empty in a start from Discover.")
        if steps["start"] == "running":
            later = [k for k in STEP_KEYS[1:] if steps[k] != "not_run"]
            c.need(d["mode"] == "" and not later, "A2",
                   "A start from Discover runs only while the mode question is open: the mode is still empty and no step has started.")
    else:
        skip = start == "skip"
        whose = "your answers (the skip path)" if skip else "the 5 questions"
        count = SKIP_ANSWERS if skip else len(QUESTIONS)
        c.need(d["discovery"] == STARTING["discovery"], "A3", f"discovery must stay empty in a start from {whose}.")
        for index, entry in enumerate(d["questions"]["answers"]):
            c.need(entry["n"] == index + 1, "A3", f"questions.answers[{index}].n is {entry['n']}: it must be {index + 1}.")
            c.need(text(entry["answer"]), "A3", f"questions.answers[{index}].answer is empty. Record the student's words.")
            answers[entry["n"]] = entry["answer"]
        c.need(len(d["questions"]["answers"]) <= count, "A3",
               f"questions.answers holds more than {count} answers"
               + (": on the skip path the name and the look go in first_look." if skip else "."))
        if skip:
            c.need(split == STARTING["questions"]["split"], "A3",
                   "questions.split stays empty on the skip path: the problem is answer 1 and the solution answer 2.")
        else:
            for part in ("problem", "idea"):
                if text(split[part]):
                    c.need(1 in answers and unicodedata.normalize("NFC", split[part].strip()) in unicodedata.normalize("NFC", answers[1]),
                           "A3", f"questions.split.{part} is not word for word part of answer 1.")
        if done("start"):
            c.need(len(d["questions"]["answers"]) == count, "A3",
                   f'steps.start is done with {len(d["questions"]["answers"])} answers: all {count} are needed.')
            if not skip:
                c.need(text(split["problem"]) or text(split["idea"]), "A3",
                       "questions.split is empty: copy the problem part and the idea part of answer 1 (one may be empty).")
    if done("start"):
        c.need(d["mode"] != "", "A4", "mode is empty, but the start is done: record step or path.")
    kind_and_first_look(c, d, steps, previous["data"] if same_build else None, computed)

    # ---- whose words are whose ----
    student = student_texts(d)
    corpus = quote_corpus(student, disc)

    # ---- citations ----
    target_pain = [p for p in s["pains"] if p["target"]]
    for where, ref in all_refs(d):
        allowed = None
        if where.startswith("solution.pains"):
            allowed = ["assumption", "problem", "group", "answer"]
        elif where.startswith("solution.needs"):
            allowed = ["assumption", "answer"]
        elif where.startswith("mvbp.conditions"):
            allowed = [k for k in REF_KEYS if k != "unknown"]
        elif where.startswith("mvbp.candidates") and ".tests." not in where:
            allowed = [k for k in REF_KEYS if k not in ("unknown", "use")]
        if allowed is None and ref.get("from") == "use":
            allowed = [k for k in REF_KEYS if k != "use"]
        info = resolve(c, ref, where, start, disc, answers, allowed)
        if info is not None:
            computed["refs"][where] = info

    def check_part(part, where):
        evidence = part["evidence"]
        unknown = [r for r in evidence if r.get("from") == "unknown"]
        body = part["text"].strip().lower()
        if unknown:
            if len(evidence) == 1:
                c.need(body == "unknown", "C5", f'{where}: an "unknown" citation alone stands on text that is exactly "unknown".')
            else:
                says = body != "unknown" and (find_phrase(body, "unknown") or find_phrase(body, "not known"))
                c.need(len(unknown) == 1 and says, "C5",
                       f'{where}: with other citations, an "unknown" citation needs text that says which part is unknown '
                       f'("unknown" or "not known"), not the word "unknown" alone.')
        elif body == "unknown":
            c.refuse("C5", f'{where}.text is "unknown": give it the single citation {{"from": "unknown"}}.')
        if text(part["text"]):
            c.need(evidence != [], "C6", f"{where} cites nothing. Cite an evidence line, an AI guess or unknown.")

    # ---- words ----
    shows = {quote_key(x["shows"]) for x in b["criteria"] if text(x["shows"])} - {""}
    for where, value in ai_texts(d):
        if not text(value):
            continue
        # A quote of the screen words is let through only because the screen words themselves were checked (fix A6).
        copy = PRODUCT_COPY.match(where) is not None
        raw = without_real_quotes(value, corpus)
        checked = raw if where.endswith(".shows") else without_screen_words(raw, shows)
        hits = found_phrases(checked, IDEA_VERDICTS if copy else VERDICT_WORDS)
        c.need(not hits, "W1", f'{where} uses "{hits[0] if hits else ""}", '
                               + ("a verdict on the idea. The product's words never judge the idea." if copy else
                                  "a verdict or ranking word. Describe; never judge."))
        jargon = [name for name, case in JARGON if find_phrase(checked, name, case)]
        c.need(not jargon, "W2", f'{where} says "{jargon[0] if jargon else ""}". Say what the person sees, in plain words.')
        # The dash look-alikes are read before NFKC too: it turns U+FF0D into a plain hyphen. A dash inside the screen
        # words is refused in their own field, so reading the text with them still in adds no new refusal.
        c.need(not has_dash(raw) and not has_dash(checked), "W3",
               f'{where} holds an em dash or a dash look-alike. Use a full stop, a comma or a colon.')
        mixed = mixed_script(value)
        c.need(not mixed, "W5", f'{where}: the word "{mixed}" mixes letters from different alphabets. Retype it in plain letters.')
        sentence = long_sentence(without_markers(checked))
        c.need(not sentence, "W4", f'{where} holds a sentence of {len(words(sentence))} words: "{" ".join(sentence.split())}". '
                                   f"Split it into sentences under 25 words, one action each.")
    student_grams = set()
    for _, value in student:
        if text(value):
            student_grams |= ngrams(value)
    for i, entry in enumerate(d["log"]):
        copied = ngrams(entry["student_decision"]) & student_grams
        c.need(not copied, "L3", f"log[{i}] copies the student's own words. Say what happened instead.")

    # ---- solution ----
    seen_bases, seen_statements = {}, {}
    for i, pain in enumerate(s["pains"]):
        where = f"solution.pains[{i}]"
        c.need(is_int(pain["ai_score"]) and 1 <= pain["ai_score"] <= 10, "O1", f"{where}.ai_score must be a whole number from 1 to 10.")
        c.need(is_int(pain["score"]) and 1 <= pain["score"] <= 10, "O1", f"{where}.score must be a whole number from 1 to 10.")
        c.need(pain["bases"] != [], "O1", f"{where} has no basis.")
        for j in range(len(pain["bases"])):
            info = computed["refs"].get(f"{where}.bases[{j}]")
            if info and info["kind"] == "assumption":
                c.need(info.get("assumption_kind") == "problem", "O1",
                       f"{where}.bases[{j}] is an assumption of kind {info.get('assumption_kind')}: a pain comes from a problem "
                       f"assumption. A today assumption is a workaround: show it as context, never as a pain.")
            if info and info["kind"] == "group":
                c.need(info.get("group_kind") == "new problem", "O1", f"{where}.bases[{j}] is a group that isn't a new problem.")
            key = json.dumps(pain["bases"][j], sort_keys=True)
            c.need(key not in seen_bases or seen_bases[key] == i, "O2", f"{where}.bases[{j}] is already the basis of another pain.")
            seen_bases[key] = i
            if info and info.get("statement"):
                stmt = folded(info["statement"]).rstrip(".")
                c.need(stmt not in seen_statements or seen_statements[stmt] == i, "O2",
                       f"{where}.bases[{j}] has the same statement as a basis on another pain: merge the two pains.")
                seen_statements[stmt] = i
        stmt = "pain:" + folded(pain["statement"]).rstrip(".")
        c.need(stmt not in seen_statements, "O2", f"{where} has the same statement as another pain: merge them.")
        seen_statements[stmt] = i
        computed["pains"][pain["id"]] = pain_counts(pain["bases"], disc, start)
    c.need(len(target_pain) <= 1, "O3", f"{len(target_pain)} pains are marked target. The student picks one.")
    if done("solution"):
        c.need(len(target_pain) == 1, "O3", "Solution is done without a target pain picked by the student.")
        for key in RESTATE:
            c.need(text(s["restate"][key]["text"]), "O4", f"solution.restate.{key}.text is empty. Write it, or \"unknown\".")
    for key in RESTATE:
        check_part(s["restate"][key], f"solution.restate.{key}")
    # A target pain that is only something raised on its own: citing that finding stands in for an assumption.
    target_groups, target_problems = set(), set()
    if len(target_pain) == 1:
        kinds = [r.get("from") for r in target_pain[0]["bases"]]
        if kinds and all(k == "group" for k in kinds):
            target_groups = {r.get("group") for r in target_pain[0]["bases"]}
        if disc is not None and not disc.assumptions:
            target_problems = {r.get("problem") for r in target_pain[0]["bases"] if r.get("from") == "problem"}

    def cites_target(path_prefix, refs, start_kind="assumption"):
        for j, ref in enumerate(refs):
            if ref.get("from") == start_kind:
                return True
            if (target_groups or target_problems) and ref.get("from") == "ai guess":
                return True  # no assumption covers the target, so AI's guess at the risk counts (rule O9)
            info = computed["refs"].get(f"{path_prefix}[{j}]") or {}
            if target_groups and ref.get("from") in ("group", "raised") and info.get("group") in target_groups:
                return True
            if target_problems and ref.get("from") == "problem" and ref.get("problem") in target_problems:
                return True
        return False

    options = s["options"]
    if options:
        c.need(len(target_pain) == 1, "O4", "Options are shown, but no target pain is picked yet.")
        distinct = [r for r in s["raw"] if r["status"] != "near-duplicate"]
        names = {folded(r["name"]).rstrip(".") for r in distinct}
        forms = {r["form"] for r in distinct}
        c.need(len(names) >= 8, "O5", f"Only {len(names)} different raw options (near-duplicates and same names count once). Generate at least 8 before showing any.")
        c.need(len(forms) >= 5, "O5", f"The raw options cover {len(forms)} forms. Cover at least 5.")
        c.need(any(f in NOT_SOFTWARE for f in forms), "O5", "No raw option that isn't software (a service or concierge, or content or community).")
        c.need(len(options) == 3, "O6", f"solution.options holds {len(options)} options. Show exactly 3, side by side.")
        raw_ids = {r["id"]: r for r in s["raw"]}
        used = []
        own = [o for o in options if o["own_idea"]]
        c.need(len(own) <= 1, "O7", "More than one option is marked as the student's own idea.")
        for i, o in enumerate(options):
            where = f"solution.options[{i}]"
            if o["own_idea"]:
                c.need(o["raw"] == "", "O7", f"{where} is the student's own idea, so raw must be empty: it wasn't generated.")
            else:
                ok = o["raw"] in raw_ids and raw_ids[o["raw"]]["status"] == "shortlisted"
                c.need(ok, "O7", f'{where}.raw is "{o["raw"]}": name the shortlisted raw option it came from.')
                used.append(o["raw"])
            for key in ("name", "what", "cheapest_test", "by_hand"):
                c.need(text(o[key]), "O8", f"{where}.{key} is empty.")
            for key in CRITERIA:
                part = o["criteria"][key]
                c.need(text(part["text"]), "O8", f"{where}.criteria.{key}.text is empty.")
                check_part(part, f"{where}.criteria.{key}")
            if start == "discover":
                ok = cites_target(f"{where}.criteria.riskiest_assumption.evidence", o["criteria"]["riskiest_assumption"]["evidence"])
                c.need(ok, "O9", f"{where}.criteria.riskiest_assumption cites no assumption from your Discover page.")
            if o["form"] == "marketplace":
                c.need(text(o["first_market"]) and text(o["first_side"]), "O10",
                       f"{where} is a marketplace: name its narrow first market and which side comes first.")
            # A physical product, by the kind or by the option, is the hardware path (contract 0.5.0, C2.1 and C2.5:
            # 0.3.9 lost the 3D model when a physical product's student picked an option of another form).
            computed["option_referral"][o["id"]] = ("large data" if o["needs_large_data"] else
                                                    "hardware" if o["form"] == "physical product"
                                                    or product_kind == "physical product" else "")
        for raw in s["raw"]:
            if raw["status"] == "shortlisted":
                c.need(used.count(raw["id"]) == 1, "O7",
                       f'Raw option {raw["id"]} is shortlisted, but {used.count(raw["id"])} options use it. Exactly one must.')
        named = []
        if start == "discover" and disc is not None:
            named = [("assumption", aid, a.get("statement", "")) for aid, a in disc.assumptions.items()
                     if a.get("kind") == "future" and found_phrases(str(a.get("statement", "")), PRODUCT_WORDS)]
        elif start in ANSWER_STARTS and IDEA_ANSWER[start] in answers and found_phrases(answers[IDEA_ANSWER[start]], PRODUCT_WORDS):
            named = [("answer", IDEA_ANSWER[start], answers[IDEA_ANSWER[start]])]
        for kind, ident, statement in named:
            covered = any(n["source"].get("from") == kind and n["source"].get(kind if kind == "assumption" else "question") == ident
                          and text(n["need"]) for n in s["needs"])
            c.need(covered, "O12", f'"{start_of(statement)}" names a product. Write the need underneath it in solution.needs first.')
    pick = s["pick"]
    option_ids = [o["id"] for o in options]
    if text(pick["option"]):
        c.need(pick["option"] in option_ids, "O11", f'solution.pick.option is "{pick["option"]}", which is none of the options.')
    if done("solution"):
        c.need(pick["option"] in option_ids and words(pick["why"]) != [], "O11",
               "Solution is done without the student's pick and their why, in their own words.")
        c.need(not only_dont_know(pick["why"]), "O11",
               "solution.pick.why only says the student doesn't know. Ask once more for a few words on why; if they "
               "still don't know, keep the stop open.")
    for i, r in enumerate(s["rehearsals"]):
        c.need(r["label"] == "simulated", "O13", f'solution.rehearsals[{i}].label is "{r["label"]}": it must be exactly "simulated".')
        c.need(any(text(q) for q in r["ask_real_people"]), "O13",
               f"solution.rehearsals[{i}] has no question to ask a real person. Every simulated claim becomes one.")
    picked = next((o for o in options if o["id"] == pick["option"]), None)
    picked_form = picked["form"] if picked else ""

    # ---- MVBP ----
    cands = m["candidates"]
    if cands:
        c.need(2 <= len(cands) <= 3, "M1", f"mvbp.candidates holds {len(cands)}. Show 2 or 3, side by side.")
    for i, cand in enumerate(cands):
        where = f"mvbp.candidates[{i}]"
        c.need(text(cand["feature"]) and len([f for f in cand["flow"] if text(f)]) >= 2, "M2",
               f"{where}: name the feature and the flow around it, at least 2 steps a person goes through, never a lone part.")
        c.need(cand["evidence"] != [], "M3", f"{where} cites no evidence.")
        c.need(text(cand["tests"]["text"]) and cand["tests"]["evidence"] != [], "M4",
               f"{where}: name the riskiest open assumption it tests, with its citation.")
        if start == "discover":
            c.need(cites_target(f"{where}.tests.evidence", cand["tests"]["evidence"]), "M4",
                   f"{where}.tests cites no assumption from your Discover page.")
        check_part(cand["tests"], f"{where}.tests")
        if not cand["buildable"]:
            c.need(text(cand["no_build_test"]), "M4", f"{where}: no build can test this, so offer a test without a build.")
        c.need(text(cand["effort"]) and text(cand["value_proof"]) and folded(cand["effort"]) != folded(cand["value_proof"]),
               "M5", f"{where}: build effort and value-proof are two separate lines, both filled.")
        c.need(cand["type"] in TYPE_FOR_RISK[cand["risk"]], "M6",
               f'{where}: a {cand["risk"]} risk takes {" or ".join(TYPE_FOR_RISK[cand["risk"]])}, not {cand["type"]}.')
        firm = any(computed["refs"].get(f"{where}.evidence[{j}]", {}).get("firm") for j in range(len(cand["evidence"])))
        computed["candidates"][cand["id"]] = {"weak": not firm}
        if picked_form:
            # The kind decides first (contract 0.5.0, C2.1): it feeds the run kit tree through the MVBP's form.
            if product_kind in KIND_FORMS:
                fits = KIND_FORMS[product_kind]
                c.need(cand["form"] in fits, "M19", f'{where}.form is "{cand["form"]}", but the student is building '
                                                    f'{KIND_WORDS[product_kind]}: its MVBP is {" or ".join(fits)}.')
            else:
                fits = FORMS_FOR_OPTION.get(picked_form, [])
                c.need(cand["form"] in fits, "M19", f'{where}.form is "{cand["form"]}", but the picked option is a {picked_form}: '
                                                    f'its MVBP is {" or ".join(fits)}.')
            if product_kind == "agent":
                c.need(cand["ai_part"], "M19", f"{where} has no AI part, but the student is building an agent: its MVBP is "
                                               f"a page with the AI part (ai_part true, with its ai_use).")
        if cand["ai_part"]:
            c.need(cand["ai_use"] != "", "M17", f"{where} has an AI part, so name its use case from the live AI table "
                                                f"(ai_use): {'; '.join(AI_USES)}.")
        else:
            c.need(cand["ai_use"] == "", "M17", f'{where}.ai_use is "{cand["ai_use"]}", but the candidate has no AI part.')
    mpick = m["pick"]
    cand_ids = [x["id"] for x in cands]
    if text(mpick["candidate"]):
        c.need(mpick["candidate"] in cand_ids, "M7", f'mvbp.pick.candidate is "{mpick["candidate"]}", which is none of the candidates.')
    chosen = next((x for x in cands if x["id"] == mpick["candidate"]), None)
    if done("mvbp"):
        c.need(chosen is not None and words(mpick["why"]) != [], "M7", "MVBP is done without the student's pick and their why.")
        c.need(not only_dont_know(mpick["why"]), "M7", "mvbp.pick.why only says the student doesn't know. Ask once more "
                                                    "for a few words on why; if they still don't know, keep the stop open.")
        if chosen is not None:
            c.need(chosen["fits_make_window"], "M7", "The picked candidate isn't marked as fitting in the class build time. Cut until it does.")
    if chosen is not None and not chosen["buildable"]:
        for key in ("brief", "build_steps", "setup", "make", "check"):
            c.need(steps[key] == "not_run", "M7",
                   f"The picked candidate can't be tested by a build, but steps.{key} is {steps[key]}. Run its test without a build instead.")
    if chosen is not None:
        later_items = [folded(x["item"]) for x in d["later"] if x["from"] == "mvbp"]
        for cut in chosen["cuts"]:
            c.need(folded(cut) in later_items, "M8", f'The cut "{start_of(cut)}" is not on the later list (from mvbp).')
        if chosen["type"] in ("fake door", "pre-order") or m["ask"]["rung"] in MONEY_RUNGS:
            msg = m["fake_door_message"]
            c.need(NOT_BUILT_YET.search(plain(msg)) is not None, "M10",
                   "This pick needs an honest message for after the click, saying it isn't there yet "
                   "(\"isn't built yet\", \"aren't open yet\", \"not built\" or \"comes in Session 3\").")
            claims = found_phrases(msg, CLAIMS_DONE)
            c.need(not claims, "M10", f'The message after the click says "{claims[0] if claims else ""}", as if it happened. Say only that it isn\'t built yet.')
    # Read while the words are drafted, until the save that finishes the step (fix list r8 E6): words a step finished
    # earlier stand (a 0.3.2 folder's locked ask included), and the checker fails a criterion whose screen promises one.
    drafting = {k: not (same_build and previous["steps"].get(k) == "done") for k in ("mvbp", "brief")}
    for where, value in ((("mvbp.ask.text", m["ask"]["text"]), ("mvbp.fake_door_message", m["fake_door_message"]))
                         if drafting["mvbp"] else ()):
        promise = promise_in(value, m["count_before_launch"])
        c.need(not promise, "M10", f"{where} promises {promise}, which nothing in Session 2 does. An ask never promises "
                                   f"what doesn't happen: say only what the person gets on screen.")
    ask = m["ask"]
    c.need(not ask["takes_money"], "M9", "mvbp.ask takes money. Session 2 builds the ask in; taking money is set up in Launch.")
    if ask["rung"]:
        c.need(ask["rung"] not in NOT_SUCCESS, "M9", f'The ask is a {ask["rung"]}, which never counts as success. Pick an act from the ladder.')
        c.need(ask["strength"] == LADDER[ask["rung"]], "M9",
               f'mvbp.ask.strength must be the ladder\'s text for {ask["rung"]}, word for word: "{LADDER[ask["rung"]]}"')
    else:
        c.need(ask["strength"] == "", "M9", "mvbp.ask.strength is filled, but the ask has no rung.")
    # The ask's act comes from its rung, never from its words (fix list r11 A6; r12, the call: the word backstop for
    # reactions is gone, since it half-caught a class it can't close): "Save this plan" on a button is an honest ask of a
    # fake door click, and so are "Rate my deposit risk" and "Give feedback on my letter". What the mark counts is that
    # rung's act (rule M14); a reaction asked for in words is the published word-list limit.
    symbol = next((ch for ch in ask["text"] if unicodedata.category(ch) in ("So", "Sk")), "")
    c.need(not symbol, "M9", f'The ask holds the symbol "{symbol}". An ask names an act in words, never a reaction to tap.')
    if done("mvbp"):
        c.need(text(ask["text"]) and ask["rung"] != "", "M9", "MVBP is done without one real ask from the signal ladder.")
        for key in CONDITIONS:
            cond = m["conditions"][key]
            c.need(cond["state"] in ("met", "not yet") and text(cond["would_meet"]), "M11",
                   f"mvbp.conditions.{key}: mark it met or not yet, and say what would meet it.")
        c.need(text(m["viewers"]["who"]) and m["viewers"]["kind"] != "", "M12",
               "MVBP is done without the planned viewers: who will see it, and their kind.")
    c.need(m["conditions"]["pays"]["state"] != "met", "M11", "mvbp.conditions.pays is met, but Build takes no money: it is not yet.")
    first_round = ck["rounds"][0]["date"] if ck["rounds"] else None
    for key in ("value", "feedback"):
        cond = m["conditions"][key]
        if cond["state"] == "met":
            uses = [r for r in cond["evidence"] if r.get("from") == "use"]
            others = [r for r in cond["evidence"] if r.get("from") != "use"]
            c.need(uses != [] and others == [], "M11", f"mvbp.conditions.{key} is met, so it cites only use citations: "
                                                        f"what a person with the problem did with the MVBP. Interview facts come from before it existed.")
            for j, r in enumerate(uses):
                where = f"mvbp.conditions.{key}.evidence"
                fits = VALUE_ACTS if key == "value" else ACTS
                c.need(r.get("did") in fits, "M11", f'{where}: "{start_of(str(r.get("did", "")))}" doesn\'t meet {key}. '
                                                    f'It takes one of: {"; ".join(fits)}.')
                ok = first_round is not None and is_date(r.get("date")) and first_round <= r["date"] <= today
                c.need(ok, "M11", f"{where}: a use is dated on or after the first check round and no later than today.")
                close = found_phrases(str(r.get("who", "")), VIEWER_WORDS)
                c.need(not close, "M11", f'{where}: "{close[0] if close else ""}" is someone close to the student, so it can\'t meet a condition.')
    mark, locked = m["success_mark"], m["locked"]
    if text(locked["locked_on"]):
        if c.need(is_date(locked["locked_on"]), "M15", f'mvbp.locked.locked_on is "{locked["locked_on"]}": write the date it was locked.'):
            c.need(locked["locked_on"] <= d["updated"] and locked["locked_on"] <= today, "M15",
                   f"mvbp.locked.locked_on is {locked['locked_on']}, after updated or after today ({today}).")
            drafted = min([e["date"] for e in d["log"] if e["step"] == "mvbp"] or [d["created"]])
            c.need(locked["locked_on"] >= d["created"] and locked["locked_on"] >= drafted, "M15",
                   f"mvbp.locked.locked_on is {locked['locked_on']}, before the Build was created or before MVBP started ({drafted}).")
        check_mark(c, locked, "mvbp.locked", locked["locked_on"], "locked_on", ask["rung"])
        c.need(mark_fields(mark) == mark_fields(locked), "M15",
               "The success mark differs from its locked copy. It can't change after locking.")
    else:
        c.need(mark_fields(locked) == EMPTY_MARK, "M15", "mvbp.locked holds a mark without locked_on.")
        if mark_set(mark):
            check_mark(c, mark, "mvbp.success_mark", d["updated"], "updated", ask["rung"])
    if done("mvbp"):
        c.need(text(locked["locked_on"]), "M15", "MVBP is done without a locked success mark.")
    if previous is not None and previous["locked"] is not None:
        if previous["created"] != d["created"]:
            c.refuse("M16", f'build.html holds a locked success mark from a Build started on {previous["created"]}. '
                            f"Keep it as build-old-<today>.html (and build.json as build-old-<today>.json) before starting again.")
        else:
            c.need(mark_fields(previous["locked"]) == mark_fields(locked) and previous["locked"].get("locked_on") == locked["locked_on"],
                   "M16", "The locked success mark differs from the one on the page this build would replace. It can't change.")
            c.need(previous["rung"] == ask["rung"], "M16",
                   f'The ask\'s rung is "{ask["rung"]}", but the page this build would replace locked "{previous["rung"]}". '
                   f"The rung is locked with the mark.")
    if chosen is not None:
        if chosen["ai_part"] and done("mvbp"):
            c.need(mpick["ai_mode"] != "", "M17", "The picked candidate has an AI part, so the student picks its AI mode: "
                                                 "sample answers, by hand, or live.")
        if not chosen["ai_part"]:
            c.need(mpick["ai_mode"] == "", "M17", f'mvbp.pick.ai_mode is "{mpick["ai_mode"]}", but the picked candidate has no AI part.')
        if mpick["ai_mode"] == "live":
            c.need(chosen["risk"] == "quality", "M17", "The AI mode is live, but the candidate's risk isn't quality. A live model "
                                                      "only when the AI's answers are the riskiest thing to test; otherwise "
                                                      "sample answers or by hand.")
            row = LIVE_AI.get(chosen["ai_use"], {})
            c.need(row.get("offered") is True, "M17", f'The AI mode is live, but the live AI table offers no live model for '
                                                      f'"{chosen["ai_use"] or "no use case"}": {row.get("why", "name the use case first")}.')
            c.need(chosen["form"] != "extension", "M17", "The AI mode is live, but the MVBP is an extension: the key would end "
                                                         "up inside it. Use sample answers or by hand in Session 2.")
    elif mpick["ai_mode"]:
        c.refuse("M17", "mvbp.pick.ai_mode is set, but no candidate is picked.")
    mark_now = locked if text(locked["locked_on"]) else mark
    if is_date(mark_now["date"]):
        before_launch = mark_now["date"] <= LAUNCH_DATE
        # A drafted mark may wait, with its stop open, for the counting question (the skill asks it after the draft
        # is saved, rule S6); a locked mark never goes without it.
        asking = not text(locked["locked_on"]) and steps["mvbp"] == "running" and text(d["waiting_on_student"])
        c.need(m["count_before_launch"] or not before_launch or asking, "M18",
               f"The success mark is dated {mark_now['date']}, on or before Launch ({LAUNCH_DATE}), but the student hasn't said "
               f"yes to counting before Launch with a form (mvbp.count_before_launch). Date it after Launch, or ask.")
        if before_launch and mark_now["act"]:
            c.need(mark_now["act"] in FORM_ACTS, "M18",
                   f'The success mark is dated {mark_now["date"]}, on or before Launch, but a form can\'t record "{mark_now["act"]}": '
                   f'it records only {"; ".join(FORM_ACTS)}. Move the date after Launch ({LAUNCH_DATE}), or change the act.')
            named = act_words(mark_now["act"])
            if mark_now["act"] in FORM_ACTS and text(mark_now["metric"]):
                c.need(any(find_phrase(mark_now["metric"], w) for w in named), "M18",
                       f'The success mark counts "{mark_now["act"]}" through a form, but its metric doesn\'t say so: name the '
                       f'act in it ({" or ".join(named)}), so the form counts what the mark says.')
        c.need(not (m["count_before_launch"] and not before_launch), "M18",
               f"mvbp.count_before_launch is true, but the mark is dated {mark_now['date']}, after Launch ({LAUNCH_DATE}): "
               f"counting starts in Launch.")
    elif m["count_before_launch"]:
        c.refuse("M18", "mvbp.count_before_launch is true, but the success mark has no date yet.")
    ease = set(found_phrases(mpick["why"], EASE_WORDS))
    computed["ease"] = sorted(ease)
    computed["ask_strength"] = LADDER.get(ask["rung"], "")
    who_words = found_phrases(m["viewers"]["who"], VIEWER_WORDS)
    computed["viewers_warning"] = m["viewers"]["kind"] in ("friends or classmates", "both") or bool(who_words)
    computed["viewer_words"] = who_words

    # ---- the lock file ----
    lock_data, lock_problems = (None, []) if lock is None else lock
    needs_lock = text(locked["locked_on"]) or done("mvbp")
    kept_entries = []  # (part, snapshot, brief text, check rounds) from each kept redo file
    if lock is None:
        c.refuse("N1", f"There is no {LOCK_FILE} next to build.json. --start writes it and the page script keeps it: "
                       f"put back the one Build wrote, or start Build over (/build, Starting over).")
    elif lock_problems:
        for problem in lock_problems:
            c.refuse("N1", problem + ".")
    else:
        c.need(lock_data["created"] == d["created"], "N1",
               f'{LOCK_FILE} comes from a Build started on {lock_data["created"]}. Keep it as build-old-<today>-lock.json before starting again.')
        lock_mark = lock_data["mark"]
        if lock_mark is None:
            c.need(not needs_lock, "N1", f"The success mark is locked in build.json, but {LOCK_FILE} holds no mark. "
                                         f"Write it with --lock mark.")
        else:
            c.need(text(lock_mark["locked_on"]) and text(lock_mark["metric"]) and lock_mark["act"] != "", "N1",
                   f"{LOCK_FILE} holds an empty mark. Keep it as build-old-<today>-lock.json, then write it again with --lock mark.")
            c.need(mark_fields(lock_mark) == mark_fields(locked) and lock_mark["locked_on"] == locked["locked_on"], "N2",
                   f"The success mark in build.json differs from the one in {LOCK_FILE} (or build.json has none). "
                   f"It can't change after locking.")
            c.need(lock_data["ask"]["rung"] == ask["rung"], "N2",
                   f'The ask\'s rung is "{ask["rung"]}", but {LOCK_FILE} locked "{lock_data["ask"]["rung"]}" with the mark. It can\'t change.')
            c.need(lock_data["pick"] == picks_of(d), "N2",
                   f"The picks (the option and its form, the candidate, its form and AI use case, the AI mode, counting "
                   f"before Launch) differ from the ones {LOCK_FILE} locked with the mark. They can't change after locking.")
            if done("brief"):
                c.need(mark_fields(b["success_mark"]) == mark_fields(lock_mark), "N2",
                       f"brief.success_mark differs from the mark in {LOCK_FILE}.")
        receipt, page_receipt = lock_data["receipt"], (previous or {}).get("receipt")
        if mode == "--rebuild-page":
            c.need(receipt is not None and receipt["state"] == state_digest(d), "N8",
                   f"--rebuild-page writes the page again only from the state {LOCK_FILE}'s receipt holds, and build.json "
                   f"has changed since that save (or there is no receipt). Put build.json back as it was, then run it again.")
        elif receipt is not None and previous is None:
            c.refuse("N8", f"build.html is missing or can't be read, but {LOCK_FILE} holds the receipt of the page Build "
                           f"last wrote. Every check against the page before needs it: run --rebuild-page, which writes it "
                           f"again from build.json when build.json is that same state.")
        elif receipt != page_receipt and (receipt is not None or page_receipt is not None):
            c.refuse("N8", f"build.html and {LOCK_FILE} don't hold the same receipt, so one of them isn't the copy Build "
                           f"last wrote (an older page put back, or a file replaced). Put back the files Build wrote.")
        # The receipt covers the lock and the page's own data too, and product/'s saves keep copies of it (fix list A1
        # to A3): checked on the lock as it is on disk, before this run changes it.
        disk = read_lock(folder) if folder is not None else None
        if disk is not None and disk[0] is not None and not disk[1]:
            for rule, message in chain_problems(folder, disk[0], previous, d, mode, lock_data, arg):
                c.refuse(rule, message)
        snap, text_snap = lock_data["criteria"], lock_data["brief"]
        if done("brief") or active("build_steps"):
            if c.need(snap is not None and text_snap is not None, "N3",
                      f"Brief is approved, but {LOCK_FILE} holds no snapshot of the approved brief. Write it with --lock criteria."):
                c.need(crit_snapshot(snap) == crit_snapshot(b["criteria"]), "N3",
                       f"The brief's criteria differ from the approved snapshot in {LOCK_FILE}. Approved criteria can't change; "
                       f"a redo goes through --redo criteria.")
                c.need(text_snap == brief_snapshot(b), "N3",
                       f"The brief's text (user, job, core flow, out of scope or the end-to-end check) differs from the approved "
                       f"snapshot in {LOCK_FILE}. An approved brief changes only through --redo criteria.")
        else:
            c.need(snap is None and text_snap is None, "N5", f"{LOCK_FILE} holds the approved brief, but Brief is not done.")
        snap = lock_data["checks"]
        if done("build_steps") or active("make"):
            if c.need(snap is not None, "N4", f"Build steps are approved, but {LOCK_FILE} holds no snapshot of the approved build steps."):
                c.need(check_snapshot(snap) == check_snapshot(bs), "N4",
                       f"The build steps (a step's phase, change, files, criteria, check, minutes or on-screen mark, or the "
                       f"stack, the counting line, sample data or the run kit) differ from the approved snapshot in "
                       f"{LOCK_FILE}. Approved build steps change only through --redo checks.")
        else:
            c.need(snap is None, "N5", f"{LOCK_FILE} holds approved checks, but Build steps are not done.")
        for i, entry in enumerate(lock_data["history"]):
            name = entry["kept_as"]
            ok = name not in ("", LOCK_FILE) and "/" not in name and "\\" not in name
            old = None
            if ok:
                try:
                    old = json.loads(pending[name]) if name in pending else json.loads((folder / name).read_text(encoding="utf-8"))
                    ok = kept_snapshot_ok(old, entry["replaced"])
                except (OSError, ValueError, RecursionError):
                    ok = False
            if ok:
                maker = crit_snapshot if entry["replaced"] == "criteria" else check_snapshot
                kept_entries.append((entry["replaced"], maker(old[entry["replaced"]]),
                                     brief_snapshot_of_lock(old.get("brief")), redacted_rounds(old["check_rounds"]),
                                     redacted_make(old["make"])))
            c.need(ok, "N5", f'{LOCK_FILE}.history[{i}] names "{name}", which isn\'t next to build.json '
                             f"holding the full {entry['replaced']} it replaced, and the check rounds and Make as they were.")
        computed["redos"] = [{"replaced": e["replaced"], "on": e["on"]} for e in lock_data["history"]]
        # The snapshots say the same as the page this build would replace, unless the redo path cleared them,
        # with the old ones and the page's check rounds in a kept file (rules N7 and N5).
        if same_build:
            now_parts = {"criteria": crit_snapshot(lock_data["criteria"]) if lock_data["criteria"] is not None else None,
                         "brief": lock_data["brief"],
                         "checks": check_snapshot(lock_data["checks"]) if lock_data["checks"] is not None else None}
            for part in ("criteria", "brief", "checks"):
                before, now = previous.get(part), now_parts[part]
                if before is None or before == now:
                    continue
                if not c.need(now is None, "N7", f"The approved {part} differ from the ones on the page this build would replace. "
                                                 f"They change only through --redo, which keeps the old ones and clears them first."):
                    continue
                kind = "checks" if part == "checks" else "criteria"
                kept = [e for e in kept_entries if e[0] == kind
                        and (e[1] == before if part != "brief" else e[2] == before)]
                c.need(kept != [], "N7", f"The approved {part} were cleared, but no kept redo file holds the ones the page showed.")
                c.need(any(e[3] == previous["rounds"] and e[4] == previous["data"]["make"] for e in kept), "N5",
                       "The kept redo file doesn't hold the check rounds and Make exactly as the page this build would "
                       "replace showed them.")

    # ---- brief ----
    crit_ids = [x["id"] for x in b["criteria"]]
    if done("brief"):
        for key in ("user", "job", "core_flow"):
            c.need(text(b[key]), "B1", f"brief.{key} is empty.")
        c.need(text(b["end_to_end"]["check"]) and b["end_to_end"]["where"] in ("browser", "phone"), "B1",
               "brief.end_to_end needs one check a non-coder can do, in a browser or on a phone.")
        c.need(any(text(x) for x in b["out_of_scope"]), "B1", "brief.out_of_scope has no item.")
        c.need(b["approved_by_student"], "B5", "Brief is done without the student's explicit approval.")
        c.need(mark_fields(b["success_mark"]) == mark_fields(locked) and text(locked["locked_on"]), "B6",
               "brief.success_mark is not the locked mark. Copy it from mvbp.locked.")
    if b["criteria"] or done("brief"):
        c.need(3 <= len(b["criteria"]) <= 7, "B2", f"brief.criteria holds {len(b['criteria'])}. Write 3 to 7.")
    # The ask and the message a finished MVBP approved stand (fix list r9 A3, as r8 B2 gave rule T7): screen words that
    # repeat them get the same answer, an earlier kit's folder included.
    # A part of one is the same answer when it is one or more of its whole sentences (fix list r10 A8): the words a done
    # MVBP approved stand, sentence by sentence; a part of a sentence never does, since it can leave out a negation.
    approved_mvbp = set()
    for x in ((m["ask"]["text"], m["fake_door_message"]) if done("mvbp") else ()):
        parts = sentences(x) if text(x) else []
        approved_mvbp |= {question_key(" ".join(parts[i:j])) for i in range(len(parts)) for j in range(i + 1, len(parts) + 1)}
    approved_mvbp.discard("")
    for i, crit in enumerate(b["criteria"] if drafting["brief"] else []):
        if question_key(crit["shows"]) in approved_mvbp:
            continue
        promise = promise_in(crit["shows"], m["count_before_launch"])
        c.need(not promise, "B10", f"brief.criteria[{i}].shows promises {promise}, which nothing in Session 2 does. The "
                                   f"screen never promises what doesn't happen: say only what the person gets on screen.")
    for i, crit in enumerate(b["criteria"]):
        where = f"brief.criteria[{i}]"
        c.need(text(crit["when"]) and text(crit["then"]), "B2", f"{where}: write both when and then.")
        c.need(not re.match(r"\s*when\b", plain(crit["when"]), re.I) and not find_phrase(crit["when"], "then"), "B2",
               f"{where}.when starts with \"When\" or holds \"then\". The page adds When; write and in place of then.")
        c.need(not re.match(r"\s*then\b", plain(crit["then"]), re.I), "B2",
               f"{where}.then starts with \"then\". The page adds it: start with what happens.")
        if drafting["brief"]:  # a brief approved by an earlier kit stands as it was
            c.need(not re.search(r"[\r\n]", crit["shows"].strip()), "B2",
                   f"{where}.shows holds more than one line. It is one line, exactly as the screen has it; what else the "
                   f"screen has (several labels, a list) is said in then, in your own words.")
        if drafting["brief"]:  # quotes in when or then are the screen's words only (fix list r12 A8); an approved brief stands
            for key in ("when", "then"):
                for quoted in QUOTE_SPAN.findall(plain(crit[key])):
                    inner = heading_key(quoted[1:-1])
                    c.need(inner != "" and f" {inner} " in f" {heading_key(crit['shows'])} ", "B12",
                           f"{where}.{key} quotes {quoted}, which isn't this test's screen words (shows). Quotes in when or "
                           f"then read as words the screen shows: say it in plain words, with no quotes. The student's own "
                           f"words stay, word for word, in clarifications.")
        for key in ("when", "then"):
            # The test's own screen words, quoted in its then (fix list r12 A8), are the product's words, never vague prose.
            vague = found_phrases(without_screen_words(without_real_quotes(crit[key], corpus), [crit["shows"]] if text(crit["shows"]) else []),
                                  VAGUE_WORDS)
            c.need(not vague or has_number(crit[key]), "B3",
                   f'{where}.{key} says "{vague[0] if vague else ""}" with no number. Say what you can see go in and come out.')
        # Declared limits (fix list r11 A1), by structure only: each has a name, the names differ, and its value is a
        # number the criterion's own when or then names. Which numbers are limits is the brief's to declare and the
        # student's to approve; nothing here reads one out of the words.
        # The numbers the test states, in when, then or its screen words (fix list r12 A6), each set against whatever unit
        # it has ("over 10MB", "30s", "the 10th", "thirty", a price only the screen words hold).
        named = stated_values(crit["when"] + " . " + crit["then"] + " . " + crit.get("shows", ""))
        seen_names = set()
        for j, limit in enumerate(crit.get("limits") or []):
            spot = f"{where}.limits[{j}]"
            c.need(text(limit["what"]), "B11", f"{spot}.what is empty: name the limit in a few plain words (tickets in one order).")
            c.need(folded(limit["what"]) not in seen_names, "B11",
                   f'{spot}.what is "{limit["what"]}", the name of another limit of this criterion. Each limit has its own name.')
            seen_names.add(folded(limit["what"]))
            value = limit_number(limit["value"])
            if not c.need(value is not None, "B11", f"{spot}.value is {limit['value']!r}, which is no number a person "
                                                     f"types or a screen shows. Write the number the test states."):
                continue
            c.need(value in named, "B11",
                   f"{spot}.value is {number_said(value)}, a number this criterion's when, then and screen words don't name"
                   + (f" (they name {', '.join(number_said(v) for v in sorted(named))})" if named else " (they name none)")
                   + ". A limit is a number the criterion itself states: write it there, or take the limit out.")
            if limit.get("step") is not None:
                step = limit_number(limit["step"])
                fits = step is not None and step > 0 and limit["kind"] == "typed" and (value / step) == (value / step).to_integral_value()
                c.need(fits, "B11", f"{spot}.step is {limit['step']!r}: a step is the smallest change the box takes (1 for "
                                    f"whole dollars, 0.01 for cents), above 0, on a typed limit only, and the value is a "
                                    f"whole number of steps.")
    # Markers and open questions agree at every save (fix list r8 E2): each [NEEDS CLARIFICATION: <question>] in the
    # brief's text names a question open_questions holds, and each open question is marked where it sits. A marker with
    # no question in it needs an open question too.
    open_keys = [question_key(q) for q in b["open_questions"]]
    marked = [(where, marker, question_key(marker[1:-1].split(":", 1)[1]) if ":" in marker else "")
              for where, value in brief_texts(d) for marker in open_markers(value)]
    loose = [where for where, value in brief_texts(d) if NEEDS_CLARIFICATION.search(without_markers(value))]
    for where, marker, key in marked:
        c.need(key in open_keys if key else bool(open_keys), "B4",
               f'{where} holds "{start_of(marker)}", but brief.open_questions holds no such question. Each marker names an '
               f"open question, word for word: put it back in open_questions, or fill the marker with the student's answer.")
    for where in loose:
        c.need(bool(open_keys), "B4", f"{where} holds the mark of an open question, but brief.open_questions is empty.")
    for i, key in enumerate(open_keys):
        c.need(any(k == key for _, _, k in marked), "B4",
               f"brief.open_questions[{i}] isn't marked in the brief's text: write [NEEDS CLARIFICATION: <the question>] where "
               f"the guess sits.")
    if same_build and isinstance(previous["data"].get("brief"), dict):
        was = previous["data"]["brief"]
        was_open = {question_key(q) for q in was.get("open_questions") or [] if isinstance(q, str)}
        was_kept = [question_key(q.get("question", "")) for q in was.get("clarifications") or [] if isinstance(q, dict)]
        new = [q for q in b["clarifications"][len(was_kept):]]
        if [question_key(q["question"]) for q in b["clarifications"][:len(was_kept)]] == was_kept:
            c.need(len(new) <= 1, "B4", f"{plural(len(new), 'answer', 'answers')} recorded in one save: each open question "
                                        f"is asked on its own, and its answer saved before the next is asked.")
            for q in new:
                key = question_key(q["question"])
                c.need(key in was_open and key not in open_keys, "B4",
                       f'brief.clarifications records an answer to "{start_of(q["question"])}", which wasn\'t an open '
                       f"question on the page before (or still is). An answer goes with the question it answers.")
        else:
            c.refuse("B4", "brief.clarifications lost or changed an answer recorded earlier. Recorded answers stay as they were.")
    if b["approved_by_student"]:
        c.need(b["open_questions"] == [], "B4", "brief.approved_by_student is true, but brief.open_questions still holds a "
                                               "question. Ask it, record the answer, then ask for approval.")
    for i, q in enumerate(b["open_questions"]):
        c.need(text(q), "B4", f"brief.open_questions[{i}] is empty.")
    if done("brief") or active("build_steps"):
        c.need(b["open_questions"] == [], "B4", "brief.open_questions still holds a question. Ask the student, move it to "
                                               "clarifications with their answer, then fill it in.")
        for where, value in brief_texts(d):
            found = open_markers(value)
            loose = NEEDS_CLARIFICATION.search(plain(value))
            shown = found[0] if found else (loose.group(0) if loose else "")
            c.need(not found and not loose, "B4", f'{where} holds "{start_of(shown)}", the mark of an open question. '
                                                  f"Ask the student, then fill it.")
        for i, q in enumerate(b["clarifications"]):
            c.need(text(q["answer"]), "B4", f"brief.clarifications[{i}] has no answer from the student yet.")
    total_words = sum(len(words(v)) for _, v in brief_texts(d))
    c.need(total_words <= BRIEF_WORD_LIMIT, "B7", f"The brief is {total_words} words. Keep it to one page: {BRIEF_WORD_LIMIT} at most.")
    for where, value in brief_texts(d) + [("brief.success_mark.metric", b["success_mark"]["metric"])]:
        names = [name for name, case in FRAMEWORK_NAMES if find_phrase(value, name, case)]
        c.need(not names, "B8", f'{where} names "{names[0] if names else ""}". Say what and why in plain words.')
        file_name = FILE_NAME.search(plain(value))
        stack = [name for name in STACK_NAMES if find_phrase(value, name, True)]
        c.need(file_name is None and not stack, "B9",
               f'{where} names "{file_name.group(0) if file_name else (stack[0] if stack else "")}". '
               f"File and stack names go in the build steps.")

    # ---- build steps ----
    plan = bs["list"]
    tree_name, tree_addons = tree_kit(d)
    computed["kit"] = {"name": tree_name, "addons": tree_addons}
    live = "Live AI key" in tree_addons
    if active("build_steps"):
        c.need(bs["kit"] == {"name": tree_name, "addons": tree_addons}, "R1",
               f'build_steps.kit is {json.dumps(bs["kit"])}, but the tree picks {json.dumps({"name": tree_name, "addons": tree_addons})}. '
               f"Copy the kit --kit prints.")
        if plan and tree_name:
            want = hello_step(tree_name)
            got = {k: plan[0][k] for k in want if k in plan[0]}
            c.need(got == want, "R2", "Build step 1 isn't the hello screen step for this kit. Copy it as --kit prints it.")
    c.need(len(plan) <= 8, "T1", f"build_steps.list holds {len(plan)} steps. Keep to 8 or fewer.")
    if done("build_steps"):
        c.need(len(plan) >= 1, "T1", "Build steps are done with no step.")
        c.need(bs["sample_data_only"], "T7", "Build steps are done without sample_data_only true. Session 2 uses sample data only.")
        c.need(bs["approved_by_student"], "T8", "Build steps are done without the student's approval.")
        c.need(text(bs["counting"]), "T11", "Build steps are done without the counting line: how the student counts the success mark.")
    if text(bs["counting"]) and is_date(locked["date"]):
        in_launch = COUNTING_IN_LAUNCH.search(plain(bs["counting"])) is not None
        if "Counting before Launch" in tree_addons:
            names_form = find_phrase(bs["counting"], "Tally") or find_phrase(bs["counting"], "Google Forms")
            c.need(names_form and not in_launch, "T11",
                   f"The mark is dated {locked['date']}, on or before Launch ({LAUNCH_DATE}), so counting starts now, through "
                   f"the form other people can reach: name it (Tally or Google Forms), and don't say counting starts in Launch.")
        else:
            c.need(in_launch, "T11", "The mark is dated after Launch, so the counting line says counting starts in Session 3 "
                                     "(Launch), when the MVBP can go live.")
    order = [PHASES.index(x["phase"]) for x in plan]
    c.need(order == sorted(order), "T2", "Build steps are out of order: setup, then foundation, then the core flow, then polish.")
    if plan:
        c.need(any(x["on_screen"] for x in plan[:2]), "T3", "Nothing is on screen by step 2. Make step 1 or 2 show something.")
    for i, x in enumerate(plan):
        where = f"build_steps.list[{i}]"
        c.need(text(x["change"]) and text(x["check"]), "T4", f"{where}: write the one change and its check.")
        c.need(x["criteria"] != [] or x["n"] == 1, "T4", f"{where} names no criterion it serves.")
        for cid in x["criteria"]:
            c.need(cid in crit_ids, "T4", f'{where} names "{cid}", which isn\'t a criterion in the brief.')
        c.need(0 < x["check_minutes"] < 2, "T5", f"{where}.check_minutes is {x['check_minutes']}: a check takes under 2 minutes.")
        chk = plain(x["check"])
        opens = AS_FILE.search(chk) or (FILE_OPEN.search(chk) if "localhost" not in chk.lower() else None)
        c.need(opens is None, "T13", f'{where}.check says "{opens.group(0) if opens else ""}". The app is opened on '
                                     f"localhost (an extension inside Chrome), never as a file.")
    for cid in crit_ids:
        computed["coverage"][cid] = [x["n"] for x in plan if cid in x["criteria"]]
    if done("build_steps") or active("make"):
        for cid in crit_ids:
            c.need(computed["coverage"][cid] != [], "T6", f"No build step serves {cid}. Every criterion needs one.")
        for x in b["criteria"]:
            if text(x["shows"]):
                named = [st["n"] for st in plan if x["id"] in st["criteria"] and heading_key(x["shows"]) in heading_key(st["check"])]
                c.need(named != [], "T14", f'{x["id"]} has the screen words "{start_of(x["shows"])}", but no step that serves it '
                                           f"names them in its check. The step that shows them says so, word for word.")
    # The brief's screen words were checked in their own field and approved (fix list r8 B2): a step that quotes them
    # (its check names them, rule T14) is read without them, as W1 reads every field, so the same words never get two
    # answers ("Nothing was charged." passes Brief, so it passes here).
    approved = {quote_key(x["shows"]) for x in b["criteria"] if text(x["shows"])} - {""}
    for where, value in steps_texts(d):
        value = without_screen_words(value, approved)
        hits = [p for p in NOT_IN_SESSION_2 if unnegated(value, p) and not (live and p in KEY_TERMS)]
        c.need(not hits, "T7", f'{where} mentions "{hits[0] if hits else ""}". No login, accounts, payments or API keys in Session 2.')
    if tree_name == "Phone app":
        for i, x in enumerate(plan):
            named = [f for f in x["files"] if CODE_PATH.search(plain(f)) or FILE_NAME.search(plain(f))]
            for v in (x["change"], x["check"]):
                named += [m.group(0) for m in (FILE_NAME.search(plain(v)), CODE_PATH.search(plain(v))) if m]
            c.need(not named, "T12", f'build_steps.list[{i}] names "{named[0] if named else ""}". Expo makes the files when the '
                                     f"app is created, so a step names the screen it changes.")
    if tree_name == "Phone app" and text(bs["stack"]):
        c.need(find_phrase(bs["stack"], "React Native") and find_phrase(bs["stack"], "Expo"), "T9",
               "The run kit is the Phone app, so the stack is React Native with Expo.")
    made = {x["n"]: x for x in mk["steps"]}
    for x in plan:
        step = made.get(x["n"], {})
        if x["done"]:
            c.need(step.get("check_result") == "passed" and step.get("state") in ("running", "done"), "T10",
                   f"Build step {x['n']} is ticked done, but its Make step hasn't passed its check.")
        else:
            c.need(step.get("state") != "done", "T10", f"Make finished step {x['n']}, but build step {x['n']} isn't ticked.")

    # ---- privacy and the product folder ----
    fl_answers = d.get("first_look", EMPTY_FIRST_LOOK)
    for where, answer in (("first_look.name.answer", fl_answers["name"]["answer"]),
                          ("first_look.name.name", fl_answers["name"]["name"]),
                          ("first_look.look.answer", fl_answers["look"]["answer"]),
                          ("first_look.look.feel", fl_answers["look"]["feel"])):
        c.need(not has_contact(answer), "P1", f"{where} holds an email address or a phone number. Write it as \"[an email]\" "
                                              f"or \"[a phone number]\" in the student's words, and tell them so in one line.")
    for n, answer in answers.items():
        c.need(not has_contact(answer), "P1", f"Answer {n} holds an email address or a phone number. Write it as \"[an email]\" "
                                              f"or \"[a phone number]\" in the student's words, and tell them so in one line."
                                              + (" " + NOT_A_PHONE if phone_like(answer) else ""))
    interview_grams = set()
    if disc is not None:
        for line in disc.interview_lines():
            interview_grams |= ngrams(line)
    for where, value in product_texts(d):
        if not text(value):
            continue
        contact = product_contact(value)
        c.need(not contact, "P1", f"{where} holds {contact}. It goes into product/."
                                  + (" " + NOT_A_PHONE if contact == "a phone number" else ""))
        c.need(not (ngrams(value) & interview_grams), "P1",
               f"{where} copies 6 or more words from an interview. Interviews never go into product/.")
        pointer = INTERVIEW_POINTER.search(plain(value)) or INTERVIEW_ID.search(plain(value))
        c.need(pointer is None, "P1", f'{where} says "{pointer.group(0) if pointer else ""}", pointing at a person. Use a role.')
    # ---- the product folder, as git itself says (B17: never from a note) ----
    facts, scan = None, {"discover": [], "contacts": [], "keys": [], "popups": [], "ai_calls": [], "pages": []}
    if rp != STARTING["repo"]:
        c.need(rp["folder"] == "product" and COMMIT.fullmatch(rp["first_commit"]) is not None, "P2",
               f'repo is {json.dumps(rp)}: the folder is product and first_commit is the first save\'s id '
               f"(git rev-list --max-parents=0 HEAD, its first 7 characters).")
        if not (folder / "product").is_dir():
            c.refuse("P2", "repo is filled in, but there is no product/ folder next to build.json.")
        else:
            facts = repo_facts(folder)
            if not facts["git"]:
                c.refuse("P2", "git can't run here, so Build can't check product/. Install git (the pre-work), then save again.")
            elif facts["idea_error"]:
                c.refuse("P3", f'git couldn\'t say whether the idea folder is inside a git repo. git said: "{facts["idea_error"]}". '
                               f"That is unknown, never \"not in git\": fix what git says, then save again.")
            elif facts["product_error"]:
                c.refuse("P2", f'git couldn\'t read product/. git said: "{facts["product_error"]}". That is unknown, never '
                               f'"not a repo": fix what git says (never run git init over it), then save again.')
            else:
                c.need(not facts["idea_in_git"], "P3", "The idea folder is inside a git repo, so your interview notes could "
                                                       "end up in a save. Move the idea folder outside that repo (never delete "
                                                       "anything to fix it), then save again.")
                if c.need(facts["own_repo"], "P2", "product/ is not its own git repo: run git init in product/."):
                    first = facts["chain"][0] if facts["chain"] else ""
                    c.need(bool(first) and first.startswith(rp["first_commit"]), "P2",
                           f'repo.first_commit is "{rp["first_commit"]}", but git says product/\'s first save is '
                           f'{first[:7] or "not made yet"}.')
                    allowed = ("the first save", "the second save") if tree_name == "Phone app" else ("the first save",)
                    c.need(facts["gitignore_from"] in allowed, "P4",
                           "git says product/'s first save has no .gitignore that ignores .env, .env.local and node_modules"
                           + (" (nor does the second save, straight after Expo's)" if tree_name == "Phone app" else "")
                           + ", or a .env file is in it. Start product/ again before any key exists.")
                    c.need(not facts["env_tracked"], "P4", f'git tracks {facts["env_tracked"][0] if facts["env_tracked"] else ""}. '
                                                         f"A .env file never goes in a save. If it held a key, replace the key "
                                                         f"first. Then move the file out of product/ and start product/'s history "
                                                         f"again from the files as they are now (rule P5 says how).")
                    scan = scan_product(folder, facts, interview_grams, live)
                    hits = scan["discover"] + scan["contacts"]
                    c.need(not hits, "P5", f"product/ holds {hits[0] if hits else ''}. Interviews, Discover's and Build's files "
                                           f"and people's details never go in product/: move it out."
                                           + (" " + NOT_A_PHONE if hits and "a phone number" in hits[0] else ""))
                    past = history_scan(folder, interview_grams) if not hits and not facts["env_tracked"] else []
                    c.need(not past, "P5", f"product/'s save history holds {past[0] if past else ''}. GitHub would get every "
                                           f"save in Session 3, so start the history again from the files as they are now "
                                           f"(never rewrite it): if a key was in it, replace the key first; run render_page.py build.json "
                                           f"--keep-history, which keeps product/.git next to build.json; in product/ run git init, set "
                                           f"your name and email again, and make one first save of the files as they are; "
                                           f"then save repo.first_commit as that save.")
                    c.need(not facts["remotes"], "P6", f'product/ has the git remote "{facts["remotes"][0] if facts["remotes"] else ""}". '
                                                       f"Saves stay on this laptop in Session 2: remove it (git remote remove "
                                                       f"<name> in product/). GitHub is Session 3, Launch.")
                    extra = extra_instructions(folder)
                    c.need(not extra, "N9", f"product/{extra[0] if extra else ''} is another instruction file a builder reads. "
                                            f"Every rule lives in product/AGENTS.md (CLAUDE.md only points to it): move a "
                                            f"rule of your own there, outside Build's section, and move this file out.")
    # The idea folder's instruction files, read by every chat opened there, the checker's too (fix list A5): checked
    # from Setup on, when building and grading start.
    if folder is not None and (active("setup") or active("make") or active("check")):
        idea_extra = idea_instructions(folder)
        above = bool(idea_extra) and pathlib.Path(idea_extra[0]).is_absolute()
        c.need(not idea_extra, "N9", (f"{idea_extra[0] if idea_extra else ''}, in a folder above the idea folder, is a rule "
                                      f"file Claude Code reads in every chat here, the checker's too. Move it out of "
                                      f"that folder, or move the idea folder somewhere else (each tool's own user "
                                      f"settings aren't checked)." if above else
                                      f"{idea_extra[0] if idea_extra else ''}, in the idea folder, is another instruction "
                                      f"file every chat here reads, the checker's too. A rule of your own goes in the "
                                      f"idea folder's AGENTS.md (its CLAUDE.md, if any, holds only @AGENTS.md): move "
                                      f"this file's rules there, and the file out of the idea folder."))
        computed["repo"] = {"gitignore_from": (facts or {}).get("gitignore_from", ""),
                            "outside_git": bool(facts and facts["git"] and not facts["idea_in_git"]),
                            "own_repo": bool(facts and facts.get("own_repo"))}
    elif done("setup") or active("make"):
        c.refuse("P2", "Setup is done or Make has started, but repo isn't filled in.")

    # ---- run setup (contract 0.3, section 7) ----
    for i, action in enumerate(su["actions"]):
        where = f"setup.actions[{i}]"
        ok = text(action["why"]) and len(sentences(action["why"])) == 1 and len(words(action["why"])) < 25
        c.need(ok, "U1", f"{where}.why must be one line on why: one sentence, under 25 words.")
    if done("setup"):
        c.need(su["tool"] != "" and su["actions"] != [], "U2", "Setup is done without the builder tool or its actions.")
    want_actions = kit_actions(tree_name, tree_addons, su["tool"])
    computed["actions"] = [{"id": a, "label": ACTIONS[a]} for a in want_actions]
    port = su["port"]
    if port is not None:
        base = KITS.get(tree_name, {}).get("port")
        c.need(base is not None and is_int(port) and base <= port <= base + PORT_SPAN, "R8",
               f"setup.port is {json.dumps(port)}: "
               + (f"the {tree_name} kit runs on {base}, or one of the next {PORT_SPAN} when another app holds it "
                  f"(--address names the next free one)." if base is not None else "the Extension kit runs on no port."))
    if active("setup"):
        tool_stop = su["tool"] == "" and su["actions"] == [] and steps["setup"] == "running" and waiting
        c.need(su["tool"] != "Cowork" and (su["tool"] != "" or tool_stop), "R7",
               f'setup.tool is "{su["tool"]}". Run setup needs a builder on the laptop: the Code tab, Claude Code in a '
               f"terminal, Cursor or Codex. Only the tool question itself may be saved before the tool is known.")
        ids = [a["id"] for a in su["actions"]]
        orders = [want_actions] + ([kit_actions(tree_name, tree_addons, su["tool"], name_first=True)]
                                   if d["kit_version"] in NAME_FIRST_KITS else [])
        in_order = any(ids == [x for x in order if x in ids] for order in orders)
        c.need(len(set(ids)) == len(ids) and all(x in want_actions for x in ids) and in_order, "R3",
               f"setup.actions are {', '.join(ids) or 'none'}, but this kit's actions are {', '.join(want_actions)}, in that "
               f"order. Do only these.")
        if done("setup"):
            missing = [x for x in want_actions if x not in ids]
            c.need(not missing, "R3", f"Setup is done without {', '.join(missing)}.")
            if su["tool"] == "the Code tab" and any(at for _, _, at in kit_runs(tree_name, tree_addons, port)):
                problem = launch_problem(folder, tree_name, tree_addons, port)
                c.need(not problem, "R4", f"Setup is done in the Code tab, but {problem}. --eyes-start writes it.")
            if live:
                c.need((folder / "product" / "server.js").is_file(), "R6",
                       "The live AI key add-on needs product/server.js, the tiny local server (--eyes-start writes it).")
                c.need((folder / "product" / ".env").is_file(), "R6",
                       "There is no file product/.env for the key. Make it with the empty lines --kit prints, open it for "
                       "the student, and let them paste the key in (Build never reads it).")
                c.need(env_ignored(folder), "R6", "git doesn't ignore product/.env, or tracks it. The key file never goes in a save.")
                others = sorted(p.name for p in (folder / "product").glob(".env*") if p.name not in (".env", ENV_EXAMPLE))
                c.need(not others, "R6", f'product/{others[0] if others else ""} isn\'t the key file: the server reads only '
                                         f"product/.env. Text editors can add .txt: rename it to .env (Build never reads it).")
    if "Counting before Launch" in tree_addons:
        if done("setup") or text(su["form_link"]):
            c.need(form_link(su["form_link"]), "R5", f'setup.form_link is "{su["form_link"]}": the counting add-on needs the '
                                                     f"form's https link on tally.so, forms.gle or docs.google.com/forms.")
    else:
        c.need(not text(su["form_link"]), "R5", "setup.form_link is filled, but the counting add-on doesn't apply: counting "
                                                "starts in Launch.")

    # ---- Claude's eyes (contract 0.3.1, section 5) ----
    eyes = su["eyes"]
    standard, fallback = eyes_for(tree_name, su["tool"])
    computed["eyes"] = {"standard": standard, "fallback": fallback, "state": eyes["state"],
                        "standard_words": EYES_WORDS.get(standard, standard), "fallback_words": EYES_WORDS.get(fallback, fallback),
                        "used_words": EYES_WORDS.get(eyes["used"], eyes["used"]), "seen_at": seen_at(tree_name, port)}
    # What the page script itself last found at the app's address (--address), shown while Setup runs (fix list C1).
    held = read_json(folder / ADDRESS_NOTE) if folder is not None and app_port(tree_name, port) is not None else None
    if isinstance(held, dict) and held.get("port") == app_port(tree_name, port) and held.get("seen") in ("yours", "another app", "nothing", "building"):
        computed["eyes"]["address"] = {"seen": held["seen"], "next_free": held.get("next_free") if is_int(held.get("next_free")) else None}
    # An eyes check done again (--eyes-recheck) pauses Make where it is: no step or round is recorded until the eyes are
    # recorded again (rule Y4), and Y1 lets the open recheck stand (fix list B1).
    recheck_open = steps["setup"] == "running" and su["rechecks"] > 0 and not eyes["state"]
    computed["recheck_open"] = recheck_open
    # Read from the saved state too (fix list r8 A5): the save that closes the recheck is still inside the pause, so it
    # can't carry a Make or Check record either.
    was_su = ((previous or {}).get("data") or {}).get("setup") or {} if same_build else {}
    was_open = (previous["steps"].get("setup") == "running" and is_int(was_su.get("rechecks")) and was_su["rechecks"] > 0
                and not (was_su.get("eyes") or {}).get("state")) if same_build else False
    if (recheck_open or was_open) and same_build:
        # Nothing new is recorded in Make or Check while the eyes are checked again (fix list r7 A7): no step, fix,
        # stop, restart, round, decision or later entry, evidence or not.
        red_now, old_data = redacted_data(d), previous["data"]
        moved = [part for part in ("make", "check", "later") if red_now[part] != old_data.get(part)]
        moved += [f"steps.{k}" for k in ("make", "check") if steps[k] != previous["steps"].get(k)]
        c.need(not moved, "Y4", f"{', '.join(moved)} changed while the eyes check is being done again: Make and Check "
                                f"pause where they are. Finish the eyes check (setup.eyes, Setup done) first.")
    if done("setup") or (active("make") and not recheck_open):
        c.need(eyes["state"] in ("passed", "failed"), "Y1", "The eyes check isn't recorded: Setup ends with it, and Make "
                                                            "starts only after it (passed, or failed both ways).")
    if eyes["state"] == "passed":
        c.need(eyes["used"] in (standard, fallback) and eyes["used"] != STUDENT_REPORT, "Y2",
               f'setup.eyes.used is "{eyes["used"]}", but for {su["tool"] or "this builder"} and the {tree_name} kit the eyes '
               f"are {standard} (standard) or {fallback} (fallback).")
        if eyes["used"] == fallback:
            c.need(text(eyes["standard_failed"]), "Y2", f"The eyes check passed with the fallback, {fallback}: write what "
                                                        f"went wrong with {standard} in setup.eyes.standard_failed.")
    elif eyes["state"] == "failed":
        c.need(eyes["used"] == STUDENT_REPORT and text(eyes["standard_failed"])
               and (fallback == STUDENT_REPORT or text(eyes["fallback_failed"])), "Y2",
               f"The eyes check failed: write what went wrong with {standard}"
               + (f" and with {fallback}" if fallback != STUDENT_REPORT else "")
               + ", and set setup.eyes.used to a student report.")
    else:
        c.need(eyes["used"] == "" and not text(eyes["heading"]), "Y2",
               "setup.eyes holds a heading or the eyes used, but no state: record passed or failed with them.")
    asking = eyes["state"] == "failed" and not text(eyes["heading"]) and steps["setup"] == "running" and waiting
    recorded = bool(eyes["state"]) and not asking  # a failed check may be saved before the student types the heading
    if recorded:
        problem = eyes_note_problem(folder, tree_name, eyes["heading"], port)
        c.need(not problem, "Y3", problem)
        # The address note guards the eyes record only, in the save that records it (fix list B2): after that, --address
        # finding nothing (the app stopped) or another app never blocks a save; --check-start asks the address itself,
        # and Make and Check done need the marker in product/'s pages.
        old_eyes = ((previous or {}).get("data") or {}).get("setup", {}).get("eyes") if same_build else None
        if old_eyes != eyes:
            problem = address_problem(folder, d, tree_name)
            c.need(not problem, "Y7", problem)
    phone = su["phone"]
    if phone["state"] or text(phone["words"]):
        c.need(tree_name == "Phone app", "Y6", "A phone check is recorded, but this isn't the Phone app kit.")
        c.need(done("check") and ck["next"] in ("", "none"), "Y6",
               "The phone check comes after Check is done with nothing left to fix.")
        c.need(phone["state"] == "seen by the student" and text(phone["words"]), "Y6",
               "The phone check needs the student's own words for what the phone shows (setup.phone.words).")

    # ---- evidence ----
    failed_results = {f"check.rounds[{i}].results[{j}].evidence" for i, rnd in enumerate(ck["rounds"])
                      for j, r in enumerate(rnd["results"]) if r["result"] == "fail"}
    shot_owner = {}
    eyes_state = su["eyes"]["state"]
    old_mk = (previous["data"].get("make") or {}) if same_build else None
    old_round_count = len(previous["rounds"]) if same_build else 0
    shows_of = {x["id"]: x["shows"] for x in b["criteria"] if text(x["shows"])}

    def was(entry_kind, index):
        """The same Make entry on the page before, or {}."""
        if old_mk is None:
            return {}
        entries = old_mk.get(entry_kind) or []
        return entries[index] if index < len(entries) and isinstance(entries[index], dict) else {}

    def new_evidence(where):
        """Evidence recorded in this save: checked against the eyes as they are now (rule Y4). Evidence the page
        before already held was checked when it was recorded, and K10 keeps a done entry as it was."""
        if where.startswith("check."):
            return int(re.search(r"\[(\d+)\]", where).group(1)) >= old_round_count
        kind = "steps" if where.startswith("make.steps") else "fixes"
        index = int(re.search(r"\[(\d+)\]", where).group(1))
        now = (mk[kind][index] or {}).get("evidence")
        return old_mk is None or redacted_make({"steps": [], "fixes": [{"evidence": now}]})["fixes"][0]["evidence"] \
            != was(kind, index).get("evidence")

    def holds_words(ev, words_):
        said = ev.get("saw", "") if ev.get("kind") == "browser" else ev.get("words", "") if ev.get("kind") == "student saw" else ""
        return ev.get("kind") in ("browser", "student saw") and heading_key(redact(words_)) in heading_key(redact(said))
    reports, report_about = [], {}
    for where, ev in all_evidence(d):
        if not isinstance(ev, dict):
            continue
        fresh = new_evidence(where)
        if where.startswith("make."):
            index = int(re.search(r"\[(\d+)\]", where).group(1))
            entry = (mk["steps"] if where.startswith("make.steps") else mk["fixes"])[index]
            output_ok = where.startswith("make.fixes") and entry["kind"] in ("secret", "package")
            if fresh and eyes_state == "passed":
                fits = ev["kind"] in ("browser", "screenshot") or (output_ok and ev["kind"] == "output")
                c.need(fits, "Y4", f'{where} is "{ev["kind"]}", but the eyes check passed: evidence is Claude\'s own look '
                                   f"(browser or screenshot).")
            elif fresh and eyes_state == "failed":
                fits = ev["kind"] == "student saw" or (output_ok and ev["kind"] == "output")
                c.need(fits, "Y4", f'{where} is "{ev["kind"]}", but the eyes check failed both ways, so the student reports '
                                   f"what the screen shows (student saw).")
            elif fresh:
                c.refuse("Y4", f"{where} is new, but the eyes check is being done again: finish it (setup.eyes) before "
                               f"recording what the next step shows.")
            if fresh and where.startswith("make.steps") and entry["n"] == 1:
                shown = ev.get("saw", "") if ev["kind"] == "browser" else ev.get("words", "") if ev["kind"] == "student saw" else ""
                c.need(holds_hello(folder, shown), "Y4", f"{where} doesn't hold the hello screen's heading. Step 1's "
                                                         f"evidence is the heading read word for word, as the eyes check read it.")
            if fresh and where.startswith("make.steps") and entry["check_result"] == "passed":
                planned = next((x for x in bs["list"] if x["n"] == entry["n"]), None)
                for cid in (planned or {}).get("criteria", []):
                    words_ = shows_of.get(cid, "")
                    if words_ and heading_key(words_) in heading_key(planned["check"]):
                        c.need(holds_words(ev, words_), "E5", f'{where} passes a check that names the screen words '
                                                              f'"{start_of(words_)}", but its evidence doesn\'t hold them, '
                                                              f"word for word, in what was seen.")
        if ev["kind"] == "student saw":
            group = where.split(".results")[0] if where.startswith("check.") else "make"
            reports.append((where, ev["words"], group))
            if where.startswith("check."):
                i_, j_ = (int(x) for x in re.findall(r"\[(\d+)\]", where)[:2])
                report_about[where] = ("check", {ck["rounds"][i_]["results"][j_]["criterion"]}, ck["rounds"][i_]["n"])
            if where.startswith("make."):
                entry = (mk["steps"] if where.startswith("make.steps") else mk["fixes"])[int(re.search(r"\[(\d+)\]", where).group(1))]
                planned = next((x for x in bs["list"] if x["n"] == entry.get("n")), {}) if where.startswith("make.steps") else {}
                report_about[where] = (("step", set(planned.get("criteria", []))) if where.startswith("make.steps") else
                                       ("fix", {criterion_of(entry["gap"])} if entry.get("kind") == "criterion" else set()))
        fields = evidence_fields(ev, where)
        for field, value in fields:
            c.need(text(value), "E1", f"{field} is empty.")
        if where not in failed_results:  # a failed result is never passed on the builder's word
            main = ev.get(EVIDENCE_MAIN[ev["kind"]], "") if EVIDENCE_MAIN[ev["kind"]] else ""
            c.need(not (EVIDENCE_MAIN[ev["kind"]] and claim_only(main)), "E2",
                   f"{where} is only the builder's word. Say what was seen.")
            if ev["kind"] in ("output", "browser"):  # the student's own words are recorded as said
                unquoted = [unquoted_words(v) for _, v in fields]
                claim = next((BUILDER.search(v) for v in unquoted if BUILDER.search(v)), None)
                c.need(claim is None, "E3", f'{where} says "{claim.group(0) if claim else ""}" in its own words. A builder or '
                                            f"an AI saying so never counts; quote what the page shows.")
        if ev["kind"] == "screenshot":
            path = ev["path"]
            problem = screenshot_problem(folder, path)
            c.need(not problem, "E4", f'{where}.path "{path}": {problem}.')
            owner = re.sub(r"\.results\[\d+\]\.evidence$|\.evidence$", "", where)
            if text(path) and not problem:
                key = image_key(folder, path)
                c.need(shot_owner.setdefault(key, owner) == owner, "E4",
                       f'{where}.path "{path}" is the same image as one that backs {shot_owner[key]}. Each step, fix or '
                       f"check round takes its own screenshot.")
    for i, rnd in enumerate(ck["rounds"]):
        if i < old_round_count:
            continue  # recorded rounds never change (rule V8); each was checked when it was recorded
        for j, r in enumerate(rnd["results"]):
            words_ = shows_of.get(r["criterion"], "")
            if r["result"] == "pass" and words_ and isinstance(r["evidence"], dict):
                c.need(holds_words(r["evidence"], words_), "E5",
                       f'check.rounds[{i}].results[{j}] passes {r["criterion"]}, whose screen words are "{start_of(words_)}", '
                       f"but its evidence doesn't hold them, word for word, in what was seen.")
    if text(su["phone"]["words"]):
        reports.append(("setup.phone.words", su["phone"]["words"], "phone"))
    seen_reports = {}
    check_texts = {}
    screen_steps = {}  # round -> the criteria each of its check steps covers, from the checker's file
    for rnd in ck["rounds"]:
        held = read_json(folder / "build-work" / f"check-{rnd['n']}-checker.json") if folder is not None else None
        for st in (held or {}).get("steps", []) if isinstance(held, dict) else []:
            if isinstance(st, dict) and isinstance(st.get("criteria"), list):
                screen_steps.setdefault(rnd["n"], []).append({c for c in st["criteria"] if isinstance(c, str)})
    for i, rnd in enumerate(ck["rounds"]):
        steps_file = folder / "build-work" / f"check-steps-{rnd['n']}.md"
        try:
            check_texts[f"check.rounds[{i}]"] = steps_file.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            check_texts[f"check.rounds[{i}]"] = ""
    for where, value, group in reports:
        body = heading_key(value)
        # A short screen line is the screen's words (fix list r12 A1): a report that is exactly the screen words of a test
        # it reports on (its check round's test; in Make, a criterion the step or fix serves) passes whatever its length.
        # Everything else Y5 refuses still applies to it.
        own_lines = [shows_of[cid] for cid in sorted(report_about.get(where, ("", set()))[1]) if cid in shows_of]
        screen_line = any(heading_key(redact(value)) == heading_key(redact(line)) != "" for line in own_lines)
        c.need((len(words(value)) >= 4 or screen_line) and not report_claim_only(value), "Y5",
               f"{where} is \"{start_of(value)}\": a student's report is what the screen shows, typed exactly, 4 words or more "
               f"(or exactly the test's screen words), never a bare yes, no or \"I see it\".")
        def same_screen(one, two):
            """A fix may show the same words as the step it fixes, or as an earlier fix of the same gap (fix list r7
            C11): a regression shows its own step's screen again. Any other two Make reports are two screens."""
            a, b = report_about.get(one, ("", set())), report_about.get(two, ("", set()))
            if "fix" in (a[0], b[0]) and a[1] & b[1]:
                return True
            # One report per screen state (r7, the student-report round): one check step may cover several criteria,
            # as the checker's own file says, and its one answer is then the evidence of each.
            if a[0] == b[0] == "check" and a[2] == b[2]:
                covers = screen_steps.get(a[2], [])
                return any((a[1] | b[1]) <= step for step in covers)
            return False
        others = seen_reports.get(body, [])
        clash = next((o for o in others if (o[1] == group or "phone" in (group, o[1])) and not same_screen(o[0], where)), None)
        c.need(clash is None, "Y5",
               f"{where} is the same report as {clash[0] if clash else ''}. Ask the student to type what this screen shows.")
        seen_reports.setdefault(body, []).append((where, group))
        if where.startswith("make."):
            kind = "steps" if where.startswith("make.steps") else "fixes"
            entry = mk[kind][int(re.search(r"\[(\d+)\]", where).group(1))]
            asked = entry.get("check", "") if kind == "steps" else ""
        else:
            asked = check_texts.get(group, "")
        screen = set().union(*[ngrams(x) for x in shows_of.values()]) if shows_of else set()
        copied = (ngrams(value) & ngrams(asked)) - screen if asked else set()  # the screen words are what to type
        c.need(not copied, "Y5", f"{where} copies 6 or more words of the check it answers. Ask the student to type what "
                                 f"the screen shows, not the check.")
        c.need(WEB_ADDRESS.search(plain(value)) is None, "Y5",
               f"{where} holds a web address. Ask the student to type what the screen shows, not where it is.")

    # ---- make ----
    if steps["make"] != "not_run":
        c.need(text(locked["locked_on"]), "K1", "Make has started without a locked success mark.")
    plan_by_n = {x["n"]: x for x in plan}
    commits = [rp["first_commit"]]
    stopped_two = []
    for i, x in enumerate(mk["steps"]):
        where = f"make.steps[{i}]"
        if not c.need(x["n"] == i + 1, "K3", f"{where}.n is {x['n']}: Make goes one step at a time, from 1."):
            break
        planned = plan_by_n.get(x["n"])
        c.need(planned is not None, "K2", f"{where} is step {x['n']}, which isn't in the build steps.")
        if planned is not None:
            c.need(x["check"] == planned["check"], "K2",
                   f"{where}.check is not build step {x['n']}'s check word for word. Never edit, weaken or skip a check.")
        c.need(text(x["done_means"]), "K2", f"{where}: say what done means for the step before coding.")
        if i < len(mk["steps"]) - 1:
            c.need(x["state"] in ("done", "cut"), "K3", f"{where} is {x['state']}, but a later step has started.")
        if x["state"] == "done":
            c.need(x["check_result"] == "passed" and x["evidence"] is not None and COMMIT.fullmatch(x["commit"]) is not None,
                   "K4", f"{where} is done without its check passed, its evidence and a commit id.")
        check_fixes(c, x, where, commits[-1])
        if x["state"] == "stopped" and x["failed_fixes"] == session_limit(x):
            stopped_two.append(where)
        if x["state"] == "done" and COMMIT.fullmatch(x["commit"]):
            commits.append(x["commit"])
        if x["state"] == "cut":
            ok = any(e["from"] == "make" and e["kind"] == "cut" and e["decided_by"] == "student" and e["step"] == x["n"]
                     for e in d["later"])
            c.need(ok, "K6", f"{where} is cut without a later entry from Make, kind cut, decided by the student, for step {x['n']}.")
    c.need(len([x for x in mk["steps"] if x["state"] == "running"]) <= 1, "K3", "More than one Make step is running.")
    rounds = {r["n"]: r for r in ck["rounds"]}
    for i, fix in enumerate(mk["fixes"]):
        where = f"make.fixes[{i}]"
        rnd = rounds.get(fix["round"])
        if fix["kind"] == "criterion":
            found = rnd is not None and any(r["criterion"] == criterion_of(fix["gap"]) and r["result"] == "fail"
                                            for r in rnd["results"])
        elif fix["kind"] == "secret":
            found = rnd is not None and fix["gap"] in rnd["secrets"]["found"]
        elif fix["kind"] == "input":
            found = rnd is not None and any(x["tried"] == fix["gap"] and not x["handled"] for x in rnd["bad_input"])
        elif fix["kind"] == "label":
            found = rnd is not None and fix["gap"] in rnd["sample_facts"]["unlabelled"]
        else:
            found = rnd is not None and fix["gap"] in rnd["packages"]["missing"] + rnd["packages"]["not_allowed"]
        c.need(found, "K8", f'{where} fixes the {fix["kind"]} "{fix["gap"]}" from check round {fix["round"]}, but that round didn\'t find it.')
        if fix["state"] == "done":
            c.need(fix["check_result"] == "passed" and fix["evidence"] is not None and COMMIT.fullmatch(fix["commit"]) is not None,
                   "K4", f"{where} is done without its check passed, its evidence and a commit id.")
            if fix["kind"] == "input":
                c.need(text(fix["student_answer"]), "K4", f"{where} fixes bad input, but the student's answer to what the page "
                                                          f"should say isn't saved (student_answer). Ask, save it, then build it.")
        check_fixes(c, fix, where, commits[-1])
        if fix["state"] == "stopped" and fix["failed_fixes"] == session_limit(fix):
            stopped_two.append(where)
        if fix["state"] == "done" and COMMIT.fullmatch(fix["commit"]):
            commits.append(fix["commit"])
    if done("make"):
        states = {x["n"]: x["state"] for x in mk["steps"]}
        for x in plan:
            c.need(states.get(x["n"]) in ("done", "cut"), "K7", f"Make is done, but build step {x['n']} is not done or cut.")
        c.need(all(f["state"] == "done" for f in mk["fixes"]), "K7", "Make is done with a fix that is not done.")
    for where in stopped_two:
        c.need(mk["restart_needed"] and waiting, "K9",
               f"{where} stopped after two failed fixes: set make.restart_needed and a waiting line telling the student to open a new chat.")
    if mk["restart_needed"]:
        c.need(steps["make"] == "running" and stopped_two != [] and waiting, "K9",
               "make.restart_needed is true, but Make isn't running with a step stopped after two failed fixes and a waiting line.")
    old_mk = (previous["data"].get("make") or {}) if same_build else {}
    # The redo path puts Make back to the starting file, with Make as the page showed it in a kept file (rule N5).
    redo_reset = same_build and mk == STARTING["make"] and any(e[4] == old_mk for e in kept_entries)
    if same_build and (mode == "--redo" or redo_reset):
        c.need(not old_mk.get("restart_needed"), "K10", f"A redo cleared Make's stop after two failed fixes. Open a new chat "
                                                        f"and {type_words('/build-make', su['tool'])} first: a redo never clears that stop.")
    elif same_build:
        for part in ("steps", "fixes"):
            old_list = old_mk.get(part) or []
            if not c.need(len(mk[part]) >= len(old_list), "K10", f"make.{part} has fewer entries than on the page before. "
                                                                 f"Make's record only grows."):
                continue
            for i, was in enumerate(old_list):
                now = mk[part][i]
                where = f"make.{part}[{i}]"
                c.need(now["failed_fixes"] >= was.get("failed_fixes", 0) and now["restarts"] >= was.get("restarts", 0), "K10",
                       f"{where}: a failed-fix or restart count went down. The counters only go up.")
                c.need(was.get("state") != "done" or now["state"] == "done", "K10", f"{where} was done and isn't now.")
                if was.get("state") == "done":
                    shown_now = redacted_make({"steps": [now], "fixes": []})["steps"][0]
                    changed = [k for k in ("check", "evidence", "check_result", "commit") if k in shown_now
                               and shown_now[k] != was.get(k)]
                    changed += ["same_change_as"] if (shown_now.get("same_change_as") or 0) != (was.get("same_change_as") or 0) else []
                    c.need(not changed, "K10", f"{where} was done, and its {', '.join(changed)} changed. A done step or fix "
                                               f"stays as it was recorded.")
                if was.get("state") == "stopped" and now["state"] != "stopped":
                    c.need(now["restarts"] == was.get("restarts", 0) + 1, "K10",
                           f"{where} left its stop without the restart counted (restarts up by one, in a new chat).")
        if old_mk.get("restart_needed") and not mk["restart_needed"]:
            c.need(any(x["restarts"] > (old_mk[part][i].get("restarts", 0) if i < len(old_mk.get(part) or []) else 0)
                       for part in ("steps", "fixes") for i, x in enumerate(mk[part])), "K10",
                   "make.restart_needed was cleared without a restart counted.")
    # A step's or fix's commit builds something (rule K11): checked once, in the save that makes it done, against the
    # page before it (with the receipt chain, a Build past its start always has one).
    if facts is not None and facts.get("own_repo") and same_build:
        for part in ("steps", "fixes"):
            old_list = old_mk.get(part) or []
            for i, x in enumerate(mk[part]):
                was_done = i < len(old_list) and old_list[i].get("state") == "done"
                if x["state"] != "done" or was_done or not COMMIT.fullmatch(x["commit"]):
                    continue
                # Each change has its own save (rule K12, fix list r11 A2): a commit another step or fix holds is borrowed,
                # unless this step or fix says the same change already did it (same_change_as), with its own look as
                # evidence: a fix names an earlier fix of its round (r11 A2), a step an earlier build step (r12 A2: a step
                # whose check already passes, such as phone width built into the first screen, has nothing new to commit).
                same_as = x.get("same_change_as") or 0
                mine = full_commit(folder, x["commit"])
                if same_as:
                    if part == "fixes":
                        named = mk["fixes"][same_as - 1] if 1 <= same_as <= i else None
                        ok = named is not None and named["round"] == x["round"]
                        whose, kind_words = "fix", "an earlier fix of the same check round"
                    else:
                        named = next((y for y in mk["steps"][:i] if y["n"] == same_as), None) if same_as < x["n"] else None
                        ok = named is not None
                        whose, kind_words = "step", "an earlier build step"
                    ok = (ok and named["state"] == "done" and not named.get("same_change_as")
                          and COMMIT.fullmatch(named["commit"]) is not None and full_commit(folder, named["commit"]) == mine)
                    c.need(ok, "K12", f"make.{part}[{i}].same_change_as is {same_as}: it names {kind_words}, done with a "
                                      f"commit of its own, and this {whose} holds that same commit "
                                      f"({named['commit'] if named else 'none'}). Give this {whose} its own look as evidence, "
                                      f"and make no new commit for it.")
                    continue
                holders = [f"{'step' if other == 'steps' else 'fix'} {y.get('n', k + 1) if other == 'steps' else k + 1}"
                           for other in ("steps", "fixes") for k, y in enumerate(mk[other])
                           if (other, k) != (part, i) and y["state"] == "done" and COMMIT.fullmatch(y["commit"])
                           and full_commit(folder, y["commit"]) == mine]
                if not c.need(not holders, "K12",
                              f"make.{part}[{i}]'s commit {x['commit']} is the commit of {holders[0] if holders else ''}: each "
                              f"change has its own save. If that one change already did this {'step' if part == 'steps' else 'fix'} "
                              f"too, say so in it (same_change_as, the number of that earlier "
                              f"{'step' if part == 'steps' else 'fix of this round'}) with your own look at it as evidence; "
                              f"otherwise build this change, check it and commit it."):
                    continue
                problem = commit_problem(folder, x["commit"])
                c.need(not problem, "K11", f"make.{part}[{i}]'s commit {x['commit']} {problem}. Build the step's change in "
                                           f"product/, check it, then commit it.")

    # ---- check ----
    if same_build:
        before, now = previous["rounds"], redacted_rounds(ck["rounds"])
        added = 1 if mode == "--record" else 0
        if now[:len(before)] != before:
            redo_ok = now == [] and any(e[3] == before for e in kept_entries)
            c.need(redo_ok, "V8", "The check rounds differ from the ones on the page this build would replace: a recorded "
                                  "round is never changed or removed.")
        elif len(now) > len(before) + added:
            c.refuse("V8", f"build.json holds {plural(len(now) - len(before), 'check round', 'check rounds')} the page before "
                           f"it didn't have. Rounds are added only by --record, from the round the checker wrote.")
    for i, rnd in enumerate(ck["rounds"]):
        if mode == "--record" and i == len(ck["rounds"]) - 1:
            continue  # --record writes this round's receipt once the build passes
        receipt = read_json(folder / "build-work" / f"check-{rnd['n']}-receipt.json")
        c.need(isinstance(receipt, dict) and receipt.get("digest") == round_digest(rnd), "V8",
               f"check.rounds[{i}] has no receipt from --record (build-work/check-{rnd['n']}-receipt.json), or it doesn't match. "
               f"Rounds are added only by --record.")
    for i, rnd in enumerate(ck["rounds"]):
        where = f"check.rounds[{i}]"
        got = [r["criterion"] for r in rnd["results"]]
        c.need(sorted(got) == sorted(crit_ids) and len(set(got)) == len(got), "V1",
               f"{where} covers {', '.join(got) or 'no criterion'}; it must cover every criterion in the brief once: {', '.join(crit_ids)}.")
        if i >= old_round_count:  # a new round holds a try, as data, at every value of every typed limit (fix list r11 A1)
            for r in rnd["results"]:
                crit = next((x for x in b["criteria"] if x["id"] == r["criterion"]), None)
                problem = tries_problem(r, crit)
                c.need(not problem, "V1", f"{where}'s result for {test_name(r['criterion'])} has {problem}. Only the tries "
                                          f"count, never a number mentioned in what was done or seen.")
        by_hand = rnd["how"] == "browser (student report)"
        if "eyes" in rnd:  # the checker's own eyes, never the builder's (fix list r7 C5)
            c.need((rnd["eyes"] == STUDENT_REPORT) == by_hand, "V2",
                   f'{where}.eyes is "{rnd["eyes"]}", which doesn\'t fit a round run as {rnd["how"]}: the eyes the checker '
                   f"itself used, or a student report for a student-reported round.")
        else:  # a round an earlier 0.3 kit recorded has none; a new one names them
            c.need(i < old_round_count, "V2", f"{where} doesn't name the eyes the checker used (eyes): the checker's own, "
                                              f"or a student report for a student-reported round.")
        for j, r in enumerate(rnd["results"]):
            kind = r["evidence"].get("kind") if isinstance(r["evidence"], dict) else None
            fits = (kind == "student saw") if by_hand else (kind in ("browser", "screenshot"))
            c.need(fits, "V2", f'{where}.results[{j}].evidence is "{kind}", which doesn\'t fit a round run as {rnd["how"]}.')
        if i >= old_round_count and eyes_state == "passed":  # a round is checked against the eyes when it is recorded
            c.need(not by_hand, "Y4", f"{where} is a student report, but the eyes check passed: the checker looks itself.")
        elif i >= old_round_count and eyes_state == "failed":
            c.need(by_hand, "Y4", f"{where} says Claude looked, but the eyes check failed both ways: the student reports.")
        elif i >= old_round_count:
            c.refuse("Y4", f"{where} is new, but the eyes check is being done again: finish it before a check round.")
        filled = [x for x in rnd["bad_input"] if text(x["seen"]) and (text(x["tried"]) or x["kind"] == "none")]
        kinds = {x["kind"] for x in filled}
        c.need(rnd["code_unchanged"], "V3", f"{where}: the code changed during the check, so the round doesn't count. "
                                            f"Run the check again: it keeps the same number.")
        c.need(kinds == {"empty", "bad"} or (kinds == {"none"} and len(rnd["bad_input"]) == 1), "V3",
               f"{where}: try both empty input and bad input on the core flow, or, when the flow takes no input, one entry of "
               f"kind none saying so.")
        c.need(rnd["secrets"]["checked"] and rnd["packages"]["checked"] and rnd["sample_facts"]["checked"], "V4",
               f"{where}: look for secrets in tracked files and in the history, check every new package exists, and look "
               f"for sample facts (a law, money, health, a date or a deadline) shown without a sample label right next to them.")
    if ck["rounds"]:
        last = ck["rounds"][-1]
        failed = [r["criterion"] for r in last["results"] if r["result"] == "fail"]
        brief_gaps = no_box_tests(last)  # a typed limit with no box (fix list r12 A7): the student's call, like a gap
        accepted = [x["tried"] for x in last["bad_input"] if not x["handled"]]
        unlabelled = list(last["sample_facts"]["unlabelled"])
        blocking = last["secrets"]["found"] + last["packages"]["missing"] + last["packages"]["not_allowed"]
        nxt = ck["next"]
        if done("check"):
            if (failed or brief_gaps or accepted or unlabelled) and not blocking:
                c.need(text(ck["decision"]) and nxt in ("fix", "none"), "V6",
                       "The last check round has a failed criterion, a limit with no box to type into, bad input the app "
                       "accepted or a sample fact without its label: record the student's words in check.decision and their "
                       "choice in check.next (fix or none) before Check is done.")
            c.need(not blocking, "V7", "The last check round found a secret, a missing package or a library not allowed in Session 2. "
                                       "Check stays running while /build-make fixes it, until a new round finds none.")
        if not (failed or brief_gaps or accepted or blocking or unlabelled):
            c.need(not text(ck["decision"]) and nxt == "", "V6",
                   "The last check round found nothing to fix: clear check.decision and check.next.")
        if blocking:
            c.need(nxt in ("", "fix"), "V6", "A secret or a package always goes back to /build-make: check.next is fix.")
        if nxt == "recheck":
            fixed = [f for f in mk["fixes"] if f["round"] == last["n"]]
            c.need(bool(failed) and steps["check"] == "running" and not fixed and text(ck["decision"])
                   and last["how"] == "browser (student report)", "V6",
                   "check.next is recheck: that is for a failed criterion in a student-reported round whose report was "
                   "unclear, run again with no fix, while Check is running, with the student's words in check.decision.")
        computed["check"] = {"round": last["n"],
                             "passed": [r["criterion"] for r in last["results"] if r["result"] == "pass"],
                             "failed": failed, "accepted": accepted, "brief": brief_gaps,
                             "seen": {r["criterion"]: redact((r["evidence"] or {}).get("saw") or (r["evidence"] or {}).get("words")
                                                             or (r["evidence"] or {}).get("printed") or "")
                                      for r in last["results"] if r["result"] == "fail" and isinstance(r["evidence"], dict)},
                             "no_box": [(r["criterion"], t["limit"], redact(t["saw"])) for r in last["results"]
                                        for t in r.get("tries") or [] if t.get("no_box") is True], "secrets": last["secrets"]["found"],
                             "packages": last["packages"]["missing"], "not_allowed": last["packages"]["not_allowed"],
                             "unlabelled": unlabelled}
    else:
        computed["check"] = None
        c.need(ck["next"] == "" and not text(ck["decision"]), "V6", "check.decision and check.next are filled, but no round is recorded.")
    # A round --check-start began and --record hasn't recorded yet (fix list r9 C1, C3): no new round can start, and
    # the card title is the running check's, never the last round's.
    computed["round_running"] = bool(folder is not None and steps["check"] == "running" and
                                     (folder / "build-work" / f"check-{len(ck['rounds']) + 1}-start.json").is_file())
    if done("check"):
        c.need(ck["rounds"] != [], "V6", "Check is done with no check round.")
    c.need(ck["checker"] == "" or steps["check"] == "running", "V6",
           "check.checker is set, but Check isn't running: it marks the checker chat only while the check waits for it.")
    if done("make") or done("check"):
        libs = forbidden_libraries(folder, facts) + scan["ai_calls"]
        c.need(not libs, "V7", f'product/ uses {libs[0] if libs else ""}, not allowed in Session 2'
                               + (" outside product/server.js" if live else "") + ". It goes back to /build-make, then /build-check again.")
        c.need(not scan["keys"], "V9", f"product/ holds {scan['keys'][0] if scan['keys'] else ''}. A key goes only in "
                                       f"product/.env, ignored by git. If it was saved, replace the key first, then clean up.")
        c.need(not scan["popups"], "V10", f"product/ shows a message as {scan['popups'][0].split('(')[-1].rstrip(')') if scan['popups'] else ''} "
                                          f"in {scan['popups'][0].split(' (')[0] if scan['popups'] else ''}. Show every "
                                          f"message as text on the page.")
    # The marker is read on every pass save too (fix list r9 A6), not only at Make or Check done: a step whose page lost
    # the marker never passes, so --address never calls the student's own app another one.
    old_passes = passes_of(((previous or {}).get("data") or {}).get("make")) if same_build else set()
    new_pass = any(isinstance(x, dict) and x.get("check_result") == "passed" and pass_key(part, i, x) not in old_passes
                   for part in ("steps", "fixes") for i, x in enumerate(mk[part]))
    if done("make") or done("check") or (active("make") and new_pass):
        unmarked = marker_problems(folder, tree_name, scan["pages"])
        c.need(not unmarked, "Y7", f"{unmarked[0] if unmarked else ''} doesn't carry the product marker, read in {MARKER_SAVES}. Keep the line "
                                   f'<meta name="{MARKER_META}" content="{build_id(folder)}"> in the head of every page, so '
                                   f"another app on the same address is never looked at as this one.")

    # ---- later and log ----
    for i, e in enumerate(d["later"]):
        where = f"later[{i}]"
        c.need(text(e["item"]), "L1", f"{where}.item is empty.")
        if e["from"] == "make" and e["kind"] == "cut":
            c.need(e["decided_by"] == "student", "L1", f"{where} is a cut during Make: the student decides it.")
        if e["from"] == "mvbp":
            c.need(e["kind"] == "cut", "L1", f"{where} comes from MVBP, so it is a cut.")
    c.need(d["log"] != [], "L2", "The log is empty. /build writes the first entry.")
    for i, e in enumerate(d["log"]):
        c.need(text(e["student_decision"]), "L2", f"log[{i}].student_decision is empty.")

    # ---- referrals ----
    referral = ""
    if picked is not None:
        referral = computed["option_referral"].get(picked["id"], "")
    if referral == "large data":
        for key in ("build_steps", "setup", "make", "check"):
            c.need(steps[key] == "not_run", "H1",
                   f"steps.{key} is {steps[key]}, but the pick needs large data or model training. Build stops at the design.")
    if referral == "hardware" and plan:
        changes = " ".join(x["change"] for x in plan)
        missing = [name for name, ways in HARDWARE_PARTS
                   if not any(find_phrase(changes, w) or find_phrase(changes, w + "s") for w in ways)]
        c.need(not missing, "H2", f"This is a physical product: the build steps must include a {', a '.join(missing)} "
                                  f"(a 3D model counts as the render, a labelled diagram or drawing as the schematic).")
    computed["referral"] = referral
    computed["no_interviews"] = start in ANSWER_STARTS or (disc is not None and not disc.interviews)
    # The page's top line (contract 0.5.0, C2.4): on the skip path the not-validated line, as on every card.
    computed["not_validated"] = NOT_VALIDATED if start == "skip" else ""
    computed["topline"] = (NOT_VALIDATED if start == "skip" else
                           "Built without interviews: nothing here is checked against real people yet."
                           if computed["no_interviews"] else "")
    distinct = [r for r in s["raw"] if r["status"] != "near-duplicate"]
    computed["raw_counts"] = {"options": len({folded(r["name"]).rstrip(".") for r in distinct}),
                              "forms": len({r["form"] for r in distinct})}
    computed["criteria_words"] = {x["id"]: f'When {x["when"]}, then {x["then"]}' for x in b["criteria"]}
    computed["limit_words"] = {x["id"]: limit_words(x) for x in b["criteria"] if x.get("limits")}
    computed["risk_words"] = RISK_WORDS
    computed.setdefault("redos", [])
    computed["locked_file"] = lock_data is not None and not lock_problems
    return computed


IMAGE_MAGIC = {".png": [b"\x89PNG\r\n\x1a\n"], ".jpg": [b"\xff\xd8\xff"], ".jpeg": [b"\xff\xd8\xff"], ".webp": []}


def screenshot_problem(folder, path):
    """Why a screenshot's path can't back evidence, or "" (rule E4): a real PNG, JPEG or WebP file, not empty,
    under build-work/shots/. What it shows can't be checked (Known limits)."""
    if not text(path):
        return "the path is empty"
    pure = pathlib.PurePosixPath(path.replace("\\", "/"))
    if os.path.isabs(path) or ".." in pure.parts or pure.parts[:2] != SHOTS or len(pure.parts) < 3:
        return "a screenshot lives under build-work/shots/"
    suffix = pure.suffix.lower()
    if suffix not in IMAGE_SUFFIXES:
        return "a screenshot ends .png, .jpg, .jpeg or .webp"
    full = folder / pure
    try:
        shots = (folder / SHOTS[0] / SHOTS[1]).resolve()
        if shots not in full.resolve().parents:
            return "it leads outside build-work/shots/ (a link): save the image itself there"
        if not full.is_file():
            return "there is no such file"
        with open(full, "rb") as handle:
            head = handle.read(16)
    except OSError:
        return "the file can't be read"
    if not head:
        return "the file is empty"
    if suffix == ".webp":
        ok = head[:4] == b"RIFF" and head[8:12] == b"WEBP"
    else:
        ok = any(head.startswith(magic) for magic in IMAGE_MAGIC[suffix])
    return "" if ok else f"the file isn't a real {suffix[1:].upper()} image"


def banned_name(name):
    """Whether a package name is in one of the login, payment or AI-key families (rule V7)."""
    name = name.strip().lower()
    if not name:
        return False
    if any(name.startswith(scope) for scope in BANNED_SCOPES):
        return True
    if any(name == n or name.startswith(n + "/") for n in BANNED_NAMES):
        return True
    return any(name.startswith(n) for n in BANNED_STARTS)


def cdn_package(url):
    """The npm package a CDN URL serves (https://esm.sh/stripe@14 is stripe), or ""."""
    low = url.lower()
    for host in CDN_HOSTS:
        at = low.find(host)
        if at < 0:
            continue
        rest = url[at + len(host):].split("?")[0].split("#")[0]
        parts = [part for part in rest.split("/") if part]
        while parts and re.fullmatch(r"v\d+|stable|pin", parts[0]):
            parts = parts[1:]  # esm.sh build prefixes
        if not parts:
            return ""
        if parts[0].startswith("@"):
            return f"{parts[0]}/{parts[1].split('@')[0]}" if len(parts) > 1 else ""
        return parts[0].split("@")[0]
    return ""


IMPORT_SPEC = re.compile(r"""(?:\bfrom\s*|\brequire\s*\(\s*|\bimport\s*\(\s*|\bimport\s+)["'`]([^"'`]+)["'`]""")
SCRIPT_SRC = re.compile(r"""<script\b[^>]*\bsrc\s*=\s*["']?([^"'\s>]+)""", re.I)


def dependency_names(package):
    """Every package a package.json names: its keys, and npm: aliases ("pay": "npm:stripe@14" is stripe)."""
    out = []
    for key in DEPENDENCY_KEYS:
        deps = package.get(key) or {}
        if isinstance(deps, dict):
            for name, spec in deps.items():
                if isinstance(name, str):
                    out.append((name, key))
                if isinstance(spec, str) and spec.startswith("npm:"):
                    alias = spec[4:]
                    out.append((alias.rsplit("@", 1)[0] if alias.rfind("@") > 0 else alias, key))
    for key in ("bundleDependencies", "bundledDependencies"):
        deps = package.get(key) or []
        if isinstance(deps, list):
            out += [(n, key) for n in deps if isinstance(n, str)]
    return out


def forbidden_libraries(folder, facts):
    """Login, payment and AI-key libraries product/ uses (rule V7): every dependency list in every package.json
    (names and npm: aliases), every import and require in the code (bare names and CDN URLs) and every <script src>
    host. Calls to the AI APIs are in scan_product. A backstop for the families it lists."""
    found = []
    product = folder / "product"
    if not product.is_dir():
        return found
    for name in product_files(folder, facts or {}):
        if pathlib.PurePosixPath(name).name == "package.json":
            try:
                package = json.loads((product / name).read_text(encoding="utf-8"))
            except (OSError, ValueError, RecursionError):
                continue
            if isinstance(package, dict):
                found += [f"{n} ({name}, {key})" for n, key in dependency_names(package) if banned_name(n)]
            continue
        if pathlib.PurePosixPath(name).suffix.lower() not in CODE_SUFFIXES:
            continue
        body = read_product_text(folder, name)
        if body is None:
            continue
        for match in IMPORT_SPEC.finditer(body):
            spec = match.group(1)
            pkg = cdn_package(spec) if "://" in spec or spec.startswith("//") else spec
            if banned_name(pkg):
                found.append(f"{pkg} ({name})")
        for match in SCRIPT_SRC.finditer(body):
            src = match.group(1)
            host = next((label for h, label in BANNED_HOSTS if h in src.lower()), "")
            pkg = cdn_package(src)
            if host:
                found.append(f"{host} ({name})")
            elif banned_name(pkg):
                found.append(f"{pkg} ({name})")
        for host, label in BANNED_HOSTS:
            if host in body.lower() and f"{label} ({name})" not in found:
                found.append(f"{label} ({name})")
    return sorted(set(found))


def marker_problems(folder, kit, pages):
    """Pages of the product without the marker (rule Y7): on the Page kits, every .html page in product/; on the
    Phone app kit, the app's root page, src/app/+html.tsx. The Extension kit has no address to share."""
    want = build_id(folder)
    if kit in ("Page", "Page + 3D model"):
        return [f"product/{name}" for name, body in pages if name.endswith((".html", ".htm")) and want not in marker_ids(body)]
    if kit == "Phone app":
        root = next((r for r in ("src/app/+html.tsx", "app/+html.tsx") if (folder / "product" / r).is_file()), None)
        body = read_product_text(folder, root) if root else None
        return [] if body and want and want in re.findall(r"""content=["']([^"']+)["']""", body) else [
            f"product/{root or 'src/app/+html.tsx'}"]
    return []


BUILD_OWNED = {"STEPS.md", "BRIEF.md", "CHECK.md", "AGENTS.md", "CLAUDE.md", RECEIPT_FILE}


def full_commit(folder, commit):
    """A save's full id as product/'s git gives it, or the id as written when git doesn't know it."""
    found = git_run("-C", str(folder / "product"), "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}")
    return found.stdout.strip() if found is not None and found.returncode == 0 and found.stdout.strip() else commit


def commit_problem(folder, commit):
    """Why a step's commit builds nothing (rule K11), or "": it must be a save in product/'s history that changes
    a file of the product, not only the files Build writes."""
    product = str(folder / "product")
    found = git_run("-C", product, "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}")
    if found is None or found.returncode != 0:
        return "isn't a save in product/'s history"
    reach = git_run("-C", product, "merge-base", "--is-ancestor", found.stdout.strip(), "HEAD")
    if reach is None or reach.returncode != 0:
        return "isn't in the history of the save product/ is on"
    names = git_run("-C", product, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", found.stdout.strip())
    changed = [n for n in (names.stdout.splitlines() if names is not None and names.returncode == 0 else []) if n.strip()]
    if not [n for n in changed if n not in BUILD_OWNED]:
        return "changes no file of the product" + (" (only " + ", ".join(changed) + ")" if changed else " (it is empty)")
    return ""


def product_status(folder):
    """The paths git says changed or are new in product/, or None when product/ has no save yet (or no git)."""
    product = folder / "product"
    if not (product / ".git").exists():
        return None
    head = git_run("-C", str(product), "rev-parse", "--verify", "--quiet", "HEAD")
    run = git_run("-C", str(product), "status", "--porcelain", "--untracked-files=all")
    if head is None or head.returncode != 0 or run is None or run.returncode != 0:
        return None
    return [line[3:].strip().strip('"') for line in run.stdout.splitlines()]


def build_files_changed(folder):
    """Build's own files in product/ that git says changed or are new (CHECK.md, the receipt, and AGENTS.md and STEPS.md
    after a port move), for the round's commit (fix list r8 B8). Never the product's own files."""
    run = git_run("-C", str(folder / "product"), "status", "--porcelain", "--untracked-files=all")
    names = [line[3:].strip().strip('"') for line in (run.stdout.splitlines() if run is not None and run.returncode == 0 else [])]
    found = [n for n in names if n in BUILD_OWNED]
    return found or ["CHECK.md", RECEIPT_FILE]


def session_limit(x):
    """Two failed fixes per session: the count where this session must stop (rule K5)."""
    return 2 * (max(x["restarts"], 0) + 1)


def check_fixes(c, x, where, last_good):
    limit = session_limit(x)
    c.need(0 <= x["failed_fixes"] <= limit and x["restarts"] >= 0 and x["failed_fixes"] >= 2 * x["restarts"], "K5",
           f"{where}.failed_fixes is {x['failed_fixes']} after {plural(x['restarts'], 'restart', 'restarts')}: stop after two "
           f"failed fixes in a session.")
    if x["failed_fixes"] == limit:
        c.need(x["state"] == "stopped" and x["back_to"] == last_good and text(last_good), "K5",
               f"{where} has two failed fixes in this session: stop, go back to the last commit ({last_good or 'none yet'}) "
               f"and start a fresh session.")


def summary_of(disc, d):
    if disc is None:
        return None
    facts = {"did": 0, "said would": 0, "opinion": 0}
    for interview in disc.interviews:
        for fact in disc.facts(interview["id"]):
            if fact.get("kind") in facts:
                facts[fact["kind"]] += 1
    raw = disc.raw
    return {
        "entry": raw.get("entry", ""),
        "assumptions": len(disc.assumptions),
        "riskiest": [a.get("statement", "") for a in disc.assumptions.values() if a.get("riskiest")],
        "interviews": len(disc.interviews),
        "facts": facts,
        "groups": [{"about": g["about"], "kind": g["kind"], "count": len(g["interviews"])} for g in disc.groups.values()],
        "searched": len((raw.get("evidence") or {}).get("run_on") or []),
        "problems": len(disc.problems),
        "updated": raw.get("updated", ""),
        "changed": raw.get("updated", "") != d["discovery"]["discovery_updated"],
    }


# ---------------------------------------------------------------------------
# The files Build writes (fix list 2): made from build.json and build-lock.json every time, compared exactly
# ---------------------------------------------------------------------------
TEMPLATE_DIR = pathlib.Path(__file__).resolve().parent / "templates"
AGENTS_START = "<!-- Build kit rules start here. Build's page script writes this part; never edit it by hand. -->"
AGENTS_END = "<!-- Build kit rules end here. -->"
STAGED = "build-work/product-files"
MANAGED = ["product/BRIEF.md", "product/STEPS.md", "product/CHECK.md", "product/AGENTS.md", "product/CLAUDE.md",
           f"{STAGED}/BRIEF.md", f"{STAGED}/STEPS.md", "build-work/check-input.md", FIRST_LOOK_FILE]
CLAUDE_MD = "@AGENTS.md\n"


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def fill(name, values):
    body = (TEMPLATE_DIR / name).read_text(encoding="utf-8")
    for key, value in values.items():
        body = body.replace("{{" + key + "}}", value)
    return body


def number(value):
    return f"{value:g}" if isinstance(value, float) else str(value)


def ends(value):
    """Text that ends a sentence once: no full stop added after one that is already there (fix list r4 P3), a closing
    quote or bracket after it included ("Saved." stays as it is, never "Saved."."; fix list r8 C2)."""
    value = value.strip()
    return value if value.rstrip("\"'\u201d\u2019)]")[-1:] in ".!?" else value + "."


def mark_sentence(m):
    return (f"{m['threshold']} of the {m['out_of']} people who see it {m['metric']}, by {m['date']}. "
            f"What is counted: {m['act']}.")


def where_words(where):
    return "on a phone" if where == "phone" else "in a browser"


def criterion_words(x):
    return f'When {x["when"].strip()}, then {x["then"].strip()} ({test_name(x["id"])})'


def kit_words(kit):
    addons = kit.get("addons") or []
    return f"{kit.get('name') or 'not picked yet'}. Add-ons: {', '.join(addons) if addons else 'none'}."


def runs_words(name, addons, port=None):
    runs = kit_runs(name, addons, port)
    if not runs:
        return "load product/ unpacked in chrome://extensions (Developer mode on), then open its page inside Chrome"
    return "; ".join(f"{what}: `{cmd}`, from the idea folder, seen at http://localhost:{at}" for what, cmd, at in runs)


def brief_md(lock):
    bl = lock["brief"]
    return fill("BRIEF.md", {
        "user": bl["user"], "job": bl["job"], "core_flow": bl["core_flow"],
        "out_of_scope": "\n".join("- " + x for x in bl["out_of_scope"]),
        "criteria": "\n".join("- " + criterion_line(x) + "".join(f"\n  - Limit, {w}." for w in limit_words(x))
                              for x in lock["criteria"]),
        "success_mark": mark_sentence(lock["mark"]) + " Locked before the build.",
        "end_to_end": f'{bl["end_to_end"]["check"]}\n\nWhere: {where_words(bl["end_to_end"]["where"])}.'})


def steps_md(d, lock):
    """STEPS.md, from the locked build steps (every part of them) and Make's ticks."""
    checks = lock["checks"]
    ticks = {x["n"]: x["done"] for x in d["build_steps"]["list"]}
    lines = []
    # Each criterion by its test name, worded once in BRIEF.md (fix list r9 A5, weight by structure: every Make chat
    # reads this file, and the criteria's words were here twice more).
    for st in checks["steps"]:
        serves = ", ".join(test_name(cid) for cid in st["criteria"]) or "the hello screen (no criterion)"
        # What a Make chat builds from, once each (fix list r10 A7, weight at 8 steps): the minutes to check are
        # Build steps' planning, and which steps serve a test is each step's own Serves, so neither is written again.
        lines += [f"- [{'x' if ticks.get(st['n']) else ' '}] Step {st['n']}: {st['change']}",
                  f"  - Check: {st['check']}",
                  f"  - Serves: {serves}. Phase: {st['phase']}. Touches: {', '.join(st['files']) or 'nothing named'}."]
    kit = checks["kit"]
    return fill("STEPS.md", {"kit": kit_words(kit), "stack": checks["stack"], "counting": checks["counting"],
                             "steps": "\n".join(lines)})


def eyes_words(d):
    eyes = d["setup"]["eyes"]
    if eyes["state"] == "passed":
        # The checker's own eyes, in order, never the builder's (fix list r8 E10, r10 C1): this chat may have none of the
        # builder's, so the builder's are named only when they are another browser of their own.
        own = "" if eyes["used"] in CHECKER_EYES else f", or {EYES_WORDS.get(eyes['used'], eyes['used'])} if this chat has it"
        return (f"Claude looks itself (the eyes check passed), with the first of these this chat has: the Browser pane, the "
                f"Playwright browser tool, then the Playwright library from Node{own}. Record the one used in the round's "
                f"eyes. Evidence is browser or screenshot; a criterion with screen words passes only on browser evidence "
                f"that holds them.")
    if eyes["state"] == "failed":
        return ("The student reports what the screen shows (the eyes check failed both ways). Give the student numbered "
                "steps; each asks for the line its criterion names, as the screen shows it.")
    return "The eyes check isn't recorded yet."


CHECKER_EYES = ("the Browser pane", "the Playwright browser tool", "Playwright MCP", "the Playwright library")


def package_list(folder):
    """Every package product/'s package.json files name (not under node_modules), for the checker's npm view, or None
    when there is no package.json."""
    out, found = [], False
    product = folder / "product"
    for path in sorted(product.rglob("package.json")) if product.is_dir() else []:
        if any(part in SKIP_SCAN for part in path.relative_to(product).parts[:-1]):
            continue
        found = True
        try:
            package = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            continue
        if isinstance(package, dict):
            out += [n for n, _ in dependency_names(package) if n not in out]
    return out if found else None


def check_input_md(d, lock, n, marker="", packages=None):
    kit = lock["checks"]["kit"]
    e2e = lock["brief"]["end_to_end"]
    port = d["setup"]["port"]
    starts = ("The Code tab starts it from .claude/launch.json; any other builder runs it in the student's own terminal, "
              "as Setup did" if d["setup"]["tool"] == "the Code tab" else "It runs in the student's own terminal, as Setup did")
    # The checker's brief names only what it can use (fix list B3): the build id itself; the page script asked the
    # address before the round started (--check-start refuses otherwise), so the checker never looks for it itself.
    # The facts for this round only (fix list r9 A5, weight by structure): how to grade them is the checker's brief
    # (checker.md and its part for the eyes), never repeated here.
    lines = [f"# Check input for round {n}", "", f"Round: {n}", f"Run kit: {kit_words(kit)}",
             f"How to start it: {runs_words(kit['name'], kit['addons'], port)}. {starts}; never open it as a file.",
             f"How to look: {eyes_words(d)}",
             f"This product's marker: <meta name=\"{MARKER_META}\" content=\"{marker}\">, found at the address before this "
             f"round started.", "", "Written by Build from the approved brief and steps, for this round only.", "",
             "## Acceptance criteria (approved)", ""]
    lines += ["- " + criterion_line(x) for x in lock["criteria"]]
    lines += ["", "## Boundaries (checked every round)", ""]
    lines += limit_lines(lock["criteria"]) or ["- None: no test has a declared limit to try on each side."]
    # What the page script scanned itself (fix list r7 C2): the checker needs no history diff, so it never reads the
    # builder's saves. It refuses to start a round when any of these turns up.
    lines += ["", "## What Build already scanned", "",
              "product/'s tracked files, every save and their messages: no key in a format it knows, no .env file, no "
              "email or phone number, no interview words, no login, payment or AI library it lists.",
              "Packages the app's package.json files name (check each exists): "
              + ("none (there is no package.json)." if packages is None else ", ".join(packages) + "." if packages
                 else "none (its package.json names none).")]
    lines += ["", "## One end-to-end check", "", e2e["check"], "", f"Where: {where_words(e2e['where'])}.", "",
              "## How the app is built", "", lock["checks"]["stack"]]
    return "\n".join(lines) + "\n"


UNIT_WORDS = {w: n for n, w in enumerate(["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
                                           "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
                                           "seventeen", "eighteen", "nineteen"])}
TENS_WORDS = {w: 10 * n for n, w in enumerate(["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty",
                                                "ninety"], 2)}
SCALE_WORDS = {"hundred": 100, "thousand": 1000, "million": 1000000}
ORDINAL_WORDS = dict({"first": 1, "second": 2, "third": 3, "fifth": 5, "eighth": 8, "ninth": 9, "twelfth": 12},
                     **{w + "th": n for w, n in UNIT_WORDS.items() if n in (4, 6, 7, 10, 11) or 13 <= n <= 19},
                     **{w[:-1] + "ieth": n for w, n in TENS_WORDS.items()}, hundredth=100, thousandth=1000)
STATED_DIGITS = re.compile(r"(?<![\d.,])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?")


def stated_values(value):
    """Every number a test states (rule B11, fix list r12 A6), as exact numbers: digits, whatever unit is set against
    them ("over 10MB", "30s", "the 10th", "$80"), with thousands separators and a decimal part, and numbers in words
    ("thirty", "twenty-five", "one hundred and five", "the tenth"). Read only to see that a declared limit's value is
    one the test names: nothing here decides which numbers are limits."""
    found = set()
    body = plain(value)
    for m in STATED_DIGITS.finditer(body):
        found.add(decimal.Decimal(m.group(1).replace(",", "") + (m.group(2) or "")))
    total, current, run = 0, 0, False
    for word in re.findall(r"[a-z]+", body.lower()) + [""]:
        if word in UNIT_WORDS or word in TENS_WORDS:
            current, run = current + UNIT_WORDS.get(word, TENS_WORDS.get(word, 0)), True
        elif word == "hundred" and run:
            current, run = max(current, 1) * 100, True
        elif word in SCALE_WORDS and run:
            total, current, run = total + max(current, 1) * SCALE_WORDS[word], 0, True
        elif word == "and" and run:
            continue
        elif word in ORDINAL_WORDS:
            found.add(decimal.Decimal(total + current + ORDINAL_WORDS[word]))
            total, current, run = 0, 0, False
        else:
            if run:
                found.add(decimal.Decimal(total + current))
            total, current, run = 0, 0, False
    return found


def limit_number(value):
    """A declared limit's value, or a try's, as an exact number (30, 0.5), or None when it isn't a number."""
    if not is_number(value):
        return None
    try:
        number = decimal.Decimal(repr(value)) if isinstance(value, float) else decimal.Decimal(value)
    except (decimal.InvalidOperation, ValueError):
        return None
    return number if number.is_finite() else None  # NaN, Infinity or 1e400 is no number a box takes (fix list r12 A6)


def number_said(number):
    """A number written out plainly: 30, 0.5, 10000 (no exponent, no trailing zeros)."""
    if number == number.to_integral_value():
        return str(int(number))
    return format(number.normalize(), "f")


def limit_tries(limit):
    """The values a typed limit is tried at (fix list r11 A1): one step below, the value and one step above, never below
    zero. The step is the limit's own (fix list r12 A6: the smallest change the box takes, 0.01 for cents), else one
    unit of the value's last decimal place (30: 29, 30, 31; 0.5: 0.4, 0.5, 0.6). Any other kind has none."""
    value = limit_number(limit.get("value"))
    if limit.get("kind") != "typed" or value is None:
        return []
    step = limit_number(limit.get("step")) if limit.get("step") is not None else None
    if step is None or step <= 0:
        step = decimal.Decimal(1).scaleb(min(value.normalize().as_tuple().exponent, 0))
    return sorted({max(value - step, decimal.Decimal(0)), value, value + step})


def typed_limits(criterion):
    """A criterion's typed limits, each with its try values: [(limit, [values])]."""
    return [(l, limit_tries(l)) for l in (criterion.get("limits") or []) if l.get("kind") == "typed"]


def tries_problem(result, criterion):
    """Why a new round's result doesn't hold its tries (rule V1), or "": every value of every typed limit its criterion
    declares has a try recorded as data ({limit, value, saw}), and no try names a limit the criterion doesn't declare.
    Read from the tries alone, never from a number mentioned in what was done or seen (fix list r11 A1)."""
    tries = [t for t in (result.get("tries") or []) if isinstance(t, dict)]
    declared = typed_limits(criterion or {})
    names = [folded(l["what"]) for l, _ in declared]
    stray = [t.get("limit") for t in tries if folded(str(t.get("limit"))) not in names]
    if stray:
        return (f'a try that names the limit "{stray[0]}", which that test doesn\'t declare as a number the person types'
                + (f' (it declares {", ".join(l["what"] for l, _ in declared)})' if declared else " (it declares none)"))
    for limit, values in declared:
        mine = [t for t in tries if folded(str(t.get("limit"))) == folded(limit["what"])]
        if any(t.get("no_box") is True and text(t.get("saw")) for t in mine):
            continue  # no box to type it into (fix list r12 A7): recorded as a gap in the brief, never forced
        seen = {limit_number(t.get("value")) for t in mine if text(t.get("saw"))}
        missing = [number_said(v) for v in values if v not in seen]
        if missing:
            return (f'no try recorded at {", ".join(missing)} for its limit "{limit["what"]}": the round file holds one '
                    f'try for each value, as {{ "limit": "{limit["what"]}", "value": {missing[0]}, "saw": "<the screen '
                    f'line there>" }} in that result\'s tries. With no box to type it into, one try says so: '
                    f'{{ "limit": "{limit["what"]}", "value": {missing[0]}, "no_box": true, "saw": "<what the screen offers '
                    f'instead>" }}')
    return ""


def and_list(items):
    items = list(items)
    if not items:
        return ""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def limit_words(criterion, checker=False):
    """A criterion's declared limits in plain words, one line each: what the check tries (typed), times (time) or only
    looks at (count). For BRIEF.md and the page; checker=True words them for check-input.md."""
    out = []
    for l in criterion.get("limits") or []:
        value = limit_number(l.get("value"))
        said = number_said(value) if value is not None else str(l.get("value"))
        # Read back as what the check does (fix list r12 A7, A12): "types 79, 80 and 81 into a box", so a price on a
        # button reads wrong before it locks, and no bare "(1)" the student must decode.
        if l.get("kind") == "typed" and not limit_tries(l):  # no number to try (B11 refuses it): said as written
            out.append(f'{l["what"]}: {said}')
        elif l.get("kind") == "typed":
            tried = and_list(number_said(v) for v in limit_tries(l))
            out.append(f'{l["what"]}: type {tried} into its box, and record each try' if checker else
                       f'{l["what"]}: the check types {tried} into a box')
        elif l.get("kind") == "time":
            out.append(f'{l["what"]}: time it against {said}; there is no value to try' if checker else
                       f'{l["what"]}: the check times it against {said}')
        elif not checker:
            out.append(f'{l["what"]}: {said} on the screen, fixed, so nothing else is tried')
    return out


def limit_lines(criteria):
    """check-input.md's boundaries (fix list r11 A1): for each test, the tries of its typed limits and the time limits to
    time, from the limits the brief declares and the lock holds. Nothing is read out of a criterion's words: a test with
    no declared limit has no line, and a fixed count or price has none."""
    out = []
    for x in criteria:
        lines = limit_words(x, checker=True)
        if lines:
            out.append(f"- {test_name(x.get('id'))}: " + "; ".join(lines) + ".")
    return out


def evidence_line(ev):
    kind = ev["kind"]
    if kind == "output":
        return f"Ran {ev['command'].strip()}. It printed: {ends(ev['printed'])}"
    if kind == "screenshot":
        return f"Screenshot: {ev['path']}"
    if kind == "student saw":
        return f'The student reported: "{redact(ev["words"]).strip()}"'
    return f"Claude looked in the browser: {ends(ev['did'])} Seen: {ends(ev['saw'])}"


HOW_WORDS = {"browser (Claude looked)": "Claude looked at the app in a browser itself",
             "browser (student report)": "the student reported what the screen showed"}


def check_md(d):
    rounds = d["check"]["rounds"]
    r = rounds[-1]
    crit = {x["id"]: x for x in d["brief"]["criteria"]}

    def words_of(cid):
        return criterion_words(crit[cid]) if cid in crit else cid
    results = "\n".join(f"- {'PASS' if x['result'] == 'pass' else 'FAIL'}: {words_of(x['criterion'])}\n"
                        f"  - {evidence_line(x['evidence'])}" for x in r["results"])
    bad = "\n".join(("- No input on this flow. " + ends(x["seen"])) if x["kind"] == "none" else
                    (f"- {x['kind'].capitalize()} input: {ends(x['tried'])} Seen: {ends(x['seen'])}"
                     + ("" if x["handled"] else " The app accepted it.")) for x in r["bad_input"])
    pk = r["packages"]
    secrets_line = ("Secrets in tracked files: " + ("; ".join(r["secrets"]["found"]) or "none found") + ". "
                    "Packages that don't exist: " + ("; ".join(pk["missing"]) or "none") + ". "
                    "Libraries not allowed in Session 2: " + ("; ".join(pk["not_allowed"]) or "none") + ".")
    gaps = [f"- {words_of(x['criterion'])}: back to /build-make, then /build-check again." for x in r["results"] if x["result"] == "fail"]
    gaps += [f"- The app accepted bad input: {ends(x['tried'])} The student decides whether /build-make fixes it."
             for x in r["bad_input"] if not x["handled"]]
    gaps += [f"- A secret: {x}. Back to /build-make, then /build-check again." for x in r["secrets"]["found"]]
    gaps += [f"- A package that doesn't exist: {x}. Back to /build-make, then /build-check again." for x in pk["missing"]]
    gaps += [f"- A library not allowed in Session 2: {x}. Back to /build-make, then /build-check again." for x in pk["not_allowed"]]
    earlier = "; ".join(f"round {x['n']} on {x['date']}, {len([y for y in x['results'] if y['result'] == 'pass'])} of "
                        f"{plural(len(x['results']), 'criterion', 'criteria')} passed" for x in rounds[:-1])
    return fill("CHECK.md", {"round": str(r["n"]), "date": r["date"],
                             "fresh_context": "a separate checker" if r["fresh_context"] == "subagent" else "a new chat",
                             "how": HOW_WORDS.get(r["how"], r["how"]), "results": results, "bad_input": bad,
                             "secrets_and_packages": secrets_line,
                             "gaps": "\n".join(gaps) or "None against the criteria.",
                             "earlier": earlier or "none, this is the first round"})


def agents_section(d, marker=""):
    """Build's section of product/AGENTS.md, with how this kit runs, the product marker and, for the live AI key
    add-on, its rules."""
    name, addons = d["build_steps"]["kit"]["name"], d["build_steps"]["kit"]["addons"]
    port = (d.get("setup") or {}).get("port")
    if name:
        run = [f"- Run kit: {kit_words(d['build_steps']['kit'])}",
               f"- How it runs: {runs_words(name, addons, port)}. The student starts it in their own terminal, or the Code "
               f"tab starts it from .claude/launch.json.",
               "- Always open the app on localhost" + (" or inside Chrome" if name == "Extension" else "")
               + ", never as a file: browsers block parts of a page opened as a file."]
    else:
        run = ["- The run kit is named in STEPS.md."]
    if marker and name in ("Page", "Page + 3D model"):
        run.append(f'- Every page keeps this line in its head, the product marker: `<meta name="{MARKER_META}" '
                   f'content="{marker}">`. Before looking, Build checks the address shows it, so another app on the '
                   f"same port is never looked at as this one.")
    elif marker and name == "Phone app":
        run.append(f'- The app\'s root page, src/app/+html.tsx, keeps the product marker `<meta name="{MARKER_META}" '
                   f'content="{marker}" />` in its head. Never remove it.')
    if name == "Phone app":
        run.append("- Show every message as text on the screen, never with Alert.alert, so every browser tool can read it.")
        # Expo's own AGENTS.md asks for its docs before any Expo code (fix list r8 B10): in class, Build's pinned
        # template and these steps come first, with no web reads on class Wi-Fi.
        run.append("- Expo's own lines in this file (fetch its docs first) don't apply in class: the pinned template and "
                   "the build steps come first, with no web reads; if an Expo call fails, read its files in node_modules.")
    else:
        run.append("- Every message is text on the page, never a pop-up (alert, confirm, prompt), and every form has "
                   "novalidate, so every browser tool can read it.")
    if name == "Page + 3D model":
        run.append(f"- The 3D model uses three.js from one pinned link, {THREE_URL}, and nothing else.")
    if name == "Extension":
        run.append("- Manifest V3: no inline scripts and no scripts from outside the extension. Reload it in "
                   "chrome://extensions after each change.")
    if "Live AI key" in addons:
        secrets_lines = ("- One secret only, the live AI key: it lives in product/.env, which git ignores. The student "
                         "pastes it there; never in a chat or a commit.\n"
                         f"- Only product/server.js talks to the model (`{AI_RUN}`). Its provider, model and address are "
                         f"written in it by Build, from the live AI table; change only the prompt. The app calls only "
                         f"localhost.\n"
                         "- The key never goes in page code, an `EXPO_PUBLIC_` variable or an extension. No real customer "
                         "data goes in.\n"
                         "- If a key leaks: replace the key first, then clean up.")
    else:
        secrets_lines = ("- No secrets. If one is ever needed it goes in `.env` only: never in an `EXPO_PUBLIC_` variable "
                         "(anyone can read those from the app), in the code or in the chat.")
    body = fill("AGENTS.md", {"run": "\n".join(run), "secrets": secrets_lines}).strip()
    return f"{AGENTS_START}\n{body}\n{AGENTS_END}"


def section_shape(text):
    """Build's section with what varies by product taken out: the marker's id and the port (rule N6)."""
    return re.sub(r"localhost:\d+|127\.0\.0\.1:\d+|--port \d+|server\.js \d+(?: \d+)?", "PORT",
                  BUILD_ID.sub("ID", text))


def any_build_section(text):
    """True when text is Build's section exactly as Build writes it for some run kit and add-ons (or for none yet),
    any marker id and port: Build's own words, so replacing it loses nothing, as when a student starts over (N6)."""
    shape_ = section_shape(text)
    for name in [""] + list(KITS):
        for mask in range(2 ** len(ADDON_NAMES)):
            addons = [a for i, a in enumerate(ADDON_NAMES) if mask >> i & 1]
            for marker in ("", "build-aaaaaaaaaa"):
                if shape_ == section_shape(agents_section({"build_steps": {"kit": {"name": name, "addons": addons}}}, marker)):
                    return True
    return False


def agents_sections(body):
    """Each marked Build section in an AGENTS.md: (start, end, text). An unclosed one runs to the end."""
    found, pos = [], 0
    while True:
        start = body.find(AGENTS_START, pos)
        if start < 0:
            return found
        stop = body.find(AGENTS_END, start)
        end = len(body) if stop < 0 else stop + len(AGENTS_END)
        found.append((start, end, body[start:end]))
        pos = end


def build_lines_outside(existing, section):
    """Lines of Build's section found outside its markers (rule N6): a weakened copy left above a new section."""
    found = agents_sections(existing)
    outside = existing
    for start, end, _ in reversed(found):
        outside = outside[:start] + outside[end:]
    ours = {line.strip() for line in section.splitlines() if len(line.strip()) >= 30}
    return [line.strip() for line in outside.splitlines() if line.strip() in ours]


def generate(d, lock, folder):
    """{path: text} for every file Build writes in this state (fix list 2.1 and 2.2)."""
    out, steps = {}, d["steps"]
    state, _ = first_look_state(d)
    if state:  # the first look (contract 0.5.0, C2.5), or the two looks waiting for the student's pick
        out[FIRST_LOOK_FILE] = first_look_html(first_look_model(d, d["kind"], d["first_look"], state))
    product = (folder / "product").is_dir()
    base = "product" if product else STAGED
    if lock is not None and lock["criteria"] is not None and lock["brief"] is not None:
        if steps["brief"] == "done":
            out[f"{base}/BRIEF.md"] = brief_md(lock)
        if lock["checks"] is not None:
            if steps["build_steps"] == "done":
                out[f"{base}/STEPS.md"] = steps_md(d, lock)
            if steps["make"] == "done" or steps["check"] != "not_run":
                out["build-work/check-input.md"] = check_input_md(d, lock, len(d["check"]["rounds"]) + 1, build_id(folder),
                                                                  package_list(folder))
    if product:
        out["product/AGENTS.md"] = agents_section(d, build_id(folder))
        out["product/CLAUDE.md"] = CLAUDE_MD
        if d["check"]["rounds"]:
            out["product/CHECK.md"] = check_md(d)
    return out


def plan_files(c, d, lock, folder, previous):
    """Compare every file Build writes with what this build writes and with what the page it replaces recorded
    (rule N6). Returns the files to write, the files to remove (staged copies once product/ exists) and the hashes
    the new page records."""
    wanted = generate(d, lock, folder)
    recorded = previous["files"] if previous is not None and previous["created"] == d["created"] else {}
    writes, removes, hashes = {}, [], {}
    product = (folder / "product").is_dir()
    for rel in MANAGED:
        full = folder / rel
        want = wanted.get(rel)
        try:
            existing = full.read_text(encoding="utf-8") if full.is_file() else None
        except (OSError, UnicodeError):
            c.refuse("N6", f"{rel} can't be read as text. Build writes it: move it out of the way and run again.")
            continue
        if rel == "product/CLAUDE.md":
            if want is None:
                continue
            if existing is None:
                writes[rel] = want
            elif existing.strip() != want.strip():
                c.refuse("N6", "product/CLAUDE.md must hold exactly @AGENTS.md, so every tool reads the same rules. "
                               "Put any other rule in AGENTS.md, outside Build's section.")
                continue
            hashes[rel] = digest(want)
            continue
        if rel == "product/AGENTS.md":
            if want is None:
                continue
            if existing is None:
                writes[rel] = want + "\n"
            else:
                found = agents_sections(existing)
                if len(found) > 1 or (found and AGENTS_END not in found[0][2]):
                    c.refuse("N6", "product/AGENTS.md holds more than one Build section, or one that isn't closed. "
                                   "Keep Expo's own text and remove the extra Build lines, then run again.")
                    continue
                if not found and rel in recorded:
                    c.refuse("N6", "Build's marker lines are gone from product/AGENTS.md, which Build wrote before. Put "
                                   "the file back from the last save (git restore AGENTS.md in product/), then run again.")
                    continue
                stray = build_lines_outside(existing, want)
                if stray:
                    c.refuse("N6", f'product/AGENTS.md holds a line of Build\'s section outside its markers ("{start_of(stray[0])}"). '
                                   f"Remove it, then run again.")
                    continue
                if not found:
                    writes[rel] = existing.rstrip("\n") + "\n\n" + want + "\n"
                elif found[0][2] != want:
                    if recorded.get(rel) != digest(found[0][2]) and not any_build_section(found[0][2]):
                        c.refuse("N6", "Build's section of product/AGENTS.md was edited by hand. Build writes it; "
                                       "never edit between its two marker lines.")
                        continue
                    writes[rel] = existing[:found[0][0]] + want + existing[found[0][1]:]
            hashes[rel] = digest(want)
            continue
        if want is None:
            if existing is not None:
                staged_now = rel.startswith(STAGED + "/") and product
                if recorded.get(rel) == digest(existing):
                    if staged_now:
                        removes.append(rel)  # product/ exists now: the waiting copy goes (fix list r4 9)
                    else:
                        hashes[rel] = recorded[rel]  # written earlier and left as it was; this state writes it no more
                else:
                    c.refuse("N6", f"{rel} isn't a file Build wrote in this state, and it differs from what the page it "
                                   f"replaces recorded. Never write it by hand. If build.html was deleted, keep this file "
                                   f"under another name, then run again.")
            continue
        if existing is not None and existing != want and recorded.get(rel) != digest(existing):
            c.refuse("N6", f"{rel} differs from what Build writes from build.json and build-lock.json, and from what the "
                           f"page it replaces recorded: it was edited by hand. Build writes it itself, every time. If "
                           f"build.html was deleted, keep this file under another name, then run again.")
            continue
        if existing != want:
            writes[rel] = want
        hashes[rel] = digest(want)
    return writes, removes, hashes


def write_atomic(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(prefix=".build-", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(body.encode("utf-8"))
        os.chmod(temp_name, 0o644)
        os.replace(temp_name, path)
        temp_name = None
    finally:
        if temp_name and os.path.exists(temp_name):
            os.remove(temp_name)


# ---------------------------------------------------------------------------
# Card titles come from the state (fix list 3.18), so a stopped step is never shown as done
# ---------------------------------------------------------------------------
CARD_NAMES = {"start": "Start", "solution": "Solution", "mvbp": "MVBP", "brief": "Brief", "build_steps": "Build steps",
              "setup": "Setup", "make": "Make", "check": "Check"}


def round_gaps(rnd):
    """What a check round found, by kind (fix list r7 C4): the tests (failed criteria), what blocks (a secret, a missing
    package, a library not allowed) and what the check also noticed outside the tests (bad input the app accepted, a
    sample fact without its label)."""
    results = rnd.get("results") or []
    failed = [r.get("criterion") for r in results if isinstance(r, dict) and r.get("result") == "fail"]
    brief = no_box_tests(rnd)
    blocking = ((rnd.get("secrets") or {}).get("found") or []) + ((rnd.get("packages") or {}).get("missing") or []) \
        + ((rnd.get("packages") or {}).get("not_allowed") or [])
    noticed = [x.get("tried") for x in rnd.get("bad_input") or [] if isinstance(x, dict) and not x.get("handled", True)] \
        + ((rnd.get("sample_facts") or {}).get("unlabelled") or [])
    return {"failed": failed, "brief": brief, "blocking": blocking, "noticed": noticed} if (failed or brief or blocking or noticed) else {}


def no_box_tests(rnd):
    """The tests a round found a typed limit with no box for (fix list r12 A7): a gap in the brief, which only --redo
    criteria clears, never a fix in Make."""
    return [r.get("criterion") for r in rnd.get("results") or [] if isinstance(r, dict)
            and any(isinstance(t, dict) and t.get("no_box") is True for t in r.get("tries") or [])]


def redacted_round_text(rnd, criteria=()):
    """A round file as --record records it: every email and phone number redacted as the page shows the student's words
    (redact), in every text the round holds, wherever it sits (fix list r10 C3, r11 B3: what was done, seen and tried, each
    try's screen line, an unlabelled sample fact, a secret's or a package's note), by walking the whole round, never a
    list of fields. Each result's criterion is recorded by its id, however the round file names it ("Test 1" or its
    id, fix list r11 C1). Everything else as the checker wrote it."""
    def walk_(value):
        if isinstance(value, str):
            return redact(value)
        if isinstance(value, list):
            return [walk_(x) for x in value]
        if isinstance(value, dict):
            return {k: walk_(v) for k, v in value.items()}
        return value
    out = walk_(json.loads(json.dumps(rnd)))
    for res in (out.get("results") or []) if isinstance(out, dict) else []:
        if isinstance(res, dict) and isinstance(res.get("criterion"), str):
            res["criterion"] = criterion_named(res["criterion"], criteria)
    return out


def round_title(rnd):
    """The card title a recorded round leads to (--record prints it, fix list r7 C4): the tests first."""
    gaps = round_gaps(rnd)
    if gaps.get("blocking"):
        return "Check found a secret or a package to fix"
    # While the what-to-fix stop is open, no title says done (fix list r8 E8): the tests first, then the one question.
    if gaps.get("failed") or gaps.get("brief"):
        return "Check: gaps to fix, and one question for you"
    if gaps.get("noticed"):  # never "every test passed" alone above a list that reads as failures (fix list r9 C3)
        return (f"Check: every test passed, {plural(len(gaps['noticed']), 'thing', 'things')} to look at, and one "
                f"question for you")
    return "\u2713 Check done"


def card_titles(d, computed):
    out = {}
    steps = d["steps"]
    for key, name in CARD_NAMES.items():
        state = steps[key]
        if state == "not_run":
            continue
        if state == "done" and key == "check" and d["check"]["next"] == "fix":
            out[key] = "Check done: gaps to fix"
        elif state == "done":
            out[key] = f"\u2713 {name} done"
        elif key == "make" and d["make"]["restart_needed"]:
            out[key] = "Make stopped: back to the last save point"
        elif key in ("make", "check") and computed.get("recheck_open"):
            out[key] = f"{name}: paused for the eyes check"
        elif key == "check" and d["check"]["checker"] == "new chat":
            out[key] = "Check: a fresh check, in its own chat"
        elif key == "check" and computed.get("check") and (computed["check"]["secrets"] or computed["check"]["packages"]
                                                            or computed["check"]["not_allowed"]):
            out[key] = "Check found a secret or a package to fix"
        elif key == "check" and d["check"]["rounds"] and not computed.get("round_running") and d["check"]["next"] == "" \
                and round_gaps(d["check"]["rounds"][-1]):
            # The what-to-fix stop is open on the last round: the title --record printed, the one title the student
            # sees at the stop (fix list r9 C3).
            out[key] = round_title(d["check"]["rounds"][-1])
        else:
            out[key] = f"{name}: in progress"
    return out


# ---------------------------------------------------------------------------
# The page: the student's words redacted (fix list 3.10)
# ---------------------------------------------------------------------------

def redacted_data(d):
    """The data the page shows and keeps: every email and phone number in the student's own words
    redacted. build.json keeps them as said."""
    out = json.loads(json.dumps(d))
    for a in out["questions"]["answers"]:
        a["answer"] = redact(a["answer"])
    for key in ("problem", "idea"):
        out["questions"]["split"][key] = redact(out["questions"]["split"][key])
    if isinstance(out.get("first_look"), dict):
        for part, key in (("name", "answer"), ("look", "answer"), ("look", "feel")):
            out["first_look"][part][key] = redact(out["first_look"][part][key])
    out["discovery"]["idea"] = redact(out["discovery"]["idea"])
    out["solution"]["pick"]["why"] = redact(out["solution"]["pick"]["why"])
    out["mvbp"]["pick"]["why"] = redact(out["mvbp"]["pick"]["why"])
    out["mvbp"]["viewers"]["who"] = redact(out["mvbp"]["viewers"]["who"])
    for q in out["brief"]["clarifications"]:
        q["answer"] = redact(q["answer"])
    if isinstance(out["brief"].get("look"), str):
        out["brief"]["look"] = redact(out["brief"]["look"])
    out["check"]["decision"] = redact(out["check"]["decision"])
    for fix in out["make"]["fixes"]:
        fix["student_answer"] = redact(fix["student_answer"])
    out["setup"]["phone"]["words"] = redact(out["setup"]["phone"]["words"])
    for _, ev in all_evidence(out):
        if isinstance(ev, dict) and ev.get("kind") == "student saw":
            ev["words"] = redact(ev["words"])
    return out


LOCK_FROM_DISK = object()


def validate(data, folder, previous, lock=LOCK_FROM_DISK, pending=None, mode="", arg=""):
    """(problems, computed, files to write, files to remove). lock: LOCK_FROM_DISK, or the lock object a --lock or
    --redo would write. pending: kept redo files a --redo would write, by name. mode: the form this run takes."""
    c = Check()
    if not isinstance(data, dict):
        c.refuse("F3", "build.json must hold one JSON object.")
        return c.problems, None, {}, []
    if old_kit(data):
        c.refuse("F9", old_kit(data))
        return c.problems, None, {}, []
    shape(c, data, SCHEMA, "build.json")
    broken_characters(c, data, "build.json")
    if c.problems:
        return [p.replace("build.json.", "", 1) for p in c.problems], None, {}, []
    disc = read_discovery(folder) if data["start"] == "discover" else None
    lock_info = read_lock(folder) if lock is LOCK_FROM_DISK else (None if lock is None else check_lock(lock))
    computed = semantics(c, data, disc, previous, lock_info, folder, pending, mode, arg)
    writes, removes = {}, []
    if not c.problems:
        lock_data = lock_info[0] if lock_info is not None and not lock_info[1] else None
        writes, removes, computed["files"] = plan_files(c, data, lock_data, folder, previous)
    computed.update({"kit_version": KIT_VERSION, "questions": QUESTIONS, "skip_questions": SKIP_QUESTIONS,
                     "kind_question": KIND_QUESTION, "discovery": summary_of(disc, data),
                     "ladder": LADDER, "launch_date": LAUNCH_DATE,
                     "kit_facts": {name: {"for": k["for"], "needs": k["needs"],
                                          "seen_at": seen_at(name, data["setup"]["port"]) if name == data["build_steps"]["kit"]["name"] else k["seen_at"]}
                                   for name, k in KITS.items()}})
    computed["runs"] = [{"what": w, "command": cmd, "port": at}
                        for w, cmd, at in kit_runs(data["build_steps"]["kit"]["name"], data["build_steps"]["kit"]["addons"],
                                                   data["setup"]["port"])]
    labels = dict(ACTIONS, **{"eyes-check": EYES_CHECK_LABELS.get(data["setup"]["eyes"]["state"], ACTIONS["eyes-check"])})
    computed["action_labels"] = labels
    computed["eyes_words"] = EYES_WORDS
    chosen = picked_candidate(data)
    row = LIVE_AI.get(chosen.get("ai_use", ""), {})
    # The page shows the student's line only (fix list B10): the model, its limits and the check before class are in
    # the README's section for teachers, and --kit prints them for setup.
    computed["live_ai"] = ({"use": chosen["ai_use"], "provider": row["provider"], "line": live_ai_offer(chosen)[1]}
                           if data["mvbp"]["pick"]["ai_mode"] == "live" and row.get("offered") else None)
    computed["cards"] = card_titles(data, computed)
    tool = data["setup"]["tool"]
    # Every "type /x" on the page and the status card, from one function (fix list r7 B3).
    computed["waiting_words"] = in_tool_words(data["waiting_on_student"], tool)
    computed["say"] = {cmd: type_words(cmd, tool) for cmd in STEP_COMMANDS}
    computed["referral_words"] = REFERRAL
    computed["referral_sentences"] = REFERRAL_SENTENCES
    # After an eyes recheck, the steps checked by the student's report stay so, and the page says why (fix list r7 C10).
    computed["reported_steps"] = [x["n"] for x in data["make"]["steps"] if isinstance(x.get("evidence"), dict)
                                  and x["evidence"].get("kind") == "student saw"]
    computed["recheck_lines"] = [e["student_decision"] for e in data["log"] if e["step"] == "setup"
                                 and e["student_decision"].startswith("Started the eyes check again")]
    return c.problems, computed, writes, removes


def build_page(data, computed, template_text):
    return page_payload(template_text, {"data": redacted_data(data), "computed": computed})


def one_line(message):
    for raw, shown_as in (("\r", "\\r"), ("\n", "\\n"), ("\u2028", "\\u2028"), ("\u2029", "\\u2029")):
        message = message.replace(raw, shown_as)
    return message


REFERRAL = "talk to the Berkley Center team."
# The one sentence each referral is said in (fix list r8 C5): the page, the renderer's lines and the cards use it as is.
REFERRAL_SENTENCES = {"hardware": f"The next stage, a working device, is outside what AI can do here: {REFERRAL}",
                      "large data": f"This needs large data or model training, so Build stops at the design: {REFERRAL}"}
# The folder message (contract 0.5.0, C1; meeting fix list M4): every command sends it, word for word, when the folder
# check stops it. shared/folder.md holds the same text (tests/check_package.py compares them).
NO_FOLDER = ("I can't save your work here yet. Build keeps your page and your product in one folder of their own. "
             "Here's how to set it up:\n"
             "\n"
             "1. Make one new folder for this idea, for example \"my-idea\" in Documents.\n"
             "   - Mac: open Finder, go to Documents, then choose File, then New Folder.\n"
             "   - Windows: open File Explorer, go to Documents, right-click, then choose New, then Folder.\n"
             "2. If you did Discover for this idea, use the folder that holds your Discover page (discovery.html) instead.\n"
             "3. Open that folder here.\n"
             "   - Cowork: click + under the chat box, then Add folder, and pick it.\n"
             "   - Code tab: click Select folder when you start the session, and pick it.\n"
             "   - Claude Code in a terminal: cd into the folder, then run claude.\n"
             "   - Cursor or Codex: File, then Open Folder.\n"
             "4. Type /build again in that chat (in Codex: type \"run /build\").")
# Folders that are clearly not the student's own (C1): the system's own, whole (the root of a disk, the folder all the
# users' homes sit in), or anything inside the system's program folders. A folder inside one of the first kind (a
# project under /tmp or /Users/name) is fine.
SYSTEM_EXACT = ["/", "/Users", "/home", "/Volumes", "/tmp", "/private", "/private/tmp", "/var", "/opt", "/mnt",
                "C:\\", "C:\\Users"]
SYSTEM_INSIDE = ["/bin", "/sbin", "/usr", "/etc", "/System", "/Library", "/Applications", "/private/etc",
                 "C:\\Windows", "C:\\Program Files", "C:\\Program Files (x86)", "C:\\ProgramData"]


def same_or_inside(path, base):
    path, base = os.path.normcase(str(path)).rstrip("/\\") or "/", os.path.normcase(str(base)).rstrip("/\\") or "/"
    return path == base or path.startswith(base + os.sep) or (base == "/" and path == "/")


def folder_problem(folder):
    """Why Build can't save in this folder (contract 0.5.0, C1: the same check as Discover's "A folder first"), or ""
    when it can: the student's whole home folder, a system folder, the plugin's own folder, a folder inside a git
    repository (git rev-parse --is-inside-work-tree prints true there: interview notes would land in its history), or
    a folder this script can't write in. Any other git output, or an error (git not installed), passes."""
    folder = pathlib.Path(folder).resolve()
    plugin = pathlib.Path(__file__).resolve().parent.parent
    try:
        home = pathlib.Path.home().resolve()
    except (RuntimeError, OSError):
        home = None
    if home is not None and os.path.normcase(str(folder)) == os.path.normcase(str(home)):
        return "this is your whole home folder, not a folder for one idea"
    if any(os.path.normcase(str(folder)).rstrip("/\\") == os.path.normcase(x).rstrip("/\\") for x in SYSTEM_EXACT) \
            or str(folder) in ("/", os.path.abspath(os.sep)):
        return "this is a system folder, not a folder of yours"
    if any(same_or_inside(folder, x) for x in SYSTEM_INSIDE):
        return "this is a system folder, not a folder of yours"
    if same_or_inside(folder, plugin):
        return "this is the Build plugin's own folder"
    run = git_run("-C", str(folder), "rev-parse", "--is-inside-work-tree")
    if run is not None and run.returncode == 0 and run.stdout.strip() == "true":
        return "this folder is inside a git repository, so your interview notes could end up in its save history"
    if not can_save_in(folder):
        return "Build can't write files in this folder"
    return ""


def folder_check(folder):
    """--folder: the folder check every command runs first in a chat (C1). Prints the result; 0 when it passed."""
    problem = folder_problem(folder)
    if problem:
        print(f"Folder check: {problem}. Build can't save in this folder, so nothing was written. Send the student "
              f"this, word for word, and stop:")
        print(NO_FOLDER)
        return 1
    print(f'Folder check passed: Build can save in this folder ({pathlib.Path(folder).resolve().name}). In Cowork, unless '
          f"build.json or discovery.json is already here, ask once: \"Is {pathlib.Path(folder).resolve().name} the "
          f'folder for this idea?"')
    return 0


def can_save_in(folder):
    """Whether the page script can write in the idea folder (meeting fix list M4): it tries, and cleans up."""
    probe = folder / f".build-save-check-{os.getpid()}"
    try:
        probe.write_text("", encoding="utf-8")
        probe.unlink()
        return True
    except OSError:
        return False
CODEX_TOOLS = ("the Codex app", "Codex in a terminal or an editor")
# The commands, each step's with the build- prefix since 0.3.4 (meeting fix list M1): a name that is unique on its own.
STEP_COMMANDS = ["/build", "/build-solution", "/build-mvbp", "/build-brief", "/build-steps", "/build-setup", "/build-make",
                 "/build-check"]
# A waiting line a 0.3.3 or earlier kit saved names a command without the prefix: it still renders, and the page and
# the status card say the prefixed form, which Claude saves next (meeting fix list M1).
OLD_COMMAND = re.compile(r"(?<![\w/.\-])/(solution|mvbp|brief|steps|setup|make|check)(?![\w\-/])")


def type_words(command, tool):
    """How the student types a command in their builder, the one place this is worded (fix list r7 B3): in Codex,
    where a slash starts Codex's own commands, "type run /x"; before the builder is known, both."""
    if tool in CODEX_TOOLS:  # quoted, as the README quotes it (fix list r8 C1)
        return f'type "run {command}"'
    if not tool:
        return f'type {command} (in Codex: type "run {command}")'
    return f"type {command}"


def in_tool_words(value, tool):
    """A line with every "type /x" in it said the way this builder takes it (type_words): the waiting line on the page
    and the status card, and the page script's own lines."""
    def say(match):
        words_ = type_words(match.group(2), tool)
        return words_[0].upper() + words_[1:] if match.group(1)[0] == "T" else words_
    value = OLD_COMMAND.sub(lambda m: "/build-" + m.group(1), value or "")
    return re.sub(r"\b([Tt]ype) (/[a-z][\w-]*)(?! \(in Codex)", say, value)


CHECK_RUNNING = "Check is running in its own chat: wait for it to finish there."


def live_ai_offer(cand):
    """Whether live is offered for a candidate's AI part, and the words for it with no lead-in (fix list r7 C7), from
    the one table (contract section 6): (True, what live would use) or (False, why it isn't offered). Claude puts these
    words after its own "3) live:" or "isn't offered for this one:", so nothing is said twice; it invents nothing."""
    row = LIVE_AI.get(cand["ai_use"], {})
    if not row.get("offered"):
        return False, f"{row.get('why', 'the table has no row for it')}."
    if cand["form"] == "extension":
        return False, "in an extension the key would end up inside it."
    if cand["risk"] != "quality":
        return False, "live is only for a quality risk, when the AI's answers are what to test."
    # The student reads one short line (fix list B10): the provider, that it is free, whether it trains on what is
    # sent, and the age rule. The model, the limits and the check before class are for teachers (README) and --kit.
    trains = ("it doesn't train on what you send" if row["trains"].startswith("no")
              else "it may train on what you send, so no real customer data")
    return True, f"a real model from {row['provider']}, free; {trains}; you must be {LIVE_AI_AGE}."


def live_ai_line(cand):
    """The printed line for a candidate's AI part: the lead-in once, then live_ai_offer's words."""
    offered, words_ = live_ai_offer(cand)
    return ("live would be: " if offered else "live isn't offered: ") + words_


def report(data, computed):
    """What the student may be told, in the page's own words, as (topic, line). Repeat these, nothing stronger."""
    lines = []

    def add(topic, line):
        lines.append((topic, line))
    s, m = data["solution"], data["mvbp"]
    words_of = computed["criteria_words"]
    if computed.get("kind"):
        add("start", f"What you're building: {computed['kind_words']}.")
    if data["start"] == "skip":  # "I don't know" gets the Discover suggestion again (contract 0.5.0, C2.4)
        fl = data.get("first_look", EMPTY_FIRST_LOOK)
        said = [(f"Answer {a['n']}", a["answer"]) for a in data["questions"]["answers"]]
        said += [("Answer 4 (the name)", fl["name"]["answer"]), ("Answer 5 (the look)", fl["look"]["answer"])]
        for which, answer in said:
            if text(answer) and only_dont_know(answer):
                add("start", f"{which} says the student doesn't know: say this, then go on: {DONT_KNOW_DISCOVER}")
    look = computed.get("first_look") or {}
    if look.get("state") == "pick":
        add("start", f"Two looks to pick from, A and B, drawn in {FIRST_LOOK_FILE} and on the page: "
                     + "; ".join(f"{o['label']}, {o['name']}" for o in look["options"]) + ".")
    elif look.get("state") == "made":
        add("start", f"First look written: {FIRST_LOOK_FILE}, and on the page: {look['name']} as a wordmark, with "
                     f"{look['visual']}" + (f" ({look['shape_words']})" if look["kind"] == "physical product" else "")
                     + ", labelled a sketch.")
    if s["pains"]:
        changed = len([p for p in s["pains"] if p["score"] != p["ai_score"]])
        add("solution", f"{plural(len(s['pains']), 'pain', 'pains')} scored"
            + (f", {plural(changed, 'score', 'scores')} changed by you." if changed else "."))
        add("solution", "Pain scores (AI's guess, to check; repeat these counts, nothing stronger):")
        for pain in s["pains"]:
            mark = f"score {pain['score']}" + ("" if pain["score"] == pain["ai_score"] else f" (AI's guess was {pain['ai_score']})")
            target = " Target." if pain["target"] else ""
            add("solution", f'  "{pain["statement"]}": {mark}. {computed["pains"][pain["id"]]["line"]}{target}')
    if s["options"]:
        rc = computed["raw_counts"]
        add("solution", f"Options: {len(s['options'])} shown side by side, from {rc['options']} raw options across {rc['forms']} forms.")
    if m["candidates"]:  # the MVBP card's counts come from here, a weak basis or none (fix list r12 A12)
        weak = [c_ for c_ in m["candidates"] if computed["candidates"].get(c_["id"], {}).get("weak")]
        add("mvbp", f"Candidates: {len(m['candidates'])} side by side, {len(weak) or 'none'} flagged as a weak basis.")
    for cand in m["candidates"]:
        if computed["candidates"].get(cand["id"], {}).get("weak"):
            add("mvbp", f'  "{cand["feature"]}": weak basis (no "did" fact or unprompted mention cited).')
    for cand in m["candidates"] if data["steps"]["mvbp"] != "done" else []:  # for the AI-mode question only (r10 C6)
        if cand["ai_part"] and cand["ai_use"]:
            add("mvbp", f'  {cand["id"]}\'s AI part ({cand["ai_use"]}): {live_ai_line(cand)}')
    if data["steps"]["mvbp"] == "running" and not text(m["locked"]["locked_on"]):
        add("mvbp", f"Launch (Session 3, when the MVBP can go live) is on {LAUNCH_DATE}. Date the success mark after it. "
                    f"A mark dated on or before it needs counting before Launch: a form other people can reach.")
    if computed["ease"] or m["pick"]["ease_flag"]:
        add("mvbp", "The page flags the pick as mainly about ease or the demo.")
    if m["pick"]["ai_mode"]:
        row = LIVE_AI.get(picked_candidate(data).get("ai_use", ""), {})
        add("mvbp", f"AI mode: {m['pick']['ai_mode']}." + (f" It adds the live AI key add-on, with {row.get('provider')}."
                                                           if m["pick"]["ai_mode"] == "live" else ""))
    if m["ask"]["rung"]:
        shown = m["ask"]["text"].strip()
        add("mvbp", f'Ask: "{shown}"{"" if shown[-1:] in ".!?" else "."} {computed["ask_strength"]}')
    if computed["viewers_warning"]:
        add("mvbp", "Viewers include friends, classmates or people close to the student. Their reactions aren't customer evidence.")
    lk = m["locked"]
    if text(lk["locked_on"]):
        add("mvbp", f'Success mark, locked on {lk["locked_on"]}: {lk["threshold"]} of the {lk["out_of"]} people who see it '
                    f'{lk["metric"]}, by {lk["date"]}. What is counted: {lk["act"]}.')
        if m["count_before_launch"]:
            add("mvbp", f"The mark's date is on or before Launch ({LAUNCH_DATE}), so counting starts now, through a form other "
                        f"people can reach (the counting add-on).")
    # The limits, read back as what the check does (fix list r12 A7, A12): printed at every brief save and at the lock,
    # so the approval shows "the check types 79, 80 and 81 into a box" and a price on a button reads wrong before it locks.
    if data["steps"]["brief"] == "running" or (data["steps"]["brief"] == "done" and data["steps"]["build_steps"] == "not_run"):
        limited = [x for x in data["brief"]["criteria"] if x.get("limits")]
        if limited:
            add("brief", "Limits, as the check will use them (read each to the student at the approval):")
            for x in limited:
                add("brief", f"  {test_name(x['id'])}: " + "; ".join(limit_words(x)) + ".")
        elif data["brief"]["criteria"]:
            add("brief", "Limits: none declared, so the check tries no value on either side.")
    if data["steps"]["make"] == "done":  # the Make card's counts (fix list r12 A3: Make reads no later list for them)
        built = len([x for x in data["make"]["steps"] if x["state"] == "done"])
        parked = len([x for x in data["later"] if x["from"] == "make"])
        add("make", f"Make: {built} of {len(data['build_steps']['list'])} steps built, each checked and saved; "
                    f"{plural(parked, 'idea', 'ideas')} from Make on the later list.")
    kit = computed.get("kit") or {}
    if kit.get("name"):
        add("kit", f"Run kit (picked from what your MVBP is, how its AI part works and your mark's date): {kit_words(kit)}")
    if computed["coverage"] and data["build_steps"]["list"]:
        add("steps", "Criteria and the build steps that serve them:")
        for cid, ns in computed["coverage"].items():
            add("steps", f"  {words_of.get(cid, cid)}: step{'s' if len(ns) != 1 else ''} {', '.join(map(str, ns)) or 'none'}.")
    rep = computed.get("repo")
    if rep and rep["own_repo"]:
        add("setup", "git says: product/ keeps its own save history, the idea folder is outside git, and .gitignore "
                     f"covers .env files from {rep['gitignore_from'] or 'no save yet'}.")
    eyes = computed.get("eyes") or {}
    ey = data["setup"]["eyes"]
    if is_int(data["setup"]["port"]):
        add("setup", f"The app runs on {eyes.get('seen_at')}: another app holds the kit's own port.")
    if ey["state"] == "passed":
        # After an eyes check done again, Claude read Build's own eyes page, never the hello screen (fix list r10 C5).
        read = "the eyes check page" if data["setup"].get("rechecks") else "the hello screen"
        add("setup", f"Eyes check passed: Claude read {read} itself, with {eyes.get('used_words')}. Every result "
                     f"from now on is Claude's own look.")
    elif ey["state"] == "failed":
        add("setup", f"Eyes check failed with {eyes.get('standard_words')}"
            + (f" and {eyes.get('fallback_words')}" if eyes.get("fallback") != STUDENT_REPORT else "")
            + ": the student reports what the screen shows, and the page says so.")
    if data["setup"]["phone"]["state"]:
        add("setup", "Phone check recorded, student-reported: no tool can see a phone's screen.")
    if computed["check"]:
        ch = computed["check"]
        total = len(ch["passed"]) + len(ch["failed"])
        add("check", f"Check round {ch['round']}: {len(ch['passed']) or 'none'} of {plural(total, 'criterion', 'criteria')} passed.")
        for cid in ch["failed"]:
            add("check", f"  Failed: {words_of.get(cid, cid)}" + (f" Seen: {ends(ch['seen'][cid])}" if ch.get("seen", {}).get(cid) else ""))
        for cid, limit, offered in ch.get("no_box", []):
            add("check", f"  No box to type {limit} into, for {test_name(cid)}; the screen offers: {ends(offered)} That is a gap "
                         f"in the brief: only a redo of the criteria (--redo criteria, after the student's yes) changes it.")
        if ch["accepted"] or ch.get("unlabelled"):
            add("check", "The check also noticed, outside the tests:")
        for tried in ch["accepted"]:
            add("check", f"  The app accepted bad input: {tried}")
        for item in ch.get("unlabelled", []):
            add("check", f"  A sample fact without its sample label: {item}")
        if ch["secrets"]:
            add("check", f"  A secret was found in tracked files: {'; '.join(ch['secrets'])}.")
        if ch["packages"]:
            add("check", f"  A package doesn't exist: {'; '.join(ch['packages'])}.")
        if ch["not_allowed"]:
            add("check", f"  A library not allowed in Session 2: {'; '.join(ch['not_allowed'])}.")
    for redo in computed.get("redos", []):
        add("redo", f"Redo on {redo['on']}: the approved {redo['replaced']} were replaced; the old ones are kept next to build.json.")
    if computed["referral"] in REFERRAL_SENTENCES and not any(
            data["steps"][key] == "done" for key in computed.get("cards", {})
            if not (key == "check" and data["check"]["checker"] == "new chat")):
        # Printed once (fix list r11 C2): on its own only until a done card carries it (below).
        add("referral", f"Referral: {REFERRAL_SENTENCES[computed['referral']]}")
    if computed["topline"]:
        add("top", f"Top line on the page: {computed['topline']}")
    disc = computed["discovery"]
    if disc and disc["changed"]:
        add("discover", f"Your Discover page changed after Build read it (now updated {disc['updated']}).")
    if data["check"]["next"] == "recheck":
        add("check", "Check next: a recheck of every criterion, with no fix (the student's report was unclear).")
    for key, title in computed.get("cards", {}).items():
        if key == "check" and data["check"]["checker"] == "new chat":
            continue  # the checker chat shows its own card when it finishes: the builder's card is Make's (fix list C6)
        add("cards", f"{CARD_TITLE}{title}")  # on the skip path its line 2 goes under it at the print (cards_paired)
        if computed["referral"] in REFERRAL_SENTENCES and data["steps"][key] == "done":
            # With every done title of a referral, so a new chat copies it, never rewords it (fix list r9 C6).
            add("cards", f"Referral for the {CARD_NAMES[key]} card: {REFERRAL_SENTENCES[computed['referral']]}")
    return lines


CHECK_TOPICS = ("check",)


def cited_scope(folder):
    """What the MVBP's candidates can cite (fix list r8 B5): the assumptions, groups and problems the target pain stands
    on, and those the picked option, its restated parts and needs already cite, read from build.json beside
    discovery.json. None when build.json can't say."""
    d = read_json(folder / "build.json")
    try:
        s = d["solution"]
        refs = [r for p in s["pains"] if p.get("target") for r in p.get("bases", [])]
        refs += [r for part in s["restate"].values() for r in part.get("evidence", [])]
        refs += [n.get("source") for n in s["needs"]]
        picked = next((o for o in s["options"] if o.get("id") == s["pick"]["option"]), None)
        if picked is not None:
            refs += [r for c in picked["criteria"].values() for r in c.get("evidence", [])]
    except (TypeError, KeyError, AttributeError):
        return None
    scope = {"assumption": set(), "group": set(), "problem": set(), "interview": set(),
             # what --show already prints word for word (the restated parts, the needs, the picked option): never twice
             "shown": {json.dumps(r, sort_keys=True, ensure_ascii=False) for r in refs if isinstance(r, dict) and r.get("quote")}}
    for ref in refs:
        if isinstance(ref, dict) and ref.get("from") in ("assumption", "web"):
            scope["assumption"].add(ref.get("assumption"))
        elif isinstance(ref, dict) and ref.get("from") in ("group", "problem"):
            scope[ref["from"]].add(ref.get(ref["from"]))
        elif isinstance(ref, dict) and ref.get("from") in ("interview", "raised"):
            scope["interview"].add(ref.get("interview"))
    return scope


def print_counts(path, cited=False):
    """--counts: the student's own idea, then the interview counts for every pain discovery.json holds. Writes
    nothing. --cited (/build-mvbp in a new chat): only the citations the candidates can use, those of the target pain
    and the picked option, with no pain counts (fix list r8 B5)."""
    disc = read_discovery(path.resolve().parent) if path.name == "discovery.json" else None
    if disc is None:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError) as error:
            print(f"Could not read {path}: {error}")
            return 1
        if not (isinstance(raw, dict) and isinstance(raw.get("assumptions"), list)):
            print(f"{path} can't be read as Discover data.")
            return 1
        disc = Discovery(raw)
    scope = cited_scope(path.resolve().parent) if cited else None
    if cited and scope is not None:
        return print_cited(disc, scope)
    sentence = disc.idea.get("sentence") if isinstance(disc.idea.get("sentence"), str) else ""
    if text(sentence):  # fix list C6: /build-solution needs the student's own idea as an option, with no other read
        print(f'The student\'s own idea, word for word (left out until the raw options are written): "{sentence.strip()}"')
        print()
    print("Counts for each possible pain (use these as the reason for each score; nothing stronger):")
    for aid, a in disc.assumptions.items():
        if a.get("kind") == "problem":
            line = basis_counts({"from": "assumption", "assumption": aid}, disc)["line"]
            print(f'  assumption {aid} "{a.get("statement", "")}": {line}')
    for pid, p in disc.problems.items():
        line = basis_counts({"from": "problem", "problem": pid}, disc)["line"] + " " + PROBLEM_NOTE
        print(f'  problem {pid} "{p.get("statement", "")}"{" (picked)" if p.get("picked") else ""}: {line}')
    for gid, g in disc.groups.items():
        if g["kind"] == "new problem":
            line = basis_counts({"from": "group", "group": gid}, disc)["line"]
            print(f'  group {gid} "{g["about"]}": {line}')
    today = [(aid, a) for aid, a in disc.assumptions.items() if a.get("kind") == "today"]
    if today:
        print("Context, never a pain (what people do today, the workaround):")
        for aid, a in today:
            line = basis_counts({"from": "assumption", "assumption": aid}, disc)["line"]
            print(f'  assumption {aid} "{a.get("statement", "")}": {line}')
    print()
    print("Evidence you can cite, one citation per line (copy it whole; the quotes are word for word):")
    for aid, a in disc.assumptions.items():
        flags = ", riskiest" if a.get("riskiest") else ""
        print(f'  {json.dumps({"from": "assumption", "assumption": aid})}  kind {a.get("kind")}{flags}: {a.get("statement", "")}')
    for part in IDEA_PARTS:
        if text(disc.idea.get(part)):
            print(f'  {json.dumps({"from": "idea", "part": part})}: {disc.idea[part]}')
    for interview in disc.interviews:
        for fact in disc.facts(interview["id"]):
            if isinstance(fact.get("quote"), str):
                ref = {"from": "interview", "interview": interview["id"], "quote": fact["quote"]}
                print(f'  {json.dumps(ref, ensure_ascii=False)}  {fact.get("kind")}, {fact.get("side")}, on {fact.get("assumption")}')
        for finding in interview.get("new_findings", []) or []:
            if isinstance(finding, dict) and isinstance(finding.get("quote"), str):
                ref = {"from": "raised", "interview": interview["id"], "quote": finding["quote"]}
                print(f'  {json.dumps(ref, ensure_ascii=False)}  raised on their own, {finding.get("kind")}, group {finding.get("group")}')
    for gid in disc.groups:
        print(f'  {json.dumps({"from": "group", "group": gid})}')
    for aid, items in disc.results.items():
        for item in items:
            if item.get("result") == "counts" and item.get("side") in ("for", "against") and isinstance(item.get("quote"), str):
                ref = {"from": "web", "assumption": aid, "quote": item["quote"]}
                print(f'  {json.dumps(ref, ensure_ascii=False)}  counted {item["side"]}')
    for pid, problem in disc.problems.items():
        print(f'  {json.dumps({"from": "problem", "problem": pid})}')
        for item in problem.get("items", []) or []:
            if isinstance(item, dict) and item.get("result") == "counts" and isinstance(item.get("quote"), str):
                ref = {"from": "problem", "problem": pid, "quote": item["quote"]}
                print(f'  {json.dumps(ref, ensure_ascii=False)}  counted {item.get("side")}')
    return 0


def print_cited(disc, scope):
    """--counts --cited: the citation lines tied to the target pain and the picked option (cited_scope), less those
    --show already prints word for word."""
    facts_on = scope["assumption"]

    def say(line):  # a cited line --show already holds is left out
        found = re.search(r"(\{.*?\})  ", line)
        try:
            ref = json.loads(found.group(1)) if found else None
        except ValueError:
            ref = None
        if not (isinstance(ref, dict) and json.dumps(ref, sort_keys=True, ensure_ascii=False) in scope["shown"]):
            print(line)
    say("Evidence the candidates can cite, one citation per line (copy it whole; the quotes are word for word):")
    for aid, a in disc.assumptions.items():
        if aid in facts_on:
            flags = ", riskiest" if a.get("riskiest") else ""
            say(f'  {json.dumps({"from": "assumption", "assumption": aid})}  kind {a.get("kind")}{flags}: {a.get("statement", "")}')
    for interview in disc.interviews:
        for fact in disc.facts(interview["id"]):
            if isinstance(fact.get("quote"), str) and fact.get("assumption") in facts_on:
                ref = {"from": "interview", "interview": interview["id"], "quote": fact["quote"]}
                say(f'  {json.dumps(ref, ensure_ascii=False)}  {fact.get("kind")}, {fact.get("side")}, on {fact.get("assumption")}')
        for finding in interview.get("new_findings", []) or []:
            if isinstance(finding, dict) and isinstance(finding.get("quote"), str) and finding.get("group") in scope["group"]:
                ref = {"from": "raised", "interview": interview["id"], "quote": finding["quote"]}
                say(f'  {json.dumps(ref, ensure_ascii=False)}  raised on their own, {finding.get("kind")}, group {finding.get("group")}')
    for gid in disc.groups:
        if gid in scope["group"]:
            say(f'  {json.dumps({"from": "group", "group": gid})}')
    for aid, items in disc.results.items():
        for item in items:
            if (aid in facts_on and item.get("result") == "counts" and item.get("side") in ("for", "against")
                    and isinstance(item.get("quote"), str)):
                ref = {"from": "web", "assumption": aid, "quote": item["quote"]}
                say(f'  {json.dumps(ref, ensure_ascii=False)}  counted {item["side"]}')
    for pid, problem in disc.problems.items():
        if pid not in scope["problem"]:
            continue
        say(f'  {json.dumps({"from": "problem", "problem": pid})}')
        for item in problem.get("items", []) or []:
            if isinstance(item, dict) and item.get("result") == "counts" and isinstance(item.get("quote"), str):
                ref = {"from": "problem", "problem": pid, "quote": item["quote"]}
                say(f'  {json.dumps(ref, ensure_ascii=False)}  counted {item.get("side")}')
    return 0


def load_json_file(source):
    try:
        return json.loads(source.read_text(encoding="utf-8")), ""
    except (OSError, ValueError, RecursionError) as error:
        return None, str(error)


def for_check(source):
    """--for-check: the few fields /build-check may read, so the check never sees what the builder claimed."""
    try:
        d = json.loads(source.read_text(encoding="utf-8"))
        pick = picked_option(d)
        kit = d["build_steps"]["kit"]
        eyes = d["setup"]["eyes"]
        port = d["setup"].get("port")
        # No builder status (fix list C17): only Check's own state, and whether a new round can start (Make done and
        # every fix for the last round done), never Make's steps, fixes or counters.
        last = d["check"]["rounds"][-1]["n"] if d["check"]["rounds"] else None
        ready = d["steps"]["make"] == "done" and all(f["state"] == "done" for f in d["make"]["fixes"] if f["round"] == last)
        if d["check"]["rounds"] and d["steps"]["check"] == "running" and d["check"]["next"] == "" and round_gaps(d["check"]["rounds"][-1]):
            ready = False  # the what-to-fix stop is open: the student's answer comes first (fix list r7 C4)
        # A round --check-start began and --record hasn't recorded (fix list r9 C1): it is running, so none can start.
        running = d["steps"]["check"] == "running" and (source.resolve().parent / "build-work" /
                                                         f"check-{len(d['check']['rounds']) + 1}-start.json").is_file()
        ready = ready and not running
        # How the app runs, for the checker (fix list r7 C2): each approved step's check from the lock, with no tick
        # and no status, so the checker never reads STEPS.md or the history's diffs.
        lock = read_json(source.resolve().parent / LOCK_FILE)
        steps = ((lock or {}).get("checks") or {}).get("steps") if isinstance(lock, dict) else None
        steps = [x for x in (steps or []) if isinstance(x, dict)]
        # A step that serves no criterion (the hello screen) is replaced by the first later step that puts something on
        # screen, so its check no longer applies to the finished app (fix list r8 E5): the checker never sees it.
        checks = [{"step": x["n"], "check": x["check"]} for i, x in enumerate(steps)
                  if x.get("criteria") or not any(y.get("on_screen") for y in steps[i + 1:])]
        print(one_part_a_line({
            "check": d["steps"]["check"], "a_round_can_start": ready, "a_round_is_running": running,
            "waiting_on_student": d["waiting_on_student"],
            "checker": d["check"].get("checker", ""),
            "decision": d["check"]["decision"], "next": d["check"].get("next", ""), "rounds": len(d["check"]["rounds"]),
            "form": pick.get("form", ""), "needs_large_data": pick.get("needs_large_data", False), "kit": kit,
            "runs": [{"what": w, "command": cmd, "port": at} for w, cmd, at in kit_runs(kit["name"], kit["addons"], port)],
            "seen_at": seen_at(kit["name"], port) if kit["name"] in KITS else "",
            # Only whether the eyes check passed (fix list r10 C1): the builder's own eyes and tool may be ones this chat
            # doesn't have; the checker looks with the first it has (checker-look.md).
            "eyes": {"state": eyes["state"]},
            "step_checks": checks,
        }))
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as error:
        print(f"Could not read the fields /build-check may see from {source}: {error}")
        return 1


def show_parts(source, spec):
    """--show: print the named parts of build.json (a.b,c), so a skill reads only what it needs."""
    d, error = load_json_file(source)
    if d is None:
        print(f"Could not read {source}: {error}")
        return 1
    out = {}
    if not isinstance(d, dict):
        print(f"{source} isn't build data.")
        return 1
    # The picked parts by name, so a skill reads one option, one candidate and one pain, never the whole file (fix
    # list D: what a command reads is counted at its real size).
    picked = {"solution.picked_option": lambda: next((o for o in d["solution"]["options"]
                                                      if o.get("id") == d["solution"]["pick"]["option"]), None),
              "solution.target_pain": lambda: next((p for p in d["solution"]["pains"] if p.get("target")), None),
              "mvbp.picked_candidate": lambda: next((x for x in d["mvbp"]["candidates"]
                                                     if x.get("id") == d["mvbp"]["pick"]["candidate"]), None),
              # The waiting line in this builder's words (fix list r7 B3), for the status card, as the page shows it.
              "waiting_words": lambda: in_tool_words(d["waiting_on_student"], d["setup"]["tool"]),
              "check.last_gaps": lambda: last_gaps(d)}
    for name in [x.strip() for x in spec.split(",") if x.strip()]:
        if name in picked:
            try:
                out[name] = picked[name]()
            except (KeyError, TypeError, AttributeError):
                out[name] = None
            continue
        value = d
        for key in name.split("."):
            if isinstance(value, dict) and key in value:
                value = value[key]
            elif name in ADDED_PARTS:  # a file an earlier 0.3 kit wrote: the part added since is empty
                value = ADDED_PARTS[name]
                break
            else:
                print(f'build.json has no part "{name}". Parts are top-level names, dotted paths such as solution.pick, '
                      f'or {", ".join(picked)}.')
                return 1
        # A section still as the starting file holds it says so in place of its empty fields (fix list r9 A5, weight by
        # structure): its shape is in the step's data file, and the save script loads build.json for the changes.
        out[name] = AS_STARTING if name in STARTING and value == STARTING[name] else value
        if name == "make" and isinstance(value, dict) and value != STARTING["make"]:
            out[name] = compact_make(value)
        # Setup's recorded actions by id (fix list r12 A9, weight by structure): a chat that picks Setup up after a
        # restart needs which are done, never their whys, which the save script keeps as build.json holds them.
        if name == "setup" and isinstance(value, dict) and isinstance(value.get("actions"), list) and value.get("actions"):
            out[name] = dict(value, actions=[a.get("id") if isinstance(a, dict) else a for a in value["actions"]])
    print(one_part_a_line(out))
    return 0


def compact_make(make):
    """Make as a chat reads it back (fix list r10 A7, weight by structure): a step or fix that is done or cut as where it
    is, its state and its commit, since nothing in it changes again (the save script loads build.json for the changes);
    the one running, stopped or waiting in full."""
    out = json.loads(json.dumps(make))
    for part in ("steps", "fixes"):
        out[part] = [{k: x[k] for k in ("n", "round", "kind", "gap", "state", "commit") if k in x}
                     if isinstance(x, dict) and x.get("state") in ("done", "cut") else x for x in out.get(part) or []]
    return out


AS_STARTING = "as the starting file has it (nothing saved in it yet)"


def one_part_a_line(out):
    """A JSON object with each part on one line (fix list r8 B5): the same content as an indented dump, without the
    whitespace a command would read back as weight."""
    return "{\n" + ",\n".join(json.dumps(k, ensure_ascii=False) + ": " + json.dumps(v, ensure_ascii=False)
                               for k, v in out.items()) + "\n}"


def env_lines(row):
    return "\n".join(f"{name}=" for name in row["env"])


def npx_server(args):
    """How a browser tool's server starts on this laptop, in one place (fix list r12 A4): npx, or on Windows cmd /c npx,
    since npx is a .cmd file there that a tool can't start by itself. Every config and line --kit prints takes it from
    here (Cursor's .cursor/mcp.json, Codex's line and settings, Claude Code's line). Returns (command, args)."""
    return ("cmd", ["/c", "npx", *args]) if on_windows() else ("npx", list(args))


def mcp_json(name, package, extra=()):
    command, args = npx_server(["-y", package, *extra])
    return json.dumps({"mcpServers": {name: {"command": command, "args": args}}})


def codex_server_lines(which, plain_name, server, args, tool, same_as=""):
    """The exact way to add a browser tool to Codex (fix list r7 C12): the line for macOS and Linux, the Windows line
    (cmd /c, since npx is a .cmd file there), and the settings lines for when the codex command isn't found, all as
    one saved stop."""
    command, full = npx_server(args)  # one form, from one place (fix list r12 A4)
    unix = windows = f"codex mcp add {server} -- {' '.join([command] + full)}"
    toml_unix = toml_windows = [f"[mcp_servers.{server}]", f"command = {json.dumps(command)}", f"args = {json.dumps(full)}"]
    # Restarting Codex, spelled out for each Codex (fix list r9 C6): the app, or Codex in a terminal or an editor.
    restart = ("quits the Codex app fully (Quit in its menu, not only the window) and opens it again in this folder"
               if tool == "the Codex app" else
               "ends Codex (type /quit, or press Ctrl+C twice) and starts it again in this folder with codex (in an "
               "editor: reload the window)")
    # Only this laptop's lines (fix list r10 A3): the page script runs on the student's own laptop, so it knows whether
    # that is Windows, and prints that system's line and settings, never the other's.
    head = (f"{which} for Codex: save the stop first (waiting_on_student \"Add {plain_name} to Codex, then "
            f"{type_words('/build-setup', tool)}.\"), then the student runs this in their own terminal"
            + (" (Command Prompt)" if on_windows() else "") + f" (it changes their Codex settings), {restart}, and "
            f"{type_words('/build-setup', tool).replace('type', 'types', 1)}:")
    missing = "If the terminal says codex isn't found, the student adds three lines to Codex's settings file, then restarts Codex as above. "
    if same_as:  # the other Codex tool, added the same way as the one --kit printed above: only what differs
        return [f"{which} for Codex: the same steps as for {same_as} above (save the stop first, with waiting_on_student "
                f"\"Add {plain_name} to Codex, then {type_words('/build-setup', tool)}.\"; the student's own terminal; Codex "
                f"ended and started again), with this line:", f"  {windows if on_windows() else unix}",
                "If codex isn't found, these three lines go in the same settings file instead:"] \
            + ["    " + x for x in (toml_windows if on_windows() else toml_unix)]
    if on_windows():
        return [head, f"  {windows}", missing + "In Command Prompt run mkdir \"%USERPROFILE%\\.codex\", then notepad "
                "\"%USERPROFILE%\\.codex\\config.toml\" (Notepad offers to make the file), add these three lines at its end "
                "and save:"] + ["    " + x for x in toml_windows]
    return [head, f"  {unix}", missing + "Paste this one line in Terminal (it makes the hidden .codex folder too, which "
            "Finder can't):",
            "    mkdir -p ~/.codex && printf '%s\\n' " + " ".join("'" + x + "'" for x in toml_unix) + " >> ~/.codex/config.toml"]


def eyes_setup_lines(name, tool, which, same_as=""):
    """The exact way to set up a browser tool for this builder (fix list A5): nothing for the built-in browsers or
    the plugin's own Playwright MCP, the exact config text otherwise, done as a saved stop."""
    extension = ["--categoryExtensions"] if name == "Extension" else []
    if which == "Cursor's browser":
        # A step that closes the chat is a saved stop first (fix list C5).
        return ["Cursor's browser: first open https://example.com with it and read its heading. If the agent says it has "
                "no browser, save the stop first (waiting_on_student \"Turn Browser Automation off and on again in Cursor's "
                "settings, quit Cursor fully, open it again in this folder and type /build-setup.\"), then tell the student: in "
                "Cursor's settings, turn Browser Automation off and on again, quit Cursor fully (Quit in its menu, not only "
                "the window), open it again in this folder and type /build-setup."]
    if which in ("the Browser pane", "the Codex app's browser", STUDENT_REPORT, ""):
        return []
    if which == "Claude in Chrome":
        lines = ["Claude in Chrome: the Claude extension in Chrome, signed in to the same account (Pro or higher); /chrome "
                 "shows Status: Enabled."]
        if tool == "Claude Code in a terminal":
            lines.append("In a terminal, Claude Code needs to start again with claude --chrome. Save the stop first "
                         "(waiting_on_student \"Start Claude Code again in this folder with claude --chrome, then type "
                         "/build-setup.\"), then tell the student: type /exit, then claude --chrome in this same folder (add "
                         "--plugin-dir and the same folder as before if they used it), then /build-setup.")
        return lines
    if which == "Playwright MCP":
        if SHIPPED_EYES.get(tool) == "Playwright MCP":
            # Windows terminal eyes (fix list B9, Nayan's call): .mcp.json stays npx, which runs on macOS, Linux and WSL.
            return [f"Playwright MCP ships inside the plugin ({PLAYWRIGHT_MCP}, in its .mcp.json): it loaded with Build. "
                    f"Nothing to install and no restart. The first time, ask for the playwright tools by name.",
                    "On native Windows (Command Prompt or PowerShell, not WSL) it may not start: if its tools aren't there "
                    "or it says Connection closed, write that in standard_failed and use the fallback, Claude in Chrome, "
                    "as its saved stop below."]
        if tool == "Cursor":
            return ["Playwright MCP for Cursor: write this file in the idea folder as .cursor/mcp.json (this folder only):",
                    "  " + mcp_json("playwright", PLAYWRIGHT_MCP),
                    "Then save the stop (waiting_on_student \"Turn on the playwright tool in Cursor, then say when it's on.\") "
                    "and ask the student to turn it on when Cursor offers it, or in Cursor's settings, under its tools."]
        if tool in CODEX_TOOLS:
            return codex_server_lines("Playwright MCP", "the playwright tool", "playwright", ["-y", PLAYWRIGHT_MCP], tool, same_as)
        return ["Playwright MCP for this tool: add one server the way the tool adds them, with this config, as a saved stop:",
                "  " + mcp_json("playwright", PLAYWRIGHT_MCP)]
    if which == "Chrome DevTools MCP":
        args = " ".join([DEVTOOLS_MCP] + extension)
        if tool in CODEX_TOOLS:
            return codex_server_lines("Chrome DevTools MCP", "the Chrome DevTools tool", "chrome-devtools",
                                      ["-y", DEVTOOLS_MCP] + extension, tool, same_as)
        if tool == "Cursor":
            return ["Chrome DevTools MCP for Cursor: write this file in the idea folder as .cursor/mcp.json (this folder only):",
                    "  " + mcp_json("chrome-devtools", DEVTOOLS_MCP, extension),
                    "Then save the stop and ask the student to turn it on when Cursor offers it, or in Cursor's settings."]
        if tool in ("the Code tab", "Claude Code in a terminal"):
            return ["Chrome DevTools MCP for Claude Code: save the stop first (waiting_on_student \"Add the Chrome DevTools "
                    "tool, then start Claude again and type /build-setup.\"), then the student runs this in their own terminal:",
                    "  claude mcp add --scope user chrome-devtools -- " + " ".join([npx_server([DEVTOOLS_MCP] + extension)[0]]
                                                                                   + npx_server([DEVTOOLS_MCP] + extension)[1]),
                    "Then: type /exit, start Claude Code again in this folder the same way as before (with --plugin-dir if "
                    "it was used), adding --continue; in the Code tab, open a new session in this folder. Then type /build-setup."]
        return ["Chrome DevTools MCP for this tool: add one server the way the tool adds them, with this config, as a "
                "saved stop:", "  " + mcp_json("chrome-devtools", DEVTOOLS_MCP, extension)]
    return []


def powershell_form(command):
    """A command in PowerShell's words (fix list r7 B4): npx.cmd and npm.cmd, since PowerShell's default policy blocks
    npx.ps1 and npm.ps1, and no && (PowerShell 5.1 has none): each command after the first runs only if the one before
    it worked."""
    parts = [re.sub(r"^(npx|npm)\b", r"\1.cmd", part.strip()) for part in command.split("&&")]
    out = parts[0]
    for part in parts[1:]:
        out = f"{out}; if ($LASTEXITCODE -eq 0) {{ {part} }}"
    return out


# The builders whose shell on Windows is PowerShell (shared/windows.md): Cursor and Codex. The Code tab and Claude Code
# run Git Bash there.
POWERSHELL_TOOLS = ("Cursor", "the Codex app", "Codex in a terminal or an editor")


def on_windows():
    """Whether the page script runs on Windows: it runs on the student's own laptop, in the builder's shell (Python
    from python.org, in Git Bash, PowerShell or Command Prompt alike; WSL is Linux)."""
    return sys.platform.startswith("win")


def shell_line(d, command):
    """A command line the page script prints for Claude to run (fix list r10 A5): in PowerShell's form on Windows for a
    builder whose shell is PowerShell, so it runs as printed; otherwise as written."""
    tool = ((d.get("setup") or {}).get("tool") or "") if isinstance(d, dict) else ""
    return powershell_form(command) if on_windows() and tool in POWERSHELL_TOOLS else command


def expo_create_lines():
    """Expo's create line in bash and in PowerShell, both from EXPO_CREATE (CREATE_EXPO and EXPO_SDK): --kit prints
    them, so no file carries its own copy of the pins (fix list r7 A6)."""
    values = [(v, "<name>" if v.endswith("NAME") else "<email>") for v in GIT_NAME_VARS]
    bash = " ".join(f'{k}="{v}"' for k, v in values) + " " + EXPO_CREATE
    ps = "; ".join(f'$env:{k}="{v}"' for k, v in values) + "; " + powershell_form(EXPO_CREATE)
    return bash, ps


def print_eyes(d, name, tool, fallback_only=False, tool_set_up=False):
    """The eyes for this builder: the standard's way to set it up, and the fallback's once the standard's failure is
    saved (fix list r10 A3: a run reads the fallback's lines only on the branch that needs them). fallback_only: --kit
    eyes in a first Setup, read in the chat where --kit just printed the standard's way (fix list r11 A3): the fallback
    alone, and for Codex, whose two tools are added the same way, only what differs."""
    standard, fallback = eyes_for(name, tool)
    failed = text(d["setup"]["eyes"]["standard_failed"])
    if fallback_only and failed and tool in CODEX_TOOLS and {standard, fallback} == {"Playwright MCP", "Chrome DevTools MCP"}:
        for line in eyes_setup_lines(name, tool, fallback, same_as=standard):
            print("  " + line)
        return
    print(f"Eyes for {tool}: the standard is {standard}; the fallback is {fallback}.")
    # The eyes again with the same builder (a port move, eyes that stopped or work again): its tool is set up already,
    # so its way to set it up is never printed again (fix list r12 A10); the fallback's is, once the standard failed.
    for line in eyes_setup_lines(name, tool, fallback if failed else standard) if failed or not tool_set_up else []:
        print("  " + line)
    if not failed and eyes_setup_lines(name, tool, fallback):
        print(f"  If the standard fails: save standard_failed first, then run --kit eyes for the way to set up {fallback}.")


def folder_of_build(source):
    return pathlib.Path(source).resolve().parent


def print_kit(source, part=""):
    """--kit: the run kit the tree picks, its facts, build step 1, the eyes, the live AI lines and run setup's actions.
    --kit eyes: only what the eyes again need (fix list r9 A5, weight by structure): how it runs, the eyes and the eyes
    actions. Writes nothing."""
    d, error = load_json_file(source)
    if d is None:
        print(f"Could not read {source}: {error}")
        return 1
    c = Check()
    shape(c, d, SCHEMA, "build.json")
    if c.problems:
        print("build.json doesn't have the right shape yet, so the kit can't be picked. Rebuild the page to see why.")
        return 1
    name, addons = tree_kit(d)
    if not name:
        print("The run kit is picked once MVBP's candidate is picked and its mark is locked. Nothing to pick yet.")
        return 1
    kit = KITS[name]
    port = d["setup"]["port"]
    tool = d["setup"]["tool"]
    if part == "eyes":
        if tool in ("", "Cowork"):
            print("The builder tool isn't saved (setup.tool), or it is Cowork: save it first, with --eyes-recheck.")
            return 1
        # In a first Setup nothing was cleared (fix list r11 A7): --kit eyes is read there only for the fallback's way to
        # look, under its own heading, with no list of actions to add back (Setup's own list from --kit stands).
        again = d["setup"]["rechecks"] > 0
        print(f"The eyes again, for the {name} kit:" if again else
              f"The other way to look, now that the first way failed, for the {name} kit:")
        for what, cmd, at in kit_runs(name, addons, port) if again else []:
            print(f"  Runs: {what}, with `{cmd}` from the idea folder, seen at http://localhost:{at}.")
        note = read_eyes_note(folder_of_build(source)) or {}
        print_eyes(d, name, tool, fallback_only=not again, tool_set_up=again and "eyes-tool" not in note.get("again", ["eyes-tool"]))
        if not again:
            print("Setup's actions stay as --kit listed them: add each once, in that order, as it is done.")
        return 0
    print("Run kit, picked by the tree:" if d["steps"]["build_steps"] == "done" else
          "Run kit, picked by the tree from the picked candidate's form, the AI mode and the locked mark's date:")
    print(f"  Kit: {name}, for {kit['for']} (the MVBP is a {picked_candidate(d).get('form')}).")
    print(f"  Add-ons: {', '.join(addons) if addons else 'none'}.")
    if part == "steps":  # what /build-steps copies (fix list r9 A5): how it runs, the kit line and build step 1
        for what, cmd, at in kit_runs(name, addons, port):
            print(f"  Runs: {what}, seen at http://localhost:{at}.")
        print(f"  Launch (Session 3) is on {LAUNCH_DATE}.")
        print(f"  Stack (the page script writes it into build_steps.stack at the next save): {stack_sentence(d)}")
        print("Copy into build_steps.kit, whole:")
        print("  " + json.dumps({"name": name, "addons": addons}, ensure_ascii=False))
        print("Build step 1, whole, plus check_minutes (1) and done (false):")
        print("  " + json.dumps(hello_step(name), ensure_ascii=False))
        return 0
    print(f"  Needs: {kit['needs']}" + (f"; the AI server needs Node {ENV_FILE_NODE} or later (node --version), for "
                                         f"--env-file-if-exists" if "Live AI key" in addons else "") + ".")
    for what, cmd, at in kit_runs(name, addons, port):
        print(f"  Runs: {what}, with `{cmd}` from the idea folder, seen at http://localhost:{at}.")
    if not kit_runs(name, addons, port):
        print("  Runs: load product/ unpacked in chrome://extensions (Developer mode on); it is seen inside Chrome.")
    if name == "Phone app":
        bash, ps = expo_create_lines()
        print(f"  Expo pins (check before class): {CREATE_EXPO}, SDK {EXPO_SDK}. Copy these lines as printed, with the "
              f"student's name and email in place of <name> and <email>:")
        # In the form this laptop's shell runs (fix list r10 A3): PowerShell for Cursor and Codex on Windows, else bash
        # (Git Bash in the Code tab and Claude Code on Windows); both while the builder isn't saved yet.
        powershell = on_windows() and tool in POWERSHELL_TOOLS
        if tool in ("", "Cowork") or not powershell:
            print(f"  Makes the app, in bash or zsh (Git Bash in the Code tab): `{bash}`")
        if tool in ("", "Cowork") or powershell:
            print(f"  Makes the app, in PowerShell (Cursor, Codex on Windows): `{ps}`")
        print(f"  Installs its packages: `{shell_line(d, EXPO_INSTALL)}`.")
    if d["steps"]["build_steps"] != "done":  # the mark's date is set by then: Setup doesn't need it
        print(f"  Launch (Session 3) is on {LAUNCH_DATE}.")
    row = LIVE_AI.get(picked_candidate(d).get("ai_use", ""), {})
    if "Live AI key" in addons and not row.get("offered"):
        print("Live AI: the picked candidate's use case (ai_use) isn't one the live AI table offers live for, so there "
              "is no provider to name. Rebuild the page to see why (rule M17).")
    elif "Live AI key" in addons:
        # What Setup's actions use of the row (fix list r12 A3, weight by structure): --eyes-start writes the model and
        # the address into server.js itself, and the card, the limits and the check before class are the README's, in
        # its teachers' section, written from the same table.
        print(f"Live AI, from the one table (checked {LIVE_AI_CHECKED}): {row['provider']}. Trains on what you send: "
              f"{row['trains']}. Only for students {LIVE_AI_AGE}.")
        print(f"  The key: {row['sign_up']}.")
        print(f"  Make product/.env holding exactly these lines, empty after the =, open it for the student, and let them "
              f"paste the key in (never in the chat):")
        for line in env_lines(row).splitlines():
            print(f"    {line}")
    if d["steps"]["build_steps"] != "done":  # once the steps are approved these are copied: Setup never reads them again
        print("Copy into build_steps.kit, whole:")
        print("  " + json.dumps({"name": name, "addons": addons}, ensure_ascii=False))
        print("Build step 1, whole, plus check_minutes (1) and done (false):")
        print("  " + json.dumps(hello_step(name), ensure_ascii=False))
    if tool in ("", "Cowork"):
        print("The builder tool isn't saved (setup.tool), or it is Cowork. Run setup needs a builder on the laptop: save "
              "setup.tool (ask which app only when you can't tell), and run --kit again for the eyes and the actions.")
        return 0
    print_eyes(d, name, tool)
    # The ids only (fix list r10 A3, weight by structure): each action's how-to and why are in the guides, and its label
    # is the page's own.
    print("Run setup's actions, in this order (setup.actions ids; each gets a one-line why):")
    for action in kit_actions(name, addons, tool):
        print(f"  {action}")
    return 0


def print_address(source):
    """--address: whose app answers at the app's address, asked by the page script itself (fix list C1). Writes
    build-work/address.json, which the eyes check needs (rule Y7). Exits 0 only when it is this product."""
    d, error = load_json_file(source)
    if d is None:
        print(f"Could not read {source}: {error}")
        return 1
    c = Check()
    shape(c, d, SCHEMA, "build.json")
    if c.problems:
        print("build.json doesn't have the right shape yet. Rebuild the page to see why.")
        return 1
    folder = source.resolve().parent
    name, port = d["build_steps"]["kit"]["name"], d["setup"]["port"]
    if name not in KITS:
        print("There is no run kit yet (build_steps.kit): /build-steps names it.")
        return 1
    if app_port(name, port) is None:
        print("The Extension kit runs inside Chrome, on no address of its own: there is nothing to check here.")
        return 0
    want = build_id(folder)
    if not want:
        print(f"There is no eyes note yet ({EYES_NOTE}), so there is no product marker to look for: run --eyes-start first.")
        return 1
    if name == "Phone app":
        print(f"Expo builds the app's first load before it answers: waiting up to {FIRST_LOAD_WAIT} seconds.", flush=True)
    seen = whose_address(name, port, want)
    address = seen_at(name, port)
    free = next_free_port(name) if seen == "another app" else None
    write_atomic(folder / ADDRESS_NOTE, json.dumps({"port": app_port(name, port), "build_id": want, "seen": seen,
                                                    "next_free": free,
                                                    "on": datetime.datetime.now().isoformat(timespec="seconds")}, indent=2) + "\n")
    if seen == "yours":
        # In a check, the round starts before anyone looks (fix list r10 C1): --check-start first, then the look.
        # While Setup runs (the first eyes check, or the eyes again after --eyes-recheck), the look is the eyes check's:
        # no check round starts until it is finished (fix list r11 C2).
        print(f"Your product answers on {address}: its page carries this build's marker. "
              + ("Look now, for the eyes check: read the heading, save it, and finish Setup. A check round starts only "
                 "after the eyes check is finished." if d["steps"]["setup"] == "running" and d["steps"]["make"] != "not_run"
                 else "Start the round with --check-start, then look." if d["steps"]["make"] == "done" else "Look now."))
        return 0
    if seen == "nothing":
        # The start words come with it (fix list r10 A2): a chat outside the Code tab gives them word for word, from
        # here, and reads no setup guide for them.
        runs = kit_runs(name, d["build_steps"]["kit"]["addons"], port)
        here = START_ON[on_windows()]
        words = (START_WORDS_TWO.format(what1=runs[0][0], command1=runs[0][1], what2=runs[1][0], command2=runs[1][1], **here)
                 if len(runs) == 2 else " ".join(START_WORDS.format(command=cmd, **here) for _, cmd, _ in runs))
        print(f"Nothing answers on {address} yet. In the Code tab, start it from .claude/launch.json and run --address "
              f"again. Elsewhere, save the wait, then say to the student, word for word: \"{words}\"")
        return 1
    if seen == "building":
        print(f"Still building: Expo's dev server is running on {address} but hasn't finished the first load after "
              f"{FIRST_LOAD_WAIT} seconds. Leave it running, wait a minute, then run --address again. Nothing is wrong yet.")
        return 1
    print(f"Another app is using this address ({address}): it isn't this product, so nobody looks at it as yours.")
    if d["steps"]["check"] == "running" and d["check"]["checker"] == "new chat":
        # The checker chat saves nothing of Setup's and moves no port (fix list r11 C1): it gets only what it can carry
        # out, in words to pass on as they are.
        back = type_words("/build-check", d["setup"]["tool"])
        print("Tell the student this, in plain words, and wait:")
        print("  \"Another app is running where yours should be. Stop that other app (press Ctrl+C in its terminal window, "
              "or stop its preview in the Code tab), start yours again, and tell me when it runs.\"")
        print(f"If the other app has to stay, this check stops here. Say: \"In the chat that built your app, ask it to move "
              f"your app to another port. Then come back here and {back}.\"")
        # The same command runs in the chat that built the app, which can move it (fix list r12 A10): the free port and
        # the one save that moves it, for that chat only.
        if free:
            print(f"Only in the chat that built the app, never the checker chat: to move it, save setup.port {free} with "
                  f"--eyes-recheck on the render line, then follow the eyes again (eyes-again.md).")
        return 1
    print("Tell the student, in plain words, and give them the choice:")
    print("  1) Stop the other app where it runs (press Ctrl+C in its terminal window, or stop its preview in the Code "
          "tab), then start this one again.")
    if free:
        print(f"  2) Or run this one on the next free port, {free}: save setup.port {free}, run --eyes-start again (before "
              f"the eyes check) or --eyes-recheck (after Setup), then start the app with the command --kit prints.")
    else:
        print(f"  2) No port from {KITS[name]['port'] + 1} to {KITS[name]['port'] + PORT_SPAN} is free either: stop the other app.")
    return 1


def git_state(product):
    """HEAD, the full status, the stash list and the HEAD history of product/, or None when it isn't a git repo (for
    --check-start and --record: a change made and put away during a round still shows)."""
    head = git_run("-C", str(product), "rev-parse", "HEAD")
    status = git_run("-C", str(product), "status", "--porcelain", "--untracked-files=all")
    stash = git_run("-C", str(product), "stash", "list", "--format=%H")
    reflog = git_run("-C", str(product), "reflog", "show", "--format=%H", "HEAD")
    if head is None or status is None or head.returncode != 0 or status.returncode != 0:
        return None
    return {"head": head.stdout.strip(), "status": status.stdout,
            "stash": stash.stdout if stash is not None and stash.returncode == 0 else "",
            "reflog": reflog.stdout if reflog is not None and reflog.returncode == 0 else ""}


# What starting over leaves in product/ (fix list r10 A4): its save history and Build's own rule files, which the new
# Build writes again in place (Build's section of AGENTS.md, CLAUDE.md, the receipt) and Setup's first save keeps (the
# .gitignore). Everything else is the old product's, and moves to the kept folder, so the new hello screen has a clean
# product/ and the old code is kept exactly as it was. No instruction file moves, so none sits in a folder below.
PRODUCT_STAYS = {".git", ".gitignore", "AGENTS.md", "CLAUDE.md", RECEIPT_FILE}


def kept_names(folder, today):
    """Starting over's names for the files it keeps (fix list r9 B3): today's, or today's with the first number none of
    them uses yet, so a second start over the same day never writes over the first (whose lock product/'s first save may
    need). "product" names the folder the old product's own files move to (fix list r10 A4)."""
    n = 1
    while True:
        tag = today if n == 1 else f"{today}-{n}"
        names = {"build.json": f"build-old-{tag}.json", "build.html": f"build-old-{tag}.html",
                 LOCK_FILE: f"build-old-{tag}-lock.json", "build-work": f"build-work-old-{tag}",
                 FIRST_LOOK_FILE: f"first-look-old-{tag}.html", "product": f"product-old-{tag}"}
        if not any((folder / name).exists() for name in names.values()):
            return names
        n += 1


def keep_old(source):
    """--keep-old: starting over (and the switch to Discover) keeps every Build file under a name no earlier start over
    used, and moves the old product's own files (all of product/ but PRODUCT_STAYS) to a kept folder of the same day,
    then --start writes new ones. Nothing is deleted."""
    folder = source.resolve().parent
    moved = []
    names = kept_names(folder, datetime.date.today().isoformat())
    product, kept = folder / "product", folder / names.pop("product")
    for old, new in names.items():
        if (folder / old).exists():
            os.replace(folder / old, folder / new)
            moved.append(f"{old} is kept as {new}")
    own = sorted(item for item in (product.iterdir() if product.is_dir() else []) if item.name not in PRODUCT_STAYS)
    if own:
        kept.mkdir()
        for item in own:
            os.replace(item, kept / item.name)
        moved.append(f"the product's own files ({', '.join(item.name for item in own[:6])}"
                     f"{', and more' if len(own) > 6 else ''}) are kept in {kept.name}, exactly as they were; product/ keeps "
                     f"its save history and Build's rule files")
    if not moved:
        print("There was nothing of Build's here to keep: --start can begin.")
        return 0
    print("Kept the earlier Build's files (nothing was deleted): " + "; ".join(moved) + ".")
    print("Now run --start. The earlier answers stay in the kept build file (" + next(
        (m.split(" is kept as ")[1] for m in moved if m.startswith("build.json ")), "none") + ").")
    return 0


def keep_history(source):
    """--keep-history: starting product/'s save history again moves its git folder next to build.json, under a name no
    earlier restart used (fix list r9 B3), where the page script reads its receipts."""
    folder = source.resolve().parent
    git_dir = folder / "product" / ".git"
    if not git_dir.is_dir():
        print("There is no save history in the product folder to keep (no product/.git). Nothing was moved.")
        return 1
    today, n = datetime.date.today().isoformat(), 1
    while (folder / (OLD_HISTORY + (today if n == 1 else f"{today}-{n}"))).exists():
        n += 1
    name = OLD_HISTORY + (today if n == 1 else f"{today}-{n}")
    os.replace(git_dir, folder / name)
    print(f"Kept product/'s old save history as {name}, next to build.json (nothing was deleted). Now start it again in "
          f"product/: git init, your name and email, and one first save of the files as they are.")
    return 0


def kept_name(folder, today, body=None):
    """The name a redo keeps the old lock under: today's, numbered when the day already has one. A kept file that holds
    exactly this body is this same redo, run again after it stopped half-way: its name is used again."""
    name, n = f"build-lock-old-{today}.json", 2
    while (folder / name).exists():
        try:
            if body is not None and (folder / name).read_text(encoding="utf-8") == body:
                return name
        except (OSError, UnicodeError):
            pass
        name, n = f"build-lock-old-{today}-{n}.json", n + 1
    return name


def starting_data(kind, folder, today, product_kind=""):
    """The starting build.json for --start: every section as data.md's starting file, the start running, and the
    product kind the student gave first (contract 0.5.0, C2.1)."""
    d = {"kit_version": KIT_VERSION, "created": today, "updated": today, "start": kind, "kind": product_kind, "mode": "",
         "steps": {key: ("running" if key == "start" else "not_run") for key in STEP_KEYS}}
    d.update(json.loads(json.dumps(STARTING)))
    d["later"] = []
    if kind == "discover":
        raw = json.loads((folder / "discovery.json").read_text(encoding="utf-8"))
        idea = raw.get("idea") if isinstance(raw.get("idea"), dict) else {}
        area = raw.get("area") if isinstance(raw.get("area"), dict) else {}
        sentence = idea.get("sentence") if text(idea.get("sentence")) else ""
        d["discovery"] = {"read_on": today, "discovery_updated": str(raw.get("updated", "")),
                          "idea": sentence or ("Area: " + str(area.get("text", "")).strip())}
        d["waiting_on_student"] = "Answer this question for your first look: what is your company called?"
        first = f"Started from the Discover page, building {KIND_WORDS[product_kind]}."
    else:
        d["waiting_on_student"] = "Answer question 1 of 5: what problem are you solving?"
        first = f"Skipped Discover, building {KIND_WORDS[product_kind]}: started from the student's answers."
    keys = (["kit_version", "created", "updated", "start", "kind", "mode", "steps", "waiting_on_student"] + list(STARTING)
            + ["later"])
    d = {k: d[k] for k in keys}
    d["log"] = [{"date": today, "step": "build", "student_decision": first}]
    return d


def refuse_now(rule, message):
    """A --lock, --redo, --eyes-start, --check-start or --record that can't be done from this state: nothing is written."""
    print("Nothing was written. Fix this and run again:")
    print(f"1. {one_line(message)} (rule {rule})")
    print(f"Rule {rule}: {REFUSALS[rule]}")
    WAY_OUT_DUE.append(rule)
    return 1


HELLO_NOTE = "The hello screen. Build adds your feature here, one step at a time."
RECHECK_NOTE = "Build's page for checking Claude's eyes again. Your product is on the main page."
RECHECK_PAGE = {"Page": "build-eyes.html", "Page + 3D model": "build-eyes.html", "Extension": "build-eyes.html",
                "Phone app": "build-eyes"}


def server_file(d):
    """product/server.js for the live AI key add-on, with the provider, model and address of the candidate's use
    case written in from the one table (contract section 6): /build-make never chooses them."""
    use = picked_candidate(d).get("ai_use", "")
    row = LIVE_AI[use]
    body = (TEMPLATE_DIR / "server.js").read_text(encoding="utf-8")
    lines = " and ".join(f"{n}=" for n in row["env"])
    for key, value in {"checked": LIVE_AI_CHECKED, "use": use, "provider": row["provider"], "model": row["model"],
                       "call": row["call"], "base_url": row["base_url"], "env": json.dumps(row["env"]),
                       "env_lines": f"{plural(len(row['env']), 'line', 'lines')}, {lines}"}.items():
        body = body.replace("{{" + key + "}}", value)
    return body


def ours(folder, rel):
    try:
        return HELLO_MARK in (folder / rel).read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return False


def new_heading(lead="Hello, your app runs:"):
    first, second = secrets.SystemRandom().sample(HELLO_WORDS, 2)
    return f"{lead} {first} {second} {secrets.randbelow(90) + 10}"


def eyes_entry(kind, page, heading):
    salt = secrets.token_hex(16)
    return {"kind": kind, "page": page, "salt": salt, "hash": digest(salt + heading_key(heading)),
            "made_on": datetime.date.today().isoformat()}


def launch_file(d, folder, name, addons, port):
    """.claude/launch.json for the Code tab, keeping any configuration of the student's own."""
    try:
        current = json.loads((folder / LAUNCH_JSON).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        current = None
    if not isinstance(current, dict) or not isinstance(current.get("configurations"), list):
        current = {"version": "0.0.1", "configurations": []}
    keep = [x for x in current["configurations"] if not (isinstance(x, dict) and str(x.get("name", "")).startswith("Build: "))]
    current["configurations"] = keep + launch_configs(name, addons, port)
    return json.dumps(current, indent=2) + "\n"


HELLO_TAKEN = ("{rel} already holds code that isn't Build's hello screen, such as an earlier build's page. If you started "
               "over, run render_page.py build.json --keep-old again: it moves the old product's own files to a kept folder "
               "and leaves product/ clean. Otherwise move that file out of product/ yourself, then run --eyes-start again.")


def hello_files(d, folder):
    """The hello screen for this kit, as {path under the idea folder: text}, with a new heading (--eyes-start).
    Returns (files, heading) or (None, why it can't be written)."""
    name, addons = d["build_steps"]["kit"]["name"], d["build_steps"]["kit"]["addons"]
    port = d["setup"]["port"]
    heading = new_heading()
    marker = build_id(folder) or new_build_id()
    values = {"codes": json.dumps(hello_codes(heading, name, port)), "seen_at": seen_at(name, port), "three_url": THREE_URL,
              "build_id": marker, "done_note": HELLO_NOTE, "script": "popup.js"}
    files = {}
    if name in ("Page", "Page + 3D model"):
        rel = "product/index.html"
        if (folder / rel).exists() and not ours(folder, rel):
            return None, HELLO_TAKEN.format(rel=rel)
        files[rel] = fill("hello/model.html" if name == "Page + 3D model" else "hello/page.html", values)
    elif name == "Phone app":
        target = next((r for r in ("product/src/app", "product/app") if (folder / r).is_dir()), None)
        if target is None:
            return None, "There is no Expo app in product/ yet (no src/app/ folder). Make the Expo app first."
        rel = f"{target}/index.tsx"
        if (folder / rel).exists() and not ours(folder, rel):
            body = (folder / rel).read_text(encoding="utf-8", errors="ignore")
            if "Welcome to" not in body:
                return None, HELLO_TAKEN.format(rel=rel)
        root = f"{target}/+html.tsx"
        if (folder / root).exists() and not ours(folder, root):
            return None, HELLO_TAKEN.format(rel=root)
        files[rel] = fill("hello/phone.tsx", values)
        files[root] = fill("hello/phone-root.tsx", values)
    else:
        for part in ("manifest.json", "popup.html", "popup.js"):
            rel = f"product/{part}"
            if (folder / rel).exists() and not ours(folder, rel):
                return None, HELLO_TAKEN.format(rel=rel)
            files[rel] = fill(f"hello/{part}", values)
    if "Live AI key" in addons:
        rel = "product/server.js"
        if not (folder / rel).exists() or ours(folder, rel) or "Build's tiny local server" in (folder / rel).read_text(
                encoding="utf-8", errors="ignore"):
            files[rel] = server_file(d)
    note = {"kit": name, "port": app_port(name, port), "build_id": marker, "seen_at": seen_at(name, port),
            "checks": [eyes_entry("hello", "", heading)]}
    files[EYES_NOTE] = json.dumps(note, indent=2) + "\n"
    if d["setup"]["tool"] == "the Code tab" and launch_configs(name, addons, port):
        files[LAUNCH_JSON] = launch_file(d, folder, name, addons, port)
    return files, heading


def recheck_files(d, folder):
    """--eyes-recheck: a page of Build's own, beside the product, with a new heading, and a new check in the eyes
    note (fix list B1). The product's own pages are never touched. Returns (files, heading) or (None, why)."""
    name, addons = d["build_steps"]["kit"]["name"], d["build_steps"]["kit"]["addons"]
    port = d["setup"]["port"]
    note = read_eyes_note(folder)
    if note is None:
        return None, f"There is no eyes note ({EYES_NOTE}) to add to: the eyes check was never started with --eyes-start."
    heading = new_heading("Eyes check again:")
    values = {"codes": json.dumps(hello_codes(heading, name, port)), "seen_at": seen_at(name, port), "three_url": THREE_URL,
              "build_id": note.get("build_id", ""), "done_note": RECHECK_NOTE, "script": "build-eyes.js"}
    files = {}
    if name in ("Page", "Page + 3D model"):
        files["product/build-eyes.html"] = fill("hello/page.html", values)
        page = "/build-eyes.html"
    elif name == "Phone app":
        target = next((r for r in ("product/src/app", "product/app") if (folder / r).is_dir()), None)
        if target is None:
            return None, "There is no Expo app in product/ (no src/app/ folder)."
        files[f"{target}/build-eyes.tsx"] = fill("hello/phone.tsx", values)
        page = "/build-eyes"
    else:
        files["product/build-eyes.html"] = fill("hello/popup.html", values)
        files["product/build-eyes.js"] = fill("hello/popup.js", values)
        page = "/build-eyes.html"
    for rel in files:
        if (folder / rel).exists() and not ours(folder, rel):
            return None, f"{rel} holds other code, so Build's eyes page can't go there. Move it out, then run again."
    note = dict(note, port=app_port(name, port), seen_at=seen_at(name, port),
                checks=note["checks"] + [eyes_entry("recheck", page, heading)])
    files[EYES_NOTE] = json.dumps(note, indent=2) + "\n"
    if d["setup"]["tool"] == "the Code tab" and launch_configs(name, addons, port):
        files[LAUNCH_JSON] = launch_file(d, folder, name, addons, port)
    return files, heading


def print_problems(problems, computed, name):
    print(f"The page was NOT built. Nothing was written. Fix {plural(len(problems), 'problem', 'problems')} "
          f"in {name} and run again:")
    for number_, problem in enumerate(problems, 1):
        print(f"{number_}. {one_line(problem)}")
    if computed is None:
        print("More checks run once the fields have the right shape.")
    rules = []
    for problem in problems:
        found = re.search(r"\(rule (\w+)\)$", problem)
        if found and found.group(1) not in rules:
            rules.append(found.group(1))
    if rules:
        print("What each rule says:")
        for rule in rules:
            print(f"Rule {rule}: {REFUSALS[rule]}")
    WAY_OUT_DUE.append(name)


def report_problem(folder, n, rnd):
    """Why a student-reported round can't be recorded (rule V11), or "": its check steps, the checker's file and the
    student's report are all there, and every result's words are in the report, word for word."""
    work = folder / "build-work"
    names = [f"check-steps-{n}.md", f"check-{n}-checker.json", f"check-report-{n}.md"]
    missing = [x for x in names if not (work / x).is_file()]
    if missing:
        return (f"A student-reported round needs its check steps, the checker's file and the student's report in "
                f"build-work/: {', '.join(missing)} is missing.")
    try:
        said = " ".join(plain((work / names[2]).read_text(encoding="utf-8")).split())
    except (OSError, UnicodeError):
        return f"build-work/{names[2]} can't be read."
    for res in rnd.get("results") or []:
        ev = res.get("evidence") if isinstance(res, dict) else None
        words_ = " ".join(plain(str((ev or {}).get("words", ""))).split())
        name = test_name(res.get("criterion")) if isinstance(res, dict) else "?"
        if not words_ or words_ not in said:
            return (f"The result for {name} holds words that aren't in "
                    f"build-work/{names[2]} word for word. The grader copies each answer from the student's report.")
        # Each try's screen line is the student's answer to that try's step, word for word too (fix list r11 A1).
        for t in (res.get("tries") or []) if isinstance(res, dict) else []:
            saw = " ".join(plain(str(t.get("saw", "") if isinstance(t, dict) else "")).split())
            if not saw or saw not in said:
                return (f"A try in the result for {name} holds a screen line that isn't in build-work/{names[2]} word for "
                        f"word. The grader copies each try's line from the student's answer to that try's step.")
    return ""


def move_aside(folder, rel, label):
    """Rename a working file so it can't be used again (a dropped round, or rounds before a redo)."""
    path = folder / rel
    if not path.exists():
        return ""
    n = 1
    while True:
        target = path.with_name(f"{path.stem}-{label}-{n}{path.suffix}")
        if not target.exists():
            os.replace(path, target)
            return target.name
        n += 1


NEXT_SAVE = "build-work/next.json"  # a staged save (fix list r8 E1); STAGED is the holding folder for product/'s files


def staged_file(source, mode):
    """build-work/next.json, when a save staged its changes there (fix list r8 E1), else None."""
    if mode == "--start":
        return None
    path = source.resolve().parent / NEXT_SAVE
    return path if path.is_file() else None


def after_refusal(source, staged):
    """What a refused save left (fix list r8 E1), said exactly: build.json as it was before the save."""
    if staged is not None:
        try:
            staged.unlink()
        except OSError:
            pass
        print("build.json is unchanged, and so are the page and the lock: the changes in build-work/next.json were not "
              "kept. Make them again from build.json, then save.")
        return
    # A build.json written directly (not staged) keeps what was written into it: say so exactly.
    held = read_lock(source.resolve().parent)
    receipt = held[0].get("receipt") if held is not None and held[0] is not None else None
    try:
        now = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        now = None
    if receipt is not None and now is not None and state_digest(now) != receipt.get("state"):
        print("build.json was written directly before this run, so it still holds those changes; the page and the lock "
              "were not written. Save through build-work/next.json: a refused save there changes nothing.")


def main(argv):
    source = pathlib.Path(argv[1]) if len(argv) >= 3 and argv[2].lower().endswith(".html") else None
    mode = argv[3] if source is not None and len(argv) >= 4 else ""
    staged = staged_file(source, mode) if source is not None else None
    del WAY_OUT_DUE[:]
    code = run(argv)
    if source is not None and code != 0 and mode != "--start":
        try:
            after_refusal(source, staged if staged is not None and staged.exists() else None)
        except (OSError, UnicodeError):
            pass
    if code != 0 and WAY_OUT_DUE:
        print(" ".join(WAY_OUT))
    return code


class PlainTicks:
    """A stream that drops the card tick where the pipe can't encode it (fix list r8 C6): "Setup done", never "\\u2713"."""

    def __init__(self, stream):
        self.stream = stream

    def write(self, value):
        return self.stream.write(value.replace("\u2713 ", "").replace("\u2713", ""))

    def __getattr__(self, name):
        return getattr(self.stream, name)


def run(argv):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError):
            pass
    try:
        "\u2713".encode(sys.stdout.encoding or "utf-8")
    except (UnicodeEncodeError, LookupError):
        sys.stdout = PlainTicks(sys.stdout)
    if len(argv) == 3 and argv[1] == "--counts":
        return print_counts(pathlib.Path(argv[2]))
    if len(argv) == 4 and argv[1] == "--counts" and argv[3] == "--cited":
        return print_counts(pathlib.Path(argv[2]), cited=True)
    if len(argv) == 3 and argv[2] == "--for-check":
        return for_check(pathlib.Path(argv[1]))
    if len(argv) == 3 and argv[2] == "--kit":
        return print_kit(pathlib.Path(argv[1]))
    if len(argv) == 4 and argv[2] == "--kit" and argv[3] in ("eyes", "steps"):
        return print_kit(pathlib.Path(argv[1]), argv[3])
    if len(argv) == 3 and argv[2] == "--address":
        return print_address(pathlib.Path(argv[1]))
    if len(argv) == 3 and argv[2] == "--keep-old":
        return keep_old(pathlib.Path(argv[1]))
    if len(argv) == 3 and argv[2] == "--keep-history":
        return keep_history(pathlib.Path(argv[1]))
    if len(argv) == 4 and argv[2] == "--show":
        return show_parts(pathlib.Path(argv[1]), argv[3])
    if len(argv) in (2, 3) and argv[1] == "--folder":
        return folder_check(pathlib.Path(argv[2] if len(argv) == 3 else os.getcwd()))
    modes = {"--lock": ["mark", "criteria", "checks"], "--redo": ["criteria", "checks"], "--record": None,
             "--check-save": None, "--start": ["discover", "skip"]}
    mode, arg, product_kind = "", "", ""
    if len(argv) >= 5 and argv[3] == "--start":
        # The kind is asked first, always (contract 0.5.0, C2.1): a start never runs without it.
        if argv[4] == "questions":
            print("Nothing was written. Build 0.5.0 replaced the 5 questions with the skip path: ask what they are "
                  "building first, then run --start skip --kind <kind> (with a Discover page here: --start discover "
                  "--kind <kind>).")
            return 2
        if len(argv) != 7 or argv[5] != "--kind" or argv[6] not in KINDS or argv[4] not in modes["--start"]:
            allowed = ", ".join(f'"{k}"' for k in KINDS)
            print(f"Nothing was written. A start takes the product kind the student gave first: --start discover "
                  f"--kind <kind> or --start skip --kind <kind>, the kind one of {allowed} (quote it when it has a space).")
            return 2
        mode, arg, product_kind = "--start", argv[4], argv[6]
    elif len(argv) == 4 and argv[3] in ("--check-start", "--eyes-start", "--eyes-recheck", "--rebuild-page", "--all"):
        mode = argv[3]
    elif len(argv) == 5 and argv[3] in modes and argv[3] != "--start":
        mode, arg = argv[3], argv[4]
        if modes[mode] is not None and arg not in modes[mode]:
            print(f"{mode} takes one of: {', '.join(modes[mode])}. Nothing was written.")
            return 2
    elif len(argv) != 3:
        print(__doc__)
        return 2
    source = pathlib.Path(argv[1])
    target = pathlib.Path(argv[2])
    if target.suffix.lower() != ".html":
        if argv[2].startswith("--"):
            print(f"Nothing was written. Name the page before {argv[2]}, as in: "
                  f"render_page.py {argv[1]} build.html {' '.join(argv[2:])}")
            return 2
        print(f"The page must be written to an .html file, not {target}. Nothing was written.")
        return 2
    show_all = mode == "--all"
    if mode == "--all":
        mode = ""
    start_lock = None
    if mode == "--start":
        problem = folder_problem(source.resolve().parent) if source.resolve().parent.is_dir() else "the folder isn't there"
        if problem:
            print(f"Folder check: {problem}. Build can't save in this folder, so nothing was written. Send the student "
                  f"this, word for word, and stop:")
            print(NO_FOLDER)
            return 1
        if source.exists():
            print(f"{source} already exists, so nothing was written: a start never overwrites saved work. "
                  f"To start over, keep it as build-old-<today>.json first (/build, Starting over).")
            return 1
        folder = source.resolve().parent
        if (folder / LOCK_FILE).exists() or target.exists():
            print(f"{LOCK_FILE} or {target.name} is already here from an earlier Build, so nothing was written. Keep them as "
                  f"build-old-<today>-lock.json and build-old-<today>.html first (/build, Starting over).")
            return 1
        if arg == "skip" and (folder / "discovery.json").exists():
            return refuse_now("A1", "A Discover page (discovery.json) is in this folder: start from it, with --start "
                                    "discover --kind <kind>, and never ask whether they did Discover.")
        try:
            data = starting_data(arg, folder, datetime.date.today().isoformat(), product_kind)
        except (OSError, ValueError, RecursionError, AttributeError):
            return refuse_now("A1", "There is no discovery.json next to build.json that can be read as Discover data.")
        start_lock = starting_lock(data["created"])
        source.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        problems, computed, writes, removes = validate(data, folder, None, start_lock, mode="--start")
        if problems:
            source.unlink()
            print("Nothing was written. The start can't be made here:")
            for number_, problem in enumerate(problems, 1):
                print(f"{number_}. {one_line(problem)}")
            return 1
        show_all = True  # mode stays --start: its lock gets its first receipt in this run (fix list r7 A1)
    # A save is staged (fix list r8 E1): the changes are written to build-work/next.json, and they replace build.json
    # only once the whole build passes. A refused save leaves build.json exactly as it was (main removes the file).
    staged = staged_file(source, mode)
    try:
        data = json.loads((staged or source).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"Could not read {staged or source}: {error}")
        print("The page was NOT built. Nothing was written.")
        return 1
    except RecursionError:
        print(f"Could not read {staged or source}: it is nested too deeply to be build data. Nothing was written.")
        return 1
    folder = source.resolve().parent
    if old_kit(data):  # fix list r8 B3: one plain line, before any mode reads the old lock
        return refuse_now("F9", old_kit(data))
    stack_changed = mode == "" and stack_written(data)  # the page script writes the stack itself (fix list r12 A5)
    today = datetime.date.today().isoformat()
    previous = previous_page(target)
    if mode == "" and previous is not None and actions_placed(data, previous):  # the eyes again's finish (r12 A10)
        stack_changed = True
    lock_arg, pending, new_lock, data_changed, notes, moves = LOCK_FROM_DISK, {}, None, staged is not None or stack_changed, [], []
    if start_lock is not None:
        lock_arg = start_lock
    record_n, start_note, hello, heading = None, None, {}, ""
    recheck_cleared, recheck_readd = [], []
    try:
        if mode in ("--lock", "--redo", "--record", "--check-save", "--check-start", "--eyes-start", "--eyes-recheck",
                    "--rebuild-page"):
            if not isinstance(data, dict):
                return refuse_now("F3", "build.json must hold one JSON object.")
            c = Check()
            shape(c, data, SCHEMA, "build.json")
            if c.problems:
                print("The page was NOT built. Nothing was written. Fix the shape of build.json first:")
                for number_, problem in enumerate(c.problems, 1):
                    print(f"{number_}. {one_line(problem)}")
                return 1
        current = read_lock(folder)
        if current is not None and current[1] and mode in ("--lock", "--redo"):
            return refuse_now("N1", f"{LOCK_FILE} can't be used: {'; '.join(current[1])}.")
        lock_now = current[0] if current is not None else None
        if mode == "--lock":
            d = data
            if arg == "mark":
                mark = d["mvbp"]["locked"]
                if not (text(mark["locked_on"]) and text(mark["metric"]) and mark["act"] and mark["out_of"]):
                    return refuse_now("N1", "Save build.json with the locked mark (mvbp.locked, with locked_on) first, then lock it.")
                if is_date(mark["date"]) and mark["date"] <= LAUNCH_DATE and not d["mvbp"]["count_before_launch"]:
                    return refuse_now("M18", f"The mark is dated {mark['date']}, on or before Launch ({LAUNCH_DATE}), without the "
                                             f"student's yes to counting before Launch. Date it after Launch, or ask.")
                if is_date(mark["date"]) and mark["date"] <= LAUNCH_DATE and mark["act"] not in FORM_ACTS:
                    return refuse_now("M18", f'The mark is dated {mark["date"]}, on or before Launch, but a form can\'t record '
                                             f'"{mark["act"]}" (only {"; ".join(FORM_ACTS)}). Move the date after Launch '
                                             f"({LAUNCH_DATE}), or change the act.")
                fresh = {"mark": json.loads(json.dumps(mark)), "ask": {"rung": d["mvbp"]["ask"]["rung"]}, "pick": picks_of(d)}
                if lock_now is None:  # only --start writes a lock from nothing (fix list A2)
                    return refuse_now("N1", f"There is no {LOCK_FILE} next to build.json, so there is nothing to lock the "
                                            f"mark into. --start writes it, and only the page script keeps it: put back the "
                                            f"one Build wrote, or start Build over (/build, Starting over).")
                if all(lock_now.get(k) is None for k in ("mark", "ask", "pick")):
                    new_lock = dict(lock_now, **fresh)
                elif all(lock_now.get(k) == fresh[k] for k in ("mark", "ask", "pick")):
                    notes.append("The mark is already locked, the same. Nothing changed in build-lock.json.")
                else:
                    return refuse_now("N1", f"{LOCK_FILE} already holds a different mark, rung or picks. A locked mark never "
                                            f"changes: to change it, start Build over (/build, Starting over).")
            else:
                if lock_now is None or lock_now.get("mark") is None:
                    return refuse_now("N1", f"There is no locked mark in {LOCK_FILE} yet: the mark is locked first (--lock mark).")
                if arg == "criteria":
                    if not (d["steps"]["brief"] == "done" and d["brief"]["approved_by_student"] and d["brief"]["criteria"]):
                        return refuse_now("N1", "Save the approved brief (Brief done, approved_by_student true) first, then lock it.")
                    part = {"criteria": crit_snapshot(d["brief"]["criteria"]), "brief": brief_snapshot(d["brief"])}
                else:
                    if not (d["steps"]["build_steps"] == "done" and d["build_steps"]["approved_by_student"] and d["build_steps"]["list"]):
                        return refuse_now("N1", "Save the approved build steps (Build steps done, approved) first, then lock them.")
                    part = {"checks": check_snapshot(d["build_steps"])}
                held = {k: lock_now[k] for k in part}
                if all(v is None for v in held.values()):
                    new_lock = dict(lock_now, **part)
                elif held == part:
                    notes.append(f"The {arg} are already locked, the same. Nothing changed in build-lock.json.")
                else:
                    return refuse_now("N1", f"{LOCK_FILE} already holds other approved {arg}. They change only through "
                                            f"--redo {arg}, after the student says yes to a redo.")
            if new_lock is not None:
                lock_arg = new_lock
        elif mode == "--redo":
            if lock_now is None or lock_now[arg] is None:
                return refuse_now("N1", f"There are no approved {arg} in {LOCK_FILE} to redo.")
            if data["make"]["restart_needed"]:
                return refuse_now("N1", f"A restart after two failed fixes is pending: open a new chat and "
                                        f"{type_words('/build-make', data['setup']['tool'])} first. A redo never clears Make's stop.")
            d = json.loads(json.dumps(data))
            kept = dict(json.loads(json.dumps(lock_now)), check_rounds=json.loads(json.dumps(d["check"]["rounds"])),
                        make=json.loads(json.dumps(d["make"])))
            name = kept_name(folder, today, json.dumps(kept, ensure_ascii=False, indent=2) + "\n")
            pending = {name: json.dumps(kept, ensure_ascii=False, indent=2) + "\n"}
            new_lock = json.loads(json.dumps(lock_now))
            cleared = ["criteria", "checks"] if arg == "criteria" else ["checks"]
            for key in cleared:
                if new_lock[key] is not None:
                    new_lock["history"].append({"replaced": key, "on": today, "kept_as": name})
                new_lock[key] = None
            if arg == "criteria":
                new_lock["brief"] = None
            reset = ["build_steps", "make", "check"] if arg == "criteria" else ["make", "check"]
            redo_step = "brief" if arg == "criteria" else "build_steps"
            for key in reset:
                d["steps"][key] = "not_run"
                d[key] = json.loads(json.dumps(STARTING[key]))
            d["steps"][redo_step] = "running"
            d[redo_step]["approved_by_student"] = False
            for step in d["build_steps"]["list"]:
                step["done"] = False  # Make goes back to not run, so no step is ticked
            d["waiting_on_student"] = ("Change your brief, then approve it again." if arg == "criteria"
                                       else "Change your build steps, then approve them again.")
            d["updated"] = today
            d["log"].append({"date": today, "step": "brief" if arg == "criteria" else "steps",
                             "student_decision": f"Redo of the approved {'brief' if arg == 'criteria' else 'build steps'}; "
                                                 f"the old lock is kept as {name}."})
            moves = sorted(p.relative_to(folder).as_posix() for p in (folder / "build-work").glob("check-*")
                           if p.name != "check-input.md") if (folder / "build-work").is_dir() else []
            data, lock_arg, data_changed = d, new_lock, True
        elif mode == "--record":
            d = json.loads(json.dumps(data))
            round_path = pathlib.Path(arg) if pathlib.Path(arg).is_absolute() else folder / arg
            try:
                rnd = json.loads(round_path.read_text(encoding="utf-8"))
            except (OSError, ValueError, RecursionError) as error:
                return refuse_now("V3", f"The round file {arg} can't be read: {error}.")
            if not isinstance(rnd, dict) or not is_int(rnd.get("n")):
                return refuse_now("V3", f"The round file {arg} must hold one round with its number n.")
            rounds = d["check"]["rounds"]
            n = rnd["n"]
            raw_digest = round_file_digest(rnd)
            given = rnd
            # What the checker saw and tried, with every email "[an email]" and phone number "[a phone number]" (fix list
            # r10 C3), by structure: the round is recorded so, whatever the checker wrote. Screen words are compared
            # the same way (holds_words), so a test address on screen still counts as those words.
            rnd = redacted_round_text(rnd, [x for x in d["brief"]["criteria"] if isinstance(x, dict)])
            # The dropped list is covered by the lock's receipt (fix list A3): a lock with no receipt, or edited since
            # (its list emptied), is refused before anything is compared or written.
            if lock_now is None or lock_now.get("receipt") is None:
                return refuse_now("N8", f"{LOCK_FILE} is missing or holds no receipt, so it wasn't written by Build. Put "
                                        f"back the {LOCK_FILE} Build wrote.")
            if lock_digest(lock_now) != lock_now["receipt"]["lock"]:
                return refuse_now("N8", f"{LOCK_FILE} changed after the page script last wrote it (its dropped rounds, picks "
                                        f"or snapshots were edited by hand). Put back the file Build wrote.")
            if lock_now is not None and set(round_digests(rnd) + round_digests(given)) & set(lock_now.get("dropped_rounds", [])):
                return refuse_now("V3", f"The round file {arg} is the same as a round that was dropped because the code "
                                        f"changed during it. The checker runs the round again and writes a new round file.")
            rnd["code_unchanged"] = True
            if n == len(rounds) and rounds and rounds[-1] == rnd:
                notes.append(f"Check round {n} is already recorded, the same. Nothing changed in build.json.")
            elif n <= len(rounds):
                return refuse_now("V8", f"Check round {n} is already recorded with other content. A recorded round never "
                                        f"changes: run a new round instead.")
            elif n != len(rounds) + 1:
                return refuse_now("V3", f"The round file is for round {n}, but the next round is {len(rounds) + 1}.")
            else:
                start_file = folder / "build-work" / f"check-{n}-start.json"
                start = read_json(start_file)
                if not isinstance(start, dict):
                    return refuse_now("V3", f"There is no note of the product code for round {n} "
                                            f"(build-work/check-{n}-start.json). Start the round with --check-start.")
                if round_path.stat().st_mtime_ns < start_file.stat().st_mtime_ns:
                    return refuse_now("V3", f"The round file {arg} is older than the start of round {n}: it comes from an "
                                            f"earlier attempt. The checker writes a new one for this round.")
                ci = folder / "build-work" / "check-input.md"
                try:
                    ci_text, ci_mtime = ci.read_text(encoding="utf-8"), ci.stat().st_mtime_ns
                except (OSError, UnicodeError):
                    ci_text, ci_mtime = None, None
                if ci_text is None or digest(ci_text) != start.get("input_digest") or ci_mtime != start.get("input_mtime_ns"):
                    return refuse_now("V3", "build-work/check-input.md changed, or was written again, after --check-start, so "
                                            "the checker may have graded against other criteria. Start the round again with "
                                            "--check-start; the checker writes a new round file.")
                now = git_state(folder / "product")
                keys = ("head", "status", "stash", "reflog")
                if now is None or start.get("round") != n or any(start.get(k) != now[k] for k in keys):
                    dropped = move_aside(folder, round_path.relative_to(folder).as_posix() if folder in round_path.parents
                                         else arg, "dropped")
                    move_aside(folder, f"build-work/check-{n}-start.json", "dropped")
                    if lock_now is not None:
                        # The lock is Build's own before its dropped list is written and the mark moved on (fix list
                        # r11 B1): a lock with a receipt worked out by hand never gets the mark through a dropped round.
                        chain = chain_problems(folder, lock_now, previous, data, mode)
                        if chain:
                            return refuse_now(*chain[0])
                        kept = dict(lock_now, dropped_rounds=list(dict.fromkeys(
                            lock_now.get("dropped_rounds", []) + [raw_digest, round_file_digest(rnd)])))
                        trouble = keep_dropped(folder, target, kept, data["created"])
                        if trouble == HALF_SAVED:
                            return refuse_now("N8", HALF_SAVED)
                        if trouble:
                            print(f"Nothing was written: {trouble}. Check that git works in the product folder, then run "
                                  f"this again.")
                            return 1
                    print(f"Check round {n} is dropped, not recorded: the code in product/ changed while the round ran (its "
                          f"files, saves, stash or history), or product/ is not a git repo. Nothing was recorded; the round "
                          f"file is kept as {dropped or 'it was'} and can't be used again. Keep the changes in a stash "
                          f"(git stash push --include-untracked -m \"changed during check\"), then run the check again: it "
                          f"keeps round number {n}.")
                    return 1
                if rnd.get("how") == "browser (student report)":
                    problem = report_problem(folder, n, rnd)
                    if problem:
                        return refuse_now("V11", problem)
                rounds.append(rnd)
                record_n = n
                # check.checker stays as it was (fix list r10 C1): in a checker chat it still marks this chat while the
                # what-to-fix stop is open, so a re-entry is still the checker; Check done clears it.
                d["check"]["decision"], d["check"]["next"] = "", ""
                d["steps"]["check"] = "running"
                d["waiting_on_student"] = ""
                d["updated"] = today
                passed = len([x for x in rnd.get("results", []) if isinstance(x, dict) and x.get("result") == "pass"])
                d["log"].append({"date": today, "step": "check",
                                 "student_decision": f"Recorded check round {n}: {passed} of "
                                                     f"{plural(len(rnd.get('results', [])), 'criterion', 'criteria')} passed."})
                data, data_changed = d, True
        elif mode == "--check-start":
            n = len(data["check"]["rounds"]) + 1
            if (folder / "build-work" / f"check-{n}.json").exists():
                return refuse_now("V3", f"build-work/check-{n}.json is already there, from an earlier attempt at round {n}. "
                                        f"A round file is written after --check-start, never before: rename the old one "
                                        f"(check-{n}-old.json), then run --check-start again.")
            # The page says Check is running (fix list r7 C3): in a checker chat its waiting line says so, never the
            # new-chat line that started it; with a sub-agent the builder's chat waits on nobody.
            d = json.loads(json.dumps(data))
            d["steps"]["check"] = "running"
            d["waiting_on_student"] = CHECK_RUNNING if d["check"]["checker"] == "new chat" else ""
            if d != data:
                d["updated"] = today
                data, data_changed = d, True
        elif mode == "--check-save":
            # The checker chat's own saves (fix list r7 C2): Check's fields, the waiting line and a log line, from a small
            # file, so the checker never loads build.json.
            try:
                change = json.loads((pathlib.Path(arg) if pathlib.Path(arg).is_absolute() else folder / arg).read_text(encoding="utf-8"))
            except (OSError, ValueError, RecursionError) as error:
                return refuse_now("F3", f"The check save file {arg} can't be read: {error}.")
            allowed = {"check": ("steps", "check"), "waiting_on_student": (None, "waiting_on_student"),
                       "decision": ("check", "decision"), "next": ("check", "next")}
            if not isinstance(change, dict) or set(change) - set(allowed) - {"log"}:
                return refuse_now("F2", f"--check-save takes only {', '.join(allowed)} and log (a few words for the log).")
            d = json.loads(json.dumps(data))
            for key, (section, field) in allowed.items():
                if key in change:
                    (d if section is None else d[section])[field] = change[key]
            if isinstance(change.get("log"), str) and text(change["log"]):
                d["log"].append({"date": today, "step": "check", "student_decision": change["log"]})
            elif "log" in change:
                return refuse_now("F3", "log in the check save file is a few words of text.")
            if d["steps"]["check"] == "done":
                d["check"]["checker"] = ""  # the checker chat's mark ends with Check (rule V6)
            d["updated"] = today
            data, data_changed = d, True
        elif mode == "--eyes-recheck":
            d = json.loads(json.dumps(data))
            su = d["setup"]
            was = ((previous or {}).get("data") or {}).get("setup") or {}
            eyes_was = was.get("eyes") or {}
            if not (eyes_was.get("state") and text(eyes_was.get("heading"))):
                return refuse_now("Y8", "--eyes-recheck runs once the eyes check is recorded on the page before: until "
                                        "then, the eyes check itself is still open (setup.eyes).")
            if su["tool"] in ("", "Cowork"):
                return refuse_now("R7", "Save the builder tool (setup.tool) first: the eyes depend on it.")
            name, addons = tree_kit(d)
            hello, heading = recheck_files(d, folder)
            if hello is None:
                return refuse_now("Y3", heading)
            want = kit_actions(name, addons, su["tool"])
            # What to do again, by what changed (fix list r12 A10): a new builder sets its eyes tool up and, in the Code
            # tab, its launch file; a port move only the launch file; then the app is started and looked at again. The
            # actions stay recorded (the page script keeps them in the kit's order at the finishing save), so nothing is
            # added back by hand and a port move never sets the eyes tool up again.
            moved_tool = was.get("tool") != su["tool"]
            moved_port = was.get("port") != su["port"]
            redo = (("eyes-tool",) if moved_tool else ()) + (("launch",) if moved_tool or moved_port else ()) + ("start", "eyes-check")
            recheck_cleared = [a["id"] for a in su["actions"] if a["id"] not in want]
            recheck_readd = [x for x in want if x in redo]
            # What to do again is kept in the eyes note, so --kit eyes prints a tool's way to set up only when it is due.
            hello[EYES_NOTE] = json.dumps(dict(json.loads(hello[EYES_NOTE]), again=recheck_readd), indent=2) + "\n"
            su["actions"] = sorted([a for a in su["actions"] if a["id"] in want], key=lambda a: want.index(a["id"]))
            su["eyes"] = {"state": "", "used": "", "heading": "", "standard_failed": "", "fallback_failed": ""}
            su["rechecks"] += 1
            d["steps"]["setup"] = "running"
            # The Code tab starts the app itself from launch.json, so nothing waits on the student there (fix list r8 C4).
            d["waiting_on_student"] = ("" if su["tool"] == "the Code tab" and any(at for _, _, at in kit_runs(name, addons, su["port"]))
                                       else "Say when the app is running, for the eyes check again.")
            d["updated"] = today
            moved = was.get("tool") != su["tool"]
            d["log"].append({"date": today, "step": "setup", "student_decision": "Started the eyes check again"
                             + (f", from {was.get('tool') or 'no builder'} to {su['tool']}." if moved else ".")})
            data, data_changed = d, True
        elif mode == "--rebuild-page":
            held = (lock_now or {}).get("receipt")
            if held is not None and held["state"] == state_digest(data):
                previous = previous_from({"data": redacted_data(data), "computed": {"receipt": held, "files": held["files"]}})
            else:
                previous = None
        problems, computed, writes, removes = validate(data, folder, previous, lock_arg, pending, mode, arg)
    except RecursionError:
        print(f"The page was NOT built. Nothing was written. {source.name} is nested too deeply to be build data.")
        return 1
    if problems:
        # A round or the checker chat's save is fixed in the file that chat wrote, never in build.json, which the checker
        # chat never opens (fix list r12 A12).
        print_problems(problems, computed, arg if mode in ("--record", "--check-save") and arg else source.name)
        return 1
    if mode == "--check-start":
        if not data["setup"]["eyes"]["state"]:
            return refuse_now("Y1", "The eyes check is being done again (--eyes-recheck): finish it (setup.eyes, Setup done) "
                                    "before a check round starts.")
        if "build-work/check-input.md" not in computed.get("files", {}):
            return refuse_now("V3", "There is nothing to check yet: the brief and the build steps are approved and Make "
                                    "is done first.")
        if git_state(folder / "product") is None:
            return refuse_now("V3", "product/ is not a git repo, so the check can't tell whether the code changed.")
        # Only once build.json is honest: the page script itself asks the app's address whose app answers (fix C17).
        name, port = data["build_steps"]["kit"]["name"], data["setup"]["port"]
        if name in KITS and app_port(name, port) is not None:
            seen = whose_address(name, port, build_id(folder))
            if seen != "yours":
                return refuse_now("V3", f"The app's address ({seen_at(name, port)}) shows "
                                        + ("nothing yet: start the app first" if seen == "nothing" else
                                           "Expo still building its first load: wait a minute" if seen == "building" else
                                           "another app, not this product: stop that app, or run render_page.py "
                                           "build.json --address for the way to move this one")
                                        + ". The round starts only once the address shows this product.")
    if mode == "--eyes-start":
        su = data["setup"]
        if data["steps"]["setup"] != "running" or data["steps"]["make"] != "not_run" or su["eyes"]["state"]:
            return refuse_now("Y3", "--eyes-start runs once, while Setup runs and before Make, with no eyes check recorded "
                                    "yet. A re-run of Setup only checks what is done.")
        if not data["build_steps"]["kit"]["name"] or not (folder / "product").is_dir() or not text(data["repo"]["first_commit"]):
            return refuse_now("R3", "Make product/ and its first save first (the kit's actions before hello), then run "
                                    "--eyes-start.")
        if su["tool"] in ("", "Cowork"):
            return refuse_now("R7", "Save the builder tool (setup.tool) first: the eyes and launch.json depend on it.")
        hello, heading = hello_files(data, folder)
        if hello is None:
            return refuse_now("R9", heading)
    template_path = pathlib.Path(__file__).resolve().parent / "page-template.html"
    try:
        template = template_path.read_text(encoding="utf-8")
    except OSError as error:
        print(f"Could not read the page template {template_path}: {error}. Nothing was written.")
        return 1
    if template.count(MARKER) != 1:
        print(f"The page template must hold the marker {MARKER} exactly once. Nothing was written.")
        return 1
    computed["written"] = sorted(writes)
    lines = report(data, computed)
    computed["report_lines"] = [line for _, line in lines]
    # The receipt chain (rule N8): the lock this run leaves and the page it writes hold the same new receipt.
    if lock_arg is not LOCK_FROM_DISK and lock_arg is not None:
        final_lock = json.loads(json.dumps(lock_arg))
    else:
        disk = read_lock(folder)
        final_lock = json.loads(json.dumps(disk[0])) if disk is not None and disk[0] is not None else None
    if final_lock is not None:
        held = read_lock(folder)
        old_receipt = held[0].get("receipt") if held is not None and held[0] is not None else None
        if mode == "--rebuild-page" or old_receipt is None:
            old_receipt = final_lock.get("receipt") or old_receipt
        if held is not None and held[0] is not None:  # a drop since the lock was read keeps its digest
            final_lock["dropped_rounds"] = list(dict.fromkeys(held[0].get("dropped_rounds", []) + final_lock["dropped_rounds"]))
        final_lock["receipt"] = next_receipt(old_receipt, data, computed.get("files") or {}, final_lock)
        computed["receipt"] = final_lock["receipt"]
    page = build_page(data, computed, template)
    # Before this run, product/ held no change of the product's own (Build's files at most, such as a receipt an
    # earlier kit left unsaved): only then is a commit line for Build's files the whole of what is left to save.
    before = product_status(folder)
    clean_before = before is not None and all(name in BUILD_OWNED for name in before)
    try:
        # Every run that writes makes build-work/ (fix list r9 A1), --start and a start over included, so the next save,
        # which stages its changes in build-work/next.json as rules.md shows it, always has its folder.
        (folder / "build-work").mkdir(exist_ok=True)
        if final_lock is not None:
            # Build's own mark first (fix list r11 B1): it holds this run's receipt, what the state locks, and the receipt
            # it follows. Written before any file, so the lock, build.json and the page are never ahead of it; a run that
            # stops here leaves the files as they were, and the next run starts from them.
            before_receipt = old_receipt or {}
            if half_saved(folder, before_receipt, final_lock["receipt"]):
                return refuse_now("N8", HALF_SAVED)
            _, _, base = anchor_of(folder, before_receipt) if before_receipt.get("build") else (None, "", None)
            trouble = write_anchor(folder, final_lock["receipt"], data["created"], held_of(data, final_lock),
                                   {"head": before_receipt.get("head", ""), "held": base})
            if trouble:
                print(f"Nothing was written: {trouble}. Check that git works in the product folder (git -C product status), "
                      f"then save again.")
                return 1
        for name, body in pending.items():
            write_atomic(folder / name, body)
        if moves:
            stem = pathlib.Path(next(iter(pending))).stem if pending else f"redo-{today}"
            aside = folder / "build-work" / f"before-{stem}"
            aside.mkdir(parents=True, exist_ok=True)
            for rel in moves:
                os.replace(folder / rel, aside / pathlib.PurePosixPath(rel).name)
        if final_lock is not None:
            write_atomic(folder / LOCK_FILE, json.dumps(final_lock, ensure_ascii=False, indent=2) + "\n")
        if data_changed:
            write_atomic(source, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        if staged is not None:
            staged.unlink()
        for rel, body in writes.items():
            write_atomic(folder / rel, body)
        for rel in removes:
            (folder / rel).unlink()
        for rel, body in hello.items():
            write_atomic(folder / rel, body)
        if record_n is not None:
            write_atomic(folder / "build-work" / f"check-{record_n}-receipt.json",
                         json.dumps({"round": record_n, "digest": round_digest(data["check"]["rounds"][-1])}, indent=2) + "\n")
        write_atomic(target, page)
        if final_lock is not None:
            write_product_receipt(folder, final_lock["receipt"], data["created"])
    except (OSError, UnicodeError) as error:
        print(f"Could not write: {error}.")
        return 1
    if mode == "--check-start":
        n = len(data["check"]["rounds"]) + 1
        state = git_state(folder / "product")
        ci = folder / "build-work" / "check-input.md"
        note = dict(state, round=n, input_digest=digest(ci.read_text(encoding="utf-8")), input_mtime_ns=ci.stat().st_mtime_ns)
        write_atomic(folder / "build-work" / f"check-{n}-start.json", json.dumps(note, ensure_ascii=False, indent=2) + "\n")
        notes.append(f"Noted the product code and the check list for check round {n} (build-work/check-{n}-start.json). "
                     f"The checker reads only build-work/check-input.md and product/, and writes build-work/check-{n}.json "
                     f"after this.")
    if mode == "--eyes-start":
        written = [rel for rel in sorted(hello) if rel not in (EYES_NOTE, LAUNCH_JSON)]
        name = data["build_steps"]["kit"]["name"]
        notes.append(f"Wrote the hello screen ({', '.join(written)}) and the eyes note ({EYES_NOTE})"
                     + (f", and {LAUNCH_JSON} for the Code tab" if LAUNCH_JSON in hello else "")
                     + f". Start the app, run --address until it says the address shows this product, then open "
                       f"{seen_at(name, data['setup']['port'])} with your eyes tool and save its heading, word for word, in "
                       f"setup.eyes.heading. The heading isn't printed here: only the running page shows it.")
    if mode == "--eyes-recheck":
        name = data["build_steps"]["kit"]["name"]
        page = next(x for x in read_eyes_note(folder)["checks"][::-1])["page"]
        # What to do again (fix list r12 A10): the actions stay recorded, and the finishing save keeps them in the kit's
        # order itself, so the order lives in one place.
        notes.append((f"Taken out of setup.actions, since this builder doesn't use them: {', '.join(recheck_cleared)}. "
                      if recheck_cleared else "")
                     + f"Do again, in this order: {', '.join(recheck_readd)}. Then run --address and open "
                       f"{seen_at(name, data['setup']['port'])}{page} with the eyes.")
    if mode == "--rebuild-page":
        notes.append("Wrote build.html again from build.json, which is the state the last receipt in build-lock.json holds.")
    if mode == "--lock" and new_lock is not None:
        notes.append(f"Locked the {arg} in {LOCK_FILE}.")
        if arg == "criteria":  # the limits, read back at the lock as at the approval (fix list r12 A12)
            notes += [f"  {test_name(x['id'])}, limits: " + "; ".join(limit_words(x)) + "."
                      for x in data["brief"]["criteria"] if x.get("limits")]
    if mode == "--redo":
        notes.append(f"Redo: the old lock is kept as {next(iter(pending))}, the {arg} are cleared, and the steps after them "
                     f"are back to not run.")
    if mode == "--record" and data_changed:
        n = len(data["check"]["rounds"])
        changed = build_files_changed(folder)
        notes.append(f"Recorded check round {n}. Now run this commit line as its own command, so the product folder is "
                     f"left clean: " + shell_line(data, f"git -C product add -- {' '.join(changed)} && git -C product commit "
                                                        f"-m \"Check round {n}\""))
    if clean_before and mode != "--record" and (data["steps"]["setup"] == "done"
                                                 or (mode == "--eyes-recheck" and data["steps"]["make"] != "not_run"
                                                     and not computed.get("round_running"))):
        # A port move or another builder after Setup (fix list r12 A10) rewrites Build's AGENTS.md too: its commit line
        # now, unless a check round has started, whose own commit line adds them (--record names them).
        # Past Setup (whose files Make's step 1 saves), a product folder with nothing of the product's own unsaved whose
        # Build files this run rewrote (an earlier kit's folder at its first render here, a finished check's CHECK.md):
        # the commit line for them, as --record prints its own (fix list r9 A9).
        changed = product_status(folder)
        if changed and changed != before and all(name in BUILD_OWNED for name in changed):
            notes.append(f"Build's own files in the product folder changed ({', '.join(changed)}). Run this commit line as "
                         f"its own command, so the product folder is left clean: "
                         + shell_line(data, f"git -C product add -- {' '.join(changed)} && git -C product commit -m "
                                            f"\"Build's files brought up to date\""))
    if removes:
        notes.append("Cleared the copies that waited in build-work/product-files/: product/ has the files now.")
        try:  # the holding folder goes with its last copy (fix list r10 C6)
            (folder / STAGED).rmdir()
        except OSError:
            pass
    print(f"Built {target}")
    if mode == "--check-start":
        shown, hidden = [], 0  # a new round starts: the last round's results are never printed again as if new (r8 C2)
    elif mode in ("--record", "--check-save"):
        shown = [line for topic, line in lines if topic in CHECK_TOPICS]
        if mode == "--record" and data_changed:
            shown.append(f"Card title: {round_title(data['check']['rounds'][-1])}")
        elif mode == "--check-save":  # one card title at the stop (fix list r9 C3): only a title --record didn't print
            before = set(previous["report_lines"]) if previous is not None else set()
            shown += [line for topic, line in lines if topic == "cards" and line not in before
                      and (line.startswith("Card title: ") and "Check" in line or line.startswith("Referral for the Check"))]
        hidden = 0
    elif mode == "--eyes-recheck":  # one card title: Setup's, the step this command runs (fix list r8 C4)
        before = set(previous["report_lines"]) if previous is not None else set()
        shown = [line for topic, line in lines if line not in before
                 and (topic != "cards" or line.startswith("Card title: Setup"))]
        hidden = 0
    elif show_all or previous is None or previous["created"] != data["created"]:
        shown, hidden = [line for _, line in lines], 0
    else:
        before = set(previous["report_lines"])
        # The limits are read back at every brief save while the brief is drafted (fix list r12 A12), changed or not.
        keep = {line for topic, line in lines if topic == "brief" and data["steps"]["brief"] == "running"}
        shown = [line for _, line in lines if line not in before or line in keep]
        # A heading prints with its lines under it (fix list r10 C6): one worded anew is never printed alone ("The check
        # also noticed, outside the tests:" with nothing under it), and a new line under it prints with its heading.
        # A referral line prints only with its card's title, the line before it, never alone for a card shown before.
        new, out, groups = set(shown), [], []
        for _, line in lines:
            if line.startswith("  ") and groups:
                groups[-1].append(line)
            else:
                groups.append([line])
        for head, *items in groups:
            if head in new:
                out += [head] + items
            elif any(x in new for x in items):
                out += [head] + [x for x in items if x in new]
        flat = [line for _, line in lines]
        shown = [line for line in out if not line.startswith("Referral for the ")
                 or (flat.index(line) > 0 and flat[flat.index(line) - 1] in out)]
        hidden = len(lines) - len(shown)
        if previous["steps"].get("setup") == "running" and data["steps"]["setup"] == "done" and data["steps"]["make"] != "not_run":
            # The save that finishes the eyes again, Make or Check paused behind it: one card title, Setup's, as
            # --eyes-recheck printed (fix list r10 C5); the paused step's own title comes back with its next save.
            shown = [line for line in shown if not line.startswith(("Card title: ", "Referral for the "))
                     or line.startswith(("Card title: \u2713 Setup", "Card title: Setup", "Referral for the Setup"))]
    shown = cards_paired(shown, computed["not_validated"])
    written = sorted(writes)
    if written:
        notes.append("Files Build wrote: " + ", ".join(written) + ".")
    for line in notes + shown:
        print(line)
    if hidden and shown:  # under a listing that is partial; a save that changes no line prints "Built" alone (r11 A3)
        print(f"{plural(hidden, 'line', 'lines')} unchanged (--all prints them).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
