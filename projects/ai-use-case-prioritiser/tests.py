# tests.py
#
# small checks that keep the scoring honest.
# run them with  python3 -m unittest tests.py -v

import copy
import os
import unittest

from scoring import (
    clamp,
    load_profile,
    load_use_cases,
    quadrant_name,
    rank_scale,
    score_use_cases,
    stability,
)

HERE = os.path.dirname(os.path.abspath(__file__))


def fresh_inputs():
    """load the real profile and ideas so each test starts clean."""
    profile = load_profile(os.path.join(HERE, "retailer_profile.json"))
    rows = load_use_cases(os.path.join(HERE, "use_cases.csv"))
    return profile, rows


class ScoringTests(unittest.TestCase):
    def test_clamp_keeps_numbers_in_range(self):
        self.assertEqual(clamp(-5), 0)
        self.assertEqual(clamp(140), 100)
        self.assertEqual(clamp(37), 37)

    def test_rank_scale_runs_from_zero_to_hundred(self):
        scores = rank_scale([3, 9, 1, 5])
        self.assertEqual(min(scores), 0)
        self.assertEqual(max(scores), 100)

    def test_rank_scale_shares_the_spot_on_ties(self):
        scores = rank_scale([1, 2, 2, 3])
        self.assertEqual(scores[1], scores[2])

    def test_quadrants_follow_the_cutoff(self):
        self.assertEqual(quadrant_name(80, 80, 50), "Do first")
        self.assertEqual(quadrant_name(80, 20, 50), "Build toward")
        self.assertEqual(quadrant_name(20, 80, 50), "Quick win")
        self.assertEqual(quadrant_name(20, 20, 50), "Park")
        # a score exactly on the cutoff does not count as high
        self.assertEqual(quadrant_name(50, 80, 50), "Quick win")

    def test_every_idea_gets_a_rank_and_scores_stay_in_range(self):
        profile, rows = fresh_inputs()
        scored = score_use_cases(profile, rows)
        self.assertEqual(len(scored), len(rows))
        self.assertEqual([i["rank"] for i in scored], list(range(1, len(rows) + 1)))
        # check each score sits between 0 and 100
        for item in scored:
            # each score must stay inside the range
            for key in ["value_score", "feasibility_score", "safety_score", "priority_score"]:
                self.assertGreaterEqual(item[key], 0)
                self.assertLessEqual(item[key], 100)

    def test_better_data_lifts_feasibility(self):
        profile, rows = fresh_inputs()
        before = {i["id"]: i for i in score_use_cases(profile, rows)}
        better = copy.deepcopy(profile)
        better["data_maturity_1_to_5"]["store_sensors"] = 5
        after = {i["id"]: i for i in score_use_cases(better, rows)}
        # the shrink idea relies on store sensor data
        self.assertGreater(after["UC10"]["feasibility_score"], before["UC10"]["feasibility_score"])
        # an idea on a different data area should not move
        self.assertEqual(after["UC02"]["feasibility_score"], before["UC02"]["feasibility_score"])

    def test_bigger_cost_base_lifts_value(self):
        profile, rows = fresh_inputs()
        before = {i["id"]: i for i in score_use_cases(profile, rows)}
        bigger = copy.deepcopy(profile)
        bigger["bases_gbp_m"]["markdown_cost"] = 300
        after = {i["id"]: i for i in score_use_cases(bigger, rows)}
        self.assertGreater(after["UC02"]["value_mid_gbp_m"], before["UC02"]["value_mid_gbp_m"])

    def test_unknown_driver_is_rejected(self):
        profile, rows = fresh_inputs()
        rows[0]["driver"] = "not_a_real_driver"
        with self.assertRaises(ValueError):
            score_use_cases(profile, rows)

    def test_stability_is_repeatable_and_sensible(self):
        profile, rows = fresh_inputs()
        scored = score_use_cases(profile, rows)
        first = stability(scored, profile)
        second = stability(scored, profile)
        self.assertEqual(first, second)
        # the top five shares across all ideas must add up to five
        total = sum(v["top_share"] for v in first.values())
        self.assertAlmostEqual(total, 5.0, places=6)


# only run when this file is started directly
if __name__ == "__main__":
    unittest.main()
