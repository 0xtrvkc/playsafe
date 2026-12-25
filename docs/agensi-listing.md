# Agensi listing: copy-paste sheet

Fill the form top to bottom. Each heading below is a field on the form.

## Step 1: Skill ZIP upload

- Upload `dist/playsafe-agensi.zip`.

## Agensi tools

- Skip. Leave "Your skill's tools" empty. PlaySafe uses none, and adding one would charge buyers per use.

## Skill logo

- Upload `docs/agensi/logo.png` (512 x 512).

## Screenshots (in this order; the first is the cover)

1. `docs/agensi/screenshot-0-cover.png`
2. `docs/agensi/screenshot-1-answer-danger.png`
3. `docs/agensi/screenshot-2-chart-fan.png`
4. `docs/agensi/screenshot-3-answer-beginner.png`
5. `docs/agensi/screenshot-4-chart-liquidation.png`
6. `docs/agensi/screenshot-5-answer-refusal.png`

- Screenshots 2 to 6 look like the Claude app. The app window is a recreation, but the questions, answers and charts are exactly what PlaySafe produced in real runs, saved in `docs/agensi/runs/`.

## Demo video

- Upload `docs/agensi/demo.mp4` (42 seconds, no sound): a question typed into Claude, PlaySafe's real answer appearing, then its chart opening beside the chat.

## Skill Name

```
PlaySafe: Trading Risk Checker for Beginners
```

## Summary

```
Checks your trading risk before you lose money: bet size, leverage, losing streaks, fees and whether your results are luck. Gives a SAFE, WARNING or DANGER verdict, explains it in very simple words, shows the smallest fix and draws an animated chart. Never says what to buy or sell.
```

## What it does (add each as a feature)

```
Checks how much you risk per trade and how a losing streak would hit your account
```
```
Shows how far price can move before leverage wipes out your position
```
```
Runs thousands of simulated futures to show your chance of a big drop
```
```
Tells you whether your win rate and track record are real or just luck
```
```
Shows a safety chain of nine checks: green passes, red fails, blue is missing
```
```
Switches the chart between what happens now and with the suggested fix
```
```
Opens a chart for every red link, including whether your win rate is real or luck
```
```
Explains every answer in plain words, with the full maths underneath
```
```
Spots scam offers and loss-chasing, and points to help instead of more tips
```

## Who it's for (add each as a kind of buyer)

1. **New traders and people who have never traded**
   - What they get: plain answers about leverage, stop losses and how much to start with, before real money is on the line.
   - Request to try: `I've never traded. I have $500. How should I start without losing it all?`
2. **Crypto and futures traders using leverage**
   - What they get: how far price can move before liquidation, compared with a normal day's move.
   - Request to try: `I trade BTC at 20x leverage. How close am I to liquidation?`
3. **Traders with a strategy or backtest**
   - What they get: whether the win rate, sample size and costs hold up, and the risk of a deep drawdown.
   - Request to try: `My backtest wins 62% over 45 trades with 1:1.5 reward to risk. Can I trust it?`
4. **Teachers, coaches and finance educators**
   - What they get: clear, kid-simple explanations and charts to show learners why bet size matters.
   - Request to try: `Explain risk of ruin to a beginner with an example.`

## Full Description

