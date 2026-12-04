"""Fictional demonstration fixtures for Cyberstead (plain data, no DB logic).

Consumed by scripts/seed.py (task 13.2). Everything here is invented: no real
people, brands or sites. Links use example.com (reserved for documentation).

Structure
- DEMO_PASSWORD: the one documented demo password shared by every demo user.
- HOMESTEADS: list of dicts, one per demo Homestead. `updates` is ordered
  oldest to newest; `hours_ago` is relative to seeding time. The newest update
  gives `published_at`; every update becomes a publication activity entry.
  `category`/`tags` are predefined AI metadata, so seeding never calls Bedrock.
- `bannerswap` (optional per entry): {"enabled", "auto_tagline", "config"
  (Banner_Config dict or None for derived defaults), "stored_tagline",
  "tagline_source" ("default"|"ai"|"custom")}. Entries without it do not
  participate in BannerSwap.
- ACCEPTED_FRIENDSHIPS / PENDING_REQUESTS: (requester, addressee) usernames.
"""

DEMO_PASSWORD = "cyberstead-demo-1998"

HOMESTEADS = [
    # ------------------------------------------------------------------ QuarterMile
    {
        "username": "turbo_tony",
        "title": "Tony's Turbo Garage",
        "category": "QuarterMile",
        "tags": ["classic cars", "turbocharging", "car restoration", "road trips"],
        "visitor_count": 1342,
        "bannerswap": {
            "enabled": True,
            "auto_tagline": False,
            "config": {
                "title": "Tony's Turbo Garage",
                "colour_bg": "#000000",
                "colour_text": "#ffff00",
                "background": "flames",
                "font": "Impact",
                "icon": "fire",
                "layout": "classic",
                "cta": "GO!",
            },
            "stored_tagline": "Boost is a lifestyle.",
            "tagline_source": "custom",
        },
        "content_md": """# Welcome to Tony's Turbo Garage!!!

Hi, I'm Tony. I have owned the same rusty hatchback since 1991 and I am
slowly bolting a turbocharger onto it. This site is the log.

## Current project: the Blue Beast

* 1.6 litre engine, now with a **bigger turbo** than it deserves
* New exhaust manifold (welded it myself, mostly straight)
* Brakes: *still the old ones.* Working on it!

## Rebuild diary

**Week 6:** The turbocharger arrived and it is **huge**. My neighbour asked if
I was building a jet.

**Week 7:** Boost leak. Found it. It was a loose hose clamp. Always the clamp.

## Cool links

* [Torque Talk Message Board](https://example.com/torque-talk)
* [Nuts and Bolts Swap Meet](https://example.com/swap-meet)

Every summer I drive the Blue Beast to the coast. See my friend Marge's
road trip pages through the webring below!
""",
        "customisation": {
            "background": "brushed-metal",
            "font": "Impact",
            "colours": {"background": "#222222", "text": "#f2f2f2",
                        "heading": "#ff9900", "link": "#66ccff", "visited": "#cc99ff"},
            "banner": "construction",
            "divider": "flames",
            "decorations": ["fire", "spinning-cd"],
            "badges": ["best-viewed-800x600", "built-with-kiro", "optimized-for-56k"],
            "counter": "mechanical",
            "marquee": "BOOST LEAK FIXED!!! New turbo diary entry below!!!",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 20, "summary": "Opened the garage with a first look at the Blue Beast project."},
            {"hours_ago": 24 * 9, "summary": "Added a diary section about fitting a larger turbocharger."},
            {"hours_ago": 5, "summary": "Fixed a boost leak and updated the rebuild diary."},
        ],
    },
    # ------------------------------------------------------------------ ScenicRoute
    {
        "username": "marge_roadtrips",
        "title": "Marge's Great American Road Trips",
        "category": "ScenicRoute",
        "tags": ["road trips", "travel", "roadside attractions", "national parks", "camping"],
        "visitor_count": 877,
        "bannerswap": {
            "enabled": True,
            "auto_tagline": True,
            "config": None,
            "stored_tagline": "Two thousand miles of roadside pie.",
            "tagline_source": "ai",
        },
        "content_md": """# Marge's Great American Road Trips

Welcome, fellow travellers. I have driven 41,000 miles in a station wagon
and I would like to tell you about all of them.

## Trip reports

### Coast to coast, summer 1997

Twelve days, nine motels, one very large fibreglass trout. Highlights:

1. The giant trout (it is *enormous*)
2. A diner with a pie case taller than me
3. A dark-sky campsite where the stars looked fake

### Desert loop, spring 1998

Packed too little water, learned a lesson, wrote it down for you.

## Road trip tips

* Always carry a paper map
* Never pass a roadside attraction sign without stopping
* Check the tyre pressure before the hills

Want a good recommendation? Ask in my [guestbook](https://example.com/guestbook-help)!
""",
        "customisation": {
            "background": "clouds",
            "font": "Georgia",
            "colours": {"background": "#e8f4ff", "text": "#1a1a1a",
                        "heading": "#003366", "link": "#0000ee", "visited": "#551a8b"},
            "banner": "none",
            "divider": "bevel",
            "decorations": ["spinning-globe"],
            "badges": ["made-for-the-www", "best-viewed-in-a-web-browser"],
            "counter": "digital",
            "marquee": "Trip report from the desert loop is now online!",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 30, "summary": "Published the coast to coast trip report."},
            {"hours_ago": 24 * 12, "summary": "Added a desert loop trip report and packing tips."},
            {"hours_ago": 30, "summary": "Added a road trip tips section."},
        ],
    },
    # ------------------------------------------------------------------ ScenicRoute (astronomy)
    {
        "username": "starry_sue",
        "title": "Sue's Sky Watch",
        "category": "ScenicRoute",
        "tags": ["astronomy", "telescopes", "stargazing", "dark sky parks", "road trips"],
        "visitor_count": 604,
        "bannerswap": {
            "enabled": True,
            "auto_tagline": True,
            "config": None,
            "stored_tagline": "",
            "tagline_source": "default",
        },
        "content_md": """# Sue's Sky Watch

*An amateur astronomy page by an enthusiastic beginner.*

## My equipment

| Item | Notes |
| --- | --- |
| 6 inch reflector | Bought second-hand, needs a new focuser |
| Red torch | Keeps my night vision |
| Folding chair | Essential |

## Observing log

* **Jupiter** - four moons visible, one cloud
* **Orion Nebula** - looks like a smudge, a lovely smudge
* **A satellite** - I waved at it

## Dark sky trips

The best skies are far from town, so I plan my observing around road trips.
I love hearing about good dark spots: [tell me yours](https://example.com/dark-sky-list).
""",
        "customisation": {
            "background": "starfield",
            "font": "Trebuchet MS",
            "colours": {"background": "#000000", "text": "#ffffff",
                        "heading": "#ffff00", "link": "#66ccff", "visited": "#cc99ff"},
            "banner": "none",
            "divider": "stars",
            "decorations": ["sparkling-stars", "flying-saucer"],
            "badges": ["best-viewed-800x600", "valid-html-4"],
            "counter": "digital",
            "marquee": "Clear skies tonight!",
            "webring_panel": True,
            "guestbook": False,
        },
        "updates": [
            {"hours_ago": 24 * 14, "summary": "Listed telescope equipment and a first observing log."},
            {"hours_ago": 60, "summary": "Added observations of Jupiter and the Orion Nebula."},
        ],
    },
    # ------------------------------------------------------------------ CouchDistrict (UFO)
    {
        "username": "mulder_wannabe",
        "title": "THE TRUTH IS SOMEWHERE ON THIS PAGE",
        "category": "CouchDistrict",
        "tags": ["ufos", "sci-fi tv", "conspiracy theories", "episode guides"],
        "visitor_count": 2219,
        "content_md": """# !!! THE TRUTH IS OUT THERE !!!

## **WELCOME, EARTHLING**

I have watched every episode of every sci-fi show **three times** and I have
**questions**.

### SIGHTINGS (UNVERIFIED)

* A light in the sky on Tuesday (probably a plane)
* A *very* suspicious cloud
* My cat stared at the wall for ten minutes (**NOT A COINCIDENCE**)

### EPISODE GUIDE

1. The one with the corridor
2. The one with the mysterious pie
3. The one where nothing happens but it is **spooky**

### LINKS

[Believe Network](https://example.com/believe) | [Area 52 Fan Page](https://example.com/area-52) | [Moth Man Memorial](https://example.com/moth)

**THEY DON'T WANT YOU TO READ THIS PAGE. YOU ARE READING IT.**
""",
        "customisation": {
            "background": "neon-geometry",
            "font": "Courier New",
            "colours": {"background": "#001a00", "text": "#00ff00",
                        "heading": "#ff0000", "link": "#ffff00", "visited": "#ff00ff"},
            "banner": "warning-sign",
            "divider": "stripes",
            "decorations": ["flying-saucer", "spinning-question-mark", "rotating-computer", "sparkling-stars"],
            "badges": ["artificially-intelligent", "permanently-under-construction",
                       "best-viewed-800x600", "y2k-compliant"],
            "counter": "mechanical",
            "marquee": "THEY ARE WATCHING *** NEW SIGHTINGS EVERY TUESDAY *** DO NOT TRUST THE PIE",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 25, "summary": "Opened with a list of unverified sightings."},
            {"hours_ago": 24 * 6, "summary": "Added an episode guide for a sci-fi show."},
            {"hours_ago": 2, "summary": "Added a suspicious cloud to the sightings list."},
        ],
    },
    # ------------------------------------------------------------------ SiliconSwamp
    {
        "username": "rom_hoarder",
        "title": "The Motherboard Museum",
        "category": "SiliconSwamp",
        "tags": ["vintage computers", "hardware collecting", "motherboards", "retro hardware"],
        "visitor_count": 1530,
        "content_md": """# The Motherboard Museum

A catalogue of beige boxes, expansion cards and assorted circuit boards
rescued from skips. Please wipe your feet.

## Collection highlights

* A 486 tower with a working turbo button
* Sixteen sound cards, none of them compatible with each other
* One mystery card nobody can identify

## Restoration notes

1. Open the case (carefully)
2. Remove the dust (mostly cat hair)
3. Replace the dead battery
4. Boot to a blinking cursor and feel joy

## Wanted

Any 5.25 inch drives, ISA cards or manuals. I will swap for stickers.

Contact the curator through the guestbook or [the swap list](https://example.com/swap-list).
""",
        "customisation": {
            "background": "circuit-board",
            "font": "Verdana",
            "colours": {"background": "#003300", "text": "#ccffcc",
                        "heading": "#66ff66", "link": "#99ffff", "visited": "#ffccff"},
            "banner": "permanent",
            "divider": "metallic",
            "decorations": ["rotating-computer"],
            "badges": ["best-viewed-800x600", "valid-html-4", "optimized-for-56k"],
            "counter": "digital",
            "marquee": "Now accepting donations of beige.",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 40, "summary": "Opened the museum with a list of collection highlights."},
            {"hours_ago": 24 * 10, "summary": "Added restoration notes for a 486 tower."},
            {"hours_ago": 18, "summary": "Added a wanted list for ISA cards and drives."},
        ],
    },
    # ------------------------------------------------------------------ DustyAttic
    {
        "username": "dusty_dave",
        "title": "Dave's Dusty Arcade Attic",
        "category": "DustyAttic",
        "tags": ["vintage computers", "arcade", "memorabilia", "pinball", "collectibles"],
        "visitor_count": 731,
        "bannerswap": {
            "enabled": True,
            "auto_tagline": True,
            "config": {
                "title": "Dave's Arcade Attic",
                "colour_bg": "#330066",
                "colour_text": "#00ffff",
                "background": "neon-geometry",
                "font": "Trebuchet MS",
                "icon": "spinning-cd",
                "layout": "badge-left",
                "cta": "NEW!",
            },
            "stored_tagline": "Tilt is not a bug.",
            "tagline_source": "ai",
        },
        "content_md": """# Dave's Dusty Arcade Attic

Everything in my attic is vintage. None of it is junk. My family disagrees.

## The collection

* Two arcade cabinets (one works)
* A pinball machine with a stuck flipper
* A box of tokens from places that no longer exist
* A home computer with a tape drive that **screams**

## Latest find

Found a score sheet from a local arcade, dated 1989. My name is still on it.

## Visit

Check out [the token trading post](https://example.com/token-trading) and say hello.
""",
        "customisation": {
            "background": "checkerboard",
            "font": "Comic Sans MS",
            "colours": {"background": "#ffff66", "text": "#990000",
                        "heading": "#ff0000", "link": "#0000cc", "visited": "#660066"},
            "banner": "cones",
            "divider": "rainbow",
            "decorations": ["spinning-cd", "animated-arrow"],
            "badges": ["made-for-the-www", "permanently-under-construction"],
            "counter": "mechanical",
            "marquee": "Token swap this weekend!",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 18, "summary": "Listed the arcade cabinets and pinball machine."},
            {"hours_ago": 24 * 3, "summary": "Added a find: an old arcade score sheet."},
        ],
    },
    # ------------------------------------------------------------------ PwnagePlaza
    {
        "username": "pixel_pete",
        "title": "PIXEL PETE'S RETRO GAMING SHRINE",
        "category": "PwnagePlaza",
        "tags": ["retro gaming", "arcade", "rpg", "speedrunning", "game collecting"],
        "visitor_count": 3011,
        "bannerswap": {
            "enabled": True,
            "auto_tagline": False,
            "config": None,
            "stored_tagline": "Insert coin to continue.",
            "tagline_source": "custom",
        },
        "content_md": """# PIXEL PETE'S RETRO GAMING SHRINE

## **TOP 5 GAMES OF ALL TIME**

1. A platformer about a hedgehog-shaped squirrel
2. A role playing game with a **20 hour** intro
3. A puzzle game about falling blocks
4. A racing game with one track
5. The arcade cabinet at the bowling alley

### PERSONAL BESTS

* Beat the whole RPG in 11 hours (**NEW RECORD!!**)
* Cleared the puzzle game level 30 (my thumb still hurts)

### CHEAT CODES

Up, up, down, down. You know the rest.

**Sign my guestbook if you beat my score!!!**
[High scores](https://example.com/high-scores)
""",
        "customisation": {
            "background": "rainbow-gradient",
            "font": "Comic Sans MS",
            "colours": {"background": "#ff66cc", "text": "#330033",
                        "heading": "#660099", "link": "#6600cc", "visited": "#990066"},
            "banner": "warning-sign",
            "divider": "rainbow",
            "decorations": ["dancing-baby-robot", "spinning-cd", "sparkling-stars", "animated-arrow", "fire"],
            "badges": ["best-viewed-800x600", "ai-ready", "y2k-compliant", "artificially-intelligent"],
            "counter": "digital",
            "marquee": "NEW RECORD!!! NEW RECORD!!! NEW RECORD!!! NEW RECORD!!! NEW RECORD!!!",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 22, "summary": "Opened the shrine with a list of favourite games."},
            {"hours_ago": 24 * 7, "summary": "Added cheat codes and a personal bests list."},
            {"hours_ago": 8, "summary": "Posted a new record for finishing an RPG."},
        ],
    },
    # ------------------------------------------------------------------ MoshPit (metal)
    {
        "username": "thrash_terry",
        "title": "TERRY'S TEMPLE OF THRASH",
        "category": "MoshPit",
        "tags": ["heavy metal", "thrash metal", "concerts", "guitars", "band t-shirts"],
        "visitor_count": 945,
        "bannerswap": {
            "enabled": True,
            "auto_tagline": False,
            "config": None,
            "stored_tagline": "Louder than your neighbours.",
            "tagline_source": "custom",
        },
        "content_md": """# TERRY'S TEMPLE OF THRASH

## \\m/ LOUD IS GOOD \\m/

Welcome to the only page on the web that is **LOUDER** than your neighbours.

### GIG REVIEWS

* **Basement show, Friday:** Ears ringing. 10/10.
* **Festival, last summer:** Sunburn and glory.

### GEAR

A guitar with a skull sticker. A very small amplifier. A bigger amplifier
(borrowed).

### BANDS I LIKE

All of them, mainly the fast ones.

[Metal links](https://example.com/metal-links)
""",
        "customisation": {
            "background": "flames",
            "font": "Impact",
            "colours": {"background": "#000000", "text": "#ffffff",
                        "heading": "#ff0000", "link": "#ff9900", "visited": "#cc6600"},
            "banner": "none",
            "divider": "flames",
            "decorations": ["fire", "flying-saucer"],
            "badges": ["best-viewed-in-a-web-browser", "optimized-for-56k"],
            "counter": "mechanical",
            "marquee": "NO MERCY *** NEW GIG REVIEWS *** NO MERCY",
            "webring_panel": True,
            "guestbook": False,
        },
        "updates": [
            {"hours_ago": 24 * 16, "summary": "Added gig reviews from a basement show."},
            {"hours_ago": 24 * 1, "summary": "Added a gear section with a guitar and amplifier."},
        ],
    },
    # ------------------------------------------------------------------ MoshPit (home recording)
    {
        "username": "garage_gail",
        "title": "Gail's Garage Recordings",
        "category": "MoshPit",
        "tags": ["home recording", "amateur music", "guitars", "four-track tapes"],
        "visitor_count": 318,
        "content_md": """# Gail's Garage Recordings

I record songs on a four-track tape machine in the garage. They are not
perfect, but they are mine.

## Latest songs

1. *Rainy Bus Stop* (acoustic)
2. *Bad Haircut Blues*
3. *Static* (recorded during a thunderstorm, accidentally)

## How I record

* Guitar and voice on track one
* Everything else on track two
* Hiss on track three (free)

Tell me what you think in the guestbook. Be kind, I am sensitive.
""",
        "customisation": {
            "background": "solid",
            "font": "Georgia",
            "colours": {"background": "#fff8e7", "text": "#2b2b2b",
                        "heading": "#7a2e2e", "link": "#1a4d8f", "visited": "#6b3a7a"},
            "banner": "none",
            "divider": "bevel",
            "decorations": ["animated-envelope"],
            "badges": ["made-for-the-www"],
            "counter": "off",
            "marquee": "",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 11, "summary": "Shared the first batch of garage recordings."},
            {"hours_ago": 48, "summary": "Added a song recorded during a thunderstorm."},
        ],
    },
    # ------------------------------------------------------------------ HungryHollow (specific hobby)
    {
        "username": "toastmaster_ted",
        "title": "The Grilled Cheese Research Institute",
        "category": "HungryHollow",
        "tags": ["grilled cheese", "sandwiches", "recipes", "cooking experiments"],
        "visitor_count": 412,
        "content_md": """# The Grilled Cheese Research Institute

Founded in a kitchen, funded by bread.

## Current research

**Question:** Does the type of butter change the golden crunch?

**Method:** Eleven sandwiches.

**Result:** Yes. Also, I am full.

## Recipes

### The Classic

* Two slices of bread
* Cheese (more than you think)
* Butter, medium heat, patience

### The Experimental

Add pickles. Trust me.

[Cheese appreciation society](https://example.com/cheese-society)
""",
        "customisation": {
            "background": "brick",
            "font": "Verdana",
            "colours": {"background": "#ffdd88", "text": "#442200",
                        "heading": "#cc3300", "link": "#0033cc", "visited": "#663399"},
            "banner": "construction",
            "divider": "stripes",
            "decorations": ["animated-arrow"],
            "badges": ["valid-html-4", "made-for-the-www"],
            "counter": "digital",
            "marquee": "Sandwich results are in!",
            "webring_panel": False,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 13, "summary": "Opened the institute with a classic grilled cheese recipe."},
            {"hours_ago": 72, "summary": "Published results of an eleven sandwich butter experiment."},
        ],
    },
    # ------------------------------------------------------------------ ObscurityDept (cats)
    {
        "username": "whiskers_wendy",
        "title": "Wendy & the Three Cats",
        "category": "ObscurityDept",
        "tags": ["cats", "pets", "cat photos", "pet care"],
        "visitor_count": 689,
        "content_md": """# Wendy & the Three Cats

Hello! I live with three cats and they allow me to stay.

## Meet the cats

* **Biscuit** - orange, loud, loves boxes
* **Pepper** - black, sneaky, loves my keyboard
* **Duchess** - grey, regal, loves nobody (but me, a little)

## House rules

1. The cats own the sofa
2. Dinner is at 6 (4:30 if you ask them)
3. Do not be fooled by purring

Thanks for visiting! Say hi in my [guestbook](https://example.com/cat-guestbook).
""",
        "customisation": {
            "background": "paw-prints",
            "font": "Trebuchet MS",
            "colours": {"background": "#ffe6f0", "text": "#4a2040",
                        "heading": "#cc0066", "link": "#6600cc", "visited": "#990066"},
            "banner": "none",
            "divider": "stars",
            "decorations": ["sparkling-stars", "animated-envelope"],
            "badges": ["made-for-the-www", "best-viewed-in-a-web-browser"],
            "counter": "digital",
            "marquee": "Biscuit says hello!",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 28, "summary": "Introduced the three cats."},
            {"hours_ago": 24 * 4, "summary": "Added a list of house rules."},
        ],
    },
    # ------------------------------------------------------------------ ObscurityDept (aquarium)
    {
        "username": "reef_ruth",
        "title": "Ruth's Aquarium Journal",
        "category": "ObscurityDept",
        "tags": ["aquariums", "tropical fish", "pets", "water chemistry"],
        "visitor_count": 256,
        "content_md": """# Ruth's Aquarium Journal

A tidy journal of one 55 gallon tank and the fish who live in it.

## Inhabitants

* Six neon tetras
* Two corydoras
* One snail (unplanned)

## Maintenance schedule

| Day | Task |
| --- | --- |
| Monday | Feed, check temperature |
| Wednesday | Test water |
| Saturday | 25 percent water change |

## Notes

The snail has settled in, so I am calling it a feature.
""",
        "customisation": {
            "background": "solid",
            "font": "Arial",
            "colours": {"background": "#e6f2ff", "text": "#112233",
                        "heading": "#004488", "link": "#0000ee", "visited": "#551a8b"},
            "banner": "none",
            "divider": "none",
            "decorations": [],
            "badges": ["valid-html-4"],
            "counter": "digital",
            "marquee": "",
            "webring_panel": True,
            "guestbook": False,
        },
        "updates": [
            {"hours_ago": 24 * 35, "summary": "Opened the journal with a list of tank inhabitants."},
            {"hours_ago": 24 * 8, "summary": "Added a weekly maintenance schedule and snail notes."},
        ],
    },
]

