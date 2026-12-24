# Verdict rules

`risk_calc.py check` applies these rules. Use its output; do not decide the verdict by feel.

These thresholds are design choices, not research findings. They are set where the math in references/math.md says losses start to get hard to survive. Change them in one place: the `RULES` dict and `check()` in `scripts/risk_calc.py`, then this file.

## DANGER (any one is enough)

- Risk per trade is 5% or more.
  - 10 losses in a row at 5% cost 40% of the account. A 40% loss needs a 67% gain to recover.
- Expected result per trade after costs is zero or negative.
  - The numbers lose money over time, whatever the size.
- Risk per trade is above full Kelly (computed with costs).
  - Past full Kelly, more risk gives less long-run growth and far deeper drawdowns (Thorp 2006).
- No stop on a leveraged position.
- The stop sits beyond the liquidation price, so the exchange closes the trade first.
- The money is borrowed, on credit, or needed for rent or bills.
- The user is trading to win back losses.

## WARNING (any one, and no DANGER)

- Risk per trade is above 2% and below 5%.
  - 10 losses in a row at 3% cost 26%.
- Risk per trade is above half Kelly.
  - Half Kelly keeps about 75% of the growth with far less drawdown. Above it, extra risk buys little.
- Fewer than 100 trades in the record.
  - Too few to tell skill from luck (see Wilson range and sample size in math.md).
- The 95% range of the win rate includes the break-even win rate.
- Leverage where liquidation is less than 3 normal daily moves away. If no daily move is given, any leverage where a move under 5% liquidates.

## SAFE

- None of the above.
- Say it as "The numbers you gave hold up", followed by what was checked.
- SAFE never means the trade, the market or the strategy is good. It only means the risk math the user gave is survivable.

## When there are not enough numbers

- `check` lists what it could not check under `not_checked`. Name those in the answer. Example: "WARNING, based on your risk per trade. I couldn't check your edge because I don't have your average win and loss."
- If no risk per trade, edge or leverage was given, `check` returns NO VERDICT. A trade count alone is not enough. Use "Short answer" instead of a verdict and ask for the missing numbers.

## Impossible inputs

- `check` refuses numbers that can't be right, such as negative risk, a win rate above 100%, or more wins than trades.
- Risk typed as a whole number (5 instead of 0.05) is refused with a hint. Ask the user which they meant rather than guessing.
- Leverage so high that the position is liquidated as soon as it opens is DANGER.
