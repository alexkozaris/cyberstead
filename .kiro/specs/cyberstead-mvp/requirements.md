# Requirements Document

## Introduction

Cyberstead revives late-1990s personal homepages with modern discovery. Webmasters (users) claim a Homestead (personal website), customise it with predefined retro options, and publish it. The Webmaster chooses the Homestead's Neighbourhood when claiming it. AI extracts interest tags and summarises updates, and never decides the Neighbourhood. Deterministic code produces recommendations (Neighbourhood Watch), friendships (Neighbours) and Webrings.

This spec covers the initial end-to-end implementation, including the demo dataset and the Kiro development tooling required by the steering documents. Stack, layout and visual rules are defined in `tech-specs.md`, `structure.md`, `retro-design.md` and `product-overview.md`, and are not repeated here.

### Assumptions and decisions

Confirmed in review:

1. Each Webmaster has exactly one Homestead with a single page. "Multiple pages" from the product overview is deferred.
2. The guestbook is optional and is the last feature built, only if time remains.
3. Webring membership is whole connected components of accepted friendships, so one Webring per component.
4. `python-dotenv` and Hypothesis are acceptable additional dependencies.
5. Kiro agent and hook file formats are checked against the installed Kiro version when those tasks run.

6. The Neighbourhood list is defined in `.kiro/steering/neighbourhoods.md`: QuarterMile, SiliconSwamp, DustyAttic, MoshPit, PwnagePlaza, HungryHollow, CouchDistrict, ScenicRoute, ObscurityDept. Each has a CamelCase key (used in URLs and stored as the category). The Neighbourhood page lives at `/<Neighbourhood>/`, sample tags and a tagline. The list is defined once in code (`app/neighbourhoods.py`) and used by claim-time validation, the claim form, the portal and the seed data. ObscurityDept is a normal selectable Neighbourhood for content that fits nowhere else. It is not a fallback for AI output.

6a. The Webmaster picks the Neighbourhood at claim time (not at registration). It is permanent, and AI never assigns or changes it.

Unconfirmed:

7. A visitor count increments once per page view that is not by the owner. It is not unique-visitor tracking.
8. Visual customisation changes take effect on publish alongside content. Only content changes trigger AI.

## Glossary

| Term | Meaning |
| --- | --- |
| Webmaster | A registered user who owns a Homestead |
| Homestead | A personal website (one per Webmaster) |
| Neighbourhood | A fixed thematic category chosen by the Webmaster when claiming a Homestead, and permanent thereafter |
| Neighbours | Homesteads connected by an accepted friendship |
| Webring | A connected component of accepted friendships, with 2 or more members |
| Publication | The act of making the current draft public |
| Metadata | AI-generated tags and update summary for a Homestead. The Neighbourhood is not part of Metadata |
| Substantive publication | A publication where the Markdown content or title changed |

## Requirements

### Requirement 1: Registration and Authentication

**User Story:** As a visitor, I want to create an account and sign in, so that I can claim and manage my Homestead.

#### Acceptance Criteria

1. WHEN a visitor submits a unique username and a valid password THEN the system SHALL create an account storing only a Werkzeug password hash.
2. IF the username is already taken, malformed, or the password is too short THEN the system SHALL reject the registration with a field-level error and create no account.
3. WHEN a Webmaster submits valid credentials THEN the system SHALL start a Flask-Login session.
4. IF credentials are invalid THEN the system SHALL show a generic error that does not reveal which field was wrong.
5. WHEN a Webmaster logs out THEN the system SHALL end the session.
6. WHEN an unauthenticated user requests a protected page THEN the system SHALL redirect to login.
7. The system SHALL NOT implement OAuth, MFA, email verification or password recovery.

### Requirement 2: Authorisation and Request Safety

**User Story:** As a Webmaster, I want only myself to be able to change my Homestead.

#### Acceptance Criteria

1. The system SHALL require authentication for all content creation, editing and social actions.
2. The system SHALL allow unauthenticated visitors to view published Homesteads and portal browsing pages.
3. IF a Webmaster attempts to modify a resource they do not own THEN the system SHALL respond 403 or 404 and make no change.
4. The system SHALL apply CSRF protection to every state-changing request.
5. The system SHALL use parameterised database access only (via SQLAlchemy).

