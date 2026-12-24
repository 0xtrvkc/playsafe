#!/usr/bin/env python3
"""Risk calculators for the playsafe skill.

Standard library only, so it runs on claude.ai, the API and Claude Code.
Every number the skill shows should come from here or from a cited reference.

Usage:  python3 risk_calc.py <command> [options]      (add --json for JSON)

Commands
  expectancy   edge per trade in R, break-even win rate, with costs
  costs        round-trip cost as a fraction of 1R
  size         position size from account, risk %, entry and stop
  recovery     gain needed to get back to even after a loss
  streak       losing-streak odds and what a streak does to the account
  liquidation  liquidation price and distance for a leveraged position
  kelly        Kelly fraction (a ceiling, never a target) and drawdown odds
  montecarlo   bootstrap of R results: drawdown and limit-hit odds
  wilson       confidence range for a win rate
  sample       trades needed before an edge is statistically clear
  check        runs the verdict rules (SAFE / WARNING / DANGER)

R means one unit of risk: the amount lost when the stop is hit.
"""
import argparse
import json
import math
import random
import statistics
import sys

# ---------------------------------------------------------------- helpers

def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def emit(result, as_json):
    if as_json:
        print(json.dumps(result, indent=2, default=lambda o: round(o, 6)))
        return
    for k, v in result.items():
        if k == "notes":
            for n in v:
                print(f"note: {n}")
        elif isinstance(v, float):
            print(f"{k}: {v:.6g}")
        else:
            print(f"{k}: {v}")


def read_r_file(path):
    """One R result per line, or comma separated. Blank lines and # ignored."""
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.split("#", 1)[0]
            for tok in line.replace(";", ",").split(","):
                tok = tok.strip()
                if tok:
                    out.append(float(tok))
    if not out:
        raise SystemExit("error: no R values found in file")
    return out


def z_of(conf):
    """Normal quantile for a two-sided confidence level (Acklam approximation)."""
    p = 1 - (1 - conf) / 2
    a = [-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02,
         1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00]
    b = [-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02,
         6.680131188771972e01, -1.328068155288572e01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00,
         -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00,
         3.754408661907416e00]
    lo = 0.02425
    if p < lo:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > 1 - lo:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


# ---------------------------------------------------------------- calculators

def expectancy(win_rate, avg_win, avg_loss=1.0, cost=0.0):
    """Edge per trade in R. avg_win and avg_loss are positive numbers in R
    (or in money: they are converted to R by dividing by avg_loss)."""
    if not 0 <= win_rate <= 1:
        raise ValueError("win rate must be between 0 and 1")
    if avg_loss <= 0 or avg_win < 0:
        raise ValueError("average win must be >= 0 and average loss > 0")
    b = avg_win / avg_loss
    q = 1 - win_rate
    gross = win_rate * b - q
    net = gross - cost
    be_gross = 1 / (1 + b)
    be_net = (1 + cost) / (1 + b)
    return {
        "payoff_ratio_b": b,
        "expectancy_gross_R": gross,
        "cost_R": cost,
        "expectancy_net_R": net,
        "breakeven_win_rate_gross": be_gross,
        "breakeven_win_rate_net": be_net,
        "win_rate": win_rate,
        "margin_over_breakeven_pp": (win_rate - be_net) * 100,
        "per_100_trades_R": net * 100,
    }


def costs(stop, commission=0.0, spread=0.0, slippage=0.0, funding=0.0):
    """All inputs in the same unit (money, points, ticks or bps). Returns the
    round-trip cost as a fraction of 1R, where 1R = stop distance."""
    if stop <= 0:
        raise ValueError("stop distance must be > 0")
    total = commission + spread + slippage + funding
    return {
        "total_cost": total,
        "stop_distance": stop,
        "cost_R": total / stop,
        "parts_R": {
            "commission": commission / stop,
            "spread": spread / stop,
            "slippage": slippage / stop,
            "funding": funding / stop,
        },
    }


