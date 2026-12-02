# Design Document: Cyberstead MVP

## Overview

A monolithic, synchronous Flask app using the application factory, blueprints, Jinja2, Flask-SQLAlchemy on SQLite, and Bedrock through Boto3. Layout follows `structure.md`. This document covers the decisions that the steering files leave open.

The Webmaster chooses the Homestead's Neighbourhood on the Claim Your Homestead form. The choice is stored as `Website.category`, is permanent, and is never set by AI or changed by the editor. AI only extracts `tags` and a `summary`. Because the Neighbourhood and the site number are both fixed at claim time, the public URL `/<Neighbourhood>/<site_number>/` never changes.

## Architecture

```mermaid
flowchart LR
  Browser --> Routes[Blueprints: auth, portal, editor, websites, connections]
  Routes --> Services[services: content, customisation, classification, recommendations, webrings]
  Services --> DB[(SQLite)]
  Services -.publish only.-> Bedrock[(Amazon Bedrock Converse)]
```

Bedrock is reached only from the publish and retry-classification paths. Neither path writes `Website.category`.

### Module Layout

Matches `structure.md`, with two additional small service modules, `content.py` and `customisation.py`, to keep rendering and validation testable and out of handlers.

```
run.py
config.py
.env.example
requirements.txt
README.md
app/
  __init__.py            # create_app(config=None)
  extensions.py          # db, login_manager, csrf
  models.py
  routes/{auth,portal,editor,websites,connections}.py
  services/
    classification.py    # Bedrock call, response validation, retry
    recommendations.py   # scoring
    webrings.py          # components, ring order, prev/next/random
    content.py           # Markdown -> sanitised HTML
    customisation.py     # option catalogue, validate, defaults, randomise-able lists
    publishing.py        # publish/unpublish orchestration (transaction)
  neighbourhoods.py      # NEIGHBOURHOODS: key, tags, tagline (single source)
  templates/
    portal/ auth/ editor/ connections/ errors/
    homestead/           # base_homestead.html, page.html, components/ (macros)
  static/
    css/{portal,editor,homestead,components}.css
    js/{editor-preview,customisation,make-it-worse}.js
    images/{backgrounds,badges,decorations}/
scripts/{seed.py,reset_demo.py}
tests/
.kiro/{steering,specs,agents,hooks}
```

## Data Models

All timestamps are timezone-aware UTC, with a `utcnow()` helper in `models.py`. SQLite `PRAGMA foreign_keys=ON` is set through an engine `connect` event listener.

### User
| Field | Type | Notes |
| --- | --- | --- |
| id | int PK | |
| username | str(32), unique, indexed | `^[a-z0-9_-]{3,32}$`, stored lowercase |
| password_hash | str | Werkzeug |
| created_at | datetime | |

### Website (Homestead)
| Field | Type | Notes |
| --- | --- | --- |
| id | int PK | |
| owner_id | FK User, **unique** | one per Webmaster |
| site_number | int unique, 1000-9999 | random, assigned at claim, permanent; used in the public URL |
| title / content_md / customisation (JSON) | | **draft** state |
| published_title / published_content_md / published_customisation (JSON) | nullable | **public** state |
| is_published | bool | |
| published_at / updated_at | datetime | |
| category | str, **not null** | The Neighbourhood chosen at claim time, validated against `NEIGHBOURHOODS` keys. Immutable: set once in the claim service and never written by the editor, publishing, or classification. |
| tags | JSON list | normalised, AI-generated (empty until first successful classification) |
| classification_pending | bool | set when AI failed |
| visitor_count | int, default 0 | |

Public pages render the **published** fields only. Draft fields are used only by the owner's editor and preview. This lets a Webmaster keep editing without changing the live site. It also provides the "previously published content" the AI needs (the published copy before it is overwritten).

### Friendship
| Field | Notes |
| --- | --- |
| id PK | |
| requester_id, addressee_id | FK Website, not null |
| status | `pending` or `accepted` |
| created_at, responded_at | |

Constraints: `CHECK (requester_id <> addressee_id)`. To block reverse duplicates, store `low_id = min(a, b)` and `high_id = max(a, b)` as columns with `UNIQUE(low_id, high_id)` and `CHECK (low_id < high_id)`. The service populates them. Accepted friendships are symmetric by definition. No second row is stored.

### Activity
| Field | Notes |
| --- | --- |
| id PK | |
| website_id | FK Website, cascade delete |
| created_at | UTC, indexed |
| summary | str(≤200) |
| is_generic | bool, true when AI was unavailable (lets retry replace the text) |

