# Requirements Document

## Introduction

The Ringmaster upgrades Cyberstead webrings from a side effect of friendships into a first-class feature. A Homestead can belong to many webrings. Webrings come in two kinds that share one membership model, one navigation implementation and one public widget:

- **Community Webrings**, created and described by a Webmaster, who invites other published Homesteads.
- **AI-Discovered Webrings**, proposed by The Ringmaster, an explicitly invoked Bedrock analysis of published Homesteads. The Ringmaster looks for shared themes that cross Neighbourhood lines, for example restoring obsolete electronics across QuarterMile, SiliconSwamp and DustyAttic. It names and describes each ring and explains why each site was picked.

AI only proposes. A Homestead joins a webring only when its Webmaster accepts. Each webring also has a members-only message board: one simple thread, newest post first, visible and writable only by accepted members. Tagline: "Finding your people somewhere in cyberspace."

This is an enhancement to a working prototype. It reuses the Bedrock client, response parsing, `Website` metadata, the pure ring navigation helpers, the `webring_panel` macro and the seed pipeline. Stack, layout and visual rules come from the steering documents and are not repeated here. Requirements 1 to 15 are essential. Requirements 16 to 18 are optional and are built only if time remains.

### Assumptions (to confirm in review)

1. Webring identity in URLs is the integer webring id, for example `/rings/3/`. Homestead identity stays the existing `site_number`. The `?ring=3` context parameter carries the webring id. The example `/homestead/dave?ring=3` in the brief is illustrative; real Homestead URLs stay `/<neighbourhood>/<site_number>/`.
2. Membership has four statuses. `declined` means an invitation was refused. `left` means an accepted member later left. The Ringmaster does not re-invite a Homestead into a Webring where it has a `declined` or `left` Membership, because both are decisions the Webmaster made. The two statuses stay distinct so that the interface can describe them and so that creators can re-invite a former member (Requirement 16).
3. A webring's creator has no special rights beyond inviting other Homesteads in Community Webrings. The ring is not deleted when its creator leaves.
4. Homestead descriptions do not exist as a field. The Ringmaster uses the published title, Neighbourhood, tags and the most recent non-generic activity summary as the content summary.
5. **Decided:** a Homestead's widgets always display when it is an Active_Member of an Active_Webring, for both origins. The per-Homestead `webring_panel` customisation toggle no longer controls display. The key stays in the customisation schema so stored data and Make It Worse keep working, and the editor checkbox is removed.
6. The new tables are created automatically by `db.create_all()` on an existing database, and no existing table changes, so no reset is needed. Friendship-ring conversion runs inside the seed and as an idempotent script command for any other database (Requirement 3).
7. Only published Homesteads can be invited, accepted into, or shown in a webring. Unpublishing does not delete memberships. The Homestead drops out of navigation and returns when it is republished.
8. A webring with fewer than two accepted, published members is "inactive". It has no widget, no directory entry and no public detail page. Its pending invitations remain visible to invitees.

9. The message board is available to any `accepted` member of a Webring, including one that is not yet active, and to nobody else. Posts are plain text, attributed to the author's Homestead title and site number, and cannot be edited. An author can delete their own posts. A member who leaves loses access, and their earlier posts stay for the remaining members.
10. The board is a deliberate, small addition to the "no conventional social media features" non-goal. It has no replies, reactions, follower counts, notifications or ranking, and it is never public.

## Glossary

- **Webring**: A named group of Homesteads with an origin (`manual` or `ai`) and its own circular navigation sequence.
- **Community_Webring**: A Webring with origin `manual`, created by a Webmaster.
- **AI_Webring**: A Webring with origin `ai`, created by The Ringmaster.
- **Membership**: One row linking a Webring to a Homestead, with a status of `invited`, `accepted`, `declined` or `left`.
- **Active_Member**: A Homestead with an `accepted` Membership in a Webring and `is_published` true.
- **Active_Webring**: A Webring with at least two Active_Members.
- **Ring_Context**: The `?ring=<id>` query parameter on a Homestead URL naming the Webring being traversed.
- **Ringmaster_Service**: The new module `app/services/ringmaster.py` that builds the Bedrock request, validates the response and creates Webrings and invitations.
- **Membership_Service**: The new logic (extending `app/services/webrings.py`) that creates, answers and ends Memberships and computes navigation. Manual and AI invitations both use it.
- **Board_Post**: One plain-text message on a Webring's message board, with an author Homestead and a UTC timestamp.
- **Eligible_Site**: A published Homestead with a published title. Only published content and metadata are sent to Bedrock.
- **Webring_Widget**: The single reusable Jinja2 macro that renders one Webring's navigation on a Homestead.
- **Ringmaster_Command**: The protected command `python scripts/ringmaster.py discover` that runs discovery (Requirement 6).
- **Ringmaster_Hook**: The manual Kiro hook "Run The Ringmaster" that runs the Ringmaster_Command against the demonstration database (Requirement 6).
- **Webmaster**, **Homestead**, **Neighbourhood**, **Neighbours**, **Webring**: As defined in the cyberstead-mvp spec. This spec redefines Webring as above.

