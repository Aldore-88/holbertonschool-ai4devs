# Architecture - Feedback Collection App

A single Node.js service serves both the web pages and a JSON API, and stores data in
one SQLite file. One process and one deployment, which fits the MVP constraints
(simple stack, free hosting tier, one-sprint timebox).

## High-Level System Diagram

```
 ┌─────────────────────────────────────────────────────────────┐
 │                     Browser (HTML/CSS/JS)                   │
 │                                                             │
 │   Create board page    Feedback form page    Dashboard      │
 │   /                    /f/:slug              /d/:token      │
 │   (Founder)            (Respondent)          (Founder, PM,  │
 │                                              UX researcher) │
 └───────────────┬─────────────────┬──────────────────┬────────┘
                 │                 │                  │
                 ▼                 ▼                  ▼   HTTPS · JSON API (fetch)
 ┌─────────────────────────────────────────────────────────────┐
 │                 Node.js 22 + Express server                 │
 │                                                             │
 │  Static files ─ serves the 3 pages (public/)                │
 │  API routes   ─ boards, feedback, dashboard, export         │
 │  Middleware   ─ validation · rate limiter · security headers│
 │  Services     ─ token hashing · statistics · CSV writer     │
 │  Data access  ─ prepared SQL statements (node:sqlite)       │
 └──────────────────────────────┬──────────────────────────────┘
                                │ SQL
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │        SQLite database file (data/feedback.db)              │
 │        boards · categories · feedback · rate_limit_hits     │
 └─────────────────────────────────────────────────────────────┘
```

Same view in Mermaid (renders on GitHub):

```mermaid
flowchart TB
    subgraph Browser["Browser - plain HTML/CSS/JS"]
        C["Create board page<br/>/"]
        F["Feedback form<br/>/f/:slug"]
        D["Dashboard<br/>/d/:token"]
    end

    subgraph Server["Node.js 22 + Express (one process)"]
        S["Static file server"]
        R["API routes"]
        M["Middleware:<br/>validation, rate limiter,<br/>security headers"]
        SV["Services:<br/>token hashing, stats, CSV"]
        DA["Data access<br/>(prepared statements)"]
    end

    DB[("SQLite file<br/>data/feedback.db")]

    C & F & D -- "HTTPS / JSON" --> M --> R
    C & F & D -. "GET pages" .-> S
    R --> SV --> DA --> DB
```

## Components

| Component | Responsibility | User stories |
|-----------|----------------|--------------|
| **Create board page** (`/`) | Name input; shows the form and dashboard links once, with Copy buttons | 5, 6 |
| **Feedback form page** (`/f/:slug`) | Rating, category, message, optional email; validation in the browser; confirmation; "board is full" state | 1–4, 12 |
| **Dashboard page** (`/d/:token`) | Entry list, search, filters, statistics, CSV download | 7–11 |
| **API routes** | HTTP endpoints below; translate errors to status codes | all |
| **Validation** | Same rules as the browser (lengths, rating 1–5, allowed categories, email format) | 1–4, 13 |
| **Rate limiter** | Max 5 submissions per minute per IP per board, using a salted IP hash | 13 |
| **Token service** | Generates the random slug and dashboard token; stores and compares the SHA-256 hash of the token | 5, 6 |
| **Stats service** | Count, average and distribution for the current filters (SQL aggregation) | 10 |
| **CSV writer** | Escapes quotes and line breaks, neutralises spreadsheet formulas, UTF-8 with BOM for Excel | 11 |
| **Data access** | Prepared statements only, so no SQL injection; transactions for the 100-entry limit | all |

## API

| Method | Path | Purpose | Responses |
|--------|------|---------|-----------|
| `POST` | `/api/boards` | Create a board `{ name }` | `201 { slug, formUrl, dashboardUrl }`, `400` |
| `GET` | `/api/boards/:slug` | Public board info for the form | `200 { name, isFull }`, `404` |
| `POST` | `/api/boards/:slug/feedback` | Submit feedback `{ rating, category, message, email? }` | `201`, `400` (field errors), `404`, `409` (full), `429` (rate limit) |
| `GET` | `/api/dashboard/:token/feedback?q=&category=&minRating=` | Filtered entries, newest first | `200 [...]`, `404` |
| `GET` | `/api/dashboard/:token/stats?q=&category=&minRating=` | Statistics for the same filters | `200 { total, average, byRating, byCategory, limit }`, `404` |
| `GET` | `/api/dashboard/:token/export.csv?q=&category=&minRating=` | CSV download for the same filters | `200 text/csv`, `404` |

