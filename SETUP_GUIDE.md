# Crypto Telegram Bot — Setup Guide

Your bot will give you live crypto prices, top movers, trending coins, the Fear & Greed Index, and the latest news from CoinDesk, Cointelegraph, Decrypt, The Block, and Bitcoin Magazine — right inside Telegram.

You don't need a computer running. We'll host it for free in the cloud (Railway). Total time: ~10 minutes.

---

## Step 1 — Create your bot in Telegram

1. Open Telegram and search for **@BotFather** (the official one — it has a blue checkmark).
2. Tap **Start**.
3. Send `/newbot`.
4. BotFather asks for a **name** — type anything (e.g. `My Crypto Bot`).
5. BotFather asks for a **username** — it must end in `bot` (e.g. `mazen_crypto_bot`).
6. BotFather replies with a token that looks like:
   `7894561234:AAH-abcdEFGhijkLMnopQRstuvWXyz12345`
7. **Copy that token.** Treat it like a password — never share it publicly.

While you're there, send BotFather `/setcommands`, pick your bot, and paste this so commands appear in the menu:

```
price - Price of a coin (e.g. /price btc)
top - Top 10 coins by market cap
trending - Trending coins right now
gainers - Top 24h gainers
losers - Top 24h losers
news - Latest crypto headlines
fear - Fear & Greed Index
help - Show commands
```

---

## Step 2 — Host it for free on Railway

Railway gives you free 24/7 hosting. The bot runs there even when your phone is off.

1. Go to **https://railway.app** and sign up (use your GitHub or Google account — free tier is enough).
2. Click **New Project → Deploy from GitHub repo**.
   - If you've never used GitHub, the quickest path is:
     - Go to **https://github.com** and create a free account.
     - Create a new **public** repository called `crypto-telegram-bot`.
     - Click **Add file → Upload files** and upload these 4 files I gave you:
       - `bot.py`
       - `requirements.txt`
       - `Dockerfile`
       - `Procfile`
     - Click **Commit changes**.
   - Back in Railway, connect your GitHub and pick the `crypto-telegram-bot` repo.
3. Railway detects the Dockerfile and starts building.
4. While it builds, open **Variables** in the Railway project, click **+ New Variable**, and add:
   - **Name:** `BOT_TOKEN`
   - **Value:** the token BotFather gave you in Step 1
5. Click **Deploy** (or it auto-deploys after you set the variable).
6. Watch the **Deployments → Logs** tab. When you see `Bot starting…`, you're live.

---

## Step 3 — Use it

Open Telegram, search for your bot by the username you picked, and tap **Start**.

Try:
- `/price btc`
- `/price ethereum`
- `/top`
- `/trending`
- `/gainers`
- `/news`
- `/fear`

---

## Alternative hosts (if Railway isn't available)

The same 4 files work on:
- **Render.com** — New → Background Worker → connect repo → set `BOT_TOKEN` env var.
- **Fly.io** — `fly launch` then `fly secrets set BOT_TOKEN=...`
- **Your own computer** — `pip install -r requirements.txt`, then `BOT_TOKEN=xxx python bot.py`

---

## Adding more news sources or coins later

Open `bot.py` and edit the `NEWS_FEEDS` list near the top — drop in any RSS feed URL with a label. Re-deploy and you're done.

---

## ⚠️ Important disclaimer

This bot shows you **information**: prices, market data, and news headlines. It does **not** tell you what to buy. Anyone — including bots, influencers, or websites — claiming to know which coin will go up is either guessing or trying to sell you something. Crypto is highly volatile and you can lose all of your money. Always do your own research, never invest more than you can afford to lose, and consider speaking with a licensed financial advisor for personalized advice.