## Reuse and Conflict Review

Findings from reviewing the current code, with the requirement that resolves each one.

| Area | Existing behaviour | Reuse or conflict | Resolved by |
| --- | --- | --- | --- |
| Webring computation (`services/webrings.py`) | Rings are connected components of accepted `Friendship` rows between published sites. Nothing is persisted. | Conflict: a Webmaster cannot belong to several rings, leave one, or create one. Reuse the pure helpers `prev_next`, `random_member`, `member_count` and `has_ring` unchanged. Replace `build_graph`, `ring_for` and `load_graph` as the source of membership. | Req 1, 3, 10 |
| `Friendship` model and `services/friendships.py` | Canonical pair rows with `pending` and `accepted` statuses. Used by the Neighbours page and by "Request to be Neighbours". | Reuse as is. Friendship behaviour does not change. Friendships stop feeding rings after conversion. | Req 3 |
| Ring routes (`routes/connections.py`) | `/neighbours/ring/<site_number>/previous\|next\|random` redirect within the single implicit ring. | Conflict: a site can now be in many rings. Replace with ring-scoped routes that carry the Webring id. Old URLs must not 500. | Req 10 |
| Public page (`routes/websites.py`, `view`) | Builds one `ring` dict, gated by `theme.webring_panel`. Increments `visitor_count` for non-owners. | Conflict with the toggle gate and the single ring. Build a list of widget dicts instead. Navigation redirects must not add visitor counts beyond the normal view of the destination page. | Req 9, 10 |
| `webring_panel` macro (`components.html`) | One panel with heading "Cyberstead Webring", previous, random, next and a count. | Extend into the one reusable Webring_Widget. Keep the `webring-panel` class and the plain-link structure. | Req 9 |
| Portal statistics (`routes/portal.py`, `_webring_count`) | Counts friendship components with two or more sites. | Replace with a count of Active_Webrings. | Req 11 |
| Portal navigation (`templates/portal/base.html`) | Main nav has Home, Explore, What's New, Neighbourhood Watch and BannerSwap. | Add a "The Ringmaster" link. | Req 8 |
| Neighbours page copy (`templates/connections/index.html`) | Says "Connected Neighbours form a Webring." | Copy becomes wrong. Update it. | Req 3 |
| Bedrock integration (`services/classification.py`) | `classify` is specific to tags and summary. `get_client`, `extract_json`, `_config`, timeouts and the injectable `BEDROCK_CLIENT_FACTORY` are generic. `MAX_OUTPUT_TOKENS` is 400. | Reuse the client, JSON extraction and configuration. Add a separate request builder and validator in the Ringmaster_Service. Do not change `classify`. Discovery needs a larger output token limit. | Req 4, 5 |
| Website metadata (`models.py`) | Has `category`, `tags`, `published_title`, `is_published`, and `Activity.summary`. No description field. | Reuse. No new Website columns are needed. | Req 4 |
| Recommendations (`services/recommendations.py`) | Scores individual sites by shared tags. | No change. The Ringmaster is independent of Neighbourhood Watch and must not alter it. | Req 14 |
| Admin and CLI | No admin role. No Flask CLI commands. `scripts/` holds `seed.py` and `reset_demo.py`. | Global discovery needs a protected trigger. Use a script in `scripts/` backed by a service function, in the style of `reset_demo.py`, not a public route. | Req 6 |
| AI rule "AI must not write users' personal content or choose where their homepage lives" (`product-overview.md`) | One exception, for demo data. | Partial conflict. AI-written webring names and explanations are discovery copy, not homepage content, and AI never places a Homestead in a ring without consent. Needs explicit approval as a scoped extension of the AI rules. | Req 4, 7 |
| Guestbook (`models.GuestbookEntry`, `routes/websites.py`) | A plain-text, length-limited, CSRF-protected message model with an owner-or-author delete rule, rendered newest first with a fixed limit. | Reuse the pattern for Board_Posts: same validation approach, same delete rule, same template style. No shared code is required. | Req 15 |
| Existing tests | `tests/test_webrings_properties.py` tests the friendship graph. `tests/test_connections.py` and `tests/test_seed.py` assert friendship-derived rings. | These tests change with this feature. Pure navigation properties are kept and re-pointed at the new data source. | Req 13 |
| Hooks (`.kiro/hooks/`) | "Internet Integrity Check" runs the whole pytest suite on saving `app/**/*.py` or `config.py`. "Reboot the Internet" is a manual hook that runs `scripts/reset_demo.py` against `instance/cyberstead-demo.db` and refuses other databases. | The integrity hook picks up new tests with no change. Add a manual "Run The Ringmaster" hook modelled on "Reboot the Internet". | Req 6, 13 |
| Editor webring checkbox (`templates/editor/edit.html`, `routes/editor.py`) | A "Show webring panel" checkbox writes `webring_panel` into the customisation. | Conflicts with always-on widgets. Remove the checkbox and its form handling. Keep the schema key, default and validation. | Req 9 |
| Seed (`scripts/seed.py`, `demo_data.py`) | `ACCEPTED_FRIENDSHIPS` creates two friendship rings. `PENDING_REQUESTS` stay pending. | Keep friendships. Convert the two rings (Requirement 3) and add new webring data (Requirement 12). | Req 3, 12 |

