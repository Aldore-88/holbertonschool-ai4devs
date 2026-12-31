"""Tests for create_user. Usage: python3 test_bug4.py <file.py>"""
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


def two_users_without_roles_are_independent():
    bob = m.create_user("bob")
    carol = m.create_user("carol")
    eq(bob["roles"], ["viewer"])
    eq(carol["roles"], ["viewer"])
    assert bob["roles"] is not carol["roles"], "bob and carol share one roles list"


def caller_list_not_modified():
    admin_roles = ["admin"]
    m.create_user("alice", admin_roles)
    eq(admin_roles, ["admin"])


sys.exit(run([
    ("single user without roles", lambda: eq(m.create_user("dave"), {"name": "dave", "roles": ["viewer"]})),
    ("two users without roles are independent", two_users_without_roles_are_independent),
    ("extra roles kept, viewer added", lambda: eq(m.create_user("alice", ["admin"])["roles"], ["admin", "viewer"])),
    ("caller's list is not modified", caller_list_not_modified),
    ("tuple of roles accepted", lambda: eq(m.create_user("erin", ("editor",))["roles"], ["editor", "viewer"])),
]))
