#!/usr/bin/env python3
"""Animated risk charts for the trading-risk-guard skill.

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

Every chart has a Replay button and a one-line caption that says what to
look at. Motion is skipped for people who set "reduce motion" on their device.
"""
import argparse
import html
import math
import re
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import risk_calc as rc  # noqa: E402

W, H = 760, 420
PIX = 4  # pixel grid in viewBox units
M = dict(l=70, r=24, t=22, b=56)
# calm palette: lake, sage, sand and clay instead of alarm colours
NAVY, BLUE, RED, GREEN, AMBER, GREY = "#3F6166", "#6A9AA8", "#C27C6B", "#7FA383", "#D2A962", "#9AA5A6"


FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01111 10000 10000 10000 10000 10000 01111", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01111 10000 10000 10011 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "11111 00100 00100 00100 00100 00100 11111", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10011 10101 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000", "?": "01110 10001 00001 00010 00100 00000 00100",
    "%": "11001 11010 00010 00100 01000 01011 10011", ".": "00000 00000 00000 00000 00000 01100 01100",
    ",": "00000 00000 00000 00000 01100 00100 01000", "-": "00000 00000 00000 11111 00000 00000 00000",
    ":": "00000 01100 01100 00000 01100 01100 00000", "'": "00100 00100 01000 00000 00000 00000 00000",
    "(": "00010 00100 01000 01000 01000 00100 00010", ")": "01000 00100 00010 00010 00010 00100 01000",
    "/": "00001 00010 00010 00100 01000 01000 10000", "!": "00100 00100 00100 00100 00100 00000 00100",
}


def pixel_text(text, scale=3, color="#FFFFFF"):
    """Render text as crisp squares (5x7 bitmap font). Returns (svg, width, height)."""
    text = text.upper()
    rects = []
    x = 0
    for ch in text:
        rows = FONT.get(ch, FONT["?"]).split()
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == "1":
                    rects.append(f'<rect x="{(x + c) * scale}" y="{r * scale}" width="{scale}" height="{scale}"/>')
        x += 6
    w, h = x * scale, 7 * scale
    svg = (f'<svg class="ptxt" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(text)}" '
           f'shape-rendering="crispEdges" fill="{color}">{"".join(rects)}</svg>')
    return svg, w, h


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
        """Pixel style: snap to a 4-unit grid and draw as horizontal/vertical steps."""
        g = PIX
        sn = lambda v: round(v / g) * g
        P = [(sn(self.X(x)), sn(self.Y(y))) for x, y in pts]
        out = [f"M{P[0][0]},{P[0][1]}"]
        for (x0, y0), (x1, y1) in zip(P, P[1:]):
            if x1 != x0:
                out.append(f"H{x1}")
            if y1 != y0:
                out.append(f"V{y1}")
        return "".join(out)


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
        out.append(label(x + 28, yy + 4, txt, "#3D4A4F", cls="tick"))
    return "".join(out)


P0 = lambda v: f"{v * 100:.0f}%"
P1 = lambda v: f"{v * 100:.1f}%"


# ---------------------------------------------------------------- charts

