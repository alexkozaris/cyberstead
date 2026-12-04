# Implementation Plan: The Ringmaster

## Overview

This plan replaces friendship-derived webrings with stored webrings and explicit memberships, adds the AI discovery run, the invitation flow, the public widgets and directory, ring-context navigation and the members-only message board, all in Python as the design specifies. It builds the models and pure rules first, then conversion, the Ringmaster service and the board, then routes and public page wiring, then presentation, then seed data and test updates.

Requirements 1 to 15 are essential. Requirements 16 to 18 are optional (task 13, marked with `*`). Visual work (widget macro, badge, highlight, CSS, portal templates and navigation) is assigned to the Webmaster agent (task 9). Everything else is general implementation. Requirement numbers refer to `requirements.md` and property numbers refer to `design.md`.

Rules for every task:

- Do not change `classification.py`, `recommendations.py`, `bannerswap.py` or `friendships.py`.
- No test may call live Bedrock. Use `StubBedrock` and `BEDROCK_CLIENT_FACTORY`.
- Hypothesis tests use `deadline=None`, 50 examples for pure properties and 20 for database-backed ones.
- Follow the existing naming and layout rules in `structure.md`.

## Tasks

- [x] 1. Models and the pure membership rules
  - [x] 1.1 Add `Webring`, `WebringMembership` and `WebringPost` to `app/models.py`
    - Add origin and status constants, the check constraints, the `(webring_id, website_id)` unique constraint, the foreign keys with `ON DELETE` rules, the `(webring_id, created_at)` index and the cascade relationships from the design
    - No change to `Website`. `db.create_all()` already runs in the app factory
    - _Requirements: 1.1 to 1.5, 15.2_
  - [x] 1.2 Add the pure functions to `app/services/webrings.py`
    - Add `active_ids`, `next_status`, `TRANSITIONS`, `clean_text`, `normalise_name`, `overlap_ratio`, the limit constants and `WebringError`
    - Keep `prev_next`, `random_member`, `member_count`, `has_ring`, `build_graph`, `ring_for` and `load_graph` unchanged. Remove `ring_for_website` only in task 8
    - _Requirements: 1.6, 2.6, 5.5, 5.6, 5.7, 10.1 to 10.4, 15.6_
  - [x] 1.3 Write property test for active membership
    - **Property 3: Only accepted, published sites are active**
    - **Validates: Requirements 1.6, 10.2, 13.2.4**
    - File: `tests/test_rings_prop_active.py`
  - [x] 1.4 Write property test for circular traversal
    - **Property 1: A traversal visits every active member exactly once**
    - **Validates: Requirements 10.3, 13.2.1**
    - File: `tests/test_rings_prop_traversal.py`
  - [x] 1.5 Write property test for Next and Previous
    - **Property 2: Next and Previous are inverses**
    - **Validates: Requirements 13.2.2**
    - File: `tests/test_rings_prop_traversal.py`
  - [x] 1.6 Write property test for Random
    - **Property 10: Random never returns the current site**
    - **Validates: Requirements 10.4, 13.2.10**
    - File: `tests/test_rings_prop_traversal.py`
  - [x] 1.7 Write property test for status transitions
    - **Property 6: Status transitions follow the table**
    - **Validates: Requirements 2.6**
    - File: `tests/test_rings_prop_transitions.py`
  - [x] 1.8 Write property test for text validation
    - **Property 13: Text validation accepts only clean text of the allowed length**
    - **Validates: Requirements 5.5, 15.6**
    - File: `tests/test_rings_prop_text.py`
  - [x] 1.9 Write property test for origin independence
    - **Property 7: Origin does not change navigation**
    - **Validates: Requirements 1.6, 13.2.7**
    - File: `tests/test_rings_prop_origin.py`

