# Data Model - Feedback Collection App

Storage: one SQLite database (see `architecture.md`). Four entities:
**Board**, **Category**, **Feedback**, **RateLimitHit**.

## Entity-Relationship Diagram

```
┌──────────────────────┐          ┌──────────────────────┐
│        Board         │          │       Category       │
├──────────────────────┤          ├──────────────────────┤
│ PK id                │          │ PK code              │
│    slug (unique)     │          │    label             │
│    name              │          │    sort_order        │
│    admin_token_hash  │          └──────────┬───────────┘
│    max_entries       │                     │ 1
│    created_at        │                     │
└───┬──────────────┬───┘                     │ 0..*
    │ 1            │ 1            ┌──────────┴───────────┐
    │              └─────────────▶│       Feedback       │
    │                    0..100   ├──────────────────────┤
    │ 0..*                        │ PK id                │
┌───▼──────────────────┐          │ FK board_id          │
│     RateLimitHit     │          │ FK category_code     │
├──────────────────────┤          │    rating            │
│ PK id                │          │    message           │
│ FK board_id          │          │    email (nullable)  │
│    ip_hash           │          │    submitted_at      │
│    hit_at            │          └──────────────────────┘
└──────────────────────┘
```

```mermaid
erDiagram
    BOARD ||--o{ FEEDBACK : "receives (max 100)"
    CATEGORY ||--o{ FEEDBACK : classifies
    BOARD ||--o{ RATE_LIMIT_HIT : "throttles"

    BOARD {
        integer id PK
        text slug UK "public form link id"
        text name
        text admin_token_hash UK "SHA-256 of dashboard token"
        integer max_entries "default 100"
        text created_at "ISO-8601 UTC"
    }
    CATEGORY {
        text code PK "bug | idea | praise | other"
        text label
        integer sort_order
    }
    FEEDBACK {
        integer id PK
        integer board_id FK
        text category_code FK
        integer rating "1-5"
        text message "1-1000 chars"
        text email "nullable"
        text submitted_at "ISO-8601 UTC"
    }
    RATE_LIMIT_HIT {
        integer id PK
        integer board_id FK
        text ip_hash "salted SHA-256"
        text hit_at "ISO-8601 UTC"
    }
```

## Entities

### Board
A feedback collection space created by a founder. It's reached publicly through `slug`
(form link) and privately through a dashboard token. User stories 5, 6, 12.

| Field | Type | Rules |
|-------|------|-------|
| `id` | INTEGER | Primary key, internal only, never exposed in URLs |
| `slug` | TEXT | Unique; 8 random bytes, base64url (11 chars). Used in `/f/:slug` |
| `name` | TEXT | Required, 1–80 characters |
| `admin_token_hash` | TEXT | Unique; hex SHA-256 (64 chars) of the 16-byte dashboard token. The token itself is never stored |
| `max_entries` | INTEGER | Default `100`; the trigger below enforces it |
| `created_at` | TEXT | ISO-8601 UTC, set by the database |

### Category
Fixed lookup list of feedback types. A table instead of free text keeps the values
consistent, keeps the dashboard filter, stats and CSV in one order, and makes custom
categories possible later. User stories 2, 9, 10.

| Field | Type | Rules |
|-------|------|-------|
| `code` | TEXT | Primary key: `bug`, `idea`, `praise`, `other` |
| `label` | TEXT | Display name: `Bug`, `Idea`, `Praise`, `Other` |
| `sort_order` | INTEGER | Display order (1–4) |

### Feedback
One submission from a respondent. User stories 1–4, 7–11.

| Field | Type | Rules |
|-------|------|-------|
| `id` | INTEGER | Primary key |
| `board_id` | INTEGER | FK → `boards.id`, deleted with the board |
| `category_code` | TEXT | FK → `categories.code` |
| `rating` | INTEGER | Required, whole number 1–5 |
| `message` | TEXT | Required, 1–1,000 characters, trimmed |
| `email` | TEXT | Optional; `NULL` when not given (never an empty string); max 254 characters |
| `submitted_at` | TEXT | ISO-8601 UTC with milliseconds, set by the database |

### RateLimitHit
One submission attempt, used only to limit spam (max 5 per minute per IP per board).
User story 13.

| Field | Type | Rules |
|-------|------|-------|
| `id` | INTEGER | Primary key |
| `board_id` | INTEGER | FK → `boards.id` |
| `ip_hash` | TEXT | `SHA-256(IP_HASH_SALT + ip)`, never the raw IP |
| `hit_at` | TEXT | ISO-8601 UTC; rows older than 24 h are deleted |

