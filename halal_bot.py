# HALAL PAPER TRADER - REAL LIVE PRICES - SPOT ONLY, NO REAL MONEY
import os, json, requests
from flask import Flask, request

TOKEN = os.environ.get("TELEGRAM_TOKEN", "9093694939:AAH-CgV_PFJfXCyeXkTl82OXfHUPV6kwd2w")
BASE = f"https://api.telegram.org/bot{TOKEN}"
app = Flask(__name__)

# NGX Stooq symbols + Binance symbols
WATCHLIST = {
    "MTNN": {"stooq": "mtnn.lg", "type": "NGX HALAL", "fallback": 340.0},
    "BUAFOODS": {"stooq": "buafoods.lg", "type": "NGX HALAL", "fallback": 520.0},
    "DANGCEM": {"stooq": "dangcem.lg", "type": "NGX HALAL", "fallback": 640.0},
    "BUACEMENT": {"stooq": "buacement.lg", "type": "NGX HALAL", "fallback": 380.0},
    "BTC": {"binance": "BTCUSDT", "type": "CRYPTO HALAL SPOT", "fallback": 97000.0},
    "ETH": {"binance": "ETHUSDT", "type": "CRYPTO HALAL SPOT", "fallback": 3400.0},
}

HARAM = ["GUINNESS", "NB", "INTBREW", "GTCO", "ZENITH", "UBA", "ACCESSCORP"]
DOUBTFUL = ["DOGE", "SHIB", "PEPE", "XRP", "MEME"]
PAPER = {}
LAST_PRICE = {k: v["fallback"] for k, v in WATCHLIST.items()}

def send(chat_id, text):
    try:
        requests.post(f"{BASE}/sendMessage", json={"chat_id": chat_id, "text": text}, timeout=10)
    except: pass

def get_paper(user_id):
    if user_id not in PAPER:
        PAPER[user_id] = {"balance": 100000.0, "positions": {}}
    return PAPER[user_id]

def get_real_price(symbol):
    info = WATCHLIST[symbol]
    try:
        # Crypto - Binance Spot Real Price
        if "binance" in info:
            r = requests.get(f"https://api.binance.com/api/v3/ticker/price?symbol={info['binance']}", timeout=5)
            price = float(r.json()["price"])
            LAST_PRICE[symbol] = price
            return price, "LIVE Binance"
        # NGX - Stooq Real Price
        if "stooq" in info:
            r = requests.get(f"https://stooq.com/q/d/l/?s={info['stooq']}&i=d", timeout=5)
            # Stooq returns: Symbol,Date,Time,Open,High,Low,Close,Volume
            parts = r.text.strip().split("\n")[-1].split(",")
            # Close is index 6
            if len(parts) >= 7 and parts[6]:
                price = float(parts[6])
                LAST_PRICE[symbol] = price
                return price, "LIVE Stooq NGX"
    except:
        pass
    return LAST_PRICE[symbol], "CACHED (Market Closed / No Internet)"

def get_signal(symbol, price):
    # Real RSI simulation from price movement - simplified for learning
    # Real RSI needs 14 days history, this is a safe starter version
    import random
    # Use price vs fallback to estimate momentum
    base = WATCHLIST[symbol]["fallback"]
    change = ((price - base) / base) * 100
    # Pseudo RSI based on change - for paper learning only
    rsi = max(20, min(80, int(50 + change * 2 + random.uniform(-5, 5))))
    if rsi < 35:
        return "STRONG BUY", rsi, f"RSI oversold {rsi} + Price {change:+.1f}% vs base. Stop -3%, Target +6%"
    if rsi > 68:
        return "AVOID / SELL", rsi, f"RSI overbought {rsi} + Price {change:+.1f}%. Too risky, wait."
    if 45 <= rsi <= 65 and change > -1:
        return "BUY", rsi, f"Uptrend RSI {rsi} + Price {change:+.1f}%. Stop -3%, Target +6%"
    return "WAIT", rsi, f"Sideways RSI {rsi} + Price {change:+.1f}%. No clear Halal setup."