- [x] 2. Membership operations
  - [x] 2.1 Add the database functions to `app/services/webrings.py`
    - Add `active_member_ids`, `active_rings_for`, `count_active`, `create_community`, `invite`, `create_ai_webring`, `respond`, `is_accepted_member`, `memberships_for` and `invitations_for`
    - `respond` checks ownership, applies `next_status`, requires a published Homestead for accept and sets `responded_at`
    - `invite` and `create_ai_webring` reject duplicates by pre-check and by catching `IntegrityError`, and return the existing row
    - No function writes to `Friendship`, and no friendship function writes to a Membership
    - _Requirements: 1.7, 2.1 to 2.6, 7.1 to 7.10, 10.1, 10.2, 11.6_
  - [x] 2.2 Write property test for duplicate memberships
    - **Property 5: Duplicate memberships cannot exist**
    - **Validates: Requirements 1.3, 2.4, 13.2.5**
    - File: `tests/test_rings_prop_duplicates.py`, database-backed
  - [x] 2.3 Write property test for independent webrings
    - **Property 4: Webrings do not interfere**
    - **Validates: Requirements 2.2, 2.3, 13.2.3, 13.2.6**
    - File: `tests/test_rings_prop_independence.py`, database-backed, includes a snapshot of `Friendship` rows
  - [x] 2.4 Write property test for leaving and unpublishing
    - **Property 9: Navigation stays valid after members leave or unpublish**
    - **Validates: Requirements 9.8, 10.1, 13.2.9**
    - File: `tests/test_rings_prop_leave.py`, database-backed
  - [x] 2.5 Write example tests for membership rules
    - Accept, decline, leave, wrong owner, accept while unpublished, create community, creator-only invite, invite self, invite unpublished, invite a Homestead that already has any Membership, and that no Friendship is created
    - File: `tests/test_rings_membership.py`

- [x] 3. Friendship-ring conversion
  - [x] 3.1 Implement `convert_friendship_rings` in `app/services/webrings.py`
    - One manual Webring per component of two or more published members, lowest id as creator, generated name with collision suffix, fixed description, accepted Memberships, idempotent by the "every member already has a Membership in some Webring" test, read-only on `Friendship`
    - _Requirements: 3.1 to 3.5_
  - [x] 3.2 Write property test for conversion
    - **Property 15: Conversion is idempotent and does not touch friendships**
    - **Validates: Requirements 3.1, 3.3, 3.4**
    - File: `tests/test_rings_prop_conversion.py`, database-backed
  - [x] 3.3 Write example tests for conversion
    - Pending requests are ignored, unpublished members are excluded, a ring that lost a member is not duplicated, name collisions get a suffix
    - File: `tests/test_rings_conversion.py`

- [x] 4. Checkpoint: data model, rules and conversion
  - Run the full test suite and ask the user if questions arise

- [x] 5. The Ringmaster service
  - [x] 5.1 Implement `app/services/ringmaster.py`
    - Constants, `eligible_sites`, `build_system_prompt`, `build_payload`, `validate_proposals` and `run_discovery`, with the exact behaviour in the design
    - Output limit 4096 tokens, reasons limited to about 20 words in the prompt, a boto3 client built with `RINGMASTER_READ_TIMEOUT` unless `BEDROCK_CLIENT_FACTORY` is set, `stopReason == "max_tokens"` reported as `output_truncated` before parsing
    - Payload contains only `site_number`, published title, Neighbourhood, tags and the newest non-generic activity summary. `<` is escaped as `\u003c`
    - Reuse `classification.extract_json` and the `ERR_*` constants. Honour `AI_ENABLED` and `BEDROCK_MODEL_ID`
    - Creation goes through `webrings.create_ai_webring`, one transaction per proposal
    - _Requirements: 4.1 to 4.9, 5.1 to 5.11, 6.3, 6.7 to 6.12_
  - [x] 5.2 Add `RINGMASTER_READ_TIMEOUT` to `config.py` and `.env.example`
    - Default 60 seconds, parsed like `AI_READ_TIMEOUT`
    - _Requirements: 4.1_
  - [x] 5.3 Write property test for validation of arbitrary AI output
    - **Property 8: Validation never admits an unsent or unaccepted member**
    - **Validates: Requirements 5.3, 5.4, 5.8, 5.9, 13.2.8**
    - File: `tests/test_ringmaster_prop_validation.py`. Generates arbitrary JSON values and valid-looking proposals with extra keys, and also checks that creation produces only `invited` rows
  - [x] 5.4 Write example tests for discovery
    - Valid response creates invited memberships only. Bad JSON, wrong shape, duplicate ids, unknown ids, too few members, over-long text, duplicate names, overlapping member sets, Bedrock exception, `max_tokens` stop reason and disabled AI leave the database unchanged or skip only the bad proposal as specified
    - Exactly one Converse call. The request text has no usernames, no draft content and no unpublished sites. Fewer than three eligible sites makes no call. A repeat run keeps accepted, declined and left rows and does not change existing webrings
    - File: `tests/test_ringmaster.py`

