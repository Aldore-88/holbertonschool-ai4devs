## AI Review Log

**PR:** Add Task Filtering Feature (`pr_description.md`)
**Files reviewed:** `task_manager/models.py`, `task_manager/tasks.py`, `task_manager/api.py`, `tests/test_filter.py`, `tests/helpers.py`
**AI tool:** Claude Opus 5.5 (Claude Code), 2026-12-31. Three passes over the same diff, one per persona.
**Note:** the same AI wrote the PR, so this is a self-review. To make up for that, every
claim marked *Verified* was reproduced by running code against the PR. One suspected issue
that turned out to be wrong is listed under "Rejected during verification".

### Review prompts

| Persona | Prompt |
|---------|--------|
| 🔒 Security | "Act as an application security reviewer. Review this PR for input validation gaps, denial-of-service vectors, information leakage and unsafe defaults. Give file, line, severity and a concrete fix." |
| ⚡ Performance | "Act as a performance engineer. Review this PR for algorithmic cost, behaviour under load and concurrency, memory use and response size. Quantify where you can." |
| 🧹 Maintainability | "Act as a senior maintainer. Review this PR for readability, naming, typing, separation of concerns, consistency with existing code and test quality." |

Severity: **High** = should block merge · **Medium** = fix in this PR or a follow-up · **Low** = nice to have · **Nit** = style.

---

### Inline Comments

#### 🔒 Security
- (api.py line 30) **Medium, Verified.** `int(self.headers.get("Content-Length", 0))` sits outside the `try`. A request with `Content-Length: abc` raises `ValueError` in the handler, so the server drops the connection **without any HTTP response** and logs a traceback. Move the parsing into the `try` and return `400`. *(Line comes from the base code, but this PR touches the file.)*
- (api.py lines 30–32) **Medium, Verified.** The body length is never bounded. `Content-Length: -1` makes `rfile.read(-1)` wait for the client to close the socket: the request hung with no response in testing, tying up a server thread. A very large value makes the server buffer that many bytes. Reject negative values with `400` and values above a limit (e.g. 64 KiB) with `413`.
- (models.py line 20, tasks.py line 70) **Low.** Error messages echo raw user input (`invalid status {value!r}`, unknown parameter names) back to the client. The response is JSON, so XSS risk is low, but truncate echoed values (e.g. to 50 chars) and add `X-Content-Type-Options: nosniff` in `_send()` (api.py line 53).
- (api.py line 43) **Info, Verified.** `parse_qs()` is called without `max_num_fields`. This isn't exploitable today: `http.server` rejects request lines over 65,536 bytes with `414 URI Too Long` (tested with a 70 KB query). Still, set `max_num_fields` (e.g. 20) in case the app later runs behind a server with larger limits.

#### ⚡ Performance
- (tasks.py line 124 → line 100) **High, Verified.** `TaskStore.filter()` passes the live `self._tasks.values()` view to `filter_tasks()`, which iterates it while `ThreadingHTTPServer` may be running a `POST /tasks` in another thread. Reproduced with 1 writer thread and 3 reader threads over 20,000 tasks (GIL enabled): `RuntimeError: dictionary changed size during iteration`. The filter request then fails with no response. Add a `threading.Lock` to `TaskStore`, take a snapshot (`list(self._tasks.values())`) under the lock, and also lock `add()`, whose `_next_id += 1` is not atomic. `list_all()` (line 121) has the same pre-existing problem.
- (api.py line 48) **Medium, Verified.** Building the response is the real cost, not filtering. Measured with 100,000 tasks and a `status=todo` filter: filtering **83 ms**, `to_dict()` plus `json.dumps` **322 ms**, a **2.6 MB** response with 33,334 tasks. Add a `limit` parameter (default 100, max 1000) and an `offset` or cursor.
- (tests/helpers.py line 15) **Low, Verified.** `serve_forever()` uses the default `poll_interval=0.5`, so every `shutdown()` in `tearDown` waits up to 0.5 s. The 4 filter API tests take 2.1 s, while the 11 non-HTTP tests take 0.002 s. With `serve_forever(poll_interval=0.01)` the full suite drops from **3.6 s to 0.1 s**.
- (tasks.py line 86) **Praise.** Status membership uses a `frozenset` (O(1)), and `matches()` runs the cheapest checks first and returns early. No change needed.