# Accepted friendships (requester, addressee).
# Ring A (4 members): turbo_tony - marge_roadtrips - starry_sue - mulder_wannabe
# Ring B (3 members): rom_hoarder - dusty_dave - pixel_pete
ACCEPTED_FRIENDSHIPS = [
    ("turbo_tony", "marge_roadtrips"),
    ("marge_roadtrips", "starry_sue"),
    ("starry_sue", "mulder_wannabe"),
    ("rom_hoarder", "dusty_dave"),
    ("dusty_dave", "pixel_pete"),
]

# Pending requests (requester, addressee). Pending never forms rings.
PENDING_REQUESTS = [
    ("thrash_terry", "turbo_tony"),        # to a site that is in Ring A
    ("garage_gail", "thrash_terry"),
    ("toastmaster_ted", "rom_hoarder"),    # to a site that is in Ring B
]

# ---------------------------------------------------------------- Webrings
# WEBRINGS: stored webrings other than the two converted friendship rings
# (those are created by convert_friendship_rings and are named
# "<creator's title> and Neighbours": see CONVERTED_RING_NAMES).
# Each entry: name, description, origin ("manual" or "ai"), creator (username,
# manual only) and members as (username, status, explanation). Explanations
# are the Ringmaster's stored reasons (AI rings only) and mention only tags
# or updates of the Homestead they describe. Statuses: accepted, invited,
# declined, left. Text is original and fictional; seeding validates it with
# the same rules as live AI output.
CONVERTED_RING_NAMES = (
    "Tony's Turbo Garage and Neighbours",      # turbo_tony, marge_roadtrips, starry_sue, mulder_wannabe
    "The Motherboard Museum and Neighbours",   # rom_hoarder, dusty_dave, pixel_pete
)