- [x] 6. Board service
  - [x] 6.1 Implement `app/services/board.py`
    - `list_posts` (newest first, limit 50), `add_post` and `delete_post` as in the design, using `is_accepted_member` and `clean_text(multiline=True)`
    - _Requirements: 15.1 to 15.3, 15.6, 15.8, 15.10, 15.12_
  - [x] 6.2 Write property test for board access
    - **Property 11: Board access equals accepted membership**
    - **Validates: Requirements 15.3, 15.12, 13.2.11**
    - File: `tests/test_board_prop_access.py`, database-backed
  - [x] 6.3 Write property test for board order and isolation
    - **Property 12: Board order and isolation**
    - **Validates: Requirements 15.1, 15.8, 13.2.12**
    - File: `tests/test_board_prop_order.py`, database-backed
  - [x] 6.4 Write example tests for the board service
    - Validation limits, author-only delete, posts remain after the author leaves
    - File: `tests/test_board.py`

- [x] 7. Script, hook and configuration
  - [x] 7.1 Create `scripts/ringmaster.py` with `discover` and `convert` subcommands
    - `discover` refuses when `APP_ENV` is `production`, or when the database is not the demo database and `DEMO_MODE` is off, by reusing `reset_demo.is_demo_database`. It prints counts, rejections or the failure type, and the cap notice when sites were cut
    - `convert` calls `convert_friendship_rings` and prints the count
    - _Requirements: 3.1, 6.1 to 6.7, 6.12_
  - [x] 7.2 Create `.kiro/hooks/run-the-ringmaster.json`
    - Manual trigger, same format as `reboot-the-internet.json`, command `DATABASE_URL=sqlite:///cyberstead-demo.db .venv/bin/python scripts/ringmaster.py discover`, report-only, description notes that it calls Bedrock
    - _Requirements: 6.4, 6.6_
  - [x] 7.3 Write tests for the script guard
    - Refuses a non-demo database and production, runs on the demo URI and with `DEMO_MODE`, makes no request in the refusal case
    - File: `tests/test_ringmaster_script.py`

- [x] 8. Routes and public page wiring
  - [x] 8.1 Create `app/routes/rings.py` and register the `rings` blueprint in `app/__init__.py`
    - Directory, detail, the three ring-scoped navigation redirects with `?ring=<id>`, the Ringmaster page, create community, invite, accept, decline and leave, and the board routes with the 404-for-non-members helper
    - Handlers validate, call services and render. Every POST is CSRF protected and acts only on `current_user.website`
    - _Requirements: 7.1 to 7.10, 8.1 to 8.8, 10.5 to 10.7, 11.1 to 11.4, 14.1, 15.3, 15.5, 15.9, 15.10_
  - [x] 8.2 Add `widgets_for` to `app/services/webrings.py` and wire `app/routes/websites.py`
    - Replace the single `ring` dict with the widget list, read `ring` from the query string as an optional integer, ignore invalid context, and pass `rings` to the template
    - Leave the visitor count behaviour unchanged
    - _Requirements: 9.1, 9.8 to 9.10, 10.8 to 10.10, 10.12_
  - [x] 8.3 Update the legacy and portal code
    - Replace the three `/neighbours/ring/...` handlers in `routes/connections.py` with one redirect to the Homestead page. Replace `_webring_count` in `routes/portal.py` with `webrings.count_active()`. Remove `ring_for_website`
    - _Requirements: 10.11, 11.6_
  - [x] 8.4 Remove the editor's webring checkbox
    - Remove the checkbox in `templates/editor/edit.html` and the `webring_panel` line in `routes/editor.py`. Keep the key in `services/customisation.py`
    - _Requirements: 9.9_
  - [x] 8.5 Write example tests for routes
    - Widgets for two rings, `?ring=` ordering and highlight flag, invalid or non-member `?ring=` renders normally, widget absent below two active members, pending, declined and left members absent from public pages, navigation redirects and 404 cases, old `/neighbours/ring/` URLs redirect, ownership and CSRF on every POST, Ringmaster page requires login, directory and detail pages hide explanations and the board link from non-members
    - Files: `tests/test_rings_routes.py`, `tests/test_rings_public.py`
  - [x] 8.6 Write example tests for board routes
    - Member-only access with 404 for anonymous, invited, declined, left and non-members, validation errors, escaped output, author-only delete, access ends on leaving, no board data on public pages
    - File: `tests/test_board_routes.py`
  - [x] 8.7 Write property test that ordinary pages never call Bedrock
    - **Property 14: Unrelated pages make no Bedrock call**
    - **Validates: Requirements 6.8, 13.4, 15.13**
    - File: `tests/test_rings_prop_no_bedrock.py`, uses a stub client that fails the test if called