#### 🧹 Maintainability
- (tasks.py lines 60–83) **Medium.** `TaskFilter.from_query()` parses the HTTP query-string format (`parse_qs` output, comma lists, `"true"` strings) inside the domain module. That ties `tasks.py` to the transport layer. Move query parsing to `api.py` (e.g. a `filter_from_query()` helper) and keep `TaskFilter` a plain value object.
- (tasks.py lines 25–29) **Low, Verified.** `_parse_bool()` accepts `"1"`/`"0"` (`overdue=1` gives `True`), but its error message says `must be 'true' or 'false'` and the PR description only documents `true`/`false`. Either document `1`/`0` or stop accepting them.
- (tasks.py line 99) **Nit.** `today = today or date.today()` relies on truthiness; use `if today is None:`. The same applies to the date checks on lines 57, 88, 90 and 92 (`if self.due_from`). They are correct, since `date` objects are always truthy, but `is not None` states the intent.
- (tasks.py line 51) **Low, Verified.** `statuses: frozenset` is untyped (`frozenset[Status]`) and not validated when `TaskFilter` is built directly. Passing a plain `set` makes the frozen dataclass unhashable (`TypeError: unhashable type: 'set'` on `hash()`). Normalise it in `__post_init__` with `object.__setattr__(self, "statuses", frozenset(Status.parse(s) for s in self.statuses))`.
- (tasks.py line 8) **Low.** `FILTER_PARAMS` repeats the filter names by hand, under different names from the dataclass fields (`status` vs `statuses`). Adding a filter means editing three places. Keep them next to the parser, or add a test that the two lists stay in sync.
- (api.py line 13) **Nit.** Type the injectable clock: `clock: Callable[[], date] = date.today`.

---

### Global Feedback
- 🔒 **No authentication or authorization (Medium).** Any client can read every task, and the new endpoint makes it easier to extract them selectively (e.g. all overdue tasks). This is acceptable for a local demo, since the server binds to `127.0.0.1` by default. It must be addressed before the API is reachable from other machines. Add a note to the README or PR.
- 🔒⚡ **Handler errors produce no response (Medium).** Any exception other than `ValueError` (the `Content-Length` and race issues above, or a future bug) closes the connection without a reply. Add a catch-all in the handler that logs the error and returns a JSON `500`.
- ⚡ **Pagination and future storage (Medium).** Both `GET /tasks` and `GET /tasks/filter` return unbounded lists. Add `limit`/`offset` with a maximum page size. If storage moves to a database, push the filter into SQL with an index on `(status, due_date)` instead of scanning in Python.
- 🧹 **API shape (Low).** Consider `GET /tasks?status=…&overdue=true` instead of a separate `/tasks/filter` path. A filter is a view of the same collection, and one endpoint means one place to document, paginate and secure. Document the parameters in a README or OpenAPI file.
- 🧹 **Time zone for "overdue" (Low).** `date.today()` uses the server's local time zone, so a task can become overdue several hours early or late for users in other time zones. Use UTC consistently, or accept an optional `today` or `tz` parameter.
- 🧹 **Scope: behaviour change to `POST /tasks` (Low).** Switching `TaskStore.add()` to `Status.parse()` changes an existing endpoint (case-insensitive status, new error text). The PR description mentions it, but its only test lives in `tests/test_filter.py`. Move that test to `tests/test_tasks.py` or split the change into its own PR.
- 🧹 **Test gaps (Low).** Coverage of the filter logic is good: edge dates, undated tasks, sort ties, 7 invalid inputs. Missing:
  - a test that `overdue=false` means no restriction,
  - a decision and test for a trailing comma (`status=todo,` currently returns 400),
  - a concurrency test for the race above,
  - tests for invalid `Content-Length` values.

---

### Summary

| Persona | Inline | Global | High | Medium | Low/Nit/Info | Praise |
|---------|--------|--------|------|--------|--------------|--------|
| 🔒 Security | 4 | 2 | 0 | 4 | 2 | 0 |
| ⚡ Performance | 4 | 2 | 1 | 3 | 1 | 1 |
| 🧹 Maintainability | 6 | 4 | 0 | 1 | 9 | 0 |
| **Total** | **14** | **7** | **1** | **7** | **12** | **1** |

The global comment on handler errors counts under both Security and Performance. The totals count it once.

**Must fix before merge:** the concurrent-iteration crash (tasks.py lines 100/124).
**Recommended in this PR:** `Content-Length` handling (api.py line 30), a response-size limit, moving query parsing out of `tasks.py`.

### Rejected during verification
- *Suspected:* building `TaskFilter(statuses=frozenset({"todo"}))` with plain strings would silently match nothing, because `Status` members wouldn't equal or hash like their string values.
  *Result:* **false.** `Status` subclasses `str`, so `"todo"` and `Status.TODO` compare and hash equal and the filter matched correctly. The comment was dropped; only the narrower `set`-is-unhashable comment above was kept.