### Requirement 3: Claim a Homestead

**User Story:** As a Webmaster, I want to claim a Homestead, so that I have a page to build.

#### Acceptance Criteria

1. WHEN a Webmaster without a Homestead chooses "Claim Your Homestead", gives a title and selects one of the nine Neighbourhoods THEN the system SHALL create an unpublished draft with default content, default customisation and the selected Neighbourhood stored as the Homestead's category.
2. The system SHALL give each Homestead a randomly generated, unique four-digit site number (1000 to 9999) at claim time. The number is permanent. IF no unused number remains THEN the claim SHALL fail with a clear message.
3. The system SHALL prevent a Webmaster from owning more than one Homestead.
4. A draft Homestead SHALL NOT be visible to anyone except its owner.
5. The claim form SHALL require a Neighbourhood choice from the closed set of nine Neighbourhoods and SHALL NOT preselect a default.
6. IF the Neighbourhood choice is missing or is not one of the nine Neighbourhoods THEN the system SHALL validate it server-side, create no Homestead, and show a field-level error.
7. The system SHALL keep the chosen Neighbourhood unchanged for the life of the Homestead. No editor control, request or AI result SHALL be able to change it.

### Requirement 4: Homestead Editor

**User Story:** As a Webmaster, I want a simple editor with preview, so that I can write and style my page without writing HTML.

#### Acceptance Criteria

1. The editor SHALL provide a title field, a Markdown textarea, customisation controls, preview, save and publish.
2. WHEN the Webmaster saves THEN the system SHALL persist the draft Markdown, title and customisation without publishing or invoking AI.
3. WHEN the Webmaster requests a preview THEN the system SHALL render the unsaved draft through the same sanitising pipeline and template used for public display. The preview SHALL NOT change any public state.
4. The editor and portal navigation SHALL remain readable regardless of the selected homepage colours.
5. The editor SHALL NOT include drag-and-drop, block editing or WYSIWYG, and SHALL NOT accept image uploads.
6. The editor SHALL display the Homestead's Neighbourhood as read-only text and SHALL NOT provide a control to change it.

### Requirement 5: Content Rendering and Sanitisation

**User Story:** As a visitor, I want to view Homesteads safely.

#### Acceptance Criteria

1. The system SHALL store original Markdown and convert it to HTML for display.
2. The system SHALL sanitise rendered HTML with nh3 using an allowlist of tags, attributes and URL schemes.
3. The system SHALL strip script elements, event-handler attributes, style attributes, style elements, iframes, forms and similar active content.
4. IF a link or image URL uses a scheme other than http, https or mailto THEN the system SHALL remove it. Raw `javascript:` and `data:` URLs SHALL never be rendered.
5. External links SHALL carry `rel="noopener noreferrer nofollow"`.
6. Images in Markdown SHALL NOT load from third-party hosts. They are rendered as plain links.

### Requirement 6: Visual Customisation

**User Story:** As a Webmaster, I want to pick retro styling options from a menu, so that my Homestead reflects my personality.

#### Acceptance Criteria

1. The system SHALL support selection of: background pattern, font, background/text/heading/link/visited-link colours, historical colour palettes, under-construction banner, visitor counter (with style), marquee text, divider style, animated decorations, 88x31 badges, and webring panel display.
2. The system SHALL store customisation as a JSON object and validate every value server-side against predefined allowed values (enumerations, hex-colour pattern, bounded marquee length).
3. IF validation fails THEN the system SHALL reject the whole change, report the invalid fields and persist nothing.
4. The system SHALL NOT accept user-provided HTML, CSS or JavaScript through customisation.
5. Marquee text SHALL be treated as plain text and escaped.
6. The fonts list SHALL be: Comic Sans MS, Times New Roman, Arial, Courier New, Verdana, Impact, Georgia, Trebuchet MS, each with system fallbacks.
7. Default customisation SHALL be readable.

### Requirement 7: Make It Worse

**User Story:** As a Webmaster, I want a button that randomises my styling, so that I can have fun and adjust the result.

#### Acceptance Criteria

