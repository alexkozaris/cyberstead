---
inclusion: always
---

# Retro Design Guidelines

Authoritative visual design reference for Cyberstead, including for the Webmaster custom agent. Principle: **1998 presentation. 2026 intelligence.**

## Philosophy

- Recreate the personal internet of roughly 1996-2001, enhanced with AI-powered discovery and social connection.
- Personal websites express individual personality. They are not standardized profiles on a centralized platform.
- Visual inconsistency, heavy decoration, questionable colour combinations and enthusiastic amateur design are intentional. Do not "fix" them with contemporary web design conventions.
- The app must stay functional, secure and technically competent. Only its appearance is exempt from good taste.
- When unsure, favour historically recognizable conventions over modern best practice, provided functionality, accessibility and security are preserved.
- Draw on: late-1990s homepages, Yahoo-style directories, FrontPage sites, bulletin boards, webrings and banner exchanges, shareware sites, hyper-specific enthusiast sites.
- Create original branding and assets. Never reproduce corporate logos, trademarks or service marks, or imply affiliation with historical ISPs.

## Two Visual Environments

### Application Portal

Resembles a professionally maintained 1998 internet directory: restrained, readable, easy to navigate, but clearly historical.

- Use: compact navigation menus, blue underlined links, rectangular panels, thin borders and rules, beveled buttons, small icons, dense but organized layouts, labelled categories and neighbourhoods, prominent Cyberstead branding, small promo banners and announcements, visitor and membership statistics.
- Avoid: dashboard layouts, oversized headings, excess whitespace, social-media content cards, a modern app with a retro colour scheme.
- Portal styles must never override user-selected homepage customization.

### Personal Homepages

Unrestrained: distinctive, eccentric, attractive, ugly or aggressively decorated, at the user's choice.

- Each homepage feels like an independent website, not a profile page inside an app.
- Impose no shared visual identity beyond essential Cyberstead functionality (webring panel, counters, editor controls).

## Customization Options

All options are predefined choices. Users never write HTML or CSS.

### Typography

- User-selectable fonts: Comic Sans MS, Times New Roman, Arial, Courier New, Verdana, Impact, Georgia, Trebuchet MS. Always provide system font fallbacks.
- Encouraged effects: oversized, bold, italic, centred or underlined headings, text shadows, contrasting heading colours, ALL CAPS, decorative punctuation around headings.
- No contemporary web fonts or modern type systems on personal homepages.

### Colours

- Users independently choose: background, text, heading, link and visited-link colours.
- Provide historical palettes: green on black, yellow on dark blue, cyan on purple, red on yellow, white on black starfield, blue links on light grey, bright pink and purple, black on white.
- Questionable combinations are allowed. Defaults must stay readable.
- The portal and editor controls must stay usable regardless of homepage colours.

### Backgrounds

- Predefined patterns: starfields, repeating flames, checkerboards, brick, marble, brushed metal, clouds, circuit boards, neon geometry, rainbow gradients, paw prints, solid colours.
- Use small, seamlessly repeating tiles, not large photos.
- Use local assets or CSS-generated patterns only. No external image hosts.
- Backgrounds are stationary by default.

### Page Layout

- Amateur-site conventions: centred content, large welcome heading, narrow or fixed-width regions, decorative borders and rules, small image banners, table-like organization, simple nav links, optional decorative sidebars, visible visitor counter and webmaster info.
- May look like table-based HTML 4, but implement with modern semantic HTML and CSS (flex/grid internally). Do not use layout tables.
- Must work on current browsers and small screens.

## Decorative Components

Build as reusable Jinja2 template components that users toggle in the homepage editor. They are decorative and must never be required to understand essential content or functionality.

- **Under-construction banners**: yellow/black stripes, animated workers, warning signs, cones, flashing notices, "permanently under construction" text. They do not mean the site is unavailable.
- **Visitor counter**: shows the real visitor count. Digital or mechanical style, one cell per digit, leading zeroes, high contrast, dark background, beveled or inset border, optional text. Example: `YOU ARE VISITOR NUMBER` / `000042`.
- **Marquee**: scrolling user-defined text. Use CSS animation, never the deprecated `<marquee>` element.
- **Horizontal dividers**: rainbow bars, metallic, repeating stars, flame strips, construction stripes, beveled rules.
- **Animated decorations**: rotating globes, spinning CDs, animated envelopes, dancing characters, fire, flying saucers, rotating computer icons, sparkling stars, animated arrows, spinning question marks. Use lightweight CSS animation in place of GIFs. Respect `prefers-reduced-motion` and avoid rapid flashing.
- **88x31 web badges**: small pixel-art style, limited palette, beveled borders, original artwork. Suggested text: "Built with Kiro", "Best Viewed at 800x600", "Made for the World Wide Web", "Best Viewed in a Web Browser", "AI Ready", "Y2K Compliant", "Optimized for 56K", "Valid HTML 4.0", "Permanently Under Construction", "Artificially Intelligent, Aesthetically Not". Never use third-party logos or service marks.

