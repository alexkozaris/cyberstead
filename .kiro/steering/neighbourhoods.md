---
inclusion: always
---

# Neighbourhood List

Neighbourhoods are the fixed content categories in Cyberstead. Each has a name, typical tags and a tagline (shown in portal UI copy).

## Rules

- Use these names exactly as written (PascalCase, no spaces, British spelling in surrounding UI copy).
- This list is the closed set of valid categories. The Webmaster chooses one when claiming a Homestead, and the choice must be validated server-side against this list. AI does not assign or change Neighbourhoods.
- Each homestead has exactly one neighbourhood, chosen at claim time. It is permanent, so the Homestead's URL never changes. `ObscurityDept` is the catch-all for content that fits none of the others. It is a normal choice, not an automatic fallback.
- Define the list once in code (a constant such as `NEIGHBOURHOODS` in `app/`) and reuse it for validation, the claim form, seed data, templates and tests. Do not duplicate it.
- Taglines are display copy only. Do not use them in logic.
- Typical tags are guidance for tag extraction and seed data, not an exhaustive allowlist. Normalized free-form tags are still allowed.
- Seed demo homepages should cover every neighbourhood, with some overlapping interests across them to showcase recommendations.

## Neighbourhoods

Format: `Name | typical tags | tagline`

| Name | Typical tags | Tagline |
| --- | --- | --- |
| QuarterMile | cars, motorcycles, motorsports | Everything is better with more horsepower. |
| SiliconSwamp | computers, programming, technology | Have you tried compiling it from source? |
| DustyAttic | collectibles, antiques, memorabilia, obscure items | It's not obsolete. It's vintage. |
| MoshPit | music, bands, concerts | Your neighbours have filed a noise complaint. |
| PwnagePlaza | gaming, RPG, FPS, hardware | Why am I awake at 3am? |
| HungryHollow | food, restaurants, recipes | Never browse on an empty stomach. |
| CouchDistrict | TV, movies, entertainment, celebrities | Gloriously lost since 1998. |
| ScenicRoute | travel, tourism | For passionate explorers. |
| ObscurityDept | anything | Somewhere, somebody collects that. |
