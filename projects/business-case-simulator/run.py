# run.py
#
# this is the file you run. it reads the top ranked idea from the use case
# prioritiser, simulates its business case and writes the summary and charts.
# usage  python3 run.py
# add  --idea  followed by an idea id to build the case for a different idea.

import argparse
import os

from model import (
    likely_inputs,
    load_assumptions,
    load_idea,
    recommendation,
    run_simulation,
    simulate_run,
    summarise,
)
from report import draw_drivers, draw_fan, write_results_json, write_summary


def main():
    """run the whole pipeline once."""
    here = os.path.dirname(os.path.abspath(__file__))
    default_ranking = os.path.join(
        here, "..", "ai-use-case-prioritiser", "output", "ranking.csv"
    )
    parser = argparse.ArgumentParser(description="Simulate a business case for an AI idea.")
    parser.add_argument("--ranking", default=default_ranking)
    parser.add_argument("--idea", default=None)
    parser.add_argument("--assumptions", default=os.path.join(here, "assumptions.json"))
    parser.add_argument("--out", default=os.path.join(here, "output"))
    args = parser.parse_args()

    # make the output folder if it is not there yet
    if not os.path.isdir(args.out):
        os.makedirs(args.out)

    assumptions = load_assumptions(args.assumptions)
    idea = load_idea(args.ranking, args.idea)
    drawn, outcomes = run_simulation(idea, assumptions)
    summary = summarise(drawn, outcomes, assumptions)
    base = simulate_run(
        likely_inputs(idea, assumptions),
        assumptions["horizon_months"],
        assumptions["discount_rate_per_year"],
    )
    label = recommendation(summary, assumptions)

    write_summary(idea, summary, base, label, assumptions, os.path.join(args.out, "summary.md"))
    write_results_json(idea, summary, label, os.path.join(args.out, "results.json"))
    draw_fan(idea, summary, assumptions, os.path.join(args.out, "cash_position.png"))
    draw_drivers(idea, summary, os.path.join(args.out, "drivers.png"))

    print("Business case for " + idea["name"])
    print("Recommendation " + label)
    print("Chance of positive value " + str(round(summary["p_positive_npv"] * 100)) + " percent")
    print("Median value " + format(summary["npv_p50"], ".1f") + " million pounds")
    print("Files written to " + args.out)


# only run when this file is started directly
if __name__ == "__main__":
    main()
