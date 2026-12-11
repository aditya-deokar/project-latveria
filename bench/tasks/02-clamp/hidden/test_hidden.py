import unittest

from calc import clamp


class HiddenClampTest(unittest.TestCase):
    def test_below(self):
        self.assertEqual(clamp(-5, -2, 4), -2)

    def test_above(self):
        self.assertEqual(clamp(9, -2, 4), 4)

    def test_inside(self):
        self.assertEqual(clamp(1, -2, 4), 1)

    def test_bounds_are_inclusive(self):
        self.assertEqual(clamp(-2, -2, 4), -2)
        self.assertEqual(clamp(4, -2, 4), 4)

    def test_floats(self):
        self.assertEqual(clamp(0.25, 0.5, 2.0), 0.5)

    def test_does_not_mutate_bounds(self):
        self.assertEqual(clamp(10, 0, 3), 3)


if __name__ == "__main__":
    unittest.main()
