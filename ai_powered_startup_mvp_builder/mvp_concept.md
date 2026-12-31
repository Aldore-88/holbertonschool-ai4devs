# MVP Concept - Feedback Collection App

## Problem Statement
Teams struggle to collect structured user feedback quickly.

Early-stage teams gather feedback through scattered channels (email, chat, sticky notes
after user interviews, generic survey tools). The results are unstructured, hard to search,
and hard to compare. Survey tools are built for long questionnaires: setting one up takes too
long when a team just wants a quick "how was it, what should we fix?" after a demo or test session.

**Proposed MVP:** a lightweight web app where a team creates a feedback board in seconds
and gets two links:
- a **public form link** to share with users, and
- a **private dashboard link** to read, search and export what users sent.

No accounts and no setup.

## Target Users
- **Startup founders**: validate an idea or demo with early users and see recurring themes.
- **UX researchers**: capture structured notes and ratings right after usability sessions.
- **Product managers**: collect bug reports and feature ideas in one place before a planning meeting.
- *Secondary:* **end users / testers** who submit feedback. They need a form that takes under a minute, with no sign-up.

## Core Features
1. **Create a feedback board**: enter a board name and get a shareable form link and a private dashboard link (secret token in the URL).
2. **Feedback submission form**: a mobile-friendly form with:
   - rating (1–5)
   - category (Bug, Idea, Praise, Other)
   - message (required, max 1,000 characters)
   - optional contact email

   The form checks input in the browser and on the server, and confirms after submitting.
3. **Dashboard with search**: lists entries newest first, with full-text search on the message and filters by category and rating.
4. **Summary statistics**: total entries, average rating, rating distribution and count per category, at the top of the dashboard.
5. **Export feedback as CSV**: download all entries, or only the currently filtered ones, as UTF-8 CSV that opens correctly in Excel and Google Sheets.

## Constraints
- **No authentication**: the dashboard is protected only by an unguessable link (random token). Anyone with the link can read the board, so it isn't suitable for sensitive data.
- **Limited to 100 feedback entries per board**: the form shows a clear "board is full" message after that.
- **No editing or deleting** of submitted feedback in v1. Abuse protection is basic: input length limits and simple rate limiting per IP.
- **Simple stack, single deployment**: one small backend with an embedded database (e.g. SQLite) and a plain web frontend, deployable on a free hosting tier.
- **Timebox**: build, test and deploy within one short sprint, by one developer with AI assistance.
- **Privacy**: the email field is optional and is only collected if the user enters it. No tracking or analytics scripts.

## Out of Scope (v1)
User accounts and teams, custom form questions, email notifications, integrations (Slack, Jira),
AI summaries of feedback, and multiple languages.

## Success Criteria
- A new board can be created and shared in **under 1 minute**.
- A user can submit feedback in **under 1 minute** on a phone.
- All 5 core features work on the deployed version and are covered by automated tests.
