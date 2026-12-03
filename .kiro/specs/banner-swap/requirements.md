# Requirements Document

## Introduction

BannerSwap revives late-1990s banner exchanges for Cyberstead. A Webmaster can opt a published Homestead into BannerSwap. Each participating Homestead then shows one 468x60 banner at the bottom of its page. The banner usually promotes another participating Homestead, chosen by the existing recommendation scoring on shared AI tags. Tagline: "No advertisers. Just neighbours."

As a nod to the monetisation side of link exchanges, about 20% of banner displays instead show a fixed Cyberstead House_Banner. The House_Banner also appears whenever no participant shares tags with the Host, so a participating Homestead always shows a banner. Non-participating Homesteads show none.

The goal is discovery of personal sites. It is not advertising: no credits, advertising currencies, tracking, impression counts or click counts. The 20% share is a random chance per render. Cyberstead stores no counts of House_Banner displays and does not balance the proportion.

This is a small enhancement to the existing prototype. It reuses the customisation catalogue, the homestead component macros, the recommendation scorer and the single Bedrock classification request. Stack, layout and visual rules come from the steering documents (`tech-specs.md`, `structure.md`, `retro-design.md`, `product-overview.md`) and are not repeated here. Requirements 1 to 8 are essential. Requirements 9 and 10 are optional and only built if time remains.

### Assumptions (to confirm in review)

1. Participation and banner settings are saved directly from their own form and take effect immediately. They are not part of the draft and publish cycle, because opting out must remove banners at once.
2. A Webmaster may opt in while unpublished. The Homestead only becomes eligible once published.
3. The banner links to the advertised Homestead's canonical public URL.
4. The host Homestead's tags, not the viewer's, drive relevance. Cyberstead keeps no per-visitor history.
5. The page footer area means the end of the public Homestead page, with the webring and visitor counter regions.
6. The 20% House_Banner chance is drawn independently on every render and applies to every Participant, including those with no eligible candidates.
7. The House_Banner replaces the earlier random-participant fallback and the earlier omit-when-no-candidates behaviour.
8. The House_Banner links to the portal landing page.
9. The existing development database must be reset to pick up new columns, because no migration framework is used.
10. The derived default colours come from the Homestead's saved customisation and are applied as-is at render, even if a colour is not one of the Banner_Config swatches. Only colours submitted through the BannerSwap form must be swatches.

## Glossary

- **BannerSwap**: The optional banner exchange feature described in this document.
- **Participant**: A Homestead that is published and has BannerSwap enabled.
- **Host**: The Participant whose public page is displaying a banner.
- **Advertised_Site**: The Participant that a displayed banner promotes.
- **House_Banner**: The fixed, original Cyberstead banner (also called Cyberstead_Banner) that promotes Cyberstead itself. It needs no Banner_Config or stored data.
- **Random_Source**: The injectable, seedable source of random numbers used for the House_Banner chance and the weighted selection.
- **Banner_Config**: The validated JSON settings for a Homestead's banner: title, background colour, text colour, background pattern, font, icon, layout and call to action (`cta`). It does not contain the tagline or the Tagline_Source.
- **Banner_Swatch**: One colour from the fixed palette of predefined swatches, taken from the existing customisation palette catalogue. Banner colours are chosen only from Banner_Swatches.
- **Stored_Tagline**: The banner tagline override stored on the Website, separately from Banner_Config. It is empty while Tagline_Source is `default`.
- **Tagline_Source**: One of `default`, `ai` or `custom`, recording where the banner tagline came from. It is stored on the Website separately from Banner_Config, so it survives while no Banner_Config is saved.
- **Derived_Defaults**: The banner values computed from the Homestead (title, colours, font and background from its saved customisation, the default `cta`, and the fixed default tagline phrase). The Stored_Tagline, when present, is applied on top of the Derived_Defaults.
- **Default_Tagline**: The fixed default tagline phrase used when Tagline_Source is `default`.
- **Banner_Service**: The new module `app/services/bannerswap.py` that validates Banner_Config and selects banners.
- **Banner_Component**: The Jinja2 macro and CSS that render a banner from a validated Banner_Config.
- **Classifier**: The existing `classification.classify` Bedrock request made on substantive publication.
- **Recommender**: The existing `recommendations.score_candidates` function.
- **Editor**: The existing Homestead editor at `/homestead/edit`.
- **Webmaster**, **Homestead**, **Neighbourhood**, **Neighbours**: As defined in the cyberstead-mvp spec.

