# @Author: Ibrahim Bashir
# @Date: 19 December 2026
# @Version: 1.0.0

import random
import sys
import unittest
from pathlib import Path

# Let the tests find stats.py one folder up.
sys.path.insert(0, str(Path(__file__).parent.parent))

from stats import accuracy, assign_models, bootstrap_gap


class StatsTests(unittest.TestCase):
    def test_assignment_uses_only_the_two_models(self):
        result = assign_models(200, "a", "b", random.Random(1))
        self.assertEqual(set(result), {"a", "b"})
        self.assertEqual(len(result), 200)

    def test_assignment_is_roughly_fair(self):
        result = assign_models(2000, "a", "b", random.Random(2))
        self.assertTrue(900 < result.count("a") < 1100)

    def test_accuracy(self):
        self.assertEqual(accuracy([1, 0, 1, 1]), 0.75)

    def test_identical_groups_give_zero_gap_and_interval_around_zero(self):
        gap, low, high = bootstrap_gap([1, 0, 1, 0, 1], [1, 0, 1, 0, 1], rng=random.Random(3))
        self.assertEqual(gap, 0)
        self.assertLess(low, 0)
        self.assertGreater(high, 0)

    def test_perfect_versus_hopeless_excludes_zero(self):
        gap, low, high = bootstrap_gap([1] * 5, [0] * 5, rng=random.Random(4))
        self.assertEqual((gap, low, high), (1.0, 1.0, 1.0))

    def test_empty_group_is_refused(self):
        with self.assertRaises(ValueError):
            bootstrap_gap([], [1, 0])


if __name__ == "__main__":
    unittest.main()
