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


if __name__ == "__main__":
    unittest.main()
