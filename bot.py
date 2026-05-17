"""
Crypto Telegram Bot
-------------------
Live prices + news + market overview from CoinGecko and major crypto news outlets.

Commands:
  /start      - Welcome message
  /help       - List commands
  /price BTC  - Get current price of a coin (symbol or name)
  /top        - Top 10 coins by market cap
  /trending   - Trending coins on CoinGecko right now
  /gainers    - Top 10 gainers in the last 24h
  /losers     - Top 10 losers in the last 24h
  /news       - Latest headlines from CoinDesk, Cointelegraph, Decrypt, The Block
  /fear       - Crypto Fear & Greed Index

No API keys required. CoinGecko's free public API and RSS feeds are used.

DISCLAIMER: This bot is for information only. It is NOT financial advice.
Crypto is highly volatile. Do your own research before investing.
"""

import asyncio
import html
import logging
import os
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

import httpx
from telegram import Update, constants
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

# ---------- Config ----------

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
if not BOT_TOKEN:
    raise SystemExit(
        "BOT_TOKEN environment variable is not set. "
        "Get a token from @BotFather on Telegram and set BOT_TOKEN."
    )

COINGECKO = "https://api.coingecko.com/api/v3"
FNG_URL = "https://api.alternative.me/fng/"

# Most-read crypto news outlets, via their public RSS feeds.
NEWS_FEEDS = [
    ("CoinDesk",      "https://www.coindesk.com/arc/outboundfeeds/rss/"),
    ("Cointelegraph", "https://cointelegraph.com/rss"),
    ("Decrypt",       "https://decrypt.co/feed"),
    ("The Block",     "https://www.theblock.co/rss.xml"),
    ("Bitcoin Mag",   "https://bitcoinmagazine.com/.rss/full/"),
]

HTTP_TIMEOUT = 15.0
USER_AGENT = "CryptoTelegramBot/1.0 (+https://t.me)"

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("cryptobot")


# ---------- HTTP helper ----------

async def fetch_json(url: str, params: dict | None = None) -> dict | list:
    async with httpx.AsyncClient(
        timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}
    ) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        return r.json()


async def fetch_text(url: str) -> str:
    async with httpx.AsyncClient(
        timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}
    ) as client:
        r = await client.get(url)
        r.raise_for_status()
        return r.text


# ---------- Formatting helpers ----------

def fmt_price(p: float) -> str:
    if p is None:
        return "n/a"
    if p >= 1:
        return f"${p:,.2f}"
    if p >= 0.01:
        return f"${p:,.4f}"
    return f"${p:,.8f}".rstrip("0").rstrip(".")


def fmt_change(c: float | None) -> str:
    if c is None:
        return ""
    arrow = "🟢" if c >= 0 else "🔴"
    return f"{arrow} {c:+.2f}%"


def fmt_big(n: float | None) -> str:
    if n is None:
        return "n/a"
    for unit in ("", "K", "M", "B", "T"):
        if abs(n) < 1000:
            return f"${n:,.2f}{unit}"
        n /= 1000
    return f"${n:,.2f}P"


DISCLAIMER = (
    "\n<i>Info only — not financial advice. Crypto is volatile; "
    "do your own research.</i>"
)


# ---------- Command handlers ----------

