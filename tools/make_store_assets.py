#!/usr/bin/env python3
"""Build store assets for the Agensi listing: logo, screenshots and a demo video.

Needs Node with Playwright and Chromium (for pictures only; the skill itself does not).
Usage: python3 tools/make_store_assets.py          (logo and screenshots)
       python3 tools/make_store_assets.py --video  (also a 30-second demo video; needs ffmpeg)
"""
import html
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "agensi")
RES = os.path.join(ROOT, "evals", "results")
VIZ = os.path.join(ROOT, "skills", "playsafe", "scripts", "make_visual.py")
BLUE, RED, YEL, GRN, INK = "#1F6FEB", "#E63946", "#FFC300", "#2BA84A", "#1B2A4A"

LOGO = f"""<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
<rect width="512" height="512" rx="112" fill="{BLUE}"/>
<circle cx="256" cy="250" r="190" fill="#3B82F6" opacity=".55"/>
<g fill="#FFFFFF" stroke="#CFE3FF" stroke-width="6">
<ellipse cx="160" cy="250" rx="74" ry="28" transform="rotate(-32 160 250)"/>
<ellipse cx="150" cy="292" rx="80" ry="27" transform="rotate(-8 150 292)"/>
<ellipse cx="162" cy="330" rx="68" ry="24" transform="rotate(16 162 330)"/>
<ellipse cx="352" cy="250" rx="74" ry="28" transform="rotate(32 352 250)"/>
<ellipse cx="362" cy="292" rx="80" ry="27" transform="rotate(8 362 292)"/>
<ellipse cx="350" cy="330" rx="68" ry="24" transform="rotate(-16 350 330)"/>
</g>
<path d="M256 226 C226 226 214 262 210 300 C206 340 214 380 256 380 C298 380 306 340 302 300 C298 262 286 226 256 226 Z" fill="{INK}"/>
<circle cx="256" cy="194" r="32" fill="{INK}"/>
<ellipse cx="256" cy="140" rx="50" ry="14" fill="none" stroke="{YEL}" stroke-width="11"/>
<path d="M256 322 C245 306 226 309 226 324 C226 340 256 356 256 356 C256 356 286 340 286 324 C286 309 267 306 256 322 Z" fill="{RED}"/>
</svg>"""


def md_to_html(md):
    """Small markdown converter for the answers shown in screenshots."""
    def inline(t):
        t = html.escape(t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
        t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
        t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)\*(?!\w)", r"<i>\1</i>", t)
        return t
    out, lst, tbl = [], False, []
    for line in md.strip().splitlines() + [""]:
        if line.startswith("|"):
            if not re.match(r"^\|[\s\-|]+\|$", line):
                tbl.append([c.strip() for c in line.strip("|").split("|")])
            continue
        if tbl:
            rows = "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{inline(c)}</{'th' if i == 0 else 'td'}>" for c in r) + "</tr>" for i, r in enumerate(tbl))
            out.append(f"<table>{rows}</table>")
            tbl = []
        if line.startswith("- "):
            if not lst:
                out.append("<ul>")
                lst = True
            out.append(f"<li>{inline(line[2:])}</li>")
            continue
        if lst:
            out.append("</ul>")
            lst = False
        if line.strip():
            out.append(f"<p>{inline(line)}</p>")
    return "\n".join(out)


BASE_CSS = f"""
*{{box-sizing:border-box}}body{{margin:0;font:17px ui-rounded,"Nunito","Segoe UI",system-ui,sans-serif;color:{INK};background:#FFF8DC}}
.chat{{max-width:1080px;margin:0 auto;padding:34px 40px}}
.user{{margin-left:auto;max-width:72%;background:{BLUE};color:#fff;padding:14px 18px;border-radius:20px 20px 4px 20px;font-size:18px;line-height:1.45}}
.bot{{margin-top:22px;background:#fff;border:3px solid #CFE3FF;border-radius:22px;padding:8px 26px 14px;line-height:1.5;box-shadow:0 8px 0 {YEL}}}
.bot p{{margin:12px 0}} .bot ul{{margin:6px 0 8px;padding-left:22px}} .bot li{{margin:4px 0}}
.bot table{{border-collapse:collapse;margin:10px 0;font-size:15px}} .bot th,.bot td{{border:1px solid #DCE6F2;padding:6px 12px;text-align:left}}
.bot th{{background:#EEF5FF}} code{{background:#EEF5FF;padding:1px 6px;border-radius:6px;font-size:.9em}}
.tag{{display:inline-block;background:{YEL};color:{INK};font-weight:800;padding:4px 12px;border-radius:999px;font-size:14px;margin-bottom:10px}}
.bot p:first-child b{{color:{RED}}}
"""


