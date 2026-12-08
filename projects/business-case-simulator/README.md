# Business Case Simulator

The use case prioritiser ranked markdown and clearance pricing first for the retailer Marlowe and Reed. A finance director would now ask three questions. What will it cost, what will it return, and how certain is that answer? This project is built to answer them.

## Purpose

Many AI business cases present a single return figure. That figure hides the uncertainty behind it, and a decision maker cannot tell whether it is a safe estimate or a hopeful one. I built a model that treats every cost and benefit as a range and reports outcomes as likelihoods. The result is a case that can be defended in a budget meeting because it shows its own doubt.

## Approach

The model reads the top ranked idea from the prioritiser and plays out its first three years month by month. It repeats this 10,000 times, drawing each assumption from a range each time.

- **Costs.** A build cost that can overrun, a training and change cost, and a team that runs the tool once it is live.
- **Benefits.** The yearly value from the prioritiser, reduced to the share the business actually captures. Benefits build up gradually as staff adopt the tool.
- **Timing.** The go live date can slip. Future money is discounted at 10 percent a year.

The prioritiser reports value at full rollout. The simulator is stricter, because it prices in delay, slow adoption and benefits that are only partly captured.

## Findings

For markdown and clearance pricing the case is strong. Value was positive in all 10,000 simulated futures. The median net present value is £5.9m, with a likely range of £3.0m to £9.5m. The median payback is 18 months. The prioritiser implied a payback of about two months, so the gap shows how much build time, training cost and slow adoption matter. The recommendation is to proceed.

![Cash position over time](output/cash_position.png)

The share of the benefit that the business actually captures matters more than any other assumption. It should be the first figure confirmed with the business owner.

![What moves the answer](output/drivers.png)

The model also separates strong cases from weak ones. For store staff scheduling the recommendation is to hold, with a 54 percent chance of positive value. For camera-based theft detection it is also to hold, with no simulated future that creates value and a median loss of £2.8m. Both results agree with the order the prioritiser produced.

## Decision Rules

The recommendation follows written rules that a client can change in `assumptions.json`.

- Proceed when the chance of positive value is at least 90 percent and the chance of payback within 24 months is at least 75 percent.
- Proceed with conditions when the chance of positive value is at least 70 percent.
- Hold in every other case.

## What Is In The Folder

```
business-case-simulator/
  assumptions.json    the ranges and decision rules
  model.py            the simulation and all the arithmetic
  report.py           writes the summary and the two charts
  run.py              the file you run
  tests.py            checks that keep the model honest
  output/             summary.md, results.json and the charts
```

## Run It

The prioritiser output must be present in the sibling folder. It is already included in this repository.

```
pip install -r requirements.txt
python3 run.py
python3 run.py --idea UC05
python3 -m unittest tests.py -v
```

## Limitations

- Every figure is invented. The ranges are planning assumptions and not industry benchmarks.
- Each assumption is drawn independently. In practice a delay and a cost overrun often arrive together, which would widen the range of outcomes.
- Each range is described by a low, a most likely and a high value. This is a simplification of how real uncertainty behaves.
- Benefits are shown before tax and ignore any overlap with other projects.
- The driver chart shows association inside the model. It does not prove cause in the real business.
