/*
 * Tests for to_upper_copy. The target file is compiled with -Dmain=demo_main
 * so its demo main() does not clash with this one (see run_tests.sh).
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

char *to_upper_copy(const char *s);

static int passed, total;

static void check(const char *name, const char *input, const char *expected)
{
	char *out = to_upper_copy(input);

	total++;
	if (out != NULL && strcmp(out, expected) == 0 && strlen(out) == strlen(input))
	{
		printf("PASS  %s\n", name);
		passed++;
	}
	else
		printf("FAIL  %s: got \"%s\", expected \"%s\"\n", name,
		       out ? out : "(null)", expected);
	free(out);
}

int main(void)
{
	check("lower-case word", "alice", "ALICE");
	check("empty string", "", "");
	check("mixed case, digits, punctuation", "Hello, World 42!", "HELLO, WORLD 42!");
	check("already upper-case", "BOB", "BOB");
	check("long string (64 chars)",
	      "abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz0123456789ab",
	      "ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789AB");
	printf("%d/%d passed\n", passed, total);
	return (passed == total ? 0 : 1);
}
