# Fix Validation

Fixes from `../bug_snippets/ai_debug_log.md` were applied to copies of the
snippets (`bugN_fixed.*`). Each fix was validated in two ways:

1. **Automated tests** (`tests/`): 4-5 cases per snippet, covering the demo
   scenario plus edge cases. The same tests were also run against the
   **original** snippets to prove they detect the bug.
2. **Demo output**: each fixed file was run on its own and its output compared
   with the `# expected:` comments.

How to run (Python 3, Node.js, gcc):

```bash
./run_tests.sh             # fixed files    -> all pass
./run_tests.sh --original  # buggy snippets -> failures expected
```

Environment: Python 3.14.4, Node.js v22.22.1, gcc with AddressSanitizer, 2026-12-31.

---

## bug1.py
- Original Issue: Off-by-one (slice started at `len(items) - n - 1`, returning n + 1 items)
- Fix Applied: Adjusted slice to `items[len(items) - n:]` (AI fix used as is)
- Test Results: All 5 test cases passed
  - Cases: last 3 of 5, last 1, `n = 0`, `n > len`, empty list
  - Against original: 3/5 (fails "last 3" and "last 1"; the edge cases pass because the guards were already correct)
  - Demo output: `['open file', 'save', 'logout']`, `['logout']` ✔

## bug2.js
- Original Issue: Async race: `forEach` does not await `async` callbacks, so the total was returned as `0` before any price arrived
- Fix Applied: `await Promise.all(...)` to fetch all prices in parallel, then sum with `reduce` (AI fix used as is)
- Test Results: All 4 test cases passed
  - Cases: demo cart (6.65), empty cart, single item with quantity, rounding to cents (`1.2 * 3` → 3.6)
  - Against original: 1/4 (only the empty cart passes, because its correct answer is also `0`)
  - Demo output: `Total: $6.65` ✔

## bug3.c
- Original Issue: Heap buffer overflow: `malloc(len)` had no room for the `'\0'` terminator, which was written one byte past the buffer
- Fix Applied: `malloc(len + 1)`. Manual adjustment: `main` now stops instead of passing `NULL` to `printf` if the allocation fails
- Test Results: All 5 test cases passed, with no AddressSanitizer errors
  - Cases: lower-case word, empty string, mixed case/digits/punctuation, already upper-case, 64-character string
  - Against original **with** AddressSanitizer: aborted on the first case with `heap-buffer-overflow ... WRITE of size 1` at `bug3.c:16`
  - Against original **without** AddressSanitizer: 5/5 passed. The bug is silent, so normal tests can't catch it and a memory checker is required
  - Demo output (built with `-Wall -Wextra -Werror -fsanitize=address`): `ALICE`, `BOB`, `CHARLIE` ✔

## bug4.py
- Original Issue: Mutable default argument: `roles=[]` was shared between calls, and the caller's list was modified
- Fix Applied: Default `roles=None`, build a new list with `list(roles)` on every call (AI fix used as is)
- Test Results: All 5 test cases passed
  - Cases: single user without roles, two users without roles are independent, extra roles kept, caller's list not modified, tuple of roles accepted
  - Against original: 2/5. "Single user" passes only because it runs first, while the shared list is still empty. Then the list grows to `['viewer', 'viewer', 'viewer']`, `admin_roles` is modified, and a tuple crashes with `AttributeError`
  - Demo output: alice `['admin', 'viewer']`, bob `['viewer']`, carol `['viewer']`, `admin_roles` unchanged ✔

## bug5.js
- Original Issue: Default `sort()` sorts numbers as strings, and `sort()`/`reverse()` modified the input array
- Fix Applied: Sort a copy with a numeric comparator: `[...scores].sort((a, b) => b - a).slice(0, k)` (AI fix used as is)
- Test Results: All 5 test cases passed
  - Cases: demo top 3, input not modified, `k` larger than array, negatives and duplicates, `k = 0`
  - Against original: 2/5. "Negatives and duplicates" passes by coincidence: the alphabetical order of those values happens to match the numeric order
  - Demo output: `Top 3: [ 100, 87, 42 ]`, original array unchanged ✔

---

## Summary

| Snippet | Fixed version | Original version | Manual adjustment |
|---------|---------------|------------------|-------------------|
| bug1.py | 5/5 ✔ | 3/5 | None |
| bug2.js | 4/4 ✔ | 1/4 | None |
| bug3.c  | 5/5 ✔ (ASan clean) | ASan abort (5/5 without ASan) | NULL check in `main` |
| bug4.py | 5/5 ✔ | 2/5 | None |
| bug5.js | 5/5 ✔ | 2/5 | None |

**Observations**
- All five AI-suggested fixes were correct. Only `bug3.c` needed a small extra change.
- Several original snippets passed some edge-case tests by coincidence (empty cart = 0,
  test order, alphabetical order matching numeric order). A test suite of only edge cases
  would have missed these bugs. Each snippet needs a test of its main scenario.
- Memory bugs in C need a tool such as AddressSanitizer or Valgrind. The output alone
  looked correct.