## Requirements

### Requirement 1: Unified Webring and Membership Model

**User Story:** As a Webmaster, I want every webring, manual or AI-made, to work the same way, so that membership and navigation behave consistently.

#### Acceptance Criteria

1. THE application SHALL store each Webring with an id, a name, a description, an origin of `manual` or `ai`, an optional creator Homestead and a UTC creation timestamp.
2. THE application SHALL store each Membership with a Webring id, a Homestead id, a status of `invited`, `accepted`, `declined` or `left`, an optional explanation, an invitation timestamp and an optional response timestamp.
3. THE database SHALL enforce a unique pair of Webring id and Homestead id, so that duplicate Memberships cannot exist.
4. THE database SHALL enforce referential integrity from Memberships to Webrings and Homesteads, and SHALL delete a Webring's Memberships when the Webring is deleted and a Homestead's Memberships when the Homestead is deleted. The same cascade SHALL apply to Board_Posts.
5. THE database SHALL restrict the origin and status columns to their allowed values.
6. THE Membership_Service SHALL apply the same navigation, eligibility and status rules to Community_Webrings and AI_Webrings, with no origin-specific branches in navigation code.
7. THE Webring and Membership models SHALL be independent of the `Friendship` model, and no Membership SHALL be created, changed or removed by a friendship request, acceptance, removal or decline.

### Requirement 2: Multiple Memberships and Leaving

**User Story:** As a Webmaster, I want to belong to several webrings and leave any of them, so that my choices about one community do not affect another.

#### Acceptance Criteria

1. THE Membership_Service SHALL allow one Homestead to hold Memberships in any number of Webrings, of either origin, with no fixed limit.
2. WHEN a Webmaster leaves a Webring, THE Membership_Service SHALL set that Membership to `left` and SHALL leave every other Membership and every Friendship unchanged.
3. WHEN a Webmaster declines an invitation, THE Membership_Service SHALL set that Membership to `declined` and SHALL leave every other Membership, every Friendship and every recommendation unchanged.
4. IF a Homestead already has a Membership in a Webring, THEN THE Membership_Service SHALL refuse to create a second one for the same pair and SHALL return the existing Membership unchanged.
5. THE Membership_Service SHALL only allow a Homestead's own Webmaster to accept, decline or leave that Homestead's Membership.
6. THE Membership_Service SHALL only allow the transitions `invited` to `accepted`, `invited` to `declined` and `accepted` to `left`, and SHALL reject every other transition.

### Requirement 3: Friendship-Ring Compatibility and Conversion

**User Story:** As a Webmaster with existing Neighbours, I want my current webring to survive the upgrade, so that nothing I built is lost.

#### Acceptance Criteria

1. THE application SHALL provide an idempotent conversion that creates one Community_Webring for each existing friendship ring (a connected component of accepted friendships with at least two published Homesteads) and an `accepted` Membership for each of its members.
2. THE conversion SHALL give each converted Community_Webring a generated name and a description that states it began as a Neighbours ring, and SHALL record the member with the lowest id as the creator.
3. THE conversion SHALL be safe to run repeatedly, and SHALL NOT create a second ring for a set of members that already forms a converted ring.
4. THE conversion SHALL NOT modify, delete or add any Friendship.
5. AFTER conversion, THE Membership_Service SHALL ignore Friendships when computing any ring.
6. THE seed script SHALL run the conversion so that the demonstration friendship rings appear as Community_Webrings.
7. THE Neighbours page copy SHALL stop stating that Neighbours form a Webring and SHALL link to the webring pages instead.

