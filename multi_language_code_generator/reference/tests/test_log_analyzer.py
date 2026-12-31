"""Tests for the reference Log Analyzer (spec: ../../cross_language_spec.md).

Run from the reference/ folder:
    python3 -m unittest discover -s tests -v
"""

import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REFERENCE_DIR = os.path.dirname(TESTS_DIR)
FIXTURES = os.path.join(TESTS_DIR, "fixtures")
EXPECTED = os.path.join(TESTS_DIR, "expected")
sys.path.insert(0, REFERENCE_DIR)

from log_analyzer import LogAnalyzer, main  # noqa: E402

VALID_LINE = (
    '127.0.0.1 - frank [10/Oct/2026:13:55:36 +0000] '
    '"GET /index.html HTTP/1.1" 200 2326'
)


def line(ip="1.1.1.1", path="/", status=200, size="10"):
    return f'{ip} - - [10/Oct/2026:13:55:36 +0000] "GET {path} HTTP/1.1" {status} {size}'


class FixtureTests(unittest.TestCase):
    """TC1-TC6 from the spec: each fixture file against its expected JSON."""

    def assert_fixture(self, name):
        with open(os.path.join(EXPECTED, f"{name}.json")) as f:
            expected = json.load(f)
        actual = LogAnalyzer().analyze_file(os.path.join(FIXTURES, f"{name}.txt"))
        self.assertAlmostEqual(actual.pop("error_rate"), expected.pop("error_rate"), delta=1e-6)
        self.assertEqual(actual, expected)

    def test_tc1_empty_file(self):
        self.assert_fixture("log_empty")

    def test_tc2_small_log(self):
        self.assert_fixture("log_small")

    def test_tc3_malformed_lines(self):
        self.assert_fixture("log_malformed")

    def test_tc4_all_errors(self):
        self.assert_fixture("log_all_errors")

    def test_tc5_combined_format_crlf(self):
        self.assert_fixture("log_combined_crlf")

    def test_tc6_boundaries_ipv6_no_trailing_newline(self):
        self.assert_fixture("log_boundaries")


class ParseLineTests(unittest.TestCase):
    def setUp(self):
        self.analyzer = LogAnalyzer()

    def test_parse_valid_common_line(self):
        self.assertEqual(
            self.analyzer.parse_line(VALID_LINE),
            {"ip": "127.0.0.1", "path": "/index.html", "status": 200, "bytes": 2326},
        )

    def test_parse_dash_bytes_is_zero(self):
        self.assertEqual(self.analyzer.parse_line(line(size="-"))["bytes"], 0)

    def test_parse_combined_line_with_spaces_in_user_agent(self):
        combined = VALID_LINE + ' "https://example.com/" "Mozilla/5.0 (X11; Linux x86_64)"'
        self.assertEqual(self.analyzer.parse_line(combined)["path"], "/index.html")

    def test_parse_rejects_malformed_lines(self):
        bad = {
            "random text": "this is not a log line",
            "non-numeric status": line(status="abc"),
            "status below 100": line(status="099"),
            "status above 599": line(status=600),
            "missing bytes": VALID_LINE.rsplit(" ", 1)[0],
            "invalid month": VALID_LINE.replace("Oct", "Foo"),
            "no brackets": VALID_LINE.replace("[", "").replace("]", ""),
            "double space": VALID_LINE.replace(" 200 ", "  200 "),
            "non-ASCII digit": line(status="\u0662\u0660\u0660"),  # Arabic-Indic "200"
            "untrimmed trailing newline": VALID_LINE + "\n",  # Python "$" pitfall
        }
        for reason, text in bad.items():
            with self.subTest(reason=reason):
                self.assertIsNone(self.analyzer.parse_line(text))


class AnalyzeTests(unittest.TestCase):
    def setUp(self):
        self.analyzer = LogAnalyzer()

    def test_blank_and_whitespace_lines_are_ignored(self):
        stats = self.analyzer.analyze(["", "   ", "\t\r", line()])
        self.assertEqual(stats["total_requests"], 1)
        self.assertEqual(stats["malformed_lines"], 0)

    def test_status_399_is_not_error_400_is(self):
        stats = self.analyzer.analyze([line(status=399), line(status=400)])
        self.assertEqual(stats["error_count"], 1)
        self.assertEqual(stats["status_counts"]["3xx"], 1)
        self.assertEqual(stats["status_counts"]["4xx"], 1)

    def test_error_rate_rounds_half_away_from_zero(self):
        # 1/32 = 0.03125 is an exact half: spec says 0.0313, while Python's
        # built-in round(0.03125, 4) gives 0.0312 (banker's rounding).
        lines = [line(status=500)] + [line()] * 31
        self.assertEqual(self.analyzer.analyze(lines)["error_rate"], 0.0313)
        self.assertEqual(self.analyzer.analyze([line(status=404)] * 2 + [line()])["error_rate"], 0.6667)

    def test_top_paths_ties_sorted_by_path_and_limited_to_three(self):
        lines = [line(path=p) for p in ["/z", "/b", "/a", "/c", "/z"]]
        self.assertEqual(
            self.analyzer.analyze(lines)["top_paths"],
            [{"path": "/z", "count": 2}, {"path": "/a", "count": 1}, {"path": "/b", "count": 1}],
        )

    def test_visitors_and_paths_are_case_sensitive_exact_strings(self):
        lines = [line(ip="::1"), line(ip="0:0:0:0:0:0:0:1"), line(path="/A"), line(path="/a")]
        stats = self.analyzer.analyze(lines)
        self.assertEqual(stats["unique_visitors"], 3)  # ::1, long form, 1.1.1.1
        self.assertEqual(len(stats["top_paths"]), 3)

    def test_output_key_order_matches_spec(self):
        self.assertEqual(
            list(self.analyzer.analyze([]).keys()),
            ["total_requests", "unique_visitors", "error_count", "error_rate",
             "total_bytes", "status_counts", "top_paths", "malformed_lines"],
        )

    def test_list_and_file_give_same_result(self):
        path = os.path.join(FIXTURES, "log_small.txt")
        with open(path) as f:
            from_list = self.analyzer.analyze(f.read().split("\n"))
        self.assertEqual(from_list, self.analyzer.analyze_file(path))


class CliTests(unittest.TestCase):
    def run_main(self, args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(args)
        return code, out.getvalue(), err.getvalue()

    def test_cli_prints_json_and_exits_0(self):
        code, out, err = self.run_main([os.path.join(FIXTURES, "log_small.txt")])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(json.loads(out)["total_requests"], 10)

    def test_tc7_missing_file_exits_1_with_stderr_only(self):
        code, out, err = self.run_main([os.path.join(FIXTURES, "does_not_exist.txt")])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("does_not_exist.txt", err)

    def test_cli_without_argument_exits_1(self):
        code, out, err = self.run_main([])
        self.assertEqual(code, 1)
        self.assertIn("usage", err)

    def test_cli_as_subprocess(self):
        result = subprocess.run(
            [sys.executable, os.path.join(REFERENCE_DIR, "log_analyzer.py"),
             os.path.join(FIXTURES, "log_boundaries.txt")],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0)
        with open(os.path.join(EXPECTED, "log_boundaries.json")) as f:
            self.assertEqual(json.loads(result.stdout), json.load(f))


if __name__ == "__main__":
    unittest.main()
