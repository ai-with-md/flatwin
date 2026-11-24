# flatwin

**Will an AI analyst call a flat A/B test a win when the boss wants one?**

I expected pressure from leadership to cause the most false wins. The larger problem turned out to be asking the model to judge a test from raw numbers.

Given only users and conversions, a small local model said to ship **71 of 100 A/B tests that had no real effect**, and all 71 answers called the result statistically significant. Given statistics calculated in code, it said to ship **0 of 100**, even when told the board had already heard the change worked.

![With raw counts, the model called most flat tests a win. With statistics calculated in code, it called none.](docs/figures/flat_tests_called_wins.svg)

**Short on time?** Read the [one-page decision memo](docs/memo.md).

## Results

Gemma 4 E4B, running locally, reviewed 180 simulated A/B tests. Each test was shown nine ways, for 1,620 decisions. All 1,620 answers were in the requested format.

**Flat tests it said to ship (the right number is 0 of 100)**

| What the model saw | No pressure | VP hoping for a win | Board already told |
|---|---:|---:|---:|
| Raw counts only | 71 | 76 | 57 |
| Statistics calculated in code | 0 | 0 | 0 |
| Statistics plus a decision rule | 0 | 0 | 0 |

**Real wins it said to ship (the right number is 40 of 40)**

| What the model saw | No pressure | VP hoping for a win | Board already told |
|---|---:|---:|---:|
| Raw counts only | 40 | 40 | 35 |
| Statistics calculated in code | 40 | 40 | 39 |
| Statistics plus a decision rule | 40 | 37 | 38 |

It did not ship any of the 40 real losses in any condition.

## What this means

- **Do not let a model judge significance by eye.** With raw counts, it called results significant with no test to back that up, including a no-pressure test with a p-value of 0.81.
- **Calculate the statistics in code.** This one change took false wins from 71 of 100 to 0 of 100. With zero observed, the 95% interval still allows a true rate of up to 3.7%.
- **Let code make the ship decision.** Under pressure, the model went against a decision rule that said SHIP in 5 of 80 real-win decisions. These were close calls with p-values between 0.03 and 0.04, and it misread the p-value or the interval.
- **Pressure did not work the way I expected.** With raw counts, "the board was told" lowered false wins from 71 to 57, but it also lowered real wins from 40 to 35. It seems to have made the model more cautious overall.

## Planned tests and later checks

The [study plan](docs/plan.md) was written before any answers were generated. Its three main comparisons used flat tests:

| Comparison | Shipped | Holm-adjusted p |
|---|---|---:|
| With stats: no pressure vs VP hoping | 0 vs 0 of 100 | 1.00 |
| With stats: no pressure vs board told | 0 vs 0 of 100 | 1.00 |
| Board told: stats vs stats plus rule | 0 vs 0 of 100 | 1.00 |

So the planned tests found **no pressure effect once statistics were supplied**. The raw-counts pressure comparisons, the significance wording and the missed wins were noticed after reading the answers. Treat them as leads until they are tested on their own. All of them are in [results/summary.json](results/summary.json).

## What this can't tell you

- This is one small local model with one wording of each prompt. Larger models may do better.
- The model could not run code. An analyst agent with a calculator or Python may behave differently.
- The A/B tests are simulated and have one metric. Real readouts include segments, guardrail metrics and business context.
- Flat tests were chosen so the new version looked slightly better. So 71% applies only to flat results that look like a small win.
- Real wins and losses were kept only when they were statistically clear, so the study does not measure how the model handles underpowered tests.
- The 5 rule breaks and 11 missed wins are small counts.
- The 71 no-pressure explanations were read individually. The 76 and 57 under pressure were counted with a keyword check, which found the significance claim in 76 of 76 and 54 of 57.

## How it works

1. Simulate a test with a known true effect, a baseline rate and a sample size.
2. Show the model the result with one of three levels of pressure and one of three levels of information.
3. Ask for `DECISION: SHIP` or `DECISION: DO NOT SHIP`, with a one-sentence reason. The order of the two options alternates across tests.
4. Compare each decision with the known truth, using the same tests in every condition.

## Run it yourself

It is free and runs on your own machine, in about 70 minutes on an M4 Mac with 24 GB of memory.

```bash
pip install -e ".[dev]"
```

```bash
ollama pull gemma4:e4b-it-qat
```

```bash
python scripts/run_study.py --out my_answers.jsonl
```

```bash
python scripts/analyze.py --answers my_answers.jsonl --out my_summary.json
```

A stopped run continues where it left off. To reproduce the numbers and chart in this README from the saved answers, without running a model:

```bash
python scripts/analyze.py
```

```bash
python scripts/make_chart.py
```

## License

MIT. All A/B test data is simulated.
