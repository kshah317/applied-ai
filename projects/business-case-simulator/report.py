# report.py
#
# this file turns the simulation results into things a finance team can read.
# it writes a one page summary, a results file and two charts.
# the text it writes follows plain language rules, so no dashes or colons in prose.

import json

import matplotlib

# use a backend that draws to files, so no window is needed
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa  (imported after the backend is set)
from matplotlib.patches import Patch

BLUE = "#257de0"  # main colour, used for gains and the central line
ORANGE = "#f47230"  # second colour, used only for things that lower value
INK = "#191919"  # main text colour
INK_SOFT = "#666666"  # secondary text colour
GRID = "#d9d9d9"  # faint lines

DRIVER_LABELS = {
    "annual_benefit_gbp_m": "Size of the yearly benefit",
    "realisation_share": "Share of the benefit actually captured",
    "build_cost_gbp_m": "Build cost",
    "change_cost_gbp_m": "Training and change cost",
    "team_cost_gbp_m_per_year": "Yearly cost of the running team",
    "months_to_go_live": "Time taken to go live",
    "ramp_months": "Time taken for staff to adopt the tool",
}


def money(value):
    """format millions of pounds in a short way, with a minus sign when needed."""
    # put the minus sign before the pound sign
    if value < 0:
        return "-£" + format(-value, ".1f") + "m"
    return "£" + format(value, ".1f") + "m"


def percent(share):
    """format a share between 0 and 1 as a whole percent."""
    return str(round(share * 100)) + " percent"


def sorted_drivers(summary):
    """order the drivers from strongest to weakest link to value."""
    return sorted(summary["drivers"].items(), key=lambda pair: abs(pair[1]), reverse=True)


def first_break_even_month(path):
    """find the first month a running total reaches zero or more."""
    # look month by month
    for month, total in enumerate(path):
        # skip month zero, where the total starts at zero by definition
        if month > 0 and total >= 0:
            return month
    return None


def write_results_json(idea, summary, label, path):
    """save the headline numbers so other tools can read them."""
    keep = {
        key: summary[key]
        for key in summary
        if key not in ("path_p10", "path_p50", "path_p90")
    }
    keep["idea_id"] = idea["id"]
    keep["idea_name"] = idea["name"]
    keep["recommendation"] = label
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(keep, handle, indent=2)


def write_summary(idea, summary, base, label, assumptions, path):
    """write the one page summary for a finance director."""
    horizon_years = assumptions["horizon_months"] // 12
    drivers = sorted_drivers(summary)
    top_name = "the " + DRIVER_LABELS[drivers[0][0]].lower()

    notes = {
        "Proceed": "The chance of creating value is high and payback is usually quick, so the case supports going ahead.",
        "Proceed with conditions": "The chance of creating value is good but not certain, so the case supports going ahead once the checks below are done.",
        "Hold": "The chance of creating value is too low today, so the case does not yet support going ahead.",
    }

    out = []
    out.append("# Business case for " + idea["name"])
    out.append("")
    out.append(
        "Retailer " + assumptions["retailer"] + ". Idea " + idea["id"]
        + ", ranked first by the use case prioritiser. The retailer is made up and "
        "every figure is illustrative."
    )
    out.append("")
    out.append("## Recommendation")
    out.append("")
    out.append("**" + label + ".** " + notes[label])
    out.append("")
    out.append("## Headline Numbers")
    out.append("")
    out.append("| Measure | Result |")
    out.append("|---|---|")
    out.append(
        "| Chance of a positive net present value over " + str(horizon_years)
        + " years | " + percent(summary["p_positive_npv"]) + " |"
    )
    out.append("| Median net present value | " + money(summary["npv_p50"]) + " |")
    out.append(
        "| Likely range of net present value, 10th to 90th percentile | "
        + money(summary["npv_p10"]) + " to " + money(summary["npv_p90"]) + " |"
    )
    out.append("| Net present value if everything goes as most likely | " + money(base["npv"]) + " |")
    # show the median payback only when most futures pay back at all
    if summary["median_payback_months"] is not None:
        out.append(
            "| Median payback time | " + str(round(summary["median_payback_months"])) + " months |"
        )
    out.append("| Chance of payback within 12 months | " + percent(summary["p_payback_12"]) + " |")
    out.append("| Chance of payback within 18 months | " + percent(summary["p_payback_18"]) + " |")
    out.append("| Chance of payback within 24 months | " + percent(summary["p_payback_24"]) + " |")
    out.append(
        "| Chance of never paying back within " + str(assumptions["horizon_months"])
        + " months | " + percent(summary["share_never_paid_back"]) + " |"
    )
    out.append("")
    out.append("## What Drives The Result")
    out.append("")
    out.append(
        "Three assumptions move the answer most. They are "
        + "the " + DRIVER_LABELS[drivers[0][0]].lower() + ", "
        + "the " + DRIVER_LABELS[drivers[1][0]].lower() + " and "
        + "the " + DRIVER_LABELS[drivers[2][0]].lower() + "."
    )
    out.append("")
    out.append("## What To Check First")
    out.append("")
    out.append(
        "Confirm the figure behind " + top_name + " with the business owner before approval. "
        "It does more to change the outcome than any other assumption."
    )
    out.append("")
    out.append("## How This Was Built")
    out.append("")
    out.append(
        "The model replays the first " + str(horizon_years) + " years month by month "
        + format(summary["runs"], ",") + " times. Each run draws every cost and benefit "
        "from a range and not a single number. Future money is discounted at "
        + str(round(assumptions["discount_rate_per_year"] * 100)) + " percent a year."
    )
    out.append("")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(out))


