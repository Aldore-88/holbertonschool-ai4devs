"""Tests for last_n / recent_entries. Usage: python3 test_bug1.py <file.py>"""
import importlib.util
import sys


def load(path):
    spec = importlib.util.spec_from_file_location("target", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(cases):
    passed = 0
    for name, check in cases:
        try:
            check()
            print(f"PASS  {name}")
            passed += 1
        except Exception as exc:  # AssertionError or a crash both count as failure
            print(f"FAIL  {name}: {type(exc).__name__}: {exc}")
    print(f"{passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


def eq(actual, expected):
    assert actual == expected, f"got {actual!r}, expected {expected!r}"


m = load(sys.argv[1])
LOG = ["boot", "login", "open file", "save", "logout"]

sys.exit(run([
    ("last 3 of 5 (default count)", lambda: eq(m.recent_entries(LOG), ["open file", "save", "logout"])),
    ("last 1", lambda: eq(m.last_n(LOG, 1), ["logout"])),
    ("n = 0 returns []", lambda: eq(m.last_n(LOG, 0), [])),
    ("n > len returns whole list", lambda: eq(m.last_n(LOG, 10), LOG)),
    ("empty list", lambda: eq(m.last_n([], 2), [])),
]))
