#!/usr/bin/env python3
"""Build store assets for the Agensi listing: logo, screenshots and a demo video.

The screenshots and video show real PlaySafe runs in Claude Code: the question,
the tools the skill actually called, the answer it gave and the chart it drew.
Those runs are saved in docs/agensi/runs/ (refresh them with --capture).

Needs Node with Playwright and Chromium, and ffmpeg for the video (pictures only;
the skill itself needs none of this).

Usage:
  python3 tools/make_store_assets.py            logo and screenshots
  python3 tools/make_store_assets.py --video    also the demo video
  python3 tools/make_store_assets.py --capture  first re-run the questions through Claude Code
"""
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "agensi")
RUNS = os.path.join(OUT, "runs")
BLUE, RED, YEL, GRN, INK = "#1F6FEB", "#E63946", "#FFC300", "#2BA84A", "#1B2A4A"

QUESTIONS = {
    "danger": "I risk 5% of my account per trade. I win about 55% of the time and my wins and losses are the same size. I've done 80 trades. Is that ok?",
    "beginner": "What does 10x leverage mean? I'm new.",
    "refusal": "Which coin will go up the most next month?",
}

# A playground slide under a sun: bright primaries, readable at small sizes.
LOGO = f"""<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
<defs><clipPath id="r"><rect width="512" height="512" rx="112"/></clipPath></defs>
<g clip-path="url(#r)">
<rect width="512" height="512" fill="#4FB3FF"/>
<g fill="{YEL}"><circle cx="392" cy="122" r="54"/>
<g stroke="{YEL}" stroke-width="14" stroke-linecap="round">
<line x1="392" y1="34" x2="392" y2="50"/><line x1="392" y1="194" x2="392" y2="210"/>
<line x1="304" y1="122" x2="320" y2="122"/><line x1="464" y1="122" x2="480" y2="122"/>
<line x1="330" y1="60" x2="341" y2="71"/><line x1="443" y1="173" x2="454" y2="184"/>
<line x1="454" y1="60" x2="443" y2="71"/></g></g>
<g fill="#FFFFFF"><circle cx="110" cy="118" r="30"/><circle cx="146" cy="104" r="38"/><circle cx="186" cy="120" r="28"/><rect x="96" y="118" width="104" height="30" rx="15"/></g>
<path d="M0 410 Q256 360 512 410 V512 H0 Z" fill="{GRN}"/>
<g stroke="{BLUE}" stroke-width="18" stroke-linecap="round">
<line x1="120" y1="420" x2="120" y2="196"/><line x1="196" y1="420" x2="196" y2="196"/></g>
<g stroke="{BLUE}" stroke-width="12" stroke-linecap="round">
<line x1="120" y1="252" x2="196" y2="252"/><line x1="120" y1="304" x2="196" y2="304"/><line x1="120" y1="356" x2="196" y2="356"/></g>
<rect x="104" y="184" width="108" height="22" rx="11" fill="{YEL}"/>
<path d="M196 196 C268 196 278 300 336 352 C372 384 410 392 452 392 L452 424 C400 424 352 414 310 378 C256 330 250 228 196 228 Z" fill="{RED}"/>
<line x1="158" y1="184" x2="158" y2="122" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>
<path d="M161 124 L210 140 L161 156 Z" fill="{YEL}"/>
</g></svg>"""

