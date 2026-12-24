# How to use PlaySafe

No coding needed. The fastest way takes 10 seconds.

## What PlaySafe is

- It's an add-on for Claude, the AI chat app.
- Once it's added, Claude gets better at one job: showing you how you could lose money trading, before you lose it.
- It explains things in very simple words, with everyday examples like marbles and piggy banks.
- It never tells you what to buy or sell. If it doesn't know something, it says so.

## Easiest way: paste one line

Works in ChatGPT, Claude, Gemini, or any AI chat that can open web links.

- Open a new chat.
- Copy this line, paste it in, and press send:

```
Read https://raw.githubusercontent.com/0xtrvkc/playsafe/stable/PLAYSAFE.md and follow it for this chat.
```

- Ask your question in the same message or the next one.
- The AI then offers to set it up for good. Say which app you use, and it guides you one step at a time.
- Until then, it lasts only for that chat.
- If the AI says it can't open links, use the steps below instead. They install PlaySafe in Claude for good.

## What you need

- A Claude account at claude.ai (the website or the app).
- A computer, for the first setup. After that it works on your phone too.

## Step 1: download the file

- Click this link: [download playsafe.zip](https://github.com/0xtrvkc/playsafe/raw/stable/download/playsafe.zip)
- A file called `playsafe.zip` lands in your Downloads folder.
- Don't open it or unzip it. Claude needs it exactly as it is.

## Step 2: add it to Claude

First, switch on the setting PlaySafe needs to do maths and draw charts:

- Go to claude.ai and sign in.
- Open Settings, then Capabilities.
- Turn on "Code execution and file creation". In newer menus it's called "Create and edit files".

Then upload the file:

- Click Plugins in the left sidebar, then Add, then Upload plugin.
- Pick `playsafe.zip` from your Downloads folder.
- It now shows under Your plugins. Make sure its switch is on.

Older menu? If your sidebar shows Customize instead of Plugins:

- Go to Customize, then Skills.
- Click +, then Create skill, then Upload a skill.
- Pick `playsafe.zip`.

## Step 3: ask it something

- Start a new chat. Don't use an old one.
- Ask a trading question in your own words. You don't need to say "use PlaySafe". It switches on by itself.
- Ask one question at a time.

Good first questions:

- "I've never traded. I have $3,000 saved. Should I start?"
- "What is leverage?"
- "I risk 5% of my account on each trade and win about half the time. Is that ok?"
- "Someone online promises 10% a month, guaranteed. Is it real?"

## What the answer looks like

- The first line is a quick answer, or one of three words:
  - **SAFE** means the numbers you gave hold up. It does not mean the trade is good.
  - **WARNING** means something could hurt you. Worth fixing.
  - **DANGER** means this is likely to lose you a lot. Fix it first.
- **Why** explains it simply.
- **Fix** tells you the smallest change that helps.
- **The numbers in detail** is the maths. It's only there when needed, and you can skip it.
- Most answers come with a moving chart. Press Replay to watch it again.
- Don't want charts? Say "no charts".

## Tips

- Give your real numbers if you have them: how much money, how much you risk on each trade, how often you win. The answer gets much more useful.
- If you don't have numbers yet, that's fine. Just ask.
- It won't pick stocks or coins, guess prices, choose a broker, or give tax advice. That's on purpose.
- It's an AI and can be wrong. Double-check anything important.

## Using another AI

PlaySafe was built and tested on Claude. Other AIs can use it too, but I haven't tested them, so results may be weaker.

**Coding tools** (OpenAI Codex, Cursor, Gemini CLI, GitHub Copilot)

- These read the same skill format as Claude.
- Ask whoever set up your tool to run this one line in a terminal:

```bash
npx skills add https://github.com/0xtrvkc/playsafe --skill playsafe
```

**Chat apps** (ChatGPT, Gemini, and similar)

- These don't install skills, but you can get close with a custom assistant.
- ChatGPT: create a custom GPT. Paste the text of `SKILL.md` into its Instructions, upload the files from the `references` and `scripts` folders as Knowledge, and turn on Code Interpreter.
- Gemini: create a Gem. Paste the text of `SKILL.md` into its instructions and upload the `references` files.
- You'll find all these files inside `playsafe.zip` (here you do unzip it).
- Without a way to run code, the AI does the maths in its head, so check any numbers yourself.

## If something doesn't work

- **It doesn't seem to switch on.** Check the PlaySafe switch is on in Skills, then start a brand-new chat.
- **It says it can't run the calculator.** Turn on Code execution in Settings, then start a new chat.
- **The download link says "This site can't be reached".** Some internet providers, offices and VPNs block GitHub's file server. Try one of these:
  - Turn off your VPN or ad blocker for a moment, then click the link again.
  - Try your phone's mobile data (hotspot) instead of Wi-Fi.
  - Or download the whole project: open https://github.com/0xtrvkc/playsafe/tree/stable, click the green Code button, then Download ZIP. Open that file, go into the `download` folder, and use the `playsafe.zip` inside it.
- **The upload fails.** Make sure you picked the `.zip` file itself and didn't unzip it first.
- **Can't find Plugins or Skills.** Claude moves its menus now and then. Search the Claude Help Center for "Use skills in Claude" for the current steps.
- **On a work account.** Your admin may need to turn on Skills for your organization first.

## If trading is hurting you

If you're chasing losses, using money meant for bills, or hiding trading from people close to you, talk to someone:

- US: 1-800-MY-RESET (1-800-697-3738)
- UK: National Gambling Helpline, 0808 8020 133
- Australia: 1800 858 858
- Thailand: 1323
- Anywhere else: findahelpline.com

General education about risk, not financial advice.
