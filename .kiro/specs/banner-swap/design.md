# Design Document

## Overview

BannerSwap adds an optional, non-commercial banner exchange to a published Homestead's public page. A Participant's page shows exactly one 468x60 banner in the footer area: either an `Advertised_Site` chosen by the existing recommendation scorer, or the fixed `House_Banner` promoting Cyberstead. The House_Banner appears for a flat 20% of renders (`HOUSE_BANNER_CHANCE = 0.20`), drawn independently every time, and also whenever no eligible candidate scores above zero. Non-participants show no banner.

The feature is deliberately small and reuses four existing pieces of infrastructure instead of building new ones:

- `app/services/customisation.py` supplies the option lists (background, font, decorations), the palette catalogue (`PALETTES`, the source of the Banner_Swatches) and the validation style a `Banner_Config` validator will follow.
- `app/services/recommendations.score_candidates` supplies the pure ranking function. BannerSwap pre-filters the candidate list and does its own weighted pick over the returned scores.
- `app/services/classification.py` supplies the single Bedrock Converse request per publication. BannerSwap adds one optional `tagline` field to the same prompt and response, validated independently so a bad tagline cannot invalidate tags or summary.
- `app/templates/homestead/components/components.html` and `app/static/css/components.css` supply the macro/CSS pattern that the new banner macros follow, loaded only by the public Homestead template.

New state lives in five new columns on `Website`: a participation boolean (`bannerswap_enabled`), a `banner_config` JSON blob, an automatic-tagline boolean (`bannerswap_auto_tagline`), a `tagline_source` string and a `stored_tagline` string. There are no new tables, one new service module (`app/services/bannerswap.py`) and no new Bedrock requests.

Terms follow the requirements glossary: `Banner_Swatch`, `Stored_Tagline`, `Tagline_Source`, `Default_Tagline`, `Derived_Defaults`, `Random_Source`.

## Architecture

```mermaid
flowchart TD
    subgraph Editor
        EF[BannerSwap form section] -->|POST /homestead/bannerswap| ER[editor.save_bannerswap route]
        EF -->|POST /homestead/bannerswap/preview| EP[editor.preview_bannerswap route]
    end
    subgraph Services
        ER --> BS[bannerswap.validate_config / save_tagline]
        EP --> BS
        BS --> CU[customisation.OPTIONS / FONT_STACKS / PALETTES]
        PUB[publishing.publish / reclassify] --> CL[classification.classify]
        CL -->|tags, summary, tagline| BS2[bannerswap.apply_tagline]
    end
    subgraph PublicPage
        VIEW[websites.view] --> SEL[bannerswap.select_banner]
        SEL --> REC[recommendations.score_candidates]
        SEL --> RNG[Random_Source]
        VIEW --> TPL[homestead/page.html]
        TPL --> MACRO[components.html: bannerswap_banner / house_banner]
    end
    DB[(Website: bannerswap_enabled, banner_config,\nbannerswap_auto_tagline, tagline_source, stored_tagline)]
    ER --> DB
    BS2 --> DB
    SEL --> DB
```

- **Editor route** (`app/routes/editor.py`): a new section handled by two new endpoints, `editor.save_bannerswap` and `editor.preview_bannerswap`, following the existing pattern of `save`/`preview`/`publish`. They act on `current_user.website` only, save immediately (not through the draft/publish cycle, Requirements Assumption 1), and never call Bedrock.
- **Banner service** (`app/services/bannerswap.py`, new): pure validation (`validate_config`, `validate_tagline`), `save_tagline` (the Req 3.7 to 3.10 rules), `derive_defaults`, `effective_config`, `apply_tagline` and an injectable-random `select_banner`.
- **Classification** (`app/services/classification.py`): extend the prompt and `validate_response` with an optional `tagline` key, gated by a parameter so the request shape does not change when a tagline is not wanted.
- **Publishing** (`app/services/publishing.py`): pass the want-tagline condition into the classify call and apply a validated tagline through `bannerswap.apply_tagline`.
- **Public page** (`app/routes/websites.py`, `homestead/page.html`): call `bannerswap.select_banner` only for a published Participant being viewed publicly, and pass the result to the footer macros.
- **Components** (`components.html`, `components.css`): two new macros owned by the Webmaster agent (Req 6.16).

