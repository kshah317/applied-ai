# scoring.py
#
# this file holds all the maths for the prioritiser.
# it reads the retailer profile and the list of ai ideas, then gives each idea
# a value score, a feasibility score, a safety score and one overall priority.
# it also places each idea in a 2x2 box and tests how stable the ranking is
# when the weights change. no ai model is used here on purpose.
# every step is plain arithmetic so anyone can check it by hand.

import csv
import json
import random


def load_profile(path):
    """read the retailer profile from a json file."""
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def load_use_cases(path):
    """read the ai ideas from a csv file and turn number columns into numbers."""
    number_columns = [
        "impact_low_pct",
        "impact_high_pct",
        "build_cost_gbp_m",
        "complexity_1_to_5",
        "risk_1_to_5",
        "months_to_value",
    ]
    rows = []
    with open(path, newline="", encoding="utf-8") as handle:
        # go through each csv row one at a time
        for row in csv.DictReader(handle):
            # convert every number column from text to a float
            for column in number_columns:
                row[column] = float(row[column])
            rows.append(row)
    return rows


def clamp(value, low=0.0, high=100.0):
    """keep a number between low and high."""
    return max(low, min(high, value))


def rank_scale(values):
    """turn a list of numbers into 0 to 100 scores based on where each one ranks.

    the smallest becomes 0 and the largest 100. ties share the average spot.
    ranking is used instead of stretching so one huge number cannot squash the rest.
    """
    count = len(values)
    # a single idea has nothing to compare against, so give it the middle
    if count == 1:
        return [50.0]
    ordered = sorted(values)
    scores = []
    # find where each value sits in the sorted list
    for value in values:
        first = ordered.index(value)
        last = count - 1 - ordered[::-1].index(value)
        scores.append(((first + last) / 2) / (count - 1) * 100)
    return scores


def quadrant_name(value_score, feasibility_score, cutoff):
    """place an idea in the 2x2 box. an idea must score above the cutoff to count as high."""
    high_value = value_score > cutoff
    high_feasibility = feasibility_score > cutoff
    # high on both means start here
    if high_value and high_feasibility:
        return "Do first"
    # valuable but hard means the groundwork has to come first
    if high_value:
        return "Build toward"
    # easy but small means a nice extra
    if high_feasibility:
        return "Quick win"
    return "Park"


def wave_name(quadrant):
    """turn a 2x2 box into a rollout wave."""
    waves = {
        "Do first": "Wave 1",
        "Quick win": "Wave 2",
        "Build toward": "Wave 3",
        "Park": "Parked",
    }
    return waves[quadrant]


def blocker_note(row, profile):
    """say in plain words what is holding an idea back, if anything."""
    maturity = profile["data_maturity_1_to_5"][row["data_domain"]]
    # weak data is the first thing to flag
    if maturity <= 2:
        return "Data in this area is weak, rated " + str(maturity) + " out of 5"
    # a very hard build is the next thing to flag
    if row["complexity_1_to_5"] >= 4:
        return "Hard to build"
    # a high risk idea needs extra care
    if row["risk_1_to_5"] >= 4:
        return "High legal or brand risk"
    return ""


def priority_score(value, feasibility, safety, weights):
    """blend the three scores using the weights."""
    return (
        weights["value"] * value
        + weights["feasibility"] * feasibility
        + weights["risk"] * safety
    )


