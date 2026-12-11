# median() is wrong for empty and even lists

`median(values)` in `calc.py` returns the wrong answer for an empty list and for
an even number of values, and it has no tests for those cases.

Expected behavior:

- `median([])` returns `0`
- `median([3, 1, 2])` returns `2`
- `median([1, 3, 2, 4])` returns `2.5` (the mean of the two middle values)

The test suite in `tests/` already has the failing cases. Make it pass without
changing the tests.