### Requirement 4: Ringmaster Discovery Request

**User Story:** As a Webmaster, I want an AI to find communities I would not have found myself, so that I meet people with real shared interests outside my Neighbourhood.

#### Acceptance Criteria

1. THE Ringmaster_Service SHALL send exactly one Bedrock Converse request per discovery run, using the existing client, region, model identifier and timeouts from configuration.
2. THE request SHALL contain, for each Eligible_Site, only: its `site_number` as the identifier, its published title, its Neighbourhood, its normalised tags and its most recent non-generic activity summary when one exists.
3. THE request SHALL NOT contain usernames, passwords, session data, draft or unpublished content, visitor counts or any other private account data.
4. THE request SHALL describe all supplied site data as untrusted data, SHALL give the model no tools, and SHALL ask for a single JSON object.
5. THE system prompt SHALL instruct the model to find specific, interesting communities, to prefer themes that cross Neighbourhood lines over same-Neighbourhood groupings, to propose three to eight members per ring where enough relevant sites exist, to use a playful late-1990s voice for names and descriptions, and to include only interests supported by the supplied data.
6. THE prompt SHALL list the names of existing AI_Webrings so that the model avoids proposing them again.
7. IF more Eligible_Sites exist than a fixed configured maximum, THEN THE Ringmaster_Service SHALL send only that many, chosen by a deterministic rule that is documented in the design.
8. IF fewer than three Eligible_Sites exist, THEN THE Ringmaster_Service SHALL make no Bedrock request and SHALL report that there is nothing to discover.
9. THE requested JSON shape SHALL contain a list of webrings, each with `name`, `description` and a list of `members`, each member holding a `site` identifier and a `reason`.

### Requirement 5: Response Validation and Duplicate Prevention

**User Story:** As the operator, I want AI output checked before it touches the database, so that bad output cannot create bad webrings or invitations.

#### Acceptance Criteria

1. THE Ringmaster_Service SHALL parse the response with the existing JSON extraction and SHALL treat an unparseable, wrongly shaped or empty response as a failed run that changes nothing.
2. THE Ringmaster_Service SHALL validate each proposed webring independently, so that one invalid proposal does not discard the valid ones.
3. THE Ringmaster_Service SHALL discard a proposed member whose identifier is not an Eligible_Site that was sent in this request, and SHALL discard repeated identifiers within one proposal.
4. THE Ringmaster_Service SHALL reject a proposal that has fewer than three valid members after discarding, and SHALL truncate a proposal that has more than eight.
5. THE Ringmaster_Service SHALL trim and collapse whitespace in names, descriptions and reasons, SHALL strip control characters, and SHALL reject a proposal whose name, description or any reason is empty or exceeds fixed length limits.
6. THE Ringmaster_Service SHALL reject a proposal whose normalised name (case-insensitive, punctuation removed) matches an existing Webring name.
7. THE Ringmaster_Service SHALL reject a proposal whose member set overlaps an existing AI_Webring's member set above a fixed ratio, so that near-identical rings are not created.
8. THE Ringmaster_Service SHALL ignore any category, Neighbourhood, friendship or status field in the response.
9. THE Ringmaster_Service SHALL create each accepted proposal as one Webring with an `invited` Membership for each member, in one database transaction, and SHALL NOT create any `accepted` Membership.
10. THE Ringmaster_Service SHALL NOT create an invitation for a Homestead that already has any Membership, including `declined` or `left`, in the same Webring.
11. THE rendering of names, descriptions and reasons SHALL use Jinja2 autoescaping, with no `|safe`.

### Requirement 6: Discovery Execution and Failure Handling

**User Story:** As the operator, I want to run discovery on demand from a protected place, so that no visitor can trigger AI inference.

#### Acceptance Criteria

