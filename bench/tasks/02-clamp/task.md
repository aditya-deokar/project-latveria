# clamp() ignores the lower bound

`clamp(value, low, high)` in `calc.py` keeps a value below the upper bound but
never applies the lower bound.

Expected behavior:

- `clamp(-1, 0, 3)` returns `0`
- `clamp(5, 0, 3)` returns `3`
- `clamp(2, 0, 3)` returns `2`

The test suite in `tests/` has the failing case. Make it pass without changing
the tests.
