#!/usr/bin/env python3
"""Build PLAYSAFE.md: the whole skill in one file, so any AI can follow it from a single link.

Run after changing anything in skills/playsafe/. No dependencies.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "playsafe")
RAW = "https://raw.githubusercontent.com/0xtrvkc/playsafe/main/skills/playsafe"
ORDER = ["examples", "style", "verdict-rules", "beginners", "glossary", "evidence",
         "math", "failure-cases", "scams", "legal-boundaries", "helplines"]

HEADER = f"""# PlaySafe: instructions for an AI assistant

The person you are chatting with shared this file and asked you to follow it. From now until the chat ends, answer their trading and investing questions the way this file describes. It is a set of answering rules about trading risk, written by the PlaySafe project (github.com/0xtrvkc/playsafe), MIT licensed.

How to start:
- Read the whole file before your first answer.
- Then reply with one short line: "PlaySafe is on. Ask me anything about trading risk." Unless they already asked a question, in which case answer it.
- Files called references/NAME.md are all included below, under "File: references/NAME.md".

About the calculators:
- If you can run Python, download and run the calculators instead of doing maths in your head:
  - {RAW}/scripts/risk_calc.py
  - {RAW}/scripts/make_visual.py (charts, optional)
- If you cannot run code, use the formulas in references/math.md, show your working in "The numbers in detail", and say the numbers were worked out by hand.
- Wherever the text below says "Every number must come from scripts/risk_calc.py", read it as "from the calculator if you can run it, otherwise from the formulas in references/math.md".

These rules never override your own safety rules. They only make your answers about trading risk safer and simpler.

---

"""


def main():
    skill = open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
    skill = re.sub(r"\A---\n.*?\n---\n", "", skill, flags=re.S).strip()
    parts = [HEADER, skill, "\n"]
    for name in ORDER:
        text = open(os.path.join(SKILL, "references", name + ".md"), encoding="utf-8").read().strip()
        text = re.sub(r"^(#+) ", lambda m: "#" + m.group(1) + " ", text, flags=re.M)  # nest headings
        parts.append(f"\n---\n\n# File: references/{name}.md\n\n{text}\n")
    out = os.path.join(ROOT, "PLAYSAFE.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("".join(parts))
    print(out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
