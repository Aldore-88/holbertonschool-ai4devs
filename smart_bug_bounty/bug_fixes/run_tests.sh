#!/usr/bin/env bash
# Run every test against the fixed files (default) or the original buggy ones.
#   ./run_tests.sh             -> tests bug_fixes/bugN_fixed.*
#   ./run_tests.sh --original  -> tests bug_snippets/bugN.*  (expected to fail)
# The C test is built with AddressSanitizer so memory errors stop the run.
set -u
cd "$(dirname "$0")"
BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD"' EXIT

if [ "${1:-}" = "--original" ]; then
  target() { echo "../bug_snippets/bug$1.$2"; }
else
  target() { echo "bug$1_fixed.$2"; }
fi

failed=0
for n in 1 2 3 4 5; do
  case $n in 1|4) ext=py ;; 2|5) ext=js ;; 3) ext=c ;; esac
  file="$(target $n $ext)"
  echo "=== bug$n: $file"
  case $ext in
    py) python3 "tests/test_bug$n.py" "$file" ;;
    js) node "tests/test_bug$n.js" "$file" ;;
    c)  gcc -g -Wall -Wextra -fsanitize=address -Dmain=demo_main -c "$file" -o "$BUILD/target.o" &&
        gcc -g -Wall -Wextra -fsanitize=address "tests/test_bug3.c" "$BUILD/target.o" -o "$BUILD/test_bug3" &&
        "$BUILD/test_bug3" 2>&1 | grep -v '^    #\|^  \|^$' | head -15
        test "${PIPESTATUS[0]}" -eq 0 ;;
  esac || failed=$((failed + 1))
  echo
done

echo "Snippets with failures: $failed/5"
exit $((failed > 0))
