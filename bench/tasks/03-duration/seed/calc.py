def parse_duration(text):
    """'1h30m' -> 5400 seconds."""
    total = 0
    for part in text.split("h"):
        total += int(part) * 3600
    return total