def position_size(account, risk_pct, entry, stop, point_value=1.0):
    """Units to trade so that hitting the stop loses risk_pct of the account."""
    if account <= 0 or entry <= 0:
        raise ValueError("account and entry must be > 0")
    if not 0 < risk_pct < 1:
        raise ValueError("risk per trade must be between 0 and 1 (0.01 = 1%)")
    dist = abs(entry - stop)
    if dist == 0:
        raise ValueError("entry and stop cannot be the same price")
    risk_money = account * risk_pct
    units = risk_money / (dist * point_value)
    notional = units * entry * point_value
    return {
        "risk_money": risk_money,
        "stop_distance": dist,
        "stop_distance_pct": dist / entry,
        "units": units,
        "position_value": notional,
        "effective_leverage": notional / account,
        "losses_in_a_row_to_halve_account": math.ceil(math.log(0.5) / math.log(1 - risk_pct)),
    }


def recovery(loss_pct):
    if not 0 <= loss_pct < 1:
        raise ValueError("loss must be between 0 and 1 (0.3 = 30%)")
    return {"loss": loss_pct, "gain_needed_to_break_even": loss_pct / (1 - loss_pct)}


def prob_run_at_least(n, p_loss, k):
    """Exact probability of at least one run of >= k losses in n independent trades."""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    # state[j] = probability of no qualifying run so far and current loss run = j
    state = [0.0] * k
    state[0] = 1.0
    for _ in range(n):
        new = [0.0] * k
        no_run = sum(state)
        new[0] = no_run * (1 - p_loss)
        for j in range(k - 1):
            new[j + 1] = state[j] * p_loss
        state = new
    return 1 - sum(state)


def streak(loss_rate, trades, run=None, risk_pct=None):
    if not 0 < loss_rate < 1:
        raise ValueError("loss rate must be between 0 and 1")
    n = int(trades)
    p = loss_rate
    # Schilling (1990) approximation for the expected longest run
    expected = math.log(n * (1 - p)) / math.log(1 / p) + 0.5772 / math.log(1 / p) - 0.5
    out = {"loss_rate": p, "trades": n, "expected_longest_losing_run": expected}
    if run is not None:
        out["run"] = run
        out["prob_at_least_one_run"] = prob_run_at_least(n, p, int(run))
    # table of streak odds for 5..15
    out["odds_table"] = {str(k): prob_run_at_least(n, p, k) for k in range(4, 16)}
    if risk_pct is not None:
        k = int(run) if run is not None else max(1, round(expected))
        left = (1 - risk_pct) ** k
        out["account_left_after_streak"] = left
        out["drawdown_after_streak"] = 1 - left
    return out


def liquidation(leverage, mmr=0.005, side="long", entry=None, stop=None, fee_rate=0.0):
    """Isolated margin, linear (USDT-margined) contract. Exchanges add tiers,
    fees and funding, so the real liquidation comes earlier than this."""
    if leverage < 1:
        raise ValueError("leverage must be >= 1")
    side = side.lower()
    if side == "long":
        frac = (1 - 1 / leverage + fee_rate) / (1 - mmr)
        distance = 1 - frac
    elif side == "short":
        frac = (1 + 1 / leverage - fee_rate) / (1 + mmr)
        distance = frac - 1
    else:
        raise ValueError("side must be long or short")
    out = {
        "leverage": leverage,
        "maintenance_margin_rate": mmr,
        "side": side,
        "move_to_liquidation": distance,
        "approx_rule_1_over_L_minus_mmr": 1 / leverage - mmr,
        "notes": ["Real exchanges use tiered maintenance margin, fees and the mark price; liquidation usually comes sooner."],
    }
    if entry is not None:
        out["entry"] = entry
        out["liquidation_price"] = entry * frac
        if stop is not None:
            out["stop"] = stop
            if side == "long":
                beyond = stop <= out["liquidation_price"]
            else:
                beyond = stop >= out["liquidation_price"]
            out["stop_beyond_liquidation"] = beyond
            out["stop_distance_pct"] = abs(entry - stop) / entry
    return out


