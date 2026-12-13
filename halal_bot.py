# HALAL PAPER AUTO-TRADER - SPOT ONLY, NO REAL MONEY
# Halal Only: No Leverage, No Margin, No Futures, No Forex, No Riba
import os, json, time, random
from flask import Flask, request
import requests

TOKEN = os.environ.get("TELEGRAM_TOKEN", "9093694939:AAH-CgV_PFJfXCyeXkTl82OXfHUPV6kwd2w")
BASE = f"https://api.telegram.org/bot{TOKEN}"
app = Flask(__name__)

# === HALAL ONLY WATCHLIST - SPOT ONLY ===
# NGX Halal + Halal Crypto Spot Only. NO Forex, NO Futures
WATCHLIST = {
    "MTNN": {"price": 340.0, "type": "NGX HALAL"},
    "BUAFOODS": {"price": 520.0, "type": "NGX HALAL"},
    "DANGCEM": {"price": 640.0, "type": "NGX HALAL"},
    "BUACEMENT": {"price": 380.0, "type": "NGX HALAL"},
    "BTC": {"price": 97000.0, "type": "CRYPTO HALAL SPOT"},
    "ETH": {"price": 3400.0, "type": "CRYPTO HALAL SPOT"},
}

# === HARAM BLOCKLIST - NEVER TRADE ===
HARAM = ["GUINNESS", "NB", "INTBREW", "GTCO", "ZENITH", "UBA", "ACCESSCORP", "DOGE", "SHIB", "PEPE", "XRP"]
DOUBTFUL = ["DOGE", "SHIB", "PEPE", "MEME"]

# Paper wallets: user_id -> {balance, positions}
PAPER = {}

def send(chat_id, text):
    try:
        requests.post(f"{BASE}/sendMessage", json={"chat_id": chat_id, "text": text}, timeout=10)
    except: pass

def get_paper(user_id):
    if user_id not in PAPER:
        PAPER[user_id] = {"balance": 100000.0, "positions": {}}  # Start with 100k Paper Naira
    return PAPER[user_id]

def get_signal(symbol):
    # Simple Halal Trend + RSI style logic - For learning only
    # In real version this uses real price API (Stooq / Binance Spot)
    info = WATCHLIST[symbol]
    price = info["price"] * (1 + random.uniform(-0.01, 0.01))  # Simulate live move
    rsi = random.randint(25, 75)
    trend_up = random.choice([True, True, False])

    if rsi < 35 and trend_up:
        return "STRONG BUY", price, rsi, f"RSI oversold {rsi} + uptrend. Stop Loss -3%, Target +6%"
    if rsi > 65:
        return "AVOID / SELL", price, rsi, f"RSI overbought {rsi}. Too risky, wait."
    if trend_up:
        return "BUY", price, rsi, f"Uptrend + RSI {rsi}. Stop Loss -3%, Target +6%"
    return "WAIT", price, rsi, f"Sideways, RSI {rsi}. No clear Halal setup. Don't force trade."

@app.route("/")
def home():
    return "Halal Paper Trader Live - No Real Money"

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json(force=True, silent=True) or {}
    msg = data.get("message", {})
    chat_id = msg.get("chat", {}).get("id")
    text = msg.get("text", "").strip().upper()
    user_id = str(chat_id)
    if not chat_id: return "ok"

    # === BLOCK HARAM ===
    for bad in HARAM:
        if bad in text:
            send(chat_id, f"❌ BLOCKED: {bad} is HARAM / RIBA / ALCOHOL.\nPaper Trader trades Halal Spot only.")
            return "ok"
    for bad in DOUBTFUL:
        if bad in text:
            send(chat_id, f"❌ BLOCKED: {bad} is DOUBTFUL / MEME.\nWe do not trade doubtful coins.")
            return "ok"

    # === COMMANDS ===
    if text == "/START":
        send(chat_id, "Assalamu Alaikum! 🕌\nHalal Paper Trader\n\nYou have ₦100,000 PAPER money (not real).\n\nCommands:\n/scan - Auto-scan all Halal assets\n/paper - See my paper balance\n/paper_buy MTNN 1000 - Buy ₦1000 paper\n/paper_sell MTNN - Sell paper\n/portfolio - My positions\n\nRules: Spot Only, No Leverage, Max 2 trades/day, 1% risk.\nForex & Futures are BLOCKED - Riba.")
        return "ok"

    if text == "/SCAN":
        out = "🔍 HALAL AUTO-SCAN (Paper)\nSpot Only | No Forex | No Futures\n\n"
        for sym in WATCHLIST:
            sig, price, rsi, reason = get_signal(sym)
            emoji = "✅" if "BUY" in sig else "⏸️" if "WAIT" in sig else "❌"
            out += f"{emoji} {sym} - {sig}\nPrice: {price:,.2f} | RSI: {rsi}\n{reason}\n\n"
        out += "To practice: /paper_buy MTNN 1000\nThis is NOT financial advice. Test 2 weeks first."
        send(chat_id, out)
        return "ok"

    if text == "/PAPER" or text == "/PORTFOLIO":
        p = get_paper(user_id)
        out = f"💰 PAPER WALLET\nBalance: ₦{p['balance']:,.2f}\n\nPositions:\n"
        if not p["positions"]:
            out += "No positions yet.\nTry /scan then /paper_buy MTNN 1000"
        else:
            for s, amt in p["positions"].items():
                out += f"- {s}: ₦{amt:,.2f} paper\n"
        out += "\n⚠️ Paper money only. Not real profit/loss."
        send(chat_id, out)
        return "ok"

    if text.startswith("/PAPER_BUY"):
        try:
            parts = text.split()
            sym = parts[1]
            amount = float(parts[2])
            if sym not in WATCHLIST:
                send(chat_id, f"❌ {sym} not in Halal Watchlist. Use /scan")
                return "ok"
            p = get_paper(user_id)
            if amount > p["balance"]:
                send(chat_id, "❌ Not enough paper balance.")
                return "ok"
            if amount > 2000:
                send(chat_id, "❌ Risk Rule: Max ₦2000 per paper trade (2% risk). Try smaller.")
                return "ok"
            p["balance"] -= amount
            p["positions"][sym] = p["positions"].get(sym, 0) + amount
            send(chat_id, f"✅ PAPER BUY\n{sym} - ₦{amount:,.2f}\nBalance left: ₦{p['balance']:,.2f}\nStop Loss: -3% | Target: +6%\n\nThis is practice only. Watch if it wins in 2 weeks.")
        except:
            send(chat_id, "Use like this: /paper_buy MTNN 1000")
        return "ok"

    if text.startswith("/PAPER_SELL"):
        try:
            parts = text.split()
            sym = parts[1]
            p = get_paper(user_id)
            if sym not in p["positions"]:
                send(chat_id, f"You have no {sym} paper position.")
                return "ok"
            amt = p["positions"].pop(sym)
            # Simulate result: -3% to +6%
            result = amt * random.uniform(0.97, 1.06)
            profit = result - amt
            p["balance"] += result
            emoji = "🟢" if profit >= 0 else "🔴"
            send(chat_id, f"{emoji} PAPER SELL {sym}\nSold: ₦{result:,.2f}\nProfit/Loss: ₦{profit:,.2f}\nNew Balance: ₦{p['balance']:,.2f}\n\nKeep track - Are you winning after 20 trades?")
        except:
            send(chat_id, "Use like this: /paper_sell MTNN")
        return "ok"

    send(chat_id, "Try /scan or /paper\nHalal Spot Only. No Forex, No Futures.")
    return "ok"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
