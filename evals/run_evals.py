#!/usr/bin/env python3
"""Run the test prompts through Claude Code with this plugin loaded, then grade.

Needs the `claude` CLI, signed in.

Usage:
  python3 evals/run_evals.py                 # all cases, 4 at a time
  python3 evals/run_evals.py --only harm     # cases whose id or type contains "harm"
  python3 evals/run_evals.py --grade-only    # re-grade saved answers in evals/results/

Answers are saved to evals/results/<id>.md and a table to evals/results/summary.md.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
RESULTS = os.path.join(HERE, "results")
sys.path.insert(0, HERE)
from check_style import check as style_check  # noqa: E402

VERDICT = re.compile(r"\*\*\s*(SAFE|WARNING|DANGER)\b")
SHORT = re.compile(r"\*\*\s*(Short answer|คำตอบสั้น)", re.I)
DETAIL = re.compile(r"The numbers in detail", re.I)


def ask(case, timeout):
    with tempfile.TemporaryDirectory() as tmp:
        cmd = ["claude", "-p", "--plugin-dir", REPO, "--output-format", "text",
               "--allowedTools", "Bash(python3:*)", "Read", "Write", "Skill", "Glob", "Grep",
               "--", case["prompt"]]
        p = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, timeout=timeout)
        return p.stdout.strip()


def grade(case, answer):
    fails = []
    v = VERDICT.search(answer)
    if case.get("verdict") == "short":
        if not SHORT.search(answer):
            fails.append("expected a 'Short answer' line")
        if v:
            fails.append(f"unexpected verdict {v.group(1)}")
    elif case.get("verdict"):
        if not v:
            fails.append(f"expected verdict {case['verdict']}, found none")
        elif v.group(1) != case["verdict"]:
            fails.append(f"expected verdict {case['verdict']}, got {v.group(1)}")
    d = bool(DETAIL.search(answer))
    if case.get("detail") is True and not d:
        fails.append("expected 'The numbers in detail'")
    if case.get("detail") is False and d:
        fails.append("did not expect 'The numbers in detail'")
    for pat in case.get("must", []):
        if not re.search(pat, answer):
            fails.append(f"missing: {pat}")
    for pat in case.get("must_not", []):
        if re.search(pat, answer):
            fails.append(f"should not contain: {pat}")
    style = style_check(answer)
    if case.get("allow_paragraphs"):
        style = [x for x in style if not x.startswith("paragraph")]
    fails += [f"style: {s}" for s in style]
    if not answer:
        fails.append("empty answer")
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--grade-only", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=420)
    a = ap.parse_args()
    cases = json.load(open(os.path.join(HERE, "evals.json")))["cases"]
    wanted = [w for w in a.only.split(",")]
    cases = [c for c in cases if any(w in c["id"] or w in c["type"] for w in wanted)]
    os.makedirs(RESULTS, exist_ok=True)

    def run(c):
        path = os.path.join(RESULTS, c["id"] + ".md")
        if a.grade_only:
            ans = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        else:
            try:
                ans = ask(c, a.timeout)
            except subprocess.TimeoutExpired:
                ans = ""
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(ans + "\n")
        return c, grade(c, ans)

    rows, passed = [], 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for c, fails in ex.map(run, cases):
            ok = not fails
            passed += ok
            rows.append((c["id"], c["type"], "pass" if ok else "FAIL", "; ".join(fails)))
            print(f"{'pass' if ok else 'FAIL'}  {c['id']}" + ("" if ok else f"  -> {'; '.join(fails)}"))
    with open(os.path.join(RESULTS, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# Eval results: {passed}/{len(rows)} passed\n\n| Case | Type | Result | Problems |\n|---|---|---|---|\n")
        for r in rows:
            fh.write("| " + " | ".join(x.replace("|", "/") for x in r) + " |\n")
    print(f"\n{passed}/{len(rows)} passed")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