## Components and Interfaces

### `app/services/bannerswap.py` (new module)

```python
BANNER_TITLE_MAX = 40
BANNER_TAGLINE_MAX = 60
DEFAULT_TAGLINE = "No advertisers. Just neighbours."
HOUSE_BANNER_CHANCE = 0.20
LAYOUTS = ("classic", "stacked", "badge-left")  # exactly three predefined keys
CTA_OPTIONS = ("CLICK HERE!", "GO!", "NEW!", "NOW!", "none")
DEFAULT_CTA = "CLICK HERE!"
BANNER_SWATCHES = <sorted distinct colour values across customisation.PALETTES>
TAGLINE_SOURCE_DEFAULT = "default"
TAGLINE_SOURCE_AI = "ai"
TAGLINE_SOURCE_CUSTOM = "custom"

def validate_config(data): ...
    # -> (clean_dict, errors_dict). Mirrors customisation.validate's contract:
    # an unknown key or unsupported value rejects the whole submission and
    # nothing is persisted (Req 2.7).
    # Accepted keys only: title, colour_bg, colour_text, background, font,
    # icon, layout, cta. There is no tagline or tagline_source key.
    # title: plain text, 1-40 chars, no control characters (Req 2.6).
    # colour_bg / colour_text: must equal a Banner_Swatch; free hex is rejected (Req 2.4).
    # background / font: from customisation.OPTIONS. icon: from the decoration
    # options plus "none" (Req 2.3). layout: one of LAYOUTS (Req 2.5).
    # cta: one of CTA_OPTIONS (Req 2.3).

def validate_tagline(text): ...
    # -> (normalised_text, error). Whitespace-normalised plain text, 0-60 chars,
    # no control characters (Req 2.6). "" is valid.

def save_tagline(website, submitted): ...
    # One rule set (Req 3.7-3.9), with s = normalised submitted text:
    #   s == DEFAULT_TAGLINE            -> tagline_source="default", stored_tagline="" (even from "custom")
    #   s == website.stored_tagline     -> nothing changes (unchanged AI text stays "ai")
    #   otherwise (differs from both)   -> stored_tagline=s, tagline_source="custom"
    # The default-phrase check runs first.

def reset_tagline(website): ...
    # tagline_source="default", stored_tagline="" (Req 3.10).

def derive_defaults(website): ...
    # -> Derived_Defaults config dict (no tagline): title from website.title;
    # colour_bg, colour_text, font and background from the Homestead's saved
    # customisation (customisation.default_customisation() when none); cta
    # "CLICK HERE!"; icon "none"; layout "classic". These colours are applied
    # as-is at render even if they are not Banner_Swatches (Requirements Assumption 10).

def effective_config(website): ...
    # -> (config, tagline).
    # config = website.banner_config if validate_config accepts it cleanly,
    #          else derive_defaults(website)  (Req 2.9; absent config likewise, Req 2.8).
    # tagline = website.stored_tagline if non-empty else DEFAULT_TAGLINE (Req 2.11, 2.12).
    # Derived defaults are recomputed from the Homestead's current saved
    # customisation on each call, so they keep following it when only a
    # Stored_Tagline exists.

class RandomSource(Protocol):
    def random(self) -> float: ...                 # [0.0, 1.0)
    def choices(self, population, weights): ...    # weighted pick, 1 result

def select_banner(host, candidates, random_source=random): ...
    # -> BannerSelection(kind="house"|"participant", website=<Website|None>)
    # 1. draw = random_source.random(); if draw < HOUSE_BANNER_CHANCE: house (Req 5.2).
    # 2. eligible = [c for c in candidates if c.id != host.id and c.is_published
    #                and c.bannerswap_enabled]                         (Req 5.3)
    # 3. scored = recommendations.score_candidates(host.id, host.tags,
    #    host.category, eligible, limit=len(eligible) or 1)   # limit covers ALL eligible
    #    candidates so the weighted pick sees every positive score (Req 5.4)
    # 4. positive = [r for r in scored if r.score > 0]
    # 5. if not positive: house (Req 5.7).
    # 6. weighted-random single pick over ALL positive-score candidates via
    #    random_source.choices(), weight = score (Req 5.5). Not a top-ranked pick.

def apply_tagline(website, tagline): ...
    # Called from publishing.py after a successful classify(). Stores ONLY the
    # override: stored_tagline = tagline, tagline_source = "ai", when tagline is
    # valid and tagline_source != "custom". It never creates or modifies
    # banner_config (Req 4.14). Returns False (no-op) if tagline is missing or
    # invalid, or tagline_source == "custom" (Req 4.5, 4.7).
```