## Relationships
- **Board 1 → 0..100 Feedback**: a board has many entries, at most `max_entries`.
- **Category 1 → 0..\* Feedback**: every entry has exactly one category.
- **Board 1 → 0..\* RateLimitHit**: short-lived records, purged after 24 h.

## SQL Schema (SQLite)

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE boards (
  id               INTEGER PRIMARY KEY,
  slug             TEXT NOT NULL UNIQUE CHECK (length(slug) = 11),
  name             TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 80),
  admin_token_hash TEXT NOT NULL UNIQUE CHECK (length(admin_token_hash) = 64),
  max_entries      INTEGER NOT NULL DEFAULT 100 CHECK (max_entries > 0),
  created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE categories (
  code       TEXT PRIMARY KEY,
  label      TEXT NOT NULL,
  sort_order INTEGER NOT NULL
);

INSERT INTO categories (code, label, sort_order) VALUES
  ('bug', 'Bug', 1), ('idea', 'Idea', 2), ('praise', 'Praise', 3), ('other', 'Other', 4);

CREATE TABLE feedback (
  id            INTEGER PRIMARY KEY,
  board_id      INTEGER NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
  category_code TEXT NOT NULL REFERENCES categories(code),
  rating        INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
  message       TEXT NOT NULL CHECK (length(message) BETWEEN 1 AND 1000),
  email         TEXT CHECK (email IS NULL OR length(email) BETWEEN 3 AND 254),
  submitted_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX idx_feedback_board_time ON feedback (board_id, submitted_at DESC);

-- Enforce the per-board limit inside the database, so parallel requests cannot exceed it.
CREATE TRIGGER feedback_board_limit
BEFORE INSERT ON feedback
WHEN (SELECT count(*) FROM feedback WHERE board_id = NEW.board_id)
     >= (SELECT max_entries FROM boards WHERE id = NEW.board_id)
BEGIN
  SELECT RAISE(ABORT, 'board_full');
END;

CREATE TABLE rate_limit_hits (
  id       INTEGER PRIMARY KEY,
  board_id INTEGER NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
  ip_hash  TEXT NOT NULL,
  hit_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX idx_rate_limit ON rate_limit_hits (board_id, ip_hash, hit_at);
```

## Key Queries

```sql
-- Dashboard list (stories 7-9): search + filters, newest first.
-- :q is the search text with %, _ and \ escaped by the app, wrapped in %...%.
SELECT f.submitted_at, f.rating, c.label AS category, f.message, f.email
FROM feedback f JOIN categories c ON c.code = f.category_code
WHERE f.board_id = :board_id
  AND (:q IS NULL OR f.message LIKE :q ESCAPE '\')
  AND (:category IS NULL OR f.category_code = :category)
  AND (:min_rating IS NULL OR f.rating >= :min_rating)
ORDER BY f.submitted_at DESC, f.id DESC;

-- Summary statistics (story 10): same WHERE clause, aggregated.
SELECT count(*) AS total, round(avg(rating), 1) AS average
FROM feedback f WHERE f.board_id = :board_id /* AND same filters */;

SELECT rating, count(*) AS n FROM feedback
WHERE board_id = :board_id /* AND same filters */ GROUP BY rating;

-- Rate limit check (story 13): attempts in the last minute.
SELECT count(*) FROM rate_limit_hits
WHERE board_id = :board_id AND ip_hash = :ip_hash
  AND hit_at > strftime('%Y-%m-%dT%H:%M:%fZ', 'now', '-1 minute');

-- Housekeeping: run at startup and hourly.
DELETE FROM rate_limit_hits
WHERE hit_at < strftime('%Y-%m-%dT%H:%M:%fZ', 'now', '-1 day');
```

## Notes and Pitfalls
- **Case-insensitive search:** SQLite `LIKE` ignores case for ASCII letters only (`É` ≠ `é`). That's acceptable for the MVP; for full Unicode, compare lower-cased values in JavaScript.
- **Character counts:** SQLite `length()` counts Unicode characters, but JavaScript `"😀".length` is `2` (UTF-16 units). Browser and server must validate with `[...text].length`. With `text.length`, a 600-emoji message (600 characters, valid) would be counted as 1,200 and wrongly rejected.
- **Timestamps** are fixed-format UTC text, so sorting the text sorts by time. `id DESC` breaks ties within the same millisecond.
- **No `updated_at`**: feedback can't be edited in v1 (see constraints).
