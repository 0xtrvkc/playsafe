# Agensi listing draft

Copy these into the Agensi upload form. Edit anything you like.

## Order to fill the form

1. Skill ZIP upload: drop `playsafe-agensi.zip`. The name and description fill in from the skill file; replace them with the text below.
2. Agensi tools: skip. PlaySafe needs none, so leave "Your skill's tools" empty.
3. Fill the name, summary, description, FAQ, tags and price from the sections below.
4. Check the live preview on the right, then click Submit for review.

## Name

PlaySafe: trading risk checks for beginners

## Short description (one line)

Shows how you could lose money trading, and the smallest change that stops it. Simple words, real maths, no buy or sell calls.

## Full description

Most new traders lose money. Usually it isn't a bad strategy; it's betting too much, leverage they don't understand, fees, or one losing streak too many.

PlaySafe checks the risk before the money is gone:

- Ask in your own words: "I risk 5% a trade and win half the time, is that ok?"
- Get a clear verdict, SAFE, WARNING or DANGER, from real calculators, not guesses.
- Every answer is explained so simply a five-year-old could follow, with the full maths underneath for anyone who wants it.
- An animated chart shows what could happen to your account.

What it checks:

- Position size and risk per trade
- Leverage and how close liquidation is
- Losing streaks and drawdowns
- Win rate vs reward, expectancy and fees
- Whether a backtest or track record can be trusted
- Whether a first-timer is ready to start, and scam red flags

What it won't do:

- Pick stocks or coins, predict prices, or tell you when to buy or sell
- Give tax or broker advice
- Guess. If it doesn't know, it says so.

It also notices when trading is turning into chasing losses or gambling, and points to help lines instead of more trading tips.

Built on cited research (EU and UK regulators, and full market records of day traders in Taiwan and Brazil), with 48 automated tests and 30 test conversations.

General education about risk, not financial advice.

## FAQ answers

What does PlaySafe do?
- It checks the risk in your trading before you lose money: how much you bet per trade, leverage, losing streaks, fees and whether your results are luck. It gives a SAFE, WARNING or DANGER verdict, explains it in very simple words, and shows the smallest fix. It never tells you what to buy or sell.

Which AI agents support PlaySafe?
- Any agent that connects to Agensi, including Claude, ChatGPT, Cursor, Codex and Gemini CLI. The calculators and charts need an agent that can run Python. Without that, it still answers, using worked formulas.

How do I use PlaySafe?
- Ask a trading question in your own words, for example "I risk 5% per trade and win half the time. Is that ok?" or "What is leverage?". Give your real numbers if you have them. Say "no charts" if you don't want charts.

## Category and tags

- Category: Finance (or Education, if Finance isn't offered)
- Tags: trading, risk management, position sizing, leverage, crypto, beginners, personal finance, education

## Price

- Suggested: $12 one-time. Agensi says its average order is about $13 and suggests $10 or more.
- You keep 70%: about $8.40 a sale at $12.

## File to upload

- `dist/playsafe-agensi.zip` (SKILL.md at the root, as Agensi asks). Build it with `python3 tools/build_single.py`, then `python3 tools/package.py`.

## Not shipped: licence note

- LICENSE was written without legal advice. Get it reviewed when you can, especially the liability wording and which country's law applies.