async def start(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    name = update.effective_user.first_name if update.effective_user else "there"
    msg = (
        f"👋 Hi {html.escape(name)}! I'm your crypto info bot.\n\n"
        "I can give you live prices, market overviews, trending coins, "
        "and headlines from the top crypto news outlets.\n\n"
        "Type /help to see everything I can do."
        f"{DISCLAIMER}"
    )
    await update.message.reply_text(msg, parse_mode=constants.ParseMode.HTML)


async def help_cmd(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    msg = (
        "<b>Commands</b>\n"
        "/price &lt;coin&gt; — price of a coin (e.g. <code>/price btc</code>)\n"
        "/top — top 10 coins by market cap\n"
        "/trending — what's trending on CoinGecko\n"
        "/gainers — biggest 24h gainers (top 250)\n"
        "/losers — biggest 24h losers (top 250)\n"
        "/news — latest headlines from major crypto outlets\n"
        "/fear — Crypto Fear &amp; Greed Index\n"
        "/help — this menu"
        f"{DISCLAIMER}"
    )
    await update.message.reply_text(msg, parse_mode=constants.ParseMode.HTML)


async def price(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not ctx.args:
        await update.message.reply_text(
            "Tell me which coin. Example: /price btc"
        )
        return
    query = " ".join(ctx.args).strip()
    try:
        # Resolve query (symbol or name) to a CoinGecko id via /search.
        search = await fetch_json(f"{COINGECKO}/search", {"query": query})
        coins = search.get("coins") or []
        if not coins:
            await update.message.reply_text(
                f"Couldn't find a coin matching <b>{html.escape(query)}</b>.",
                parse_mode=constants.ParseMode.HTML,
            )
            return
        coin = coins[0]
        coin_id = coin["id"]

        data = await fetch_json(
            f"{COINGECKO}/coins/markets",
            {"vs_currency": "usd", "ids": coin_id, "price_change_percentage": "1h,24h,7d"},
        )
        if not data:
            await update.message.reply_text("No market data available.")
            return
        c = data[0]
        msg = (
            f"<b>{html.escape(c['name'])} ({c['symbol'].upper()})</b>\n"
            f"Price: <b>{fmt_price(c.get('current_price'))}</b>\n"
            f"1h:  {fmt_change(c.get('price_change_percentage_1h_in_currency'))}\n"
            f"24h: {fmt_change(c.get('price_change_percentage_24h_in_currency'))}\n"
            f"7d:  {fmt_change(c.get('price_change_percentage_7d_in_currency'))}\n"
            f"Market cap: {fmt_big(c.get('market_cap'))}\n"
            f"24h volume: {fmt_big(c.get('total_volume'))}\n"
            f"Rank: #{c.get('market_cap_rank', 'n/a')}"
            f"{DISCLAIMER}"
        )
        await update.message.reply_text(msg, parse_mode=constants.ParseMode.HTML)
    except Exception as e:
        log.exception("price failed")
        await update.message.reply_text(f"⚠️ Couldn't fetch price: {e}")


async def top(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        data = await fetch_json(
            f"{COINGECKO}/coins/markets",
            {"vs_currency": "usd", "order": "market_cap_desc",
             "per_page": 10, "page": 1, "price_change_percentage": "24h"},
        )
        lines = ["<b>🏆 Top 10 by Market Cap</b>"]
        for i, c in enumerate(data, 1):
            lines.append(
                f"{i}. <b>{c['symbol'].upper()}</b> "
                f"{fmt_price(c['current_price'])} "
                f"{fmt_change(c.get('price_change_percentage_24h'))}"
            )
        lines.append(DISCLAIMER)
        await update.message.reply_text(
            "\n".join(lines), parse_mode=constants.ParseMode.HTML
        )
    except Exception as e:
        log.exception("top failed")
        await update.message.reply_text(f"⚠️ Couldn't fetch top coins: {e}")


async def trending(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        data = await fetch_json(f"{COINGECKO}/search/trending")
        coins = data.get("coins", [])
        lines = ["<b>🔥 Trending on CoinGecko</b>"]
        for i, item in enumerate(coins[:10], 1):
            c = item.get("item", {})
            lines.append(
                f"{i}. <b>{html.escape(c.get('name', '?'))}</b> "
                f"({c.get('symbol', '?').upper()}) "
                f"— rank #{c.get('market_cap_rank', 'n/a')}"
            )
        lines.append(DISCLAIMER)
        await update.message.reply_text(
            "\n".join(lines), parse_mode=constants.ParseMode.HTML
        )
    except Exception as e:
        log.exception("trending failed")
        await update.message.reply_text(f"⚠️ Couldn't fetch trending: {e}")


async def _movers(update: Update, descending: bool, title: str) -> None:
    try:
        data = await fetch_json(
            f"{COINGECKO}/coins/markets",
            {"vs_currency": "usd", "order": "market_cap_desc",
             "per_page": 250, "page": 1, "price_change_percentage": "24h"},
        )
        data = [c for c in data if c.get("price_change_percentage_24h") is not None]
        data.sort(key=lambda c: c["price_change_percentage_24h"], reverse=descending)
        top10 = data[:10]
        lines = [f"<b>{title}</b>"]
        for i, c in enumerate(top10, 1):
            lines.append(
                f"{i}. <b>{c['symbol'].upper()}</b> "
                f"{fmt_price(c['current_price'])} "
                f"{fmt_change(c['price_change_percentage_24h'])}"
            )
        lines.append(DISCLAIMER)
        await update.message.reply_text(
            "\n".join(lines), parse_mode=constants.ParseMode.HTML
        )
    except Exception as e:
        log.exception("movers failed")
        await update.message.reply_text(f"⚠️ Couldn't fetch movers: {e}")


async def gainers(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    await _movers(update, descending=True, title="📈 Top 24h Gainers (top-250 coins)")


async def losers(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    await _movers(update, descending=False, title="📉 Top 24h Losers (top-250 coins)")


async def fear(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        data = await fetch_json(FNG_URL, {"limit": 1})
        item = data["data"][0]
        value = item["value"]
        label = item["value_classification"]
        ts = datetime.fromtimestamp(int(item["timestamp"]), tz=timezone.utc)
        msg = (
            "<b>😨 Crypto Fear &amp; Greed Index</b>\n"
            f"<b>{value} / 100 — {html.escape(label)}</b>\n"
            f"Updated: {ts.strftime('%Y-%m-%d %H:%M UTC')}"
            f"{DISCLAIMER}"
        )
        await update.message.reply_text(msg, parse_mode=constants.ParseMode.HTML)
    except Exception as e:
        log.exception("fear failed")
        await update.message.reply_text(f"⚠️ Couldn't fetch index: {e}")


def _parse_rss(xml_text: str, source: str, limit: int = 3) -> list[dict]:
    """Parse an RSS feed and return up to `limit` items as dicts."""
    items = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return items
    # RSS 2.0 channels are at .//channel/item
    for it in root.iterfind(".//channel/item"):
        title_el = it.find("title")
        link_el = it.find("link")
        if title_el is None or link_el is None:
            continue
        items.append({
            "source": source,
            "title": (title_el.text or "").strip(),
            "link": (link_el.text or "").strip(),
        })
        if len(items) >= limit:
            break
    return items


async def news(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        results = await asyncio.gather(
            *(fetch_text(url) for _, url in NEWS_FEEDS),
            return_exceptions=True,
        )
        lines = ["<b>📰 Latest Crypto News</b>"]
        for (source, _url), result in zip(NEWS_FEEDS, results):
            if isinstance(result, Exception):
                log.warning("Feed failed: %s — %s", source, result)
                continue
            items = _parse_rss(result, source, limit=3)
            if not items:
                continue
            lines.append(f"\n<b>{html.escape(source)}</b>")
            for it in items:
                title = html.escape(it["title"])
                link = it["link"]
                lines.append(f"• <a href=\"{link}\">{title}</a>")
        if len(lines) == 1:
            lines.append("\nNo headlines available right now. Try again shortly.")
        lines.append(DISCLAIMER)
        await update.message.reply_text(
            "\n".join(lines),
            parse_mode=constants.ParseMode.HTML,
            disable_web_page_preview=True,
        )
    except Exception as e:
        log.exception("news failed")
        await update.message.reply_text(f"⚠️ Couldn't fetch news: {e}")


# ---------- Main ----------

def main() -> None:
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("price", price))
    app.add_handler(CommandHandler("top", top))
    app.add_handler(CommandHandler("trending", trending))
    app.add_handler(CommandHandler("gainers", gainers))
    app.add_handler(CommandHandler("losers", losers))
    app.add_handler(CommandHandler("news", news))
    app.add_handler(CommandHandler("fear", fear))

    log.info("Bot starting…")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
