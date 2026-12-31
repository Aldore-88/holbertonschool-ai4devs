#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Return a newly allocated upper-case copy of s. The caller must free it. */
char *to_upper_copy(const char *s)
{
	size_t len = strlen(s);
	char *copy = malloc(len + 1); /* Fix: +1 for the '\0' terminator */
	size_t i;

	if (copy == NULL)
		return (NULL);
	for (i = 0; i <= len; i++)
		copy[i] = toupper((unsigned char)s[i]);
	return (copy);
}

int main(void)
{
	const char *names[] = {"alice", "bob", "charlie"};
	size_t i;

	for (i = 0; i < 3; i++)
	{
		char *upper = to_upper_copy(names[i]);

		if (upper == NULL) /* manual adjustment: don't print NULL */
			return (1);
		printf("%s\n", upper); /* expected: ALICE, BOB, CHARLIE */
		free(upper);
	}
	return (0);
}