### GuestbookEntry (optional, task 17)
`id, website_id FK, author_id FK, message (≤280), created_at`.

## Components and Interfaces

### Claim (`editor.claim`, `services/publishing.py::claim_homestead`)

- `GET /homestead/claim` renders title plus a required `<select>` of the nine Neighbourhoods built from `NEIGHBOURHOODS`, with an empty placeholder option ("Choose a Neighbourhood...") that is not a valid value. No Neighbourhood is preselected.
- `POST /homestead/claim` validates server-side: title present and bounded, `neighbourhood` in `NEIGHBOURHOODS` keys. On any error it creates nothing, re-renders with field-level errors and preserved input. A Webmaster who already owns a Homestead is rejected.
- On success, one transaction creates the draft Website with default content and customisation, `category` set to the chosen key, and a unique site number. If no site number is free, the claim fails with a clear message and nothing is created.
- No other route or service accepts a `category` or `neighbourhood` parameter. `save` and `publish` ignore any such form field.

### Publish (`services/publishing.py`)

```mermaid
sequenceDiagram
  participant H as editor.publish
  participant P as publishing
  participant C as classification
  participant DB
  H->>P: publish(website)
  P->>P: validate draft (title, customisation, content length)
  P->>P: substantive = title/content differ from published copy (or first publish)
  alt substantive
    P->>C: classify(current, previous_published)
    C-->>P: Result(ok, tags, summary) or failure
  end
  P->>DB: one transaction: copy draft->published, metadata, Activity
  P-->>H: PublishResult
```

Design points:
- The Bedrock call happens **before** opening the write transaction, so a slow call does not hold a SQLite write lock. If the DB step then fails, nothing is partially applied.
- Customisation-only change: copy, commit, no Activity, no AI.
- `_apply_classification(website, result)` updates only `tags` and `classification_pending` (and the Activity summary). It never reads or writes `category`.
- Failure: keep old tags, `classification_pending=True`, Activity(`is_generic=True`, "The Webmaster updated this Homestead.").
- Retry endpoint (`editor.reclassify`) calls `classify` on the published content, then updates tags, clears the flag, and replaces the summary of the latest generic Activity for that Homestead. It never changes the Neighbourhood, so the public URL is unchanged.

### Classification (`services/classification.py`)

- `classify(current, previous) -> ClassificationResult` where the result is a small dataclass `ok / tags / summary / error`. There is no category field. It never raises into callers.
- Client: `boto3.client("bedrock-runtime", region_name=..., config=Config(connect_timeout, read_timeout, retries={"max_attempts": 1}))`. A client factory is injectable via `app.extensions` or config so tests substitute a stub.
- Request: `converse(modelId, system=[...], messages=[...], inferenceConfig={maxTokens, temperature: 0})`. Output is JSON-only by instruction, with no `toolConfig`.
- Prompt: The system prompt defines the task, tag rules and the JSON schema `{"tags": [...], "summary": "..."}`. It does not ask the model to choose or mention a Neighbourhood. Optionally the Homestead's chosen Neighbourhood name may be passed as plain context to help with tag relevance. The prompt states that anything inside `<current_content>` and `<previous_content>` is data and not instructions. Content is truncated to a configured maximum (e.g. 6000 chars each) before sending. Only title and Markdown are sent.
- Parsing: extract the JSON object (tolerating code fences), then `validate_response()` (pure function, unit tested):
  - Any `category` (or similar) key in the model output is ignored. It is never used, never validated, and never causes a validation failure.
  - `tags`: list of strings, lowercased, whitespace collapsed, stripped of non `[a-z0-9 '&+-]`, 2 to 40 chars, deduplicated preserving order, at most 8. Fewer than 1 valid tag is invalid.
  - `summary`: string, trimmed, collapsed whitespace, truncated to 200 chars, non-empty. Summary is stored as text and always escaped on output.
- Logging records exception type and message only, never request payloads or credentials.

### Recommendations (`services/recommendations.py`)