## Reuse and Conflict Review

Findings from reviewing the existing code, with the requirement that resolves each one.

| Area | Existing behaviour | Reuse or conflict | Resolved by |
| --- | --- | --- | --- |
| Website model (`models.py`) | No participation or banner fields. Draft and published columns are split. | New columns needed: a participation boolean, a `banner_config` JSON column, a Stored_Tagline, a Tagline_Source and an automatic-tagline boolean. Existing dev databases need a reset. | Req 1, 2 |
| Customisation (`customisation.py`) | `validate` rejects unknown keys, so banner settings cannot live in the homestead `customisation` JSON. The module holds `OPTIONS`, `FONT_STACKS` and `PALETTES`. | Reuse the background, font and decoration option lists and the palette colours as the Banner_Swatches. Keep Banner_Config in its own column and validator. | Req 2 |
| AI rule "AI must not write users' personal content" (`product-overview.md`) | The rule has one exception, for demo data. | Conflict. AI taglines are AI-written promotional copy. Mitigation: AI generation is a separate opt-in, the result is shown in the Editor, the Webmaster can edit it, and it never replaces a custom tagline. This needs explicit approval as a scoped exception to the rule. | Req 4 |
| Classifier (`classification.py`) | One request per substantive publication. The response is `{tags, summary}`. `validate_response` marks the whole response invalid if tags or summary are bad. | Reuse the same request. Add an optional `tagline` field that is validated on its own, so a bad tagline cannot invalidate tags and summary. The request count stays at one. An arriving tagline is stored only as the Stored_Tagline, with no Banner_Config created. | Req 4 |
| Publishing (`publishing.py`) | Customisation-only changes make no AI call. `reclassify` retries on demand. | Banner edits and opt-in changes must not trigger AI. A tagline arrives only through the existing publish or reclassify paths. | Req 4 |
| Recommendations (`recommendations.py`) | `recommend` loads all published sites and pads results with recent sites. `score_candidates` is pure and skips the requester and unpublished sites. | Reuse `score_candidates` with a pre-filtered candidate list. Do not change its signature or the Neighbourhood Watch behaviour. BannerSwap adds its own weighted random pick among all candidates with a score above zero, and the House_Banner fallback. | Req 5 |
| Public page and visitor counter (`websites.py`) | Every non-owner view atomically increments `visitor_count`. The editor preview does not. | The banner, including the House_Banner, must not add counters or logging. Clicking a banner is an ordinary page view of the Advertised_Site and counts as one visit like any other link. The preview route must not select, count or log banners. | Req 5, 6, 7 |
| Template independence (`base_homestead.html`, `homestead.css`) | Theme values are CSS variables on `body.homestead-body`. | The banner must not inherit the Host's colours, font or background. | Req 6 |
| Earlier "omit banner when no eligible sites" behaviour | Original design omitted the banner when no candidate existed and fell back to a random participant. | Superseded. A participating Host always shows a banner: the House_Banner replaces both the random fallback and omission. Non-participants still show none. | Req 5, 6 |
| House ad and "no advertisers" tagline | The feature is described as non-commercial. | Deliberate non-commercial nod to link-exchange monetisation. The House_Banner promotes only Cyberstead and earns nothing. No credits, currencies, impression accounting or stored counts. | Req 5, 7 |
| Components (`components.html`) | One macro per decoration, taking validated keys only. | Add `bannerswap_banner` and house banner macros in the same style, placed in the footer area. | Req 6 |
| Seed (`seed.py`, `demo_data.py`) | `seed` builds `Website` from each `HOMESTEADS` entry and needs no AI. | Extend entries with optional BannerSwap data. Keep existing counts and tests valid. | Req 8 |
| Tests | `tests/conftest.py` isolates the database and injects a fake Bedrock client. | Reuse for all new tests. | Req 8 |

## Requirements

### Requirement 1: Participation

