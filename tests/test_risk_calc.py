"""Tests for risk_calc.py against worked numbers from the cited sources.

Run:  python3 -m unittest discover -s tests
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "skills", "playsafe", "scripts")
sys.path.insert(0, SCRIPTS)

import risk_calc as rc  # noqa: E402


class Expectancy(unittest.TestCase):
    def test_breakeven_with_costs(self):
        # b = 2, c = 0.1R: break-even rises from 33.3% to 36.7%
        r = rc.expectancy(0.4, 2, 1, 0.1)
        self.assertAlmostEqual(r["breakeven_win_rate_gross"], 1 / 3, places=6)
        self.assertAlmostEqual(r["breakeven_win_rate_net"], 1.1 / 3, places=6)
        self.assertAlmostEqual(r["expectancy_net_R"], 0.4 * 2 - 0.6 - 0.1, places=9)

    def test_money_inputs_convert_to_R(self):
        r = rc.expectancy(0.55, 150, 100)
        self.assertAlmostEqual(r["payoff_ratio_b"], 1.5)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            rc.expectancy(1.2, 1)


class Costs(unittest.TestCase):
    def test_cost_in_R(self):
        r = rc.costs(stop=25, commission=2, spread=2.8, slippage=2.4, funding=0.8)
        self.assertAlmostEqual(r["cost_R"], 8 / 25)


class Size(unittest.TestCase):
    def test_position_size(self):
        r = rc.position_size(10_000, 0.01, 100, 95)
        self.assertAlmostEqual(r["risk_money"], 100)
        self.assertAlmostEqual(r["units"], 20)
        self.assertAlmostEqual(r["position_value"], 2000)
        self.assertAlmostEqual(r["effective_leverage"], 0.2)

    def test_point_value(self):
        r = rc.position_size(50_000, 0.01, 5000, 4990, point_value=50)
        self.assertAlmostEqual(r["units"], 1.0)

    def test_risk_must_be_fraction(self):
        with self.assertRaises(ValueError):
            rc.position_size(1000, 2, 10, 9)


class Recovery(unittest.TestCase):
    def test_values(self):
        self.assertAlmostEqual(rc.recovery(0.2)["gain_needed_to_break_even"], 0.25)
        self.assertAlmostEqual(rc.recovery(0.5)["gain_needed_to_break_even"], 1.0)
        self.assertAlmostEqual(rc.recovery(0.9)["gain_needed_to_break_even"], 9.0)


class Streak(unittest.TestCase):
    def test_schilling_50(self):
        r = rc.streak(0.5, 100, run=6)
        self.assertAlmostEqual(r["expected_longest_losing_run"], 6.0, delta=0.1)
        self.assertAlmostEqual(r["prob_at_least_one_run"], 0.546, delta=0.002)

    def test_60_loss_rate(self):
        r = rc.streak(0.6, 100, run=8)
        self.assertAlmostEqual(r["expected_longest_losing_run"], 7.9, delta=0.15)
        self.assertAlmostEqual(r["prob_at_least_one_run"], 0.49, delta=0.02)

    def test_dp_edge_cases(self):
        self.assertEqual(rc.prob_run_at_least(5, 0.5, 6), 0.0)
        self.assertAlmostEqual(rc.prob_run_at_least(1, 0.3, 1), 0.3)
        self.assertAlmostEqual(rc.prob_run_at_least(2, 0.5, 2), 0.25)

    def test_ten_losses(self):
        # 10 straight losses leave 81.7% at 2%, 59.9% at 5%, 34.9% at 10%
        for risk, left in ((0.02, 0.817), (0.05, 0.599), (0.10, 0.349)):
            r = rc.streak(0.5, 100, run=10, risk_pct=risk)
            self.assertAlmostEqual(r["account_left_after_streak"], left, delta=0.001)


class Liquidation(unittest.TestCase):
    def test_distance(self):
        r10 = rc.liquidation(10, 0.005)
        r100 = rc.liquidation(100, 0.005)
        self.assertAlmostEqual(r10["approx_rule_1_over_L_minus_mmr"], 0.095)
        self.assertAlmostEqual(r100["approx_rule_1_over_L_minus_mmr"], 0.005)
        self.assertAlmostEqual(r10["move_to_liquidation"], 0.0955, delta=0.001)

    def test_stop_beyond_liquidation(self):
        r = rc.liquidation(50, 0.005, "long", entry=100, stop=97)
        self.assertTrue(r["stop_beyond_liquidation"])
        r = rc.liquidation(5, 0.005, "long", entry=100, stop=97)
        self.assertFalse(r["stop_beyond_liquidation"])

    def test_short(self):
        r = rc.liquidation(10, 0.005, "short", entry=100)
        self.assertGreater(r["liquidation_price"], 100)


class Kelly(unittest.TestCase):
    def test_binary(self):
        r = rc.kelly(0.55, 1.0)
        self.assertAlmostEqual(r["kelly_fraction"], 0.10)

    def test_halving_odds(self):
        r = rc.kelly(0.55, 1.0)
        h = r["prob_ever_halving_by_multiple"]
        self.assertAlmostEqual(h["full_kelly"], 0.5)
        self.assertAlmostEqual(h["half_kelly"], 0.125)
        self.assertAlmostEqual(h["quarter_kelly"], 0.0078125)

    def test_fraction_used(self):
        r = rc.kelly(0.55, 1.0, fraction_used=0.05)
        self.assertAlmostEqual(r["multiple_of_kelly"], 0.5)
        self.assertAlmostEqual(r["growth_kept"], 0.75)

    def test_numeric_close_to_binary(self):
        rv = [1.0] * 55 + [-1.0] * 45
        r = rc.kelly(r_values=rv)
        self.assertAlmostEqual(r["kelly_fraction"], 0.10, delta=0.002)

    def test_no_edge(self):
        r = rc.kelly(0.4, 1.0)
        self.assertLess(r["kelly_fraction"], 0)
        self.assertEqual(r["half_kelly"], 0.0)


class MonteCarlo(unittest.TestCase):
    def test_size_matters(self):
        lo = rc.montecarlo(0.01, win_rate=0.55, avg_win=1.0, sims=2000)
        hi = rc.montecarlo(0.05, win_rate=0.55, avg_win=1.0, sims=2000)
        self.assertLess(lo["p95_max_drawdown"], hi["p95_max_drawdown"])
        self.assertLess(lo["prob_hit_drawdown_limit"], hi["prob_hit_drawdown_limit"])

    def test_deterministic_seed(self):
        a = rc.montecarlo(0.02, win_rate=0.5, avg_win=1.5, sims=500, seed=3)
        b = rc.montecarlo(0.02, win_rate=0.5, avg_win=1.5, sims=500, seed=3)
        self.assertEqual(a["p95_max_drawdown"], b["p95_max_drawdown"])

    def test_small_sample_warning(self):
        r = rc.montecarlo(0.01, r_values=[1, -1, 2, -1, -1], sims=200)
        self.assertTrue(any("optimistic" in n for n in r["notes"]))


class Wilson(unittest.TestCase):
    def test_30_of_50(self):
        r = rc.wilson(30, 50)
        self.assertAlmostEqual(r["low"], 0.462, delta=0.001)
        self.assertAlmostEqual(r["high"], 0.724, delta=0.001)

    def test_breakeven_flag(self):
        self.assertTrue(rc.wilson(30, 50, breakeven=0.5)["range_includes_breakeven"])
        self.assertFalse(rc.wilson(300, 500, breakeven=0.5)["range_includes_breakeven"])


class Sample(unittest.TestCase):
    def test_trades_needed(self):
        self.assertEqual(rc.sample_needed(0.2, 1.5, 2)["trades_needed"], 225)
        self.assertEqual(rc.sample_needed(0.2, 1.5, 3)["trades_needed"], 507)  # 506.25 rounds up

    def test_no_edge(self):
        self.assertIsNone(rc.sample_needed(-0.1, 1.0)["trades_needed"])


class Check(unittest.TestCase):
    def test_danger_big_risk(self):
        self.assertEqual(rc.check(risk_pct=0.08)["verdict"], "DANGER")

    def test_five_percent_is_danger(self):
        self.assertEqual(rc.check(risk_pct=0.05)["verdict"], "DANGER")

    def test_above_full_kelly(self):
        r = rc.check(risk_pct=0.045, win_rate=0.52, avg_win=1.0, trades=500, wins=260)
        self.assertEqual(r["verdict"], "DANGER")

    def test_no_kelly_warning_when_no_edge(self):
        r = rc.check(risk_pct=0.01, win_rate=0.72, avg_win=0.4, cost=0.05)
        self.assertFalse(any("Kelly" in w for w in r["warning"] + r["danger"]))

    def test_warning_mid_risk(self):
        self.assertEqual(rc.check(risk_pct=0.03)["verdict"], "WARNING")

    def test_safe(self):
        r = rc.check(risk_pct=0.01, win_rate=0.5, avg_win=2.0, trades=400, wins=200)
        self.assertEqual(r["verdict"], "SAFE")

    def test_negative_edge(self):
        self.assertEqual(rc.check(risk_pct=0.01, win_rate=0.7, avg_win=0.3)["verdict"], "DANGER")

    def test_borrowed_and_chasing(self):
        self.assertEqual(rc.check(borrowed=True)["verdict"], "DANGER")
        self.assertEqual(rc.check(chasing=True)["verdict"], "DANGER")

    def test_no_stop_leverage(self):
        self.assertEqual(rc.check(leverage=10, has_stop=False)["verdict"], "DANGER")

    def test_small_sample(self):
        self.assertEqual(rc.check(risk_pct=0.01, trades=40)["verdict"], "WARNING")


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        out = subprocess.run([sys.executable, os.path.join(SCRIPTS, "risk_calc.py"), *args, "--json"],
                             capture_output=True, text=True, check=True)
        return json.loads(out.stdout)

    def test_cli_expectancy(self):
        r = self.run_cli("expectancy", "--win-rate", "0.55", "--avg-win", "1")
        self.assertAlmostEqual(r["expectancy_net_R"], 0.1)

    def test_cli_error_exit(self):
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "risk_calc.py"), "recovery", "--loss-pct", "2"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("error", p.stderr)


class CheckInputs(unittest.TestCase):
    """Cases from an outside review: check() must not hand out SAFE on nothing or on nonsense."""

    def test_nothing_given_is_no_verdict(self):
        self.assertEqual(rc.check()["verdict"], "NO VERDICT")

    def test_trade_count_alone_is_no_verdict(self):
        r = rc.check(trades=200, wins=80)
        self.assertEqual(r["verdict"], "NO VERDICT")
        self.assertTrue(any("edge" in x for x in r["not_checked"]))

    def test_negative_risk_rejected(self):
        with self.assertRaises(ValueError):
            rc.check(risk_pct=-0.05)

    def test_percent_typed_as_whole_number_rejected(self):
        with self.assertRaisesRegex(ValueError, "0.05"):
            rc.check(risk_pct=5)

    def test_liquidated_at_entry_is_danger(self):
        r = rc.check(leverage=300)
        self.assertEqual(r["verdict"], "DANGER")
        self.assertTrue(any("as soon as it opens" in x for x in r["danger"]))

    def test_bad_ranges_rejected(self):
        for kw in ({"win_rate": 1.5}, {"avg_win": 0}, {"avg_loss": -1}, {"leverage": 0.5},
                   {"trades": 10, "wins": 11}, {"wins": 5}, {"daily_move": 3}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                rc.check(**kw)

    def test_partial_safe_names_what_was_skipped(self):
        r = rc.check(risk_pct=0.01)
        self.assertEqual(r["verdict"], "SAFE")
        self.assertIn("not checked", r["meaning"])
        self.assertTrue(r["not_checked"])

    def test_full_safe_has_nothing_skipped(self):
        r = rc.check(risk_pct=0.01, win_rate=0.5, avg_win=2, cost=0.1, trades=400, wins=200)
        self.assertEqual(r["verdict"], "SAFE")
        self.assertEqual(r["not_checked"], [])


if __name__ == "__main__":
    unittest.main()
