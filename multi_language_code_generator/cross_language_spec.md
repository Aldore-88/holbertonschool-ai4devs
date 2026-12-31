# Cross-Language Specification - Log Analyzer

This document is the single source of truth for every implementation (reference
and translations). Any two implementations that follow it must produce the
**same JSON output for the same input file**.

## Algorithm

Parse an Apache access log (Common Log Format, optionally Combined Log Format)
line by line, in a single pass, and compute:

- **Total requests**: number of valid (well-formed) log lines.
- **Unique visitors**: number of distinct client IP strings among valid lines.
- **Error count**: number of valid lines with HTTP status `>= 400`.
- **Error rate**: `error_count / total_requests`, rounded to 4 decimal places
  (`0.0` when `total_requests` is 0).
- **Total bytes**: sum of the response size field (`-` counts as `0`).
- **Status counts**: number of valid lines per status class `1xx`..`5xx`.
- **Top paths**: the 3 most requested paths, sorted by count descending, ties
  broken by path in ascending byte-wise (ASCII) order.
- **Malformed lines**: number of non-blank lines that fail to parse.

### Processing steps

1. Read the file as UTF-8 and split it into lines on `\n`.
2. Trim leading and trailing ASCII whitespace (space, `\t`, `\r`) from each line.
   This makes `\r\n` (Windows) files behave exactly like `\n` files.
3. If the trimmed line is empty, skip it. It is **not** counted as malformed.
4. Match the line against the pattern below. If it does not match, or the status
   is outside `100`-`599`, add 1 to `malformed_lines` and continue.
5. For a valid line, update every metric above.
6. After the last line, compute `error_rate` and `top_paths`, then print the JSON.

### Line format

Common Log Format: `%h %l %u [%t] "%r" %>s %b`

```
127.0.0.1 - frank [10/Oct/2026:13:55:36 +0000] "GET /index.html HTTP/1.1" 200 2326
```

Combined Log Format adds `"%{Referer}i" "%{User-agent}i"` at the end. Both are accepted.

Reference pattern (fields separated by exactly one space):

```
^(\S+) (\S+) (\S+) \[([0-9]{2}/(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)/[0-9]{4}:[0-9]{2}:[0-9]{2}:[0-9]{2} [+-][0-9]{4})\] "(\S+) (\S+) (\S+)" ([0-9]{3}) ([0-9]+|-)(?: "([^"]*)" "([^"]*)")?$
```

| Group | Field      | Used for                          |
|-------|------------|-----------------------------------|
| 1     | Client IP  | `unique_visitors`                 |
| 2, 3  | ident, user| ignored                           |
| 4     | Timestamp  | format check only (not converted) |
| 5     | Method     | ignored                           |
| 6     | Path       | `top_paths` (kept as is, query string included) |
| 7     | Protocol   | ignored                           |
| 8     | Status     | `error_count`, `status_counts`    |
| 9     | Bytes      | `total_bytes` (`-` → `0`)         |
| 10, 11| Referer, UA| ignored (optional)                |

### Rules that keep implementations equivalent

- IPs and paths are compared as **exact, case-sensitive strings**. No
  normalisation (`::1` and `0:0:0:0:0:0:0:1` are two different visitors).
- Use `[0-9]`, not `\d`: in Python 3 and .NET, `\d` also matches non-ASCII digits.
- Rounding: round half away from zero to 4 decimals. Test data avoids exact
  half-way values, and the test harness compares `error_rate` with an absolute
  tolerance of `1e-6`.
- `total_bytes` must be a 64-bit integer (large logs overflow 32-bit).
- Expected complexity: O(n) time, memory O(unique IPs + unique paths). The file
  is streamed, never loaded whole into memory.

## Inputs

- A path to a log file, passed as the only command-line argument:
  `<program> <path/to/logfile>`
- Sample log files in `tests/fixtures/` (see Test Cases).
- Each implementation also exposes a pure function for unit tests, taking an
  iterable/sequence of lines and returning the stats structure
  (e.g. `analyze(lines) -> Stats`).

## Outputs

- **Success**: JSON object on stdout, exit code `0`. Keys in this order:

```json
{
  "total_requests": 10,
  "unique_visitors": 5,
  "error_count": 3,
  "error_rate": 0.3,
  "total_bytes": 5568,
  "status_counts": { "1xx": 0, "2xx": 5, "3xx": 2, "4xx": 2, "5xx": 1 },
  "top_paths": [
    { "path": "/index.html", "count": 3 },
    { "path": "/about.html", "count": 2 },
    { "path": "/api/data", "count": 2 }
  ],
  "malformed_lines": 0
}
```

