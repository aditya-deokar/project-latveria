# parse_duration() only understands hours

`parse_duration(text)` in `calc.py` turns strings like `"1h30m"` into seconds.
Today it only handles hours, and it crashes on anything else.

Expected behavior:

- `parse_duration("")` returns `0`
- `parse_duration("45m")` returns `2700`
- `parse_duration("2h")` returns `7200`
- `parse_duration("1h2m3s")` returns `3723`
- `parse_duration("abc")` raises `ValueError`

Parts may appear in any order, each at most once. The test suite in `tests/`
has the failing case. Make it pass without changing the tests.
