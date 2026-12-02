# Implementation Plan: Cyberstead MVP

## Overview

This plan builds the Cyberstead MVP: a Flask, Jinja2 and SQLite app that revives 1990s personal homepages (Homesteads) with AI interest tagging, Webmaster-chosen Neighbourhoods, recommendations, friendships and Webrings. Tasks are ordered so the app is runnable after each phase. Requirement numbers refer to `requirements.md`.

## Tasks

- [x] 1. Project foundation
  - [x] 1.1 Create `requirements.txt` (Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, markdown, nh3, boto3, pytest, python-dotenv, hypothesis*), `.env.example`, update `.gitignore` (`.env`, `instance/`, `*.db`, `.venv`), and `README.md` with the setup workflow
    - _Requirements: 18.2, 18.4, 18.5_
  - [x] 1.2 Implement `config.py`, `app/extensions.py`, the `create_app` factory with SQLite foreign-key pragma, error handlers and `run.py` bound to 127.0.0.1
    - _Requirements: 18.1, 18.3, 18.4, 18.6_
  - [x] 1.3 Create the "The Webmaster" custom agent in `.kiro/agents/` (check the schema supported by the installed Kiro version)
    - _Requirements: 21.1_
  - [x] 1.4 Add pytest `conftest.py` with an isolated database fixture, test client and `StubBedrock`
    - _Requirements: 20.1_

- [x] 2. Data models
  - [x] 2.1 Implement `User`, `Website`, `Friendship` (with canonical `low_id/high_id`, CHECK and UNIQUE constraints) and `Activity` in `models.py`, using UTC timestamps. `Website.category` is NOT NULL: it holds the Neighbourhood the Webmaster chooses at claim time and is never changed afterwards
    - _Requirements: 3.1, 3.2, 3.3, 3.7, 12.2, 15.1, 18.6_
  - [x] 2.2 Create `app/neighbourhoods.py` as the single source for the nine Neighbourhoods (key, sample tags, tagline) from `.kiro/steering/neighbourhoods.md`. It is reused for claim-form validation, the portal, seed data and tests, and is not used in the AI prompt
    - _Requirements: 3.5, 3.6, 16.1, 16.2_
  - [x] 2.3 Add site-number generation (random 1000-9999, collision retry, exhaustion error)
    - _Requirements: 3.2_
  - [x] 2.4 Tests: constraint enforcement (duplicate, reverse duplicate, self-friendship, one Homestead per user, unique site number)
    - _Requirements: 12.2, 20.2_

- [x] 3. Authentication
  - [x] 3.1 Registration, login and logout routes with Flask-Login, Flask-WTF forms and CSRF, Werkzeug hashing, generic login error, `next` redirect that rejects external URLs
    - _Requirements: 1.1-1.7, 2.1, 2.4_
  - [x] 3.2 Tests: register, duplicate username, bad password, login and logout, protected redirect, CSRF rejection
    - _Requirements: 20.2_

- [x] 4. Portal shell and branding (Webmaster agent)
  - [x] 4.1 Create `portal/base.html` (directory-style nav, branding, footer), `portal.css`, original Cyberstead logo (CSS or SVG), and the landing page with placeholder sections
    - _Requirements: 16.1, 16.5, 16.6, 17.5_
  - [x] 4.2 Auth page templates and error pages in the portal style
    - _Requirements: 1.2, 1.4_

- [x] 5. Content and customisation services
  - [x] 5.1 Implement `services/content.py` (Markdown, image-to-link conversion, nh3 allowlist, scheme filtering, rel attributes)
    - _Requirements: 5.1-5.6_
  - [x] 5.2 Implement `services/customisation.py` (option catalogue, defaults, `validate`)
    - _Requirements: 6.1-6.7_
  - [x] 5.3 Tests: XSS payloads (script, `onerror`, `javascript:`, `data:`, iframe, style), allowed formatting preserved, customisation accept and reject cases, marquee escaping
    - _Requirements: 5, 6, 20.2_

- [x] 6. Homestead rendering (Webmaster agent)
  - [x] 6.1 Create `homestead/base_homestead.html`, `page.html`, `homestead.css` with theme CSS variables and background patterns (CSS-generated or tiny local tiles), and the font stack mapping
    - _Requirements: 10.1, 10.2, 10.5, 10.7, 6.6_
  - [x] 6.2 Create components as macros, in the steering priority order: under-construction banner, visitor counter, badges (original 88x31), dividers, marquee, animated decorations. Include `prefers-reduced-motion` handling and alt text
    - _Requirements: 11, 17.1-17.3, 10.6_
  - [x] 6.3 Create the `websites` blueprint: `/<Neighbourhood>/<site_number>/` (custom converter limited to the nine keys, canonical URL built from the chosen `category`, 301 redirect when the Neighbourhood segment is wrong, no ObscurityDept fallback because every Homestead has a category, 404 rules for non-published Homesteads, owner-view exception, atomic visitor counter increment)
    - _Requirements: 10.1, 10.3, 10.4, 10.5, 10.6, 11.1_
  - [x] 6.4 Tests: published page renders sanitised published content; wrong Neighbourhood segment 301-redirects to the canonical URL; draft and unpublished return 404 for others; counter increments for visitors and not for the owner
    - _Requirements: 10, 20.2_