- All five `status_counts` keys are always present, even when `0`.
- `top_paths` has at most 3 entries and is `[]` when there are no valid lines.
- Outputs are compared as **parsed JSON**, not as text, so whitespace and
  `1` vs `1.0` do not matter.
- **Failure** (file missing or unreadable): a one-line error message on stderr,
  nothing on stdout, exit code `1`.

## Edge Cases

- **Empty file**: all counts `0`, `error_rate` `0.0`, `top_paths` `[]`.
- **Malformed entry**: random text, non-numeric status, missing field, missing
  `[ ]` around the timestamp, invalid month, status outside `100`-`599`. Counted
  in `malformed_lines`, excluded from every other metric.
- **Blank or whitespace-only lines**: skipped, not counted as malformed.
- **Bytes field `-`**: counted as `0`.
- **Windows line endings (`\r\n`)**: same result as `\n`.
- **Last line without a trailing newline**: still parsed.
- **Combined format** with spaces inside the quoted user-agent: valid.
- **IPv6 client addresses**: valid, compared as plain strings.
- **Status boundaries**: `399` is not an error, `400` is; `1xx` is valid.
- **Ties in `top_paths`**: ordered by path ascending; paths ranked after 3rd are dropped.
- **All requests are errors**: `error_rate` is `1.0`.
- **Missing file**: stderr message, exit code `1`.

## Test Cases

Each fixture is listed with its exact content and the expected JSON. Lines are
shown one per line; fixtures end with `\n` unless stated otherwise.

### TC1 - `log_empty.txt` → 0 requests

Content: empty file (0 bytes).

```json
{
  "total_requests": 0, "unique_visitors": 0, "error_count": 0, "error_rate": 0.0,
  "total_bytes": 0,
  "status_counts": { "1xx": 0, "2xx": 0, "3xx": 0, "4xx": 0, "5xx": 0 },
  "top_paths": [],
  "malformed_lines": 0
}
```

### TC2 - `log_small.txt` → 10 requests, 5 visitors, 3 errors

Nominal case, including a `-` bytes field and a tie in `top_paths`.

```
192.168.1.1 - - [10/Oct/2026:13:55:36 +0000] "GET /index.html HTTP/1.1" 200 1024
192.168.1.2 - - [10/Oct/2026:13:55:40 +0000] "GET /about.html HTTP/1.1" 200 512
192.168.1.1 - - [10/Oct/2026:13:56:01 +0000] "GET /index.html HTTP/1.1" 304 -
10.0.0.5 - alice [10/Oct/2026:13:57:12 +0000] "POST /login HTTP/1.1" 302 128
10.0.0.5 - alice [10/Oct/2026:13:57:15 +0000] "GET /dashboard HTTP/1.1" 200 2048
192.168.1.3 - - [10/Oct/2026:13:58:00 +0000] "GET /missing.png HTTP/1.1" 404 256
192.168.1.2 - - [10/Oct/2026:13:58:30 +0000] "GET /index.html HTTP/1.1" 200 1024
172.16.0.9 - - [10/Oct/2026:13:59:59 +0000] "GET /api/data HTTP/1.1" 500 64
192.168.1.3 - - [10/Oct/2026:14:00:01 +0000] "GET /about.html HTTP/1.1" 200 512
10.0.0.5 - alice [10/Oct/2026:14:01:00 +0000] "DELETE /api/data HTTP/1.1" 403 0
```

```json
{
  "total_requests": 10, "unique_visitors": 5, "error_count": 3, "error_rate": 0.3,
  "total_bytes": 5568,
  "status_counts": { "1xx": 0, "2xx": 5, "3xx": 2, "4xx": 2, "5xx": 1 },
  "top_paths": [
    { "path": "/index.html", "count": 3 },
    { "path": "/about.html", "count": 2 },
    { "path": "/api/data", "count": 2 }
  ],
  "malformed_lines": 0
}
```

### TC3 - `log_malformed.txt` → 2 requests, 6 malformed

Line 5 is empty (blank lines are skipped, not malformed).

```
192.168.1.1 - - [10/Oct/2026:13:55:36 +0000] "GET / HTTP/1.1" 200 100
this is not a log line
192.168.1.2 - - [10/Oct/2026:13:55:40 +0000] "GET / HTTP/1.1" abc 100
192.168.1.3 - - [10/Oct/2026:13:55:41 +0000] "GET / HTTP/1.1" 200

192.168.1.4 - - 10/Oct/2026:13:55:42 +0000 "GET / HTTP/1.1" 200 100
192.168.1.5 - - [10/Oct/2026:13:55:43 +0000] "GET /x HTTP/1.1" 503 -
192.168.1.6 - - [10/Oct/2026:13:55:44 +0000] "GET / HTTP/1.1" 700 100
192.168.1.7 - - [10/Foo/2026:13:55:45 +0000] "GET / HTTP/1.1" 200 100
```

