# Implementation Plan: BannerSwap

## Overview

This plan adds the optional BannerSwap banner exchange to the existing Flask app, in Python as the design specifies. It builds the model and service first, then the Classifier tagline, the banner component, the editor routes, the public page wiring and seed data. Requirements 1 to 8 are essential. Requirements 9 and 10 are optional (task 9 and 10). Visual work (banner macros, CSS, editor section, preview presentation, page footer markup) is assigned to the Webmaster agent. Requirement numbers refer to `requirements.md` and property numbers refer to `design.md`.

## Tasks

- [x] 1. Data model and BannerSwap service
  - [x] 1.1 Add the five `Website` columns in `app/models.py`
    - Add `bannerswap_enabled`, `banner_config` (nullable JSON), `bannerswap_auto_tagline`, `tagline_source` and `stored_tagline` with the defaults from the design
    - _Requirements: 1.1, 2.1, 4.1_

  - [x] 1.2 Implement `app/services/bannerswap.py`
    - Constants, `validate_config`, `validate_tagline`, `save_tagline`, `reset_tagline`, `derive_defaults`, `effective_config`, `apply_tagline` and `select_banner` with an injectable Random_Source
    - Reuse `customisation.OPTIONS`, `FONT_STACKS`, `PALETTES` and `recommendations.score_candidates` (pass `limit=len(eligible) or 1`); do not change their signatures
    - _Requirements: 2.2 to 2.12, 3.7 to 3.10, 4.6, 4.7, 4.14, 5.1 to 5.8, 5.10, 5.12, 5.13_

  - [x] 1.3 Write property test for Banner_Config validation
    - **Property 1: Banner_Config validation accepts valid input and never persists on rejection**
    - **Validates: Requirements 2.2, 2.3, 2.4, 2.5, 2.6, 2.7**
    - File: `tests/test_bannerswap_prop_validation.py`

  - [x] 1.4 Write property test for validation idempotence
    - **Property 2: Banner_Config validation is idempotent**
    - **Validates: Requirements 2.10**
    - File: `tests/test_bannerswap_prop_idempotence.py`

  - [x] 1.5 Write property test for effective configuration
    - **Property 3: Effective configuration falls back to Derived_Defaults and applies the Stored_Tagline on top**
    - **Validates: Requirements 2.8, 2.9, 2.11, 2.12**
    - File: `tests/test_bannerswap_prop_effective.py`

  - [x] 1.6 Write property test for tagline save rules
    - **Property 5: Saving tagline text follows one rule set**
    - **Validates: Requirements 3.7, 3.8, 3.9, 3.10**
    - File: `tests/test_bannerswap_prop_tagline_rules.py`

  - [x] 1.7 Write property test for applying an AI tagline
    - **Property 10: Applying a tagline stores only the override and respects the custom lock**
    - **Validates: Requirements 4.6, 4.7, 4.10, 4.14**
    - File: `tests/test_bannerswap_prop_apply.py`

  - [x] 1.8 Write property test for the 20% House_Banner draw
    - **Property 12: The 20% draw picks the House_Banner below its threshold**
    - **Validates: Requirements 5.2**
    - File: `tests/test_bannerswap_prop_house_draw.py`, with a stub Random_Source

  - [x] 1.9 Write property test for the weighted pick
    - **Property 13: Selection is a weighted pick over all positive-score candidates**
    - **Validates: Requirements 5.4, 5.5**
    - File: `tests/test_bannerswap_prop_weighted.py`

  - [x] 1.10 Write property test for the zero-score fallback
    - **Property 14: No positive-score candidate forces the House_Banner**
    - **Validates: Requirements 5.7**
    - File: `tests/test_bannerswap_prop_fallback.py`

  - [x] 1.11 Write property test for the eligibility invariant
    - **Property 15: Selection always honours the eligibility invariant**
    - **Validates: Requirements 1.4, 1.5, 5.1, 5.3, 5.6, 5.12**
    - File: `tests/test_bannerswap_prop_eligibility.py`

  - [x] 1.12 Write unit tests for the service
    - `derive_defaults` from known customisation, stored tagline with no `banner_config`, empty tagline renders the Default_Tagline, a Neighbour gets no bonus (5.8)
    - File: `tests/test_bannerswap.py`
    - _Requirements: 2.8, 2.12, 3.7 to 3.10, 5.8_

