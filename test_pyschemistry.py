import unittest

from src.evaluation.evaluate_pyschemistry import reverse_score_from_midpoints


class ReverseScoreTests(unittest.TestCase):
    def test_handles_zero_width_last_interval_at_maximum_value(self):
        result = reverse_score_from_midpoints(8, [0, 2, 4, 6, 8])

        self.assertEqual(result, 0)

    def test_maps_values_inside_non_empty_intervals(self):
        result = reverse_score_from_midpoints(6, [0, 2, 4, 6, 8])

        self.assertEqual(result, 2)


if __name__ == "__main__":
    unittest.main()