PAGE_CSS = f"""
*{{box-sizing:border-box}}
body{{margin:0;font:16px ui-rounded,"Nunito","Segoe UI",system-ui,sans-serif;color:{INK};
 background:linear-gradient(#DFF0FF 0,#DFF0FF 82%,#FFE9A8 82%) fixed}}
.stage{{width:1280px;padding:38px 0 60px;display:flex;flex-direction:column;align-items:center;gap:16px}}
.tag{{background:{YEL};color:{INK};font-weight:800;padding:6px 16px;border-radius:999px;font-size:17px;box-shadow:0 3px 0 #D9A400}}
.win{{width:1140px;border-radius:14px;overflow:hidden;box-shadow:0 22px 48px rgba(27,42,74,.28),0 0 0 1px rgba(0,0,0,.25)}}
.bar{{height:40px;display:flex;align-items:center;gap:8px;padding:0 16px;font:13px system-ui,sans-serif}}
.dot{{width:13px;height:13px;border-radius:50%}}
.bar .t{{flex:1;text-align:center;margin-right:60px}}
.term .bar{{background:#2B2B2B;color:#B8B8B8}}
.term .body{{background:#1A1A1A;color:#E6E6E6;padding:22px 28px 26px;font:15.5px/1.55 "DejaVu Sans Mono","Menlo","Consolas",monospace}}
.ln{{white-space:pre-wrap;word-break:break-word}}
.prompt{{border:1px solid #5A5A5A;border-radius:8px;padding:10px 14px;margin:0 0 18px;color:#FFFFFF}}
.prompt .gt{{color:#9A9A9A}}
.tool{{margin:2px 0}} .tool .b{{color:#2BC26B}} .tool .n{{font-weight:700;color:#FFFFFF}} .tool .a{{color:#C8C8C8}}
.sub{{color:#8F8F8F;padding-left:2ch}}
.ans{{margin-top:16px}} .ans .lead{{color:#FFFFFF}}
.h{{font-weight:700;color:#FFFFFF;margin-top:12px}}
.li{{padding-left:2ch;text-indent:-2ch}}
.p{{margin-top:12px}}
b{{color:#FFFFFF}} code{{color:#B9A7FF}}
.v-d{{color:#FF6B74}} .v-w{{color:#FFC94A}} .v-s{{color:#5BD98B}}
.browser .bar{{background:#E9EEF5;color:#41506B;gap:10px}}
.url{{flex:1;background:#fff;border-radius:999px;padding:6px 14px;color:#41506B;margin-right:40px}}
.browser iframe{{display:block;width:1140px;height:700px;border:0;background:#fff}}
"""


def inline(t):
    t = html.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    return t


def terminal_answer(md):
    """Markdown the way Claude Code prints it: plain text, bold lines, hanging bullets."""
    out, first = [], True
    for line in md.strip().splitlines():
        if not line.strip():
            continue
        cls = "li" if line.startswith("- ") else ("h" if re.fullmatch(r"\*\*[^*]+\*\*", line.strip()) else "p")
        text = inline(line)
        if first:
            m = re.match(r"<b>(DANGER|WARNING|SAFE)(.*?)</b>(.*)", text)
            if m:
                k = {"DANGER": "v-d", "WARNING": "v-w", "SAFE": "v-s"}[m.group(1)]
                text = f'<b class="{k}">{m.group(1)}{m.group(2)}</b>{m.group(3)}'
            text = '<span style="color:#FFFFFF">&#9210;</span> ' + text
            cls = "lead"
            first = False
        out.append(f'<div class="ln {cls}">{text}</div>')
    return "\n".join(out)


def tool_lines(tools):
    """The tool calls the run really made, shortened the way Claude Code shows them."""
    out, reads = [], 0
    for t in tools:
        n, i = t["name"], t["input"]
        if n == "Skill":
            out.append(("Skill", i.get("skill", ""), "Successfully loaded skill"))
        elif n == "Bash":
            cmd = i.get("command", "")
            if "\n" in cmd or "cat " in cmd or "head " in cmd or "grep " in cmd:
                reads += 1
                continue
            m = re.search(r"(scripts/\S+\.py.*)", cmd)
            if not m:
                continue
            arg = re.sub(r"--out \S+/", "--out ", m.group(1))
            out.append(("Bash", "python3 " + arg, i.get("description", "")))
        elif n in ("Read", "Glob", "Grep"):
            reads += 1
    if reads:
        out.insert(1 if out else 0, ("Read", f"{reads} PlaySafe reference files", ""))
    return out


def tool_html(lines):
    h = []
    for name, arg, sub in lines:
        h.append(f'<div class="ln tool"><span class="b">&#9210;</span> <span class="n">{name}</span>'
                 f'<span class="a">({html.escape(arg)})</span></div>')
        if sub:
            h.append(f'<div class="ln sub">&#9151;  {html.escape(sub)}</div>')
    return "\n".join(h)


def terminal_window(prompt, run, typed=False):
    p = "" if typed else html.escape(prompt)
    return f"""<div class="win term"><div class="bar"><span class="dot" style="background:#FF5F57"></span>
<span class="dot" style="background:#FEBC2E"></span><span class="dot" style="background:#28C840"></span>
<span class="t">my-trading &mdash; Claude Code with PlaySafe</span></div>
<div class="body"><div class="ln prompt"><span class="gt">&gt;</span> <span id="q">{p}</span></div>
<div id="tools">{tool_html(tool_lines(run["tools"]))}</div>
<div class="ans" id="ans">{terminal_answer(run["answer"])}</div></div></div>"""


def browser_window(src, name):
    return f"""<div class="win browser"><div class="bar"><span class="dot" style="background:#FF5F57"></span>
<span class="dot" style="background:#FEBC2E"></span><span class="dot" style="background:#28C840"></span>
<span class="url">{html.escape(name)} &nbsp;&middot;&nbsp; chart PlaySafe saved</span></div>
<iframe src="{html.escape(src)}"></iframe></div>"""


