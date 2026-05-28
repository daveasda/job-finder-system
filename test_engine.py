import math
import unittest
from datetime import date, timedelta

from engine import calculate_trust_score


class TestTrustScore(unittest.TestCase):
    def test_beginner_six_months_inactive_has_lower_score(self):
        base_score = 40
        current_date = date(2026, 5, 28)
        last_activity_date = current_date - timedelta(days=180)  # ~6 months

        score = calculate_trust_score(
            base_score=base_score,
            last_activity_date=last_activity_date,
            current_date=current_date,
        )

        expected = round(base_score * math.exp(-0.04 * 6), 2)
        self.assertAlmostEqual(score, expected, places=2)
        self.assertLess(score, base_score)


if __name__ == "__main__":
    unittest.main()
