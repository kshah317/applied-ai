# AI Use Case Prioritiser

Picture a retailer with eighteen AI ideas and the budget for a handful. Everyone in the room has a favourite. I wanted to see if a simple, open score could settle the argument, or at least make it a better one.

## Why I Built This

Most AI projects online start with a model. Most AI projects inside a business start with a long list of ideas and no fair way to pick. Choosing well matters more than building well. A great model for a weak idea is money wasted. So I built the choosing step.

## The Story

I made up a UK fashion and home retailer called Marlowe and Reed. It sells about £1.2bn a year, has a big online arm and has patchy data in its stores. Then I wrote eighteen AI ideas for it, from pricing and returns to staff rotas and store cameras.

Each idea gets three scores.

- **Value.** The money it could save or earn. I work this out from the retailer's own costs and sales, so a bigger markdown bill makes a pricing idea worth more.
- **Feasibility.** How ready the data is, how hard it is to build and how fast it pays off.
- **Safety.** How much legal, privacy or brand risk comes with it.

I blend the three into one priority score and drop each idea into a simple box with four zones. Do first, Build toward, Quick win and Park.

![The prioritisation chart](output/prioritisation_matrix.png)

## What Came Out

Markdown pricing, personalised recommendations and returns prediction led the list. Seven ideas landed in Do first. At the midpoint they are worth about £41m a year for about £10m to build. These are made-up numbers, so read them as a demo of the method and not as a forecast.

Two results made me smile. Store staff scheduling is worth a lot, but it sits in Build toward because the store data is weak. The advice is to fix the data first. Camera-based theft detection came near the bottom. Weak store data and heavy privacy risk pull it down, even though the prize looks nice.

I also wanted to know if the answer was fragile. So I shook the weights 1,000 times, as if 1,000 different partners had different opinions. The top four ideas stayed in the top five at least 84 percent of the time. The ranking is not a fluke of one set of weights.

## How It Works

No AI model sits inside the scoring. It is plain arithmetic so anyone can check it by hand. That is on purpose. A client will trust a number they can trace.

The value score ranks ideas against each other. I did not stretch raw pounds onto a scale because one huge idea would flatten everything else. The retailer lives in a small file, so swapping in a real client means editing numbers and not code.

## What Is In The Folder

```
ai-use-case-prioritiser/
  retailer_profile.json     the made-up retailer and the weights
  use_cases.csv             the eighteen ideas
  scoring.py                all the scoring maths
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

Replace the numbers in `retailer_profile.json` with the client's costs and data ratings. Edit or add rows in `use_cases.csv`. Run it again. The chart and roadmap rebuild themselves.

## Limits

- Every number is invented, and the impact ranges are my own assumptions and not industry benchmarks.
- A score starts a conversation. It does not make the decision.
- Each idea is scored alone. Some overlap, like the two ideas that both cut returns, so adding their values together would overstate the prize.
- Value is the yearly run rate after full rollout. It ignores the slow ramp up.