1. THE project SHALL provide a script command (the Ringmaster_Command), `scripts/ringmaster.py discover`, that runs discovery against the current database and prints how many webrings and invitations were created, how many proposals were rejected and why.
2. THE application SHALL NOT expose global discovery on any unauthenticated route.
3. THE Ringmaster_Command SHALL run only inside an application context created by the operator on the host, and SHALL honour `AI_ENABLED` and `BEDROCK_MODEL_ID` as `classify` does.
4. THE project SHALL provide a manual-only Kiro hook named "Run The Ringmaster" in `.kiro/hooks/`, in the same configuration format as "Reboot the Internet", that runs the Ringmaster_Command with `DATABASE_URL=sqlite:///cyberstead-demo.db`.
5. THE Ringmaster_Command SHALL refuse to run unless the target is the demonstration database (using the same check as `scripts/reset_demo.py`) or `DEMO_MODE` is true, and SHALL say so when it refuses.
6. THE Ringmaster_Hook SHALL only report the command's output. It SHALL NOT modify code or re-invoke the agent.
7. IF Bedrock is disabled, unconfigured, times out or returns an invalid response, THEN THE Ringmaster_Command SHALL report a generic failure type, change nothing in the database and exit without raising.
8. THE application SHALL NOT call Bedrock when rendering a Homestead, a webring page, the directory or the Ringmaster page, or when following a navigation link.
9. WHEN discovery runs more than once, THE Ringmaster_Service SHALL preserve every `accepted`, `declined` and `left` Membership and SHALL NOT change any existing Webring's name, description or members.
10. WHEN discovery runs more than once, THE Ringmaster_Service SHALL NOT re-invite a Homestead into a Webring where it already has a Membership.
11. Existing Webrings, their navigation and their pages SHALL remain fully functional when Bedrock is unavailable.
12. THE Ringmaster_Service SHALL log failures by type only, with no credentials, no prompt text and no site content.
13. THE application SHALL NOT use scheduled jobs, background workers or any additional infrastructure.

### Requirement 7: Invitations and Membership Management

**User Story:** As a Webmaster, I want to see, accept, decline and leave webring invitations and memberships, and to start my own community, so that I stay in control of where my Homestead appears.

#### Acceptance Criteria

1. THE application SHALL provide a page for logged-in Webmasters listing their own pending invitations, their accepted Memberships and each Webring's name, description and origin.
2. WHEN a Webmaster accepts an invitation, THE Membership_Service SHALL set the Membership to `accepted`, record the response time and SHALL require the Homestead to be published.
3. WHEN a Webmaster declines an invitation or leaves a Webring, THE Membership_Service SHALL apply Requirement 2.
4. THE application SHALL let a logged-in Webmaster with a published Homestead create a Community_Webring by giving it a name and a description, with validated lengths and plain text only.
5. WHEN a Community_Webring is created, THE Membership_Service SHALL record the creator and SHALL give the creator's Homestead an `accepted` Membership.
6. THE application SHALL let the creator of a Community_Webring invite any other published Homestead by its site number, using the same Membership_Service as The Ringmaster, with an optional plain-text note as the explanation.
7. THE Membership_Service SHALL refuse an invitation for oneself, for an unpublished Homestead, for a Homestead that already has a Membership in that Webring, and from anyone other than the creator.
8. Every state-changing action SHALL be a POST, SHALL require login, SHALL act only on `current_user.website`, SHALL verify ownership server-side, and SHALL require a valid CSRF token.
9. IF a Webmaster requests an action on a Membership that is not theirs, THEN THE application SHALL return 403 or 404 and change nothing.
10. THE application SHALL NOT create a Friendship as a result of any Membership change.

### Requirement 8: The Ringmaster Portal Section

**User Story:** As a Webmaster, I want a Ringmaster page in the portal, so that I can see who the AI thinks I belong with and why.

#### Acceptance Criteria

1. THE portal navigation SHALL include a "The Ringmaster" link, and the page SHALL display the text "Finding your people somewhere in cyberspace."
2. THE page SHALL show, for each pending AI invitation addressed to the logged-in Webmaster's Homestead: the Webring name, its description, the AI explanation of why this Homestead was chosen, a preview of the other proposed and accepted members (title and Neighbourhood), and Accept and Decline buttons.
3. THE page SHALL show the Webmaster's accepted Memberships with a Leave button and a link to the message board (Requirement 15) for each, and a "Discovered by AI" or "Community" indicator.
4. THE page SHALL show pending invitations to Community_Webrings in the same layout, with the creator's note where given.
5. WHEN the Webmaster has no pending invitations, THE page SHALL say so in period-appropriate copy and SHALL link to the webring directory.
6. THE page SHALL be a plain server-rendered page, using the portal style, with no chatbot or conversational interface.
7. THE page SHALL be reachable only by logged-in Webmasters. An unauthenticated visitor SHALL be redirected to the login page.
8. THE page SHALL NOT call Bedrock.

### Requirement 9: Public Webring Widgets

**User Story:** As a visitor, I want to see a webring navigation widget for each ring a Homestead belongs to, so that I can keep exploring any of them.

