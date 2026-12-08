# report.py
#
# this file turns the scored ideas into things a client can read.
# it writes a ranked csv, a short roadmap in markdown and a 2x2 chart.
# the text it writes follows plain language rules, so no dashes or colons in prose.

import csv
import textwrap

import matplotlib

# use a backend that draws to files, so no window is needed
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa  (imported after the backend is set)

BLUE = "#257de0"  # highlight colour for the ideas to do first
GREY = "#8a8a8a"  # quiet colour for everything else
INK = "#191919"  # main text colour
INK_SOFT = "#666666"  # secondary text colour
GRID = "#d9d9d9"  # faint lines


def money(value):
    """format millions of pounds in a short way."""
    return "£" + format(value, ".1f") + "m"


def write_ranking_csv(scored, stable, path):
    """write the full ranked list to a csv file."""
    columns = [
        "rank", "id", "name", "function", "quadrant", "wave",
        "value_low_gbp_m", "value_high_gbp_m", "build_cost_gbp_m",
        "payback_months", "months_to_value", "value_score",
        "feasibility_score", "safety_score", "priority_score",
        "top5_share", "best_rank", "worst_rank", "blocker",
    ]
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        # one line per idea in rank order
        for item in scored:
            wobble = stable[item["id"]]
            writer.writerow(
                [
                    item["rank"], item["id"], item["name"], item["function"],
                    item["quadrant"], item["wave"],
                    round(item["value_low_gbp_m"], 2), round(item["value_high_gbp_m"], 2),
                    item["build_cost_gbp_m"], round(item["payback_months"], 1),
                    int(item["months_to_value"]), round(item["value_score"], 1),
                    round(item["feasibility_score"], 1), round(item["safety_score"], 1),
                    round(item["priority_score"], 1), round(wobble["top_share"], 2),
                    wobble["best_rank"], wobble["worst_rank"], item["blocker"],
                ]
            )


def plural_months(count):
    """say 1 month or 2 months."""
    # use the singular only for exactly one
    if count == 1:
        return "1 month"
    return str(count) + " months"


def wave_table(items, stable):
    """build a markdown table for one wave."""
    lines = [
        "| Rank | Idea | Yearly value | Build cost | Payback | Months to value | In top five | Watch out for |",
        "|---|---|---|---|---|---|---|---|",
    ]
    # one table row per idea
    for item in items:
        share = round(stable[item["id"]]["top_share"] * 100)
        value_range = money(item["value_low_gbp_m"]) + " to " + money(item["value_high_gbp_m"])
        lines.append(
            "| " + str(item["rank"]) + " | " + item["id"] + " " + item["name"]
            + " | " + value_range
            + " | " + money(item["build_cost_gbp_m"])
            + " | " + plural_months(round(item["payback_months"]))
            + " | " + str(int(item["months_to_value"]))
            + " | " + str(share) + " percent"
            + " | " + (item["blocker"] or "Nothing major") + " |"
        )
    return "\n".join(lines)


def write_roadmap(scored, stable, profile, path):
    """write the plain language roadmap."""
    intro = {
        "Wave 1": "These ideas score well on value and on how ready the business is. Start here.",
        "Wave 2": "These are easy to deliver but smaller in value. Run them alongside Wave 1 when there is spare capacity.",
        "Wave 3": "These are worth a lot but the business is not ready yet. Fix the data and skills gap first, then build.",
        "Parked": "These do not earn their place right now. Revisit if the numbers or the data change.",
    }
    out = []
    out.append("# Roadmap for " + profile["name"])
    out.append("")
    out.append(
        "This roadmap comes from " + str(len(scored)) + " AI ideas scored against the "
        "retailer profile. The retailer is made up and every figure is illustrative. "
        "Yearly value means the run rate once the idea is fully rolled out."
    )
    out.append("")
    # one section for each wave in order
    for wave in ["Wave 1", "Wave 2", "Wave 3", "Parked"]:
        members = [item for item in scored if item["wave"] == wave]
        out.append("## " + wave)
        out.append("")
        out.append(intro[wave])
        out.append("")
        # say so when a wave is empty, otherwise show the table
        if not members:
            out.append("Nothing landed here.")
        else:
            out.append(wave_table(members, stable))
        out.append("")
    wave_one = [item for item in scored if item["wave"] == "Wave 1"]
    total_value = sum(item["value_mid_gbp_m"] for item in wave_one)
    total_cost = sum(item["build_cost_gbp_m"] for item in wave_one)
    out.append("## What Wave 1 adds up to")
    out.append("")
    out.append(
        "Wave 1 holds " + str(len(wave_one)) + " ideas. Together they are worth about "
        + money(total_value) + " a year at the midpoint for about " + money(total_cost)
        + " of build cost. These are estimates, not promises."
    )
    out.append("")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(out))


