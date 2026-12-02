---
inclusion: always
---

# Project Structure

Cyberstead is a monolithic Flask app with server-side Jinja2 rendering, SQLite persistence and vanilla JavaScript. It is a time-constrained hackathon prototype: favor a complete, working demo over production-grade scalability, and keep designs simple.

## Layout

```
run.py                  # local entry point
config.py               # centralized configuration
.env.example            # documents required environment variables
app/
  __init__.py           # application factory, blueprint registration
  extensions.py         # extension instances (db, login, etc.)
  models.py             # SQLAlchemy models
  routes/               # blueprints: auth, portal, editor, websites, connections
  services/             # classification.py, recommendations.py, webrings.py
  templates/            # per-domain directories; separate public-homepage base
  static/               # css/, js/, images/ (backgrounds, badges, decorations)
tests/                  # Pytest suite
scripts/                # seed/reset and other dev utilities
.kiro/                  # steering/, specs/, agents/, hooks/
```

Follow standard Flask and Python conventions. Keep application logic, persistence, presentation and configuration separate without adding unnecessary abstraction layers.

## Application Initialization

- Use the Flask application factory pattern.
- Create extensions in `extensions.py` and bind them inside the factory.
- Register all blueprints in the factory.
- Keep configuration in `config.py`; `run.py` is the local entry point.
- Avoid circular imports and global state.

## Routes and Blueprints

Group routes into blueprints by domain:

- `auth`: registration, login, logout.
- `portal`: landing page, activity feed, neighbourhood browsing, website discovery.
- `editor`: homepage editing, customization, preview, publication.
- `websites`: public homepage rendering, visitor counters.
- `connections`: friend requests, accepted connections, webring navigation.

Rules:

- Use readable URLs and consistent endpoint names.
- Handlers validate input, check authentication and authorization, call services, and return responses. Keep business logic out of handlers.
- Prefer plain GET/POST. Add JSON endpoints only when client-side features need them.

## Database and Models

- Define all SQLAlchemy models in `models.py`. Expect few models: users, websites, connections, activity records.
- Declare relationships and constraints explicitly. Enforce uniqueness and referential integrity in the database where practical.
- Store homepage customization settings in a JSON column.
- Store timestamps in UTC.
- Keep the SQLite file in the Flask instance directory and never commit it.
- Do not add repository or data-access layers without a clear requirement.

## Services

Put reusable business logic in `app/services/`:

- `classification.py`: Amazon Bedrock integration, tag extraction, update summarization.
- `recommendations.py`: website similarity scoring and recommendations.
- `webrings.py`: friendship graph traversal, ring membership, circular navigation.

Rules:

- Give each service a single clear responsibility and keep it independently testable.
- Isolate external integrations from route handlers.
- Validate AI-generated output before persisting it or using it in logic.
- Use deterministic algorithms for recommendations and webrings wherever possible.

## Templates

- Use Jinja2 with template inheritance for portal layouts.
- Keep a separate base layout for public personal homepages.
- Organize templates in directories by domain.
- Build common UI elements and retro decorations as reusable components or macros. Do not duplicate markup.
- Keep presentation logic in templates and business logic in Python.
- Never render unsanitized user-generated HTML.
- Public homepages must stay visually independent of the portal. Portal navigation, styles and UI must not leak onto them.

## Static Assets

Keep all static assets under `app/static/`.

- **CSS**: separate stylesheets for the portal, the editor, and retro homepages/decorative components. Portal styles must not override user-selected homepage customization.
- **JavaScript**: vanilla JS only, organized by responsibility (editor live preview, customization controls, randomized styling, other light interactivity). Do not add a frontend framework or build pipeline.
- **Images**: separate directories for backgrounds, badges and decorative images. Bundle assets locally; do not depend on third-party hosts.

## Configuration and Secrets

- Use environment variables for environment-specific settings and secrets, and document them in `.env.example`.
- Never commit credentials, secret keys or local env files.
- Authenticate to Amazon Bedrock with the standard AWS credential provider chain.
- Keep model identifiers and AWS region in configuration, not in application logic.

## Testing

- Put tests in the root `tests/` directory and use Pytest.
- Prioritize: authentication and authorization, website publication, friendships, webring membership and navigation, recommendation logic, validation of AI responses.
- Use an isolated database. Tests must not call live Amazon Bedrock; mock or stub it.
- Property-based tests are acceptable for deterministic algorithms.

## Development Scripts

- Put dev and demo utilities in `scripts/`.
- Provide a seed script that creates fictional users, homepages, connections and activity.
- The demo reset must be explicitly invoked and limited to the local demo database.
- Scripts reuse app models and services instead of duplicating logic.

## Kiro Configuration

Keep workspace configuration under `.kiro/`:

- `steering/`: persistent project guidance.
- `specs/`: requirements, designs, implementation tasks.
- `agents/`: custom agent definitions.
- `hooks/`: automated or manual development workflows.

The Webmaster custom agent owns templates, stylesheets, retro visual assets and editor presentation. Hooks may support automated testing and demo environment preparation, but the application must not depend on them at runtime.

## Naming Conventions

- `snake_case`: Python modules, functions, variables, database fields.
- `PascalCase`: Python classes and SQLAlchemy models.
- `UPPER_SNAKE_CASE`: constants and configuration variables.
- `kebab-case`: CSS classes, static asset filenames, multiword URL segments.
- Use descriptive names. Avoid unnecessary abbreviations and ambiguous names.

## Engineering Principles

- Prefer simplicity, readability and maintainability. Keep related code together and do not duplicate business logic.
- Add dependencies only when they provide clear value.
- Do not introduce microservices, message queues, background workers or separate frontend apps unless explicitly required.
- Do not implement functionality outside the agreed scope without explicit approval.