def kelly(win_rate=None, payoff=None, r_values=None, fraction_used=None):
    """Kelly as an upper limit. Binary formula f* = p - q/b, or the numeric
    argmax of mean ln(1 + f*R) over real R results. f* is the fraction of the
    account put at risk per trade (the loss if the stop is hit), not position size."""
    out = {}
    if r_values:
        worst = min(r_values)
        if worst >= 0:
            raise ValueError("Kelly needs at least one losing trade")
        fmax = min(0.99, 0.999 / -worst)
        best_f, best_g = 0.0, 0.0
        steps = 2000
        for i in range(1, steps):
            f = fmax * i / steps
            g = statistics.fmean(math.log(1 + f * r) for r in r_values)
            if g > best_g:
                best_f, best_g = f, g
        out["kelly_fraction"] = best_f
        out["method"] = "numeric, from your R results"
        out["growth_per_trade_at_kelly"] = best_g
    else:
        if win_rate is None or payoff is None:
            raise ValueError("give --win-rate and --payoff, or --trades-file")
        q = 1 - win_rate
        out["kelly_fraction"] = win_rate - q / payoff
        out["method"] = "binary formula p - q/b"
    f_star = out["kelly_fraction"]
    out["half_kelly"] = max(0.0, f_star / 2)
    out["quarter_kelly"] = max(0.0, f_star / 4)
    notes = ["Kelly is a ceiling, not a target. Real edges are usually smaller than estimated."]
    if f_star <= 0:
        notes.append("Kelly is zero or negative: there is no measured edge, so no size is justified.")
    out["prob_ever_halving_by_multiple"] = {
        "full_kelly": 0.5 ** (2 / 1 - 1),
        "half_kelly": 0.5 ** (2 / 0.5 - 1),
        "quarter_kelly": 0.5 ** (2 / 0.25 - 1),
    }
    out["growth_kept_by_multiple"] = {"full_kelly": 1.0, "half_kelly": 0.75, "quarter_kelly": 0.4375}
    if fraction_used is not None and f_star > 0:
        c = fraction_used / f_star
        out["fraction_used"] = fraction_used
        out["multiple_of_kelly"] = c
        out["growth_kept"] = c * (2 - c)
        out["prob_ever_halving"] = 0.5 ** (2 / c - 1) if c < 2 else 1.0
        if c >= 2:
            notes.append("At 2x Kelly or more, long-run growth is zero or negative: the account shrinks over time.")
        out["notes_formula"] = "P(ever falling to x of start) = x^(2/c - 1), Thorp 2006 eq. 7.11 (continuous approximation)"
    out["notes"] = notes
    return out


def max_drawdown(path):
    peak = path[0]
    mdd = 0.0
    for v in path:
        if v > peak:
            peak = v
        dd = 1 - v / peak
        if dd > mdd:
            mdd = dd
    return mdd


def montecarlo(risk_pct, r_values=None, win_rate=None, avg_win=None, avg_loss=1.0,
               horizon=250, sims=5000, dd_limit=0.3, seed=7, keep_paths=0):
    """Bootstrap the trader's R results (or a simple win/loss model) with
    fixed-fraction sizing. Reports drawdown and limit-hit odds."""
    rng = random.Random(seed)
    notes = []
    if r_values:
        pool = list(r_values)
        if len(pool) < 50:
            notes.append(f"Only {len(pool)} trades: a bootstrap cannot produce a loss worse than your worst so far, so these results are optimistic.")
        draw = lambda: rng.choice(pool)
    else:
        if win_rate is None or avg_win is None:
            raise ValueError("give --trades-file, or --win-rate and --avg-win")
        b = avg_win / avg_loss
        draw = lambda: b if rng.random() < win_rate else -1.0
        notes.append("Model assumes every win is the same size and every loss is exactly 1R. Real results vary more.")
    if risk_pct * 1 >= 1:
        raise ValueError("risk per trade must be below 100%")
    dds, ends, hits, losses_ = [], [], 0, 0
    paths = []
    for s in range(sims):
        eq = 1.0
        path = [eq]
        for _ in range(horizon):
            eq *= max(0.0, 1 + risk_pct * draw())
            path.append(eq)
            if eq <= 0:
                break
        mdd = max_drawdown(path)
        dds.append(mdd)
        ends.append(eq)
        if mdd >= dd_limit:
            hits += 1
        if eq < 1:
            losses_ += 1
        if s < keep_paths:
            paths.append(path)
    dds.sort()
    ends.sort()
    q = lambda arr, x: arr[min(len(arr) - 1, int(x * len(arr)))]
    out = {
        "risk_per_trade": risk_pct,
        "horizon_trades": horizon,
        "simulations": sims,
        "drawdown_limit": dd_limit,
        "prob_hit_drawdown_limit": hits / sims,
        "median_max_drawdown": q(dds, 0.5),
        "p95_max_drawdown": q(dds, 0.95),
        "median_end_return": q(ends, 0.5) - 1,
        "p05_end_return": q(ends, 0.05) - 1,
        "p95_end_return": q(ends, 0.95) - 1,
        "prob_end_below_start": losses_ / sims,
        "standard_error_of_limit_prob": math.sqrt(max(hits / sims * (1 - hits / sims), 1e-12) / sims),
        "notes": notes + ["Assumes trades are independent. If losses cluster, real drawdowns are deeper."],
    }
    if keep_paths:
        out["paths"] = paths
    return out