1. The editor SHALL show a prominent "Make It Worse" button.
2. WHEN pressed THEN the system SHALL randomly select values from the predefined options for backgrounds, fonts, colours, banners, dividers, animations and badges, and update the preview and controls.
3. The feature SHALL NOT alter the title or Markdown content.
4. The feature SHALL NOT save or publish. The Webmaster can adjust, discard (revert to last saved) or save the result.
5. The feature SHALL run client-side from the same option lists the server validates against.

### Requirement 8: Publication

**User Story:** As a Webmaster, I want to publish my Homestead so that others can see it.

#### Acceptance Criteria

1. WHEN a Webmaster publishes THEN the system SHALL validate the draft, copy it to the published state, set the published timestamp (UTC) and make the Homestead publicly visible.
2. WHEN the publication is substantive THEN the system SHALL run one classification request (Requirement 9) and record a publication activity event.
3. WHEN only customisation changed THEN the system SHALL publish without AI inference and without creating a new activity event.
4. The system SHALL save the publication and activity event in a single transaction.
5. The system SHALL allow a Webmaster to unpublish their Homestead. An unpublished Homestead is excluded from browsing, recommendations, feeds and webring navigation targets, and does not serve public pages.
6. The system SHALL retain the previously published content to use as context for the next classification.

### Requirement 9: AI Classification

**User Story:** As a Webmaster, I want my Homestead's interest tags and update summary extracted automatically, so that others can discover it.

#### Acceptance Criteria

1. WHEN a substantive publication occurs THEN the system SHALL make a single Bedrock Converse request containing the current content and, if present, the previously published content, and request structured JSON `{tags, summary}`.
2. The system SHALL read AWS region, model ID and timeouts from configuration and SHALL NOT hardcode a model.
3. The system SHALL treat homepage content as untrusted data, SHALL NOT give the model tools, and SHALL NOT send passwords, session data or account details.
4. The system SHALL validate the response before persisting: tags normalised (lowercase, trimmed, deduplicated, length- and count-capped), summary non-empty and length-capped. Unparseable or invalid responses count as failure.
5. IF inference fails, times out or yields an invalid response THEN the system SHALL still complete publication, keep previous metadata, record a generic activity entry, log the error without credentials, and mark the Homestead as classification-pending.
6. A Webmaster SHALL be able to retry classification for a pending Homestead, which updates tags and the associated activity summary only, on success, and never the Neighbourhood.
7. The system SHALL NOT invoke Bedrock when viewing a Homestead, browsing the feed, or navigating a Webring.
8. Automated tests SHALL NOT require AWS access.
9. IF the model response contains a category value THEN the system SHALL ignore it and SHALL NOT use it for placement, URLs or validation failure.
10. The classification prompt SHALL NOT ask the model to choose a Neighbourhood.

### Requirement 10: Public Homestead Pages

**User Story:** As a visitor, I want each Homestead to look like its own independent site.

#### Acceptance Criteria

1. The system SHALL serve a published Homestead at `/<Neighbourhood>/<site number>/` (for example `/QuarterMile/4821/`), where `<Neighbourhood>` is the Homestead's permanent chosen Neighbourhood, using a reusable template driven by customisation values, with a base layout independent of the portal.
2. Portal styles, navigation and scripts SHALL NOT appear on, or affect, Homestead pages. Essential Cyberstead functions (Webring panel, counter, a small "back to Cyberstead" link) remain.
3. WHEN a visitor other than the owner views a published Homestead THEN the system SHALL increment its visitor counter atomically.
4. IF the Homestead is a draft, unpublished or does not exist THEN the system SHALL return 404 to non-owners.
5. The site number alone identifies a Homestead. WHEN the Neighbourhood segment in the URL differs from the Homestead's chosen Neighbourhood THEN the system SHALL redirect to the canonical URL.
6. The Homestead's public URL SHALL never change after claim, including after publication, failed or successful classification, and retry.
7. The page SHALL use semantic HTML (no layout tables), work on small screens, and use CSS animation (never `<marquee>`).
8. Animations SHALL respect `prefers-reduced-motion` and SHALL NOT flash rapidly.
9. Backgrounds and decorations SHALL use local assets or CSS only.

### Requirement 11: Visitor Counter

**User Story:** As a Webmaster, I want a nostalgic visitor counter.

#### Acceptance Criteria

