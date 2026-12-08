# run.py
#
# this is the file you run. it loads the retailer profile and the idea list,
# scores everything, and writes the ranking, the roadmap and the chart.
# usage  python3 run.py
# you can point it at another profile or idea list with the flags below.

import argparse
import os

from report import draw_matrix, write_ranking_csv, write_roadmap
from scoring import load_profile, load_use_cases, score_use_cases, stability


def main():
    """run the whole pipeline once."""
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description="Rank AI ideas for a retailer.")
    parser.add_argument("--profile", default=os.path.join(here, "retailer_profile.json"))
    parser.add_argument("--cases", default=os.path.join(here, "use_cases.csv"))
    parser.add_argument("--out", default=os.path.join(here, "output"))
    args = parser.parse_args()

    # make the output folder if it is not there yet
    if not os.path.isdir(args.out):
        os.makedirs(args.out)

    profile = load_profile(args.profile)
    rows = load_use_cases(args.cases)
    scored = score_use_cases(profile, rows)
    stable = stability(scored, profile)

    write_ranking_csv(scored, stable, os.path.join(args.out, "ranking.csv"))
    write_roadmap(scored, stable, profile, os.path.join(args.out, "roadmap.md"))
    draw_matrix(scored, profile, os.path.join(args.out, "prioritisation_matrix.png"))

    print("Top five ideas for " + profile["name"])
    # print the five best ideas with their rank, wave and score
    for item in scored[:5]:
        print(
            str(item["rank"]) + "  " + item["id"] + "  " + item["name"]
            + "  (" + item["wave"] + ", priority " + str(round(item["priority_score"], 1)) + ")"
        )
    print("Files written to " + args.out)


# only run when this file is started directly
if __name__ == "__main__":
    main()
