"""Smoke tests: every chart builds a self-contained HTML file with no network references."""
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "playsafe", "scripts", "make_visual.py")

CASES = {
    "fan": ["--risk-pct", "0.05", "--compare", "0.01", "--win-rate", "0.55", "--avg-win", "1"],
    "sizing": ["--risk-pct", "0.03", "--win-rate", "0.5", "--avg-win", "1.5"],
    "breakeven": ["--win-rate", "0.72", "--avg-win", "0.4", "--cost", "0.05"],
    "costs": ["--gross", "0.3", "--stop", "25", "--commission", "2", "--spread", "3", "--slippage", "2"],
    "recovery": ["--loss-pct", "0.4"],
    "streak": ["--risk-pct", "0.03", "--run", "8", "--loss-rate", "0.5"],
    "liquidation": ["--leverage", "25", "--daily-move", "0.03"],
    "luck": ["--win-rate", "0.55", "--logged-trades", "80"],
}


class Visuals(unittest.TestCase):
    def test_all_charts(self):
        with tempfile.TemporaryDirectory() as tmp:
            for chart, args in CASES.items():
                out = os.path.join(tmp, chart + ".html")
                p = subprocess.run([sys.executable, SCRIPT, chart, *args, "--out", out], capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stderr)
                html = open(out, encoding="utf-8").read()
                self.assertIn("<svg", html)
                self.assertIn("Replay", html)
                self.assertNotIn("http://", html.replace("http://www.w3.org", ""))
                self.assertNotIn("https://", html)
                self.assertNotIn("NaN", html)
                self.assertIn("caption:", p.stdout)
                # every chart here has a "now" and a "with the fix" scene
                self.assertEqual(html.count('<template class="scene"'), 2, chart)
                self.assertIn("With the suggested fix", html)
                self.assertIn("difference:", p.stdout)
                # follows the reader's light/dark setting: no hard-coded colours left in the chart
                self.assertIn("prefers-color-scheme:dark", html)
                import re
                svg = "".join(re.findall(r"<svg.*?</svg>", html, flags=re.S))
                self.assertEqual(re.findall(r'(?:fill|stroke)="#[0-9A-Fa-f]{3,6}"', svg), [], chart)

    def test_no_fix_draws_one_scene(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "f.html")
            p = subprocess.run([sys.executable, SCRIPT, "fan", "--risk-pct", "0.05", "--no-fix", "--out", out], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            html = open(out, encoding="utf-8").read()
            self.assertEqual(html.count('<template class="scene"'), 1)
            self.assertNotIn("With the suggested fix", html)

    def test_fix_uses_same_axes(self):
        # the fix scene must reuse the now scene's axis ticks so the change is real
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "l.html")
            subprocess.run([sys.executable, SCRIPT, "liquidation", "--leverage", "10", "--fix-leverage", "2", "--out", out], check=True, capture_output=True)
            html = open(out, encoding="utf-8").read()
            import re
            ticks = [re.findall(r'class="tick" text-anchor="end">([^<]+)<', t) for t in html.split('<template class="scene"')[1:]]
            self.assertEqual(ticks[0], ticks[1])


    def test_chain_above_chart(self):
        import json
        spec = json.dumps({"edge": "pass: Wins beat losses.", "test": "fail: 80 trades is too few.",
                           "ruin": {"now": "fail", "note": "10 losses take 40%.", "fix": "pass", "fix_note": "10 losses take 10%."}})
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "c.html")
            p = subprocess.run([sys.executable, SCRIPT, "fan", "--risk-pct", "0.05", "--chain", spec, "--out", out], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            html = open(out, encoding="utf-8").read()
            self.assertEqual(html.count('<template class="chain">'), 2)
            self.assertLess(html.index('id="chain"'), html.index('id="stage"'))  # chain sits above the chart
            self.assertIn("chain: 1 pass, 2 not passing, 6 missing", p.stdout)
            self.assertIn("fix chain: 2 pass, 1 not passing, 6 missing", p.stdout)
            self.assertIn('class="lk p chg"', html)  # the link the fix turns green is marked
            self.assertIn("Links in your safety chain that pass", html)

    def test_chain_rejects_bad_input(self):
        for spec in ('{"edgy": "pass: x"}', '{"edge": "maybe: x"}'):
            p = subprocess.run([sys.executable, SCRIPT, "fan", "--chain", spec, "--out", os.devnull], capture_output=True, text=True)
            self.assertEqual(p.returncode, 2, spec)
            self.assertIn("error:", p.stderr)


    def test_red_links_get_their_own_tabs(self):
        import json
        spec = json.dumps({"test": "fail: 80 trades is too few.", "ruin": "fail: 10 losses take 40%.",
                           "kelly": "fail: Too big.", "montecarlo": "fail: 93 in 100 fall 30%.", "edge": "pass: ok"})
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "t.html")
            p = subprocess.run([sys.executable, SCRIPT, "fan", "--risk-pct", "0.05", "--win-rate", "0.55", "--avg-win", "1",
                                "--logged-trades", "80", "--chain", spec, "--out", out], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            with open(out, encoding="utf-8") as fh:
                html = fh.read()
            # fan first (asked for), then streak, sizing and luck for the red links
            self.assertEqual(html.count('role="tab"'), 4)
            for name in ("Practice runs", "Losing streak", "Bet size", "Luck or skill"):
                self.assertIn(name, html)
            self.assertEqual(html.count('<template class="scene"'), 8)
            self.assertIn("tab 4: luck", p.stdout)
            self.assertIn("missing (put in the last Fix bullet): Win rate", p.stdout)

    def test_leverage_turns_wipe_out_into_liquidation(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "l.html")
            p = subprocess.run([sys.executable, SCRIPT, "fan", "--leverage", "20", "--chain", '{"ruin": "fail: 20x"}', "--out", out],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("tab 2: liquidation", p.stdout)

    def test_single_chart_has_no_tabs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "s.html")
            subprocess.run([sys.executable, SCRIPT, "recovery", "--loss-pct", "0.4", "--out", out], check=True, capture_output=True)
            with open(out, encoding="utf-8") as fh:
                self.assertNotIn('role="tab"', fh.read())


class SameNumbers(unittest.TestCase):
    def test_chart_matches_calculator(self):
        # the chart must quote the same Monte Carlo odds as risk_calc.py, or the answer and chart disagree
        import json
        import re
        calc = os.path.join(os.path.dirname(SCRIPT), "risk_calc.py")
        args = ["--risk-pct", "0.05", "--win-rate", "0.55", "--avg-win", "1"]
        p = subprocess.run([sys.executable, calc, "montecarlo", *args, "--json"], capture_output=True, text=True)
        if p.returncode != 0 or not p.stdout.strip().startswith("{"):
            p = subprocess.run([sys.executable, calc, "montecarlo", *args], capture_output=True, text=True)
            prob = float(re.search(r"prob_hit_drawdown_limit: ([\d.]+)", p.stdout).group(1))
        else:
            prob = json.loads(p.stdout)["prob_hit_drawdown_limit"]
        want = f"{prob * 100:.0f} in 100"
        with tempfile.TemporaryDirectory() as tmp:
            for chart in ("fan", "sizing"):
                out = os.path.join(tmp, chart + ".html")
                q = subprocess.run([sys.executable, SCRIPT, chart, *args, "--no-fix", "--out", out], capture_output=True, text=True)
                self.assertIn(want, q.stdout, chart)


if __name__ == "__main__":
    unittest.main()