#### Acceptance Criteria

1. THE public Homestead page SHALL render one Webring_Widget for each Active_Webring that the Homestead is an Active_Member of, stacked vertically in one dedicated section near the bottom of the page.
2. EACH Webring_Widget SHALL show the Webring name, its short description, Previous, Next and Random links, a link to the full membership list, the number of Active_Members, and whether the ring is Community or AI-discovered.
3. AN AI_Webring's widget SHALL carry a small original retro "Discovered by AI" badge.
4. THE application SHALL render every widget through one shared Jinja2 macro, and THE widget SHALL use only plain hyperlinks.
5. THE widget SHALL remain readable and usable under any Homestead theme, and its styles SHALL NOT be changed by the Homestead's customisation.
6. THE widget SHALL use only original artwork and CSS animation that respects `prefers-reduced-motion`, with no flashing.
7. THE application SHALL NOT offer per-widget customisation, ordering or layout controls.
8. IF the Homestead is not an Active_Member of an Active_Webring, THEN THE page SHALL render no widget section.
9. THE widget section SHALL appear regardless of the `webring_panel` customisation key (Assumption 5), and THE editor SHALL no longer offer a "Show webring panel" control.
10. Widgets SHALL be ordered deterministically, by Webring id.

### Requirement 10: Independent Circular Navigation and Ring Context

**User Story:** As a visitor, I want Previous, Next and Random to stay inside the ring I am travelling, so that I do not get lost when a site is in several rings.

#### Acceptance Criteria

1. THE Membership_Service SHALL compute each Webring's navigation sequence from its Active_Members only, ordered by Homestead id, independently of every other Webring.
2. THE sequence SHALL exclude `invited`, `declined` and `left` Memberships and unpublished Homesteads.
3. Next from the last member SHALL return the first member, and Previous from the first member SHALL return the last.
4. Random SHALL return an Active_Member other than the current Homestead.
5. THE public navigation routes SHALL take the Webring id and the current Homestead's site number, and SHALL respond with a redirect to the destination Homestead's canonical URL with `?ring=<id>` appended.
6. THE navigation routes SHALL require no authentication and SHALL NOT call Bedrock.
7. IF the Webring does not exist, is inactive, or the current Homestead is not an Active_Member, THEN THE navigation route SHALL return 404.
8. WHEN a Homestead page is requested with a valid Ring_Context, meaning the Webring exists, is active and the Homestead is an Active_Member, THE page SHALL render that Webring's widget first and SHALL mark it with a retro decorative border or indicator, followed by the other widgets.
9. IF the Ring_Context is missing, malformed or invalid, THEN THE page SHALL render normally with no highlighted widget and no error.
10. THE page SHALL render the visitor's Ring_Context through the widget links only, and SHALL NOT store it in a cookie or session.
11. THE previous `/neighbours/ring/<site_number>/...` URLs SHALL redirect to the Homestead page of the same site instead of failing with a server error.
12. A navigation request SHALL cost one normal visitor count increment on the destination Homestead page and no other counter.

### Requirement 11: Public Webring Directory

**User Story:** As a visitor, I want to browse all active webrings, so that I can find communities to explore.

#### Acceptance Criteria

1. THE application SHALL provide a public page at `/rings/` listing every Active_Webring with its name, description, origin indicator and Active_Member count, in a deterministic order.
2. THE application SHALL provide a public detail page at `/rings/<id>/` showing the name, description, origin, Active_Member count and the list of Active_Members, each linking to the Homestead and showing its title and Neighbourhood.
3. THE directory and detail pages SHALL NOT show `invited`, `declined` or `left` Memberships, AI explanations or any non-active member.
4. IF a Webring is inactive or does not exist, THEN `/rings/<id>/` SHALL return 404.
5. THE detail page and the directory SHALL reuse the existing Homestead list component where practical.
6. THE portal statistics SHALL count Active_Webrings.
7. THE portal navigation or home page SHALL link to the directory.

### Requirement 12: Demonstration Data

**User Story:** As a presenter, I want ready-made webrings, so that I can demonstrate the feature without Bedrock.

#### Acceptance Criteria

