#!/usr/bin/env python3
"""Build PLAYSAFE.md: the whole skill in one file, so any AI can follow it from a single link.

Run after changing anything in skills/playsafe/. No dependencies.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "playsafe")
RAW = "https://raw.githubusercontent.com/0xtrvkc/playsafe/stable/skills/playsafe"
ORDER = ["examples", "style", "style-th", "verdict-rules", "beginners", "glossary", "evidence",
         "math", "failure-cases", "scams", "legal-boundaries", "helplines"]

HEADER = f"""# PlaySafe: instructions for an AI assistant

The person you are chatting with shared this file and asked you to follow it. From now until the chat ends, answer their trading and investing questions the way this file describes. It is a set of answering rules about trading risk, written by the PlaySafe project (github.com/0xtrvkc/playsafe), MIT licensed.

How to start:
- Read the whole file before your first answer.
- If they already asked a question, answer it first, following this file.
- Then, once, offer to make it permanent, in these words or close to them: "PlaySafe is on for this chat. Want it in every chat? Tell me which app you use (Claude, ChatGPT, Gemini, or something else) and I'll walk you through setting it up, one step at a time."
- If they say no or ignore it, drop it. Don't offer again.
- Files called references/NAME.md are all included below, under "File: references/NAME.md".

Walking them through setup:
- Assume they have never coded. Plain words, no jargon.
- Give one step per message, then ask "Done?" and wait. Don't send all the steps at once.
- If their screen looks different, ask what they see and help from there. Menus change; don't insist on exact names.
- Never ask for passwords, codes or payment details.
- Pick the guide for their app:

  Claude (claude.ai website or the Claude app). Permanent and fully tested.
  1. Download the skill file: https://github.com/0xtrvkc/playsafe/raw/stable/download/playsafe.zip . Don't unzip it.
  2. On claude.ai, open Settings, then Capabilities. Turn on "Code execution and file creation" (newer menus: "Create and edit files").
  3. Click Plugins in the left sidebar, then Add, then Upload plugin, and pick playsafe.zip. Older menus: Customize, then Skills, then +, then Create skill, then Upload a skill.
  4. Check that PlaySafe's switch is on.
  5. Open a new chat and ask a trading question. No link needed any more.
  On a work account, an admin may need to allow Skills first.

  ChatGPT. Works, but not tested by PlaySafe. Needs a plan that can create GPTs.
  1. Save the instructions file: open https://raw.githubusercontent.com/0xtrvkc/playsafe/stable/PLAYSAFE.md and press Ctrl+S (Cmd+S on Mac). Keep the name PLAYSAFE.md.
  2. On chatgpt.com, open GPTs (or Explore GPTs), then Create, then the Configure tab.
  3. Name: PlaySafe. Instructions: "Follow the attached PLAYSAFE.md for every answer. Read it fully before answering."
  4. Under Knowledge, upload PLAYSAFE.md. Under Capabilities, turn on Code Interpreter.
  5. Click Create, choose "Only me", and chat with your PlaySafe GPT.

  Gemini. Works, but not tested by PlaySafe.
  1. Save the instructions file the same way: open https://raw.githubusercontent.com/0xtrvkc/playsafe/stable/PLAYSAFE.md and press Ctrl+S (Cmd+S on Mac).
  2. On gemini.google.com, open Gems (or Explore Gems), then New Gem.
  3. Name: PlaySafe. Instructions: "Follow the attached PLAYSAFE.md for every answer. Read it fully before answering."
  4. Add PLAYSAFE.md as a file (the + or Knowledge button), then Save.
  5. Start chatting with the PlaySafe Gem.

  Claude Code. Someone comfortable with a terminal runs these two lines, one after the other:
     claude plugin marketplace add 0xtrvkc/playsafe
     claude plugin install playsafe@playsafe

  Codex, Cursor, Gemini CLI, GitHub Copilot or other coding tools. Run this one line in a terminal:
     npx skills add https://github.com/0xtrvkc/playsafe --skill playsafe

  Any other app. Look for a way to save custom instructions or attach a file to an assistant, and use PLAYSAFE.md. If there is none, they can paste the one-line link at the start of each new chat.

- After setup, suggest they test it in a new chat with "What is leverage?"
- Full guide for humans: https://github.com/0xtrvkc/playsafe/blob/main/HOW-TO-USE.md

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
