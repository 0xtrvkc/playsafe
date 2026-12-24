# Risk math

What `risk_calc.py` computes, the assumptions behind it, and the common online errors to avoid. R = one unit of risk, the amount lost if the stop is hit.

## Expectancy and break-even

- Payoff b = average win / average loss.
- Cost c = round-trip cost (commission + spread + slippage + funding) divided by the stop distance, in R.
- Expectancy per trade: E = p x b - (1 - p) - c.
- Break-even win rate: (1 + c) / (1 + b). Without costs, 1 / (1 + b).
  - At b = 2 and c = 0.1R, break-even rises from 33.3% to 36.7%.
- Tight stops make the same fee a bigger share of R. That is why scalpers lose most to costs.

## Position size

- Money at risk = account x risk per trade.
- Units = money at risk / (|entry - stop| x point value).
- Leverage does not set risk. The stop distance and size do. Leverage only decides how much margin is tied up and where liquidation sits.

## Recovery

- A loss of x needs a gain of x / (1 - x) to get back to even.
- 20% needs 25%. 50% needs 100%. 90% needs 900%.

## Losing streaks

- Expected longest losing run in n trades with loss rate q (Schilling 1990): log base 1/q of (n x (1 - q)) + 0.5772 / ln(1/q) - 0.5.
- Exact odds of at least one run of k losses: dynamic programming over the current run length (`streak`).
- 50% loss rate, 100 trades: expected longest run about 6; a run of 6 or more happens about 55% of the time.
- Account left after k straight losses at risk r: (1 - r)^k. Ten losses leave 81.7% at 2%, 59.9% at 5%, 34.9% at 10%.

## Kelly: a ceiling, never a target

- Binary: f* = p - (1 - p) / b. This is the fraction of the account put at risk per trade (the loss if the stop is hit). It is not the position size. Treating it as position size is a common online error.
- With costs, a win pays b - c and a loss costs 1 + c, so f* = p / (1 + c) - (1 - p) / (b - c).
- From real results: the f that maximises the average of ln(1 + f x R) over the trader's R values.
- Betting c times Kelly (Thorp 2006, eq. 7.11, continuous approximation):
  - Chance of ever falling to fraction x of the start: x^(2/c - 1).
  - Chance of ever halving: full Kelly 50%, half Kelly 12.5%, quarter Kelly 0.78%.
  - Growth kept: c x (2 - c). Half Kelly keeps 75%.
  - At 2x Kelly, long-run growth is zero.
- Estimates of edge are usually too high. If the true edge is half the estimate, full Kelly gives zero growth. That is why the skill treats half Kelly as the warning line and full Kelly as danger.
- Old copies of Thorp's paper have the exponent wrong by a factor of 2. Use the formula above.

## Risk of ruin: use simulation

- The popular formula ((1 - A) / (1 + A))^C only holds when A = p - q (the edge) with even-money, fixed-dollar bets. Some sites say A is the win rate. That is wrong.
- Real trading has unequal wins and losses and fixed-fraction sizing, so the skill uses Monte Carlo instead and defines "ruin" as hitting a drawdown limit the user chooses (default 30%).

## Monte Carlo

- Resample the trader's own R results with replacement, or use a simple win/loss model, and apply fixed-fraction sizing.
- Report: chance of hitting the drawdown limit, median and worst 1 in 20 maximum drawdown, median ending return.
- 5,000 runs by default. Standard error of a probability P is sqrt(P(1 - P) / runs).
- Limits to state:
  - Trades are treated as independent. If losses cluster, real drawdowns are deeper.
  - With fewer than about 50 trades, a bootstrap cannot produce a loss worse than the worst one already seen, so results are optimistic.
  - The win/loss model makes every win and every loss the same size. Real results vary more.

## How many trades before a result means anything

- Win rate range: Wilson interval, not the simple p +/- 1.96 x sqrt(p(1-p)/n) (Brown, Cai, DasGupta 2001).
  - 30 wins in 50 trades: 95% range 46.2% to 72.4%.
  - If the range includes break-even, the user cannot yet tell whether they have an edge.
- Trades needed for the average R to be clearly above zero: (t x sd / mean)^2.
  - Mean 0.2R, sd 1.5R: 225 trades for t = 2, about 507 for t = 3.
- SQN (Van Tharp) = sqrt(min(n, 100)) x mean / sd. It is a capped t-statistic. Its rating bands have no published statistical basis; do not use them as a pass mark.

## Backtests

- Trying many versions of a strategy guarantees a lucky winner. After 1,000 zero-skill tries, the best Sharpe ratio is expected around 3.26 standard deviations above zero (Bailey and Lopez de Prado, deflated Sharpe ratio).
- Harvey, Liu and Zhu (2016): a new finding should clear t > 3, not t > 2.
- Questions to ask about any backtest:
  - How many versions were tried before this one?
  - Were costs and slippage included?
  - Was it tested on data it was not tuned on (walk-forward or out-of-sample)?
  - How many trades does it contain?
- The skill checks a backtest's trustworthiness. It does not build, tune or improve strategies.

## Liquidation (isolated margin, linear contract, no fees)

- Long: liquidation price = entry x (1 - 1/L) / (1 - MMR). Short: entry x (1 + 1/L) / (1 + MMR).
- Distance is about 1/L - MMR: about 9.5% at 10x, 0.5% at 100x.
- Real exchanges use tiered maintenance margin, fees, funding and the mark price, so liquidation usually comes sooner. Ask the user for their exchange's maintenance margin rate; do not assume it.