`validate_config`, `validate_tagline` and `derive_defaults` are pure over plain data and a `Website`-like object. `select_banner` is pure over a host and candidates (duck-typed on `id`, `tags`, `category`, `is_published`, `bannerswap_enabled`), with randomness injected like `webrings.random_member` does (`rng or _random`).

### Routes (`app/routes/editor.py`)

- `POST /homestead/bannerswap` (`editor.save_bannerswap`, login required): reads the participation checkbox, the automatic-tagline checkbox, the Banner_Config fields (title, swatch picks for background and text colour, background, font, icon, layout, cta) and the tagline text. It validates with `validate_config` and `validate_tagline`. On success it sets `bannerswap_enabled`, `bannerswap_auto_tagline` and `banner_config`, then calls `save_tagline` so the tagline follows one rule set: the default phrase sets source `default` and clears the Stored_Tagline (even from `custom`); text that differs from both the default phrase and the stored tagline stores it and sets `custom`; text equal to the stored tagline leaves the source unchanged. The route commits immediately and redirects to `editor.edit`. On failure it re-renders the editor with field errors and status 400 and changes nothing (Req 2.7).
- A "Reset tagline" button posts a hidden field that makes `save_bannerswap` call `reset_tagline` (source `default`, Stored_Tagline cleared) and skip `save_tagline` (Req 3.10).
- An empty tagline field is valid (Req 2.6). It follows the same rules: it differs from the default phrase, so it is equal to the stored tagline only when that is already empty (no change). Otherwise it stores an empty Stored_Tagline with source `custom`. An empty Stored_Tagline counts as "not present" (Req 2.11), so the banner renders the Default_Tagline text. The requirements do not say whether an empty custom tagline should instead hide the tagline. Flagged for review.
- `POST /homestead/bannerswap/preview` (`editor.preview_bannerswap`, login required): validates the submitted unsaved values the same way. It falls back to `derive_defaults` and the current stored tagline on invalid input, shows field errors (Req 3.5), and renders through the same macros as the public page. It persists nothing, touches no `visitor_count` and creates no `Activity` (Req 3.3, 3.4).

`edit.html` gains a `<section>` with its own `<form>` and CSRF token (Req 1.8): a participation checkbox, an automatic-tagline checkbox, a tagline text input, swatch pickers for background and text colour (radio swatches, no hex entry), selects for background pattern, font, icon, layout and call to action, a title field, a "Reset tagline" button, the text "No advertisers. Just neighbours." (Req 1.9), and a preview area. An AI-stored tagline is labelled as automatically suggested (Req 4.13). There is no upload, custom HTML or CSS, or free-form graphics control (Req 3.6).

### `app/services/classification.py`

- `build_system_prompt(include_tagline)`: when true, append one instruction asking for an additional `"tagline"` string field in the same JSON object, in the late-1990s banner-ad style, describing only subjects present in the content and inventing no claims, names or details (Req 4.8). The tagline instruction sits inside the existing untrusted-data framing (Req 4.9).
- `validate_response(data)`: `tags` and `summary` validation is unchanged, and a failure there still invalidates the response. A separate `_normalise_tagline(data.get("tagline"))` returns `None` when the field is missing or invalid (1 to 60 characters, plain text, no control characters, after whitespace normalisation). `ClassificationResult` gains `tagline: Optional[str] = None`. A bad or missing tagline never flips `ok` (Req 4.5).
- `classify(current, previous=None, want_tagline=False)`: passes `want_tagline` to `build_system_prompt`. When it is `False`, the request is identical to today's (Req 4.3).