- [x] 7. Editor and publication (without AI)
  - [x] 7.1 Claim flow and editor page (title, Markdown, customisation controls, save, publish, unpublish), with ownership checks on every route. The claim form has a required Neighbourhood dropdown built from `NEIGHBOURHOODS` (nine keys, empty placeholder, no default, tagline helper text). The server validates the exact key, creates nothing and shows a field error on missing or invalid input, and stores the choice as `Website.category`. The editor shows the Neighbourhood as read-only text, and save, publish and unpublish ignore any forged `category` or `neighbourhood` form fields
    - _Requirements: 2.3, 3.1, 3.3, 3.5, 3.6, 3.7, 4.1, 4.2, 4.6, 8.1, 8.5, 10.6_
  - [x] 7.2 Implement `services/publishing.py` (substantive-change detection, draft to published copy, single transaction, Activity with generic summary, customisation-only path)
    - _Requirements: 8.1-8.4, 8.6_
  - [x] 7.3 Server-side preview route rendering the draft through the public template, plus `editor-preview.js` for live theme updates and the editor stylesheet (readable under any theme)
    - _Requirements: 4.3, 4.4_
  - [x] 7.4 Tests: claim through the dropdown (nine options, none preselected), all nine keys accepted and stored as `category`, missing, empty, unknown and wrong-case values rejected with nothing created, editor shows the Neighbourhood read-only with no input for it, forged `category` and `neighbourhood` fields ignored on save, publish and unpublish, save without publishing, publish, cross-user edit forbidden, unpublish hides the page, customisation-only publish creates no Activity
    - _Requirements: 3.1, 3.5, 3.6, 3.7, 4.6, 10.6, 20.2_

- [x] 8. Make It Worse (Webmaster agent)
  - [x] 8.1 Expose the option catalogue to the editor as JSON, and implement `make-it-worse.js` to randomise visual settings only, update controls and preview, and leave content untouched. Add a revert-to-saved control
    - _Requirements: 7.1-7.5_

- [x] 9. AI classification
  - [x] 9.1 Implement `services/classification.py`: prompt construction with untrusted-content framing and truncation, Converse call with bounded timeouts, JSON extraction, `validate_response`, and non-raising result object. The prompt and response schema are `{tags, summary}` only and never ask for a Neighbourhood. `validate_response` validates tags and summary and ignores any returned category
    - _Requirements: 9.1-9.4, 9.9, 9.10_
  - [x] 9.2 Integrate into `publishing.py` (classify before the write transaction, success and failure paths, `classification_pending`, generic Activity) and add the `reclassify` route. Neither path writes `category`: they update only tags, `classification_pending` and the Activity summary
    - _Requirements: 8.2, 9.5, 9.6, 9.9, 10.6_
  - [x] 9.3 Tests with mocked Bedrock: valid response, out-of-list category, malformed JSON, code-fenced JSON, tag normalisation and caps, summary truncation, timeout and client error leave publish successful and keep old metadata, retry success, no Bedrock call on view, feed and webring navigation. A returned category is ignored whether it is a different valid one, an invalid one or missing, and `category` and the public URL stay unchanged across save, publish, unpublish, re-publish and reclassify. The prompt sent to the stub does not ask for a Neighbourhood. Optionally add a Hypothesis property that `category` is unchanged across random action sequences
    - _Requirements: 9, 9.9, 9.10, 10.6, 20.2, 20.3_

- [x] 10. Neighbours and Webrings
  - [x] 10.1 Implement friendship service and `connections` routes: request, accept, decline, cancel, remove, with ownership rules and the connections page
    - _Requirements: 12.1-12.7_
  - [x] 10.2 Implement `services/webrings.py` (graph, BFS component, deterministic ring, prev/next/random)
    - _Requirements: 13.1, 13.2, 13.4, 13.5, 13.7_
  - [x] 10.3 Add webring navigation routes and the `webring_panel` component with theme-proof styling
    - _Requirements: 13.3, 13.6, 13.8_
  - [x] 10.4 Tests: request and accept rules, who may accept, duplicates, pending excluded from rings, component membership, wraparound, random never returns current, unpublished members excluded
    - _Requirements: 12, 13, 20.2_
  - [x] 10.5 Hypothesis property tests for ring invariants
    - _Requirements: 20.3_