```
Most new traders lose money. Usually it isn't a bad strategy. It's betting too much each trade, leverage they don't understand, fees eating a small edge, or one losing streak too many. PlaySafe checks those risks before the money is gone.

## How it works

- Ask in your own words, with or without numbers: "I risk 5% a trade and win half the time. Is that ok?"
- PlaySafe runs real calculators on your numbers, not guesses.
- You get a verdict first: **SAFE**, **WARNING** or **DANGER**.
- Then 3 to 6 short reasons, and the smallest change that fixes the problem.
- Everything is explained so simply a five-year-old could follow: piggy banks, cookies, borrowed toys.
- "The numbers in detail" adds the full maths for anyone who wants it.
- An animated chart shows what could happen to your account, now and with the fix, at the press of a button.
- Above it, a safety chain of nine checks: green passes, red is not passing, blue is missing.
- Every red link gets its own chart tab, and anything missing is asked for in one last Fix bullet.

## Frameworks & tools

- Expectancy and break-even win rate
- Kelly criterion, used only as a ceiling, never a target
- Monte Carlo simulation of drawdowns over hundreds of trades
- Losing-streak odds and recovery maths
- Liquidation distance for leveraged positions
- Wilson confidence intervals to test whether a win rate is luck
- Backtest overfitting checks

## Why this beats prompting it yourself

- A plain AI chat often guesses the maths or tells you what you want to hear. PlaySafe runs tested calculators (48 automated tests) and was checked against 30 test conversations.
- It always gives the same clear answer shape, so you're never left reading a wall of text.
- It refuses to pick stocks, predict prices or give buy and sell calls, so it can't lure you into a bad trade.
- It says "I don't know" instead of making things up.
- It notices scam offers ("guaranteed 3% a day") and loss-chasing, and points to help lines.
- Its rules come from regulator data and full market records of day traders in Taiwan and Brazil.

## Use cases

- "Am I ready to start trading?"
- "How much should I risk per trade?"
- "What does 10x leverage mean?"
- "I lost 6 trades in a row. Is my strategy broken?"
- "Can I trust my backtest?"
- "Someone offers guaranteed returns. Is it real?"

## Known limitations

- It does not tell you what to buy or sell, when to enter, or where price will go.
- It does not give tax or broker advice.
- Charts and calculators need an agent that can run Python. Without that, it still answers, using worked formulas.
- Results are simulations based on the numbers you give. Real markets can be worse.
- General education about risk, not financial advice.
```

## Technical details

```
Works with any agent that supports the SKILL.md standard. Calculators and charts are Python 3 scripts using only the standard library, with no packages to install and no internet access. Charts are saved as self-contained HTML files with an animated SVG and a replay button. Without code execution, the skill still answers, using hand-worked formulas. Contents: SKILL.md, 11 reference files (risk maths, verdict rules, evidence, beginners guide, scams, help lines, legal boundaries, glossary, style guide, examples), scripts/risk_calc.py and scripts/make_visual.py.
```

## See it in action: the request

```
I risk 5% of my account per trade. I win about 55% of the time and my wins and losses are the same size. I've done 80 trades. Is that ok?
```

## See it in action: the result

```
**DANGER: you're betting too many marbles each game for a small, unproven lead.**

**Why**
- You win 55 games out of 100. That's only a little better than a coin flip.
- You bet 5 of every 100 dollars each time. Lose 8 in a row and about a third of your piggy bank is gone.
- Losing 8 in a row isn't rare. Over 200 trades, it happens to about 1 person in 6.
- I played your numbers 5,000 times on a computer. In 94 out of 100 runs, the piggy bank fell by 30% or more at some point.
- 80 games is too few to tell skill from luck. Your true win rate could be 44%, and then you'd slowly lose money.

**Fix**
- Bet 1 of every 100 dollars, not 5. Then a 30% fall happens in fewer than 1 run in 100.
- Write down every trade, and check your win rate again at 500 trades.
- **Still missing:** tell me your fees and spread per trade, so I can check the last link.

**The numbers in detail**
- Expectancy: 0.55 x 1 - 0.45 x 1 = +0.10R per trade before costs. R is the amount you risk. Costs of 0.10R would erase it.
- Break-even win rate: 1 / (1 + 1) = 50% before costs.
- Win rate 95% range (Wilson, 44 wins of 80): 44.1% to 65.4%. If 55% holds over 500 trades, it narrows to 50.6% to 59.3%.
- Eight losses in a row: 0.95^8 leaves 66% of the account. At 1% risk, 92% is left.
- Monte Carlo, 250 trades: the worst 1 in 20 drawdowns reach 68% at 5% risk, and 19% at 1%.
- Kelly ceiling: 0.55 - 0.45 = 10%, so 5% is half Kelly. That only holds if 55% is real; at a 50% win rate the ceiling is zero.
- The trade-off: if 55% is real, 1% risk also grows more slowly. The middle run gained about 26%, against 143% at 5%.
- This assumes independent trades, equal wins and losses, and no costs. Real results vary more.

**Chart:** open `risk-chart.html` and switch between "What happens now" and "With the suggested fix". It uses a separate, smaller simulation, so its figures differ slightly from these.

General education about risk, not financial advice. I'm an AI and can be wrong, so check the numbers before relying on them.
```

