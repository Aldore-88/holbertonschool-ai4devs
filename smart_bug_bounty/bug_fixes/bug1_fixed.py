def last_n(items, n):
    """Return the last n items of a list, in their original order."""
    if n <= 0:
        return []
    if n >= len(items):
        return list(items)
    start = len(items) - n  # Fix: was len(items) - n - 1 (returned n + 1 items)
    return items[start:]


def recent_entries(log, count=3):
    """Return the most recent `count` log entries."""
    return last_n(log, count)


if __name__ == "__main__":
    log = ["boot", "login", "open file", "save", "logout"]
    print(recent_entries(log))     # expected: ['open file', 'save', 'logout']
    print(recent_entries(log, 1))  # expected: ['logout']
