# AI Use Case Prioritiser

A retailer with eighteen AI ideas and a limited budget faces a familiar problem. Each idea has an advocate, and there is rarely an agreed way to choose between them. This project tests whether a simple and transparent scoring method can bring structure to that decision.

## Purpose

Most AI projects published online begin with a model. Most AI projects inside organisations begin with a long list of ideas and no fair method of selection. Choosing well matters more than building well, because a strong model applied to a weak idea wastes money. This project addresses the selection step.

## Approach

I created a fictional UK fashion and home retailer called Marlowe and Reed. It has annual sales of about £1.2bn, a large online business and limited data in its stores. I then wrote eighteen AI ideas for it, ranging from pricing and returns to staff scheduling and store cameras.

Each idea receives three scores.

- **Value.** The money the idea could save or earn, calculated from the retailer's own costs and sales. A larger markdown bill makes a pricing idea worth more.
- **Feasibility.** How ready the data is, how difficult the idea is to build and how quickly it pays off.
- **Safety.** How much legal, privacy or brand risk the idea carries.

The three scores are combined into one priority score. Each idea is then placed in one of four zones, Do first, Build toward, Quick win and Park.

![The prioritisation chart](output/prioritisation_matrix.png)

## Findings

Markdown pricing, personalised recommendations and returns prediction ranked highest. Seven ideas fall in the Do first zone. At the midpoint they are worth about £41m a year for about £10m to build. These figures are invented, so they demonstrate the method and should not be read as a forecast.

Two results deserve comment. Store staff scheduling carries high value but sits in Build toward, because the store data is weak. The sensible course is to improve the data first. Camera-based theft detection ranks near the bottom, because weak data and heavy privacy risk outweigh the size of the prize.

To test robustness, I varied the weights 1,000 times to represent different stakeholder views. The top four ideas stayed in the top five in at least 84 percent of runs. The ranking therefore does not depend on one particular set of weights.

## Method

No AI model is used in the scoring. It is plain arithmetic that anyone can check by hand, so a client can trace every number to its source. The value score ranks ideas against each other and does not stretch raw pounds onto a scale, because one very large idea would otherwise flatten all the others. The retailer is described in a single file, so adapting the tool to a real client means editing numbers and not code.

## Next Step

The top ranked idea feeds the [business case simulator](../business-case-simulator), which tests whether it pays back and how certain that answer is.

## What Is In The Folder

```
ai-use-case-prioritiser/
  retailer_profile.json     the fictional retailer and the weights
  use_cases.csv             the eighteen ideas
  scoring.py                all the scoring arithmetic
  report.py                 writes the ranking, roadmap and chart
  run.py                    the file you run
  tests.py                  checks that keep the scoring honest
  output/                   ranking.csv, roadmap.md and the chart
```

## Run It

```
pip install -r requirements.txt
python3 run.py
python3 -m unittest tests.py -v
```

## Using It On A Real Client

Replace the numbers in `retailer_profile.json` with the client's costs and data ratings. Edit or add rows in `use_cases.csv`. Run the tool again, and the chart and roadmap rebuild themselves.

## Limitations

- Every figure is invented, and the impact ranges are my own assumptions and not industry benchmarks.
- A score informs a discussion. It does not make the decision.
- Each idea is scored alone. Some ideas overlap, such as the two that both reduce returns, so adding their values together would overstate the total.
- Value is the yearly run rate after full rollout. It ignores the slow initial build up.
