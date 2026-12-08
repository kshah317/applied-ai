# tests.py
#
# small checks that keep the model honest.
# run them with  python3 -m unittest tests.py -v

import os
import random
import unittest

from model import (
    draw_inputs,
    likely_inputs,
    load_assumptions,
    load_idea,
    percentile,
    rank_correlation,
    ranks,
    recommendation,
    run_simulation,
    simulate_run,
    summarise,
)

HERE = os.path.dirname(os.path.abspath(__file__))
RANKING = os.path.join(HERE, "..", "ai-use-case-prioritiser", "output", "ranking.csv")


def fresh_inputs():
    """load the real assumptions and the top ranked idea."""
    assumptions = load_assumptions(os.path.join(HERE, "assumptions.json"))
    assumptions["runs"] = 500
    idea = load_idea(RANKING)
    return idea, assumptions


class ModelTests(unittest.TestCase):
    def test_simple_case_matches_hand_arithmetic(self):
        # one month build, then 1.0 of benefit a month with no running cost and no discounting
        inputs = {
            "annual_benefit_gbp_m": 12.0,
            "realisation_share": 1.0,
            "build_cost_gbp_m": 1.2,
            "change_cost_gbp_m": 0.0,
            "team_cost_gbp_m_per_year": 0.0,
            "months_to_go_live": 1,
            "ramp_months": 1,
        }
        result = simulate_run(inputs, 36, 0.0)
        # build month loses 1.2, then 35 months earn 1.0 each
        self.assertAlmostEqual(result["npv"], 35 * 1.0 - 1.2, places=6)
        # the running total is -1.2, -0.2, then positive in month 3
        self.assertEqual(result["payback"], 3)

    def test_no_benefit_means_no_payback(self):
        inputs = {
            "annual_benefit_gbp_m": 0.0,
            "realisation_share": 1.0,
            "build_cost_gbp_m": 1.0,
            "change_cost_gbp_m": 0.0,
            "team_cost_gbp_m_per_year": 0.5,
            "months_to_go_live": 2,
            "ramp_months": 3,
        }
        result = simulate_run(inputs, 36, 0.1)
        self.assertIsNone(result["payback"])
        self.assertLess(result["npv"], 0)

    def test_discounting_lowers_value(self):
        idea, assumptions = fresh_inputs()
        inputs = likely_inputs(idea, assumptions)
        without = simulate_run(inputs, 36, 0.0)["npv"]
        with_rate = simulate_run(inputs, 36, 0.10)["npv"]
        self.assertLess(with_rate, without)

    def test_draws_stay_inside_their_ranges(self):
        idea, assumptions = fresh_inputs()
        rng = random.Random(3)
        # draw many sets and check the bounded ones
        for _ in range(500):
            drawn = draw_inputs(rng, idea, assumptions)
            low, _, high = assumptions["realisation_share"]
            self.assertGreaterEqual(drawn["realisation_share"], low)
            self.assertLessEqual(drawn["realisation_share"], high)
            self.assertGreaterEqual(drawn["annual_benefit_gbp_m"], idea["value_low_gbp_m"])
            self.assertLessEqual(drawn["annual_benefit_gbp_m"], idea["value_high_gbp_m"])

    def test_percentile_and_ranks(self):
        self.assertEqual(percentile([1, 2, 3, 4, 5], 0.5), 3)
        self.assertEqual(percentile([1, 2, 3, 4], 0.5), 2.5)
        self.assertEqual(ranks([10, 30, 20]), [1.0, 3.0, 2.0])
        # tied values share the average rank
        self.assertEqual(ranks([5, 5, 9]), [1.5, 1.5, 3.0])

    def test_rank_correlation_extremes(self):
        self.assertAlmostEqual(rank_correlation([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertAlmostEqual(rank_correlation([1, 2, 3, 4], [40, 30, 20, 10]), -1.0)
        self.assertEqual(rank_correlation([1, 1, 1], [1, 2, 3]), 0.0)

    def test_simulation_is_repeatable(self):
        idea, assumptions = fresh_inputs()
        first = summarise(*run_simulation(idea, assumptions), assumptions)
        second = summarise(*run_simulation(idea, assumptions), assumptions)
        self.assertEqual(first["npv_p50"], second["npv_p50"])
        self.assertEqual(first["p_positive_npv"], second["p_positive_npv"])

    def test_payback_chances_never_fall_as_the_window_grows(self):
        idea, assumptions = fresh_inputs()
        summary = summarise(*run_simulation(idea, assumptions), assumptions)
        self.assertLessEqual(summary["p_payback_12"], summary["p_payback_18"])
        self.assertLessEqual(summary["p_payback_18"], summary["p_payback_24"])
        self.assertLessEqual(summary["p_payback_24"], summary["p_payback_36"])

    def test_benefit_is_the_strongest_positive_driver(self):
        idea, assumptions = fresh_inputs()
        summary = summarise(*run_simulation(idea, assumptions), assumptions)
        # more benefit captured must raise value
        self.assertGreater(summary["drivers"]["realisation_share"], 0)
        # a bigger build cost must lower value
        self.assertLess(summary["drivers"]["build_cost_gbp_m"], 0)

    def test_decision_rules(self):
        _, assumptions = fresh_inputs()
        strong = {"p_positive_npv": 0.95, "p_payback_24": 0.8}
        middle = {"p_positive_npv": 0.8, "p_payback_24": 0.4}
        weak = {"p_positive_npv": 0.5, "p_payback_24": 0.1}
        self.assertEqual(recommendation(strong, assumptions), "Proceed")
        self.assertEqual(recommendation(middle, assumptions), "Proceed with conditions")
        self.assertEqual(recommendation(weak, assumptions), "Hold")

    def test_unknown_idea_is_rejected(self):
        with self.assertRaises(ValueError):
            load_idea(RANKING, "UC99")

    def test_top_idea_is_rank_one(self):
        idea = load_idea(RANKING)
        self.assertEqual(idea["id"], "UC02")


# only run when this file is started directly
if __name__ == "__main__":
    unittest.main()
