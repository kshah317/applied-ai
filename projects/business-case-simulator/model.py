# model.py
#
# this file holds the business case model.
# it takes one ai idea from the prioritiser, then plays out its first three
# years month by month. costs and benefits are not single numbers. each one is
# a range, so the model runs the future ten thousand times with different draws
# and reports how likely each outcome is. no ai model is used here.
# every step is plain arithmetic so a finance team can follow it.

import csv
import json
import math
import random


def load_assumptions(path):
    """read the planning assumptions from a json file."""
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def load_idea(ranking_path, idea_id=None):
    """read one idea from the prioritiser ranking file.

    with no idea id given, the idea ranked first is used.
    """
    with open(ranking_path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    # pick the top ranked idea unless a specific one was asked for
    if idea_id is None:
        chosen = min(rows, key=lambda row: int(row["rank"]))
    else:
        matches = [row for row in rows if row["id"] == idea_id]
        # stop with a clear message if the id is not in the file
        if not matches:
            raise ValueError("Idea " + idea_id + " is not in the ranking file")
        chosen = matches[0]
    return {
        "id": chosen["id"],
        "name": chosen["name"],
        "value_low_gbp_m": float(chosen["value_low_gbp_m"]),
        "value_high_gbp_m": float(chosen["value_high_gbp_m"]),
        "build_cost_gbp_m": float(chosen["build_cost_gbp_m"]),
        "months_to_value": float(chosen["months_to_value"]),
    }


def triangular(rng, spec):
    """draw one number from a low, most likely, high range."""
    low, likely, high = spec
    return rng.triangular(low, high, likely)


def draw_inputs(rng, idea, assumptions):
    """draw one possible set of inputs for the idea."""
    middle = (idea["value_low_gbp_m"] + idea["value_high_gbp_m"]) / 2
    build_cost = idea["build_cost_gbp_m"] * triangular(rng, assumptions["cost_multiplier"])
    return {
        "annual_benefit_gbp_m": rng.triangular(
            idea["value_low_gbp_m"], idea["value_high_gbp_m"], middle
        ),
        "realisation_share": triangular(rng, assumptions["realisation_share"]),
        "build_cost_gbp_m": build_cost,
        "change_cost_gbp_m": build_cost * triangular(rng, assumptions["change_cost_share_of_build"]),
        "team_cost_gbp_m_per_year": triangular(rng, assumptions["team_cost_gbp_m_per_year"]),
        "months_to_go_live": idea["months_to_value"] * triangular(rng, assumptions["delay_multiplier"]),
        "ramp_months": triangular(rng, assumptions["ramp_months"]),
    }


def likely_inputs(idea, assumptions):
    """build the base case where every input takes its most likely value."""
    return {
        "annual_benefit_gbp_m": (idea["value_low_gbp_m"] + idea["value_high_gbp_m"]) / 2,
        "realisation_share": assumptions["realisation_share"][1],
        "build_cost_gbp_m": idea["build_cost_gbp_m"] * assumptions["cost_multiplier"][1],
        "change_cost_gbp_m": idea["build_cost_gbp_m"]
        * assumptions["cost_multiplier"][1]
        * assumptions["change_cost_share_of_build"][1],
        "team_cost_gbp_m_per_year": assumptions["team_cost_gbp_m_per_year"][1],
        "months_to_go_live": idea["months_to_value"] * assumptions["delay_multiplier"][1],
        "ramp_months": assumptions["ramp_months"][1],
    }


def simulate_run(inputs, horizon_months, discount_rate_per_year):
    """play out one future month by month.

    returns the monthly net cash flows, the net present value and the payback month.
    payback is the first month the running total turns positive, or none if it never does.
    """
    build_months = max(1, round(inputs["months_to_go_live"]))
    monthly_rate = (1 + discount_rate_per_year) ** (1 / 12) - 1
    build_spend = inputs["build_cost_gbp_m"] + inputs["change_cost_gbp_m"]
    monthly_benefit_at_full = (
        inputs["annual_benefit_gbp_m"] * inputs["realisation_share"] / 12
    )

    nets = []
    cumulative = 0.0
    npv = 0.0
    payback = None
    # step through each month of the horizon
    for month in range(1, horizon_months + 1):
        cost = 0.0
        benefit = 0.0
        # during the build the spend is spread evenly
        if month <= build_months:
            cost = build_spend / build_months
        else:
            # after go live the team runs the tool and benefits ramp up
            cost = inputs["team_cost_gbp_m_per_year"] / 12
            months_live = month - build_months
            ramp = min(1.0, months_live / inputs["ramp_months"])
            benefit = monthly_benefit_at_full * ramp
        net = benefit - cost
        nets.append(net)
        cumulative += net
        npv += net / (1 + monthly_rate) ** month
        # record the first month the running total is positive
        if payback is None and cumulative >= 0:
            payback = month
    return {"nets": nets, "npv": npv, "payback": payback}


def percentile(values, share):
    """find the value at a share between 0 and 1 using straight line steps."""
    ordered = sorted(values)
    position = (len(ordered) - 1) * share
    lower = math.floor(position)
    upper = math.ceil(position)
    # when the position lands exactly on one value there is nothing to blend
    if lower == upper:
        return ordered[int(position)]
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def ranks(values):
    """give each value its rank, with tied values sharing the average rank."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    result = [0.0] * len(values)
    start = 0
    # walk through the sorted list and group equal values
    while start < len(order):
        end = start
        # extend the group while the next value is the same
        while end + 1 < len(order) and values[order[end + 1]] == values[order[start]]:
            end += 1
        average = (start + end) / 2 + 1
        # give every member of the group the same rank
        for position in range(start, end + 1):
            result[order[position]] = average
        start = end + 1
    return result


def rank_correlation(first, second):
    """measure how closely two lists move together, from minus one to plus one."""
    a, b = ranks(first), ranks(second)
    mean_a, mean_b = sum(a) / len(a), sum(b) / len(b)
    covariance = sum((x - mean_a) * (y - mean_b) for x, y in zip(a, b))
    spread_a = math.sqrt(sum((x - mean_a) ** 2 for x in a))
    spread_b = math.sqrt(sum((y - mean_b) ** 2 for y in b))
    # a list that never changes cannot move together with anything
    if spread_a == 0 or spread_b == 0:
        return 0.0
    return covariance / (spread_a * spread_b)


def run_simulation(idea, assumptions):
    """run the full set of simulated futures and collect everything."""
    rng = random.Random(assumptions["seed"])
    horizon = assumptions["horizon_months"]
    rate = assumptions["discount_rate_per_year"]
    drawn = []
    outcomes = []
    # one pass for each simulated future
    for _ in range(assumptions["runs"]):
        inputs = draw_inputs(rng, idea, assumptions)
        drawn.append(inputs)
        outcomes.append(simulate_run(inputs, horizon, rate))
    return drawn, outcomes


def summarise(drawn, outcomes, assumptions):
    """turn the simulated futures into the numbers a decision maker needs."""
    horizon = assumptions["horizon_months"]
    runs = len(outcomes)
    npvs = [o["npv"] for o in outcomes]
    paybacks = [o["payback"] for o in outcomes if o["payback"] is not None]

    summary = {
        "runs": runs,
        "p_positive_npv": sum(1 for v in npvs if v > 0) / runs,
        "npv_p10": percentile(npvs, 0.10),
        "npv_p50": percentile(npvs, 0.50),
        "npv_p90": percentile(npvs, 0.90),
        "share_never_paid_back": 1 - len(paybacks) / runs,
        "median_payback_months": percentile(paybacks, 0.5) if paybacks else None,
    }
    # share of futures that pay back inside each window
    for window in (12, 18, 24, 36):
        summary["p_payback_" + str(window)] = (
            sum(1 for p in paybacks if p <= window) / runs
        )

    # build the running total for every future, then take percentiles by month
    paths = []
    # accumulate the monthly flows of each future
    for outcome in outcomes:
        total = 0.0
        path = [0.0]
        # add one month at a time
        for net in outcome["nets"]:
            total += net
            path.append(total)
        paths.append(path)
    summary["path_p10"] = [percentile([p[m] for p in paths], 0.10) for m in range(horizon + 1)]
    summary["path_p50"] = [percentile([p[m] for p in paths], 0.50) for m in range(horizon + 1)]
    summary["path_p90"] = [percentile([p[m] for p in paths], 0.90) for m in range(horizon + 1)]

    # link each input to the net present value to see what moves the answer
    drivers = {}
    # test one input at a time
    for name in drawn[0]:
        drivers[name] = rank_correlation([d[name] for d in drawn], npvs)
    summary["drivers"] = drivers
    return summary


def recommendation(summary, assumptions):
    """apply the written decision rules to the simulated results."""
    rules = assumptions["decision_rules"]
    proceed = rules["proceed"]
    conditional = rules["proceed_with_conditions"]
    # the strongest label needs both a high chance of value and a quick payback
    if (
        summary["p_positive_npv"] >= proceed["p_positive_npv"]
        and summary["p_payback_24"] >= proceed["p_payback_24"]
    ):
        return "Proceed"
    # a weaker but still good chance of value means go ahead with checks
    if summary["p_positive_npv"] >= conditional["p_positive_npv"]:
        return "Proceed with conditions"
    return "Hold"
