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
