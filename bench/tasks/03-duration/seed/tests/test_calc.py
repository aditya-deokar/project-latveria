import unittest

from calc import parse_duration


class DurationTest(unittest.TestCase):
    def test_hours(self):
        self.assertEqual(parse_duration("1h"), 3600)

    def test_minutes(self):
        self.assertEqual(parse_duration("30m"), 1800)


if __name__ == "__main__":
    unittest.main()