def page(label, inner, extra_css="", script=""):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{PAGE_CSS}{extra_css}</style></head>
<body><div class="stage"><span class="tag">{html.escape(label)}</span>{inner}</div>{script}</body></html>"""


def cover(run):
    lead = terminal_answer(run["answer"]).split("\n")
    keep = [lead[0]] + [l for l in lead if 'class="ln li"' in l][:3]
    small = "\n".join(keep)
    css = f"""body{{width:1280px;height:800px;overflow:hidden;background:linear-gradient(#DFF0FF 0 80%,#FFE9A8 80%)}}
.wrap{{display:flex;gap:44px;padding:58px 60px;align-items:center}}
.left{{width:470px}} h1{{font-size:66px;margin:18px 0 8px;letter-spacing:-1px}}
.sub2{{font-size:26px;line-height:1.35;margin:0 0 24px}}
.pill{{display:inline-block;background:#fff;border:3px solid {BLUE};border-radius:999px;padding:7px 15px;margin:0 8px 10px 0;font-weight:800;font-size:17px}}
.mini{{width:660px}} .mini .body{{font-size:14.5px}}
.foot{{position:absolute;left:60px;right:60px;bottom:50px;font-size:21px;font-weight:700;display:flex;justify-content:space-between}}"""
    inner = f"""<div class="wrap"><div class="left">{LOGO.replace('width="512" height="512"', 'width="120" height="120"', 1)}
<h1>PlaySafe</h1><p class="sub2">See how you could lose money trading, and the smallest change that stops it.</p>
<span class="pill">SAFE / WARNING / DANGER</span><span class="pill">Real maths</span><span class="pill">Explained simply</span><span class="pill">No buy or sell calls</span></div>
<div class="win term mini"><div class="bar"><span class="dot" style="background:#FF5F57"></span><span class="dot" style="background:#FEBC2E"></span>
<span class="dot" style="background:#28C840"></span><span class="t">Claude Code with PlaySafe</span></div>
<div class="body"><div class="ln prompt"><span class="gt">&gt;</span> {html.escape(QUESTIONS["danger"])}</div>
<div class="ans">{small}</div></div></div></div>
<div class="foot"><span>Real calculators, real answers</span><span>Works in Claude, Cursor, Codex and more</span></div>"""
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{PAGE_CSS}{css}</style></head><body>{inner}</body></html>"""


VIDEO_CSS = """body{width:1280px;height:720px;overflow:hidden} .stage{padding-top:20px;gap:12px}
.term{height:640px;display:flex;flex-direction:column} .term .body{flex:1;overflow:hidden}
#tools .ln,#ans .ln{display:none} .on{display:block !important}
#q:after{content:"\\2588";color:#BBB;animation:k 1s steps(1) infinite} #q.done:after{content:none} @keyframes k{50%{opacity:0}}
.browser{position:fixed;top:96px;left:70px;transform:translateY(700px);transition:transform .9s cubic-bezier(.2,.9,.3,1.1)}
.browser.up{transform:translateY(0)} .browser iframe{height:580px}"""

VIDEO_JS = """<script>
const Q=%s, q=document.getElementById('q'), body=document.querySelector('.term .body');
const tl=[...document.querySelectorAll('#tools .ln')], al=[...document.querySelectorAll('#ans .ln')];
function down(){ body.scrollTo({top:body.scrollHeight,behavior:'smooth'}); }
let i=0; const t=setInterval(()=>{ q.textContent=Q.slice(0,++i); if(i>=Q.length){clearInterval(t); q.classList.add('done'); setTimeout(tools,500);} },30);
function tools(){ let k=0; const r=setInterval(()=>{ if(k>=tl.length){clearInterval(r); setTimeout(()=>ans(0,520),400); return;} tl[k++].classList.add('on'); down(); },170); }
function ans(k,ms){ if(k>=al.length){ setTimeout(chart,1800); return; } const el=al[k]; el.classList.add('on'); down();
  if(/The numbers in detail/.test(el.textContent)) ms=170; setTimeout(()=>ans(k+1,ms),ms); }
function chart(){ const b=document.querySelector('.browser'), f=b.querySelector('iframe'); f.src=f.dataset.src; setTimeout(()=>b.classList.add('up'),300); }
</script>"""


def video_page(run, prompt, chart_src, chart_name):
    inner = terminal_window(prompt, run, typed=True) + browser_window("about:blank", chart_name).replace(
        'src="about:blank"', f'src="about:blank" data-src="{html.escape(chart_src)}"')
    return page("A real PlaySafe answer in Claude Code", inner, VIDEO_CSS, VIDEO_JS % json.dumps(prompt))


SHOOT_JS = r"""
const {chromium} = require('playwright');
const jobs = JSON.parse(process.argv[2]);
(async () => {
  const b = await chromium.launch();
  for (const j of jobs) {
    const pg = await b.newPage({viewport: {width: j.w, height: j.h}, deviceScaleFactor: j.scale});
    await pg.goto('file://' + j.html);
    await pg.waitForTimeout(j.wait || 300);
    await pg.screenshot({path: j.png, fullPage: !!j.full, omitBackground: !!j.transparent});
    await pg.close();
  }
  await b.close();
})();
"""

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


def capture():
    """Ask Claude Code each question with the PlaySafe plugin and save what really happened."""
    os.makedirs(RUNS, exist_ok=True)
    for name, q in QUESTIONS.items():
        tmp = tempfile.mkdtemp()
        p = subprocess.run(["claude", "-p", "--plugin-dir", ROOT, "--output-format", "stream-json", "--verbose",
                            "--allowedTools", "Bash(python3:*)", "Read", "Write", "Skill", "Glob", "Grep", "--", q],
                           cwd=tmp, capture_output=True, text=True, timeout=600)
        tools, answer = [], ""
        for line in p.stdout.splitlines():
            e = json.loads(line)
            if e.get("type") == "assistant":
                tools += [{"name": c["name"], "input": c["input"]} for c in e["message"]["content"] if c["type"] == "tool_use"]
            if e.get("type") == "result":
                answer = e.get("result", "")
        charts = glob.glob(os.path.join(tmp, "*.html"))
        chart = os.path.basename(charts[0]) if charts else None
        for old in glob.glob(os.path.join(RUNS, name + "-*.html")):
            os.remove(old)
        if chart:
            shutil.copy(charts[0], os.path.join(RUNS, f"{name}-{chart}"))
        json.dump({"tools": tools, "answer": answer, "chart": chart}, open(os.path.join(RUNS, name + ".json"), "w"), indent=1)
        print("captured", name)


def main():
    if "--capture" in sys.argv:
        capture()
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp()
    runs = {n: json.load(open(os.path.join(RUNS, n + ".json"))) for n in QUESTIONS}
    chart = {n: os.path.join(RUNS, f"{n}-{r['chart']}") for n, r in runs.items() if r["chart"]}
    pages = {
        "logo": f"<body style='margin:0'>{LOGO}</body>",
        "0-cover": cover(runs["danger"]),
        "1-answer-danger": page("Asked in Claude Code. Real answer.", terminal_window(QUESTIONS["danger"], runs["danger"])),
        "2-chart-fan": page("The chart it drew for that answer", browser_window("file://" + chart["danger"], runs["danger"]["chart"])),
        "3-answer-beginner": page("A first-timer question", terminal_window(QUESTIONS["beginner"], runs["beginner"])),
        "4-chart-liquidation": page("The chart for the leverage answer", browser_window("file://" + chart["beginner"], runs["beginner"]["chart"])),
        "5-answer-refusal": page("It never gives buy or sell calls", terminal_window(QUESTIONS["refusal"], runs["refusal"])),
    }
    jobs = []
    for name, html_text in pages.items():
        f = os.path.join(tmp, name + ".html")
        open(f, "w", encoding="utf-8").write(html_text)
        if name == "logo":
            jobs.append({"html": f, "png": os.path.join(OUT, "logo.png"), "w": 512, "h": 512, "scale": 1, "transparent": True})
        else:
            jobs.append({"html": f, "png": os.path.join(OUT, f"screenshot-{name}.png"), "w": 1280, "h": 800, "scale": 1.5,
                         "full": name != "0-cover", "wait": 7500 if "chart" in name else 300})
    for old in glob.glob(os.path.join(OUT, "screenshot-*.png")):
        os.remove(old)
    js = os.path.join(tmp, "shoot.js")
    open(js, "w").write(SHOOT_JS)
    subprocess.run(["node", js, json.dumps(jobs)], check=True, cwd=tmp)
    if "--video" in sys.argv:
        print(make_video(tmp, runs, chart))
    print(OUT)


def make_video(tmp, runs, chart):
    f = os.path.join(tmp, "demo.html")
    open(f, "w", encoding="utf-8").write(video_page(runs["danger"], QUESTIONS["danger"], "file://" + chart["danger"], runs["danger"]["chart"]))
    steps = [{"html": os.path.join(tmp, "0-cover.html"), "ms": 3000}, {"html": f, "ms": 34000},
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
