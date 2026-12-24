# Common beginner mistakes

Use these to name what is going wrong. Each has the signs to look for, the check to run, and the fix. Evidence strength is noted so the skill does not overstate it.

## Sizing

### Too much risk per trade (strong evidence)
- Signs: risk above 2% per trade, "I go big when I'm confident", high leverage on a small account.
- Check: `check`, `streak --risk-pct`, `montecarlo` at their risk and at 1%.
- Fix: size from the stop so a loss costs 1% or less. Re-run the simulation to show the difference.

### Full Kelly or more
- Signs: "Kelly says 20%", sizing from a formula with no safety margin.
- Check: `kelly --fraction-used`.
- Fix: Kelly is a ceiling. Half Kelly keeps about 75% of the growth with far less drawdown, and real edges are usually smaller than estimated.

### Leverage close to liquidation (strong evidence)
- Signs: 20x and up, no stop, "the exchange will close it anyway".
- Check: `liquidation` with their exchange's maintenance margin; compare with a normal daily move.
- Fix: size from the stop at 1% risk, and keep liquidation several normal days away.

## Edge

### No edge, small size: the slow bleed
- Signs: lots of small losses, "I keep my risk tiny so it's fine".
- Check: `expectancy` with costs.
- Fix: small size slows the loss; it does not stop it. If the edge is zero or negative, there is no setting that fixes it. Stop and rethink.

### High win rate, tiny winners
- Signs: wins 65 to 80% of trades but the account falls; takes profit quickly, lets losers run.
- Check: `expectancy` and the breakeven chart.
- Fix: let winners reach the planned target, or cut losers sooner, until the win rate sits clearly above break-even.

### Rare big winners, long losing streaks
- Signs: win rate 20 to 35%, "one big win pays for everything".
- Check: `expectancy`, `streak` with their loss rate.
- Fix: check the edge is really positive, and size so the long streaks are survivable.

## Costs

### Costs eat the edge (strong evidence)
- Signs: scalping, very tight stops, many trades a day, options with wide spreads.
- Check: `costs` then `expectancy --cost`.
- Fix: fewer, better trades; wider stops with smaller size so the same risk in money; aim for a break-even cost multiple of 2 or more.

## Discipline

### Moving or removing stops (well documented habit, no loss figure)
- Signs: "I give it more room", "it always comes back".
- Check: `recovery` on the loss that results; `expectancy` with the bigger real average loss.
- Fix: place the stop with the order and never widen it. Note: no study measures the retail loss from this directly. Say so if asked.

### Averaging down and martingale (no loss figure, clear math)
- Signs: adding to losers, doubling after losses.
- Check: `streak` (how long a streak can get) and the size after k doublings: 2^k times the starting size.
- Fix: never add to a losing position to "fix" it. One long streak ends a martingale.

### Trading to win back losses (documented in professionals, linked to gambling harm)
- Signs: bigger size after a loss, "I need to make it back today".
- Fix: this is a Tier 2 harm signal. Follow the harm section in SKILL.md before anything else.

## Validation

### Trusting a short record
- Signs: fewer than 100 trades, "I'm up 40% this month".
- Check: `wilson` against the break-even win rate; `sample`.
- Fix: treat it as unproven until the win-rate range sits above break-even.

### Curve-fit backtest
- Signs: many versions tried, near-perfect equity curve, no out-of-sample test, no costs.
- Check: the backtest questions in math.md.
- Fix: test on data it was never tuned on, include costs, and count how many versions were tried.