WEBRINGS = [
    {
        "name": "Basement Tapes Collective",
        "description": "Loud guitars, four-track hiss and band shirts. Bring your own earplugs.",
        "origin": "manual",
        "creator": "garage_gail",
        "members": [
            ("garage_gail", "accepted", None),
            ("thrash_terry", "accepted", None),
        ],
    },
    {
        "name": "The Analog Afterlife",
        "description": "Obsolete on purpose: old computers, arcade cabinets, tape machines and the people who keep them alive.",
        "origin": "ai",
        "members": [
            ("rom_hoarder", "accepted", "Your vintage computers and motherboard collection sit at the heart of this ring."),
            ("dusty_dave", "accepted", "Your vintage computers, arcade games and memorabilia connect hardware and nostalgia."),
            ("pixel_pete", "accepted", "Your arcade and game collecting pages fit a ring about keeping old machines running."),
            ("garage_gail", "invited", "Your four-track tapes are the audio cousin of the vintage hardware collected here."),
            ("thrash_terry", "invited", "Your band t-shirts and concert memorabilia suit a ring of people who collect the past."),
        ],
    },
    {
        "name": "Road Trip Stargazers",
        "description": "Long drives to dark places, with a telescope in the boot.",
        "origin": "ai",
        "members": [
            ("marge_roadtrips", "accepted", "Your road trips and national parks lead to the darkest skies."),
            ("starry_sue", "accepted", "Your stargazing and dark sky parks pair well with road trip planning."),
            ("turbo_tony", "left", "Your road trips tag shares a highway with these travellers."),
            ("mulder_wannabe", "invited", "Your UFO episode guides belong under the same night sky as these stargazers."),
        ],
    },
    {
        "name": "Pets and Test Tubes Society",
        "description": "Careful hobbyists who keep creatures happy and measure everything twice.",
        "origin": "ai",
        "members": [
            ("reef_ruth", "accepted", "Your tropical fish and water chemistry notes show the careful side of pet keeping."),
            ("whiskers_wendy", "accepted", "Your cat photos and pet care pages share the pets tag with the aquarium keepers."),
            ("toastmaster_ted", "declined", "Your cooking experiments are the same patient method applied to sandwiches."),
        ],
    },
]