def style_axes(ax):
    """apply the shared quiet chart style."""
    ax.set_facecolor("white")
    ax.tick_params(colors=INK_SOFT, labelsize=9)
    # hide the top and right edges
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    # keep a faint left and bottom edge
    for side in ["left", "bottom"]:
        ax.spines[side].set_color(GRID)


def draw_fan(idea, summary, assumptions, path):
    """draw the running total of cash over time with its likely range."""
    horizon = assumptions["horizon_months"]
    months = list(range(horizon + 1))
    fig, ax = plt.subplots(figsize=(10, 6), dpi=150)
    fig.patch.set_facecolor("white")
    style_axes(ax)

    ax.axhline(0, color=INK_SOFT, linewidth=1, zorder=1)
    ax.fill_between(months, summary["path_p10"], summary["path_p90"],
                    color=BLUE, alpha=0.16, linewidth=0, zorder=2)
    ax.plot(months, summary["path_p50"], color=BLUE, linewidth=2.2, zorder=3)

    # label the three lines directly at the right hand end
    ends = [
        (summary["path_p90"][-1], "90th percentile"),
        (summary["path_p50"][-1], "Median"),
        (summary["path_p10"][-1], "10th percentile"),
    ]
    # place one label at a time
    for y, text in ends:
        ax.annotate(text, (horizon, y), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=9, color=INK)

    # mark the month the median path first breaks even
    month = first_break_even_month(summary["path_p50"])
    # only draw the marker when the median path does break even
    if month is not None:
        ax.axvline(month, color=INK_SOFT, linewidth=1, linestyle=(0, (3, 3)), zorder=1)
        ax.annotate("Median path breaks even in month " + str(month),
                    (month, summary["path_p10"][0]), xytext=(6, 14),
                    textcoords="offset points", fontsize=9, color=INK_SOFT)

    ax.set_xlim(0, horizon + 9)
    ax.set_xlabel("Months from project start", color=INK_SOFT, fontsize=10)
    ax.set_ylabel("Running total of net cash in millions of pounds", color=INK_SOFT, fontsize=10)
    ax.set_title("Cash position over time for " + idea["name"].lower(),
                 loc="left", color=INK, fontsize=14, fontweight="bold", pad=14)
    fig.text(0.01, 0.01, "Made-up retailer. Figures are illustrative.", color=INK_SOFT, fontsize=8)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def draw_drivers(idea, summary, path):
    """draw how strongly each assumption is linked to net present value."""
    items = sorted_drivers(summary)
    items.reverse()  # put the strongest at the top of the chart
    labels = [DRIVER_LABELS[name] for name, _ in items]
    values = [value for _, value in items]
    colours = [BLUE if value >= 0 else ORANGE for value in values]

    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=150)
    fig.patch.set_facecolor("white")
    style_axes(ax)
    bars = ax.barh(labels, values, color=colours, height=0.55, zorder=2)
    ax.axvline(0, color=INK_SOFT, linewidth=1, zorder=3)

    # write the value at the end of each bar
    for bar, value in zip(bars, values):
        offset = 0.02 if value >= 0 else -0.02
        ax.text(value + offset, bar.get_y() + bar.get_height() / 2, format(value, "+.2f"),
                va="center", ha="left" if value >= 0 else "right", fontsize=9, color=INK)

    limit = max(0.2, max(abs(v) for v in values) + 0.15)
    ax.set_xlim(-limit, limit)
    ax.set_xlabel("Link to net present value, from -1 to +1 (rank correlation)",
                  color=INK_SOFT, fontsize=10)
    ax.set_title("What moves the answer for " + idea["name"].lower(),
                 loc="left", color=INK, fontsize=14, fontweight="bold", pad=14)
    ax.legend(
        handles=[Patch(color=BLUE, label="Raises value when it goes up"),
                 Patch(color=ORANGE, label="Lowers value when it goes up")],
        loc="lower right", frameon=False, fontsize=9, labelcolor=INK_SOFT,
    )
    fig.text(0.01, 0.01, "Made-up retailer. Figures are illustrative.", color=INK_SOFT, fontsize=8)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(path, facecolor="white")
    plt.close(fig)