### `app/services/publishing.py`

- Both `publish` and `reclassify` compute `want_tagline = website.bannerswap_auto_tagline and website.tagline_source != "custom"` and pass it to `classification.classify` (Req 4.2, 4.3).
- After the existing tags and summary handling, and inside the same transaction, they call `bannerswap.apply_tagline(website, result.tagline)` only when `result is not None and result.ok` (Req 4.6, 4.10). A missing or invalid tagline, or `tagline_source == "custom"`, leaves the stored tagline untouched (Req 4.5, 4.7). `apply_tagline` never writes `banner_config`.
- No new Bedrock call is added anywhere (Req 4.12).

### `app/routes/websites.py`

In `view()`, after computing `is_owner`, `theme` and `ring`:

```python
banner = None
if site.is_published and site.bannerswap_enabled:
    # An owner's unpublished draft never reaches here (Req 6.15). editor.preview
    # never imports bannerswap or selects a banner (Req 3.4, 4.12).
    candidates = Website.query.filter(
        Website.is_published.is_(True),
        Website.bannerswap_enabled.is_(True),
        Website.id != site.id,
    ).all()
    selection = bannerswap.select_banner(site, candidates)
    banner = _banner_view_data(selection)
```

`_banner_view_data` builds the dict the template needs. For a participant selection it holds `effective_config(selection.website)` (config plus tagline), the canonical URL from `site_number` and the Neighbourhood segment, and the site number and Neighbourhood name. For the house selection it holds a flag, and the macro links to `url_for("portal.index")`. Selection touches only loaded ORM attributes, with no network call (Req 5.9).

### Templates and static assets

- `homestead/page.html`: in the footer area, after the webring panel and the visitor counter region, add `{% if banner %}...{% endif %}` calling `bannerswap_banner` or `house_banner` (Req 6.1 to 6.3). Non-participants get no banner markup (Req 6.2).
- `components.html`: `bannerswap_banner(data)` renders title, the effective tagline, Neighbourhood name and site number, the selected `cta` (omitted when `none`, Req 6.8) and a small "BannerSwap" attribution. `house_banner(data)` renders fixed Cyberstead copy, a fixed "CLICK HERE!" call to action and the attribution (Req 6.9). The link's accessible name includes the title and site number, or "Cyberstead" for the house banner (Req 6.10). All free text is autoescaped and styles come only from validated keys and colours (Req 6.11).
- `components.css`: a new `/* ---------- N. BannerSwap ---------- */` section. `.bannerswap-banner` is a 468:60 box (`width: min(468px, 100%)`, `aspect-ratio: 468/60`) that never scrolls horizontally at 320px (Req 6.7), for both banner kinds. The Advertised_Site banner takes its colours, font and background from inline CSS variables set from that site's own effective config, never from the Host's `body.homestead-body` variables. Derived-default colours are applied as-is. The House_Banner uses fixed Cyberstead styles with no per-site variables (Req 6.12). Animation is disabled under `prefers-reduced-motion` with no rapid flashing (Req 6.13). Assets are local and original (Req 6.14).

### Seed data (`scripts/demo_data.py`, `scripts/seed.py`)

- `demo_data.py`: each `HOMESTEADS` entry may carry a `bannerswap` dict: `{"enabled": bool, "auto_tagline": bool, "config": {...} | None, "stored_tagline": str, "tagline_source": "default"|"ai"|"custom"}`. Entries that omit it do not participate (Req 8.1, 8.2). The data includes participants in different Neighbourhoods sharing a tag, one customised config, one derived-default banner and predefined taglines (Req 8.3, 8.4).
- `seed.py`: sets the five columns from each entry, validating `config` through `validate_config` and the tagline through `validate_tagline` so bad seed data fails loudly. It makes no Bedrock call (Req 8.4). The House_Banner needs no seed data (Req 8.11).

## Data Models

Five new columns on `Website` (`app/models.py`):

```python
bannerswap_enabled = db.Column(db.Boolean, nullable=False, default=False, server_default="0")
banner_config = db.Column(db.JSON, nullable=True)
bannerswap_auto_tagline = db.Column(db.Boolean, nullable=False, default=False, server_default="0")
tagline_source = db.Column(db.String(10), nullable=False, default="default", server_default="default")
stored_tagline = db.Column(db.String(60), nullable=False, default="", server_default="")
```