def wilson(wins, trades, conf=0.95, breakeven=None):
    if trades <= 0 or not 0 <= wins <= trades:
        raise ValueError("need 0 <= wins <= trades and trades > 0")
    z = z_of(conf)
    p = wins / trades
    denom = 1 + z * z / trades
    centre = (p + z * z / (2 * trades)) / denom
    half = z * math.sqrt(p * (1 - p) / trades + z * z / (4 * trades * trades)) / denom
    out = {"win_rate": p, "confidence": conf, "low": centre - half, "high": centre + half, "trades": trades}
    if breakeven is not None:
        out["breakeven_win_rate"] = breakeven
        out["range_includes_breakeven"] = (centre - half) <= breakeven
    return out


def sample_needed(mean_r, sd_r, t=2.0):
    if mean_r <= 0:
        return {"trades_needed": None, "notes": ["Average R is zero or negative: no sample size makes it a real edge."]}
    if sd_r <= 0:
        raise ValueError("standard deviation must be > 0")
    n = math.ceil((t * sd_r / mean_r) ** 2)
    return {"mean_R": mean_r, "sd_R": sd_r, "t_target": t, "trades_needed": n}


def r_stats(r_values):
    n = len(r_values)
    m = statistics.fmean(r_values)
    sd = statistics.stdev(r_values) if n > 1 else 0.0
    wins = sum(1 for r in r_values if r > 0)
    t = m / (sd / math.sqrt(n)) if sd > 0 else float("inf")
    return {"trades": n, "wins": wins, "win_rate": wins / n, "mean_R": m, "sd_R": sd,
            "t_stat": t, "sqn_capped_100": math.sqrt(min(n, 100)) * m / sd if sd > 0 else float("inf")}


# ---------------------------------------------------------------- verdict rules
# Thresholds are proposed defaults documented in references/verdict-rules.md.
RULES = {
    "danger_risk_pct": 0.05,
    "warning_risk_pct": 0.02,
    "warning_min_trades": 100,
    "warning_liq_daily_moves": 3.0,
}