## Webring Navigation

- Looks like a recognizable historical webring widget, not a social feature.
- Contains: webring heading, Previous, Next and Random links, current member count. May include a globe, chain or circular arrows.
- Implemented as plain hyperlinks.
- Stays identifiable and functional under any homepage theme.

## Homepage Editor

- Straightforward and functional, styled like a simple webmaster control panel.
- Provides: title field, Markdown content editor, background, font, colour and decoration selection, preview, save and publish controls.
- Store all visual customization as validated configuration data.
- Do not allow arbitrary user scripts, stylesheets or unsafe HTML.

### Make It Worse

A prominent button labelled "Make It Worse".

- Randomly selects from the visual options: backgrounds, fonts, text, heading and link colours, banners, dividers, animations, badges. Results should often be excessive and tasteless.
- Changes visual settings only. User-authored content is never modified.
- Updates the preview. The user can adjust or discard the result.
- Nothing becomes public until the user explicitly publishes.
- Keep the implementation simple.

## Branding and Terminology

Branding looks like a late-1990s ISP: beveled lettering, metallic or gradient text, pixel art, globes and network imagery, starfields, bright accents, simple geometric illustrations.

Use this terminology consistently in UI copy, without making functionality unclear:

| Concept | Cyberstead term |
| --- | --- |
| Personal website | Homestead |
| Website owner | Webmaster |
| Content category | Neighbourhood |
| Connected websites | Neighbours |
| Website discovery | Explore the Neighbourhood |
| Activity feed | What's New |
| AI recommendations | Neighbourhood Watch |
| Connected website groups | Webrings |
| Homepage creation | Claim Your Homestead |

Use British spelling in UI copy ("Neighbourhood", "colour").

### AI Presentation

- Integrate AI into the historical aesthetic. Do not build a separate modern AI interface.
- No chatbots, conversational assistants or prominent generative-AI branding.
- AI works mostly behind the scenes. Neighbourhood Watch may show recommended sites with a short shared-interest explanation.
- It should feel like an unusually intelligent internet directory, not an AI product.

## Demonstration Websites

Seed fictional homepages covering varied 1990s personas: classic car fans, amateur astronomers, hardware collectors, heavy metal fans, aquarium hobbyists, UFO enthusiasts, amateur musicians, retro gaming collectors, cat owners, absurdly specific hobbyists.

- Each has a distinct title, writing style, colour scheme, background and decoration set.
- Vary quality: some attractive and organized, some deliberately excessive. Not all equally obnoxious.
- Include overlapping interests across neighbourhoods to showcase AI discovery.

## Prohibited on Personal Homepages

Glassmorphism, neumorphism, Material Design, modern social profile layouts, minimalist cards, large rounded containers, pill buttons, excess whitespace, monochromatic design systems, photographic hero sections, infinite scrolling, floating engagement controls, SaaS dashboard looks, chatbot-style interfaces.

Modern implementation techniques are fine. Modern visual conventions are not.

## Accessibility, Security and Usability

Historical appearance must not mean historical limitations. Never add broken functionality, browser incompatibility or vulnerabilities for authenticity.

- Use valid, semantic HTML. Make controls keyboard accessible.
- Give functional images meaningful alt text. Decorative graphics get empty alt text and are independent of essential functions.
- Respect `prefers-reduced-motion`. No rapid flashing.
- Keep editor controls and portal navigation readable under any homepage styling.
- Sanitize user-generated content and validate visual settings server-side. No user-generated JavaScript.

## Webmaster Agent

The Webmaster agent is responsible for: homepage templates, retro decorative components, original retro assets, the customization interface, live preview and randomization, consistency with the 1996-2001 era, independence between homepages, and preventing unintended modernization.

## Implementation Priorities

Build in this order:

1. Portal layout and Cyberstead branding.
2. Reusable homepage template.
3. Background, font and colour customization.
4. Under-construction banner.
5. Visitor counter.
6. Web badges.
7. Webring navigation.
8. Make It Worse.
9. Homepage preview.

Add further decorations and animations only after core functionality is complete. The aesthetic must not consume disproportionate development time.

## Final Principle

Cyberstead should feel like a 1998 internet service that somehow acquired artificial intelligence without ever hiring a modern web designer. It must be functional, secure and technically competent. Its appearance is under no such obligation.
