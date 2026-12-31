# Bug Descriptions

## bug1.py
- **Language**: Python
- **Bug Type**: Off-by-one / logic error
- **Intended Behavior**: Return the last n items in a list, in their original order (`recent_entries(log)` returns the 3 most recent log entries).
- **Current Issue**: Off-by-one error due to incorrect slicing: the start index is `len(items) - n - 1`, so the function returns n + 1 items.
- **Symptom**: `recent_entries(log)` returns `['login', 'open file', 'save', 'logout']` instead of `['open file', 'save', 'logout']`.

## bug2.js
- **Language**: JavaScript (Node.js)
- **Bug Type**: Asynchronous / race condition
- **Intended Behavior**: Fetch the price of each cart item from an async pricing service and return the cart total rounded to cents.
- **Current Issue**: `Array.prototype.forEach` does not wait for `async` callbacks. The function returns `total` before any price has been fetched and added.
- **Symptom**: Prints `Total: $0` instead of `Total: $6.65`.

## bug3.c
- **Language**: C
- **Bug Type**: Memory safety / heap buffer overflow
- **Intended Behavior**: Return a newly allocated upper-case copy of a string, which the caller frees.
- **Current Issue**: `malloc(len)` leaves no room for the `'\0'` terminator, but the loop (`i <= len`) writes `len + 1` bytes, one byte past the end of the buffer.
- **Symptom**: The output usually looks correct (`ALICE`, `BOB`, `CHARLIE`), so the bug is silent. Compiled with `-fsanitize=address`, it stops with `heap-buffer-overflow ... WRITE of size 1` at line 16.

## bug4.py
- **Language**: Python
- **Bug Type**: Shared mutable state (mutable default argument)
- **Intended Behavior**: Create a user record whose roles are `'viewer'` plus any extra roles passed in, without changing the caller's list.
- **Current Issue**: The default `roles=[]` is created once and shared by every call that omits `roles`, so roles pile up across users. The function also appends to the list the caller passed in.
- **Symptom**: `bob` and `carol` both get `['viewer', 'viewer']` (the same list object), and `admin_roles` becomes `['admin', 'viewer']`.

## bug5.js
- **Language**: JavaScript (Node.js)
- **Bug Type**: Type coercion / sorting logic, plus side effect
- **Intended Behavior**: Return the k highest scores, highest first, without modifying the input array.
- **Current Issue**: `Array.prototype.sort()` with no comparator converts numbers to strings and sorts them alphabetically (`"100" < "25" < "9"`). `sort()` and `reverse()` also work in place, so the caller's array is changed.
- **Symptom**: `topScores(scores, 3)` returns `[9, 87, 42]` instead of `[100, 87, 42]`, and `scores` becomes `[9, 87, 42, 3, 25, 100]`.