- [x] 2. Classifier tagline and publishing wiring
  - [x] 2.1 Extend `app/services/classification.py`
    - `build_system_prompt(include_tagline)`, optional `tagline` field validated separately from `tags` and `summary`, `ClassificationResult.tagline`, and `classify(..., want_tagline=False)`; the request is unchanged when no tagline is wanted
    - Keep the tagline instruction inside the untrusted-data framing
    - _Requirements: 4.2, 4.3, 4.4, 4.5, 4.8, 4.9_

  - [x] 2.2 Wire `app/services/publishing.py`
    - In `publish` and `reclassify`, compute `want_tagline = bannerswap_auto_tagline and tagline_source != "custom"`, pass it to `classify`, and call `bannerswap.apply_tagline` only when the result is ok. Add no extra Bedrock call
    - _Requirements: 4.2, 4.3, 4.6, 4.7, 4.10, 4.11, 4.12, 4.14_

  - [x] 2.3 Write property test for the want-tagline condition
    - **Property 7: The want-tagline condition exactly controls the request shape**
    - **Validates: Requirements 4.2, 4.3**
    - File: `tests/test_bannerswap_prop_want_tagline.py`, using `StubBedrock`

  - [x] 2.4 Write property test for tagline normalisation
    - **Property 8: Tagline normalisation accepts only short plain text**
    - **Validates: Requirements 4.4**
    - File: `tests/test_bannerswap_prop_tagline_norm.py`

  - [x] 2.5 Write property test for tagline independence
    - **Property 9: Tagline validity is independent of tags and summary validity**
    - **Validates: Requirements 4.5, 4.11**
    - File: `tests/test_bannerswap_prop_independence.py`

  - [x] 2.6 Write unit tests for the Classifier and publishing
    - Prompt wording and untrusted-data framing, unchanged request without a tagline, `publish` and `reclassify` store a tagline without creating a `banner_config`
    - File: `tests/test_classification.py` (extend)
    - _Requirements: 4.3, 4.8, 4.9, 4.10, 4.14_

- [x] 3. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 4. Banner component (Webmaster agent)
  - [x] 4.1 Add `bannerswap_banner` and `house_banner` macros to `homestead/components/components.html` and a "BannerSwap" section to `components.css`
    - 468:60 box that scales to 320px, title, tagline, Neighbourhood and site number, `cta` (omitted for `none`), "BannerSwap" attribution, accessible link names, autoescaped text, per-banner CSS variables, fixed House_Banner styling, `prefers-reduced-motion` handling, original local retro look only
    - _Requirements: 6.4 to 6.14, 6.16_

  - [x] 4.2 Write property test for banner markup
    - **Property 16: Banner markup renders validated content as escaped text**
    - **Validates: Requirements 6.4, 6.5, 6.6, 6.8, 6.9, 6.10, 6.11**
    - File: `tests/test_bannerswap_prop_markup.py`

- [x] 5. Editor routes
  - [x] 5.1 Add `editor.save_bannerswap` and `editor.preview_bannerswap` to `app/routes/editor.py`
    - Login required, act only on `current_user.website`, validate with the service, commit immediately, return 400 with field errors on failure, support the "Reset tagline" field, and make preview persist nothing, call no Bedrock and fall back to `derive_defaults` on invalid input
    - _Requirements: 1.2, 1.3, 1.6, 1.7, 1.8, 2.7, 3.3, 3.4, 3.5, 3.7 to 3.10, 4.12_

  - [x] 5.2 Write property test for authorization
    - **Property 6: Unauthorized or unowned submissions change nothing**
    - **Validates: Requirements 1.6, 1.7**
    - File: `tests/test_bannerswap_prop_authz.py`

  - [x] 5.3 Write property test for preview
    - **Property 4: Banner preview is side-effect free**
    - **Validates: Requirements 3.3, 3.4, 3.5**
    - File: `tests/test_bannerswap_prop_preview.py`

  - [x] 5.4 Write unit tests for the editor routes
    - Opt-in and opt-out, CSRF rejection, rejected swatch and `cta` values, Reset tagline, empty tagline
    - File: `tests/test_editor.py` (extend)
    - _Requirements: 1.2, 1.3, 1.8, 2.4, 2.7, 3.10_