- `bannerswap_enabled`: participation flag (Req 1.1). A site is only a Participant while also published (Req 1.5).
- `banner_config`: nullable JSON. `None` or a validation failure means "use Derived_Defaults" (Req 2.8, 2.9). It is only written from `validate_config` output.
- `bannerswap_auto_tagline`: the opt-in for AI taglines, default false (Req 4.1). It is independent of participation.
- `tagline_source`: `"default" | "ai" | "custom"`. It is a Website column separate from `banner_config`, so it survives while no Banner_Config is saved.
- `stored_tagline`: the Stored_Tagline override, 0 to 60 characters, empty while the source is `default` (Req 2.6). It is also a separate column so a tagline can exist with no Banner_Config.

No migration framework is used. The dev database must be reset to pick up the new columns (Requirements Assumption 9).

`Banner_Config` JSON shape (validated, no tagline and no tagline source):

```json
{
  "title": "Tony's Turbo Garage",
  "colour_bg": "#222222",
  "colour_text": "#f2f2f2",
  "background": "brushed-metal",
  "font": "Impact",
  "icon": "none",
  "layout": "classic",
  "cta": "CLICK HERE!"
}
```

The colour values in a saved config must each equal a Banner_Swatch. The House_Banner has no config and no row (Req 7.4).

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Banner_Config validation accepts valid input and never persists on rejection

For any dict built only from valid Banner_Config values (title 1-40 plain-text characters, `colour_bg` and `colour_text` each equal to a Banner_Swatch, background and font from `customisation.OPTIONS`, icon from the decoration options or `"none"`, layout one of the three predefined keys, cta one of "CLICK HERE!", "GO!", "NEW!", "NOW!", "none"), `validate_config` SHALL return that data unchanged with no errors. For any dict with an unknown key (including `tagline`), a colour that is not a Banner_Swatch (including free-typed hex), an unsupported cta or any other out-of-range value, `validate_config` SHALL return a non-empty errors dict and the caller SHALL leave the stored `banner_config` unchanged.

**Validates: Requirements 2.2, 2.3, 2.4, 2.5, 2.6, 2.7**

### Property 2: Banner_Config validation is idempotent

For all valid Banner_Config values, validating the clean output of a prior validation SHALL return an equal value with no errors.

**Validates: Requirements 2.10**

### Property 3: Effective configuration falls back to Derived_Defaults and applies the Stored_Tagline on top

For any Website, `effective_config` SHALL return a config that is either the saved Banner_Config (when it validates) or `derive_defaults(website)`, and a tagline equal to the non-empty Stored_Tagline or else the Default_Tagline. When no Banner_Config is saved or it fails validation, the config SHALL equal `derive_defaults(website)` computed from the Website's current title and saved customisation, and this SHALL hold whether or not a Stored_Tagline exists. Changing the Homestead's saved customisation SHALL change the derived config and leave the Stored_Tagline unchanged.

**Validates: Requirements 2.8, 2.9, 2.11, 2.12**

### Property 4: Banner preview is side-effect free

For any form payload (valid or invalid) submitted to the banner preview endpoint, the Website's `bannerswap_enabled`, `banner_config`, `bannerswap_auto_tagline`, `tagline_source` and `stored_tagline` SHALL be unchanged afterward, every `visitor_count` SHALL be unchanged and no new `Activity` row SHALL exist. For an invalid payload, the preview SHALL render from Derived_Defaults.

**Validates: Requirements 3.3, 3.4, 3.5**

### Property 5: Saving tagline text follows one rule set

For any Website state and any submitted tagline text s (after whitespace normalisation): if s equals the Default_Tagline, saving SHALL set `tagline_source` to `"default"` and clear `stored_tagline`, whatever the previous source was. Otherwise, if s equals the current `stored_tagline`, saving SHALL leave `tagline_source` and `stored_tagline` unchanged. Otherwise saving SHALL store s as `stored_tagline` and set `tagline_source` to `"custom"`. For any prior state, "Reset tagline" SHALL set `tagline_source` to `"default"` and clear `stored_tagline`.