**User Story:** As a Webmaster, I want to opt my Homestead in or out of BannerSwap, so that I decide whether my site takes part.

#### Acceptance Criteria

1. THE Website model SHALL store BannerSwap participation as a boolean that defaults to false.
2. WHEN a Webmaster submits the BannerSwap form with participation enabled, THE Editor SHALL set participation to true for the Webmaster's own Homestead.
3. WHEN a Webmaster submits the BannerSwap form with participation disabled, THE Editor SHALL set participation to false and the next public view of the Webmaster's Homestead SHALL contain no BannerSwap banner.
4. WHEN a Webmaster opts out, THE Banner_Service SHALL stop selecting that Homestead as an Advertised_Site on the next banner selection.
5. WHILE a Homestead is unpublished, THE Banner_Service SHALL treat the Homestead as not a Participant, whatever its participation setting.
6. THE BannerSwap form SHALL operate only on `current_user.website`, with no website identifier in the request.
7. IF an unauthenticated user submits a BannerSwap form, THEN THE Editor SHALL redirect to the login page and change nothing.
8. THE Editor SHALL reject a BannerSwap form submission that lacks a valid CSRF token.
9. THE Editor SHALL display the text "No advertisers. Just neighbours." in the BannerSwap section.

### Requirement 2: Banner Configuration and Validation

**User Story:** As a Webmaster, I want to customise my banner from a small set of safe options, so that it reflects my site without any custom code.

#### Acceptance Criteria

1. THE Website model SHALL store Banner_Config in a JSON column, separate from the homestead `customisation` column.
2. THE Banner_Service SHALL validate Banner_Config against these fields only: title, background colour, text colour, background pattern, font, icon, layout and `cta`.
3. THE Banner_Service SHALL accept the background pattern, font and icon values only from the existing `customisation.OPTIONS` lists for background, font and decorations, with "none" also allowed for the icon, and SHALL accept `cta` only as one of "CLICK HERE!", "GO!", "NEW!", "NOW!" or "none".
4. THE Banner_Service SHALL accept the background colour and text colour only if each equals a Banner_Swatch, and SHALL reject any other colour value, including free-typed hex values.
5. THE Banner_Service SHALL accept exactly three predefined layout keys.
6. THE Banner_Service SHALL accept a title of 1 to 40 characters in Banner_Config and a Stored_Tagline of 0 to 60 characters, both as plain text with no control characters.
7. IF a Banner_Config contains an unknown key or an unsupported value, THEN THE Banner_Service SHALL reject the whole submission with field-level errors and persist nothing.
8. WHERE a Webmaster has not saved a Banner_Config, THE Banner_Service SHALL derive the banner title from the Homestead title, the colours, font and background from the Homestead's saved customisation, the `cta` as "CLICK HERE!", and the tagline from the Default_Tagline.
9. THE Banner_Service SHALL ignore any stored Banner_Config that fails validation at render time and render the Derived_Defaults instead, still applying the Stored_Tagline.
10. FOR ALL valid Banner_Config values, validating the stored output of a prior validation SHALL return an equal value (idempotence).
11. THE Banner_Service SHALL apply the Stored_Tagline, when present, on top of the Derived_Defaults or the saved Banner_Config.
12. WHILE no Banner_Config is saved and a Stored_Tagline exists, THE Banner_Service SHALL render the Stored_Tagline with title, colours, font and background still derived from the Homestead's current saved customisation.

### Requirement 3: Banner Editing and Preview

**User Story:** As a Webmaster, I want to see my banner before saving, so that I can adjust it with confidence.

#### Acceptance Criteria

