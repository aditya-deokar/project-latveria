def median(values):
    """The middle value of the list."""
    ordered = sorted(values)
    return ordered[len(ordered) // 2]