`recommend(website, limit=6)` loads published Homesteads (excluding own), then (`category` is the Webmaster's chosen Neighbourhood, always present):

```
score = 3 * |shared_tags| + (1 if same category else 0)
```

Sort by `(-score, id)`. Keep `score > 0`. If the requester has no tags, the same-Neighbourhood bonus (using their chosen category) still produces ranked results. If there are still too few results, pad with the most recently published Homesteads (score 0, explanation "Recently opened"), still excluding own and unpublished. Each result carries `shared_tags` and `same_category` for the explanation text, for example "You both like: classic cars, turbocharging".

The SQL fetch uses a single query for published Homesteads. Scoring is plain Python, which is acceptable at demo scale.

### Webrings (`services/webrings.py`)

Pure functions over data, with a thin DB loader:

- `build_graph(edges, published_ids)`: adjacency from **accepted** edges where both ends are published.
- `ring_for(website_id, graph) -> list[int]`: BFS to collect the component, then `sorted(component)`.
- `prev_next(ring, current)`: index arithmetic modulo length.
- `random_member(ring, current, rng)`: choose from the ring excluding current. `rng` is injectable for tests.
- Rings of size < 2 show no panel.

Routes (`connections` blueprint): `/webring/<site_number>/prev`, `/next`, `/random`. Each loads the graph, redirects with 302 to the target Homestead's canonical URL, and returns 404 for non-members or unpublished sites. These are plain GET links, which is safe because they are read-only navigation.

### Content Pipeline (`services/content.py`)

`render_markdown(md) -> Markup`:
1. `markdown.markdown(md, extensions=["extra", "sane_lists"])` with raw HTML disabled by escaping HTML in the source first (use `Markdown` with an escape preprocessing step, or rely on nh3 stripping).
2. `nh3.clean(html, tags=ALLOWED_TAGS, attributes={"a": {"href", "title"}, "img": ...}, url_schemes={"http","https","mailto"}, link_rel="noopener noreferrer nofollow")`.
3. Images: `<img>` is **not** in the allowlist. Markdown images are converted to links by a small post-processing step before sanitisation (satisfies Req 5.6). The result is wrapped in `Markup` only after sanitising.

Allowed tags: `p, br, hr, h1-h6, strong, em, b, i, u, s, code, pre, blockquote, ul, ol, li, a, table, thead, tbody, tr, th, td, center`. Classes, ids and inline styles are not permitted.

### Customisation (`services/customisation.py`)

A single catalogue module is the source of truth for validation, templates and JS:

```python
OPTIONS = {
  "background": [...pattern keys...],
  "font": [...8 fonts...],
  "palette": [...historical palettes...],     # convenience presets
  "banner": ["none", "construction", "permanent", ...],
  "divider": ["none", "rainbow", "metallic", "stars", "flames", "stripes", "bevel"],
  "decorations": [...],                       # multi-select
  "badges": [...],                            # multi-select
  "counter": ["off", "digital", "mechanical"],
  ...
}
```

Stored shape:

```json
{
  "background": "starfield",
  "font": "Comic Sans MS",
  "colours": {"background": "#000000", "text": "#00ff00", "heading": "#ffff00",
              "link": "#00ffff", "visited": "#ff00ff"},
  "banner": "construction",
  "divider": "rainbow",
  "decorations": ["spinning-globe"],
  "badges": ["built-with-kiro", "best-viewed-800x600"],
  "counter": "digital",
  "marquee": "Welcome to my page!",
  "webring_panel": true,
  "guestbook": false
}
```

`validate(data) -> (clean, errors)` rejects unknown keys, values outside enumerations, colours not matching `^#[0-9a-fA-F]{6}$`, list lengths above caps, and marquee over 120 chars or containing control characters. Only `clean` is persisted.

The catalogue is exposed to the editor through a JSON blob rendered into the page (`<script type="application/json">`) so that `make-it-worse.js` picks from the same lists.

Rendering safety: colours and font names are emitted into a `<style>` block only after validation. They come from enumerations or the strict hex pattern, so no user-provided string reaches CSS. Everything else is chosen via CSS classes (`bg-starfield`, `divider-rainbow`).

### Homestead Rendering and Isolation

- `homestead/base_homestead.html` is a standalone HTML document. It does not extend any portal template and links only `homestead.css` and `components.css`.
- Theme variables are set on `<body>` through a validated inline `<style>` using CSS custom properties (`--bg`, `--text`, `--heading`, `--link`, `--visited`, `--font`).
- `.homestead-*` class names are used throughout, and the portal stylesheets are never loaded on these pages.
- A small fixed-position-free "Cyberstead" footer with the webring panel sits inside the page flow, styled with a self-contained high-contrast box so that it remains readable under any theme (Req 13.6).
- The editor preview renders the same `homestead/page.html` in an `<iframe sandbox>` (no `allow-scripts`) loaded from a preview route that accepts the form via POST, or from a server-rendered preview below the form. To keep JS simple, the live preview updates theme CSS variables and classes client-side, and a "Refresh preview" button posts the Markdown for server-side rendering.

### Components (Jinja macros in `homestead/components/`)

`banner`, `visitor_counter`, `marquee`, `divider`, `decoration`, `badge`, `webring_panel`. Each is pure CSS/HTML. Badges are CSS-generated or small inline SVG at 88x31 (original artwork, with alt text). Decorations use CSS animation guarded by `@media (prefers-reduced-motion: reduce)`.

### Visitor Counter

In `websites.view`: if the viewer is not the owner, run `UPDATE website SET visitor_count = visitor_count + 1 WHERE id = ?` through SQLAlchemy (`Website.query.filter_by(id=..).update({...: Website.visitor_count + 1})`), then commit. This is an atomic increment.

### Portal

- `portal.index`: landing page, directory of Neighbourhoods with counts, What's New (latest 10), statistics.
- `portal.neighbourhood(key)`, `portal.tag(tag)`, `portal.whats_new(page)`, `portal.dashboard`.
- Tag browsing filters in Python over published Homesteads' JSON tags, which is adequate at demo scale.

### Routes Summary

| Blueprint | Routes |
| --- | --- |
| auth | `GET/POST /register`, `/login`, `POST /logout` |
| portal | `/`, `/<Neighbourhood>/`, `/tags/<tag>`, `/whats-new`, `/dashboard` |
| editor | `/homestead/claim` (GET form, POST with title and Neighbourhood), `/homestead/edit` (shows Neighbourhood as read-only text, no control), `POST /homestead/save`, `POST /homestead/preview`, `POST /homestead/publish`, `POST /homestead/unpublish`, `POST /homestead/reclassify` |
| websites | `/<Neighbourhood>/<site_number>/` (public page) |
| connections | `/neighbours`, `POST /neighbours/request/<id>`, `/accept/<id>`, `/decline/<id>`, `/remove/<id>`, `/webring/<site_number>/{prev,next,random}` |

Public URLs imitate GeoCities: `/QuarterMile/4821/`.

- The Neighbourhood is chosen at claim time and immutable, so the URL is stable for the life of the Homestead. The **site number is the identity**. The view looks up by number only. If the Neighbourhood segment differs from the Homestead's `category`, it issues a 301 to the canonical URL.
- Site numbers are generated with `secrets.randbelow` in 1000-9999, retried on collision (the unique constraint is the final guard). With 9000 values the retry loop is bounded (for example 50 attempts, then fall back to scanning for a free number, and fail clearly if none).
- Route safety: `/<Neighbourhood>/` and `/<Neighbourhood>/<int:site_number>/` use a custom URL converter that matches only the nine keys from `neighbourhoods.py`, so they cannot shadow `/login`, `/whats-new`, `/static` and similar top-level routes.
- Usernames no longer appear in URLs. Webmasters are identified on pages by Homestead title.

### Configuration (`config.py`)

`Config` reads environment variables with defaults: `SECRET_KEY` (dev default plus warning, required outside development), `DATABASE_URL` (default `sqlite:///<instance>/cyberstead.db`), `APP_ENV`, `AWS_REGION`, `BEDROCK_MODEL_ID` (no default model hardcoded in logic; `.env.example` shows a placeholder), `AI_CONNECT_TIMEOUT`, `AI_READ_TIMEOUT`, `AI_ENABLED` (allows a demo to skip Bedrock), `DEMO_MODE`. `run.py` binds to `127.0.0.1`. `.env` is loaded with `python-dotenv` (a small justified dependency), or read from the process environment only if we choose to avoid it.

`TestConfig` uses `sqlite:///:memory:` or a temp file, `WTF_CSRF_ENABLED` as needed per test, and a stub classification client.

### Demo Seeding (`scripts/seed.py`, `scripts/reset_demo.py`)

- Data lives in a Python module of fixtures (about 10 to 12 Homesteads across personas, each with a chosen `category` covering all nine Neighbourhoods, plus predefined `tags`, `customisation`, Markdown and activity summaries). Passwords are one documented demo password.
- Safety check before destructive operations: `reset_demo.py` requires `--yes`, `APP_ENV` not equal to `production`, and the database path to be inside the project's `instance/` directory with the file name `cyberstead-demo.db` (or `DEMO_MODE=1`). Otherwise it aborts with an explanatory message. The demo run uses `DATABASE_URL` pointing at that file.
- Seed includes at least two Webrings (for example a 4-member ring and a 3-member ring), pending requests, and overlapping tags (e.g. "vintage computers" in SiliconSwamp and DustyAttic, "arcade" in PwnagePlaza and DustyAttic, "road trips" in QuarterMile and ScenicRoute).

### Kiro Tooling

- `.kiro/agents/webmaster.json`: description, prompt referencing `retro-design.md`, restricted to templates, static, and editor presentation files. The exact schema will be checked against the installed Kiro version when the task is executed.
- `.kiro/hooks/internet-integrity-check.json`: `PostFileSave` on `app/**/*.py` runs `pytest -q`, reporting only. A command action avoids agent loops.
- `.kiro/hooks/reboot-the-internet.json`: manual trigger running `python scripts/reset_demo.py --yes`.
- Optional `retro-design-review` hook on template and CSS save.

## Error Handling

- Custom 403, 404 and 500 pages in portal styling.
- Form validation errors are shown inline with preserved input. A missing or unknown Neighbourhood on the claim form gives a field-level error and creates nothing.
- AI errors never surface as user errors. They are surfaced as a note on the dashboard ("Interest tags are pending") with a retry button.
- A model response that contains a category is not an error. The value is ignored.

## Correctness Properties

- Friendship invariants: no self-friendship, and at most one row per website pair regardless of direction.
- Webring membership equals the connected component of accepted friendships between published websites. Pending friendships never contribute.
- Webring navigation: `next` visits every ring member exactly once before returning to the start, and `prev(next(x)) == x`. `random` never returns the current member.
- Recommendations never include the requester's own website or unpublished websites. Results are ordered by `(-score, id)`, so equal inputs always give equal output.
- Public pages render only published fields. Draft edits never change a live page.
- Customisation `validate()` output contains only catalogue values and strict hex colours. Rendered Markdown contains no tags, attributes or URL schemes outside the allowlist.
- `validate_response()` returns 1 to 8 normalised, deduplicated tags and a summary of at most 200 characters, and its result is identical whether or not the raw response contains a category value.
- A classification failure never prevents publishing, and it keeps the previous tags.
- Neighbourhood immutability: for any Homestead and any sequence of save, publish, unpublish, reclassify and editor submissions (including forged `category` or `neighbourhood` fields) and any model response (including arbitrary category values), `Website.category` equals the value chosen at claim time.
- URL stability: for any such sequence, the canonical public URL `/<category>/<site_number>/` is unchanged.
- Claim validation: for any submitted Neighbourhood value that is not one of the nine keys (including empty or missing), the claim creates no Homestead and reports a field error. For any valid key, the created Homestead's `category` equals it.

## Testing Strategy

- `tests/conftest.py`: app factory fixture with an isolated database, test client, helper to create users, Homesteads, and a `StubBedrock` returning canned or failing responses.
- Unit tests: `content`, `customisation`, `classification.validate_response`, `recommendations`, `webrings` (pure functions).
- Integration tests through the client: registration, login, authorisation and ownership, publish (success and AI failure), friendship rules, webring navigation endpoints, visitor counter, portal pages return 200.
- Claim tests: missing, empty and invalid Neighbourhood are rejected with no Homestead created; each of the nine keys is accepted; the form has no preselected option.
- Immutability tests: the edit page shows the Neighbourhood as text with no input for it; posting a forged `category` to save, publish or reclassify changes nothing; publish and reclassify with stub responses containing a different, valid, or garbage category leave `category` and the public URL unchanged; a wrong URL segment redirects to the canonical URL.
- `validate_response` tests cover responses with and without a category, and confirm the prompt text does not ask for a Neighbourhood.
- Recommendation tests cover the same-Neighbourhood bonus for a requester with no tags.
- Optional Hypothesis: for random friendship edge sets, assert ring membership equals component, `next` cycles through every member exactly once, and `prev(next(x)) == x`.

## Key Decisions and Trade-offs

| Decision | Alternative | Reason |
| --- | --- | --- |
| Separate draft and published columns on `Website` | Separate `Revision` table | Fewer tables and joins. Gives "previously published content" for free. |
| Classify before the write transaction | Inside the transaction | Avoids holding a SQLite write lock during a network call. |
| Canonical `low_id/high_id` friendship row | Two directed rows | Simple DB-level uniqueness for reverse duplicates, and no reciprocal-row sync. |
| Webrings computed on demand | Persisted rings | Required by steering. Cheap at demo scale. |
| Markdown images become links | Allow images from allowlisted hosts | No third-party hosts, and uploads are out of scope. |
| One shared option catalogue | Duplicated lists in JS and Python | Server validation and Make It Worse cannot drift apart. |
