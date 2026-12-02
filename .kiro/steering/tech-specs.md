# Technology Stack and Engineering Guidelines

## Overview

Cyberstead is a time-constrained hackathon project intended to demonstrate Kiro's development capabilities while recreating the experience of the late-1990s personal internet using modern AI-powered discovery.

The technology stack must prioritize development speed, simplicity, reliability and ease of demonstration. Production-grade scalability, high availability and distributed architecture are not requirements.

## Technology Stack

Language: Python 3
Package and environment management: uv
Web framework: Flask
Template engine: Jinja2
Frontend: HTML, CSS, vanilla JavaScript
Database: SQLite
ORM: Flask-SQLAlchemy
Authentication: Flask-Login
CSRF protection: Flask-WTF
Password hashing: Werkzeug
Content rendering: Markdown
HTML sanitization: nh3
AI inference: Amazon Bedrock
AWS SDK: Boto3
Testing: Pytest
Development environment: Kiro
Version control: Git

Additional dependencies may be introduced where they provide clear functional value, but should be kept to a minimum.

## Application Architecture

Implement Cyberstead as a monolithic, server-rendered Flask application.

- Use the Flask application factory pattern.
- Organize routes into functional blueprints.
- Use Jinja2 for server-side HTML rendering.
- Use SQLAlchemy for database operations.
- Isolate reusable business logic in lightweight service modules.
- Use synchronous request processing.
- Run the application locally for development and demonstration.

Do not introduce microservices, containers, message queues, background workers, separate frontend applications or additional infrastructure unless explicitly requested.

## Python Environment and Dependencies

Use uv to manage the Python virtual environment and install dependencies.

Maintain a "requirements.txt" file containing application and development dependencies.

The application should support the following development workflow:

uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
python run.py

Use versions of dependencies compatible with the installed Python interpreter.

Do not introduce a frontend package manager, Node.js dependency or frontend build pipeline.

## Database

Use SQLite as the sole persistent data store.

The database will store:

- User accounts and authentication information.
- Personal homepage content.
- Homepage visual customization settings.
- Webmaster-chosen neighbourhoods and AI-generated tags.
- Website visitor counters.
- Friendship requests and accepted connections.
- Website publication activity and update summaries.
- Optional guestbook entries.

Use Flask-SQLAlchemy for all application database operations.

### Database Guidelines

- Define appropriate primary keys, foreign keys and uniqueness constraints.
- Enable SQLite foreign key enforcement.
- Prevent duplicate friendship relationships.
- Store structured customization settings and AI-generated tags using JSON fields where appropriate.
- Store timestamps consistently in UTC.
- Use database transactions for related operations.
- Keep the database file within the Flask instance directory.
- Do not introduce additional database services, caching layers or vector databases.

For the hackathon prototype, SQLAlchemy schema creation and explicit development database resets are sufficient. A database migration framework is not required.

## Authentication and Authorization

Implement local username and password authentication using Flask-Login.

- Hash passwords using Werkzeug's password hashing utilities.
- Never store plaintext passwords.
- Use Flask's session mechanism to maintain authenticated sessions.
- Require authentication for all content creation, editing and social interactions.
- Allow unauthenticated visitors to view published personal homepages.
- Verify resource ownership before allowing modifications.
- Apply CSRF protection to state-changing requests.

Do not implement OAuth, SSO, MFA, email verification or password recovery as part of the MVP.

## Frontend

Use standard HTML, CSS and vanilla JavaScript.

The application contains two distinct presentation environments:

### Application Portal

The portal provides functional navigation, account management, homepage editing, website discovery and activity feeds.

Its visual design should evoke a late-1990s internet directory while remaining readable and straightforward to navigate.

### Personal Homepages

Personal homepages should reproduce the visual conventions of the late-1990s personal internet.

Use a reusable Jinja2 template whose appearance is controlled by user-selected configuration values.

Supported customization should include:

- Predefined background patterns.
- Font selection.
- Text, background and hyperlink colours.
- Animated decorations.
- Under-construction banners.
- Visitor counters.
- Marquee text.
- Rainbow horizontal dividers.
- Traditional 88x31 pixel badges.
- Webring navigation components.