1. THE seed SHALL create at least three Community_Webrings, including the two converted friendship rings, and at least three AI_Webrings with their stored names, descriptions and reasons.
2. THE seed SHALL include Homesteads that belong to more than one webring and at least two webrings that share a member, so that a visitor can move between them.
3. THE seed SHALL include webrings whose accepted members come from three or more different Neighbourhoods.
4. THE seed SHALL include one standout cross-Neighbourhood AI_Webring that clearly shows the value of AI discovery, based on the existing seeded tags and content.
5. THE seed SHALL include `accepted` Memberships, several pending AI invitations with explanations addressed to demo Homesteads whose login is documented, and at least one `declined` Membership and at least one `left` Membership.
6. THE seed SHALL include a short message board of fictional posts in at least two webrings, from accepted members only.
7. THE seed SHALL NOT call Bedrock.
8. THE seed SHALL reference Homesteads by seed username in `scripts/demo_data.py`, and the seed SHALL fail clearly if a username is unknown.
9. ALL seeded webring content SHALL use original, fictional, period-appropriate copy and SHALL satisfy the same validation as live AI output.
10. THE demonstration SHALL remain usable with AWS unavailable.

### Requirement 13: Testing

**User Story:** As a developer, I want automated tests, including property-based tests, so that membership and navigation stay correct.

#### Acceptance Criteria

1. THE test suite SHALL use the existing isolated database fixtures and the injectable fake Bedrock client, and SHALL NOT call live Bedrock.
2. THE suite SHALL include Hypothesis tests of the pure navigation and membership functions, covering these properties:
   1. Starting from any member and following Next, a traversal visits every Active_Member exactly once before returning to the start.
   2. Next followed by Previous, and Previous followed by Next, return to the starting Homestead.
   3. Changes to one Webring's Memberships never change another Webring's sequence.
   4. `invited`, `declined` and `left` Memberships never appear in any sequence.
   5. Duplicate Memberships cannot be created.
   6. Leaving one Webring leaves every other Membership and every Friendship unchanged.
   7. For identical members and statuses, a Community_Webring and an AI_Webring produce identical sequences.
   8. For any AI response, no Membership is created for an identifier that was not sent, and none is created as `accepted`.
   9. After any sequence of leave and unpublish operations, the sequence is still a valid cycle that contains only Active_Members.
   10. Random never returns the current Homestead when another Active_Member exists.
   11. A Homestead can read or post to a Webring's board if and only if it has an `accepted` Membership in that Webring, and any other status or absence of Membership denies both.
   12. A board lists posts in descending creation order and never contains a post from another Webring.
3. THE suite SHALL include example-based tests for: response validation cases (bad JSON, duplicates, unknown ids, too few members, over-long text, duplicate names, overlapping member sets), repeated discovery preserving accepted, declined and left decisions, Bedrock failure leaving the database unchanged, the friendship-ring conversion and its idempotence, ownership and CSRF on every state-changing route, ring context rendering and highlighting, invalid context rendering normally, and widgets for multiple rings, and board posting, validation, escaping, deletion by author only, access loss on leaving, and absence of any board data on public pages.
4. THE suite SHALL assert that Homestead rendering and navigation make no Bedrock call.
5. THE existing friendship-graph tests SHALL be updated to the new data source, with no loss of the properties they cover.
6. THE existing "Internet Integrity Check" hook SHALL run the new tests with no configuration change. Hypothesis tests SHALL use a bounded example count so that the hook stays within its timeout.
7. THE seed test SHALL verify the coverage described in Requirement 12.

### Requirement 14: Security, Privacy and Scope

**User Story:** As a Webmaster, I want my choices respected and my data protected, so that AI never decides for me.

#### Acceptance Criteria

1. THE application SHALL require login for creating Webrings, inviting, accepting, declining, leaving, viewing the Ringmaster page and using a webring message board.
2. THE application SHALL validate every user-supplied and AI-supplied string on the server, and SHALL render it escaped.
3. THE application SHALL send no credentials, private account data or unpublished content to Bedrock.
4. THE application SHALL NOT add behavioural tracking, profiling, follower counts, reactions, engagement scoring or ranked feeds.
5. THE application SHALL NOT change Neighbourhood Watch, BannerSwap, Neighbourhood assignment or Friendship behaviour. AI SHALL NOT assign or change a Neighbourhood.
6. THE application SHALL add no new dependency beyond what is already in `requirements.txt`, and no frontend build step.
7. ALL new templates SHALL follow the retro design steering document, and the Webmaster agent SHALL implement the widget, badge, highlight and portal page presentation.
8. ALL new code SHALL stay inside the existing layout: models in `models.py`, logic in `services/`, handlers in `routes/` (a new `rings` blueprint is allowed), presentation in `templates/` and `static/`.

### Requirement 15: Webring Message Board

**User Story:** As a Webmaster in a webring, I want a simple shared discussion with the other members, so that the community can talk to one another.

#### Acceptance Criteria

