#!/usr/bin/env python3
"""Animated risk charts for the playsafe skill.

Writes one self-contained HTML file (inline SVG, CSS and a little JS, no
network, no CDN). Standard library only. Numbers come from risk_calc.py.

Usage
  python3 make_visual.py <chart> [options] --out chart.html

Charts
  fan         Monte Carlo account paths at your risk vs a lower risk
  sizing      chance of a big drawdown as risk per trade grows
  breakeven   win rate needed for each payoff, with your point
  costs       how costs shrink the edge (waterfall)
  recovery    gain needed to get back to even after each loss
  streak      what a losing streak does at 1%, 2%, 5%, 10% risk
  liquidation how far price can move before each leverage is liquidated
  luck        is the win rate real or luck? (needs --logged-trades)

Every chart draws two scenes on the same axes: "What happens now" (the
user's numbers) and "With the suggested fix" (the one change PlaySafe
suggests, set with the --fix-* options or sensible defaults). Buttons switch
between them, each switch replays the animation, and a strip shows the key
number before and after. Open the file with #fix to start on the fix, or
#auto to switch every few seconds. #t3 opens the third tab and #tabs scrolls
to the tab bar; they combine, for example #fix-t2-tabs.

With --chain, a "safety chain" sits above the chart: nine checks in order
(edge, test on new data, win rate, win size vs loss size, average result,
chance of a wipe-out, bet size ceiling, practice runs, costs). Green passes,
red is not passing, blue is missing because the user did not say. The chain
switches with the scenes, and links the fix turns green are marked "Fixed".
Every red link also gets its own chart tab (wipe-out -> streak or liquidation,
practice runs -> fan, bet size ceiling -> sizing, costs -> costs, edge, win
rate, payoff or average result -> breakeven, test on new data -> luck), so
pass all the user's numbers in one call. Clicking a link opens its tab.
Motion is skipped for people who set
"reduce motion" on their device.
"""
import argparse
import html
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import risk_calc as rc  # noqa: E402

W, H = 760, 420
M = dict(l=70, r=24, t=22, b=56)
# chart colours by role; themed() maps each to a light/dark CSS variable
NAVY, BLUE, RED, GREEN, AMBER, GREY = "#1B2A4A", "#1F6FEB", "#E63946", "#2BA84A", "#FFB800", "#9AA6B8"


def esc(s):
    return html.escape(str(s), quote=True)


def nice_ticks(lo, hi, n=5):
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=10 * mag)
    start = math.floor(lo / step) * step
    ticks = []
    v = start
    while True:
        ticks.append(round(v, 10))
        if v >= hi - step * 0.001:
            break
        v += step
    return ticks


class Frame:
    """A plot area with linear scales, grid and axes."""

    def __init__(self, x0, x1, y0, y1, w=W, h=H, m=M, xfmt=str, yfmt=str, xlabel="", ylabel="", ox=0, oy=0, ylog=False):
        self.ylog = ylog
        self.xt = nice_ticks(x0, x1)
        if ylog:
            cand = [0.1, 0.2, 0.25, 0.5, 0.7, 1, 1.5, 2, 3, 5, 10, 20, 50, 100]
            self.yt = [c for c in cand if y0 <= c <= y1]
        else:
            self.yt = nice_ticks(y0, y1)
        self.x0, self.x1 = self.xt[0], self.xt[-1]
        self.y0, self.y1 = (y0, y1) if ylog else (self.yt[0], self.yt[-1])
        self.w, self.h, self.m, self.ox, self.oy = w, h, m, ox, oy
        self.xfmt, self.yfmt, self.xlabel, self.ylabel = xfmt, yfmt, xlabel, ylabel
        self.pl, self.pr = ox + m["l"], ox + w - m["r"]
        self.pt, self.pb = oy + m["t"], oy + h - m["b"]

    def X(self, v):
        return self.pl + (v - self.x0) / (self.x1 - self.x0) * (self.pr - self.pl)

    def Y(self, v):
        v = min(max(v, self.y0), self.y1)
        if self.ylog:
            f = (math.log(v) - math.log(self.y0)) / (math.log(self.y1) - math.log(self.y0))
        else:
            f = (v - self.y0) / (self.y1 - self.y0)
        return self.pb - f * (self.pb - self.pt)

    def axes(self):
        s = [f'<rect x="{self.pl}" y="{self.pt}" width="{self.pr - self.pl}" height="{self.pb - self.pt}" class="plot"/>']
        for t in self.yt:
            y = self.Y(t)
            s.append(f'<line x1="{self.pl}" x2="{self.pr}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>')
            s.append(f'<text x="{self.pl - 8}" y="{y + 4:.1f}" class="tick" text-anchor="end">{esc(self.yfmt(t))}</text>')
        for t in self.xt:
            x = self.X(t)
            s.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{self.pb}" y2="{self.pb + 5}" class="axis"/>')
            s.append(f'<text x="{x:.1f}" y="{self.pb + 19}" class="tick" text-anchor="middle">{esc(self.xfmt(t))}</text>')
        s.append(f'<line x1="{self.pl}" x2="{self.pr}" y1="{self.pb}" y2="{self.pb}" class="axis"/>')
        s.append(f'<line x1="{self.pl}" x2="{self.pl}" y1="{self.pt}" y2="{self.pb}" class="axis"/>')
        if self.xlabel:
            s.append(f'<text x="{(self.pl + self.pr) / 2:.1f}" y="{self.pb + 40}" class="lab" text-anchor="middle">{esc(self.xlabel)}</text>')
        if self.ylabel:
            cx, cy = self.ox + 16, (self.pt + self.pb) / 2
            s.append(f'<text transform="translate({cx},{cy:.1f}) rotate(-90)" class="lab" text-anchor="middle">{esc(self.ylabel)}</text>')
        return "".join(s)

    def path(self, pts):
        return "M" + " L".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in pts)


def line(d, color, width=2.2, delay=0.0, dur=1.4, extra="", cls="draw"):
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" pathLength="1" '
            f'class="{cls}" style="animation-delay:{delay:.2f}s;animation-duration:{dur:.2f}s" {extra}/>')


def fade(inner, delay):
    return f'<g class="fade" style="animation-delay:{delay:.2f}s">{inner}</g>'


def label(x, y, text, color=NAVY, anchor="start", cls="note", weight=None):
    w = f' font-weight="{weight}"' if weight else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" fill="{color}" text-anchor="{anchor}" class="{cls}"{w}>{esc(text)}</text>'


def legend(items, x, y):
    out = []
    for i, (txt, col, dash) in enumerate(items):
        yy = y + i * 18
        da = ' stroke-dasharray="5 4"' if dash else ""
        out.append(f'<line x1="{x}" x2="{x + 22}" y1="{yy}" y2="{yy}" stroke="{col}" stroke-width="2.5"{da}/>')
        out.append(label(x + 28, yy + 4, txt, "#2B3A55", cls="tick"))
    return "".join(out)


P0 = lambda v: f"{v * 100:.0f}%"
P1 = lambda v: f"{v * 100:.1f}%"


# ---------------------------------------------------------------- charts
#
# Each chart is drawn twice: "now" (the user's numbers) and "fix" (the change
# PlaySafe suggests). Both scenes share the same axes, so switching between them
# shows the real difference. A chart function gets (a, o, mode): a = the numbers
# for this scene, o = the other scene's numbers (or None), mode = "now" or "fix".
# It returns (svg body, caption, sub-caption, key), where key = (metric, value).

WHO = {"now": "You", "fix": "With the fix"}
_MC = {}


# Same run size and seed as risk_calc.py montecarlo, so every number the chart
# prints matches the number the answer quotes from the calculator.
SIMS = 5000


def mc_cached(risk, a, sims=SIMS, keep=0):
    k = (risk, a.win_rate, a.avg_win, a.avg_loss, a.horizon, a.dd_limit, a.seed, sims, keep)
    if k not in _MC:
        _MC[k] = rc.montecarlo(risk, win_rate=a.win_rate, avg_win=a.avg_win, avg_loss=a.avg_loss,
                               horizon=a.horizon, sims=sims, dd_limit=a.dd_limit, seed=a.seed, keep_paths=keep)
    return dict(_MC[k])