def score_use_cases(profile, rows):
    """score every idea and return them sorted from best to worst."""
    bases = profile["bases_gbp_m"]
    maturity_table = profile["data_maturity_1_to_5"]
    fw = profile["feasibility_weights"]
    speed_low, speed_high = profile["speed_range_months"]
    cutoff = profile["quadrant_cutoff"]

    # first work out the money value of each idea from the retailer's own numbers
    midpoints = []
    scored = []
    # loop over each idea
    for row in rows:
        # stop early if the idea points at a number the profile does not have
        if row["driver"] not in bases:
            raise ValueError("Unknown driver " + row["driver"] + " for " + row["id"])
        # stop early if the idea points at a data area the profile does not rate
        if row["data_domain"] not in maturity_table:
            raise ValueError("Unknown data domain " + row["data_domain"] + " for " + row["id"])
        base = bases[row["driver"]]
        low_value = base * row["impact_low_pct"] / 100
        high_value = base * row["impact_high_pct"] / 100
        midpoint = (low_value + high_value) / 2
        midpoints.append(midpoint)
        scored.append(
            {
                "id": row["id"],
                "name": row["name"],
                "function": row["function"],
                "description": row["description"],
                "data_domain": row["data_domain"],
                "value_low_gbp_m": low_value,
                "value_high_gbp_m": high_value,
                "value_mid_gbp_m": midpoint,
                "build_cost_gbp_m": row["build_cost_gbp_m"],
                "months_to_value": row["months_to_value"],
                "payback_months": 12 * row["build_cost_gbp_m"] / midpoint,
                "risk_1_to_5": row["risk_1_to_5"],
                "complexity_1_to_5": row["complexity_1_to_5"],
                "_row": row,
            }
        )

    # value score shows where each idea's midpoint value ranks in the list
    value_scores = rank_scale(midpoints)

    # loop again to add the feasibility, safety, priority and box
    for item, value_score in zip(scored, value_scores):
        row = item.pop("_row")
        data_score = (maturity_table[row["data_domain"]] - 1) / 4 * 100
        complexity_score = (5 - row["complexity_1_to_5"]) / 4 * 100
        speed_score = clamp(
            (speed_high - row["months_to_value"]) / (speed_high - speed_low) * 100
        )
        feasibility = (
            fw["data"] * data_score
            + fw["complexity"] * complexity_score
            + fw["speed"] * speed_score
        )
        safety = (5 - row["risk_1_to_5"]) / 4 * 100
        item["value_score"] = value_score
        item["data_score"] = data_score
        item["feasibility_score"] = feasibility
        item["safety_score"] = safety
        item["priority_score"] = priority_score(
            value_score, feasibility, safety, profile["weights"]
        )
        item["quadrant"] = quadrant_name(value_score, feasibility, cutoff)
        item["wave"] = wave_name(item["quadrant"])
        item["blocker"] = blocker_note(row, profile)

    scored.sort(key=lambda item: item["priority_score"], reverse=True)
    # add the rank once the list is sorted
    for position, item in enumerate(scored, start=1):
        item["rank"] = position
    return scored


def random_weights(base_weights, rng, strength=20):
    """draw one new set of weights that stays near the base weights.

    the draw uses gamma numbers, which is a standard way to get random
    weights that add up to one. a higher strength keeps them closer to the base.
    """
    names = list(base_weights)
    draws = [rng.gammavariate(strength * base_weights[n], 1) for n in names]
    total = sum(draws)
    return {n: d / total for n, d in zip(names, draws)}


def stability(scored, profile, top_n=5):
    """see how often each idea lands in the top n when the weights are shaken.

    returns a dict from idea id to the share of runs in the top n, plus the
    best and worst rank it reached.
    """
    runs = profile["sensitivity_runs"]
    rng = random.Random(profile["sensitivity_seed"])
    ids = [item["id"] for item in scored]
    top_counts = {i: 0 for i in ids}
    best_rank = {i: len(ids) for i in ids}
    worst_rank = {i: 1 for i in ids}

    # repeat the ranking once for every random set of weights
    for _ in range(runs):
        weights = random_weights(profile["weights"], rng)
        ordered = sorted(
            scored,
            key=lambda item: priority_score(
                item["value_score"], item["feasibility_score"], item["safety_score"], weights
            ),
            reverse=True,
        )
        # note where each idea landed in this run
        for position, item in enumerate(ordered, start=1):
            identifier = item["id"]
            # count it if it made the top group
            if position <= top_n:
                top_counts[identifier] += 1
            best_rank[identifier] = min(best_rank[identifier], position)
            worst_rank[identifier] = max(worst_rank[identifier], position)

    return {
        i: {
            "top_share": top_counts[i] / runs,
            "best_rank": best_rank[i],
            "worst_rank": worst_rank[i],
        }
        for i in ids
    }