1. THE application SHALL give every Webring, of either origin, one message board: a single, unthreaded list of Board_Posts with the latest post first.
2. THE application SHALL store each Board_Post with its Webring id, its author Homestead id, its text and a UTC creation timestamp, with foreign keys that delete a Webring's posts when the Webring is deleted and an author's posts when the author's Homestead is deleted.
3. THE application SHALL allow only Webmasters whose Homestead has an `accepted` Membership in the Webring to view or post to its board. Visitors who are anonymous, `invited`, `declined`, `left` or not members SHALL receive a 404 and see no post text.
4. THE application SHALL NOT show Board_Posts, post counts or post authors on any public page, in the directory, in What's New or in any recommendation.
5. THE board SHALL be a page at `/rings/<id>/board` with a post form and the posts, showing for each post the author's Homestead title and site number, the time and the text.
6. THE application SHALL validate a post as plain text of 1 to 500 characters after trimming and collapsing runs of blank lines, with control characters removed, and SHALL reject anything else with a visible error and store nothing.
7. THE application SHALL render posts escaped, preserve line breaks with CSS only, and SHALL NOT render Markdown, links as clickable HTML, images or any user markup.
8. THE application SHALL show the latest 50 posts, newest first, with no infinite scrolling.
9. Posting and deleting SHALL be POST requests that require login, a valid CSRF token and current membership, and SHALL act only on `current_user.website`.
10. THE application SHALL let an author delete their own post, and SHALL return 403 or 404 for any other user and change nothing.
11. THE application SHALL NOT offer editing, replies, reactions, mentions, direct messages, notifications or per-post links.
12. WHEN a Webmaster leaves a Webring, THE application SHALL remove their access to the board at once and SHALL keep their earlier posts for the remaining members.
13. THE application SHALL NOT call Bedrock for any board operation and SHALL NOT send Board_Posts to Bedrock, including in the Ringmaster request.
14. THE Ringmaster page and the Webring's member view SHALL link to the board for accepted members only. The public detail page SHALL NOT mention the board to non-members.
15. THE board page SHALL use the portal style, with period-appropriate guestbook-like presentation and no chatbot or messenger layout.

## Optional Enhancements

Build these only after Requirements 1 to 15 work end to end.

### Requirement 16: Re-invitation and Creator Management

**User Story:** As a creator, I want to manage my community, so that I can correct mistakes.

#### Acceptance Criteria

1. WHERE this enhancement is built, THE creator of a Community_Webring SHALL be able to edit its name and description.
2. WHERE this enhancement is built, THE creator SHALL be able to withdraw a pending invitation, which removes the `invited` row.
3. WHERE this enhancement is built, THE creator SHALL be able to invite a Homestead whose Membership is `declined` or `left`, which resets that Membership to `invited`.

### Requirement 17: Growing Existing AI Webrings

**User Story:** As a Webmaster in an AI-discovered ring, I want the ring to find new neighbours, so that it keeps growing.

#### Acceptance Criteria

1. WHERE this enhancement is built, THE request SHALL include existing AI_Webrings with their names and descriptions, and the response MAY propose additional members for them by Webring id.
2. WHERE this enhancement is built, THE Ringmaster_Service SHALL validate those proposals as in Requirement 5 and SHALL create only `invited` Memberships for Homesteads that have no Membership in that Webring.
3. WHERE this enhancement is built, THE Ringmaster_Service SHALL NOT change the name or description of an existing Webring.

### Requirement 18: Stronger Duplicate Detection

**User Story:** As the operator, I want fewer near-duplicate rings.

#### Acceptance Criteria

1. WHERE this enhancement is built, THE Ringmaster_Service SHALL compare proposed names and descriptions to existing ones by word overlap in addition to the checks in Requirement 5.
2. WHERE this enhancement is built, THE command SHALL report each rejected duplicate with the existing Webring it resembles.

## Decisions Recorded

1. Widgets always display for active members of any ring. The `webring_panel` toggle no longer controls display.
2. The member with the lowest id is the creator of each converted friendship ring.
3. Leaving a ring sets a separate `left` status. The Ringmaster still does not re-invite `declined` or `left` members in the same ring, and only a creator can re-invite them (optional Requirement 16). If you want the AI to be able to re-invite former members, that is a one-line change to Requirement 5.10.
4. AI-written ring names, descriptions and explanations are not user-authored content, so the AI rule in `product-overview.md` is not breached.
5. "Run The Ringmaster" is a manual hook, not a browser button.
6. Each webring has a members-only message board (Requirement 15): one thread, newest first, accepted members only, plain text, 500 characters, authors can delete their own posts.