Errors use one JSON shape: `{ "error": "message", "fields": { "message": "is required" } }`.

## Main Flow: Submitting Feedback

```mermaid
sequenceDiagram
    actor R as Respondent
    participant B as Browser (form page)
    participant A as Express API
    participant DB as SQLite

    R->>B: Opens /f/:slug
    B->>A: GET /api/boards/:slug
    A->>DB: SELECT board, entry count
    A-->>B: 200 { name, isFull: false }
    R->>B: Fills in rating, category, message
    B->>B: Validate in the browser
    B->>A: POST /api/boards/:slug/feedback
    A->>A: Validate input, check rate limit (salted IP hash)
    A->>DB: BEGIN, count entries (< 100?), INSERT, COMMIT
    A-->>B: 201 Created
    B-->>R: "Thanks, your feedback was sent"
```

The count check and the insert run in one transaction, so two parallel submissions
cannot push a board past 100 entries.

## Technology Choices

| Layer | Choice | Why |
|-------|--------|-----|
| Runtime | Node.js 22 LTS | Already installed; one language for frontend and backend |
| Web framework | Express 5 | Minimal and widely documented, which AI tools know well |
| Database | SQLite via built-in `node:sqlite` | No database server and no native build; one file is enough for 100 entries per board. Note: still marked experimental in Node 22. Fallback: `better-sqlite3` |
| Frontend | Plain HTML, CSS, vanilla JS (`fetch`) | Three small pages; no build step to deploy |
| Tests | `node:test` + `supertest` for the API; Playwright for one end-to-end flow (optional) | Built-in runner; real HTTP requests without opening a port |
| Hosting | Free-tier PaaS (e.g. Render, Railway or Fly.io) with HTTPS | One service, deploy from Git |

## Security and Privacy

- **Secret dashboard link**: 128-bit random token (`crypto.randomBytes(16)`, base64url); only `SHA-256(token)` is stored. A database leak alone does not reveal dashboard links.
- **Tokens in URLs** can leak through `Referer` headers and logs, so the server sends `Referrer-Policy: no-referrer` and does not log request paths for `/d/` and `/api/dashboard/`.
- **Output escaping**: the dashboard inserts feedback with `textContent`, never `innerHTML`, so a message cannot inject HTML or scripts (XSS). A `Content-Security-Policy` header allows scripts only from the site itself.
- **SQL injection**: prevented by prepared statements with bound parameters only.
- **CSV injection**: cells starting with `=`, `+`, `-` or `@` are prefixed with `'`.
- **Rate limiting and size limits**: 5 submissions per minute per IP per board; JSON body capped at 10 KB. IP addresses are stored only as salted hashes and deleted after 24 h.

## Deployment

```
 GitHub repo ──push──▶ PaaS build (npm ci) ──▶ node src/server.js ──▶ https://<app>.onrender.com
                                                    │
                                                    └── data/feedback.db (persistent disk/volume)
```

- Configuration through environment variables: `PORT`, `DATABASE_PATH`, `IP_HASH_SALT`.
- **Risk:** on free tiers without a persistent disk, the SQLite file is deleted on every redeploy or restart. For the demo that's acceptable; for real users, attach a volume or switch `DATABASE_PATH` to a mounted disk.

## Planned Project Structure

```
ai_powered_startup_mvp_builder/
├── public/            # index.html, form.html, dashboard.html, styles.css, *.js
├── src/
│   ├── server.js      # Express app, routes, middleware
│   ├── db.js          # schema setup + prepared statements
│   ├── validation.js
│   ├── csv.js
│   └── tokens.js
├── tests/             # API and unit tests
└── data/              # SQLite file (git-ignored)
```