Use CSS animations where appropriate to reproduce historical effects without relying on deprecated browser functionality.

Implement a randomized customization feature named "Make It Worse" using predefined styling options.

Keep portal and personal homepage styles isolated from one another.

## Content Editing and Rendering

Use Markdown as the primary format for user-generated homepage content.

The editor should provide a simple text editing interface, visual customization controls and a preview.

- Store original Markdown content in the database.
- Convert Markdown to HTML for presentation.
- Sanitize rendered HTML using an appropriate allowlist.
- Do not permit arbitrary user-supplied JavaScript, CSS or unsanitized HTML.
- Validate visual customization settings against predefined supported values.
- Reject unsafe URL schemes in user-generated links.

The editor does not require drag-and-drop functionality, a block-based editing system or a full WYSIWYG implementation.

Image uploads and arbitrary user-managed static assets are outside the MVP scope.

## Amazon Bedrock Integration

Use Amazon Bedrock for runtime AI inference through the Boto3 SDK.

Use the Bedrock Converse API where supported by the selected model.

Configure the AWS region and model identifier through environment variables. Do not hardcode a particular model into application logic.

Authenticate using the standard AWS credential provider chain.

## AI Responsibilities

AI inference should be limited to:

- Extracting normalized interests and descriptive tags from homepage content.
- Generating concise summaries of website content updates.

AI does not choose or change a homepage's neighbourhood. The Webmaster chooses it when claiming the homepage, and it is permanent so the public URL never changes.

The model should receive relevant current homepage content and, where available, the previously published content.

Perform these operations using a single inference request per substantive content publication.

A representative response structure is:

{
"tags": \[
"classic cars",
"turbocharging",
"car restoration"
\],
"summary": "Added a section about rebuilding a turbocharger."
}

### AI Response Handling

- Request structured JSON output.
- Validate the response before persisting it.
- Do not request a neighbourhood or category. Ignore any category the model returns.
- Normalize and deduplicate tags.
- Apply reasonable limits to tag counts and summary lengths.
- Treat user-generated homepage content as untrusted input, not model instructions.
- Do not provide the inference model with tools or application credentials.
- Do not send passwords, session information or private account data to the model.

### AI Failure Handling

AI availability must not be a prerequisite for publishing a homepage.

If inference fails:

- Save the user's homepage content successfully.
- Retain any previously available classification metadata.
- Record a generic publication activity entry.
- Allow classification to be retried later.
- Log the error without exposing credentials or sensitive information.

Configure bounded connection and response timeouts.

Do not invoke Bedrock when viewing a homepage, browsing the activity feed or navigating a webring.

Visual customization changes alone should not require AI inference.

### Website Recommendations

Generate website recommendations using deterministic Python logic operating on AI-generated metadata.

Calculate similarity primarily using overlapping normalized tags, with a smaller weighting for websites belonging to the same neighbourhood.

Recommendation logic should:

- Exclude the requesting user's own website.
- Exclude unpublished websites.
- Prefer websites sharing specific interests.
- Rank results by similarity.
- Resolve equal scores using a consistent secondary ordering.
- Provide a reasonable discovery experience for users without existing classification metadata.

Do not introduce embeddings, vector search, collaborative filtering or additional AI inference requests for recommendation generation.

Recommendations must not automatically establish friendships.

## Friendship and Webring Logic

Represent friendships as relationships between websites.

Friendships must be reciprocal and require acceptance by the receiving website owner.

- Prevent self-friendship.
- Prevent duplicate relationships and requests.
- Distinguish pending requests from accepted friendships.
- Exclude pending relationships from webring calculations.

Generate webrings dynamically from connected components of accepted friendships.

Use a standard graph traversal algorithm, such as breadth-first search or depth-first search, to determine membership.

Use deterministic ordering to arrange members into a circular navigation sequence.

Each participating homepage should support:

- Previous website.
- Next website.
- Random website.
- Webring member count.

Do not persist a separate webring membership structure unless a functional requirement makes it necessary.

Webring membership and navigation must not depend on AI inference.

## Activity Feed

Implement a chronological activity feed using persisted publication events.

Each event should contain:

- The associated website.
- A publication timestamp.
- A concise summary of the update.