- [x] 9. Presentation (Webmaster agent)
  - [x] 9.1 Replace `webring_panel` with `webring_section` and `webring_widget` in `templates/homestead/components/components.html`
    - One reusable macro per widget with name, description, Previous, Random, Next, Members link, active count and origin line, and a "Discovered by AI" badge for AI rings. Plain links only. Update `page.html` to call `webring_section(rings)` in the footer
    - _Requirements: 9.1 to 9.5, 9.7, 9.10, 10.8_
  - [x] 9.2 Style the widget in `app/static/css/components.css`
    - Keep fixed colours and the ridge border, add the stacked section, the highlighted state with a dashed marching border and the original CSS pixel-style badge. Disable motion under `prefers-reduced-motion`, no flashing, nothing driven by Homestead theme variables
    - _Requirements: 9.3, 9.5, 9.6, 10.8, 14.7_
  - [x] 9.3 Build the portal templates under `templates/rings/`
    - `directory.html`, `detail.html` (reusing `portal/_homestead_list.html`), `ringmaster.html` (invitations with AI explanations and member previews, memberships with Leave and board links, create form, invite form for creators, tagline "Finding your people somewhere in cyberspace.") and `board.html` (guestbook-style, `white-space: pre-wrap`, delete button on own posts)
    - Add "The Ringmaster" and "Webrings" to `portal/base.html`, link the directory from the home page statistic, update the sentence in `connections/index.html`, and add the supporting rules to `portal.css`
    - _Requirements: 8.1 to 8.6, 11.1, 11.2, 11.5, 11.7, 3.7, 15.5, 15.14, 15.15_
  - [x] 9.4 Review the new templates and styles for compliance with the retro design guidance
    - Check that portal pages stay restrained, widgets remain legible under extreme Homestead themes, and there is no modern card, pill or dashboard styling
    - _Requirements: 14.7_

- [x] 10. Checkpoint: working feature
  - Run the full test suite, start the app and check the flows by hand with a database that has two published Homesteads. Ask the user if questions arise

- [x] 11. Demonstration data
  - [x] 11.1 Add `WEBRINGS` and `BOARD_POSTS` to `scripts/demo_data.py`
    - At least three manual rings (the two converted ones plus one more) and three AI rings, a standout cross-Neighbourhood ring (The Analog Afterlife), shared members across rings, accepted, invited, declined and left rows, AI reasons supported by each Homestead's seeded tags and summaries, and board posts in at least two rings from accepted members only
    - _Requirements: 12.1 to 12.5, 12.8, 12.9_
  - [x] 11.2 Extend `scripts/seed.py`
    - After friendships, call `convert_friendship_rings`, then create the entries from `WEBRINGS` and `BOARD_POSTS`. Validate every string with `clean_text`, resolve usernames and fail with `SeedError` for an unknown name, an invalid value or a post by a non-accepted member. No Bedrock call
    - _Requirements: 3.6, 12.6, 12.7_
  - [x] 11.3 Update `tests/test_seed.py`
    - Replace the friendship ring test with coverage checks for Requirement 12: counts by origin, a ring spanning three or more Neighbourhoods, a member in more than one ring, pending invitations with explanations, a declined row, a left row, board posts by accepted members only, and no Bedrock call
    - _Requirements: 13.7_

