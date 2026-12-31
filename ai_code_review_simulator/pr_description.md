# Pull Request: Add Task Filtering Feature

## Summary
Implements task filtering by status and due date, including an "overdue" filter.
Adds a new API endpoint `GET /tasks/filter`. Until now the API could only
return every task (`GET /tasks`), so clients had to download the full list and
filter it themselves.

```
GET /tasks/filter?status=todo,in_progress&due_from=2026-01-01&due_to=2026-01-31
GET /tasks/filter?overdue=true
```

| Parameter  | Format                                  | Meaning |
|------------|-----------------------------------------|---------|
| `status`   | `todo`, `in_progress`, `done`; comma-separated list, may be repeated, any case | Task has one of these statuses |
| `due_from` | `YYYY-MM-DD`                            | Due on or after this date (inclusive) |
| `due_to`   | `YYYY-MM-DD`                            | Due on or before this date (inclusive) |
| `overdue`  | `true` / `false`                        | `true`: not done and due date before today |

- All given criteria are combined with **AND**; no parameters returns every task.
- Results are sorted by due date (tasks without a due date last), then by id.
- Invalid input returns `400` with a clear message, e.g.
  `{"error": "unknown filter parameter(s): priority; allowed: status, due_from, due_to, overdue"}`.

## Changes
- Added `filter_tasks()` and the `TaskFilter` criteria class in `task_manager/tasks.py`
  - `TaskFilter.from_query()` builds and validates criteria from query parameters
  - `TaskFilter.matches()` checks one task; `TaskStore.filter()` is a shortcut over the store
- Updated `Task` model in `task_manager/models.py`
  - New `Task.is_overdue(today)`
  - New `Status.parse()`: case-insensitive, and its error message lists the valid values
- Added the `GET /tasks/filter` route in `task_manager/api.py`
  - `make_handler()` takes an optional `clock` argument so tests can fix "today"
- `TaskStore.add()` now uses `Status.parse()`, so creating a task accepts the same
  status spellings as filtering (e.g. `"TODO"`). Existing valid input behaves as before.
- Added 15 new unit and API tests in `tests/test_filter.py`

## Context
~100 LOC of feature code (+102 / -6 across 3 files), plus 129 lines of tests.
Related issue: #42 (simulated for this exercise) - "As a user I want to see only my
overdue or upcoming tasks instead of the whole list."

**Design decisions to review**
- Tasks **without a due date** never match `due_from`, `due_to` or `overdue`.
- A task **due today** is not overdue; a **done** task is never overdue.
- `overdue=false` means "no restriction", not "only tasks that are on time".
- "Today" is the server's local date (`date.today()`), not the user's time zone.
- Filtering is a linear scan of the in-memory store, which is fine for the current storage.

## Testing
```bash
cd ai_code_review_simulator
python3 -m unittest discover -s tests -t . -v
```
- **22/22 tests pass**: 7 existing tests in `tests/test_tasks.py` (unchanged) + 15 new tests.
- New tests cover: each criterion on its own, combined criteria, inclusive date bounds,
  undated tasks, overdue edge cases (done, due today), sort order with equal due dates,
  query parsing (comma lists, repeated `status`, case), 7 invalid-input cases, and the
  HTTP endpoint (200, 400, URL-encoded values).
- Manual check: `python3 -m task_manager.api`, then `curl 'localhost:8000/tasks/filter?overdue=true'`.