1. WHEN enabled THEN the page SHALL display the real count, zero-padded to six digits, one cell per digit, high contrast, in the chosen style (digital or mechanical).
2. The counter value SHALL be accessible as text for assistive technology.

### Requirement 12: Neighbours (Friendships)

**User Story:** As a Webmaster, I want to connect with other Homesteads so that we form a Webring.

#### Acceptance Criteria

1. WHEN a Webmaster with a published Homestead requests friendship with another published Homestead THEN the system SHALL create a pending request.
2. The system SHALL prevent self-friendship and duplicate or reverse-duplicate requests, enforced at database level.
3. WHEN the receiving owner accepts THEN the system SHALL mark the relationship accepted and reciprocal.
4. WHEN the receiving owner declines, or the requester cancels, THEN the system SHALL remove the pending request.
5. Only the receiving owner SHALL be able to accept or decline, and only the requester to cancel.
6. A Webmaster SHALL be able to remove an accepted friendship.
7. The connections page SHALL list incoming requests, outgoing requests and Neighbours.
8. Recommendations SHALL NOT create friendships.

### Requirement 13: Webrings

**User Story:** As a visitor, I want to hop between connected sites.

#### Acceptance Criteria

1. The system SHALL compute Webrings dynamically from accepted friendships using BFS or DFS over connected components. Pending requests SHALL be ignored.
2. The system SHALL order members deterministically (by Homestead ID) into a circular sequence. Only published Homesteads participate.
3. WHEN a Homestead belongs to a Webring of 2 or more members THEN its page SHALL show a webring panel with a heading, Previous, Next, Random and member count as plain hyperlinks.
4. Previous from the first member SHALL go to the last. Next from the last SHALL go to the first.
5. Random SHALL redirect to a member other than the current one, when more than one exists.
6. The panel SHALL stay identifiable and functional under any homepage theme.
7. Webring computation SHALL NOT use AI or persist a separate membership structure.
8. A Homestead with no accepted friendships SHALL show no webring panel.

### Requirement 14: Neighbourhood Watch (Recommendations)

**User Story:** As a Webmaster, I want suggestions of similar Homesteads.

#### Acceptance Criteria

1. The system SHALL score candidates deterministically from overlapping normalised tags, with a smaller bonus for the same Neighbourhood.
2. The system SHALL exclude the requester's own Homestead and any unpublished Homestead.
3. The system SHALL rank by descending score, breaking ties consistently (by Homestead ID).
4. Each recommendation SHALL show a short shared-interest explanation (shared tags or shared Neighbourhood).
5. IF the requester has no metadata THEN the system SHALL still return a reasonable list, using the requester's chosen Neighbourhood for the same-Neighbourhood bonus and falling back to the most recently published Homesteads.
8. The same-Neighbourhood bonus SHALL be based on the chosen Neighbourhood, which every Homestead has regardless of AI metadata.
6. The system SHALL NOT use embeddings, vector search, collaborative filtering or extra inference requests.
7. The system SHALL make no AI call when generating recommendations.

### Requirement 15: What's New (Activity Feed)

**User Story:** As a visitor, I want to see recent updates across Cyberstead.

#### Acceptance Criteria

1. The system SHALL list activity events newest first, each with Homestead, UTC timestamp and summary.
2. WHEN AI metadata is unavailable THEN the event SHALL carry a generic summary.
3. The feed SHALL show only events from currently published Homesteads, limited to a fixed page size with simple pagination links.
4. The system SHALL NOT implement ranking, infinite scroll or reactions.

### Requirement 16: Portal and Discovery

**User Story:** As a visitor, I want a 1998-style directory to explore.

#### Acceptance Criteria

1. The landing page SHALL show Cyberstead branding, navigation, a Neighbourhood directory with counts, recent What's New items, and site statistics (Homesteads, Webmasters, Webrings).
2. The landing page directory SHALL show each Neighbourhood's name, tagline and Homestead count. A Neighbourhood page SHALL show its tagline, sample tags and published Homesteads.
3. Pages SHALL show a tag-based browse view of published Homesteads sharing a tag.
4. A signed-in Webmaster's dashboard SHALL show their Homestead status, pending requests and Neighbourhood Watch.
5. Portal copy SHALL use the Cyberstead terminology table and British spelling.
6. The portal SHALL follow the directory look from `retro-design.md` and NOT use dashboard or social-card layouts.