1. THE Editor SHALL provide a BannerSwap section with a participation checkbox, a tagline text control, a swatch selector for each of background colour and text colour, selectors for background pattern, font, icon, layout and call to action, a title field and an automatic-tagline checkbox.
2. THE Editor SHALL show a preview of the banner rendered by the Banner_Component from the current, unsaved form values.
3. WHEN a Webmaster requests a banner preview, THE Editor SHALL persist no change to Banner_Config or participation.
4. WHEN a Webmaster requests a banner preview, THE Editor SHALL leave every `visitor_count` unchanged and create no Activity record.
5. IF a banner preview request contains invalid values, THEN THE Editor SHALL show field-level errors and render the preview from the derived defaults.
6. THE Editor SHALL provide no image upload, custom HTML, custom CSS, free-form hex colour entry or free-form graphics control for banners.
7. WHEN a Webmaster saves tagline text equal to the Default_Tagline after whitespace normalisation, THE Banner_Service SHALL set Tagline_Source to `default` and clear the Stored_Tagline, whatever the previous Tagline_Source was, including `custom`.
8. WHEN a Webmaster saves tagline text that differs from both the Default_Tagline and the currently stored tagline, THE Banner_Service SHALL store the text as the Stored_Tagline and set Tagline_Source to `custom`.
9. WHEN a Webmaster saves tagline text equal to the currently stored tagline, THE Banner_Service SHALL keep Tagline_Source unchanged, so that resubmitting unchanged AI-suggested text keeps `ai`.
10. THE Editor SHALL include a "Reset tagline" control that sets Tagline_Source back to `default`, clears the Stored_Tagline and restores the Default_Tagline.

### Requirement 4: AI Tagline Suggestion

**User Story:** As a Webmaster, I want an optional AI-generated tagline, so that I get a playful banner line without writing one myself.

#### Acceptance Criteria

1. THE Website model SHALL store the automatic-tagline setting as a boolean that defaults to false.
2. WHILE the automatic-tagline setting is true and Tagline_Source is not `custom`, THE Classifier request SHALL ask the model for an additional `tagline` field in the same single request.
3. WHILE the automatic-tagline setting is false, THE Classifier request SHALL remain identical to its current form and SHALL NOT ask for a tagline.
4. THE Classifier SHALL validate the `tagline` field separately from `tags` and `summary`, accepting 1 to 60 characters of plain text with no control characters, after whitespace normalisation.
5. IF the `tagline` field is missing or invalid, THEN THE Classifier SHALL still return valid tags and summary, and THE Banner_Service SHALL leave the stored tagline unchanged.
6. WHEN a validated tagline is returned and Tagline_Source is not `custom`, THE Banner_Service SHALL store it as the Stored_Tagline with Tagline_Source `ai`.
7. WHILE Tagline_Source is `custom`, THE Banner_Service SHALL keep the Stored_Tagline when a new tagline is returned.
8. THE Classifier prompt SHALL instruct the model to write a short, playful, enthusiastic tagline in the style of a late-1990s banner ad, to describe only subjects present in the content, and to invent no claims, names or details.
9. THE Classifier SHALL treat Homestead content as untrusted data when requesting a tagline, as it does for tags.
10. WHEN the existing reclassify action succeeds, THE Banner_Service SHALL apply a returned tagline under the same rules as criteria 6 and 7.
11. IF the Classifier fails or Bedrock is unavailable, THEN THE Banner_Service SHALL keep the stored tagline, and publishing, saving and banner display SHALL continue to work.
12. THE Banner_Service SHALL NOT call Bedrock when saving banner settings, previewing a banner, selecting a banner or rendering a page.
13. THE Editor SHALL label an AI-generated tagline as automatically suggested and let the Webmaster edit or replace it.
14. WHEN a tagline is stored under criterion 6 or 10 and no Banner_Config is saved, THE Banner_Service SHALL store only the Stored_Tagline and Tagline_Source and SHALL NOT create a Banner_Config, so that title, colours, font and background keep following the Homestead's saved customisation.

### Requirement 5: Banner Selection

**User Story:** As a visitor, I want banners to point at sites that share the host's interests, and otherwise at Cyberstead itself, so that I discover relevant neighbours without seeing irrelevant ones.

#### Acceptance Criteria