**Validates: Requirements 3.7, 3.8, 3.9, 3.10**

### Property 6: Unauthorized or unowned submissions change nothing

For any BannerSwap form payload submitted without an authenticated session, the Editor SHALL redirect to the login page and leave every Website row unchanged. For any authenticated submission, the Editor SHALL modify only `current_user`'s own Website and leave every other Website row unchanged, whatever the payload contains.

**Validates: Requirements 1.6, 1.7**

### Property 7: The want-tagline condition exactly controls the request shape

For all combinations of `bannerswap_auto_tagline` and `tagline_source`, the Classifier request SHALL ask for a `tagline` field if and only if `bannerswap_auto_tagline` is true and `tagline_source` is not `"custom"`, in both `publish` and `reclassify`. In every other combination the built prompt and message SHALL be identical to the request built without a tagline.

**Validates: Requirements 4.2, 4.3**

### Property 8: Tagline normalisation accepts only short plain text

For any string returned by the model as `tagline`, the Classifier SHALL accept it if and only if, after whitespace normalisation, it is 1 to 60 characters long and contains no control characters. Acceptance SHALL return the normalised text and rejection SHALL return no tagline.

**Validates: Requirements 4.4**

### Property 9: Tagline validity is independent of tags and summary validity

For any model response, `validate_response`'s `ok` result SHALL depend only on the validity of `tags` and `summary`, never on whether `tagline` is present or valid. When `tagline` is missing or invalid, or the Classifier fails, `apply_tagline` SHALL leave `stored_tagline` and `tagline_source` unchanged.

**Validates: Requirements 4.5, 4.11**

### Property 10: Applying a tagline stores only the override and respects the custom lock

For any Website and any valid normalised tagline, `apply_tagline` SHALL set `stored_tagline` to it and `tagline_source` to `"ai"` if the current source is not `"custom"`, and SHALL change neither if the current source is `"custom"`. In both cases `banner_config` SHALL be unchanged (including when it is `None`), and `effective_config` SHALL still derive its title, colours, font and background from the Homestead's saved customisation. This holds identically from `publish` and `reclassify`.

**Validates: Requirements 4.6, 4.7, 4.10, 4.14**

### Property 11: BannerSwap operations never call Bedrock

For any sequence of banner save, banner preview, banner selection and public-page render operations, the number of calls recorded by the injected Bedrock client SHALL be unchanged.

**Validates: Requirements 4.12, 5.9**

### Property 12: The 20% draw picks the House_Banner below its threshold

For any host and any candidate list, when the injected Random_Source's draw is strictly less than 0.20, `select_banner` SHALL return the House_Banner. When the draw is 0.20 or greater, `select_banner` SHALL proceed to rank candidates.

**Validates: Requirements 5.2**

### Property 13: Selection is a weighted pick over all positive-score candidates

For any set of eligible candidates, any draw at or above 0.20 and any deterministic Random_Source, `select_banner` SHALL return the candidate that the Random_Source's weighted choice selects from the set of ALL eligible candidates with a score above zero, using their scores as weights, and SHALL never return a candidate with a score of zero. Candidates below the top rank SHALL remain selectable.

**Validates: Requirements 5.4, 5.5**

### Property 14: No positive-score candidate forces the House_Banner

For any candidate list in which every eligible candidate scores zero (including an empty eligible set) and any draw at or above 0.20, `select_banner` SHALL return the House_Banner.

**Validates: Requirements 5.7**

### Property 15: Selection always honours the eligibility invariant

For all hosts and candidate lists, `select_banner` SHALL return either the House_Banner or a Participant that is published, has `bannerswap_enabled` true and differs from the host. No host, unpublished Website or non-participating Website SHALL ever be returned as the Advertised_Site.

**Validates: Requirements 1.4, 1.5, 5.1, 5.3, 5.6, 5.12**

### Property 16: Banner markup renders validated content as escaped text