def chart_fan(a):
    risks = [a.risk_pct, a.compare]
    panels = []
    stats = []
    w = W // 2
    for idx, risk in enumerate(risks):
        mc = rc.montecarlo(risk, win_rate=a.win_rate, avg_win=a.avg_win, avg_loss=a.avg_loss,
                           horizon=a.horizon, sims=1500, dd_limit=a.dd_limit, seed=a.seed, keep_paths=1500)
        paths = mc.pop("paths")
        stats.append(mc)
        steps = a.horizon
        band = []
        for t in range(0, steps + 1, max(1, steps // 50)):
            col = sorted(p[min(t, len(p) - 1)] for p in paths)
            band.append((t, col[int(0.05 * len(col))], col[len(col) // 2], col[int(0.95 * len(col)) - 1]))
        panels.append((risk, paths, band, mc))
    lo = min(min(b[1] for b in p[2]) for p in panels)
    hi = max(max(b[3] for b in p[2]) for p in panels)
    lo, hi = max(0.05, min(lo, 1 - a.dd_limit) * 0.9), hi * 1.08
    body = []
    for idx, (risk, paths, band, mc) in enumerate(panels):
        f = Frame(0, a.horizon, lo, hi, w=w, ox=idx * w, xfmt=lambda v: f"{v:.0f}",
                  yfmt=lambda v: f"{v * 100:.0f}", xlabel="Trade number",
                  ylabel="Account (start = 100)" if idx == 0 else "",
                  m=dict(l=62 if idx == 0 else 44, r=14, t=40, b=56), ylog=True)
        body.append(f.axes())
        cid = f"c{idx}"
        body.append(f'<clipPath id="{cid}"><rect x="{f.pl}" y="{f.pt}" width="{f.pr - f.pl}" height="{f.pb - f.pt}"/></clipPath>')
        g = [f'<g clip-path="url(#{cid})">']
        up = [(t, b3) for t, b1, b2, b3 in band]
        dn = [(t, b1) for t, b1, b2, b3 in reversed(band)]
        g.append(fade(f'<path d="{f.path(up)} L{f.path(dn)[1:]} Z" fill="{BLUE}" opacity=".16"/>', 3.0))
        col = RED if idx == 0 and mc["prob_hit_drawdown_limit"] > 0.05 else BLUE
        for i, p in enumerate(paths[:40]):
            pts = [(t, v) for t, v in enumerate(p) if t % 2 == 0 or t == len(p) - 1]
            g.append(line(f.path(pts), col, 1, delay=0.07 * i, dur=1.8, extra='opacity=".35"'))
        g.append(line(f.path([(b[0], b[2]) for b in band]), NAVY, 2.6, delay=3.0, dur=1.2))
        y = f.Y(1 - a.dd_limit)
        g.append(f'<line x1="{f.pl}" x2="{f.pr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{RED}" stroke-dasharray="6 4" stroke-width="1.5"/>')
        g.append("</g>")
        body += g
        body.append(label(f.pr - 4, y - 5, f"-{a.dd_limit * 100:.0f}% line", RED, "end", "tick"))
        title = f"Risk {P1(risk)} per trade" + (" (yours)" if idx == 0 else " (lower)")
        body.append(label(f.pl, f.oy + 26, title, NAVY, cls="ptitle"))
        body.append(fade(label(f.pl + 8, f.pt + 18, f"{mc['prob_hit_drawdown_limit'] * 100:.0f} in 100 runs hit the -{a.dd_limit * 100:.0f}% line", col, weight="700"), 2.8))
    s0, s1 = stats
    cap = (f"Same trades, two sizes. At {P1(a.risk_pct)} risk, {s0['prob_hit_drawdown_limit'] * 100:.0f} in 100 runs "
           f"fall {a.dd_limit * 100:.0f}% or more; at {P1(a.compare)}, {s1['prob_hit_drawdown_limit'] * 100:.0f} in 100.")
    return "".join(body), cap, "Each thin line is one possible future of your account. Dark line = middle outcome, shaded = 90% of outcomes. Log scale: equal steps are equal % changes."


def chart_sizing(a):
    grid = [0.0025, 0.005, 0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10]
    res = [rc.montecarlo(r, win_rate=a.win_rate, avg_win=a.avg_win, avg_loss=a.avg_loss,
                         horizon=a.horizon, sims=1200, dd_limit=a.dd_limit, seed=a.seed) for r in grid]
    f = Frame(0, 0.10, 0, 1, xfmt=P0, yfmt=P0, xlabel="Risk per trade (share of account lost if the stop is hit)",
              ylabel="Chance / size")
    hit = [(g, r["prob_hit_drawdown_limit"]) for g, r in zip(grid, res)]
    dd = [(g, r["p95_max_drawdown"]) for g, r in zip(grid, res)]
    body = [f.axes(), line(f.path(hit), RED, 2.6, 0.2, 1.6), line(f.path(dd), BLUE, 2.2, 0.6, 1.6, extra='stroke-dasharray="1"')]
    for g, v in hit:
        body.append(fade(f'<circle cx="{f.X(g):.1f}" cy="{f.Y(v):.1f}" r="3" fill="{RED}"/>', 1.6))
    you = rc.montecarlo(a.risk_pct, win_rate=a.win_rate, avg_win=a.avg_win, avg_loss=a.avg_loss,
                        horizon=a.horizon, sims=2000, dd_limit=a.dd_limit, seed=a.seed)
    x = f.X(min(a.risk_pct, 0.10))
    body.append(fade(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{f.pt}" y2="{f.pb}" stroke="{NAVY}" stroke-width="1.5" stroke-dasharray="4 3"/>'
                     f'<circle cx="{x:.1f}" cy="{f.Y(you["prob_hit_drawdown_limit"]):.1f}" r="7" fill="none" stroke="{NAVY}" stroke-width="2.5" class="pulse"/>'
                     + label(x + (-10 if a.risk_pct > 0.05 else 10), f.Y(0.06), f"You: {P1(a.risk_pct)}", NAVY, "end" if a.risk_pct > 0.05 else "start", weight="700"), 2.2))
    body.append(legend([(f"Chance of falling {a.dd_limit * 100:.0f}% or more", RED, False),
                        ("Bad-case drawdown (worst 1 in 20)", BLUE, False)], f.pl + 16, f.pt + 44))
    cap = (f"At {P1(a.risk_pct)} risk, about {you['prob_hit_drawdown_limit'] * 100:.0f} in 100 runs fall "
           f"{a.dd_limit * 100:.0f}% or more within {a.horizon} trades. The curve gets steep fast.")
    return "".join(body), cap, "Same win rate and payoff at every point. Only the size changes."


def chart_breakeven(a):
    f = Frame(0, 4.0, 0, 1, xfmt=lambda v: f"{v:g}", yfmt=P0, xlabel="Payoff: average win / average loss",
              ylabel="Win rate")
    bs = [0.05 + i * 0.02 for i in range(198)]
    gross = [(b, 1 / (1 + b)) for b in bs]
    net = [(b, (1 + a.cost) / (1 + b)) for b in bs]
    top = [(b, 1) for b in reversed(bs)]
    body = [f.axes(),
            fade(f'<path d="{f.path(net)} L{f.path(top)[1:]} Z" fill="{GREEN}" opacity=".10"/>', 1.4),
            fade(f'<path d="{f.path(net)} L{f.X(bs[-1]):.1f},{f.Y(0):.1f} L{f.X(bs[0]):.1f},{f.Y(0):.1f} Z" fill="{RED}" opacity=".07"/>', 1.4),
            line(f.path(gross), GREY, 1.6, 0.1, 1.3, extra='stroke-dasharray="5 4"'),
            line(f.path(net), RED, 2.6, 0.4, 1.4),
            fade(label(f.X(3.0), f.Y(0.75), "Makes money", GREEN, weight="700") + label(f.X(0.5), f.Y(0.12), "Loses money", RED, weight="700"), 1.6)]
    b = a.avg_win / a.avg_loss
    e = rc.expectancy(a.win_rate, a.avg_win, a.avg_loss, a.cost)
    x, y = f.X(min(max(b, 0.05), 4.0)), f.Y(a.win_rate)
    ok = e["expectancy_net_R"] > 0
    col = GREEN if ok else RED
    yb = f.Y(e["breakeven_win_rate_net"])
    body.append(fade(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y:.1f}" y2="{yb:.1f}" stroke="{col}" stroke-width="2" stroke-dasharray="3 3"/>'
                     f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{col}" class="pulse"/>'
                     + label(x + 22, y + (18 if ok else 40), f"You: win {P0(a.win_rate)}, payoff {b:.2f}", col, weight="700")
                     + label(x + 22, y + (34 if ok else 56), f"Needed with costs: {P1(e['breakeven_win_rate_net'])}", RED, cls="tick halo"), 2.0))
    body.append(legend([("Break-even with costs", RED, False), ("Break-even, no costs", GREY, True)], f.X(2.4), f.pt + 20))
    verdict = "above" if ok else "below"
    cap = (f"You win {P0(a.win_rate)} with a payoff of {b:.2f}. With costs you need {P1(e['breakeven_win_rate_net'])}, "
           f"so you are {verdict} the line by {abs(e['margin_over_breakeven_pp']):.1f} points.")
    return "".join(body), cap, "A high win rate means nothing on its own. It has to sit above the line for your payoff."


def chart_costs(a):
    parts = [("Commission", a.commission), ("Spread", a.spread), ("Slippage", a.slippage), ("Funding", a.funding)]
    parts = [(n, v / a.stop) for n, v in parts if v]
    gross = a.gross
    net = gross - sum(v for _, v in parts)
    steps = [("Edge before costs", gross, 0, gross, BLUE)]
    run = gross
    for n, v in parts:
        steps.append((n, -v, run - v, run, AMBER))
        run -= v
    steps.append(("Edge after costs", net, min(0, net), max(0, net), GREEN if net > 0 else RED))
    lo = min(0, net * 1.25)
    hi = gross * 1.12
    n = len(steps)
    f = Frame(0, n, lo, hi, xfmt=lambda v: "", yfmt=lambda v: f"{v:.2f}R", ylabel="Result per trade (R)")
    f.xt = []
    body = [f.axes()]
    bw = (f.pr - f.pl) / n * 0.62
    for i, (name, val, b0, b1, col) in enumerate(steps):
        cx = f.pl + (i + 0.5) * (f.pr - f.pl) / n
        y0, y1 = f.Y(b1), f.Y(b0)
        body.append(f'<rect x="{cx - bw / 2:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{max(1, y1 - y0):.1f}" fill="{col}" class="grow" style="animation-delay:{0.35 * i:.2f}s"/>')
        txt = f"{val:+.3f}R" if 0 < i < n - 1 else f"{val:.3f}R"
        body.append(fade(label(cx, y0 - 6, txt, "#3D4A4F", "middle", "tick", "700"), 0.35 * i + 0.4))
        body.append(label(cx, f.pb + 18, name, "#5B686C", "middle", "tick"))
    zy = f.Y(0)
    body.append(f'<line x1="{f.pl}" x2="{f.pr}" y1="{zy:.1f}" y2="{zy:.1f}" stroke="#3D4A4F" stroke-width="1"/>')
    share = (gross - net) / gross if gross > 0 else 0
    cap = f"Costs take {share * 100:.0f}% of your edge: {gross:.3f}R before costs becomes {net:.3f}R after."
    return "".join(body), cap, f"1R = your stop distance ({a.stop:g}). The tighter the stop, the bigger the same fee looks."


def chart_recovery(a):
    f = Frame(0, 0.9, 0, 4, xfmt=P0, yfmt=P0, xlabel="Loss from the top of your account",
              ylabel="Gain needed to get back")
    pts = [(x / 100, (x / 100) / (1 - x / 100)) for x in range(0, 81)]
    body = [f.axes(), line(f.path(pts), RED, 2.8, 0.1, 1.8)]
    for i, l in enumerate((0.1, 0.2, 0.3, 0.5, 0.75)):
        g = l / (1 - l)
        x, y = f.X(l), f.Y(g)
        body.append(fade(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{RED}"/>'
                         + label(x - 6, y - 10, f"-{l * 100:.0f}% needs +{g * 100:.0f}%", "#3D4A4F", "end", "tick"), 0.5 + 0.3 * i))
    if a.loss_pct is not None:
        g = a.loss_pct / (1 - a.loss_pct)
        x, y = f.X(a.loss_pct), f.Y(g)
        body.append(fade(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="none" stroke="{NAVY}" stroke-width="2.5" class="pulse"/>'
                         + label(x + 12, y + 4, f"You: -{a.loss_pct * 100:.0f}% needs +{g * 100:.0f}%", NAVY, weight="700"), 2.2))
        cap = f"A {a.loss_pct * 100:.0f}% loss needs a {g * 100:.0f}% gain just to get back to where you started."
    else:
        cap = "Losses and gains are not equal: a 50% loss needs a 100% gain to recover."
    body.append(label(f.pr - 4, f.pt + 16, "(90% loss needs +900%, off the chart)", GREY, "end", "tick"))
    return "".join(body), cap, "The deeper the hole, the faster the climb back gets out of reach."


def chart_streak(a):
    risks = [0.01, 0.02, 0.05, 0.10]
    if a.risk_pct and a.risk_pct not in risks:
        risks = sorted(risks + [a.risk_pct])
    k = a.run
    f = Frame(0, k, 0, 1, xfmt=lambda v: f"{v:.0f}", yfmt=P0, xlabel="Losses in a row",
              ylabel="Account left", m=dict(l=70, r=58, t=22, b=56))
    body = [f.axes()]
    cols = [GREEN, BLUE, AMBER, RED, NAVY]
    items = []
    for i, r in enumerate(risks):
        pts = [(j, (1 - r) ** j) for j in range(k + 1)]
        mine = a.risk_pct is not None and abs(r - a.risk_pct) < 1e-12
        col = NAVY if mine else cols[i % 4]
        body.append(line(f.path(pts), col, 3.2 if mine else 2, 0.25 * i, 1.4))
        left = (1 - r) ** k
        body.append(fade(label(f.pr + 8, f.Y(left) + 4, f"{left * 100:.0f}%", col, "start", "tick", "700"), 0.25 * i + 1.4))
        items.append((f"{P1(r)} per trade" + (" (yours)" if mine else ""), col, False))
    body.append(legend(items, f.pl + 16, f.Y(0.32)))
    odds = rc.prob_run_at_least(a.trades, a.loss_rate, k) if a.loss_rate else None
    extra = f" With {P0(a.loss_rate)} losing trades, a run of {k} shows up in {odds * 100:.0f} of 100 stretches of {a.trades} trades." if odds is not None else ""
    yr = a.risk_pct or 0.02
    cap = f"{k} losses in a row at {P1(yr)} risk leave {(1 - yr) ** k * 100:.0f}% of the account.{extra}"
    return "".join(body), cap, "Streaks are normal, not bad luck. Size so that a long one does not end the game."


def chart_liquidation(a):
    levs = sorted(set([2, 5, 10, 20, 50, 100] + [a.leverage]))
    dist = [(L, rc.liquidation(L, a.mmr, "long")["move_to_liquidation"]) for L in levs]
    d5 = rc.liquidation(5, a.mmr, "long")["move_to_liquidation"]
    depth = min(0.5, max(0.12, d5 * 1.15, (a.daily_move or 0) * 3.5))
    n = len(levs)
    f = Frame(0, n, -depth, 0, xfmt=lambda v: "", yfmt=lambda v: f"{abs(v) * 100:.0f}%" if abs(v) < 1e-9 else f"{v * 100:.0f}%", ylabel="Price move against you")
    f.xt = []
    body = [f.axes()]
    dur = 5.0
    # moving price line sweeping down
    body.append(f'<g class="sweep" style="--y0:{f.Y(0):.1f}px;--y1:{f.Y(f.y0):.1f}px;animation-duration:{dur}s">'
                f'<line x1="{f.pl}" x2="{f.pr}" y1="0" y2="0" stroke="{NAVY}" stroke-width="2"/>'
                f'<text x="{f.pr - 4}" y="-6" text-anchor="end" class="tick" fill="{NAVY}">price</text></g>')
    bw = (f.pr - f.pl) / n * 0.5
    for i, (L, d) in enumerate(dist):
        cx = f.pl + (i + 0.5) * (f.pr - f.pl) / n
        mine = L == a.leverage
        col = RED
        beyond = d > depth
        y = f.Y(-d)
        t_hit = dur * min(1, d / -f.y0)
        body.append(f'<rect x="{cx - bw / 2:.1f}" y="{f.Y(0):.1f}" width="{bw:.1f}" height="{max(1, y - f.Y(0)):.1f}" fill="{BLUE}" opacity="{0.55 if mine else 0.25}"/>')
        if beyond:
            body.append(label(cx, f.pb - 10, "(off the chart)", "#3D4A4F", "middle", "tick"))
        else:
            body.append(f'<line x1="{cx - bw / 2 - 6:.1f}" x2="{cx + bw / 2 + 6:.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="{3 if mine else 2}"/>')
            body.append(f'<g class="pop" style="animation-delay:{t_hit:.2f}s">'
                        + label(cx, y + 16, "liquidated", RED, "middle", "tick", "700") + "</g>")
        body.append(label(cx, f.pb + 18, f"{L:g}x" + (" (you)" if mine else ""), NAVY if mine else "#5B686C", "middle", "tick", "700" if mine else None))
        body.append(label(cx, (f.pb - 28) if beyond else (y - 6), f"-{d * 100:.1f}%", "#3D4A4F", "middle", "tick", "700"))
    if a.daily_move:
        y = f.Y(-a.daily_move)
        body.append(f'<line x1="{f.pl}" x2="{f.pr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{AMBER}" stroke-dasharray="6 4" stroke-width="1.8"/>')
        body.append(label(f.pl + 6, y - 6, f"a normal day: -{a.daily_move * 100:.1f}%", AMBER, cls="tick", weight="700"))
    d_you = rc.liquidation(a.leverage, a.mmr, "long")["move_to_liquidation"]
    cap = f"At {a.leverage:g}x, a {d_you * 100:.1f}% move against you wipes out the position." + (
        f" That is {d_you / a.daily_move:.1f} normal days." if a.daily_move else "")
    return "".join(body), cap, f"Long positions, maintenance margin {a.mmr * 100:.1f}%. Fees, funding and margin tiers make real liquidation come sooner."


CHARTS = {
    "fan": (chart_fan, "What could happen to your account"),
    "sizing": (chart_sizing, "How risk per trade changes the odds"),
    "breakeven": (chart_breakeven, "Is your win rate enough for your payoff?"),
    "costs": (chart_costs, "Where your edge goes"),
    "recovery": (chart_recovery, "Why big losses are hard to undo"),
    "streak": (chart_streak, "What a losing streak does"),
    "liquidation": (chart_liquidation, "How far price can move before liquidation"),
}

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#E6EEE8;font:13px ui-monospace,"Cascadia Mono","SF Mono",Menlo,Consolas,"Liberation Mono",monospace;color:#33413F;
 background-image:linear-gradient(#DCE7E0 1px,transparent 1px),linear-gradient(90deg,#DCE7E0 1px,transparent 1px);background-size:8px 8px;image-rendering:pixelated}
.card{max-width:820px;margin:24px auto;background:#FBFAF6;border:4px solid #3F6166;box-shadow:8px 8px 0 #A9C4BF}
.hd{background:#7FA6A3;color:#fff;padding:12px 16px;display:flex;align-items:center;gap:12px;border-bottom:4px solid #3F6166}
.hd h1{margin:0;flex:1;min-width:0;line-height:0}
.hd h1 svg{max-width:100%;height:auto}
.ptxt{display:block}
.hd button{font:700 12px inherit;font-family:inherit;letter-spacing:1px;text-transform:uppercase;background:#F3EBDD;color:#3F6166;border:3px solid #3F6166;padding:6px 12px;cursor:pointer;box-shadow:3px 3px 0 #3F6166}
.hd button:active{transform:translate(3px,3px);box-shadow:none}
.hd button:focus-visible{outline:3px dashed #F3EBDD;outline-offset:3px}
.cap{padding:14px 16px 2px;font-size:14px;line-height:1.55;font-weight:700;color:#33413F}
.sub{padding:0 16px 8px;color:#5E6C6D;font-size:12px;line-height:1.5}
svg.chart{display:block;width:100%;height:auto;font-family:inherit}
.plot{fill:#FFFFFF;stroke:#C9D6CF;stroke-width:2}.grid{stroke:#EEF1EC;stroke-width:2}.axis{stroke:#8FA39E;stroke-width:2}
.tick{font-size:11px;fill:#5B686C}.lab{font-size:12px;fill:#5B686C}.note{font-size:12.5px}.ptitle{font-size:13px;font-weight:700}
text.note,text.halo{paint-order:stroke;stroke:#FFFFFF;stroke-width:5px;stroke-linejoin:round}
.ft{padding:8px 16px 12px;color:#7E8B8C;font-size:11px;border-top:4px dotted #DCE3DD}
.draw{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 2s steps(28,end) forwards;stroke-linecap:square;stroke-linejoin:miter}
.fade{opacity:0;animation:fade .8s steps(4,end) forwards}
.grow{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .9s steps(8,end) forwards}
.pop{opacity:0;animation:fade .4s steps(2,end) forwards}
.pulse{animation:blink 2.4s steps(1,end) 3.5s infinite}
.sweep{animation:sweep 5s steps(40,end) forwards;transform:translateY(var(--y0))}
@keyframes draw{to{stroke-dashoffset:0}}@keyframes fade{to{opacity:1}}@keyframes grow{to{transform:scaleY(1)}}
@keyframes blink{50%{opacity:.35}}@keyframes sweep{from{transform:translateY(var(--y0))}to{transform:translateY(var(--y1))}}
@media (prefers-reduced-motion:reduce){.draw,.fade,.grow,.pop,.pulse,.sweep{animation-duration:0s!important;animation-delay:0s!important;animation-iteration-count:1!important}}
"""

JS = """
document.getElementById('rp').addEventListener('click',function(){var s=document.querySelector('svg.chart');var c=s.cloneNode(true);s.parentNode.replaceChild(c,s);});
"""


def pixelate(body):
    def sq(m):
        a = m.group(0)
        cx, cy, r = (float(re.search(rf'\b{k}="([-\d.]+)"', a).group(1)) for k in ("cx", "cy", "r"))
        r = max(PIX, round(r / PIX) * PIX)
        rest = re.sub(r'\b(cx|cy|r)="[-\d.]+"', "", a[len("<circle"):])
        return f'<rect x="{round((cx - r) / PIX) * PIX}" y="{round((cy - r) / PIX) * PIX}" width="{2 * r}" height="{2 * r}"{rest}'
    body = re.sub(r"<circle[^>]*>", sq, body)
    body = re.sub(r'stroke-width="([\d.]+)"', lambda m: f'stroke-width="{max(2, int(round(float(m.group(1)) / 2)) * 2)}"', body)
    body = re.sub(r'stroke-dasharray="(?!1")[^"]*"', 'stroke-dasharray="4 4"', body)
    return body


def render(kind, body, caption, sub, title):
    body = pixelate(body)
    ptitle, _, _ = pixel_text(title, 3)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><style>{CSS}</style></head>
<body><div class="card">
<div class="hd"><h1 aria-label="{esc(title)}">{ptitle}</h1><button id="rp" type="button">Replay</button></div>
<div class="cap">{esc(caption)}</div><div class="sub">{esc(sub)}</div>
<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(caption)}" shape-rendering="crispEdges">{body}</svg>
<div class="ft">trading-risk-guard. General education about risk, not financial advice. Simulated from the numbers given; real results vary.</div>
</div><script>{JS}</script></body></html>
"""


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("chart", choices=sorted(CHARTS))
    ap.add_argument("--out", default=None, help="output HTML path (default <chart>.html)")
    ap.add_argument("--risk-pct", type=float, default=0.02)
    ap.add_argument("--compare", type=float, default=0.01, help="lower risk to compare (fan)")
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
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    fn, title = CHARTS[a.chart]
    try:
        body, cap, sub = fn(a)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    out = a.out or f"{a.chart}.html"
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(render(a.chart, body, cap, sub, title))
    print(out)
    print(f"caption: {cap}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