- [x] 12. Update existing tests and documentation
  - [x] 12.1 Update tests that assumed friendship-derived rings
    - Rewrite the ring tests in `tests/test_connections.py` for stored webrings and for the redirect. Adjust `tests/test_websites.py::test_banner_follows_webring_panel_in_footer` and `tests/test_editor.py` for the new widget markup and the removed checkbox. Keep `tests/test_webrings_properties.py`, which still covers the friendship graph functions
    - _Requirements: 13.5_
  - [x] 12.2 Update `README.md`
    - Describe webrings, The Ringmaster, the manual hook, `scripts/ringmaster.py convert` for existing databases, and the new demo data
    - _Requirements: 3.1, 6.4_
  - [x] 12.3 Confirm the hooks
    - Run the Internet Integrity Check by saving an `app/` file and confirm the whole suite, including the new Hypothesis tests, finishes within the hook timeout
    - _Requirements: 13.6_

- [ ] 13. Optional enhancements
  - [ ]* 13.1 Creator management
    - Edit name and description, withdraw a pending invitation, re-invite a `declined` or `left` Homestead
    - _Requirements: 16.1 to 16.3_
  - [ ]* 13.2 Grow existing AI webrings
    - Include existing AI webrings in the request, accept proposals that add members by webring id, validate them as in task 5, create only `invited` rows and never change names or descriptions
    - _Requirements: 17.1 to 17.3_
  - [ ]* 13.3 Stronger duplicate detection
    - Add word-overlap comparison of names and descriptions and print which existing webring a rejected proposal resembles
    - _Requirements: 18.1, 18.2_

- [x] 14. Final checkpoint
  - Run the full test suite, run `scripts/reset_demo.py --yes` against the demo database, walk the demo journey (log in as `garage_gail`, accept an invitation, follow ring links between rings, post on a board), and ask the user if questions arise

## Notes

- Tasks marked with `*` are optional.
- Task 9 is the only task assigned to the Webmaster agent. Task 8 supplies the data and routes it needs, so tasks 8 and 9 can run in either order, but the checkpoint in task 10 needs both.
- Tasks 1 to 3 have no dependence on Bedrock. Tasks 5 and 7 are the only ones that touch AI.
- Property numbers: 1, 2, 3, 6, 7, 10 and 13 are pure. 4, 5, 9, 11, 12 and 15 are database-backed. 8 and 14 need the app and stub client.
- Task 8 note: the `rings/*.html` templates are minimal placeholders for task 9.3 to overwrite, and `homestead/page.html` still calls `webring_panel(ring)` with `ring` undefined (renders nothing) until task 9.1. Route tests for widgets assert on the template context (`rings`) rather than markup, so they survive task 9. `widgets_for` builds URLs with `url_for` from the service, as the design places it there.
- Task 9 note: `rings.directory`, `rings.detail` and `rings.ringmaster` render `portal/_homestead_list.html`, which needs `neighbourhood_keys` and `fallback_neighbourhood`. Those come from a context processor scoped to the `portal` blueprint, so `app/routes/rings.py` now registers the same processor (`bp.context_processor(_neighbourhood_context)`). This is the only Python change in task 9. Separately, the existing tests `test_connections.py` (webring_panel and `ring_for_website` cases) and `test_websites.py::test_banner_follows_webring_panel_in_footer` fail on the old markup and belong to task 12.1.
- Task 11 and 12 note: the hook command for the Ringmaster and the Internet Integrity Check were confirmed as written (suite 33 s against a 120 s hook timeout). The hand check ran through the Flask test client against the seeded demo database, not a live server. `seed.py` commits friendships before converting rings, so a `SeedError` in the ring step leaves users and friendships in place until `reset_demo.py` is run again.