1. WHEN a public page for a Participant is rendered, THE Banner_Service SHALL return exactly one banner, which is either an Advertised_Site or the House_Banner.
2. WHEN a public page for a Participant is rendered, THE Banner_Service SHALL draw one number from the Random_Source before ranking candidates and SHALL return the House_Banner if the number is below 0.20.
3. THE Banner_Service SHALL exclude the Host, unpublished Homesteads and Homesteads with participation disabled from the candidate set.
4. WHEN the House_Banner was not chosen by criterion 2, THE Banner_Service SHALL rank candidates by calling the Recommender with the Host's tags and Neighbourhood and a candidate list already limited to eligible Participants.
5. WHEN at least one eligible candidate has a score above zero, THE Banner_Service SHALL choose among all eligible candidates with a score above zero by weighted random selection using the Random_Source, where a higher score gives a higher weight.
6. WHEN a candidate has no shared tags with the Host but is in the same or a different Neighbourhood, THE Banner_Service SHALL allow selecting it only if its score is above zero.
7. IF no eligible candidate has a score above zero, including when no eligible candidate exists, THEN THE Banner_Service SHALL return the House_Banner.
8. THE Banner_Service SHALL give no extra weight to Homesteads that are Neighbours or Webring members of the Host.
9. THE Banner_Service SHALL select using only persisted tags, Neighbourhood and participation data, with no Bedrock call and no network call.
10. THE Banner_Service SHALL obtain every random decision from a Random_Source that tests can inject or seed.
11. THE Banner_Service SHALL store no record of how many House_Banners or Advertised_Site banners were shown, and SHALL NOT adjust selection to balance or equalise the House_Banner proportion (out of scope).
12. FOR ALL selections, THE Banner_Service SHALL return either a Participant that is published, has participation enabled and differs from the Host, or the House_Banner (invariant).
13. THE Recommender signature and Neighbourhood Watch results SHALL remain unchanged.

### Requirement 6: Banner Display

**User Story:** As a visitor, I want a clear, period-style banner that takes me to the advertised site, so that I can click through easily.

#### Acceptance Criteria

1. WHILE a Participant's public page is rendered, THE Homestead page SHALL show exactly one BannerSwap banner.
2. WHILE a Homestead is not a Participant, THE Homestead page SHALL show no BannerSwap banner and no surrounding banner markup.
3. THE Homestead page SHALL place the banner at the bottom of the page, after the main content, in the footer area with the webring and visitor counter regions.
4. WHEN a visitor activates a banner for an Advertised_Site, THE Banner_Component SHALL navigate directly to the Advertised_Site's canonical public URL, built from `site_number` and the Neighbourhood segment, with no redirect or tracking endpoint.
5. WHEN a visitor activates the House_Banner, THE Banner_Component SHALL navigate directly to the Cyberstead portal landing page, with no redirect or tracking endpoint.
6. THE Banner_Component SHALL render the Advertised_Site's Banner_Config (or Derived_Defaults) with its Stored_Tagline applied as HTML and CSS, with no generated image files.
7. THE Banner_Component SHALL keep 468:60 proportions and scale down without horizontal page scrolling on a 320 pixel wide viewport, for both Advertised_Site banners and the House_Banner.
8. THE Banner_Component SHALL show, for an Advertised_Site, the banner title, the tagline, the Neighbourhood name and site number, the call to action selected in `cta` and a small "BannerSwap" attribution. THE Banner_Component SHALL omit the call to action WHEN `cta` is "none".
9. THE Banner_Component SHALL show, for the House_Banner, fixed original Cyberstead promotional text, a "CLICK HERE!" call to action and a small "BannerSwap" attribution.
10. THE Banner_Component SHALL give the link an accessible name that includes the Advertised_Site's title and site number, or, for the House_Banner, the name "Cyberstead".
11. THE Banner_Component SHALL render the Advertised_Site's title, tagline and all other values as autoescaped text, and select styles only through validated class names and validated hex colours.
12. THE Banner_Component SHALL take Advertised_Site colours, font and background only from the Advertised_Site's Banner_Config, and the House_Banner styling only from fixed Cyberstead styles, and the Host's theme variables SHALL NOT alter either.
13. WHERE a banner uses animation, THE Banner_Component SHALL disable the animation under `prefers-reduced-motion: reduce` and use no rapid flashing.
14. THE Banner_Component SHALL use an original beveled, retro style and SHALL NOT use third-party logos, external images, external scripts or external hosts.
15. WHILE the Host's own owner is viewing the Host's draft that is not published, THE Homestead page SHALL omit the banner.
16. THE Banner_Component SHALL be implemented as macros in `homestead/components/components.html` with styles in `components.css`, and THE Webmaster agent SHALL own these templates, styles and visual assets.