### Requirement 17: Retro Design Compliance

**User Story:** As the project owner, I want an authentic 1996-2001 look that is still accessible and secure.

#### Acceptance Criteria

1. The system SHALL provide reusable components for: under-construction banner, visitor counter, marquee, dividers, animated decorations, 88x31 badges and the webring panel.
2. All badges and artwork SHALL be original, with no third-party logos or trademarks.
3. Functional images SHALL have meaningful alt text and decorative images empty alt text.
4. Interactive controls SHALL be keyboard accessible.
5. Portal and homepage stylesheets SHALL be separate and isolated.
6. There SHALL be no frontend framework, build pipeline or Node dependency.

### Requirement 18: Configuration and Local Run

**User Story:** As a developer, I want a simple local setup.

#### Acceptance Criteria

1. The system SHALL read configuration from environment variables: secret key, database path, environment, AWS region, Bedrock model ID, AI timeouts, optional demo mode.
2. The system SHALL provide `.env.example` and non-sensitive local defaults.
3. The SQLite database SHALL live in the Flask instance directory with foreign keys enforced.
4. The workflow `uv venv`, `source .venv/bin/activate`, `uv pip install -r requirements.txt`, `python run.py` SHALL start the app bound to localhost.
5. The repository SHALL NOT contain credentials, `.env`, virtual environments or database files (verified via `.gitignore`).
6. Timestamps SHALL be stored in UTC.

### Requirement 19: Demonstration Data

**User Story:** As a presenter, I want a repeatable, offline-capable demo.

#### Acceptance Criteria

1. A seed script SHALL create fictional Webmasters and Homesteads, each with a chosen Neighbourhood, covering every Neighbourhood and the personas in `retro-design.md`, with varied quality, writing and styles.
2. Seed data SHALL include predefined tags and update summaries, overlapping tags across Neighbourhoods, accepted and pending friendships forming at least two Webrings, and recent activity with summaries. It SHALL NOT call Bedrock.
3. The reset operation SHALL only run when explicitly invoked and SHALL verify it targets the demo database before deleting anything.
4. The seeded app SHALL be fully demonstrable with Bedrock unavailable.
5. Demo credentials SHALL be documented in the README and be usable only in local development.

### Requirement 20: Testing

**User Story:** As a developer, I want confidence in core behaviour.

#### Acceptance Criteria

1. Pytest tests SHALL use an isolated SQLite database and a mocked Bedrock client.
2. Tests SHALL cover: registration and login, ownership and authorisation, publication, sanitisation, customisation validation, AI response validation and failure handling, recommendation scoring and filtering, friendship rules, and webring membership and circular navigation.
3. Hypothesis property tests MAY be added for friendship and webring invariants, after core tests pass.

### Requirement 21: Kiro Development Tooling

**User Story:** As the project owner, I want the project to demonstrate Kiro's capabilities.

#### Acceptance Criteria

1. The workspace SHALL contain a custom agent "The Webmaster" under `.kiro/agents/`, scoped to templates, stylesheets, retro assets, the editor presentation and customisation, following `retro-design.md`.
2. An "Internet Integrity Check" hook SHALL run the relevant tests when application logic changes, report failures, and not trigger code modification or repeated agent runs.
3. A manually invoked "Reboot the Internet" hook SHALL run the seed/reset script and be limited to the demo database.
4. An optional retro-compliance review hook MAY be added.
5. Kiro tooling SHALL be independent of runtime application behaviour.

### Requirement 22: Guestbook (Optional)

**User Story:** As a visitor, I want to sign a Homestead's guestbook.

#### Acceptance Criteria

1. IF built, an authenticated user SHALL be able to sign a published Homestead's guestbook with a plain-text message of bounded length, shown newest first and escaped on output.
2. IF built, the owner SHALL be able to delete entries on their own guestbook.
3. IF built, the Homestead owner SHALL be able to enable or disable the guestbook through customisation.

## Out of Scope

Image uploads, multiple pages per Homestead, OAuth/MFA/email/password recovery, likes or reactions, ranking algorithms, embeddings, background workers, migrations framework, containers, frontend build tooling, and AI-written user content.