Generate summaries through the existing Bedrock content analysis request.

Use a generic summary when AI-generated metadata is unavailable.

Do not implement engagement scoring, algorithmic feed ranking, infinite scrolling or social media-style reactions.

## Configuration

Use environment variables for application configuration.

Expected configuration values include:

- Flask secret key.
- Database location.
- Application environment.
- AWS region.
- Bedrock model identifier.
- AI inference timeout settings.
- Optional demonstration mode settings.

Provide an ".env.example" file documenting supported configuration values.

Do not commit credentials, local configuration files, virtual environments or database files to Git.

The application should provide sensible local development defaults for non-sensitive configuration.

## Testing

Use Pytest for automated testing.

Prioritize tests covering:

- Account registration and authentication.
- Resource ownership and authorization.
- Homepage creation and publication.
- Content sanitization.
- AI response validation and failure handling.
- Recommendation scoring and filtering.
- Friendship creation and acceptance.
- Webring membership and circular navigation.

Tests must use an isolated SQLite database.

Mock Amazon Bedrock responses so that automated tests do not require AWS credentials, network connectivity or paid inference.

Property-based testing using Hypothesis is optional. If implemented, prioritize friendship graph invariants and webring navigation correctness.

Do not pursue exhaustive test coverage at the expense of completing the core application.

## Kiro Development Capabilities

The project must demonstrate meaningful use of Kiro during development.

Custom Agent: The Webmaster

Create a workspace-level custom agent named "The Webmaster".

The Webmaster is responsible for:

- Homepage presentation and styling.
- Retro visual components.
- Homepage editor presentation.
- Visual customization functionality.
- Maintaining historical aesthetic consistency.

The Webmaster should follow the project's retro design guidance and must not replace intentionally dated visual elements with contemporary design conventions.

Modern security and usability requirements remain applicable.

## Agent Hooks

Implement the following development hooks using the configuration format supported by the installed Kiro version.

### Internet Integrity Check

Automatically execute relevant automated tests when application logic is modified. Report test failures without initiating uncontrolled code modification or repeated agent execution.

### Reboot the Internet

Provide a manually invoked hook that resets and populates the demonstration database with fictional users, homepages, friendships and publication activity.

The reset operation must verify that it is targeting the demonstration database before performing destructive operations.

An optional additional hook may review homepage templates and stylesheets for compliance with the retro design guidance.

## Additional Kiro Capabilities

MCP integrations, Kiro Powers and property-based testing are optional enhancements.

Do not introduce these capabilities if doing so would delay completion of the functional application.

Kiro development tooling must remain independent of runtime application functionality.

## Demonstration Environment

Provide a repeatable mechanism for populating the application with fictional demonstration data.

Demonstration data should include:

- Multiple user accounts.
- Homepages with varied content and visual styles.
- Several thematic neighbourhoods.
- Overlapping interests across different websites.
- Existing friendships and webrings.
- Recent publication activity.

Include predefined AI classification metadata in the demonstration dataset so that seeding does not require multiple live inference requests.

The application should remain demonstrable even if Amazon Bedrock is temporarily unavailable.

## Security Principles

Despite its deliberately dated appearance, Cyberstead must follow reasonable modern security practices.

- Hash passwords.
- Validate user input on the server.
- Sanitize rendered user content.
- Protect state-changing requests against CSRF.
- Enforce authentication and resource ownership.
- Use parameterized database operations.
- Keep credentials outside source code.
- Validate AI-generated data before use.
- Prevent arbitrary execution of user-provided code.
- Bind the development server to localhost by default.

The objective is to recreate the appearance and experience of the 1990s internet, not its security vulnerabilities.

## Engineering Principles

- Prefer the simplest implementation that satisfies the requirements.
- Use deterministic code wherever AI is not necessary.
- Minimize external dependencies and infrastructure.
- Avoid premature optimization.
- Avoid unnecessary design patterns and abstraction layers.
- Keep code readable and easy to modify.
- Prioritize functional completeness and demonstration quality.
- Implement optional features only after the core application is working.
- Do not expand the project scope without explicit approval.

When multiple implementation approaches are available, prefer the one requiring the least code, configuration and operational overhead.