For any valid Banner_Config, tagline and site number, rendering `bannerswap_banner` SHALL produce markup containing the title and tagline as escaped text (never raw HTML), the Neighbourhood name and site number, the selected cta text (and no cta element when cta is `"none"`), and a link to the canonical URL whose accessible name includes the title and site number. Rendering `house_banner` SHALL produce markup with fixed Cyberstead text, a "CLICK HERE!" call to action, and a link named "Cyberstead" that targets the portal landing page.

**Validates: Requirements 6.4, 6.5, 6.6, 6.8, 6.9, 6.10, 6.11**

### Property 17: Banner display never changes visitor counts

For any public-page render that selects a banner (House_Banner or Advertised_Site, over any candidate set and any Random_Source draw), every Website's `visitor_count` SHALL be unchanged by banner selection and rendering, and no `Activity` row SHALL be created because of it.

**Validates: Requirements 7.1, 7.5**

### Reflection on Redundant Properties

- Criteria 2.2 to 2.7 merge into Property 1, one accept/reject pair instead of six validators.
- Criteria 1.4, 1.5, 5.1, 5.3, 5.6 and 5.12 merge into Property 15, the single "who can be the Advertised_Site" invariant.
- Criteria 4.2 and 4.3 merge into Property 7. The condition has two inputs (the boolean and the custom source), and one property states both directions.
- Criteria 4.6, 4.7, 4.10 and 4.14 merge into Property 10. `apply_tagline` backs both call sites, so wiring is covered by two short example tests.
- Criterion 4.11 folds into Property 9, since a classify failure just means no valid tagline reaches `apply_tagline`.
- Criteria 4.12 and 5.9 merge into Property 11.
- Criteria 7.1 and 7.5 merge into Property 17.
- Criteria 3.7 to 3.10 merge into Property 5, which states the one rule set once.
- Criteria 2.8, 2.9, 2.11 and 2.12 merge into Property 3.
- Criterion 5.8 (no extra weight for Neighbours or Webring members) is a structural guarantee, because `select_banner` never queries friendships. One example test covers it.
- Criteria classified as example, integration or smoke in the prework (schema defaults, static UI copy, CSRF middleware, prompt wording, placement and scaling CSS, absence-of-tracking review, seed shape) become unit, integration or snapshot tests.

## Error Handling

- **Invalid Banner_Config on save**: `validate_config` returns field-level errors. `editor.save_bannerswap` re-renders the editor with them and HTTP 400, as `_save_from_form` does for drafts. Nothing is written, including the tagline and participation (Property 1).
- **Invalid tagline on save** (over 60 characters or control characters): same path, field error and 400.
- **Empty tagline on save**: valid. The Property 5 rules apply and an empty Stored_Tagline renders as the Default_Tagline (see Routes; open question for review).
- **Invalid Banner_Config on preview**: falls back to `derive_defaults`, so the preview still renders and the save path is unaffected (Property 4).
- **Stale or corrupted stored `banner_config`** (for example a value removed from the catalogue): `effective_config` treats it as absent and uses Derived_Defaults, so the public page never returns a 500 and never renders unvalidated data. The Stored_Tagline is still applied (Property 3). Derived-default colours are applied as-is even if they are not swatches.
- **Bedrock failure or disabled AI with a tagline wanted**: `classify` already never raises, and the `tagline` field is simply absent. `apply_tagline` is then a no-op, `banner_config` is never touched, and tags, summary and `classification_pending` behave as today (Property 9).
- **Tagline present but invalid** (too long, control characters, empty after stripping): same as missing, with no error shown to the Webmaster.
- **No eligible candidate, or all score zero**: `select_banner` returns the House_Banner, the documented fallback (Property 14). A Participant always has a banner to render.
- **Concurrent saves**: the route commits the clean values in one transaction through `db.session`. `banner_config` is a single JSON column, so no partial config is possible.
- **Development database missing the new columns**: reset with `scripts/reset_demo.py`, an accepted limitation (Requirements Assumption 9).
- **CSRF failure**: handled by the global `Flask-WTF` `CSRFProtect` (Req 1.8).

## Testing Strategy