Malformed: random text, non-numeric status, missing bytes, no brackets, status 700, invalid month.

```json
{
  "total_requests": 2, "unique_visitors": 2, "error_count": 1, "error_rate": 0.5,
  "total_bytes": 100,
  "status_counts": { "1xx": 0, "2xx": 1, "3xx": 0, "4xx": 0, "5xx": 1 },
  "top_paths": [
    { "path": "/", "count": 1 },
    { "path": "/x", "count": 1 }
  ],
  "malformed_lines": 6
}
```

### TC4 - `log_all_errors.txt` → 4 requests, 1 visitor, error rate 1.0

```
203.0.113.7 - - [11/Oct/2026:08:00:00 +0000] "GET /admin HTTP/1.1" 401 0
203.0.113.7 - - [11/Oct/2026:08:00:01 +0000] "GET /admin HTTP/1.1" 403 0
203.0.113.7 - - [11/Oct/2026:08:00:02 +0000] "GET /wp-login.php HTTP/1.1" 404 196
203.0.113.7 - - [11/Oct/2026:08:00:03 +0000] "POST /api HTTP/1.1" 502 32
```

```json
{
  "total_requests": 4, "unique_visitors": 1, "error_count": 4, "error_rate": 1.0,
  "total_bytes": 228,
  "status_counts": { "1xx": 0, "2xx": 0, "3xx": 0, "4xx": 3, "5xx": 1 },
  "top_paths": [
    { "path": "/admin", "count": 2 },
    { "path": "/api", "count": 1 },
    { "path": "/wp-login.php", "count": 1 }
  ],
  "malformed_lines": 0
}
```

### TC5 - `log_combined_crlf.txt` → Combined format, `\r\n` endings, rounding

Every line ends with `\r\n`. User-agents contain spaces; one path has a query string.

```
198.51.100.1 - - [12/Oct/2026:09:00:00 +0000] "GET /home HTTP/2.0" 200 4000 "https://example.com/" "Mozilla/5.0 (X11; Linux x86_64)"
198.51.100.2 - - [12/Oct/2026:09:00:05 +0000] "GET /home HTTP/2.0" 200 4000 "-" "curl/8.5.0"
198.51.100.1 - - [12/Oct/2026:09:00:09 +0000] "GET /search?q=log HTTP/2.0" 404 150 "https://example.com/home" "Mozilla/5.0 (X11; Linux x86_64)"
```

```json
{
  "total_requests": 3, "unique_visitors": 2, "error_count": 1, "error_rate": 0.3333,
  "total_bytes": 8150,
  "status_counts": { "1xx": 0, "2xx": 2, "3xx": 0, "4xx": 1, "5xx": 0 },
  "top_paths": [
    { "path": "/home", "count": 2 },
    { "path": "/search?q=log", "count": 1 }
  ],
  "malformed_lines": 0
}
```

### TC6 - `log_boundaries.txt` → IPv6, status boundaries, 4-way tie

The file does **not** end with a newline.

```
::1 - - [13/Oct/2026:10:00:00 +0000] "GET /c HTTP/1.1" 101 0
2001:db8::1 - - [13/Oct/2026:10:00:01 +0000] "GET /b HTTP/1.1" 399 10
2001:db8::1 - - [13/Oct/2026:10:00:02 +0000] "GET /a HTTP/1.1" 400 20
::1 - - [13/Oct/2026:10:00:03 +0000] "GET /d HTTP/1.1" 599 30
```

```json
{
  "total_requests": 4, "unique_visitors": 2, "error_count": 2, "error_rate": 0.5,
  "total_bytes": 60,
  "status_counts": { "1xx": 1, "2xx": 0, "3xx": 1, "4xx": 1, "5xx": 1 },
  "top_paths": [
    { "path": "/a", "count": 1 },
    { "path": "/b", "count": 1 },
    { "path": "/c", "count": 1 }
  ],
  "malformed_lines": 0
}
```

### TC7 - `does_not_exist.txt` → error

The file does not exist. Expected: nothing on stdout, an error message on stderr,
exit code `1`.

### Benchmark input - `log_large.txt`

1,000,000 lines made by a deterministic generator script (fixed random seed, about
2% malformed lines). It has no hand-written expected output: the test is that
every implementation produces the same JSON as the reference. It is also used to
compare run times.