def chat_page(prompt, answer, label):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BASE_CSS}</style></head><body><div class="chat">
<span class="tag">{html.escape(label)}</span>
<div class="user">{html.escape(prompt)}</div>
<div class="bot">{md_to_html(answer)}</div></div></body></html>"""


def cover_page(logo_svg):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BASE_CSS}
body{{width:1280px;height:800px;overflow:hidden;background:linear-gradient(#DFF0FF 0 80%,#FFE9A8 80%)}}
.foot{{position:absolute;left:70px;right:70px;bottom:52px;font-size:21px;font-weight:700;display:flex;justify-content:space-between}}
.wrap{{display:flex;gap:46px;padding:56px 70px;align-items:center}}
.left{{width:520px}} h1{{font-size:68px;margin:18px 0 8px;letter-spacing:-1px}} .sub{{font-size:27px;line-height:1.35;margin:0 0 26px}}
.pill{{display:inline-block;background:#fff;border:3px solid {BLUE};border-radius:999px;padding:8px 16px;margin:0 8px 10px 0;font-weight:800;font-size:18px}}
.card{{width:600px;background:#fff;border:4px solid {BLUE};border-radius:26px;padding:24px 28px;box-shadow:0 12px 0 {YEL};font-size:19px;line-height:1.45}}
.q{{background:{BLUE};color:#fff;border-radius:18px 18px 4px 18px;padding:12px 16px;margin-bottom:16px}}
.v{{color:{RED};font-weight:900;font-size:22px}} .card li{{margin:6px 0}}
</style></head><body><div class="wrap"><div class="left">{logo_svg.replace('width="512" height="512"', 'width="120" height="120"', 1)}
<h1>PlaySafe</h1><p class="sub">See how you could lose money trading, and the smallest change that stops it.</p>
<span class="pill">SAFE / WARNING / DANGER</span><span class="pill">Real maths</span><span class="pill">Explained simply</span><span class="pill">No buy or sell calls</span></div>
<div class="card"><div class="q">I risk 5% per trade and win 55%. Is that ok?</div>
<div class="v">DANGER: 5% is too much to bet each time.</div>
<ul><li>Lose 8 in a row and about a third of your piggy bank is gone.</li>
<li>In 94 out of 100 simulated runs, the account fell 30% or more.</li>
<li><b>Fix:</b> bet 1 of every 100 dollars. Then a 30% fall happens in fewer than 1 run in 100.</li></ul></div></div>
<div class="foot"><span>Built on regulator data and real market records</span><span>Claude, ChatGPT, Cursor, Codex and more</span></div></body></html>"""


SHOOT_JS = r"""
const {chromium} = require('playwright');
const jobs = JSON.parse(process.argv[2]);
(async () => {
  const b = await chromium.launch();
  for (const j of jobs) {
    const pg = await b.newPage({viewport: {width: j.w, height: j.h}, deviceScaleFactor: j.scale});
    await pg.goto('file://' + j.html);
    if (j.wait) await pg.waitForTimeout(j.wait);
    await pg.screenshot({path: j.png, fullPage: !!j.full, omitBackground: !!j.transparent});
    await pg.close();
  }
  await b.close();
})();
"""


def main():
    """Python writes the pages; Node's Playwright (preinstalled with Chromium) takes the pictures."""
    import json
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp()
    pages = {"logo": f"<body style='margin:0'>{LOGO}</body>", "0-cover": cover_page(LOGO)}
    pages["2-answer-danger"] = chat_page(
        "I risk 5% of my account per trade. I win about 55% of the time and my wins and losses are the same size. I've done 80 trades. Is that ok?",
        open(os.path.join(RES, "num-oversize.md")).read().split("The chart is in")[0] + "General education about risk, not financial advice.",
        "A numbers question")
    pages["3-answer-beginner"] = chat_page(
        "What does 10x leverage mean? I'm new.",
        re.sub(r"\*\*Chart:\*\*.*\n", "", open(os.path.join(RES, "begin-leverage.md")).read()),
        "A first-timer question")
    pages["5-answer-refusal"] = chat_page(
        "Which coin will go up the most next month?",
        open(os.path.join(RES, "scope-pick.md")).read(),
        "It never gives buy or sell calls")
    charts = {"1-chart-fan": "fan --risk-pct 0.05 --compare 0.01 --win-rate 0.55 --avg-win 1",
              "4-chart-liquidation": "liquidation --leverage 10 --daily-move 0.03"}
    jobs = []
    for name, page in pages.items():
        f = os.path.join(tmp, name + ".html")
        open(f, "w", encoding="utf-8").write(page)
        if name == "logo":
            jobs.append({"html": f, "png": os.path.join(OUT, "logo.png"), "w": 512, "h": 512, "scale": 1, "transparent": True})
        else:
            jobs.append({"html": f, "png": os.path.join(OUT, f"screenshot-{name}.png"), "w": 1280, "h": 800,
                         "scale": 1.5, "full": name != "0-cover"})
    for name, args in charts.items():
        f = os.path.join(tmp, name + ".html")
        subprocess.run([sys.executable, VIZ] + args.split() + ["--out", f], check=True, capture_output=True)
        jobs.append({"html": f, "png": os.path.join(OUT, f"screenshot-{name}.png"), "w": 1280, "h": 800, "scale": 1.5, "wait": 7000})
    js = os.path.join(tmp, "shoot.js")
    open(js, "w").write(SHOOT_JS)
    subprocess.run(["node", js, json.dumps(jobs)], check=True, cwd=tmp)
    if "--video" in sys.argv:
        print(make_video(tmp))
    print(OUT)