def check(risk_pct=None, leverage=None, has_stop=True, stop_beyond_liq=None,
          borrowed=False, chasing=False, win_rate=None, avg_win=None, avg_loss=1.0,
          cost=0.0, trades=None, wins=None, daily_move=None, mmr=0.005, kelly_f=None):
    # reject impossible inputs instead of giving a verdict on nonsense
    if risk_pct is not None:
        if risk_pct <= 0:
            raise ValueError("risk-pct must be above 0. Use 0.01 for 1%.")
        if risk_pct >= 1:
            raise ValueError(f"risk-pct {risk_pct:g} is 100% or more. If you meant {risk_pct:g}%, use {risk_pct / 100:g}.")
    if win_rate is not None and not 0 <= win_rate <= 1:
        raise ValueError("win-rate must be between 0 and 1. Use 0.55 for 55%.")
    if avg_win is not None and avg_win <= 0:
        raise ValueError("avg-win must be above 0.")
    if avg_loss is None or avg_loss <= 0:
        raise ValueError("avg-loss must be above 0 (a positive number).")
    if cost is not None and cost < 0:
        raise ValueError("cost cannot be negative.")
    if leverage is not None and leverage < 1:
        raise ValueError("leverage must be 1 or more.")
    if not 0 <= mmr < 1:
        raise ValueError("mmr must be between 0 and 1. Use 0.005 for 0.5%.")
    if daily_move is not None and not 0 < daily_move < 1:
        raise ValueError("daily-move must be between 0 and 1. Use 0.03 for 3%.")
    if trades is not None and trades < 1:
        raise ValueError("trades must be 1 or more.")
    if wins is not None and (wins < 0 or (trades is not None and wins > trades)):
        raise ValueError("wins must be between 0 and the number of trades.")
    if wins is not None and trades is None:
        raise ValueError("give --trades with --wins.")
    danger, warning, ok = [], [], []
    if borrowed:
        danger.append("Money is borrowed or needed for bills. Losses here cost more than the trade.")
    if chasing:
        danger.append("Trading to win back losses. This is the pattern most linked to big losses and gambling harm.")
    if risk_pct is not None:
        if risk_pct >= RULES["danger_risk_pct"]:
            danger.append(f"Risk per trade {pct(risk_pct)} is 5% or more. Ten losses in a row would cost {pct(1 - (1 - risk_pct) ** 10, 0)}.")
        elif risk_pct > RULES["warning_risk_pct"]:
            warning.append(f"Risk per trade {pct(risk_pct)} is between 2% and 5%. Ten losses in a row would cost {pct(1 - (1 - risk_pct) ** 10, 0)}.")
        else:
            ok.append(f"Risk per trade {pct(risk_pct)} is at or below 2%.")
    if leverage is not None and leverage > 1 and not has_stop:
        danger.append(f"No stop on a {leverage:g}x leveraged position.")
    if stop_beyond_liq:
        danger.append("The stop sits beyond the liquidation price, so the exchange closes the trade first.")
    if leverage is not None and leverage > 1:
        liq = liquidation(leverage, mmr)["move_to_liquidation"]
        if liq <= 0:
            danger.append(f"At {leverage:g}x with {pct(mmr)} maintenance margin, the position is liquidated as soon as it opens.")
        elif daily_move:
            if liq < RULES["warning_liq_daily_moves"] * daily_move:
                warning.append(f"At {leverage:g}x, a {pct(liq)} move liquidates you. That is under 3 normal daily moves ({pct(daily_move)} each).")
        elif liq < 0.05:
            warning.append(f"At {leverage:g}x, a {pct(liq)} move against you liquidates the position.")
    edge_ok = True
    if win_rate is not None and avg_win is not None:
        e = expectancy(win_rate, avg_win, avg_loss, cost)
        edge_ok = e["expectancy_net_R"] > 0
        if not edge_ok:
            danger.append(f"Expected result per trade after costs is {e['expectancy_net_R']:.3f}R: the numbers lose money over time.")
        else:
            ok.append(f"Expected result per trade after costs is +{e['expectancy_net_R']:.3f}R.")
        if trades and wins is not None:
            w = wilson(wins, trades, breakeven=e["breakeven_win_rate_net"])
            if w["range_includes_breakeven"]:
                warning.append(f"With {trades} trades, your true win rate could be as low as {pct(w['low'])}, which is at or below break-even ({pct(e['breakeven_win_rate_net'])}).")
        if kelly_f is None and edge_ok:
            # binary Kelly with costs: a win pays b - c, a loss costs 1 + c (in R)
            wpay, lcost = e["payoff_ratio_b"] - cost, 1 + cost
            kelly_f = win_rate / lcost - (1 - win_rate) / wpay if wpay > 0 else 0.0
    if trades is not None and trades < RULES["warning_min_trades"]:
        warning.append(f"Only {trades} trades. That is too few to tell skill from luck.")
    elif trades is not None:
        ok.append(f"{trades} trades is enough to start judging the record.")
    if edge_ok and kelly_f is not None and risk_pct is not None and kelly_f > 0 and risk_pct > kelly_f:
        danger.append(f"Risk per trade is above full Kelly ({pct(kelly_f)}). Past that point, more risk means less growth and much deeper drawdowns.")
    elif edge_ok and kelly_f is not None and risk_pct is not None and kelly_f > 0 and risk_pct > kelly_f / 2 + 1e-12:
        warning.append(f"Risk per trade is above half Kelly ({pct(kelly_f / 2)}). Above that, extra risk adds little growth and a lot of drawdown.")
    edge_checked = win_rate is not None and avg_win is not None
    not_checked = []
    if risk_pct is None:
        not_checked.append("risk per trade (--risk-pct)")
    if not edge_checked:
        not_checked.append("edge: needs both win rate and average win (--win-rate, --avg-win)")
    if trades is None:
        not_checked.append("sample size (--trades)")
    # a trade count alone says nothing about risk, so it cannot earn SAFE
    measured = risk_pct is not None or edge_checked or (leverage is not None and leverage > 1) \
        or borrowed or chasing or stop_beyond_liq
    if danger:
        verdict = "DANGER"
    elif warning:
        verdict = "WARNING"
    elif not measured:
        verdict = "NO VERDICT"
    else:
        verdict = "SAFE"
    meaning = {"SAFE": "The numbers you gave hold up. It does not mean any trade is good.",
               "WARNING": "It can work, but one or more numbers leave little room for error.",
               "DANGER": "As described, this is likely to cause a large loss.",
               "NO VERDICT": "Not enough to judge: no risk per trade, edge or leverage was given. Answer with \"Short answer\" and ask for the numbers."}[verdict]
    if verdict in ("SAFE", "WARNING") and not_checked:
        meaning += " Based only on what was given; say what was not checked."
    return {"verdict": verdict, "danger": danger, "warning": warning, "passed": ok,
            "not_checked": not_checked, "meaning": meaning}