def fan_band(risk, a):
    mc = mc_cached(risk, a, keep=1500)
    paths = mc.pop("paths")
    band = []
    for t in range(0, a.horizon + 1, max(1, a.horizon // 50)):
        col = sorted(p[min(t, len(p) - 1)] for p in paths)
        band.append((t, col[int(0.05 * len(col))], col[len(col) // 2], col[int(0.95 * len(col)) - 1]))
    return paths, band, mc


def chart_fan(a, o, mode):
    paths, band, mc = fan_band(a.risk_pct, a)
    lo = min(b[1] for b in band)
    hi = max(b[3] for b in band)
    if o is not None:
        _, ob, _ = fan_band(o.risk_pct, o)
        lo, hi = min(lo, min(b[1] for b in ob)), max(hi, max(b[3] for b in ob))
    lo, hi = max(0.05, min(lo, 1 - a.dd_limit) * 0.9), hi * 1.08
    f = Frame(0, a.horizon, lo, hi, xfmt=lambda v: f"{v:.0f}", yfmt=lambda v: f"{v * 100:.0f}",
              xlabel="Trade number", ylabel="Account (start = 100)", m=dict(l=70, r=24, t=40, b=56), ylog=True)
    hit = mc["prob_hit_drawdown_limit"]
    col = RED if hit > 0.05 else (BLUE if mode == "now" else GREEN)
    body = [f.axes(), f'<clipPath id="cf"><rect x="{f.pl}" y="{f.pt}" width="{f.pr - f.pl}" height="{f.pb - f.pt}"/></clipPath>',
            '<g clip-path="url(#cf)">']
    up = [(t, b3) for t, b1, b2, b3 in band]
    dn = [(t, b1) for t, b1, b2, b3 in reversed(band)]
    body.append(fade(f'<path d="{f.path(up)} L{f.path(dn)[1:]} Z" fill="{col}" opacity=".13"/>', 2.6))
    step = max(1, a.horizon // 60)
    for i, pth in enumerate(paths[:40]):
        pts = [(t, v) for t, v in enumerate(pth) if t % step == 0 or t == len(pth) - 1]
        d = "M" + " L".join(f"{f.X(x):.0f},{f.Y(y):.0f}" for x, y in pts)  # whole pixels: thin lines, half the bytes
        body.append(line(d, col, 1, delay=0.055 * i, dur=1.6, extra='opacity=".18"'))
    body.append(line(f.path([(b[0], b[2]) for b in band]), NAVY, 2.8, delay=2.6, dur=1.1))
    y = f.Y(1 - a.dd_limit)
    body.append(f'<line x1="{f.pl}" x2="{f.pr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{RED}" stroke-dasharray="6 4" stroke-width="1.6"/></g>')
    body.append(label(f.pr - 6, y - 6, f"-{a.dd_limit * 100:.0f}% line", RED, "end", "tick", "700"))
    body.append(label(f.pl, f.oy + 26, f"{WHO[mode]}: risk {P1(a.risk_pct)} per trade", NAVY, cls="ptitle"))
    body.append(fade(label(f.pl + 10, f.pt + 20, f"{hit * 100:.0f} in 100 runs hit the -{a.dd_limit * 100:.0f}% line", col, weight="800"), 2.4))
    cap = (f"At {P1(a.risk_pct)} risk, {hit * 100:.0f} in 100 runs fall {a.dd_limit * 100:.0f}% or more within {a.horizon} trades. "
           f"The middle result is {mc['median_end_return'] * 100:+.0f}%.")
    sub = "Each thin line is one possible future of your account. Bold line = middle outcome, shaded = 90% of outcomes. Log scale."
    return "".join(body), cap, sub, (f"Chance of a {a.dd_limit * 100:.0f}% fall", f"{hit * 100:.0f} in 100")


def chart_sizing(a, o, mode):
    grid = [0.0025, 0.005, 0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10]
    res = [mc_cached(r, a) for r in grid]
    f = Frame(0, 0.10, 0, 1, xfmt=P0, yfmt=P0, xlabel="Risk per trade (share of account lost if the stop is hit)",
              ylabel="Chance / size")
    hit = [(g, r["prob_hit_drawdown_limit"]) for g, r in zip(grid, res)]
    dd = [(g, r["p95_max_drawdown"]) for g, r in zip(grid, res)]
    body = [f.axes(), line(f.path(hit), RED, 2.6, 0.2, 1.4), line(f.path(dd), BLUE, 2.2, 0.5, 1.4, extra='stroke-dasharray="1"')]
    for g, v in hit:
        body.append(fade(f'<circle cx="{f.X(g):.1f}" cy="{f.Y(v):.1f}" r="3" fill="{RED}"/>', 1.4))
    you = mc_cached(a.risk_pct, a)
    p = you["prob_hit_drawdown_limit"]
    col = NAVY if mode == "now" else GREEN
    if o is not None:
        op = mc_cached(o.risk_pct, o)["prob_hit_drawdown_limit"]
        body.append(f'<circle cx="{f.X(min(o.risk_pct, 0.10)):.1f}" cy="{f.Y(op):.1f}" r="7" fill="none" stroke="{GREY}" stroke-width="2" stroke-dasharray="3 2"/>')
    x = f.X(min(a.risk_pct, 0.10))
    right = a.risk_pct > 0.05
    body.append(fade(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{f.pt}" y2="{f.pb}" stroke="{col}" stroke-width="1.8" stroke-dasharray="4 3"/>'
                     f'<circle cx="{x:.1f}" cy="{f.Y(p):.1f}" r="8" fill="{col}" class="pulse"/>'
                     + label(x + (-10 if right else 10), f.Y(0.06), f"{WHO[mode]}: {P1(a.risk_pct)}", col, "end" if right else "start", weight="800"), 1.8))
    body.append(legend([(f"Chance of falling {a.dd_limit * 100:.0f}% or more", RED, False),
                        ("Bad-case drawdown (worst 1 in 20)", BLUE, False)], f.pl + 16, f.pt + 44))
    cap = f"At {P1(a.risk_pct)} risk, about {p * 100:.0f} in 100 runs fall {a.dd_limit * 100:.0f}% or more within {a.horizon} trades."
    return "".join(body), cap, "Same win rate and payoff at every point. Only the size changes.", (
        f"Chance of a {a.dd_limit * 100:.0f}% fall", f"{p * 100:.0f} in 100")


def chart_breakeven(a, o, mode):
    f = Frame(0, 4.0, 0, 1, xfmt=lambda v: f"{v:g}", yfmt=P0, xlabel="Payoff: average win / average loss", ylabel="Win rate")
    bs = [0.05 + i * 0.02 for i in range(198)]
    gross = [(b, 1 / (1 + b)) for b in bs]
    net = [(b, (1 + a.cost) / (1 + b)) for b in bs]
    top = [(b, 1) for b in reversed(bs)]
    body = [f.axes(),
            fade(f'<path d="{f.path(net)} L{f.path(top)[1:]} Z" fill="{GREEN}" opacity=".10"/>', 1.2),
            fade(f'<path d="{f.path(net)} L{f.X(bs[-1]):.1f},{f.Y(0):.1f} L{f.X(bs[0]):.1f},{f.Y(0):.1f} Z" fill="{RED}" opacity=".07"/>', 1.2),
            line(f.path(gross), GREY, 1.6, 0.1, 1.2, extra='stroke-dasharray="5 4"'),
            line(f.path(net), RED, 2.6, 0.3, 1.2),
            fade(label(f.X(3.0), f.Y(0.75), "Makes money", GREEN, weight="700") + label(f.X(0.5), f.Y(0.12), "Loses money", RED, weight="700"), 1.4)]
    b = a.avg_win / a.avg_loss
    e = rc.expectancy(a.win_rate, a.avg_win, a.avg_loss, a.cost)
    if o is not None:  # a faint dot where the other scene sits, so the move is visible
        ob = o.avg_win / o.avg_loss
        body.append(f'<circle cx="{f.X(min(max(ob, 0.05), 4.0)):.1f}" cy="{f.Y(o.win_rate):.1f}" r="6" fill="none" stroke="{GREY}" stroke-width="2" stroke-dasharray="3 2"/>')
    x, y = f.X(min(max(b, 0.05), 4.0)), f.Y(a.win_rate)
    ok = e["expectancy_net_R"] > 0
    col = GREEN if ok else RED
    yb = f.Y(e["breakeven_win_rate_net"])
    body.append(fade(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y:.1f}" y2="{yb:.1f}" stroke="{col}" stroke-width="2" stroke-dasharray="3 3"/>'
                     f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="{col}" class="pulse"/>'
                     + label(x + 14, y + 18, f"{WHO[mode]}: win {P0(a.win_rate)}, payoff {b:.2f}", col, weight="800")
                     + label(x + 14, y + 34, f"Needed with costs: {P1(e['breakeven_win_rate_net'])}", RED, cls="tick"), 1.8))
    body.append(legend([("Break-even with costs", RED, False), ("Break-even, no costs", GREY, True)], f.X(2.4), f.pt + 20))
    verdict = "above" if ok else "below"
    cap = (f"Win {P0(a.win_rate)} with a payoff of {b:.2f}: with costs you need {P1(e['breakeven_win_rate_net'])}, "
           f"so you are {verdict} the line by {abs(e['margin_over_breakeven_pp']):.1f} points.")
    return "".join(body), cap, "A high win rate means nothing on its own. It has to sit above the line for your payoff.", (
        "Average result per trade", f"{e['expectancy_net_R']:+.2f}R")


def cost_parts(a):
    parts = [("Commission", a.commission), ("Spread", a.spread), ("Slippage", a.slippage), ("Funding", a.funding)]
    return [(n, v / a.stop) for n, v in parts if v]


def chart_costs(a, o, mode):
    parts = cost_parts(a)
    gross = a.gross
    net = gross - sum(v for _, v in parts)
    steps = [("Edge before costs", gross, 0, gross, BLUE)]
    run = gross
    for n, v in parts:
        steps.append((n, -v, run - v, run, AMBER))
        run -= v
    steps.append(("Edge after costs", net, min(0, net), max(0, net), GREEN if net > 0 else RED))
    lo, hi = min(0, net), gross
    if o is not None:
        onet = o.gross - sum(v for _, v in cost_parts(o))
        lo, hi = min(lo, onet), max(hi, o.gross)
    lo, hi = min(0, lo * 1.25), hi * 1.12
    n = len(steps)
    f = Frame(0, n, lo, hi, xfmt=lambda v: "", yfmt=lambda v: f"{v:.2f}R", ylabel="Result per trade (R)")
    f.xt = []
    body = [f.axes()]
    bw = (f.pr - f.pl) / n * 0.62
    for i, (name, val, b0, b1, col) in enumerate(steps):
        cx = f.pl + (i + 0.5) * (f.pr - f.pl) / n
        y0, y1 = f.Y(b1), f.Y(b0)
        body.append(f'<rect x="{cx - bw / 2:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{max(1, y1 - y0):.1f}" fill="{col}" rx="10" class="grow" style="animation-delay:{0.3 * i:.2f}s"/>')
        txt = f"{val:+.3f}R" if 0 < i < n - 1 else f"{val:.3f}R"
        body.append(fade(label(cx, y0 - 6, txt, "#2B3A55", "middle", "tick", "700"), 0.3 * i + 0.4))
        body.append(label(cx, f.pb + 18, name, "#52607A", "middle", "tick"))
    zy = f.Y(0)
    body.append(f'<line x1="{f.pl}" x2="{f.pr}" y1="{zy:.1f}" y2="{zy:.1f}" stroke="#2B3A55" stroke-width="1"/>')
    share = (gross - net) / gross if gross > 0 else 0
    cap = f"{WHO[mode]}: costs take {share * 100:.0f}% of the edge. {gross:.3f}R before costs becomes {net:.3f}R after."
    return "".join(body), cap, f"1R = the stop distance ({a.stop:g}). The tighter the stop, the bigger the same fee looks.", (
        "Edge left after costs", f"{net:+.3f}R")


def chart_recovery(a, o, mode):
    f = Frame(0, 0.9, 0, 4, xfmt=P0, yfmt=P0, xlabel="Loss from the top of your account", ylabel="Gain needed to get back")
    pts = [(x / 100, (x / 100) / (1 - x / 100)) for x in range(0, 81)]
    body = [f.axes(), line(f.path(pts), RED, 2.8, 0.1, 1.6)]
    for i, l in enumerate((0.1, 0.2, 0.3, 0.5, 0.75)):
        g = l / (1 - l)
        x, y = f.X(l), f.Y(g)
        body.append(fade(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{RED}"/>'
                         + label(x - 6, y - 10, f"-{l * 100:.0f}% needs +{g * 100:.0f}%", "#2B3A55", "end", "tick"), 0.5 + 0.25 * i))
    body.append(label(f.pl + 10, f.pt + 16, "(90% loss needs +900%, off the chart)", GREY, "start", "tick"))
    if a.loss_pct is None:
        return "".join(body), "Losses and gains are not equal: a 50% loss needs a 100% gain to recover.", \
            "The deeper the hole, the faster the climb back gets out of reach.", None
    g = a.loss_pct / (1 - a.loss_pct)
    col = NAVY if mode == "now" else GREEN
    if o is not None and o.loss_pct is not None:
        og = o.loss_pct / (1 - o.loss_pct)
        body.append(f'<circle cx="{f.X(o.loss_pct):.1f}" cy="{f.Y(og):.1f}" r="8" fill="none" stroke="{GREY}" stroke-width="2" stroke-dasharray="3 2"/>')
    pc = (lambda v: f"{v * 100:.1f}%") if a.loss_pct < 0.1 else P0  # 6.5% needs 7.0%, not "7% needs 7%"
    x, y = f.X(a.loss_pct), f.Y(g)
    body.append(fade(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{col}" class="pulse"/>'
                     + label(x + 14, y + 4, f"{WHO[mode]}: -{pc(a.loss_pct)} needs +{pc(g)}", col, weight="800"), 1.9))
    cap = f"A {pc(a.loss_pct)} loss needs a {pc(g)} gain just to get back to where you started."
    return "".join(body), cap, "The deeper the hole, the faster the climb back gets out of reach.", ("Gain needed to get back", f"+{pc(g)}")


def chart_streak(a, o, mode):
    risks = {0.01, 0.02, 0.05, 0.10, a.risk_pct}
    if o is not None:
        risks.add(o.risk_pct)
    risks = sorted(risks)
    k = a.run
    f = Frame(0, k, 0, 1, xfmt=lambda v: f"{v:.0f}", yfmt=P0, xlabel="Losses in a row", ylabel="Account left",
              m=dict(l=70, r=58, t=22, b=56))
    body = [f.axes()]
    items = []
    for i, r in enumerate(risks):
        pts = [(j, (1 - r) ** j) for j in range(k + 1)]
        mine = abs(r - a.risk_pct) < 1e-12
        other = o is not None and abs(r - o.risk_pct) < 1e-12 and not mine
        col = (NAVY if mode == "now" else GREEN) if mine else ("#F2A7AE" if mode == "fix" else "#9FD8AE") if other else "#C9D3E0"
        dash = ' stroke-dasharray="6 5"' if other else ""
        if other:  # the other scene as a dashed ghost, so the change is visible
            body.append(fade(f'<path d="{f.path(pts)}" fill="none" stroke="{col}" stroke-width="2.4"{dash}/>', 0.3))
        else:
            body.append(line(f.path(pts), col, 3.6 if mine else 1.6, 0.6 if mine else 0.1 * i, 1.4))
        if other:
            items.append((("Now" if mode == "fix" else "With the fix") + f": {P1(r)}", col, True))
        left = (1 - r) ** k
        body.append(fade(label(f.pr + 8, f.Y(left) + 4, f"{left * 100:.0f}%", col if (mine or other) else GREY, "start", "tick", "800" if mine else None), 1.8 if mine else 1.2))
        if mine:
            items.append((f"{WHO[mode]}: {P1(r)} per trade", col, False))
    items.append(("Other sizes, for scale", "#C9D3E0", False))
    body.append(legend(items, f.pl + 16, f.Y(0.25)))
    left = (1 - a.risk_pct) ** k
    odds = rc.prob_run_at_least(a.trades, a.loss_rate, k) if a.loss_rate else None
    extra = f" With {P0(a.loss_rate)} losing trades, a run of {k} shows up in {odds * 100:.0f} of 100 stretches of {a.trades} trades." if odds is not None else ""
    cap = f"{k} losses in a row at {P1(a.risk_pct)} risk leave {left * 100:.0f}% of the account.{extra}"
    return "".join(body), cap, "Streaks are normal, not bad luck. Size so that a long one does not end the game.", (
        f"Left after {k} losses in a row", f"{left * 100:.0f}%")


def chart_liquidation(a, o, mode):
    levs = {2, 5, 10, 20, 50, 100, a.leverage}
    if o is not None:
        levs.add(o.leverage)
    levs = sorted(levs)
    dist = [(L, rc.liquidation(L, a.mmr, "long")["move_to_liquidation"]) for L in levs]
    d5 = rc.liquidation(5, a.mmr, "long")["move_to_liquidation"]
    depth = min(0.5, max(0.12, d5 * 1.15, (a.daily_move or 0) * 3.5))
    # make room for both scenes' own leverage, so neither bar is cut off
    for L in (a.leverage, o.leverage if o is not None else a.leverage):
        dl = rc.liquidation(L, a.mmr, "long")["move_to_liquidation"]
        if dl <= 0.9:
            depth = max(depth, min(0.9, dl * 1.12))
    n = len(levs)
    f = Frame(0, n, -depth, 0, xfmt=lambda v: "", yfmt=lambda v: f"{abs(v) * 100:.0f}%" if abs(v) < 1e-9 else f"{v * 100:.0f}%", ylabel="Price move against you")
    f.xt = []
    body = [f.axes()]
    dur = 5.0
    body.append(f'<g class="sweep" style="--y0:{f.Y(0):.1f}px;--y1:{f.Y(f.y0):.1f}px;animation-duration:{dur}s">'
                f'<line x1="{f.pl}" x2="{f.pr}" y1="0" y2="0" stroke="{NAVY}" stroke-width="2"/>'
                f'<text x="{f.pr - 4}" y="-6" text-anchor="end" class="tick" fill="{NAVY}">price</text></g>')
    bw = (f.pr - f.pl) / n * 0.5
    mcol = NAVY if mode == "now" else GREEN
    for i, (L, d) in enumerate(dist):
        cx = f.pl + (i + 0.5) * (f.pr - f.pl) / n
        mine = L == a.leverage
        beyond = d > depth
        y = f.Y(-d)
        t_hit = dur * min(1, d / -f.y0)
        fill = (BLUE if mode == "now" else GREEN) if mine else BLUE
        body.append(f'<rect x="{cx - bw / 2:.1f}" y="{f.Y(0):.1f}" width="{bw:.1f}" height="{max(1, y - f.Y(0)):.1f}" fill="{fill}" rx="10" opacity="{0.7 if mine else 0.2}"/>')
        if beyond:
            body.append(label(cx, f.pb - 10, "off chart", "#52607A", "middle", "tick"))
        else:
            body.append(f'<line x1="{cx - bw / 2 - 6:.1f}" x2="{cx + bw / 2 + 6:.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{RED}" stroke-width="{3 if mine else 2}"/>')
            body.append(f'<g class="pop" style="animation-delay:{t_hit:.2f}s">' + label(cx, y + 16, "liquidated", RED, "middle", "tick", "700") + "</g>")
        other = o is not None and L == o.leverage and not mine
        who = f" ({'you' if mode == 'now' else 'fix'})" if mine else (f" ({'now' if mode == 'fix' else 'fix'})" if other else "")
        body.append(label(cx, f.pb + 18, f"{L:g}x{who}", mcol if mine else "#52607A", "middle", "tick", "800" if mine else None))
        body.append(label(cx, (f.pb - 28) if beyond else (y - 6), f"-{d * 100:.1f}%", "#2B3A55", "middle", "tick", "700"))
    if a.daily_move:
        y = f.Y(-a.daily_move)
        body.append(f'<line x1="{f.pl}" x2="{f.pr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{AMBER}" stroke-dasharray="6 4" stroke-width="1.8"/>')
        # key in the bottom-right corner, clear of the bars and their labels
        ky = f.pb - 28
        body.append(f'<line x1="{f.pr - 214}" x2="{f.pr - 186}" y1="{ky - 4}" y2="{ky - 4}" stroke="{AMBER}" stroke-dasharray="6 4" stroke-width="1.8"/>')
        body.append(label(f.pr - 180, ky, f"a normal day: -{a.daily_move * 100:.1f}%", AMBER, cls="tick", weight="700"))
    d_you = rc.liquidation(a.leverage, a.mmr, "long")["move_to_liquidation"]
    cap = f"At {a.leverage:g}x, a {d_you * 100:.1f}% move against you wipes out the position." + (
        f" That is {d_you / a.daily_move:.1f} normal days." if a.daily_move else "")
    return "".join(body), cap, f"Long positions, maintenance margin {a.mmr * 100:.1f}%. Fees, funding and margin tiers make real liquidation come sooner.", (
        "Move that wipes you out", f"-{d_you * 100:.1f}%")


def breakeven_rate(a):
    """Win rate where the average trade is zero: p*W = (1-p)*L + cost."""
    return (a.avg_loss + a.cost) / (a.avg_win + a.avg_loss)


def chart_luck(a, o, mode):
    """Is the win rate real or luck? The 95% range of the true win rate after N logged trades."""
    if not a.logged_trades:
        raise ValueError("luck needs --logged-trades (how many trades the win rate comes from)")
    be = breakeven_rate(a)
    def rng(n):
        w = rc.wilson(round(a.win_rate * n), n)
        return w["low"], w["high"]
    lo, hi = rng(a.logged_trades)
    olo, ohi = rng(o.logged_trades) if o is not None else (lo, hi)
    x0 = max(0.0, math.floor(min(lo, olo, be) * 10 - 0.5) / 10)
    x1 = min(1.0, math.ceil(max(hi, ohi, be) * 10 + 0.5) / 10)
    L, R = 110, 730
    X = lambda v: L + (v - x0) / (x1 - x0) * (R - L)
    body = []
    t = x0
    while t <= x1 + 1e-9:
        x = X(t)
        body.append(f'<line class="grid" x1="{x:.1f}" y1="44" x2="{x:.1f}" y2="330"/>'
                    f'<text class="tick" x="{x:.1f}" y="352" text-anchor="middle">{t * 100:.0f}%</text>')
        t += 0.1
    body.append(f'<text class="lab" x="{(L + R) / 2}" y="388" text-anchor="middle">Your real win rate could be anywhere on the bar (95% range)</text>')
    xb = X(be)
    body.append(f'<line x1="{xb:.1f}" y1="38" x2="{xb:.1f}" y2="334" stroke="{RED}" stroke-width="2.5" stroke-dasharray="6 5"/>')
    body.append(label(xb + 6, 32, f"break-even {be * 100:.0f}%", RED, weight="800"))

    def bar(n, l, h, y, delay):
        red = max(0.0, min(xb, X(h)) - X(l))
        s = (f'<rect x="{X(l):.1f}" y="{y - 16}" width="{X(h) - X(l):.1f}" height="32" rx="16" fill="{GREEN}" opacity=".85"/>'
             + (f'<rect x="{X(l):.1f}" y="{y - 16}" width="{red:.1f}" height="32" rx="16" fill="{RED}"/>' if red > 0 else "")
             + f'<circle cx="{X(a.win_rate):.1f}" cy="{y}" r="9" fill="{NAVY}" stroke="#fff" stroke-width="3"/>'
             f'<text class="note" x="{L - 12}" y="{y + 5}" text-anchor="end" font-weight="800">{n} trades</text>'
             f'<text class="note" x="{X(h) + 10:.1f}" y="{y + 5}" font-weight="800">{l * 100:.0f}% to {h * 100:.0f}%</text>')
        return fade(s, delay)

    clear = lo > be
    if mode == "fix" and o is not None:
        body.append(fade(f'<rect x="{X(olo):.1f}" y="96" width="{X(ohi) - X(olo):.1f}" height="28" rx="14" fill="none" stroke="#B7C6D6" stroke-width="2.5" stroke-dasharray="6 5"/>'
                         f'<text class="tick" x="{L - 12}" y="114" text-anchor="end">{o.logged_trades} trades</text>'
                         f'<text class="tick" x="{X(ohi) + 8:.1f}" y="114">{olo * 100:.0f}% to {ohi * 100:.0f}% (now)</text>', 0.2))
        body.append(bar(a.logged_trades, lo, hi, 200, 0.5))
        note = ("The whole bar clears break-even: more than luck." if clear else "Still overlaps break-even: more trades alone won't prove it.")
        body.append(fade(label(X(lo), 250, note, "#1D7A35" if clear else "#B42332", weight="700"), 1.2))
        cap = (f"If {P0(a.win_rate)} holds over {a.logged_trades} trades, the range shrinks to {lo * 100:.0f}% to {hi * 100:.0f}%"
               + (", all above break-even." if clear else f", still touching break-even ({be * 100:.0f}%)."))
        sub = "More trades make the bar shorter. Keep logging every trade, with its costs."
    else:
        body.append(bar(a.logged_trades, lo, hi, 160, 0.3))
        if not clear:
            body.append(fade(label(X(lo), 210, "Red part: you could really be losing money.", "#B42332", weight="700"), 1.0))
        cap = (f"After {a.logged_trades} trades, your real win rate could be anywhere from {lo * 100:.0f}% to {hi * 100:.0f}%."
               + (" Part of that is below break-even." if not clear else " All of it is above break-even."))
        sub = f"{P0(a.win_rate)} from {a.logged_trades} trades could be skill or luck. The bar shows how sure we can be."
    return "".join(body), cap, sub, ("Real win rate could be as low as", f"{lo * 100:.0f}%")


CHARTS = {
    "fan": (chart_fan, "What could happen to your account"),
    "sizing": (chart_sizing, "How risk per trade changes the odds"),
    "breakeven": (chart_breakeven, "Is your win rate enough for your payoff?"),
    "costs": (chart_costs, "Where your edge goes"),
    "recovery": (chart_recovery, "Why big losses are hard to undo"),
    "streak": (chart_streak, "What a losing streak does"),
    "liquidation": (chart_liquidation, "How far price can move before liquidation"),
    "luck": (chart_luck, "Is your win rate real or luck?"),
}


def fix_args(a):
    """The suggested-fix scene: the user's numbers with the one change PlaySafe suggests.

    Returns (args, short description) or (None, None) when there is nothing to compare."""
    b = argparse.Namespace(**vars(a))
    c = a.chart
    if c in ("fan", "sizing", "streak"):
        fr = a.fix_risk if a.fix_risk is not None else a.compare
        if fr is None or fr >= a.risk_pct:
            fr = a.risk_pct / 2
        b.risk_pct = fr
        return b, f"risk {P1(fr)} per trade instead of {P1(a.risk_pct)}"
    if c == "liquidation":
        fl = a.fix_leverage if a.fix_leverage is not None else (2 if a.leverage > 2 else None)
        if fl is None or fl >= a.leverage:
            return None, None
        b.leverage = fl
        return b, f"{fl:g}x leverage instead of {a.leverage:g}x"
    if c == "breakeven":
        changed = []
        if a.fix_win_rate is not None:
            b.win_rate = a.fix_win_rate
            changed.append(f"win rate {P0(a.fix_win_rate)}")
        if a.fix_avg_win is not None:
            b.avg_win = a.fix_avg_win
            changed.append(f"average win {a.fix_avg_win:g}")
        if a.fix_cost is not None:
            b.cost = a.fix_cost
            changed.append(f"costs {a.fix_cost:g}R")
        if not changed and a.cost > 0:
            b.cost = a.cost / 2
            changed.append("costs cut in half")
        return (b, ", ".join(changed)) if changed else (None, None)
    if c == "costs":
        if a.fix_stop is not None:
            # same fees in money; a wider stop makes them smaller in R
            b.stop = a.fix_stop
            return b, f"stop {a.fix_stop:g} instead of {a.stop:g}"
        s = a.fix_cost_scale
        for k in ("commission", "spread", "slippage", "funding"):
            setattr(b, k, getattr(a, k) * s)
        return b, f"costs cut to {s * 100:.0f}% (fewer trades, limit orders, cheaper broker)"
    if c == "luck":
        if not a.logged_trades:
            return None, None
        n = a.fix_logged_trades
        if n is None:
            be = breakeven_rate(a)
            n = next((k for k in (100, 200, 300, 500, 800, 1000, 2000)
                      if k > a.logged_trades and rc.wilson(round(a.win_rate * k), k)["low"] > be), 1000)
        if n <= a.logged_trades:
            return None, None
        b.logged_trades = n
        return b, f"{n} logged trades instead of {a.logged_trades}"
    if c == "recovery":
        if a.loss_pct is None:
            return None, None
        fl = a.fix_loss_pct if a.fix_loss_pct is not None else a.loss_pct / 2
        if fl >= a.loss_pct:
            return None, None
        b.loss_pct = fl
        return b, f"a {fl * 100:.0f}% loss instead of {a.loss_pct * 100:.0f}% (smaller size, earlier stop)"
    return None, None




# ---- the safety chain: every check in order, green pass / red not passing / blue missing
LINKS = [
    ("edge", "Find an edge", "Edge"),
    ("test", "Test it on new data", "Backtest + walk-forward"),
    ("winrate", "Win rate", "Win rate"),
    ("payoff", "Win size vs loss size", "Risk : reward"),
    ("expectancy", "Average result per trade", "Expectancy"),
    ("ruin", "Chance of a wipe-out", "Risk of ruin"),
    ("kelly", "Bet size ceiling", "Kelly criterion"),
    ("montecarlo", "Many practice runs", "Monte Carlo"),
    ("costs", "Trading costs", "Execution cost"),
]
STATUS = {"pass": "p", "ok": "p", "fail": "f", "not passing": "f", "missing": "m", "unknown": "m"}
WORD = {"p": "Pass", "f": "Not passing", "m": "Missing"}
MISSING_NOTE = "You didn't say. Tell me and I can check it."
MISSING = {
    "edge": "Tell me your win rate and your average win and loss to check this.",
    "test": "Tell me how many trades your results come from to check this.",
    "winrate": "Tell me how often you win to check this.",
    "payoff": "Tell me your average win and average loss to check this.",
    "expectancy": "Tell me your win rate and average win and loss to check this.",
    "ruin": "Tell me how much you risk per trade, or your leverage, to check this.",
    "kelly": "Tell me how much you risk per trade to check this.",
    "montecarlo": "Tell me how much you risk per trade to check this.",
    "costs": "Tell me your fees and spread per trade to check this.",
}
ICON = {"p": '<path d="M8 13l3.5 3.5L17 9"/>', "f": '<path d="M8.5 8.5l8 8M16.5 8.5l-8 8"/>',
        "m": '<path d="M9.5 9.5a2.6 2.6 0 1 1 3.6 2.4c-.8.4-1.1.9-1.1 1.7"/><circle cx="12" cy="17" r=".6"/>'}


def _status(word):
    s = STATUS.get(str(word).strip().lower())
    if s is None:
        raise ValueError(f"chain status must be pass, fail or missing, not {word!r}")
    return s


def load_chain(spec):
    """--chain: inline JSON or a path to a JSON file. Keys are link names
    (edge, test, winrate, payoff, expectancy, ruin, kelly, montecarlo, costs).
    Each value is "fail: note" (same in both scenes) or
    {"now": "fail", "note": "...", "fix": "pass", "fix_note": "..."}.
    Links left out are shown as missing (blue)."""
    if spec is None:
        return None
    import json
    text = spec.strip()
    if not text.startswith("{"):
        with open(spec, encoding="utf-8") as fh:
            text = fh.read()
    raw = json.loads(text)
    keys = [k for k, _, _ in LINKS]
    bad = [k for k in raw if k not in keys]
    if bad:
        raise ValueError(f"unknown chain link(s) {', '.join(bad)}; use {', '.join(keys)}")
    chain = {}

    def cap(note):  # notes start with a capital, however they were written
        return note[:1].upper() + note[1:]
    for k in keys:
        v = raw.get(k)
        if v is None:
            chain[k] = (("m", MISSING[k]), ("m", MISSING[k]))
            continue
        if isinstance(v, str):
            st, _, note = v.partition(":")
            now = (_status(st), cap(note.strip()) or WORD[_status(st)])
            chain[k] = (now, now)
            continue
        now = (_status(v.get("now", "missing")), cap(v.get("note") or MISSING[k]))
        fix = (_status(v.get("fix", now[0])), cap(v.get("fix_note") or now[1]))
        chain[k] = (now, fix)
    return chain


def chain_counts(chain, i):
    c = {"p": 0, "f": 0, "m": 0}
    for k, _, _ in LINKS:
        c[chain[k][i][0]] += 1
    return c


def chain_html(chain, i):
    """The chain for scene i (0 = now, 1 = with the fix)."""
    c = chain_counts(chain, i)
    lis, fixed, left = [], 0, []
    for n, (k, name, term) in enumerate(LINKS, 1):
        st, note = chain[k][i]
        was = chain[k][0][0]
        chg = " chg" if i and st == "p" and was != "p" else ""
        fixed += bool(chg)
        if st != "p":
            left.append(str(n))
        lis.append(f'<li class="lk {st}{chg}" style="--d:{0.2 + (n - 1) * 0.22:.2f}s">'
                   f'<span class="n">{n:02d}</span><div class="dot"><svg viewBox="0 0 24 24" aria-hidden="true">{ICON[st]}</svg></div>'
                   f'<div class="tx"><div class="t">{esc(name)} <span class="q">{esc(term)}</span></div>'
                   f'<div class="s">{esc(note)}</div></div><div class="tag">{WORD[st]}</div></li>')
    if i == 0:
        if c["f"]:
            tip = "A chain is only as strong as its weakest link. Fix the red links first" + (", then fill in the blue ones." if c["m"] else ".")
        elif c["m"]:
            tip = "No red links. Fill in the blue ones so they can be checked too."
        else:
            tip = "Every link passes on the numbers given."
    else:
        tip = (f"{fixed} red link{'s turn' if fixed != 1 else ' turns'} green with the fix. " if fixed else "")
        tip += ("Still to do: link " + ", ".join(left) + "." if len(left) == 1 else
                "Still to do: links " + ", ".join(left[:-1]) + " and " + left[-1] + "." if left else "Every link passes with the fix.")
    return (f'<div class="chainbox"><div class="sum"><span class="ch-h">Your safety chain</span>'
            f'<span class="pill p"><i></i>{c["p"]} passed</span><span class="pill f"><i></i>{c["f"]} not passing</span>'
            f'<span class="pill m"><i></i>{c["m"]} missing</span></div>'
            f'<ol class="chain" aria-label="Every check, in order">{"".join(lis)}</ol><div class="weak">{esc(tip)}</div></div>')



# ---- one chart tab per red link
TAB_NAME = {"fan": "Practice runs", "streak": "Losing streak", "sizing": "Bet size", "breakeven": "Win rate vs payoff",
            "costs": "Costs", "recovery": "Getting back", "liquidation": "Liquidation", "luck": "Luck or skill"}
# the order tabs appear in after the main chart: the worst problems first
TAB_ORDER = ["montecarlo", "ruin", "kelly", "costs", "expectancy", "edge", "winrate", "payoff", "test"]


def link_chart(key, a):
    if key == "ruin":
        return "liquidation" if a.leverage and a.leverage > 1 else "streak"
    return {"montecarlo": "fan", "kelly": "sizing", "test": "luck", "costs": "costs",
            "edge": "breakeven", "winrate": "breakeven", "payoff": "breakeven", "expectancy": "breakeven"}[key]


def build_tabs(a, chain):
    """[(chart, scenes, fix description)] : the requested chart, then one per red link."""
    names = [a.chart]
    skipped = []
    if chain:
        for key in TAB_ORDER:
            if chain[key][0][0] != "f":
                continue
            c = link_chart(key, a)
            if c == "luck" and not a.logged_trades:
                skipped.append("luck (pass --logged-trades)")
                continue
            if c not in names:
                names.append(c)
    tabs = []
    for c in names:
        t = argparse.Namespace(**vars(a))
        t.chart = c
        if c == "streak" and t.loss_rate is None:
            t.loss_rate = 1 - t.win_rate
        if c == "liquidation" and not t.leverage:
            t.leverage = 10
        b, desc = (None, None) if a.no_fix else fix_args(t)
        fn = CHARTS[c][0]
        sc = [fn(t, b, "now")]
        if b is not None:
            sc.append(fn(b, t, "fix"))
        tabs.append((c, sc, desc))
    return tabs, skipped


def tab_links(chain, a):
    """chart -> [link numbers] for the links that open it."""
    out = {}
    if chain:
        for n, (k, _, _) in enumerate(LINKS, 1):
            out.setdefault(link_chart(k, a), []).append(n)
    return out


# ---------------------------------------------------------------- theme
#
# A quiet, quant-style look that follows the reader's own light or dark setting
# (prefers-color-scheme). Chart code names colours by hex; themed() swaps each
# one for a CSS variable, so one SVG works in both modes.
TOKENS = {
    "bg": ("#F3F4F6", "#0B0E13"), "surface": ("#FFFFFF", "#12161C"), "surface2": ("#F7F8FA", "#171C23"),
    "line": ("#DDE1E6", "#262D37"), "grid": ("#EEF0F3", "#1A2029"), "axis": ("#B8BFC9", "#3A434F"),
    "ink": ("#0F1419", "#F0F3F6"), "text": ("#2A313B", "#D3D8DF"), "muted": ("#5E6673", "#8D96A3"),
    "faint": ("#98A0AC", "#5C6572"), "bar": ("#CDD3DB", "#2F3742"),
    "info": ("#0B63CE", "#4C9AFF"), "info-bg": ("#E8F1FC", "#122338"),
    "neg": ("#D12F2F", "#F2555A"), "neg-ink": ("#B3261E", "#FF8589"), "neg-soft": ("#F0B4B4", "#6B2B2E"), "neg-bg": ("#FCEEEE", "#2A1618"),
    "pos": ("#1A7F4B", "#3DD68C"), "pos-ink": ("#146C3E", "#62E3A4"), "pos-soft": ("#A8DABD", "#1F5A3E"), "pos-bg": ("#EAF6EF", "#0F261B"),
    "warn": ("#B7791F", "#E3B341"), "on": ("#FFFFFF", "#0B0E13"),
}
HEX = {"#1B2A4A": "ink", "#1F6FEB": "info", "#E63946": "neg", "#2BA84A": "pos", "#FFB800": "warn", "#9AA6B8": "faint",
       "#2B3A55": "text", "#52607A": "muted", "#F2A7AE": "neg-soft", "#9FD8AE": "pos-soft", "#C9D3E0": "bar",
       "#B7C6D6": "axis", "#1D7A35": "pos-ink", "#B42332": "neg-ink", "#FFFFFF": "surface"}


def themed(svg):
    """Swap hex colours in SVG attributes for theme variables, and square off rounded bars."""
    def tag(m):
        t, styles = m.group(0), []

        def attr(a):
            h = a.group(2).upper()
            h = "#" + "".join(ch * 2 for ch in h[1:]) if len(h) == 4 else h
            if h not in HEX:
                return a.group(0)
            styles.append(f"{a.group(1)}:var(--{HEX[h]})")
            return ""
        t = re.sub(r'\s(fill|stroke|stop-color)="(#[0-9A-Fa-f]{3,6})"', attr, t)
        t = re.sub(r'\srx="([\d.]+)"', lambda r: ' rx="2"' if float(r.group(1)) > 3 else r.group(0), t)
        if styles:
            st = ";".join(styles) + ";"
            if ' style="' in t:
                t = t.replace(' style="', ' style="' + st, 1)
            else:
                t = re.sub(r"^<([a-zA-Z]+)", lambda n: f'<{n.group(1)} style="{st}"', t)
        return t
    return re.sub(r"<[a-zA-Z][^>]*>", tag, svg)


def _vars(i):
    return ";".join(f"--{k}:{v[i]}" for k, v in TOKENS.items())


CSS = (":root{color-scheme:light dark;" + _vars(0) + "}\n@media (prefers-color-scheme:dark){:root{" + _vars(1) + "}}\n" + """
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:14px/1.45 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
 -webkit-font-smoothing:antialiased;font-feature-settings:"tnum" 1,"cv11" 1}
.num,.v,.q,.tick,.pill,.tag,.lk .n,.tabs button b,.ft{font-family:ui-monospace,"SF Mono","JetBrains Mono",Menlo,Consolas,monospace;font-variant-numeric:tabular-nums}
.card{max-width:860px;margin:20px auto;background:var(--surface);border:1px solid var(--line);border-radius:6px;overflow:hidden}
.hd{display:flex;align-items:center;gap:12px;padding:12px 18px;border-bottom:1px solid var(--line)}
.hd .ey{font:600 10.5px ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.hd h1{font-size:16px;margin:2px 0 0;font-weight:600;color:var(--ink);letter-spacing:-.01em}
.hd .tt{flex:1}
.hd button{font:500 12px inherit;font-family:inherit;background:transparent;color:var(--muted);border:1px solid var(--line);padding:6px 12px;cursor:pointer;border-radius:4px}
.hd button:hover{color:var(--ink);border-color:var(--axis)}
button:focus-visible{outline:2px solid var(--info);outline-offset:2px}
.cap{padding:14px 18px 2px;font-size:14.5px;line-height:1.5;font-weight:600;color:var(--ink)}
.sub{padding:0 18px 8px;color:var(--muted);font-size:12.5px;line-height:1.45}
svg{display:block;width:100%;height:auto}
.plot{fill:var(--surface);stroke:var(--line)}.grid{stroke:var(--grid)}.axis{stroke:var(--axis)}
.tick{font-size:11px;fill:var(--muted)}.lab{font-size:11.5px;fill:var(--muted);letter-spacing:.02em}.note{font-size:12.5px}.ptitle{font-size:13px;font-weight:600}
text.note{paint-order:stroke;stroke:var(--surface);stroke-width:4px;stroke-linejoin:round}
.ft{padding:9px 18px 11px;color:var(--faint);font-size:10.5px;border-top:1px solid var(--line);background:var(--surface2)}
.draw{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.6s cubic-bezier(.4,0,.2,1) forwards;stroke-linecap:round;stroke-linejoin:round}
.fade{opacity:0;animation:fade .5s ease-out forwards}
.grow{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .8s cubic-bezier(.4,0,.2,1) forwards}
.pop{opacity:0;animation:fade .4s ease-out forwards}
.pulse{transform-box:fill-box;transform-origin:center;animation:blink 2s ease-in-out 3.5s infinite}
.sweep{animation:sweep 4.5s cubic-bezier(.45,0,.55,1) forwards;transform:translateY(var(--y0))}
@keyframes draw{to{stroke-dashoffset:0}}@keyframes fade{to{opacity:1}}@keyframes grow{to{transform:scaleY(1)}}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.55}}
@keyframes sweep{from{transform:translateY(var(--y0))}to{transform:translateY(var(--y1))}}
@media (prefers-reduced-motion:reduce){.draw,.fade,.grow,.pop,.pulse,.sweep{animation-duration:0s!important;animation-delay:0s!important;animation-iteration-count:1!important}}

.sw{display:flex;gap:0;margin:14px 18px 4px;border:1px solid var(--line);border-radius:5px;overflow:hidden;flex-wrap:wrap}
.sw button{flex:1;min-width:200px;font:600 13px inherit;font-family:inherit;border:0;background:var(--surface2);color:var(--muted);
 padding:9px 14px;cursor:pointer;text-align:left;transition:background .2s,color .2s;border-left:3px solid transparent}
.sw button+button{border-left:1px solid var(--line)}
.sw button small{display:block;font-weight:400;font-size:12px;margin-top:2px;opacity:.9}
.sw button:hover{color:var(--ink)}
.sw button.now[aria-pressed=true]{background:var(--neg-bg);color:var(--neg-ink);box-shadow:inset 3px 0 0 var(--neg)}
.sw button.fix[aria-pressed=true]{background:var(--pos-bg);color:var(--pos-ink);box-shadow:inset 3px 0 0 var(--pos)}
.sw button.fix.hint{animation:hint 1.2s ease-in-out 3}
.diff{display:flex;align-items:center;gap:12px;margin:8px 18px 0;padding:8px 12px;border:1px solid var(--line);border-radius:5px;background:var(--surface2);font-size:13px;flex-wrap:wrap}
.diff .m{color:var(--muted);flex:1;min-width:160px}
.diff .v{font-weight:600;font-size:16px;padding:1px 8px;border-radius:3px;transition:opacity .3s,background .3s;opacity:.4}
.diff .v.now{color:var(--neg)}.diff .v.fix{color:var(--pos)}.diff .v.on{opacity:1;background:var(--surface)}
.diff .ar{color:var(--faint)}
#stage{transition:opacity .25s ease}#stage.out{opacity:0}
@keyframes hint{0%,100%{background:var(--surface2)}50%{background:var(--pos-bg)}}
@media (prefers-reduced-motion:reduce){#stage,.diff .v{transition:none}.sw button.fix.hint{animation:none}}

.chainbox{margin:12px 18px 4px;border:1px solid var(--line);border-radius:5px;overflow:hidden}
.sum{display:flex;gap:6px;flex-wrap:wrap;align-items:center;padding:8px 12px;border-bottom:1px solid var(--line);background:var(--surface2)}
.ch-h{font-weight:600;font-size:13px;color:var(--ink);margin-right:auto}
.pill{font-size:11.5px;padding:2px 8px;border-radius:3px;display:flex;gap:6px;align-items:center;border:1px solid var(--line);color:var(--text)}
.pill i{width:8px;height:8px;border-radius:1px;display:inline-block}
.pill.p i{background:var(--pos)}.pill.f i{background:var(--neg)}.pill.m i{background:var(--info)}
ol.chain{list-style:none;margin:0;padding:0}
.lk{display:grid;grid-template-columns:18px 26px 1fr auto;gap:10px;align-items:center;position:relative;padding:7px 12px 7px 8px;border-bottom:1px solid var(--grid);opacity:0;animation:lkin .35s ease-out var(--d) forwards}
.lk:last-child{border-bottom:0}
.lk::before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--c,var(--line));transform:scaleY(0);transform-origin:top;animation:lklink .3s ease-out calc(var(--d) + .1s) forwards}
.lk.p{--c:var(--pos)}.lk.f{--c:var(--neg)}.lk.m{--c:var(--info)}
.dot{width:26px;height:26px;border-radius:3px;display:grid;place-items:center;position:relative;background:transparent;border:1px solid var(--line);animation:lkfill .3s ease-out calc(var(--d) + .12s) forwards}
.dot svg{width:15px;height:15px;fill:none;stroke:var(--on);stroke-width:3;stroke-linecap:round;stroke-linejoin:round;opacity:0;animation:fade .2s ease-out calc(var(--d) + .28s) forwards}
.lk .n{font-size:11px;color:var(--faint);text-align:right}
.lk.m .dot{animation:lkfillm .3s ease-out calc(var(--d) + .12s) forwards}
.lk.m .dot svg{stroke:var(--info)}
.lk .t{font-weight:600;font-size:13.5px;color:var(--ink)}
.lk .q{font-size:10.5px;color:var(--muted);margin-left:6px;white-space:nowrap;letter-spacing:.02em}
.lk .s{font-size:12.5px;color:var(--muted);margin-top:1px;line-height:1.4}
.lk .tag{font-size:10.5px;padding:2px 7px;border-radius:3px;white-space:nowrap;text-transform:uppercase;letter-spacing:.06em;border:1px solid}
.lk.p .tag{color:var(--pos-ink);border-color:var(--pos-soft);background:var(--pos-bg)}
.lk.f .tag{color:var(--neg-ink);border-color:var(--neg-soft);background:var(--neg-bg)}
.lk.m .tag{color:var(--info);border-color:var(--info);border-style:dashed;background:var(--info-bg)}
.lk.f{background:linear-gradient(90deg,var(--neg-bg),transparent 70%)}
.lk.chg .t::before{content:"FIXED";font:600 9.5px ui-monospace,Menlo,monospace;letter-spacing:.06em;color:var(--on);background:var(--pos);padding:2px 5px;border-radius:2px;margin-right:6px;vertical-align:1px}
.weak{padding:8px 12px;border-top:1px solid var(--line);background:var(--surface2);font-size:12.5px;color:var(--muted)}
#chain{transition:opacity .25s ease}#chain.out{opacity:0}
@keyframes lkin{from{opacity:0;transform:translateX(-6px)}to{opacity:1;transform:none}}
@keyframes lklink{to{transform:scaleY(1)}}
@keyframes lkfill{to{background:var(--c);border-color:var(--c)}}
@keyframes lkfillm{to{background:var(--info-bg);border-color:var(--info);border-style:dashed}}
@media (max-width:560px){.lk{grid-template-columns:18px 26px 1fr}.lk .tag{display:none}}
@media (prefers-reduced-motion:reduce){.lk,.lk::before,.dot,.dot svg{animation-duration:0s!important;animation-delay:0s!important;animation-iteration-count:1!important}#chain{transition:none}}

.tabs{display:flex;gap:2px;padding:12px 18px 0;flex-wrap:wrap;align-items:flex-end;border-bottom:1px solid var(--line)}
.tabs .lbl{font:600 10.5px ui-monospace,Menlo,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);width:100%;margin-bottom:6px}
.tabs button{font:500 13px inherit;font-family:inherit;border:0;border-bottom:2px solid transparent;background:transparent;color:var(--muted);padding:8px 12px;cursor:pointer;display:flex;gap:7px;align-items:center;margin-bottom:-1px;transition:color .2s,border-color .2s}
.tabs button b{border:1px solid var(--line);color:var(--muted);border-radius:2px;min-width:20px;height:18px;padding:0 4px;display:grid;place-items:center;font-size:10.5px;font-weight:600}
.tabs button.f b{background:var(--neg);border-color:var(--neg);color:var(--on)}
.tabs button.p b{background:var(--pos);border-color:var(--pos);color:var(--on)}
.tabs button:hover{color:var(--ink)}
.tabs button[aria-selected=true]{color:var(--ink);border-bottom-color:var(--info)}
.tabs button.f[aria-selected=true]{border-bottom-color:var(--neg)}.tabs button.p[aria-selected=true]{border-bottom-color:var(--pos)}
.lk.go{cursor:pointer}.lk.go:hover{background:var(--surface2)}
.lk.go .tag::after{content:" \\2192";}
.lk.on{box-shadow:inset 0 0 0 1px var(--info)}
.ctitle{padding:12px 18px 0;font-weight:600;font-size:15px;color:var(--ink)}
""")


JS = """
(function(){
var D=JSON.parse(document.getElementById('data').textContent),T=0,S=0,timer=null,
 tp=[].slice.call(document.querySelectorAll('template.scene')),ch=[].slice.call(document.querySelectorAll('template.chain')),
 st=document.getElementById('stage'),cb=document.getElementById('chain'),sw=[].slice.call(document.querySelectorAll('.sw button')),
 tb=[].slice.call(document.querySelectorAll('.tabs button')),$=function(i){return document.getElementById(i)};
function q(t,s){var r=null;tp.forEach(function(x){if(+x.dataset.t===t&&+x.dataset.s===s)r=x;});return r||(s?q(t,0):null);}
function set(i,v){var e=$(i);if(e)e.textContent=v;}
function show(chain,instant){var t=q(T,S),a=q(T,0),b=q(T,1)||a;
 sw.forEach(function(x,k){x.setAttribute('aria-pressed',k===S?'true':'false');});
 [].forEach.call(document.querySelectorAll('.diff .v'),function(v){v.classList.toggle('on',v.classList.contains(S?'fix':'now'));});
 tb.forEach(function(x,k){x.setAttribute('aria-selected',k===T?'true':'false');var st=D.tabst[k]?D.tabst[k][S]:'';x.className=st||'';});
 function swap(){st.innerHTML='';st.appendChild(t.content.cloneNode(true));st.classList.remove('out');
  set('cap',t.dataset.cap);set('sub',t.dataset.sub);if(tb.length){set('ttl',t.dataset.title);}
  set('fixd',a.dataset.fix||'no change suggested for this chart');set('km',a.dataset.km);set('kv0',a.dataset.kv);set('kv1',b.dataset.kv);
  var kd=$('kd');if(kd)kd.style.display=a.dataset.km?'':'none';
  if(chain&&cb&&ch[S]){cb.innerHTML='';cb.appendChild(ch[S].content.cloneNode(true));cb.classList.remove('out');wire();}
  mark();}
 if(instant){swap();return;}st.classList.add('out');if(chain&&cb)cb.classList.add('out');setTimeout(swap,250);}
function mark(){if(!cb)return;[].forEach.call(cb.querySelectorAll('.lk'),function(li,i){li.classList.toggle('on',tb.length>0&&D.lt[i+1]===T);});}
function wire(){if(!tb.length)return;[].forEach.call(cb.querySelectorAll('.lk'),function(li,i){var k=D.lt[i+1];
 if(k!==undefined){li.classList.add('go');li.addEventListener('click',function(){T=k;show(false);$('tabs').scrollIntoView({behavior:'smooth',block:'start'});});}});}
sw.forEach(function(x,k){x.addEventListener('click',function(){if(timer){clearInterval(timer);timer=null;}x.classList.remove('hint');S=k;show(true);});});
tb.forEach(function(x,k){x.addEventListener('click',function(){T=k;show(false);});});
$('rp').addEventListener('click',function(){show(true);});
var h=location.hash,two=sw.length>1,m=h.match(/t(\\d)/);if(/fix/.test(h)&&two)S=1;if(m&&+m[1]>0&&+m[1]<=tb.length)T=+m[1]-1;show(true,true);
if(/tabs/.test(h)&&tb.length)$('tabs').scrollIntoView({block:'start'});
window.addEventListener('hashchange',function(){if(location.hash==='#fix'&&two){S=1;show(true);}else if(location.hash==='#now'){S=0;show(true);}});
if(two){if(h==='#auto'){timer=setInterval(function(){S=1-S;show(true);},7000);}
 else{setTimeout(function(){if(S===0&&sw[1])sw[1].classList.add('hint');},5200);}}
})();
"""


def render(tabs, chain=None, links=None):
    """tabs: [(chart, scenes, fix description)], scenes = [(body, caption, sub, key)] for now and maybe fix."""
    links = links or {}
    two = any(len(sc) > 1 for _, sc, _ in tabs)
    multi = len(tabs) > 1
    tpls = []
    for ti, (c, sc, desc) in enumerate(tabs):
        for si, (b, cap, sub, key) in enumerate(sc):
            km, kv = key if key else ("", "")
            tpls.append(f'<template class="scene" data-t="{ti}" data-s="{si}" data-title="{esc(CHARTS[c][1])}" data-cap="{esc(cap)}" '
                        f'data-sub="{esc(sub)}" data-fix="{esc(desc or "")}" data-km="{esc(km)}" data-kv="{esc(kv)}">'
                        f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(cap)}">{themed(b)}</svg></template>')
    c0, sc0, desc0 = tabs[0]
    b, c, s, k = sc0[0]
    sw = diff = ch = tabbar = ""
    if two:
        sw = ('<div class="sw" role="group" aria-label="Choose what to show">'
              '<button class="now" type="button" aria-pressed="true">What happens now<small>your numbers as they are</small></button>'
              f'<button class="fix" type="button" aria-pressed="false">With the suggested fix<small id="fixd">{esc(desc0 or "")}</small></button></div>')
        if chain:
            n = len(LINKS)
            diff += (f'<div class="diff"><span class="m">Links in your safety chain that pass</span>'
                     f'<span class="v now on">{chain_counts(chain, 0)["p"]} of {n}</span><span class="ar">&rarr;</span>'
                     f'<span class="v fix">{chain_counts(chain, 1)["p"]} of {n}</span></div>')
        k1 = sc0[1][3] if len(sc0) > 1 else k
        diff += (f'<div class="diff" id="kd"{"" if k else " style=display:none"}><span class="m" id="km">{esc(k[0]) if k else ""}</span>'
                 f'<span class="v now on" id="kv0">{esc(k[1]) if k else ""}</span><span class="ar">&rarr;</span>'
                 f'<span class="v fix" id="kv1">{esc(k1[1]) if k1 else ""}</span></div>')
    if chain:
        ctpl = "".join(f'<template class="chain">{chain_html(chain, i)}</template>' for i in range(2 if two else 1))
        ch = f'<div id="chain"></div>{ctpl}'
    # link number -> tab, and each tab's colour in each scene
    lt, tabst = {}, []
    for ti, (tc, sc, _) in enumerate(tabs):
        nums = links.get(tc, [])
        for n in nums:
            lt.setdefault(n, ti)
        st = []
        for si in range(2):
            stat = [chain[LINKS[n - 1][0]][min(si, 1)][0] for n in nums] if chain else []
            st.append("f" if "f" in stat else "p" if stat and all(x == "p" for x in stat) else "")
        tabst.append(st)
    if multi:
        btns = []
        for ti, (tc, sc, _) in enumerate(tabs):
            nums = links.get(tc, [])
            red = [n for n in nums if chain and chain[LINKS[n - 1][0]][0][0] == "f"]
            dot = f'<b>{red[0] if red else (nums[0] if nums else "&#9733;")}</b>'
            btns.append(f'<button role="tab" type="button" data-t="{ti}" aria-selected="{str(ti == 0).lower()}">{dot}{esc(TAB_NAME[tc])}</button>')
        tabbar = ('<div class="tabs" id="tabs" role="tablist"><span class="lbl">One chart for each red link. '
                  f'Tap a tab, or a link above.</span>{"".join(btns)}</div><div class="ctitle" id="ttl">{esc(CHARTS[c0][1])}</div>')
    import json
    data = json.dumps({"lt": {str(k_): v for k_, v in lt.items()}, "tabst": tabst})
    title = CHARTS[c0][1] if not multi else f"Your safety check: {len(tabs)} charts"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><style>{CSS}</style></head>
<body><div class="card">
<div class="hd"><div class="tt"><div class="ey">PlaySafe &middot; risk check</div><h1>{esc(title)}</h1></div><button id="rp" type="button">Replay</button></div>
{sw}{diff}
{ch}
{tabbar}
<div class="cap" id="cap">{esc(c)}</div><div class="sub" id="sub">{esc(s)}</div>
<div id="stage"></div>{"".join(tpls)}
<div class="ft">playsafe. General education about risk, not financial advice. Simulated from the numbers given; real results vary.</div>
</div><script type="application/json" id="data">{data}</script><script>{JS}</script></body></html>
"""


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("chart", choices=sorted(CHARTS))
    ap.add_argument("--out", default=None, help="output HTML path (default <chart>.html)")
    ap.add_argument("--risk-pct", type=float, default=0.02)
    ap.add_argument("--compare", type=float, default=0.01, help="lower risk for the fix scene (same as --fix-risk)")
    ap.add_argument("--win-rate", type=float, default=0.5)
    ap.add_argument("--avg-win", type=float, default=1.5)
    ap.add_argument("--avg-loss", type=float, default=1.0)
    ap.add_argument("--cost", type=float, default=0.0, help="round-trip cost in R (breakeven)")
    ap.add_argument("--horizon", type=int, default=250)
    ap.add_argument("--dd-limit", type=float, default=0.3)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--gross", type=float, default=0.3, help="edge before costs in R (costs)")
    ap.add_argument("--stop", type=float, default=80, help="stop distance (costs)")
    for k in ("commission", "spread", "slippage", "funding"):
        ap.add_argument(f"--{k}", type=float, default=0.0)
    ap.add_argument("--loss-pct", type=float, help="your current loss (recovery)")
    ap.add_argument("--run", type=int, default=10, help="streak length (streak)")
    ap.add_argument("--loss-rate", type=float, help="share of trades that lose (streak)")
    ap.add_argument("--trades", type=int, default=100)
    ap.add_argument("--leverage", type=float, default=None, help="leverage (liquidation; default 10)")
    ap.add_argument("--mmr", type=float, default=0.005)
    ap.add_argument("--daily-move", type=float, help="typical daily move, 0.03 = 3%% (liquidation)")
    ap.add_argument("--logged-trades", type=int, help="how many trades the win rate comes from (luck)")
    g = ap.add_argument_group("suggested fix (the second scene; sensible defaults if left out)")
    g.add_argument("--fix-risk", type=float, help="suggested risk per trade (fan, sizing, streak; default --compare)")
    g.add_argument("--fix-leverage", type=float, help="suggested leverage (liquidation; default 2)")
    g.add_argument("--fix-win-rate", type=float, help="breakeven")
    g.add_argument("--fix-avg-win", type=float, help="breakeven")
    g.add_argument("--fix-cost", type=float, help="breakeven (default: half the cost)")
    g.add_argument("--fix-stop", type=float, help="costs: a wider stop, same fees")
    g.add_argument("--fix-cost-scale", type=float, default=0.5, help="costs: share of costs left (default 0.5)")
    g.add_argument("--fix-loss-pct", type=float, help="recovery (default: half the loss)")
    g.add_argument("--fix-logged-trades", type=int, help="luck (default: the fewest trades that would clear break-even)")
    g.add_argument("--no-fix", action="store_true", help="draw only the current numbers")
    ap.add_argument("--chain", help="safety chain above the chart: inline JSON or a JSON file. Keys: "
                    + ", ".join(k for k, _, _ in LINKS) + '. Values: "fail: note" or '
                    '{"now": "fail", "note": "...", "fix": "pass", "fix_note": "..."}. Left-out links show as missing.')
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    if a.chart == "liquidation" and not a.leverage:
        a.leverage = 10
    try:
        chain = load_chain(a.chain)
        tabs, skipped = build_tabs(a, chain)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    out = a.out or f"{a.chart}.html"
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(render(tabs, chain, tab_links(chain, a)))
    print(out)
    for i, (c, sc, desc) in enumerate(tabs):
        pre = "" if i == 0 else f"tab {i + 1} ({c}) "
        if i:
            print(f"tab {i + 1}: {c}, {TAB_NAME[c]}")
        print(f"{pre}caption: {sc[0][1]}")
        if len(sc) > 1:
            print(f"{pre}fix: {desc}")
            print(f"{pre}fix caption: {sc[1][1]}")
            if sc[0][3] and sc[1][3]:
                print(f"{pre}difference: {sc[0][3][0]}: {sc[0][3][1]} now, {sc[1][3][1]} with the fix")
    for s_ in skipped:
        print(f"skipped tab: {s_}")
    if chain:
        for i, name in enumerate(["chain", "fix chain"][:2 if any(len(sc) > 1 for _, sc, _ in tabs) else 1]):
            c = chain_counts(chain, i)
            print(f"{name}: {c['p']} pass, {c['f']} not passing, {c['m']} missing")
        miss = [LINKS[n][1] for n in range(len(LINKS)) if chain[LINKS[n][0]][0][0] == "m"]
        if miss:
            print("missing (put in the last Fix bullet): " + ", ".join(miss))
    return 0


if __name__ == "__main__":
    sys.exit(main())