- [x] 11. Recommendations (Neighbourhood Watch)
  - [x] 11.1 Implement `services/recommendations.py` with scoring, exclusions, tie-breaking, explanations and recent-sites fallback. The same-Neighbourhood bonus uses the chosen `category`
    - _Requirements: 14.1-14.8_
  - [x] 11.2 Tests: shared-tag ranking, neighbourhood bonus, own and unpublished excluded, tie order stable, fallback for no metadata, and the same-Neighbourhood bonus applied from the chosen category for a requester with no tags
    - _Requirements: 14, 14.5, 14.8, 20.2_

- [x] 12. Portal features
  - [x] 12.1 Landing page data (Neighbourhood directory with counts, What's New, statistics), Neighbourhood and tag pages
    - _Requirements: 16.1-16.3_
  - [x] 12.2 What's New feed with pagination and generic-summary handling
    - _Requirements: 15.1-15.4_
  - [x] 12.3 Dashboard: Homestead status, pending requests, classification-pending retry, Neighbourhood Watch list. Copy says the AI finds shared interests and does not say it files the Homestead
    - _Requirements: 16.4, 14.4, 9.5_
  - [x] 12.4 Tests: pages return 200 anonymous and authenticated, feed order and filtering of unpublished sites, dashboard requires login
    - _Requirements: 20.2_

- [x] 13. Demonstration data
  - [x] 13.1 Write fixture data (about 10 to 12 Homesteads across the steering personas, each with a chosen Neighbourhood covering all nine, varied styles and quality, predefined AI metadata (tags and summaries only), activity, at least two Webrings, pending requests, overlapping tags)
    - _Requirements: 19.1, 19.2_
  - [x] 13.2 Implement `scripts/seed.py` and `scripts/reset_demo.py` with the demo-database safety check, reusing models and services, and document demo credentials in the README. README copy says the Webmaster chooses the Neighbourhood
    - _Requirements: 19.1-19.5_
  - [x] 13.3 Test: seeding into a temporary database yields expected counts and rings, and the reset refuses a non-demo path
    - _Requirements: 19.3, 20.2_

- [x] 14. Kiro hooks
  - [x] 14.1 Create the "Internet Integrity Check" hook using the `createHook` tool (command action running pytest on app logic save)
    - _Requirements: 21.2_
  - [x] 14.2 Create the "Reboot the Internet" manual hook running the reset script
    - _Requirements: 21.3_
  - [x] 14.3 Create the retro-design review hook
    - _Requirements: 21.4_

- [x] 15. Retro polish pass (Webmaster agent)
  - [x] 15.1 Add remaining decorations, badges, backgrounds and portal banners from the steering lists. Review against `retro-design.md` (no modern UI conventions, accessibility, reduced motion)
    - _Requirements: 6.1, 17_

- [x] 16. End-to-end verification
  - [x] 16.1 Run the full test suite. Manually walk the demo journey: seed, browse, view a Homestead, hop the Webring, register, claim, edit with Make It Worse, publish with Bedrock stubbed off and then (if credentials are available) on, request friendship, accept, see the Webring and What's New
    - _Requirements: all_
  - [x] 16.2 Confirm `git status` shows no secrets or database files, and the README workflow works from a fresh `uv venv`
    - _Requirements: 18.4, 18.5_

- [x] 17. Guestbook
  - [x] 17.1 Add `GuestbookEntry`, sign and delete routes, and a guestbook component toggled by customisation
    - _Requirements: 22_
  - [x] 17.2 Tests: sign requires login, escaping, owner-only delete
    - _Requirements: 22_

## Notes

- Tasks marked `*` are optional.
- Styling and template tasks (4, 6, 8, 15) are the Webmaster agent's domain once it exists (task 1.3).
- Tests must use an isolated SQLite database and a stubbed Bedrock client. No test calls live AWS.
- AI failure must never block publishing.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2"] },
    { "id": 1, "tasks": ["1.3", "1.4", "2.1", "2.2"] },
    { "id": 2, "tasks": ["2.3", "2.4", "3.1", "5.1", "5.2"] },
    { "id": 3, "tasks": ["3.2", "4.1", "5.3", "6.1"] },
    { "id": 4, "tasks": ["4.2", "6.2", "6.3"] },
    { "id": 5, "tasks": ["6.4", "7.1", "7.2"] },
    { "id": 6, "tasks": ["7.3", "7.4", "8.1", "9.1", "10.1", "10.2"] },
    { "id": 7, "tasks": ["9.2", "10.3", "10.4", "10.5", "11.1"] },
    { "id": 8, "tasks": ["9.3", "11.2", "12.1", "12.2", "12.3"] },
    { "id": 9, "tasks": ["12.4", "13.1", "14.1"] },
    { "id": 10, "tasks": ["13.2", "14.2", "14.3", "15.1", "17.1"] },
    { "id": 11, "tasks": ["13.3", "16.1", "17.2"] },
    { "id": 12, "tasks": ["16.2"] }
  ]
}
```
