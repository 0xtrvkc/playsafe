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

Every chart draws two scenes on the same axes: "What happens now" (the
user's numbers) and "With the suggested fix" (the one change PlaySafe
suggests, set with the --fix-* options or sensible defaults). Buttons switch
between them, each switch replays the animation, and a strip shows the key
number before and after. Open the file with #fix to start on the fix, or
#auto to switch every few seconds. Motion is skipped for people who set
"reduce motion" on their device.
"""
import argparse
import html
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import risk_calc as rc  # noqa: E402

W, H = 760, 420
M = dict(l=70, r=24, t=22, b=56)
# playground palette: bold primaries (red, yellow, blue) with grass green as a helper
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


def mc_cached(risk, a, sims=1500, keep=0):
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
    for i, pth in enumerate(paths[:50]):
        pts = [(t, v) for t, v in enumerate(pth) if t % 2 == 0 or t == len(pth) - 1]
        body.append(line(f.path(pts), col, 1, delay=0.045 * i, dur=1.6, extra='opacity=".35"'))
    body.append(line(f.path([(b[0], b[2]) for b in band]), NAVY, 2.8, delay=2.6, dur=1.1))
    y = f.Y(1 - a.dd_limit)
    body.append(f'<line x1="{f.pl}" x2="{f.pr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{RED}" stroke-dasharray="6 4" stroke-width="1.6"/></g>')
    body.append(label(f.pr - 6, y - 6, f"-{a.dd_limit * 100:.0f}% line", RED, "end", "tick", "700"))
    body.append(label(f.pl, f.oy + 26, f"{WHO[mode]}: risk {P1(a.risk_pct)} per trade", NAVY, cls="ptitle"))
    body.append(fade(label(f.pl + 10, f.pt + 20, f"{hit * 100:.0f} in 100 runs hit the -{a.dd_limit * 100:.0f}% line", col, weight="800"), 2.4))
    cap = (f"At {P1(a.risk_pct)} risk, {hit * 100:.0f} in 100 runs fall {a.dd_limit * 100:.0f}% or more within {a.horizon} trades. "
           f"The middle result is {mc['median_end_return'] * 100:+.0f}%.")
    sub = "Each thin line is one possible future of your account. Dark line = middle outcome, shaded = 90% of outcomes. Log scale."
    return "".join(body), cap, sub, (f"Chance of a {a.dd_limit * 100:.0f}% fall", f"{hit * 100:.0f} in 100")


def chart_sizing(a, o, mode):
    grid = [0.0025, 0.005, 0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10]
    res = [mc_cached(r, a, sims=1200) for r in grid]
    f = Frame(0, 0.10, 0, 1, xfmt=P0, yfmt=P0, xlabel="Risk per trade (share of account lost if the stop is hit)",
              ylabel="Chance / size")
    hit = [(g, r["prob_hit_drawdown_limit"]) for g, r in zip(grid, res)]
    dd = [(g, r["p95_max_drawdown"]) for g, r in zip(grid, res)]
    body = [f.axes(), line(f.path(hit), RED, 2.6, 0.2, 1.4), line(f.path(dd), BLUE, 2.2, 0.5, 1.4, extra='stroke-dasharray="1"')]
    for g, v in hit:
        body.append(fade(f'<circle cx="{f.X(g):.1f}" cy="{f.Y(v):.1f}" r="3" fill="{RED}"/>', 1.4))
    you = mc_cached(a.risk_pct, a, sims=2000)
    p = you["prob_hit_drawdown_limit"]
    col = NAVY if mode == "now" else GREEN
    if o is not None:
        op = mc_cached(o.risk_pct, o, sims=2000)["prob_hit_drawdown_limit"]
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
    body.append(label(f.pr - 4, f.pt + 16, "(90% loss needs +900%, off the chart)", GREY, "end", "tick"))
    if a.loss_pct is None:
        return "".join(body), "Losses and gains are not equal: a 50% loss needs a 100% gain to recover.", \
            "The deeper the hole, the faster the climb back gets out of reach.", None
    g = a.loss_pct / (1 - a.loss_pct)
    col = NAVY if mode == "now" else GREEN
    if o is not None and o.loss_pct is not None:
        og = o.loss_pct / (1 - o.loss_pct)
        body.append(f'<circle cx="{f.X(o.loss_pct):.1f}" cy="{f.Y(og):.1f}" r="8" fill="none" stroke="{GREY}" stroke-width="2" stroke-dasharray="3 2"/>')
    x, y = f.X(a.loss_pct), f.Y(g)
    body.append(fade(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{col}" class="pulse"/>'
                     + label(x + 14, y + 4, f"{WHO[mode]}: -{a.loss_pct * 100:.0f}% needs +{g * 100:.0f}%", col, weight="800"), 1.9))
    cap = f"A {a.loss_pct * 100:.0f}% loss needs a {g * 100:.0f}% gain just to get back to where you started."
    return "".join(body), cap, "The deeper the hole, the faster the climb back gets out of reach.", ("Gain needed to get back", f"+{g * 100:.0f}%")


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
            body.append(label(cx, f.pb - 10, "(off the chart)", "#2B3A55", "middle", "tick"))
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
        body.append(label(f.pl + 6, y - 6, f"a normal day: -{a.daily_move * 100:.1f}%", AMBER, cls="tick", weight="700"))
    d_you = rc.liquidation(a.leverage, a.mmr, "long")["move_to_liquidation"]
    cap = f"At {a.leverage:g}x, a {d_you * 100:.1f}% move against you wipes out the position." + (
        f" That is {d_you / a.daily_move:.1f} normal days." if a.daily_move else "")
    return "".join(body), cap, f"Long positions, maintenance margin {a.mmr * 100:.1f}%. Fees, funding and margin tiers make real liquidation come sooner.", (
        "Move that wipes you out", f"-{d_you * 100:.1f}%")


CHARTS = {
    "fan": (chart_fan, "What could happen to your account"),
    "sizing": (chart_sizing, "How risk per trade changes the odds"),
    "breakeven": (chart_breakeven, "Is your win rate enough for your payoff?"),
    "costs": (chart_costs, "Where your edge goes"),
    "recovery": (chart_recovery, "Why big losses are hard to undo"),
    "streak": (chart_streak, "What a losing streak does"),
    "liquidation": (chart_liquidation, "How far price can move before liquidation"),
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
    if c == "recovery":
        if a.loss_pct is None:
            return None, None
        fl = a.fix_loss_pct if a.fix_loss_pct is not None else a.loss_pct / 2
        if fl >= a.loss_pct:
            return None, None
        b.loss_pct = fl
        return b, f"a {fl * 100:.0f}% loss instead of {a.loss_pct * 100:.0f}% (smaller size, earlier stop)"
    return None, None


CSS = """
*{box-sizing:border-box}
body{margin:0;background:#FFF8DC;font:14px ui-rounded,"SF Pro Rounded","Nunito","Varela Round","Segoe UI",system-ui,sans-serif;color:#2B3A55;
 background-image:radial-gradient(circle at 12% 8%,#FFFFFF 0 40px,transparent 41px),radial-gradient(circle at 88% 4%,#FFFFFF 0 30px,transparent 31px),linear-gradient(#DFF0FF 0,#DFF0FF 80%,#FFE9A8 80%);background-attachment:fixed}
.card{max-width:820px;margin:24px auto;background:#FFFFFF;border:4px solid #1F6FEB;border-radius:24px;overflow:hidden;box-shadow:0 10px 0 #FFC300}
.hd{border-bottom:6px solid #E63946;background:#1F6FEB;color:#fff;padding:14px 20px;display:flex;align-items:center;gap:12px}
.hd h1{font-size:18px;margin:0;flex:1;font-weight:800;letter-spacing:.2px}
.hd button{font:800 13px inherit;font-family:inherit;background:#FFC300;color:#1B2A4A;border:0;padding:8px 18px;cursor:pointer;border-radius:999px;box-shadow:0 4px 0 #C99700;transition:transform .1s}
.hd button:hover{transform:translateY(-1px)}.hd button:active{transform:translateY(3px);box-shadow:0 1px 0 #C99700}
.hd button:focus-visible{outline:3px solid #fff;outline-offset:3px}
.cap{padding:16px 20px 2px;font-size:15.5px;line-height:1.5;font-weight:700;color:#2B3A55}
.sub{padding:0 20px 8px;color:#66738C;font-size:13px;line-height:1.45}
svg{display:block;width:100%;height:auto}
.plot{fill:#FFFFFF;stroke:#E2EEF7}.grid{stroke:#EEF5FA}.axis{stroke:#B7C6D6}
.tick{font-size:11.5px;fill:#52607A}.lab{font-size:12.5px;fill:#52607A}.note{font-size:13px}.ptitle{font-size:14px;font-weight:800}
text.note{paint-order:stroke;stroke:#FFFFFF;stroke-width:4px;stroke-linejoin:round}
.ft{padding:8px 20px 14px;color:#8A97AD;font-size:11.5px;border-top:3px dashed #FFC300}
.draw{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.8s cubic-bezier(.45,0,.25,1) forwards;stroke-linecap:round;stroke-linejoin:round}
.fade{opacity:0;animation:pop .7s cubic-bezier(.34,1.56,.64,1) forwards;transform-box:fill-box;transform-origin:center}
.grow{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .9s cubic-bezier(.34,1.56,.64,1) forwards}
.pop{opacity:0;animation:fade .4s ease-out forwards}
.pulse{transform-box:fill-box;transform-origin:center;animation:bounce 1.6s ease-in-out 3.5s infinite}
.sweep{animation:sweep 4.5s cubic-bezier(.45,0,.55,1) forwards;transform:translateY(var(--y0))}
@keyframes draw{to{stroke-dashoffset:0}}@keyframes fade{to{opacity:1}}@keyframes grow{to{transform:scaleY(1)}}
@keyframes pop{0%{opacity:0;transform:scale(.85)}100%{opacity:1;transform:scale(1)}}
@keyframes bounce{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}
@keyframes sweep{from{transform:translateY(var(--y0))}to{transform:translateY(var(--y1))}}
@media (prefers-reduced-motion:reduce){.draw,.fade,.grow,.pop,.pulse,.sweep{animation-duration:0s!important;animation-delay:0s!important;animation-iteration-count:1!important}}
"""

CSS += """
.sw{display:flex;gap:10px;padding:14px 20px 4px;flex-wrap:wrap}
.sw button{flex:1;min-width:200px;font:800 14.5px inherit;font-family:inherit;border:3px solid #DCE6F2;background:#F6F9FD;color:#52607A;
 border-radius:16px;padding:10px 14px;cursor:pointer;text-align:left;transition:transform .12s,background .2s,border-color .2s,color .2s}
.sw button small{display:block;font-weight:600;font-size:12.5px;margin-top:2px;opacity:.85}
.sw button:hover{transform:translateY(-1px)}
.sw button:focus-visible{outline:3px solid #1F6FEB;outline-offset:2px}
.sw button.now[aria-pressed=true]{background:#FFF1F2;border-color:#E63946;color:#B42332}
.sw button.fix[aria-pressed=true]{background:#EEFAF1;border-color:#2BA84A;color:#1D7A35}
.sw button.fix.hint{animation:hint 1.2s ease-in-out 3}
.diff{display:flex;align-items:center;gap:12px;margin:10px 20px 0;padding:10px 16px;border-radius:14px;background:#FFF8DC;font-size:14px;flex-wrap:wrap}
.diff .m{font-weight:700;color:#52607A;flex:1;min-width:160px}
.diff .v{font-weight:900;font-size:19px;padding:2px 10px;border-radius:10px;transition:transform .35s cubic-bezier(.34,1.56,.64,1),opacity .3s;opacity:.45}
.diff .v.now{color:#E63946}.diff .v.fix{color:#2BA84A}.diff .v.on{opacity:1;transform:scale(1.18);background:#fff}
.diff .ar{color:#9AA6B8;font-weight:900}
#stage{transition:opacity .25s ease}#stage.out{opacity:0}
@keyframes hint{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px);box-shadow:0 6px 0 #BFE8CA}}
@media (prefers-reduced-motion:reduce){#stage,.diff .v{transition:none}.sw button.fix.hint{animation:none}}
"""

JS = """
(function(){
var scenes=[].slice.call(document.querySelectorAll('template.scene')),stage=document.getElementById('stage'),
 cap=document.getElementById('cap'),sub=document.getElementById('sub'),btns=[].slice.call(document.querySelectorAll('.sw button')),
 vals=[].slice.call(document.querySelectorAll('.diff .v')),cur=0,timer=null;
function show(i,instant){cur=i;var t=scenes[i];
 btns.forEach(function(b,k){b.setAttribute('aria-pressed',k===i?'true':'false');});
 vals.forEach(function(v,k){v.classList.toggle('on',k===i);});
 function swap(){stage.innerHTML='';stage.appendChild(t.content.cloneNode(true));cap.textContent=t.dataset.cap;sub.textContent=t.dataset.sub;stage.classList.remove('out');}
 if(instant){swap();return;} stage.classList.add('out'); setTimeout(swap,250);}
btns.forEach(function(b,k){b.addEventListener('click',function(){if(timer){clearInterval(timer);timer=null;}b.classList.remove('hint');show(k);});});
document.getElementById('rp').addEventListener('click',function(){show(cur);});
var h=location.hash; show(h==='#fix'&&scenes.length>1?1:0,true);
window.addEventListener('hashchange',function(){if(location.hash==='#fix'&&scenes.length>1)show(1);else if(location.hash==='#now')show(0);});
if(scenes.length>1){ if(h==='#auto'){timer=setInterval(function(){show(1-cur);},7000);}
 else{setTimeout(function(){if(cur===0&&btns[1])btns[1].classList.add('hint');},5200);} }
})();
"""


def render(kind, scenes, title, fix_desc):
    """scenes: list of (body, caption, sub, key) for "now" and, if any, "fix"."""
    tpls = "".join(f'<template class="scene" data-cap="{esc(c)}" data-sub="{esc(s)}">'
                   f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(c)}">{b}</svg></template>'
                   for b, c, s, k in scenes)
    sw = diff = ""
    if len(scenes) > 1:
        sw = ('<div class="sw" role="group" aria-label="Choose what to show">'
              '<button class="now" type="button" aria-pressed="true">What happens now<small>your numbers as they are</small></button>'
              f'<button class="fix" type="button" aria-pressed="false">With the suggested fix<small>{esc(fix_desc)}</small></button></div>')
        k0, k1 = scenes[0][3], scenes[1][3]
        if k0 and k1:
            diff = (f'<div class="diff"><span class="m">{esc(k0[0])}</span><span class="v now on">{esc(k0[1])}</span>'
                    f'<span class="ar">&rarr;</span><span class="v fix">{esc(k1[1])}</span></div>')
    b, c, s, k = scenes[0]
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><style>{CSS}</style></head>
<body><div class="card">
<div class="hd"><h1>{esc(title)}</h1><button id="rp" type="button">Replay</button></div>
{sw}{diff}
<div class="cap" id="cap">{esc(c)}</div><div class="sub" id="sub">{esc(s)}</div>
<div id="stage"><svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(c)}">{b}</svg></div>{tpls}
<div class="ft">playsafe. General education about risk, not financial advice. Simulated from the numbers given; real results vary.</div>
</div><script>{JS}</script></body></html>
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
    ap.add_argument("--leverage", type=float, default=10)
    ap.add_argument("--mmr", type=float, default=0.005)
    ap.add_argument("--daily-move", type=float, help="typical daily move, 0.03 = 3%% (liquidation)")
    g = ap.add_argument_group("suggested fix (the second scene; sensible defaults if left out)")
    g.add_argument("--fix-risk", type=float, help="suggested risk per trade (fan, sizing, streak; default --compare)")
    g.add_argument("--fix-leverage", type=float, help="suggested leverage (liquidation; default 2)")
    g.add_argument("--fix-win-rate", type=float, help="breakeven")
    g.add_argument("--fix-avg-win", type=float, help="breakeven")
    g.add_argument("--fix-cost", type=float, help="breakeven (default: half the cost)")
    g.add_argument("--fix-stop", type=float, help="costs: a wider stop, same fees")
    g.add_argument("--fix-cost-scale", type=float, default=0.5, help="costs: share of costs left (default 0.5)")
    g.add_argument("--fix-loss-pct", type=float, help="recovery (default: half the loss)")
    g.add_argument("--no-fix", action="store_true", help="draw only the current numbers")
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    fn, title = CHARTS[a.chart]
    try:
        b, desc = (None, None) if a.no_fix else fix_args(a)
        scenes = [fn(a, b, "now")]
        if b is not None:
            scenes.append(fn(b, a, "fix"))
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    out = a.out or f"{a.chart}.html"
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(render(a.chart, scenes, title, desc))
    print(out)
    print(f"caption: {scenes[0][1]}")
    if len(scenes) > 1:
        print(f"fix: {desc}")
        print(f"fix caption: {scenes[1][1]}")
        if scenes[0][3] and scenes[1][3]:
            print(f"difference: {scenes[0][3][0]}: {scenes[0][3][1]} now, {scenes[1][3][1]} with the fix")
    return 0


if __name__ == "__main__":
    sys.exit(main())
