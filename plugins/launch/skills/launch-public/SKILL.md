---
name: launch-public
description: This skill should be used when a student types "/launch-public", or says "make it public", "put my app online", "register a domain", "set up LinkedIn and Instagram", "set up Shopify" or "how do I publish my app". Part of the Launch kit (Berkley Center for Entrepreneurship, NYU Stern). It drafts domain ideas with registrar links and explains domains in plain words, gives the exact free steps to put a web app online and checks it loads, writes LinkedIn and Instagram kits with exact-size images, adds Shopify steps for a physical product, offers a smoke test, and keeps a checklist. The student does every sign-up and post.
---

# /launch-public: make it public

**First.** Read `<plugin root>/shared/rules.md` if you haven't in this chat (plugin root: `<this skill's base directory>/../../`). Then follow its "Starting an option". Read `launch.json`: `read`, `name`, and `brand`, `customer` and `pricing` if they are done. About 15 minutes, five or six stops. Save after each stop.

## The data (`public`)

```json
{"domains": [{"name": "getkeyback.com", "why": "", "search_link": "https://www.namecheap.com/domains/registration/results/?domain=getkeyback.com"}],
 "domain_pick": "", "domain_cost": {},
 "app": {"form": "web page", "host": "Netlify Drop", "steps": [], "note": "", "address": "", "loads": null, "checked_on": "", "seen": "",
         "ready": [{"id": "signup", "what": "", "build_request": ""}]},
 "linkedin": {"name": "", "handles": [], "tagline": "", "about": "", "posts": ["", "", ""], "steps_link": "https://www.linkedin.com/company/setup/new/"},
 "instagram": {"name": "", "handles": [], "bio": "", "posts": [{"caption": "", "image_line": ""}], "steps_link": "https://www.instagram.com/accounts/emailsignup/"},
 "shopify": {"applies": false, "why": "", "steps": [], "product_title": "", "product_description": ""},
 "smoke_test": {"offered": true, "choice": "", "how": ""},
 "checklist": [{"item": "", "kind": "posts", "done": false, "link": ""}]}
```

## 1. A domain (stop 1)

Draft 3 to 5 names from the product's name, its one-liner and the words its customers use: the short .com if it could exist, a verb plus the name (get, try, use), one other ending (.app, .co, .io) and one descriptive name. Each gets a one-line why (no price in it) and its search link: `https://www.namecheap.com/domains/registration/results/?domain=<name>`; the page adds GoDaddy's search link for each. Save them, then send them as a short list and, for someone who has never bought one, this in plain words:

- **What a domain is:** your own web address, rented by the year from a registrar. Your site stays where you put it online; the domain points to it. A free address comes with the hosting below (name.netlify.app), so buying one can wait.
- **Where to buy:** a registrar such as Namecheap or GoDaddy (the links above). They show the price and whether the name is taken. Launch can't check trademarks, and never buys anything: the student does it, in their own account.
- **Connecting it:** in the host they put the site on, its own "add a domain" steps (Netlify: Domain management, then Add a domain), then copy what it shows into the registrar's DNS settings.
- **After:** the renewal date and price (check both, turn on auto-renew), the padlock (SSL), which the host usually sets up, and changing the site later (Build, then /launch-public again, then publish the folder again; the domain stays).

launch.html shows the same part under "Your own domain, in plain words", adapted to their host. A typical price is shown only in `domain_cost`, a labelled fact: "from the checked sources" with the registrar's page, or "AI's guess, to test"; never in a `why`. Stop: **"Which one do you want to check first? Or say none for now."** Save `domain_pick` (empty for none).

## 2. The app online (stop 2)

**A web page** (`read.web_page` is true, or `product/index.html` exists): run `python3 "<plugin root>/shared/scripts/launch_page.py" site`. It copies only the web files into `launch-site/` and leaves out build notes and git. If it prints a `NOTE` about a build step, the steps say to run `npm run build` in `product/` and publish the folder it makes instead. Save `app` with `form` "web page", `host` "Netlify Drop" and these steps, adapted to the folder:

1. Launch copied your web files into the launch-site folder (it lists them). Your build notes stay private.
2. Open https://app.netlify.com/signup and make a free account (email or GitHub). You do this yourself. Without an account a Drop site stays behind a password until it's claimed.
3. Open https://app.netlify.com/drop and drag the launch-site folder onto the box.
4. When the address ending in netlify.app appears, open the project's configuration and change the project name to your name (or the closest one free).
5. Paste the address here so Claude can open it.

`note`: "GitHub Pages is the second free way: a public repository at github.com/new, upload the same files, then Settings, Pages, Deploy from a branch, main, root. The address is <user>.github.io/<repository>."