- [x] 6. Public page and editor UI
  - [x] 6.1 Select the banner in `app/routes/websites.py`
    - For a published Participant viewed publicly, query eligible candidates, call `select_banner`, and pass a banner dict (canonical URL, site number, Neighbourhood, effective config and tagline, or the house flag) to the template. Do nothing for non-participants and for the owner's unpublished draft. Touch no counter and write no Activity
    - _Requirements: 5.1, 5.9, 6.1, 6.2, 6.15, 7.1, 7.5, 7.6_

  - [x] 6.2 Render the banner in `homestead/page.html` (Webmaster agent)
    - Place it in the footer area after the webring panel and visitor counter, with no markup when `banner` is empty
    - _Requirements: 6.1, 6.2, 6.3, 6.16_

  - [x] 6.3 Add the BannerSwap section to `edit.html` (Webmaster agent)
    - Own form with CSRF token, participation and automatic-tagline checkboxes, tagline input, swatch radios for the two colours, selects for pattern, font, icon, layout and `cta`, title field, "Reset tagline", the "No advertisers. Just neighbours." text, an "automatically suggested" label for AI taglines, and a preview area using the same macros. Add no upload, HTML, CSS or hex controls. Use `editor.css` and small vanilla JS only if needed
    - _Requirements: 1.9, 3.1, 3.2, 3.6, 4.13, 6.16_

  - [x] 6.4 Write property test for no Bedrock calls
    - **Property 11: BannerSwap operations never call Bedrock**
    - **Validates: Requirements 4.12, 5.9**
    - File: `tests/test_bannerswap_prop_no_bedrock.py`

  - [x] 6.5 Write property test for visitor counts
    - **Property 17: Banner display never changes visitor counts**
    - **Validates: Requirements 7.1, 7.5**
    - File: `tests/test_bannerswap_prop_counts.py`

  - [x] 6.6 Write unit tests for the public page
    - No banner for non-participants and unpublished drafts, banner after the webring panel, `cta` shown and omitted, House_Banner links to the portal landing page, fallback when no candidate scores above zero
    - File: `tests/test_websites.py` (extend)
    - _Requirements: 5.7, 6.2, 6.3, 6.5, 6.8, 6.15, 8.7, 8.8_

- [x] 7. Demo data
  - [x] 7.1 Extend `scripts/demo_data.py` and `scripts/seed.py`
    - Optional `bannerswap` dict per entry; enable a subset, with participants in different Neighbourhoods sharing a tag, one customised config, one derived banner and predefined taglines. Validate through the service and make no Bedrock call. Keep existing counts valid
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.10, 8.11_

  - [x] 7.2 Write seed tests
    - Mix of participants and non-participants, a cross-Neighbourhood shared tag, existing counts unchanged
    - File: `tests/test_seed.py` (extend)
    - _Requirements: 8.2, 8.3, 8.10, 8.11_

- [x] 8. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 9. Optional: deprioritise known Neighbours (Requirement 9)
  - [x] 9.1 Reduce the weight of accepted Neighbours and exclude the logged-in viewer's own Homestead in `select_banner`
    - Add a unit test in `tests/test_bannerswap.py`
    - _Requirements: 9.1, 9.2_

- [x] 10. Optional: extra banner polish (Requirement 10)
  - [x] 10.1 Add a banner "Make It Worse" control and a few selectable CSS animations (Webmaster agent)
    - Randomise banner settings only, never the tagline; honour `prefers-reduced-motion`
    - _Requirements: 10.1, 10.2_

  - [x] 10.2 Add a BannerSwap explainer page to the portal (Webmaster agent)
    - List the number of participating Homesteads
    - _Requirements: 10.3_

- [x] 11. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked `*` are optional and can be skipped for a faster MVP. Tasks 9 and 10 cover optional Requirements 9 and 10.
- The design lists one property test file. Each property test here has its own module so tasks can run in parallel without editing the same file.
- Tasks assigned to the Webmaster agent own templates, CSS and editor presentation, per the project steering.
- Delete and recreate the dev database (`scripts/reset_demo.py`) to pick up the new columns.
- Tests use the isolated SQLite database and `StubBedrock`. No test calls live AWS.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["1.2"] },
    { "id": 2, "tasks": ["1.3", "1.4", "1.5", "1.6", "1.7", "1.8", "1.9", "1.10", "1.11", "1.12"] },
    { "id": 3, "tasks": ["2.1"] },
    { "id": 4, "tasks": ["2.2"] },
    { "id": 5, "tasks": ["2.3", "2.4", "2.5", "2.6"] },
    { "id": 6, "tasks": ["3"] },
    { "id": 7, "tasks": ["4.1"] },
    { "id": 8, "tasks": ["4.2", "5.1"] },
    { "id": 9, "tasks": ["5.2", "5.3", "5.4", "6.1"] },
    { "id": 10, "tasks": ["6.2", "6.3"] },
    { "id": 11, "tasks": ["6.4", "6.5", "6.6", "7.1"] },
    { "id": 12, "tasks": ["7.2"] },
    { "id": 13, "tasks": ["8"] },
    { "id": 14, "tasks": ["9.1", "10.1", "10.2"] },
    { "id": 15, "tasks": ["11"] }
  ]
}
```
