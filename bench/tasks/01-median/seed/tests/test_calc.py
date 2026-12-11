import unittest

from calc import median


class MedianTest(unittest.TestCase):
    def test_odd(self):
        self.assertEqual(median([3, 1, 2]), 2)

    def test_empty(self):
        self.assertEqual(median([]), 0)

    def test_even(self):
        self.assertEqual(median([1, 3, 2, 4]), 2.5)


if __name__ == "__main__":
    unittest.main()
