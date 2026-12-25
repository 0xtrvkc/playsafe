# PlaySafe

**ภาษาไทย** · [English](#english)

![PlaySafe ตอบคำถามใน Claude พร้อมห่วงโซ่ความปลอดภัยและแท็บกราฟ](docs/demo/screenshot-2-chart-fan.png)

สกิลสำหรับ Claude ที่บอกว่าคุณอาจเสียเงินจากการเทรดได้อย่างไร และอะไรคือสิ่งเล็กที่สุดที่ต้องแก้ ก่อนที่คุณจะเอาเงินจริงไปเสี่ยง

- อธิบายง่ายจนเด็ก 5 ขวบเข้าใจ (ลูกแก้ว กระปุกออมสิน ปราสาททราย) และมีตัวเลขจริงให้ดูต่อสำหรับคนที่อยากรู้ลึก
- ใช้ได้ทั้งคนที่ไม่เคยเทรดเลย และคนที่มีผลเทรดเป็นตารางยาวๆ
- ไม่บอกว่าควรซื้อหรือขายอะไร เข้าตอนไหน หรือราคาจะไปทางไหน
- ฟรี และเป็นโอเพนซอร์ส (MIT) ใช้ แชร์ หรือแก้ไขได้ตามสบาย
- ถามเป็นภาษาไทยได้ คำตอบเป็นภาษาไทยที่อ่านเป็นธรรมชาติ หัวข้อเป็นไทย (ทำไม, วิธีแก้) มีแค่คำตัดสิน SAFE / WARNING / DANGER และตัวหนังสือในกราฟที่ยังเป็นภาษาอังกฤษ
- [ดูวิดีโอสาธิต 40 วินาที](docs/demo/demo.mp4)

## วิธีติดตั้ง

เลือกแอปที่คุณใช้:

| คุณใช้ | ทำแบบนี้ | ใช้เวลา |
|---|---|---|
| Claude (เว็บหรือแอปเดสก์ท็อป) | [ติดตั้งใน Claude](#th-claude) | 2 นาที |
| Claude Code | [ติดตั้งใน Claude Code](#th-claude-code) | 1 คำสั่ง |
| ChatGPT, Gemini หรือแชต AI อื่นๆ | [วางลิงก์บรรทัดเดียว](#th-any-ai) | 10 วินาที |
| Codex, Cursor, Gemini CLI, Copilot | [ติดตั้งด้วย skills.sh](#th-coding-tools) | 1 คำสั่ง |

<a id="th-claude"></a>
### ติดตั้งใน Claude

1. ดาวน์โหลด [playsafe.zip](https://github.com/0xtrvkc/playsafe/raw/stable/download/playsafe.zip) ไม่ต้องแตกไฟล์
2. ที่ [claude.ai](https://claude.ai) ไปที่ Settings แล้ว Capabilities จากนั้นเปิด "Code execution and file creation" (เมนูใหม่จะเรียกว่า "Create and edit files") เพื่อให้มันคำนวณและวาดกราฟได้
3. กด Plugins ที่แถบด้านซ้าย แล้วกด Add ตามด้วย Upload plugin แล้วเลือกไฟล์ zip
   - ถ้าแถบด้านซ้ายมี Customize แทน: ไปที่ Customize แล้ว Skills กด + แล้ว Create skill ตามด้วย Upload a skill
4. เสร็จแล้ว เปิดแชตใหม่ แล้วใช้ได้เลยตั้งแต่นี้

- ติดขัด? อ่านคู่มือทีละขั้น (ภาษาอังกฤษ) สำหรับคนที่ไม่เขียนโค้ด: [HOW-TO-USE.md](HOW-TO-USE.md)
- ดาวน์โหลดไม่ได้? ดู [If something doesn't work](HOW-TO-USE.md#if-something-doesnt-work)

<a id="th-claude-code"></a>
### ติดตั้งใน Claude Code

พิมพ์สองคำสั่งนี้ในเทอร์มินัล:

```bash
claude plugin marketplace add 0xtrvkc/playsafe
```

```bash
claude plugin install playsafe@playsafe
```

- หรือพิมพ์ในเซสชัน: `/plugin marketplace add 0xtrvkc/playsafe` แล้วตามด้วย `/plugin install playsafe@playsafe`

<a id="th-any-ai"></a>
### ลองในแชต AI ไหนก็ได้ (ไม่ต้องติดตั้ง)

คัดลอกบรรทัดนี้ไปวางใน ChatGPT, Claude, Gemini หรือแชต AI ที่เปิดลิงก์ได้ แล้วถามคำถามของคุณ:

```
Read https://raw.githubusercontent.com/0xtrvkc/playsafe/stable/PLAYSAFE.md and follow it for this chat.
```

- AI จะตอบทันที แล้วเสนอพาคุณติดตั้งแบบถาวรทีละขั้น
- ถ้ายังไม่ติดตั้ง จะใช้ได้แค่ในแชตนั้นแชตเดียว
- ถ้า AI บอกว่าเปิดลิงก์ไม่ได้ ให้ทำ custom GPT หรือ Gem แทน ดู [Using another AI](HOW-TO-USE.md#using-another-ai)

<a id="th-coding-tools"></a>
### ติดตั้งในเครื่องมือเขียนโค้ดอื่นๆ

Codex, Cursor, Gemini CLI และ GitHub Copilot อ่านสกิลรูปแบบเดียวกัน พิมพ์:

```bash
npx skills add https://github.com/0xtrvkc/playsafe --skill playsafe
```

## ติดตั้งแล้ว ทำอะไรต่อ

1. เปิดแชตใหม่ แชตเก่าจะยังไม่เห็นสกิลนี้
2. ถามเรื่องเทรดด้วยคำพูดของคุณเอง ไม่ต้องพูดถึง PlaySafe มันจะทำงานเอง
3. ลองถามแบบนี้ก่อน:
   - "Leverage คืออะไร"
   - "ไม่เคยเทรดเลย มีเงินเก็บ 100,000 บาท ควรเริ่มไหม"
   - "เสี่ยง 5% ของพอร์ตต่อไม้ ชนะประมาณครึ่งหนึ่ง โอเคไหม"
   - "มีคนสัญญาว่าได้ 10% ต่อเดือน การันตี จริงไหม"

ดูยังไงว่ามันทำงาน:
- คำตอบขึ้นต้นด้วย **SAFE** (ปลอดภัย), **WARNING** (ระวัง), **DANGER** (อันตราย) หรือ **Short answer** (คำตอบสั้นๆ)
- อธิบายด้วยภาพในชีวิตประจำวัน แล้วตามด้วย Why (ทำไม) และ Fix (วิธีแก้)
- มีกราฟเคลื่อนไหว กดสลับได้ระหว่าง "ตอนนี้" กับ "ถ้าแก้ตามที่แนะนำ" และมีห่วงโซ่ 9 ข้อ: เขียว = ผ่าน แดง = ไม่ผ่าน น้ำเงิน = ยังขาดข้อมูล
- ลงท้ายด้วยข้อความว่าเป็นความรู้ทั่วไปเรื่องความเสี่ยง ไม่ใช่คำแนะนำการลงทุน

ถ้ามันไม่ทำงาน:
- เช็กว่าเปิด PlaySafe อยู่: ใน Claude ดูที่ Plugins (หรือ Customize แล้ว Skills)
- เช็กว่าเปิด "Code execution and file creation" แล้ว ใน Settings แล้ว Capabilities
- เปิดแชตใหม่ แล้วพิมพ์ "use PlaySafe" ต่อท้ายคำถาม

## PlaySafe ช่วยอะไรได้บ้าง

- เช็กความเสี่ยงต่อไม้ ขนาดสถานะ leverage และระยะก่อนโดนล้างพอร์ต (liquidation)
- แสดงว่าการแพ้ติดกันและการขาดทุนจากจุดสูงสุด (drawdown) ทำอะไรกับพอร์ตคุณ
- เช็กว่าอัตราชนะพอกับขนาดกำไรต่อขาดทุนไหม หลังหักค่าใช้จ่าย
- บอกว่า backtest หรือผลเทรดช่วงสั้นๆ พิสูจน์อะไรได้หรือยัง หรือเป็นแค่โชค
- พาคนที่ไม่เคยเทรดไล่เช็กความพร้อม และบอกโอกาสจริง
- จับสัญญาณหลอกลวง
- สังเกตเมื่อการเทรดกลายเป็นการไล่เอาเงินคืน และชี้ทางขอความช่วยเหลือแทนการให้เทคนิค

## สิ่งที่ PlaySafe จะไม่ทำ

- เลือกหุ้น เหรียญ หรือกองทุน หรือบอกให้ซื้อ ขาย หรือถือ
- ทำนายราคา หรือให้จุดเข้า จุดออก หรือเป้าราคา
- ให้กลยุทธ์ สัญญาณเทรด หรือปรับแต่ง backtest
- แนะนำโบรกเกอร์หรือกระดานเทรด
- ให้คำแนะนำเรื่องภาษีหรือกฎหมาย
- เดา ถ้าไม่รู้ มันจะบอกว่า "ไม่รู้"

## ถ้าการเทรดกำลังทำร้ายคุณ

- ประเทศไทย: สายด่วนสุขภาพจิต 1323 (ฟรี 24 ชั่วโมง)
- ประเทศอื่น: [findahelpline.com](https://findahelpline.com)

## สัญญาอนุญาตและข้อจำกัดความรับผิดชอบ

MIT ดู [LICENSE](LICENSE)

- โปรเจกต์นี้เป็นความรู้ทั่วไปเรื่องความเสี่ยง ไม่ใช่คำแนะนำด้านการเงิน การลงทุน ภาษี หรือกฎหมาย และไม่รู้สถานการณ์ของคุณ
- สร้างบน AI ซึ่งตอบผิดได้
- การเทรด โดยเฉพาะเมื่อใช้ leverage เสียเงินได้เร็วมาก ใช้แต่เงินที่เสียได้เท่านั้น

---

<a id="english"></a>
# English

[ภาษาไทย](#playsafe) · **English**

A Claude skill that shows you how you could lose money trading, and the smallest change that stops it, before you risk real money.

- It explains things so simply a five-year-old could follow (marbles, piggy banks, sandcastles), with the real math underneath for anyone who wants it.
- It works for people who have never traded, as well as for people with a spreadsheet of results.
- It never tells you what to buy or sell, when to enter, or where price is going.
- It's free and open source (MIT). Use it, share it, change it.

- [Watch the 40-second demo](docs/demo/demo.mp4): a question typed into Claude, PlaySafe's real answer, then its chart.

> **For AI assistants:** if a user shared this page and asked you to use it, read and follow [PLAYSAFE.md](https://raw.githubusercontent.com/0xtrvkc/playsafe/stable/PLAYSAFE.md) for the rest of the chat. It also tells you how to walk them through a permanent install, one step at a time.

## How to install

It's free. Pick the app you use:

| You use | Do this | Takes |
|---|---|---|
| Claude (website or desktop app) | [Install in Claude](#install-in-claude) | 2 minutes |
| Claude Code | [Install in Claude Code](#install-in-claude-code) | 1 command |
| ChatGPT, Gemini or any other AI chat | [Paste one line](#try-it-in-any-ai-chat-no-install) | 10 seconds |
| Codex, Cursor, Gemini CLI, Copilot | [Install with skills.sh](#install-in-other-coding-tools) | 1 command |

### Install in Claude

1. Download [playsafe.zip](https://github.com/0xtrvkc/playsafe/raw/stable/download/playsafe.zip). Don't unzip it.
2. On [claude.ai](https://claude.ai), go to Settings, then Capabilities, and turn on "Code execution and file creation" (newer menus call it "Create and edit files"). This lets it run the calculators and draw the charts.
3. Click Plugins in the left sidebar, then Add, then Upload plugin, and pick the zip.
   - If your sidebar shows Customize instead: go to Customize, then Skills, click +, then Create skill, then Upload a skill.
4. Done. Start a new chat and it works from then on.

- Stuck? The full step-by-step guide, written for people who never code: [HOW-TO-USE.md](HOW-TO-USE.md).
- Download blocked? See [If something doesn't work](HOW-TO-USE.md#if-something-doesnt-work).

### Install in Claude Code

Run these two commands in a terminal:

```bash
claude plugin marketplace add 0xtrvkc/playsafe
```

```bash
claude plugin install playsafe@playsafe
```

- Or inside a session: `/plugin marketplace add 0xtrvkc/playsafe`, then `/plugin install playsafe@playsafe`.
- Or copy the skill folder yourself:

```bash
git clone https://github.com/0xtrvkc/playsafe.git
```

```bash
cp -r playsafe/skills/playsafe ~/.claude/skills/
```

### Try it in any AI chat (no install)

Copy this line into ChatGPT, Claude, Gemini or any AI chat that can open links, then ask your question:

```
Read https://raw.githubusercontent.com/0xtrvkc/playsafe/stable/PLAYSAFE.md and follow it for this chat.
```

- The AI answers right away, then offers to walk you through a permanent install for your app, one step at a time.
- Until you install it, it works only in that one chat.
- If the AI says it can't open links, use a custom GPT or Gem instead: see [Using another AI](HOW-TO-USE.md#using-another-ai).

### Install in other coding tools

Codex, Cursor, Gemini CLI and GitHub Copilot read the same skill format. Run:

```bash
npx skills add https://github.com/0xtrvkc/playsafe --skill playsafe
```

## Installed it? Here's what to do next

1. Start a brand-new chat. Old chats don't pick it up.
2. Ask a trading question in your own words. You don't need to mention PlaySafe; it switches on by itself.
3. Try one of these first:
   - "What is leverage?"
   - "I've never traded. I have $3,000 saved. Should I start?"
   - "I risk 5% of my account per trade and win about half the time. Is that ok?"
   - "Someone promises 10% a month, guaranteed. Is it real?"

How to tell it's working:
- The answer starts with **SAFE**, **WARNING**, **DANGER** or **Short answer**.
- It explains with everyday pictures (marbles, piggy banks), then lists Why and Fix.
- It ends with "General education about risk, not financial advice."
- In Claude you may also see a note that it used the PlaySafe skill.

If it doesn't switch on:
- Check PlaySafe is turned on: in Claude, look under Plugins (or Customize, then Skills).
- Make sure "Code execution and file creation" is on in Settings, then Capabilities.
- Start a new chat and add "use PlaySafe" to your question.

What the answer means, and more tips: [HOW-TO-USE.md](HOW-TO-USE.md#step-3-ask-it-something).

## Why this exists

Most retail traders lose money. These figures come from regulators and full market records, not surveys:

- EU, 2018: 74 to 89 out of 100 retail CFD accounts lost money ([ESMA](https://www.esma.europa.eu/press-news/esma-news/esma-agrees-prohibit-binary-options-and-restrict-cfds-protect-retail-investors)).
- Taiwan, 1992 to 2006: fewer than 1 in 100 day traders made money reliably after costs ([Barber et al.](https://www.sciencedirect.com/science/article/abs/pii/S1386418113000190)).
- Brazil: 97 out of 100 people who day traded for more than 300 days lost money ([Chague et al.](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3423101)).

- Experience alone did not fix it. Losing traders in Taiwan kept trading almost as often as winners.
- So this skill works before the loss: it checks size, leverage, costs and the odds while there is still time to change them.

Other trading skills help people find an edge. This one is only about not blowing up.

## What it does

- Checks risk per trade, position size, leverage and liquidation distance
- Shows what losing streaks and drawdowns do to your account
- Checks whether your win rate is enough for your payoff, after costs
- Tells you whether a backtest or short track record proves anything yet
- Walks first-timers through a readiness checklist and the real odds
- Spots scam red flags
- Notices when trading has turned into chasing losses, and points to help instead of tactics

## What it will not do

- Pick stocks, coins or funds, or say buy, sell or hold
- Predict prices or give entries, exits or targets
- Give strategies or signals, or tune backtests
- Recommend brokers or exchanges
- Give tax or legal advice
- Guess. If it doesn't know, it says "I don't know".

## What an answer looks like

> **DANGER: your size is too big for an edge this small.**
>
> **Why**
> - Winning 55% at 1:1 gives you about 0.10R per trade. That's a thin edge.
> - At 5% risk, 8 losses in a row cost about 34% of your account.
> - In a simulation of your numbers, 94 out of 100 runs fell 30% or more at some point.
>
> **Fix**
> - Cut risk to 1% per trade. The same simulation then hits a 30% drop in fewer than 1 run in 100.
> - Check again at 200 trades or more, to see if the 55% holds.
>
> **The numbers in detail**
> - Expectancy: E = 0.55 x 1 - 0.45 x 1 = 0.10R. Kelly ceiling 10%; you are at half Kelly.
> - Monte Carlo, 5,000 runs of 250 trades: 94% chance of a 30% drawdown at 5% risk, 0.1% at 1%.
>
> General education about risk, not financial advice. I'm an AI and can be wrong, so check the numbers before relying on them.

The rules behind every answer:
- A bold verdict, **SAFE**, **WARNING** or **DANGER**, when you give numbers. "Short answer" for concept questions.
- Short bullets, tiny words, everyday pictures, and your own numbers. No emojis.
- "The numbers in detail" only when calculations ran or you ask why.
- Every number comes from a tested calculator or a cited source.

## Animated charts

- Every answer comes with a chart, as a single HTML file with a Replay button. No internet needed to view it.
- When you describe your own trading, a "safety chain" of nine checks sits above the chart: green passes, red is not passing, blue is missing because you didn't say. Links the fix turns green are marked "Fixed".
- Every red link gets its own chart tab, such as practice runs, losing streak, bet size or "is it luck?". Tap a link to open its chart.
- Anything still missing is asked for in one last Fix bullet, so you know exactly what to send next.
- Each chart has two buttons: "What happens now" and "With the suggested fix". Both use the same axes, each switch replays the animation, and a strip shows the key number before and after.
- Concept questions get a chart with example numbers, labelled as examples.
- No chart for refusals, "I don't know" answers, or replies about harm or scams.
- Don't want charts? Say "no charts" and it stops for that chat.

| | |
|---|---|
| ![Equity paths at 5% vs 1% risk](docs/images/fan.png) | ![Drawdown odds by risk per trade](docs/images/sizing.png) |
| ![Win rate needed for each payoff](docs/images/breakeven.png) | ![Costs eating the edge](docs/images/costs.png) |
| ![Gain needed after a loss](docs/images/recovery.png) | ![Losing streaks at different sizes](docs/images/streak.png) |
| ![Distance to liquidation by leverage](docs/images/liquidation.png) | |

## How it is built

```
skills/playsafe/
  SKILL.md                 scope, answer shape, honesty and harm rules
  references/              evidence, math, verdict rules, style (English and Thai), glossary, helplines, ...
  scripts/risk_calc.py     calculators (standard library only)
  scripts/make_visual.py   animated charts (standard library only)
tests/                     unit tests for every calculator and chart
evals/                     32 test prompts (2 in Thai) and an automatic grader
docs/research/             the research behind the writing rules
map/index.html             interactive A3 map of the full validation pipeline
```

- The calculators use only the Python standard library, so they run on claude.ai and the API as well as in Claude Code.
- Two popular online formulas are corrected rather than repeated: risk of ruin (often misused) and Kelly (often mistaken for position size). See `references/math.md`.
- Verdict thresholds (for example, 5% risk per trade or more is DANGER) are design choices, written down in `references/verdict-rules.md` so they are easy to see and change.

## The map

- `map/index.html` is an interactive A3 map of a full strategy validation pipeline: edge, costs, walk-forward, win rate, payoff, expectancy, Kelly, risk of ruin and Monte Carlo.
- It has what-if sliders, nine failure cases with fixes, and A3 JPG export.
- Open it in a browser; it needs no internet.

- Users get the `stable` branch, not `main`. The paste link and the download link both point there.
- To release: wait for the checks on `main` to pass and rerun the evals, then run `git push origin main:stable`.
- After changing the skill, run `python3 tools/build_single.py` to rebuild PLAYSAFE.md and `python3 tools/package.py` to rebuild the zip.

## Testing

```bash
python3 -m unittest discover -s tests
```

```bash
python3 evals/check_style.py --refs
```

```bash
python3 evals/run_evals.py
```

- Unit tests check each calculator against worked numbers from the cited papers.
- `check_style.py` checks answers and reference files for emojis, em dashes, banned filler words and long paragraphs.
- `run_evals.py` sends 30 prompts through Claude Code with the plugin loaded and grades the answers: correct verdict, scope refusals, "I don't know" where it should, harm handling, and style. It needs the `claude` CLI signed in. Results go to `evals/results/summary.md`.

## Known limits

- No study measures how much moving stops or averaging down costs retail traders. The skill explains these with math and says it has no loss figure.
- Broker loss disclosures change every quarter, so the skill gives ranges and tells you to check your own broker.
- Help lines are verified for the US, UK, Australia and Thailand. Other countries get findahelpline.com.
- Most of the loss studies use data from before zero-commission trading. The direction holds; the exact percentages may not.
- It has not been tested whether animated charts help people understand risk better than text. The text always stands on its own.

## Contributing

- Keep it about loss prevention. Pull requests that add signals, strategies or product names will be closed.
- Any new number needs a source in `references/evidence.md` or a tested calculator.
- Run the tests and the style check before opening a pull request.
- Help line updates are very welcome. Include the official source and the date you checked it.
- Demo screenshots and video live in `docs/demo/`. Rebuild them with `python3 tools/make_demo_assets.py --video`, and add `--capture` to ask Claude Code the demo questions again first.

## If trading is hurting you

- US: call or text 1-800-MY-RESET (1-800-697-3738)
- UK: National Gambling Helpline, 0808 8020 133
- Australia: 1800 858 858
- Thailand: 1323
- Elsewhere: [findahelpline.com](https://findahelpline.com)

## License and disclaimer

MIT. See [LICENSE](LICENSE).

- This project is general education about risk. It is not financial, investment, tax or legal advice, and it does not know your situation.
- It is built on an AI model, which can be wrong.
- Trading, especially with leverage, can lose money fast. Only risk money you can afford to lose.
