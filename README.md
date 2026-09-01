# Applied AI

Applied AI/ML projects framed around business problems rather than pure research benchmarks — built to demonstrate the combination consulting AI practices (McKinsey QuantumBlack, BCG X, Bain Advanced Analytics) actually hire for: technical implementation plus the ability to translate it into a business case.

**Suggested GitHub topics:** `applied-ai` `llm` `genai` `rag` `business-analytics`

## Why this repo is structured this way

Each project below is deliberately scoped like a mini consulting engagement: a stated business question, a quantified before/after (cost, time, or accuracy impact), and working code — not just a model that scores well on a benchmark. That framing is what separates an "applied AI" portfolio from a general ML portfolio when the audience is a strategy/analytics-adjacent employer rather than a research lab.

## Structure

```
applied-ai/
README.md
projects/
  rag-research-assistant/   <- first project; rename/add more as built
```

## Projects

| Project | Business framing | Description |
|---|---|---|
| [rag-research-assistant](projects/rag-research-assistant) | Cuts analyst research time on competitive/market intel | *placeholder — describe once populated* |

## Roadmap — other project ideas for this repo

These are scoped but not yet built. Listed here so the repo's direction is clear even before each one exists.

- **Insight-deck automation** — an agent pipeline that ingests raw data (financials, survey results, transcripts) and outputs a structured, slide-ready summary — automates the actual first-draft work of a consulting deliverable.
- **Operations optimization model** — an AI-assisted optimization tool for a classic ops case (inventory, pricing, or workforce scheduling), framed with a quantified cost-savings estimate.
- **Churn / segmentation dashboard** — customer segmentation or churn prediction with an interactive dashboard and an ROI narrative, retail/consumer-practice flavored.
- **Earnings-call signal extraction** — NLP sentiment/topic extraction from transcripts or filings for competitive intelligence; a natural crossover with the computational-economics repo.
- **LLM evaluation & guardrails harness** — an evaluation/red-teaming harness for an LLM application, demonstrating the governance and trust rigor that matters as firms deploy client-facing GenAI.

A healthcare-specific RL/alignment project (RLHF-style, aligning a small model toward clinically cautious language) lives in the [healthcare-ai](https://github.com/kshah317/healthcare-ai) repo instead, since it's more valuable there as the domain-expertise flagship than as a generic RL demo here.