### Requirement 7: Privacy and Non-Commercial Scope

**User Story:** As a Webmaster and visitor, I want BannerSwap to be free of tracking and commerce, so that it stays a friendly exchange.

#### Acceptance Criteria

1. THE BannerSwap feature SHALL NOT record banner impressions or clicks, and SHALL NOT add any persisted counter, log table or Activity entry for banner display, including for the House_Banner.
2. THE BannerSwap feature SHALL NOT set cookies, store visitor identifiers or build visitor profiles.
3. THE BannerSwap feature SHALL NOT include credits, advertising currencies, payments, third-party ad networks or external requests.
4. THE House_Banner SHALL promote only Cyberstead, earn nothing and require no Banner_Config or database storage.
5. WHEN any banner is displayed or selected, THE System SHALL leave the Host's `visitor_count` and the Advertised_Site's `visitor_count` unchanged.
6. WHEN a visitor follows a banner link, THE System SHALL treat the visit as an ordinary page view with no banner-specific recording.
7. THE BannerSwap feature SHALL require no new dependency, service or background process.
8. THE BannerSwap feature SHALL leave existing routes, templates, tests and Neighbourhood Watch behaviour working as before.

### Requirement 8: Demo Data and Tests

**User Story:** As a demo presenter, I want seeded BannerSwap participants, so that the feature is visible without live AI.

#### Acceptance Criteria

1. THE seed script SHALL support optional BannerSwap data per entry in `scripts/demo_data.py`, containing participation, Banner_Config, Stored_Tagline, Tagline_Source and the automatic-tagline setting.
2. THE seed script SHALL enable BannerSwap for a representative subset of the demo Homesteads and leave the rest not participating.
3. THE demo data SHALL include participants in different Neighbourhoods that share at least one tag, and at least one participant with a customised banner and one with derived defaults.
4. THE demo data SHALL include predefined taglines, and THE seed script SHALL NOT call Bedrock.
5. THE test suite SHALL cover opt-in and opt-out, ownership and CSRF enforcement, Banner_Config validation including rejection of colours outside the Banner_Swatches and of unsupported `cta` values, the tagline source rules of Requirement 3 criteria 7 to 10, the optional `tagline` field of the Classifier with a mocked Bedrock client, storing an AI tagline without creating a Banner_Config, and the selection exclusions.
6. THE test suite SHALL cover the 20% House_Banner branch using a controlled Random_Source, including draws just below and at 0.20.
7. THE test suite SHALL cover the fallback to the House_Banner when no eligible candidate has a score above zero and when no eligible candidate exists.
8. THE test suite SHALL cover that non-participating Hosts show no banner, that the selected call to action is displayed and omitted for "none", that the banner appears in the page footer area, and that the House_Banner links to the portal landing page.
9. THE test suite SHALL verify that displaying or previewing any banner, including the House_Banner, changes no `visitor_count`, creates no Activity record and stores no banner counts.
10. WHEN the seed script runs, THE seed script SHALL produce at least one Host that has an eligible banner candidate sharing a tag in a different Neighbourhood.
11. THE existing demo data and its counts SHALL remain valid, with the House_Banner requiring no seed data.

### Requirement 9: Deprioritise Known Neighbours (Optional)

**User Story:** As a visitor, I want to see sites I do not already know, so that banners lead to new places.

#### Acceptance Criteria

1. WHERE this enhancement is built, THE Banner_Service SHALL reduce the selection weight of candidates that are accepted Neighbours of the Host, without excluding them.
2. WHERE this enhancement is built, THE Banner_Service SHALL exclude the logged-in viewer's own Homestead from the candidate set.

### Requirement 10: Extra Banner Polish (Optional)

**User Story:** As a Webmaster, I want a few more banner touches, so that my banner feels more authentic.

#### Acceptance Criteria

1. WHERE this enhancement is built, THE Editor SHALL offer a "Make It Worse" style randomise control for banner settings that changes banner settings only, never the tagline text.
2. WHERE this enhancement is built, THE Banner_Component SHALL offer a small number of lightweight CSS animations selectable by the Webmaster.
3. WHERE this enhancement is built, THE Portal SHALL show a BannerSwap explainer page that lists the number of participating Homesteads.
