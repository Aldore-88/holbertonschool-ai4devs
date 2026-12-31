#!/usr/bin/env python3
"""Reference implementation of the Log Analyzer (see ../cross_language_spec.md).

Usage:
    python3 log_analyzer.py <path/to/logfile>

Prints a JSON stats object on stdout (exit 0), or an error on stderr (exit 1).
"""

import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from typing import Iterable, Optional

# Spec pattern. [0-9] instead of \d so only ASCII digits match; re.ASCII keeps
# \S limited to ASCII whitespace rules, as in most other regex engines.
LOG_PATTERN = re.compile(
    r'^(\S+) (\S+) (\S+) '
    r'\[([0-9]{2}/(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)/[0-9]{4}'
    r':[0-9]{2}:[0-9]{2}:[0-9]{2} [+-][0-9]{4})\] '
    r'"(\S+) (\S+) (\S+)" ([0-9]{3}) ([0-9]+|-)'
    r'(?: "([^"]*)" "([^"]*)")?$',
    re.ASCII,
)

STATUS_CLASSES = ("1xx", "2xx", "3xx", "4xx", "5xx")
TOP_PATHS_LIMIT = 3
# Spec: split on \n, then trim space/tab/\r. File iteration keeps the \n
# terminator on each line, so it is trimmed here too.
TRIM_CHARS = " \t\r\n"


class LogAnalyzer:
    def parse_line(self, line: str) -> Optional[dict]:
        """Parse one Apache log line (already trimmed).

        Returns a dict with ip, path, status, bytes, or None if malformed.
        """
        # fullmatch, not match: in Python "$" also matches before a final
        # "\n", which would accept lines other languages reject.
        match = LOG_PATTERN.fullmatch(line)
        if match is None:
            return None
        status = int(match.group(8))
        if not 100 <= status <= 599:
            return None
        size = match.group(9)
        return {
            "ip": match.group(1),
            "path": match.group(6),
            "status": status,
            "bytes": 0 if size == "-" else int(size),
        }

    def analyze(self, lines: Iterable[str]) -> dict:
        """Compute stats in one pass over any iterable of lines (list or file)."""
        total = 0
        errors = 0
        total_bytes = 0
        malformed = 0
        visitors = set()
        status_counts = dict.fromkeys(STATUS_CLASSES, 0)
        path_counts = {}

        for raw in lines:
            line = raw.strip(TRIM_CHARS)
            if not line:
                continue  # blank lines are ignored, not malformed
            entry = self.parse_line(line)
            if entry is None:
                malformed += 1
                continue

            total += 1
            visitors.add(entry["ip"])
            total_bytes += entry["bytes"]
            if entry["status"] >= 400:
                errors += 1
            status_counts[f"{entry['status'] // 100}xx"] += 1
            path_counts[entry["path"]] = path_counts.get(entry["path"], 0) + 1

        # Count descending, then path ascending. Python compares str by code
        # point, which matches byte-wise order for ASCII paths.
        top = sorted(path_counts.items(), key=lambda kv: (-kv[1], kv[0]))
        return {
            "total_requests": total,
            "unique_visitors": len(visitors),
            "error_count": errors,
            "error_rate": self._error_rate(errors, total),
            "total_bytes": total_bytes,
            "status_counts": status_counts,
            "top_paths": [
                {"path": path, "count": count}
                for path, count in top[:TOP_PATHS_LIMIT]
            ],
            "malformed_lines": malformed,
        }

    def analyze_file(self, path: str) -> dict:
        """Stream a file. newline="\\n" splits on \\n only and keeps \\r,
        which analyze() trims, so \\r\\n and \\n files give the same result."""
        with open(path, encoding="utf-8", errors="replace", newline="\n") as f:
            return self.analyze(f)

    @staticmethod
    def _error_rate(errors: int, total: int) -> float:
        """errors / total rounded to 4 decimals, half away from zero.

        Built-in round() uses banker's rounding on binary floats, so Decimal
        is used to match the spec exactly.
        """
        if total == 0:
            return 0.0
        rate = (Decimal(errors) / Decimal(total)).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
        return float(rate)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: log_analyzer.py <logfile>", file=sys.stderr)
        return 1
    try:
        stats = LogAnalyzer().analyze_file(argv[0])
    except OSError as exc:
        print(f"error: cannot read {argv[0]}: {exc.strerror}", file=sys.stderr)
        return 1
    print(json.dumps(stats, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