# ---------------------------------------------------------------- CLI

def build_parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, help_):
        p = sub.add_parser(name, help=help_)
        p.add_argument("--json", action="store_true", help="print JSON")
        return p

    p = add("expectancy", "edge per trade and break-even win rate")
    p.add_argument("--win-rate", type=float, required=True, help="0.55 = 55%%")
    p.add_argument("--avg-win", type=float, required=True, help="average win in R (or money)")
    p.add_argument("--avg-loss", type=float, default=1.0, help="average loss as a positive number (default 1R)")
    p.add_argument("--cost", type=float, default=0.0, help="round-trip cost in R (see costs)")

    p = add("costs", "round-trip cost as a fraction of 1R")
    p.add_argument("--stop", type=float, required=True, help="stop distance, same unit as costs")
    for k in ("commission", "spread", "slippage", "funding"):
        p.add_argument(f"--{k}", type=float, default=0.0)

    p = add("size", "position size from risk %% and stop")
    p.add_argument("--account", type=float, required=True)
    p.add_argument("--risk-pct", type=float, required=True, help="0.01 = 1%%")
    p.add_argument("--entry", type=float, required=True)
    p.add_argument("--stop", type=float, required=True)
    p.add_argument("--point-value", type=float, default=1.0, help="money per 1.0 price move per unit")

    p = add("recovery", "gain needed after a loss")
    p.add_argument("--loss-pct", type=float, required=True, help="0.3 = 30%%")

    p = add("streak", "losing streak odds")
    p.add_argument("--loss-rate", type=float, required=True, help="0.45 = 45%% of trades lose")
    p.add_argument("--trades", type=int, default=100)
    p.add_argument("--run", type=int, help="streak length to test")
    p.add_argument("--risk-pct", type=float, help="show what the streak costs at this risk")

    p = add("liquidation", "liquidation distance for a leveraged position")
    p.add_argument("--leverage", type=float, required=True)
    p.add_argument("--mmr", type=float, default=0.005, help="maintenance margin rate, ask the user (default 0.5%%)")
    p.add_argument("--side", default="long")
    p.add_argument("--entry", type=float)
    p.add_argument("--stop", type=float)
    p.add_argument("--fee-rate", type=float, default=0.0)

    p = add("kelly", "Kelly ceiling and drawdown odds")
    p.add_argument("--win-rate", type=float)
    p.add_argument("--payoff", type=float, help="average win / average loss")
    p.add_argument("--trades-file", help="file of R results")
    p.add_argument("--fraction-used", type=float, help="risk per trade actually used, 0.02 = 2%%")

    p = add("montecarlo", "drawdown simulation")
    p.add_argument("--risk-pct", type=float, required=True)
    p.add_argument("--trades-file")
    p.add_argument("--win-rate", type=float)
    p.add_argument("--avg-win", type=float)
    p.add_argument("--avg-loss", type=float, default=1.0)
    p.add_argument("--horizon", type=int, default=250)
    p.add_argument("--sims", type=int, default=5000)
    p.add_argument("--dd-limit", type=float, default=0.3)
    p.add_argument("--seed", type=int, default=7)

    p = add("wilson", "win-rate confidence range")
    p.add_argument("--wins", type=int, required=True)
    p.add_argument("--trades", type=int, required=True)
    p.add_argument("--conf", type=float, default=0.95)
    p.add_argument("--breakeven", type=float)

    p = add("sample", "trades needed for a clear edge")
    p.add_argument("--mean", type=float, help="average R per trade")
    p.add_argument("--sd", type=float, help="standard deviation of R")
    p.add_argument("--trades-file")
    p.add_argument("--t", type=float, default=2.0)

    p = add("stats", "summary of a file of R results")
    p.add_argument("--trades-file", required=True)

    p = add("check", "verdict rules")
    p.add_argument("--risk-pct", type=float)
    p.add_argument("--leverage", type=float)
    p.add_argument("--no-stop", action="store_true")
    p.add_argument("--stop-beyond-liq", action="store_true")
    p.add_argument("--borrowed", action="store_true", help="loan, credit card, rent or bill money")
    p.add_argument("--chasing", action="store_true", help="trying to win back losses")
    p.add_argument("--win-rate", type=float)
    p.add_argument("--avg-win", type=float)
    p.add_argument("--avg-loss", type=float, default=1.0)
    p.add_argument("--cost", type=float, default=0.0)
    p.add_argument("--trades", type=int)
    p.add_argument("--wins", type=int)
    p.add_argument("--daily-move", type=float, help="typical daily price move, 0.03 = 3%%")
    p.add_argument("--mmr", type=float, default=0.005)
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    try:
        if a.cmd == "expectancy":
            r = expectancy(a.win_rate, a.avg_win, a.avg_loss, a.cost)
        elif a.cmd == "costs":
            r = costs(a.stop, a.commission, a.spread, a.slippage, a.funding)
        elif a.cmd == "size":
            r = position_size(a.account, a.risk_pct, a.entry, a.stop, a.point_value)
        elif a.cmd == "recovery":
            r = recovery(a.loss_pct)
        elif a.cmd == "streak":
            r = streak(a.loss_rate, a.trades, a.run, a.risk_pct)
        elif a.cmd == "liquidation":
            r = liquidation(a.leverage, a.mmr, a.side, a.entry, a.stop, a.fee_rate)
        elif a.cmd == "kelly":
            rv = read_r_file(a.trades_file) if a.trades_file else None
            r = kelly(a.win_rate, a.payoff, rv, a.fraction_used)
        elif a.cmd == "montecarlo":
            rv = read_r_file(a.trades_file) if a.trades_file else None
            r = montecarlo(a.risk_pct, rv, a.win_rate, a.avg_win, a.avg_loss,
                           a.horizon, a.sims, a.dd_limit, a.seed)
        elif a.cmd == "wilson":
            r = wilson(a.wins, a.trades, a.conf, a.breakeven)
        elif a.cmd == "sample":
            if a.trades_file:
                s = r_stats(read_r_file(a.trades_file))
                r = sample_needed(s["mean_R"], s["sd_R"], a.t)
            else:
                if a.mean is None or a.sd is None:
                    raise ValueError("give --mean and --sd, or --trades-file")
                r = sample_needed(a.mean, a.sd, a.t)
        elif a.cmd == "stats":
            r = r_stats(read_r_file(a.trades_file))
        elif a.cmd == "check":
            r = check(a.risk_pct, a.leverage, not a.no_stop, a.stop_beyond_liq, a.borrowed,
                      a.chasing, a.win_rate, a.avg_win, a.avg_loss, a.cost, a.trades, a.wins,
                      a.daily_move, a.mmr)
        else:
            raise ValueError("unknown command")
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    emit(r, a.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
