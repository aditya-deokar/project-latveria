import unittest

from calc import median


class HiddenMedianTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(median([]), 0)

    def test_odd_unsorted(self):
        self.assertEqual(median([9, -1, 4]), 4)

    def test_even(self):
        self.assertEqual(median([4, 1, 3, 2]), 2.5)

    def test_single(self):
        self.assertEqual(median([7]), 7)

    def test_duplicates(self):
        self.assertEqual(median([2, 2, 9]), 2)

    def test_does_not_mutate(self):
        values = [3, 1, 2]
        median(values)
        self.assertEqual(values, [3, 1, 2])


if __name__ == "__main__":
    unittest.main()
