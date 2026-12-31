#!/usr/bin/env python3
"""Check an answer against the skill's writing rules.

Usage:  python3 check_style.py answer.md        (exit 1 if any rule fails)
        python3 check_style.py --refs           (checks the skill's own reference files)
"""
import os
import re
import sys

BANNED_WORDS = [
    "delve", "crucial", "pivotal", "landscape", "tapestry", "testament", "underscore",
    "showcase", "foster", "enhance", "navigate", "robust", "seamless", "realm",
    "empower", "harness", "elevate", "holistic", "nuanced", "multifaceted",
    "intricate", "meticulous", "commendable", "camaraderie", "genuinely", "load-bearing",
]
BANNED_PHRASES = [
    "it's important to note", "it is important to note", "it's worth noting", "in today's market",
    "in the world of trading", "at the end of the day", "when it comes to", "plays a key role",
    "great question", "i hope this helps", "happy trading", "trade safe", "in conclusion",
    "let me know if you have", "certainly!", "absolutely!", "matters because", "as an ai language model",
    "the single most", "without sacrificing", "piggy bank", "marbles", "cookie jar", "kiddo",
]
# Thai translationese and stock AI phrases (references/style-th.md)
THAI_BANNED = [
    "ทำการ", "นำมาซึ่ง", "มันเป็นอะไรที่", "มันเป็นการยาก", "ในแง่ของ", "จากมุมมองของ", "ง่ายต่อการ",
    "มีบทบาทสำคัญ", "ถือเป็นก้าวสำคัญ", "สะท้อนให้เห็นถึง", "ยกระดับ", "สร้างคุณค่า", "ในยุคปัจจุบัน",
    "ในท้ายที่สุด", "หวังว่าจะเป็นประโยชน์", "กระปุกออมสิน", "ลูกแก้ว", "เป็นคำถามที่ดี", "นะค่ะ", "ไม่ใช่แค่",
]
THAI = re.compile("[\u0E00-\u0E7F]")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F02F\U0001F900-\U0001F9FF\u2B50\u2B55\u2705\u274C\u26A0]")
LABEL_BULLET = re.compile(r"^\s*[-*]\s+\*\*[^*]+\*\*\s*:", re.M)


def strip_code(text):
    return re.sub(r"```.*?```", "", text, flags=re.S)


def check(text, is_answer=True):
    problems = []
    body = strip_code(text)
    # words inside quotes (quoting a scammer or a user) are not the writer's own words
    low = re.sub(r'"[^"\n]{0,60}"', '""', body.lower())
    if EMOJI.search(body):
        problems.append("contains an emoji")
    if "\u2014" in body:
        problems.append("contains an em dash")
    for w in BANNED_WORDS:
        if re.search(rf"\b{w}\w*\b", low):
            problems.append(f"banned word: {w}")
    if re.search(r"\bleverag(e|es|ing)\s+(a|an|the|your|this|our)\b", low):
        problems.append("'leverage' used as a verb")
    for p in BANNED_PHRASES:
        if p in low:
            problems.append(f"banned phrase: {p}")
    for p in THAI_BANNED:
        if p in low:
            problems.append(f"Thai banned phrase: {p}")
    if THAI.search(body):
        # Royal Society spacing: a space between Thai and digits or Latin letters
        m = re.search("[\u0E01-\u0E4F][0-9A-Za-z]|[0-9A-Za-z%][\u0E01-\u0E2E]", body)
        if m:
            problems.append(f"no space between Thai and a number or English word: '{m.group(0)}'")
    if is_answer:
        if LABEL_BULLET.search(body):
            problems.append("uses '**Label**: text' bullets")
        for para in re.split(r"\n\s*\n", body):
            lines = [ln for ln in para.strip().splitlines() if ln.strip()]
            if not lines:
                continue
            if all(not re.match(r"^\s*(>\s*)?([-*]|\d+\.|#|\*\*|\||<|\[)", ln) for ln in lines):
                text = " ".join(lines)
                # a suggested message the user could say, in quotes, counts as one sentence
                text = re.sub(r'\*?"[^"]{0,400}"\*?', '"QUOTE"', text)
                sentences = re.split(r"(?<=[.!?])\s+", text)
                if len([s for s in sentences if len(s.split()) > 3]) > 2:
                    problems.append("paragraph longer than two sentences: " + lines[0][:60])
        for ln in body.splitlines():
            m = re.match(r"^\s*(>\s*)?[-*]\s+(.*)", ln)
            if m and len(m.group(2).split()) > 40:
                problems.append("bullet over 40 words: " + m.group(2)[:60])
    return problems


def main(argv):
    if argv and argv[0] == "--refs":
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "playsafe")
        bad = 0
        for dirpath, _, files in os.walk(root):
            for f in files:
                if f.endswith(".md"):
                    path = os.path.join(dirpath, f)
                    text = open(path, encoding="utf-8").read()
                    # the ban lists themselves are allowed to name banned words
                    if f in ("style.md", "style-th.md") or f == "SKILL.md":
                        text = re.sub(r"(?s)## Particles.*?## Trading terms", "", text)
                        text = re.sub(r"(?s)## Ban list.*?## Before and after", "", text)
                        text = re.sub(r"(?m)^- Never use:.*$", "", text)
                        text = re.sub(r"(?m)^.*children's pictures.*$", "", text)
                        text = re.sub(r"(?s)Before:\n>.*?After:", "", text)
                    probs = [p for p in check(text, is_answer=False)]
                    for p in probs:
                        print(f"{os.path.relpath(path, root)}: {p}")
                        bad += 1
        print("ok" if not bad else f"{bad} problem(s)")
        return 1 if bad else 0
    text = open(argv[0], encoding="utf-8").read() if argv else sys.stdin.read()
    probs = check(text)
    for p in probs:
        print(p)
    print("ok" if not probs else f"{len(probs)} problem(s)")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