**What a stranger would meet (no question here).** `site` ends with `READY CHECK`: what a stranger would meet on the published page, such as a signup that sends the email nowhere (every signup lost), a backend address or key left as a placeholder (every signup lost; the check names the setting, never a key's value), sample wording a visitor would copy, or a look other than the brand's. Nothing is published yet, so don't ask whether to fix or publish. Save each in `app.ready` with its `id`, `what` and `build_request` (no decision), and tell them with the steps, in plain words: "You can put it online now to try it. Before you post about it, fix these in Build (paste each request into /build-make, about 10 minutes, then run /launch-public again to copy the page): <each finding in one line>. They're on your checklist, before the profiles and posts." The checklist puts a lost signup and sample wording before the profiles and posts, and a look fix at the end as "when you can". Write the posts for the page as it will be once fixed.

Send the steps. Stop: **"Put it online with these steps, then paste the address here, or say later."** ("Not yet" or "I haven't published" is "later".) When they paste it, open it with your web fetch or browser tool. It loads: `loads` true, `checked_on` today, `seen` its main heading, word for word, and tell them what you saw; launch.html then shows the address with a QR code. It doesn't: `loads` false, say what you saw (an error, a password page) and the one step most likely missed. "Later" leaves `address` empty.

**Not a web page:** `form` says what it is. A phone app or an extension: say "Putting it in the app stores or the Chrome store takes accounts, review and often a fee, so it's not part of today"; the steps are a 30-second screen recording of it working, and the smoke test page below as its public page. No product yet (a service, something physical, nothing built): `form` "no product yet", and the smoke test page below is its public page, saying plainly what is coming and when. No address stop.

## 3. LinkedIn and Instagram (stop 3)

Write both kits in the brand's voice (`brand.guide` if done, otherwise the student's own words), for the customer in `customer` or `read.who`, where the first customers are (`area`, if known). Never invent users, numbers, press or reviews. If it's a student project using sample data, the about text says so plainly.

- **Names:** the product's name (Instagram's name field may add a few words: "Keyback | deposit letters").
- **Handle ideas:** 3 each. Instagram: a to z, 0 to 9, full stops and underscores, 30 at most.
- **LinkedIn tagline:** 120 characters at most. **About:** what it does, for whom, where it stands; 2,000 at most, aim for 500 to 900.
- **Instagram bio:** 150 characters at most, ending with what to do (the link in bio).
- **Three posts each:** 1, what it is, who it's for and the link; 2, the problem in the customer's terms (interview counts copied from `launch_page.py counts`, never an interview quote without the person's OK; from sample interviews, the post says so of the interviews in its own words, "in 3 sample interviews, made up for practice" (a "free sample" or "made up our minds" doesn't say so), or leaves the number out); 3, one ask (try it, Build's ask, or "what would stop you from using it?"). Write `{address}` where the web address goes: the page fills it in once Claude has seen it load. No other placeholder. Instagram posts also get an `image_line`: the few words drawn on the post's image, 90 characters at most, best under 8 words. Three hashtags at most.

Save. The page script draws, at the exact sizes, the LinkedIn logo (400 x 400) and cover (1128 x 191), the Instagram profile picture (320 x 320) and one 1080 x 1350 image per Instagram post, in the brand look if the branding guide is done (otherwise in a plain look, and /launch-brand redraws them). Each has a Save PNG button in launch.html. The lines on each image are spaced and placed by the letters' own height in that typeface, and each image checks itself: no line touching another, a bar or the edge, and the profile picture inside the circle Instagram crops it to. A note under an image means its words don't fit at a readable size: shorten its `image_line` and save again. Send the kit as text, then the steps:

- **LinkedIn Page** (needs the student's own LinkedIn profile): open https://www.linkedin.com/company/setup/new/, choose Company, fill in the name, the address linkedin.com/company/<handle>, the website, industry, size and type, upload the logo, paste the tagline, then Create page. Then edit the page: the cover image and the About text. Post the three posts over the first week.
- **Instagram:** sign up at https://www.instagram.com/accounts/emailsignup/ (or in the app: your profile, then Add account). Then Settings, Account type and tools, Switch to professional account. Add the profile picture, the bio and the website link, then post the three images with their captions.

Stop: **"Here's your LinkedIn and Instagram kit. Open launch.html, section Make it public, to see the images. Change anything, or say it's good."** Apply changes and save.

## 4. Shopify (only for a physical product)

If `read` makes it clear the product isn't physical, set `applies` false with a one-line why and ask nothing. If it's unclear, stop: **"Do you sell a physical product, something you ship or hand over?"** On a yes: `product_title`, a `product_description` (what it is, who it's for, what's in the box, sizes; no invented claims or reviews) and these steps: start a free trial at https://www.shopify.com; Products, then Add product: title, description, photos, price (the student's pick from their pricing, if done), then Save; Online Store, then Themes, to pick a look; Shopify asks for a paid plan before real orders, and that call is theirs.

## 5. A smoke test (stop 4)

Say: "Want to measure first interest? The Smoke Test skill from the Berkley Center builds a page that counts visits (GoatCounter) and signups (Tally), so you can count against your success mark: <read.success_mark, or 'a mark you set'>. In a new chat, say 'use the smoke-test skill'. If you don't have it, ask your instructor." Stop: **"Run a smoke test: yes, later or no?"** Save `choice` and `how` (that paragraph, in one line).

## 6. The checklist, and the end

Write `checklist`: one item per thing still to do or done, each with its link and `kind`: "domain", "put it online", "smoke test", "profiles" (the LinkedIn Page, the Instagram account), "posts", "shop" or "other". The page sorts them in that order, with the Build fixes from the ready check placed by the script, so the smoke test that counts interest is set up before anything sends people to the page. Mark `done` true only for what you saw (the address loaded) or the student said they did. Then end as in rules.md, "Ending every option": if the deck was agreed before this, the save names the slides to redo.