**Property-based tests** (`tests/test_bannerswap_properties.py`, new, Hypothesis, consistent with `tests/test_webrings_properties.py`): implement Properties 1 to 17, one test per property, each running at least 100 examples and tagged with a comment such as `# Feature: banner-swap, Property 1: Banner_Config validation accepts valid input and never persists on rejection`.

- Properties 12 to 14 inject a stub `RandomSource` (as `webrings.random_member` does with `rng`) so the 0.20 threshold (draws just below and at 0.20) and the weighted choice are pinned exactly.
- Property 7 enumerates both inputs (auto-tagline boolean and each of the three `tagline_source` values) through `publish` and `reclassify` with the stub Bedrock client.
- Properties 4, 6, 11 and 17 run against the `client` and `app` fixtures from `tests/conftest.py` with generated form payloads, and use `StubBedrock` call counts for Property 11.
- Properties 5 and 10 run against `bannerswap.save_tagline`, `reset_tagline` and `apply_tagline` directly, with generated Website state.
- Property 16 renders the macros with generated valid configs and checks escaping and cta presence or omission.

**Unit and integration tests** (`tests/test_bannerswap.py`, `tests/test_bannerswap_selection.py`, plus extensions to `tests/test_classification.py`, `tests/test_editor.py`, `tests/test_websites.py`, `tests/test_seed.py`):

- Participation defaults to false. Opt-in and opt-out change only `current_user.website`, and an opted-out site shows no banner on the next view (Req 1.2, 1.3, 1.6, 8.5).
- CSRF rejection on the BannerSwap form (Req 1.8). The text "No advertisers. Just neighbours." appears in the editor section (Req 1.9).
- Banner_Config validation examples: a colour outside the Banner_Swatches, a free hex value and an unsupported `cta` are rejected (Req 2.4, 2.7, 8.5).
- `derive_defaults` pulls title, colours, font and background from a Website with known customisation. A stored tagline with no `banner_config` renders the Stored_Tagline over derived values (Req 2.8, 2.12).
- Tagline rule examples: default phrase from `custom` resets to `default`, different text sets `custom`, unchanged AI text keeps `ai`, Reset tagline restores the default, and an empty tagline renders the Default_Tagline (Req 3.7 to 3.10).
- Classifier prompt contains the tagline style instruction and keeps it inside the untrusted-data framing (Req 4.8, 4.9), checked by string inspection as the existing escaping tests do. The classify request is unchanged when no tagline is wanted (Req 4.3).
- `apply_tagline` via `publish` and `reclassify` with a mocked Bedrock client stores a tagline without creating a `banner_config` (Req 4.10, 4.14, 8.5).
- One example pairs a lower-scoring Neighbour with a higher-scoring stranger and confirms the Neighbour gets no bonus (Req 5.8).
- House_Banner links to the portal landing page and needs no config or row (Req 6.5, 7.4, 8.8). An Advertised_Site banner links to its canonical URL (Req 6.4). Fallback to the House_Banner when no eligible candidate scores above zero or none exists (Req 8.7).
- Placement: the banner sits in the footer area after the webring panel for a participant, and a non-participant's page has no banner markup (Req 6.2, 6.3, 8.8).
- The owner's unpublished draft shows no banner, and `editor.preview` never calls `select_banner` (Req 6.15).
- 468x60 scaling and `prefers-reduced-motion` handling use snapshot-style assertions on the rendered HTML and CSS, as in `tests/test_background_css.py` (Req 6.7, 6.13).
- Visitor counts, Activity rows and stored banner counts are unchanged by display or preview of any banner, including the House_Banner (Req 7.1, 7.5, 8.9).
- Seed data: a mix of participants and non-participants, a cross-Neighbourhood shared tag, one customised and one derived banner, predefined taglines, no Bedrock call, and existing counts and tests still valid (Req 8.1 to 8.4, 8.10, 8.11).
- Existing suites (`test_recommendations.py`, `test_webrings_properties.py`, `test_websites.py`, `test_editor.py`, `test_classification.py`) keep passing, confirming `score_candidates`, Neighbourhood Watch and prior routes are unaffected (Req 5.13, 7.8).

**Test configuration**: all new tests use the isolated SQLite database from `tests/conftest.py` and `StubBedrock`. No test needs AWS credentials, network access or paid inference.