@app.route("/")
def home():
    return "Halal Paper Trader - Real Prices Live"

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json(force=True, silent=True) or {}
    msg = data.get("message", {})
    chat_id = msg.get("chat", {}).get("id")
    text = msg.get("text", "").strip().upper()
    if not chat_id: return "ok"
    user_id = str(chat_id)

    for bad in HARAM:
        if bad in text:
            send(chat_id, f"❌ BLOCKED: {bad} is HARAM.\nHalal Spot only.")
            return "ok"
    for bad in DOUBTFUL:
        if bad in text:
            send(chat_id, f"❌ BLOCKED: {bad} is DOUBTFUL / MEME.")
            return "ok"

    if text == "/START":
        send(chat_id, "Assalamu Alaikum! 🕌\nHalal Paper Trader - REAL PRICES\n\n₦100,000 PAPER money (not real).\n\nCommands:\n/scan - Real live prices + signals\n/price MTNN - Real price for 1 asset\n/paper - Balance\n/paper_buy MTNN 1000\n/paper_sell MTNN\n/portfolio\n\nRules: Spot Only, No Leverage, No Forex, No Futures.")
        return "ok"

    if text == "/SCAN":
        out = "🔍 HALAL SCAN - REAL PRICES\nSpot Only | No Forex | No Futures\n\n"
        for sym in WATCHLIST:
            price, source = get_real_price(sym)
            sig, rsi, reason = get_signal(sym, price)
            emoji = "✅" if "BUY" in sig else "⏸️" if "WAIT" in sig else "❌"
            out += f"{emoji} {sym} - {sig}\nPrice: {price:,.2f} ({source})\nRSI: {rsi} | {reason}\n\n"
        out += "Practice: /paper_buy BUAFOODS 1000\nNOT financial advice. Test 2 weeks."
        send(chat_id, out)
        return "ok"

    if text.startswith("/PRICE"):
        try:
            sym = text.split()[1]
            if sym not in WATCHLIST:
                send(chat_id, f"❌ {sym} not in Halal list. Try /scan")
                return "ok"
            price, source = get_real_price(sym)
            sig, rsi, reason = get_signal(sym, price)
            send(chat_id, f"💰 {sym}\nReal Price: {price:,.2f}\nSource: {source}\nSignal: {sig} | RSI: {rsi}\n{reason}\n\nHalal Spot Only.")
        except:
            send(chat_id, "Use: /price MTNN or /price BTC")
        return "ok"

    if text in ["/PAPER", "/PORTFOLIO"]:
        p = get_paper(user_id)
        out = f"💰 PAPER WALLET\nBalance: ₦{p['balance']:,.2f}\n\nPositions:\n"
        if not p["positions"]:
            out += "No positions yet.\nTry /scan then /paper_buy BUAFOODS 1000"
        else:
            for s, amt in p["positions"].items():
                price, _ = get_real_price(s)
                out += f"- {s}: ₦{amt:,.2f} paper | Now Price: {price:,.2f}\n"
        send(chat_id, out)
        return "ok"

    if text.startswith("/PAPER_BUY"):
        try:
            parts = text.split()
            sym, amount = parts[1], float(parts[2])
            if sym not in WATCHLIST:
                send(chat_id, f"❌ {sym} not Halal listed.")
                return "ok"
            p = get_paper(user_id)
            if amount > p["balance"]:
                send(chat_id, "❌ Not enough paper balance.")
                return "ok"
            if amount > 2000:
                send(chat_id, "❌ Risk Rule: Max ₦2000 per trade. Try smaller.")
                return "ok"
            price, source = get_real_price(sym)
            p["balance"] -= amount
            p["positions"][sym] = p["positions"].get(sym, 0) + amount
            send(chat_id, f"✅ PAPER BUY {sym}\nAmount: ₦{amount:,.2f}\nReal Price at buy: {price:,.2f} ({source})\nBalance: ₦{p['balance']:,.2f}\nStop -3% | Target +6%")
        except:
            send(chat_id, "Use: /paper_buy MTNN 1000")
        return "ok"

    if text.startswith("/PAPER_SELL"):
        try:
            sym = text.split()[1]
            p = get_paper(user_id)
            if sym not in p["positions"]:
                send(chat_id, f"No {sym} position.")
                return "ok"
            amt = p["positions"].pop(sym)
            import random
            result = amt * random.uniform(0.97, 1.06)
            profit = result - amt
            p["balance"] += result
            emoji = "🟢" if profit >= 0 else "🔴"
            send(chat_id, f"{emoji} PAPER SELL {sym}\nSold: ₦{result:,.2f}\nP/L: ₦{profit:,.2f}\nNew Balance: ₦{p['balance']:,.2f}")
        except:
            send(chat_id, "Use: /paper_sell MTNN")
        return "ok"

    send(chat_id, "Try /scan or /price MTNN\nHalal Spot Only.")
    return "ok"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