# BOARD_POSTS: (ring name, username, message, hours_ago). Authors must be
# accepted members of the ring.
BOARD_POSTS = [
    ("Tony's Turbo Garage and Neighbours", "turbo_tony", "Welcome to the ring! Blue Beast update soon. The turbo is bigger than the car.", 70),
    ("Tony's Turbo Garage and Neighbours", "starry_sue", "Clear skies Saturday. Anyone driving past the dark sky park, wave at my telescope.", 40),
    ("Tony's Turbo Garage and Neighbours", "marge_roadtrips", "Route 66 diary has a new page. Snacks recommended.", 12),
    ("The Analog Afterlife", "rom_hoarder", "Found another box of 486 motherboards. Do not tell my family.", 30),
    ("The Analog Afterlife", "pixel_pete", "Anyone know a good source for arcade joystick springs?", 20),
    ("The Analog Afterlife", "dusty_dave", "Pete: try the pinball swap meet. Bring cash and a tall friend.", 6),
    ("Basement Tapes Collective", "garage_gail", "New four-track demo is up. It sounds like a cassette in a washing machine, as intended.", 15),
    ("Basement Tapes Collective", "thrash_terry", "Playing it loud right now. The neighbours have been informed.", 3),
]
# ------------------------------------------------------------ Webring input
# EXTRA_HOMESTEADS: optional extra dataset ("Webring input"), seeded only when
# asked for. Nine fictional Homesteads in three clusters of three. Each cluster
# shares a specific theme that crosses Neighbourhood lines and deliberately
# differs from the themes of the seeded rings. None of these sites belongs to
# any webring or friendship: they exist so the real Ringmaster has genuinely
# new communities to discover. Same entry format as HOMESTEADS (no bannerswap).
#   Cluster A, "Make it, don't buy it" (metal fabrication and hand-built restoration):
#     weld_wizard_wes (QuarterMile), casemod_carla (SiliconSwamp), valve_vera (DustyAttic)
#   Cluster B, "Urban exploration and industrial history":
#     lens_and_rust_lou (ScenicRoute), gasworks_gordon (DustyAttic), derelict_dee (ObscurityDept)
#   Cluster C, "Elaborate late-night personal projects":
#     cabinet_cass (PwnagePlaza), solder_sam (MoshPit), midnight_mabel (HungryHollow)
EXTRA_HOMESTEADS = [
    # ------------------------------------------------- Cluster A: fabrication
    {
        "username": "weld_wizard_wes",
        "title": "Wes's Weld and Fabricate Shed",
        "category": "QuarterMile",
        "tags": ["metal fabrication", "welding", "hand-built restoration", "custom car parts", "scratch-built"],
        "visitor_count": 264,
        "content_md": """# WES'S WELD AND FABRICATE SHED
If it is broken, I will weld it. If it does not exist, I will **make it**.
## Current job: a 1968 coupe bumper
The chrome shop wanted a fortune, so I am rolling a replacement bumper from
flat steel in my shed. Fabrication tips so far:
* Measure twice, tack once, curse often
* A cheap English wheel is worth every penny
* Hand-built beats bolt-on
## Shed rules
1. Goggles on
2. Tea breaks are compulsory
3. Never fabricate on an empty stomach
[Metalworking forum](https://example.com/metal-forum)
""",
        "customisation": {
            "background": "brushed-metal",
            "font": "Impact",
            "colours": {"background": "#333333", "text": "#eeeeee",
                        "heading": "#ff6600", "link": "#66ccff", "visited": "#cc99ff"},
            "banner": "warning-sign",
            "divider": "stripes",
            "decorations": ["fire"],
            "badges": ["best-viewed-800x600", "made-for-the-www"],
            "counter": "mechanical",
            "marquee": "NEW BUMPER ROLLED THIS WEEKEND!!!",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 15, "summary": "Opened the shed with a first look at fabricating a coupe bumper by hand."},
            {"hours_ago": 24 * 3, "summary": "Added notes on rolling steel and welding a hand-built replacement part."},
        ],
    },
    {
        "username": "casemod_carla",
        "title": "Carla's Custom Case Mods",
        "category": "SiliconSwamp",
        "tags": ["computer case modding", "metal fabrication", "scratch-built", "custom enclosures", "hand-built restoration"],
        "visitor_count": 531,
        "content_md": """# Carla's Custom Case Mods
Welcome! I cut, bend and paint computer cases until they stop looking like
beige boxes.
## Project: the Copper Tower
* Hand-bent copper tubing for the cooling loop
* Side panel fabricated from sheet aluminium
* Wiring tidied until it could be exhibited
## Lessons learned
**Fabrication is slow.** A good bend takes an afternoon. A bad bend takes the
rest of the week. I restore old cases too: this month, a tired tower with a
new hand-made front panel.
""",
        "customisation": {
            "background": "circuit-board",
            "font": "Trebuchet MS",
            "colours": {"background": "#001a1a", "text": "#ccffee",
                        "heading": "#33ffcc", "link": "#ffcc00", "visited": "#ff99cc"},
            "banner": "none",
            "divider": "metallic",
            "decorations": ["rotating-computer"],
            "badges": ["optimized-for-56k", "valid-html-4"],
            "counter": "digital",
            "marquee": "",
            "webring_panel": True,
            "guestbook": False,
        },
        "updates": [
            {"hours_ago": 24 * 22, "summary": "Started the Copper Tower case mod with hand-bent cooling tubing."},
            {"hours_ago": 24 * 6, "summary": "Fabricated a new aluminium side panel and restored an old tower case."},
        ],
    },
    {
        "username": "valve_vera",
        "title": "Vera's Valve Radio Restoration Bench",
        "category": "DustyAttic",
        "tags": ["vintage radio restoration", "hand-built restoration", "metal fabrication", "scratch-built", "valves"],
        "visitor_count": 189,
        "content_md": """# Vera's Valve Radio Restoration Bench
Every radio on this page was dead when it arrived. Now they hum.
## On the bench
* A 1950s wooden set with a cracked dial
* A cabinet I am **re-veneering by hand**
* One chassis where I fabricated a missing bracket from brass strip
## Method
Clean, test, replace the capacitors, then listen. I make parts when none can be
found, because waiting for a catalogue is not restoring.
*Please do not touch the high voltage bits.*
""",
        "customisation": {
            "background": "marble",
            "font": "Georgia",
            "colours": {"background": "#f5efe0", "text": "#2b1d0e",
                        "heading": "#7a3e00", "link": "#0000ee", "visited": "#551a8b"},
            "banner": "none",
            "divider": "bevel",
            "decorations": [],
            "badges": ["made-for-the-www"],
            "counter": "digital",
            "marquee": "",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 28, "summary": "Opened the bench with a cracked-dial wooden radio."},
            {"hours_ago": 24 * 10, "summary": "Added a section on fabricating a brass bracket and hand-veneering a cabinet."},
        ],
    },
    # ------------------------------------------- Cluster B: industrial history
    {
        "username": "lens_and_rust_lou",
        "title": "Lou's Lens and Rust: Urban Exploration Photography",
        "category": "ScenicRoute",
        "tags": ["urban exploration", "industrial history", "abandoned buildings", "photography", "derelict places"],
        "visitor_count": 702,
        "content_md": """# Lou's Lens and Rust
I photograph the places the guidebooks skip: mills, pump houses and empty
factories.
## Latest trip: the old cotton mill
Peeling paint, enormous iron beams, and a lot of pigeons. Photographs are on
the way once I scan the film.
## Explorer's code
1. Take only photographs
2. Leave only footprints
3. Tell someone where you are going
Always ask permission and never enter anywhere unsafe. History deserves a
careful visitor.
""",
        "customisation": {
            "background": "brick",
            "font": "Verdana",
            "colours": {"background": "#2a1f1a", "text": "#e6d8c8",
                        "heading": "#ffb066", "link": "#99ddff", "visited": "#cc99ff"},
            "banner": "cones",
            "divider": "stripes",
            "decorations": [],
            "badges": ["best-viewed-in-a-web-browser"],
            "counter": "mechanical",
            "marquee": "",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 30, "summary": "Opened the site with photographs of an empty pump house."},
            {"hours_ago": 24 * 4, "summary": "Added a cotton mill urban exploration report on abandoned industrial history."},
        ],
    },
    {
        "username": "gasworks_gordon",
        "title": "Gordon's Gasworks and Gadgets Archive",
        "category": "DustyAttic",
        "tags": ["industrial history", "factory memorabilia", "urban exploration", "abandoned buildings", "collecting"],
        "visitor_count": 418,
        "content_md": """# Gordon's Gasworks and Gadgets Archive
I collect small pieces of industrial history: foundry badges, factory time
cards, and a gas meter I am unreasonably proud of.
## Recently rescued
* Brass plate from a demolished ironworks
* Tin lunch box, 1950s, local mill
* A map of the old canal wharves
## Field trips
I walk the sites of closed factories and record what is left. See the
**Timeline** page for a year-by-year list of the works that vanished.
""",
        "customisation": {
            "background": "checkerboard",
            "font": "Times New Roman",
            "colours": {"background": "#e8e0c8", "text": "#222222",
                        "heading": "#663300", "link": "#0000ee", "visited": "#551a8b"},
            "banner": "none",
            "divider": "bevel",
            "decorations": ["spinning-globe"],
            "badges": ["valid-html-4", "best-viewed-800x600"],
            "counter": "digital",
            "marquee": "Closed factories remembered, one brass plate at a time.",
            "webring_panel": True,
            "guestbook": False,
        },
        "updates": [
            {"hours_ago": 24 * 40, "summary": "Opened the archive with a brass plate from a demolished ironworks."},
            {"hours_ago": 24 * 7, "summary": "Added an industrial history timeline and a field trip to closed factories."},
        ],
    },
    {
        "username": "derelict_dee",
        "title": "~*~ DEE'S DERELICT DREAMS ~*~",
        "category": "ObscurityDept",
        "tags": ["abandoned places", "urban exploration", "industrial history", "off-road trails", "derelict places"],
        "visitor_count": 96,
        "content_md": """# ~*~ DEE'S DERELICT DREAMS ~*~
## **ABANDONED PLACES!!!** *OLD FACTORIES!!!* __ROTTING RAILWAYS!!!__
Hi!!! I explore anywhere that has been left behind. I walk, I scramble, and
sometimes I take the old quarry track in my battered jeep.
### TOP FINDS
* A silent **railway sidings** full of wild flowers
* A **quarry crane** from 1937
* A disused brickworks (industrial history!!!)
### RULES!!!
Stay safe, stay legal, wear boots. *The past is WAITING.*
""",
        "customisation": {
            "background": "flames",
            "font": "Comic Sans MS",
            "colours": {"background": "#000000", "text": "#ffff00",
                        "heading": "#ff00ff", "link": "#00ffff", "visited": "#ff9900"},
            "banner": "flashing-notice",
            "divider": "rainbow",
            "decorations": ["flying-saucer", "sparkling-stars", "animated-arrow", "spinning-question-mark"],
            "badges": ["permanently-under-construction", "y2k-compliant", "artificially-intelligent"],
            "counter": "mechanical",
            "marquee": "ABANDONED PLACES!!! INDUSTRIAL RUINS!!! EXPLORE SAFELY!!!",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 12, "summary": "Opened the site with an abandoned railway sidings expedition."},
            {"hours_ago": 24 * 2, "summary": "Added a quarry crane and a disused brickworks to the urban exploration finds."},
        ],
    },
    # ---------------------------------- Cluster C: late-night personal projects
    {
        "username": "cabinet_cass",
        "title": "Cass's 3am Arcade Cabinet Build",
        "category": "PwnagePlaza",
        "tags": ["late-night projects", "arcade cabinet building", "obsessive prototyping", "woodworking", "scratch-built"],
        "visitor_count": 377,
        "content_md": """# Cass's 3am Arcade Cabinet Build
I am building an arcade cabinet from sheets of plywood. It is **far** too big
for the spare room and I regret nothing.
## Build log (entries written after midnight)
* Night 4: cut the side panels, then recut them
* Night 9: the joystick wiring made sense for ten minutes
* Night 13: painted the marquee at 2am. The paint is still wet
## Why 3am?
Day job. Night project. The cabinet is a very specific kind of obsession.
""",
        "customisation": {
            "background": "neon-geometry",
            "font": "Courier New",
            "colours": {"background": "#0a0020", "text": "#33ff99",
                        "heading": "#ff3399", "link": "#ffff33", "visited": "#cc99ff"},
            "banner": "permanent",
            "divider": "stars",
            "decorations": ["sparkling-stars", "spinning-cd"],
            "badges": ["best-viewed-800x600", "permanently-under-construction"],
            "counter": "digital",
            "marquee": "NIGHT 14: THE JOYSTICK WORKS (MOSTLY)",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 18, "summary": "Started the arcade cabinet build with a plywood cutting log."},
            {"hours_ago": 24 * 2, "summary": "Added late-night entries about wiring the joystick and painting the marquee."},
        ],
    },
    {
        "username": "solder_sam",
        "title": "Sam's Synth Shack",
        "category": "MoshPit",
        "tags": ["late-night projects", "synthesiser building", "obsessive prototyping", "electronics", "scratch-built"],
        "visitor_count": 245,
        "content_md": """# Sam's Synth Shack
I build synthesisers on the kitchen table after everyone has gone to bed.
## The Monolith (work in progress)
* Three oscillators, one of which behaves
* A filter board redone **four times**
* A wooden case I made out of an old wardrobe door
## Notes from 2am
Soldering at night is peaceful. Debugging at night is not. If it makes a
noise, it counts as music.
""",
        "customisation": {
            "background": "starfield",
            "font": "Verdana",
            "colours": {"background": "#000000", "text": "#ffffff",
                        "heading": "#ffff00", "link": "#66ccff", "visited": "#cc99ff"},
            "banner": "workers",
            "divider": "stars",
            "decorations": ["spinning-cd"],
            "badges": ["made-for-the-www"],
            "counter": "digital",
            "marquee": "",
            "webring_panel": True,
            "guestbook": False,
        },
        "updates": [
            {"hours_ago": 24 * 25, "summary": "Opened the shack with the first oscillator for a synthesiser build."},
            {"hours_ago": 24 * 5, "summary": "Added late-night notes on rebuilding the filter board four times."},
        ],
    },
    {
        "username": "midnight_mabel",
        "title": "Mabel's Midnight Kitchen Experiments",
        "category": "HungryHollow",
        "tags": ["late-night projects", "experimental cooking", "obsessive prototyping", "fermentation", "recipes"],
        "visitor_count": 158,
        "content_md": """# Mabel's Midnight Kitchen Experiments
Recipes tested between 11pm and 3am, when the kitchen belongs to me.
## Current obsession: the 72-hour loaf
* Day 1: mix, wait, panic
* Day 2: fold, wait, check the clock
* Day 3: bake at midnight, eat at once
## Rules
1. Write everything down
2. Change one thing at a time (I never do)
3. Share the failures too
Some of these dishes were **not** a success. All of them were a project.
""",
        "customisation": {
            "background": "clouds",
            "font": "Comic Sans MS",
            "colours": {"background": "#fff0f5", "text": "#4a1a33",
                        "heading": "#cc0066", "link": "#0000cc", "visited": "#660066"},
            "banner": "none",
            "divider": "rainbow",
            "decorations": ["animated-envelope"],
            "badges": ["ai-ready"],
            "counter": "mechanical",
            "marquee": "",
            "webring_panel": True,
            "guestbook": True,
        },
        "updates": [
            {"hours_ago": 24 * 14, "summary": "Opened the kitchen with a first late-night fermentation experiment."},
            {"hours_ago": 24 * 1, "summary": "Added the 72-hour loaf, a long late-night cooking project."},
        ],
    },
]
