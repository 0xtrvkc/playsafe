#!/usr/bin/env python3
"""Build demo assets for the README: logo, screenshots and a demo video.

The screenshots and video show real PlaySafe answers in a Claude chat window: the
question, the answer the skill gave and the chart it drew. The answers come from
real runs (made through Claude Code, which uses the same skill).
Those runs are saved in docs/demo/runs/ (refresh them with --capture).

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
OUT = os.path.join(ROOT, "docs", "demo")
RUNS = os.path.join(OUT, "runs")
BLUE, RED, YEL, GRN, INK = "#0B63CE", "#D12F2F", "#B7791F", "#1A7F4B", "#0F1419"

QUESTIONS = {
    "danger": "I risk 5% of my account per trade. I win about 55% of the time and my wins and losses are the same size. I've done 80 trades. Is that ok?",
    "beginner": "What does 10x leverage mean? I'm new.",
    "refusal": "Which coin will go up the most next month?",
}

# Cover slide, readable at small sizes.
LOGO = f"""<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
<rect width="512" height="512" rx="112" fill="#0F1419"/>
<g stroke="#232A33" stroke-width="4"><line x1="72" y1="148" x2="440" y2="148"/><line x1="72" y1="236" x2="440" y2="236"/><line x1="72" y1="324" x2="440" y2="324"/></g>
<line x1="72" y1="392" x2="440" y2="392" stroke="#F2555A" stroke-width="10" stroke-dasharray="22 16" stroke-linecap="round"/>
<path d="M72 300 L130 262 L170 288 L222 214 L262 246 L310 170 L352 196 L440 122" fill="none" stroke="#F0F3F6" stroke-width="22" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="440" cy="122" r="24" fill="#3DD68C"/>
</svg>"""

PAGE_CSS = f"""
*{{box-sizing:border-box}}
body{{margin:0;font:16px Inter,ui-sans-serif,system-ui,"Segoe UI",sans-serif;color:{INK};background:#F3F4F6}}
.stage{{width:1280px;padding:36px 0 60px;display:flex;flex-direction:column;align-items:center;gap:16px}}
.tag{{background:#fff;color:{INK};font:600 14px ui-monospace,Menlo,monospace;letter-spacing:.06em;padding:6px 14px;border-radius:4px;border:1px solid #DDE1E6}}
.win{{width:1100px;border-radius:18px;overflow:hidden;background:#FAF9F5;box-shadow:0 22px 48px rgba(27,42,74,.25),0 0 0 1px rgba(0,0,0,.08)}}
.bar{{height:44px;display:flex;align-items:center;gap:8px;padding:0 18px;background:#F0EEE6;border-bottom:1px solid #E4E1D6;font:14px system-ui,sans-serif;color:#5E5A50}}
.dot{{width:12px;height:12px;border-radius:50%}}
.bar .t{{flex:1;text-align:center;margin-right:60px;font-weight:600}}
.chat{{padding:30px 120px 34px;font:17px/1.62 Georgia,"Source Serif 4","Times New Roman",serif;color:#29261F}}
.user{{margin:0 0 22px auto;width:fit-content;max-width:78%;background:#EDE9DE;border-radius:18px;padding:12px 18px;
 font:16.5px/1.5 system-ui,"Segoe UI",sans-serif;color:#29261F}}
.chip{{display:inline-flex;align-items:center;gap:8px;border:1px solid #E1DDD1;background:#fff;border-radius:10px;padding:7px 12px;
 font:14px system-ui,sans-serif;color:#5E5A50;margin-bottom:14px}}
.chip .ic{{width:18px;height:18px;border-radius:5px;background:{BLUE};color:#fff;font:700 11px system-ui;display:grid;place-items:center}}
.ans p{{margin:0 0 12px}} .ans ul{{margin:0 0 14px;padding-left:24px}} .ans li{{margin:3px 0}}
.ans h4{{font:700 17px Georgia,serif;margin:16px 0 6px}}
.ans code{{font:14px "DejaVu Sans Mono",monospace;background:#EFECE3;padding:1px 6px;border-radius:5px}}
.ans .v-d{{color:{RED}}} .ans .v-w{{color:#C98500}} .ans .v-s{{color:{GRN}}}
.file{{display:flex;align-items:center;gap:12px;border:1px solid #E1DDD1;background:#fff;border-radius:12px;padding:10px 14px;
 width:fit-content;font:14px system-ui,sans-serif;margin:6px 0 16px}}
.file .ic{{width:34px;height:40px;border-radius:6px;background:{RED};color:#fff;font:800 10px system-ui;display:grid;place-items:center}}
.file small{{display:block;color:#8A8578}}
.preview{{border:1px solid #E1DDD1;border-radius:14px;overflow:hidden;margin:6px 0 18px;background:#fff}}
.preview .pt{{font:13px system-ui,sans-serif;color:#5E5A50;padding:8px 14px;border-bottom:1px solid #EEEBE2;background:#FBFAF6}}
.preview iframe{{display:block;width:100%;height:690px;border:0}}
.composer{{margin:0 120px 26px;border:1px solid #DCD8CC;border-radius:18px;background:#fff;padding:14px 18px;
 font:16px system-ui,sans-serif;color:#9A9586;display:flex;justify-content:space-between;align-items:center;box-shadow:0 2px 8px rgba(0,0,0,.04)}}
.send{{width:32px;height:32px;border-radius:9px;background:#D97757;color:#fff;display:grid;place-items:center;font:700 16px system-ui}}
"""


def inline(t):
    t = html.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    return t


def chat_answer(md):
    """Markdown rendered the way a chat app shows it: headings, bullets, bold verdict."""
    out, in_list, first = [], False, True
    for line in md.strip().splitlines() + [""]:
        s = line.strip()
        if s.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li class='blk'>{inline(s[2:])}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if not s:
            continue
        if re.fullmatch(r"\*\*[^*]+\*\*", s) and not first:
            out.append(f"<h4 class='blk'>{html.escape(s.strip('*'))}</h4>")
            continue
        text = inline(s)
        if first:
            m = re.match(r"<b>(DANGER|WARNING|SAFE)(.*?)</b>(.*)", text)
            if m:
                k = {"DANGER": "v-d", "WARNING": "v-w", "SAFE": "v-s"}[m.group(1)]
                text = f'<b class="{k}">{m.group(1)}{m.group(2)}</b>{m.group(3)}'
            first = False
        out.append(f"<p class='blk'>{text}</p>")
    return "\n".join(out)


def chip_text(tools):
    n = sum(1 for t in tools if t["name"] == "Bash" and re.search(r"scripts/\S+\.py", t["input"].get("command", ""))
            and "\n" not in t["input"].get("command", ""))
    return "Used the PlaySafe skill" + (f" &middot; ran {n} calculations" if n else "")


def chart_block(src, name, live=True):
    s = f'src="{html.escape(src)}"' if live else f'src="about:blank" data-src="{html.escape(src)}"'
    return (f'<div class="file blk"><span class="ic">HTML</span><span><b>{html.escape(name)}</b><small>Animated chart from PlaySafe</small></span></div>'
            f'<div class="preview blk"><div class="pt">{html.escape(name)}</div><iframe {s}></iframe></div>')


def chat_window(prompt, run, chart=None, answer=True, composer=False, typed=False, live=True):
    body = ""
    if answer:
        a = chat_answer(run["answer"])
        if chart:
            # the chart goes where the answer mentions it, before the disclaimer
            parts = a.rsplit("<p class='blk'>General education", 1)
            a = parts[0] + chart_block(chart, run["chart"], live) + ("<p class='blk'>General education" + parts[1] if len(parts) > 1 else "")
        body = f'<div class="chip blk"><span class="ic">PS</span>{chip_text(run["tools"])}</div><div class="ans">{a}</div>'
    user = "" if typed else f'<div class="user">{html.escape(prompt)}</div>'
    comp = (f'<div class="composer"><span id="q">Reply to Claude...</span><span class="send">&uarr;</span></div>' if composer else "")
    return f"""<div class="win"><div class="bar"><span class="dot" style="background:#FF5F57"></span>
<span class="dot" style="background:#FEBC2E"></span><span class="dot" style="background:#28C840"></span>
<span class="t">Claude &middot; with PlaySafe</span></div>
<div class="chat" id="chat">{user}<div id="u"></div>{body}</div>{comp}</div>"""


def page(label, inner, extra_css="", script=""):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{PAGE_CSS}{extra_css}</style></head>
<body><div class="stage"><span class="tag">{html.escape(label)}</span>{inner}</div>{script}</body></html>"""


def cover(run):
    first = chat_answer(run["answer"]).split("\n")
    lead = [first[0]] + ["<ul>"] + [l for l in first if l.startswith("<li")][:3] + ["</ul>"]
    css = f"""body{{width:1280px;height:800px;overflow:hidden;background:#F3F4F6}}
.wrap{{display:flex;gap:40px;padding:56px 56px;align-items:center}}
.left{{width:460px}} h1{{font-size:64px;margin:22px 0 8px;letter-spacing:-2px;font-weight:700}}
.sub2{{font-size:25px;line-height:1.35;margin:0 0 24px;color:#2A313B}}
.pill{{display:inline-block;background:#fff;border:1px solid #DDE1E6;border-radius:4px;padding:6px 12px;margin:0 8px 10px 0;font:600 14px ui-monospace,Menlo,monospace;letter-spacing:.03em;color:#2A313B}}
.mini{{width:680px}} .mini .chat{{padding:24px 30px 20px;font-size:16px}}
.foot{{position:absolute;left:56px;right:56px;bottom:44px;padding-top:22px;border-top:1px solid #DDE1E6;font:500 15px ui-monospace,Menlo,monospace;letter-spacing:.06em;text-transform:uppercase;color:#5E6673;display:flex;justify-content:space-between}}"""
    inner = f"""<div class="wrap"><div class="left">{LOGO.replace('width="512" height="512"', 'width="120" height="120"', 1)}
<h1>PlaySafe</h1><p class="sub2">See how you could lose money trading, and the smallest change that stops it.</p>
<span class="pill">SAFE / WARNING / DANGER</span><span class="pill">Real maths</span><span class="pill">Plain English</span><span class="pill">No buy or sell calls</span></div>
<div class="win mini"><div class="bar"><span class="dot" style="background:#FF5F57"></span><span class="dot" style="background:#FEBC2E"></span>
<span class="dot" style="background:#28C840"></span><span class="t">Claude &middot; with PlaySafe</span></div>
<div class="chat"><div class="user">{html.escape(QUESTIONS["danger"])}</div><div class="ans">{"".join(lead)}</div></div></div></div>
<div class="foot"><span>Real calculators, real answers</span><span>Works in Claude, ChatGPT, Cursor and more</span></div>"""
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{PAGE_CSS}{css}</style></head><body>{inner}</body></html>"""


VIDEO_CSS = """body{width:1280px;height:720px;overflow:hidden} .stage{padding-top:18px;gap:12px}
.win{height:650px;display:flex;flex-direction:column} .chat{flex:1;overflow:hidden;padding-top:24px}
.blk{display:none} .on{display:block !important} .chip.on,.file.on{display:inline-flex !important}
.preview iframe{height:520px}
#q.typing{color:#29261F} #q.typing:after{content:"|";animation:k 1s steps(1) infinite} @keyframes k{50%{opacity:0}}
.think{font:14px system-ui,sans-serif;color:#8A8578;margin:0 0 12px} .think:before{content:"\\2733  ";color:#D97757}"""

VIDEO_JS = """<script>
const Q=%s, q=document.getElementById('q'), chat=document.getElementById('chat'), u=document.getElementById('u');
const bl=[...document.querySelectorAll('.blk')];
function down(){ chat.scrollTo({top:chat.scrollHeight,behavior:'smooth'}); }
let i=0; q.textContent=''; q.classList.add('typing');
const t=setInterval(()=>{ q.textContent=Q.slice(0,++i); if(i>=Q.length){clearInterval(t); setTimeout(send,600);} },30);
function send(){ q.classList.remove('typing'); q.textContent='Reply to Claude...';
  u.className='user'; u.textContent=Q; const th=document.createElement('div'); th.className='think'; th.textContent='Checking your numbers with PlaySafe...';
  u.after(th); setTimeout(()=>{ th.remove(); show(0); },2200); }
function show(k){ if(k>=bl.length) return; const el=bl[k]; el.classList.add('on');
  const f=el.querySelector && el.querySelector('iframe'); if(f && f.dataset.src){ f.src=f.dataset.src; }
  if(el.classList.contains('preview')){ setTimeout(()=>chat.scrollTo({top:el.offsetTop-chat.offsetTop-70,behavior:'smooth'}),80); setTimeout(()=>show(k+1),9000); return; }
  if(!el.classList.contains('file')) down(); let ms=/The numbers in detail/.test(el.textContent)||window._fast?170:680; if(/The numbers in detail/.test(el.textContent)) window._fast=1;
  setTimeout(()=>show(k+1),ms); }
</script>"""


def video_page(run, prompt, chart_src, chart_name):
    inner = chat_window(prompt, run, chart=chart_src, composer=True, typed=True, live=False)
    return page("A real PlaySafe answer in Claude", inner, VIDEO_CSS, VIDEO_JS % json.dumps(prompt))


APP_CSS = f"""
*{{box-sizing:border-box}} html,body{{margin:0;height:100%}}
body{{font:15px system-ui,"Segoe UI",sans-serif;color:#29261F;background:#FAF9F5}}
.app{{display:flex;height:100%;min-height:100vh}}
.side{{width:260px;flex:none;background:#F3F1EA;border-right:1px solid #E6E3D9;padding:14px 12px;display:flex;flex-direction:column;gap:4px}}
.brand{{font:600 21px Georgia,serif;padding:6px 10px 14px;color:#29261F}}
.new{{display:flex;align-items:center;gap:10px;padding:9px 10px;border-radius:9px;font-weight:600;color:#C2603F}}
.new span{{width:22px;height:22px;border-radius:50%;background:#D97757;color:#fff;display:grid;place-items:center;font:700 15px system-ui}}
.nav{{padding:8px 10px;border-radius:9px;color:#5E5A50}}
.sec{{font-size:12px;color:#8A8578;padding:16px 10px 6px}}
.item{{padding:7px 10px;border-radius:8px;color:#3D3A32;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.item.cur{{background:#E8E5DB}}
.me{{margin-top:auto;display:flex;align-items:center;gap:10px;padding:10px;border-top:1px solid #E6E3D9}}
.me span{{width:30px;height:30px;border-radius:50%;background:#3D3A32;color:#fff;display:grid;place-items:center;font-weight:700}}
.me small{{display:block;color:#8A8578}}
.main{{flex:1;display:flex;flex-direction:column;min-width:0}}
.top{{height:52px;flex:none;display:flex;align-items:center;padding:0 22px;font-weight:600;color:#3D3A32;border-bottom:1px solid #EEEBE2}}
.split{{flex:1;display:flex;min-height:0}}
.convo{{flex:1;display:flex;flex-direction:column;min-width:0}}
.chat{{flex:1;overflow:hidden;padding:28px 0 10px}}
.col{{max-width:740px;margin:0 auto;padding:0 24px;font:16.5px/1.62 Georgia,"Source Serif 4","Times New Roman",serif}}
.user{{margin:0 0 24px auto;width:fit-content;max-width:85%;background:#EDE9DE;border-radius:16px;padding:11px 16px;font:15.5px/1.5 system-ui,sans-serif}}
.chip{{display:inline-flex;align-items:center;gap:8px;border:1px solid #E1DDD1;background:#fff;border-radius:10px;padding:6px 11px;font:13.5px system-ui,sans-serif;color:#5E5A50;margin-bottom:14px}}
.chip .ic{{width:16px;height:16px;border-radius:4px;background:#8A8578;color:#fff;font:700 10px system-ui;display:grid;place-items:center}}
.ans p{{margin:0 0 12px}} .ans ul{{margin:0 0 14px;padding-left:24px}} .ans li{{margin:3px 0}}
.ans h4{{font:700 16.5px Georgia,serif;margin:16px 0 6px}}
.ans code{{font:13.5px "DejaVu Sans Mono",monospace;background:#EFECE3;padding:1px 5px;border-radius:5px}}
.file{{display:flex;align-items:center;gap:12px;border:1px solid #E1DDD1;background:#fff;border-radius:12px;padding:10px 14px;width:fit-content;font:14px system-ui,sans-serif;margin:4px 0 16px}}
.file .ic{{width:32px;height:38px;border-radius:6px;background:#EFECE3;color:#5E5A50;font:800 9px system-ui;display:grid;place-items:center}}
.file small{{display:block;color:#8A8578}}
.acts{{display:flex;gap:14px;color:#A39E90;font:13px system-ui;margin:2px 0 20px}}
.composer{{flex:none;max-width:740px;width:calc(100% - 48px);margin:0 auto 10px;border:1px solid #DCD8CC;border-radius:18px;background:#fff;padding:14px 16px 10px;box-shadow:0 2px 10px rgba(0,0,0,.05)}}
.composer .ph{{color:#9A9586;min-height:24px;font-size:15.5px}}
.composer .row{{display:flex;justify-content:space-between;align-items:center;margin-top:10px;color:#8A8578;font-size:13px}}
.send{{width:32px;height:32px;border-radius:9px;background:#D97757;color:#fff;display:grid;place-items:center;font:700 16px system-ui}}
.fine{{text-align:center;color:#A39E90;font-size:12px;padding:0 0 10px}}
.panel{{width:56%;flex:none;border-left:1px solid #E6E3D9;background:#fff;display:flex;flex-direction:column}}
.panel .ph2{{height:46px;flex:none;display:flex;align-items:center;gap:10px;padding:0 16px;border-bottom:1px solid #EEEBE2;font-weight:600}}
.panel .ph2 small{{color:#8A8578;font-weight:400}}
.panel iframe{{flex:1;border:0;width:100%}}
"""

RECENT = ["Is 5% risk per trade too much?", "What does 10x leverage mean", "Which coin will go up next month",
          "Weekly meal plan", "Fix my CV summary", "Trip ideas for March"]


def app_page(title, convo, panel=None, typed="", extra_css="", script=""):
    items = "".join(f'<div class="item{" cur" if r == title else ""}">{html.escape(r)}</div>' for r in RECENT)
    side = f"""<div class="side"><div class="brand">Claude</div><div class="new"><span>+</span>New chat</div>
<div class="nav">Chats</div><div class="nav">Projects</div><div class="sec">Recents</div>{items}
<div class="me"><span>A</span><div>Alex<small>Pro plan</small></div></div></div>"""
    comp = f"""<div class="composer"><div class="ph" id="q">{html.escape(typed) if typed else "Reply to Claude..."}</div>
<div class="row"><span>+ &nbsp; PlaySafe skill on</span><span class="send">&uarr;</span></div></div>
<div class="fine">Claude can make mistakes. Please double-check responses.</div>"""
    pan = (f'<div class="panel"><div class="ph2">{html.escape(panel[1])} <small>HTML</small></div><iframe src="{html.escape(panel[0])}"></iframe></div>'
           if panel else "")
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{APP_CSS}{extra_css}</style></head><body>
<div class="app">{side}<div class="main"><div class="top">{html.escape(title)}</div><div class="split">
<div class="convo"><div class="chat" id="chat"><div class="col">{convo}</div></div>{comp}</div>{pan}</div></div></div>{script}</body></html>"""


def conversation(prompt, run, with_file=True, hidden=False):
    a = chat_answer(run["answer"])
    if with_file and run.get("chart"):
        parts = a.rsplit("<p class='blk'>General education", 1)
        card = (f'<div class="file blk"><span class="ic">HTML</span><span><b>{html.escape(run["chart"])}</b>'
                f'<small>Interactive chart &middot; click to open</small></span></div>')
        a = parts[0] + card + ("<p class='blk'>General education" + parts[1] if len(parts) > 1 else "")
    user = '<div id="u"></div>' if hidden else f'<div class="user">{html.escape(prompt)}</div>'
    return (f'{user}<div class="chip blk"><span class="ic">&#10003;</span>{chip_text(run["tools"])}</div>'
            f'<div class="ans">{a}</div><div class="acts blk">Copy &nbsp; Retry &nbsp; &#128077; &nbsp; &#128078;</div>')


APP_VIDEO_CSS = """.side{width:220px} .blk{display:none} .on{display:block !important} li.on{display:list-item !important} .chip.on,.file.on,.acts.on{display:flex !important}
.chip.on,.file.on{display:inline-flex !important} #q.typing{color:#29261F} #q.typing:after{content:"|";animation:k 1s steps(1) infinite}
@keyframes k{50%{opacity:0}} .think{font:14px system-ui,sans-serif;color:#8A8578;margin:0 0 12px} .think:before{content:"\\2733  ";color:#D97757}
.panel{width:0;transition:width .8s ease;overflow:hidden} .panel.open{width:58%}"""

APP_VIDEO_JS = """<script>
const Q=%s, q=document.getElementById('q'), chat=document.getElementById('chat'), u=document.getElementById('u');
const bl=[...document.querySelectorAll('.blk')], pan=document.querySelector('.panel');
function down(){ chat.scrollTo({top:chat.scrollHeight,behavior:'smooth'}); }
let i=0; q.textContent=''; q.classList.add('typing');
const t=setInterval(()=>{ q.textContent=Q.slice(0,++i); if(i>=Q.length){clearInterval(t); setTimeout(send,600);} },30);
function send(){ q.classList.remove('typing'); q.textContent='Reply to Claude...'; u.className='user'; u.textContent=Q;
  const th=document.createElement('div'); th.className='think'; th.textContent='Checking your numbers with PlaySafe...'; u.after(th);
  setTimeout(()=>{ th.remove(); show(0); },2200); }
let fast=0;
function show(k){ if(k>=bl.length){ setTimeout(openChart,900); return; } const el=bl[k]; el.classList.add('on'); down();
  if(/The numbers in detail/.test(el.textContent)) fast=1; setTimeout(()=>show(k+1), fast?170:680); }
function openChart(){ const f=pan.querySelector('iframe'); f.src=f.dataset.src; setTimeout(()=>pan.classList.add('open'),200); }
</script>"""


def app_video_page(run, prompt, chart_src):
    convo = conversation(prompt, run, hidden=True)
    pg = app_page(RECENT[0], convo, panel=("about:blank", run["chart"]), extra_css=APP_VIDEO_CSS, script=APP_VIDEO_JS % json.dumps(prompt))
    return pg.replace('<iframe src="about:blank">', f'<iframe src="about:blank" data-src="{html.escape(chart_src)}">')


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
        "1-answer-danger": app_page(RECENT[0], conversation(QUESTIONS["danger"], runs["danger"])),
        "2-chart-fan": app_page(RECENT[0], conversation(QUESTIONS["danger"], runs["danger"]), panel=("file://" + chart["danger"] + "#t3-tabs", runs["danger"]["chart"])),
        "3-answer-beginner": app_page(RECENT[1], conversation(QUESTIONS["beginner"], runs["beginner"])),
        "4-chart-liquidation": app_page(RECENT[1], conversation(QUESTIONS["beginner"], runs["beginner"]), panel=("file://" + chart["beginner"] + "#fix", runs["beginner"]["chart"])),
        "5-answer-refusal": app_page(RECENT[2], conversation(QUESTIONS["refusal"], runs["refusal"])),
    }
    jobs = []
    for name, html_text in pages.items():
        f = os.path.join(tmp, name + ".html")
        open(f, "w", encoding="utf-8").write(html_text)
        if name == "logo":
            jobs.append({"html": f, "png": os.path.join(OUT, "logo.png"), "w": 512, "h": 512, "scale": 1, "transparent": True})
        else:
            size = {"0-cover": (1280, 800), "1-answer-danger": (1440, 1390), "3-answer-beginner": (1440, 1100),
                    "5-answer-refusal": (1440, 900)}.get(name, (1440, 900))
            jobs.append({"html": f, "png": os.path.join(OUT, f"screenshot-{name}.png"), "w": size[0], "h": size[1], "scale": 1.5,
                         "wait": 7500 if "chart" in name else 300})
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
    open(f, "w", encoding="utf-8").write(app_video_page(runs["danger"], QUESTIONS["danger"], "file://" + chart["danger"] + "#auto"))
    steps = [{"html": os.path.join(tmp, "0-cover.html"), "ms": 3000}, {"html": f, "ms": 36000},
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
