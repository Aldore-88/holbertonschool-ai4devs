# AI Debug Log

- **AI tool**: Claude Opus 5.5 (Claude Code), 2026-12-31
- **Prompt used for each snippet**:
  > "This code throws an error / doesn't behave as expected. Can you identify and explain the issue and how to fix it?"
- **Note**: the same AI session that wrote the snippets also analysed them, so this was not a blind test.
  Each suggested fix was applied to a scratch copy and run against the demo's expected output.

---

## bug1.py
**AI Explanation**: The slice `items[len(items) - n - 1:]` includes one extra item. To keep the last n items, the slice must start at index `len(items) - n`; subtracting another 1 moves the start one position left, so n + 1 items are returned (`['login', 'open file', 'save', 'logout']` for n = 3). The guards for `n <= 0` and `n >= len(items)` are correct and should stay: without the first one, `items[-0:]` would return the whole list.  
**Suggested Fix**: Use `items[len(items) - n:]`.
```python
start = len(items) - n
return items[start:]
```
**Confidence**: High. Plain index arithmetic; the fixed version returns `['open file', 'save', 'logout']` and `['logout']`.

## bug2.js
**AI Explanation**: `Array.prototype.forEach` ignores the promise returned by an `async` callback. `cartTotal` starts the three `getPrice` calls, then goes straight to `return` while `total` is still `0`. The additions happen about 10 ms later, after the result has already been returned. No error is thrown, so the bug is silent.  
**Suggested Fix**: Wait for all prices before summing. `Promise.all` fetches them in parallel (a `for...of` loop with `await` also works, but fetches one at a time).
```js
async function cartTotal(cart) {
  const prices = await Promise.all(cart.map((item) => getPrice(item.id)));
  const total = cart.reduce((sum, item, i) => sum + prices[i] * item.qty, 0);
  return Math.round(total * 100) / 100;
}
```
**Confidence**: High. Well-known JavaScript pitfall; the fixed version prints `Total: $6.65`.

## bug3.c
**AI Explanation**: `malloc(len)` allocates only enough bytes for the characters, not for the `'\0'` terminator. The loop runs `i <= len`, so it copies `len + 1` bytes and writes the terminator one byte past the end of the heap buffer. This is undefined behaviour: the program usually prints the right output because the allocator rounds sizes up, which hides the bug. It can corrupt heap metadata or crash elsewhere. AddressSanitizer reports `heap-buffer-overflow ... WRITE of size 1` at line 16. The `i <= len` loop is correct (it copies the terminator); the allocation is what's wrong.  
**Suggested Fix**: Allocate room for the terminator.
```c
char *copy = malloc(len + 1);
```
**Confidence**: High. Classic C error; the fixed version runs clean under `-fsanitize=address`.

## bug4.py
**AI Explanation**: Python evaluates default arguments once, when the function is defined. Every call to `create_user` without `roles` gets the same list object and appends `'viewer'` to it again. That's why `bob` and `carol` both show `['viewer', 'viewer']`: they share that list. A second problem: when a list is passed in, the function modifies the caller's list (`admin_roles` becomes `['admin', 'viewer']`).  
**Suggested Fix**: Use `None` as the default and always build a new list.
```python
def create_user(name, roles=None):
    roles = list(roles) if roles is not None else []
    roles.append("viewer")
    return {"name": name, "roles": roles}
```
**Confidence**: High. Common Python pitfall; the fixed version prints the expected roles for all three users and leaves `admin_roles` as `['admin']`.

## bug5.js
**AI Explanation**: `Array.prototype.sort()` without a comparator converts the numbers to strings and sorts them by UTF-16 code units, so `"100" < "25" < "3" < "42" < "87" < "9"`. Reversing that gives `[9, 87, 42, ...]`, not the highest scores. Also, `sort()` and `reverse()` both modify the array in place, so the caller's `scores` array is changed, which the doc comment forbids.  
**Suggested Fix**: Sort a copy with a numeric, descending comparator (or use `scores.toSorted((a, b) => b - a)` in Node 20+).
```js
function topScores(scores, k) {
  return [...scores].sort((a, b) => b - a).slice(0, k);
}
```
**Confidence**: High. Documented JavaScript behaviour; the fixed version returns `[100, 87, 42]` and leaves the original array unchanged.