def draw_matrix(scored, profile, path):
    """draw the value against feasibility chart with the four boxes."""
    cutoff = profile["quadrant_cutoff"]
    fig, ax = plt.subplots(figsize=(11, 7.2), dpi=150)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(-4, 104)
    ax.set_ylim(-6, 108)

    # draw the two cutoff lines that make the four boxes
    ax.axvline(cutoff, color=GRID, linewidth=1.2, zorder=1)
    ax.axhline(cutoff, color=GRID, linewidth=1.2, zorder=1)

    # name each box in its corner
    corners = [
        (102, 106, "Do first", "right", "top"),
        (-2, 106, "Build toward", "left", "top"),
        (102, -4, "Quick win", "right", "bottom"),
        (-2, -4, "Park", "left", "bottom"),
    ]
    # place one corner label at a time
    for x, y, text, h_align, v_align in corners:
        ax.text(x, y, text, color=INK_SOFT, fontsize=11, fontweight="bold",
                ha=h_align, va=v_align, zorder=2)

    # sort so the labels can be stacked from the top without bumping into each other
    ordered = sorted(scored, key=lambda item: item["value_score"], reverse=True)
    last_label_y = 200.0
    gap = 6.2

    # draw each idea as a dot, with a name only for the ideas in the top box
    for item in ordered:
        x, y = item["feasibility_score"], item["value_score"]
        first = item["quadrant"] == "Do first"
        ax.scatter(
            x, y, s=110 if first else 60,
            color=BLUE if first else GREY,
            edgecolor="white", linewidth=1.5, zorder=3,
        )
        # long names for the top group, short ids for the rest
        if first:
            label = item["id"] + " " + textwrap.fill(item["name"], 26)
            # push the label down if it would sit on top of the one above
            label_y = min(y, last_label_y - gap)
            last_label_y = label_y
            ax.annotate(
                label, (x, y), xytext=(x + 3.5, label_y), textcoords="data",
                fontsize=8.5, color=INK, va="center", zorder=4,
                arrowprops={"arrowstyle": "-", "color": GRID, "linewidth": 0.8,
                            "shrinkA": 0, "shrinkB": 4},
            )
        else:
            ax.annotate(
                item["id"], (x, y), xytext=(7, 4), textcoords="offset points",
                fontsize=8, color=INK_SOFT, zorder=4,
            )

    ax.set_xlabel("Feasibility score (0 to 100). Higher means easier to deliver here.",
                  color=INK_SOFT, fontsize=10)
    ax.set_ylabel("Value score (0 to 100). Higher means worth more money.",
                  color=INK_SOFT, fontsize=10)
    ax.set_title("Which AI ideas should " + profile["name"] + " do first",
                 loc="left", color=INK, fontsize=14, fontweight="bold", pad=14)
    ax.tick_params(colors=INK_SOFT, labelsize=9)
    # remove the box around the plot except a faint left and bottom edge
    # hide the top and right edges
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    # keep a faint left and bottom edge
    for side in ["left", "bottom"]:
        ax.spines[side].set_color(GRID)
    fig.text(0.01, 0.01, "Made-up retailer. Figures are illustrative.",
             color=INK_SOFT, fontsize=8)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(path, facecolor="white")
    plt.close(fig)