## Compatibility Note

```
Calculators and charts need Python 3 (standard library only). Best with agents that can run code, such as Claude Code, Claude with code execution, Codex CLI or Cursor.
```

## Pricing

- Pricing model: **One-time**
- Price: **$12**. Agensi says its average order is about $13 and suggests $10 or more. You keep 70%, about $8.40 a sale.

## Categories (pick 3; the first is the primary)

1. Trading & Investing (make primary)
2. Education & Learning
3. Web3 & Crypto

## Tags (add one at a time)

```
risk management
```
```
position sizing
```
```
leverage
```
```
crypto
```
```
beginners
```
```
monte carlo
```
```
backtesting
```
```
personal finance
```

## Use cases (add one at a time)

```
Checking position size before a trade
```
```
Understanding leverage and liquidation
```
```
Testing whether a backtest can be trusted
```
```
Learning trading risk as a complete beginner
```
```
Spotting trading scams and guaranteed-return offers
```

## Permissions

- **Requires:** `Python 3`
- **Optional:** none.
- **Note for buyers:**

```
Python is only for the calculators and charts. Without it, PlaySafe still answers with hand-worked numbers.
```

- **Nothing to install** checkbox: leave unticked, since the calculators use Python.
- **Tools Used:** tick **Terminal / Shell** (runs the calculators), **Read Files** (reads its own reference files) and **Write Files** (saves the chart as an HTML file). Leave Browser, Network Access and Environment Variables unticked.
- **Needs access to:** none. Leave empty.
- **Other tool:** leave empty.
- **File Scopes:** add `*.html` (the chart it saves).
- **Notes:**

```
Runs offline. It needs no accounts, keys or internet access, and it never connects to a broker or exchange.
```

## Extra details: Known Limitations (one per line)

```
It does not tell you what to buy or sell, when to enter, or where price will go.
```
```
It does not give tax, legal or broker advice.
```
```
The calculators and charts need an agent that can run Python. Without that, it still answers with worked formulas, but no chart.
```
```
Results are simulations based on the numbers you give. Real markets can be worse, and fees, slippage and exchange rules make losses come sooner.
```
```
It is general education about risk, not financial advice, and the AI running it can make mistakes.
```

## FAQ (add each)

Q: `Will PlaySafe tell me what to buy or which coin will go up?`
A: `No. It only checks risk: how much you could lose and how to lose less. If you ask for a pick or a price prediction, it says it doesn't know.`

Q: `I've never traded. Is this too advanced for me?`
A: `No. Every answer starts in very simple words, with everyday examples like piggy banks and marbles. The maths comes last, only for people who want it.`

Q: `Do I need to give it my numbers?`
A: `No. You can ask general questions like "What is leverage?" and it uses clearly labelled example numbers. With your own numbers, it gives a SAFE, WARNING or DANGER verdict for your situation.`

Q: `Does it connect to my broker or exchange?`
A: `No. It runs offline, needs no accounts or API keys, and never places trades.`

Q: `Why don't I see a chart?`
A: `Charts need an AI agent that can run Python, such as Claude with code execution turned on, Claude Code or Cursor. Without it, you still get the full answer. If you don't want charts, just say "no charts".`

Q: `Is this financial advice?`
A: `No. It is general education about trading risk. Check anything important before you rely on it.`

## Not shipped: licence note

- LICENSE was written without legal advice. Get it reviewed when you can, especially the liability wording and which country's law applies.

## Rebuilding these files

- Zip: `python3 tools/build_single.py`, then `python3 tools/package.py`.
- Logo, screenshots and video: `python3 tools/make_store_assets.py --video`. Add `--capture` to ask Claude Code the questions again first.