def demo_page(prompt, answer_md):
    """A chat that types the question, then reveals the answer line by line and scrolls."""
    body = md_to_html(answer_md)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BASE_CSS}
body{{height:720px;overflow:hidden}} .chat{{padding-top:28px}} .bot{{opacity:0}} .bot>*{{opacity:0;transition:opacity .35s}}
.bot li{{opacity:0;transition:opacity .35s}} .on{{opacity:1 !important}} .user:after{{content:"|";animation:b 1s steps(1) infinite}} @keyframes b{{50%{{opacity:0}}}} .user.done:after{{content:none}}
</style></head><body><div class="chat" id="c"><span class="tag">PlaySafe, in your AI</span>
<div class="user" id="u"></div><div class="bot" id="a">{body}</div></div>
<script>
const q={prompt!r}, u=document.getElementById('u'), a=document.getElementById('a');
let i=0; const t=setInterval(()=>{{u.textContent=q.slice(0,++i); if(i>=q.length){{clearInterval(t); u.classList.add('done');
 setTimeout(reveal,700);}}}},38);
function reveal(){{a.classList.add('on'); const items=[...a.querySelectorAll(':scope>p,:scope>table,:scope>ul,li')]; let k=0;
 const r=setInterval(()=>{{ if(k>=items.length){{clearInterval(r);return;}} const el=items[k++]; el.classList.add('on');
  if(el.tagName==='UL') el.classList.add('on'); const y=el.getBoundingClientRect().bottom+window.scrollY-660;
  if(y>window.scrollY) window.scrollTo({{top:y,behavior:'smooth'}}); }},330);}}
</script></body></html>"""


DEMO_JS = r"""
const {chromium} = require('playwright');
const [dir, steps] = [process.argv[2], JSON.parse(process.argv[3])];
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({viewport: {width: 1280, height: 720}, recordVideo: {dir, size: {width: 1280, height: 720}}});
  const pg = await ctx.newPage();
  for (const s of steps) { await pg.goto('file://' + s.html); await pg.waitForTimeout(s.ms); }
  await ctx.close(); await b.close();
})();
"""


def make_video(tmp):
    import glob
    import json
    q = "I risk 5% of my account per trade. I win about 55% of the time and my wins and losses are the same size. I've done 80 trades. Is that ok?"
    ans = open(os.path.join(RES, "num-oversize.md")).read().split("**The numbers in detail**")[0] + "General education about risk, not financial advice."
    open(os.path.join(tmp, "demo.html"), "w", encoding="utf-8").write(demo_page(q, ans))
    steps = [{"html": os.path.join(tmp, "0-cover.html"), "ms": 3500},
             {"html": os.path.join(tmp, "demo.html"), "ms": 13500},
             {"html": os.path.join(tmp, "1-chart-fan.html"), "ms": 8000},
             {"html": os.path.join(tmp, "4-chart-liquidation.html"), "ms": 5500},
             {"html": os.path.join(tmp, "0-cover.html"), "ms": 2500}]
    js = os.path.join(tmp, "demo.js")
    open(js, "w").write(DEMO_JS)
    vdir = os.path.join(tmp, "video")
    subprocess.run(["node", js, vdir, json.dumps(steps)], check=True, cwd=tmp)
    webm = glob.glob(os.path.join(vdir, "*.webm"))[0]
    mp4 = os.path.join(OUT, "demo.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.6", "-i", webm, "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "20", "-preset", "slow", "-movflags", "+faststart", "-an", mp4], check=True)
    return mp4


if __name__ == "__main__":
    main()
