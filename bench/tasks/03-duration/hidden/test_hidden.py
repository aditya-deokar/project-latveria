import unittest

from calc import parse_duration


class HiddenDurationTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(parse_duration(""), 0)

    def test_minutes(self):
        self.assertEqual(parse_duration("45m"), 2700)

    def test_hours(self):
        self.assertEqual(parse_duration("2h"), 7200)

    def test_seconds(self):
        self.assertEqual(parse_duration("90s"), 90)

    def test_mixed(self):
        self.assertEqual(parse_duration("1h2m3s"), 3723)

    def test_any_order(self):
        self.assertEqual(parse_duration("3s2m1h"), 3723)

    def test_invalid(self):
        for text in ("abc", "h", "1x"):
            with self.assertRaises(ValueError):
                parse_duration(text)


if __name__ == "__main__":
    unittest.main()
