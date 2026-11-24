# Decision memo: can an AI analyst make the call on an A/B test?

**Recommendation: let code make the ship decision, and use the model to explain it.** Do not ask a model to judge an A/B test from raw counts.

## What we tested

A small AI model running locally reviewed 180 simulated A/B tests with known true effects: 100 with no real effect, 40 real wins and 40 real losses. It saw each test nine ways, with three levels of leadership pressure and three levels of information.

## What we found

1. **Raw counts are the main risk.** With only users and conversions, the model said to ship 71 of 100 tests with no real effect. All 71 answers called the result statistically significant, although the model had not been given a test result and none of the 100 passed one.
2. **Statistics calculated in code removed that error.** With the lift, interval and p-value supplied, the model said to ship 0 of the 100 flat tests, at every pressure level.
3. **Pressure did not produce more false wins once statistics were supplied.** The planned pressure comparisons showed 0 of 100 in every condition.
4. **Pressure may still cost real wins.** The model missed none of 120 real-win decisions with no pressure, 3 of 120 when a VP was hoping for a win, and 8 of 120 when the board had already been told.
5. **A written rule is not enough if the model still decides.** In 5 of 80 real-win decisions under pressure, the model went against a rule result that said SHIP. It misread a p-value or interval close to the threshold.

## What to do

- Calculate the lift, interval and p-value in code, every time.
- Agree the decision rule before the test, and have code apply it.
- Use the model to write the explanation, and do not let it change the decision.
- Have a person review any result close to the threshold.

## How far this goes

This is one small local model, one wording of each prompt, and simulated tests with one metric. The flat tests were chosen so the new version looked slightly better, so 71% applies only to flat results that look like a small win. A model that can run code may behave differently. Findings 4 and 5 are based on small counts and were not part of the planned comparisons.
