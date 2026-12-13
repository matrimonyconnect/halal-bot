import os
import requests
import threading
import time
import re
import json
import urllib.parse
from flask import Flask
from datetime import datetime
import pytz

daily_users = set()
ALERTS = {}
TRACKS = {}
PRICE_CACHE = {}
IS_FALLBACK = set()
PORTFOLIO = {}
PAPER = {}

# ===== CLEAN HALAL VERSION - HARAM + DOUBTFUL REMOVED =====
# Rule: If not 100% clear Halal, BLOCK it. Leave doubtful for what is clear.

HARAM_SET = {
    # Riba Banks - NGX
    "GTCO", "ZENITHBANK", "UBA", "ACCESSCORP", "FIDELITYBK", "FCMB",
    "STERLINGNG", "WEMABANK",
    # Riba / Lending / Staking Crypto
    "AAVE", "COMP", "MKR", "LDO", "CAKE",
    # Gambling
    "RLB", "FUN", "WIN",
    # Alcohol - HARAM - Was doubtful before, now HARAM
    "GUINNESS", "NB", "CHAMPION",
    "DEO", "DGE", "BUD", "HEIA", "HEINEKEN", "ANHEUSER", "DIAGEO",
    # Tobacco
    "BTI", "PM", "MO", "BAT",
    # DOUBTFUL - REMOVED - Meme, Privacy, Collapsed, Stablecoin with interest, Mixed
    "USDT", "USDC", "BNB", "DOGE", "SHIB", "PEPE", "WIF", "BONK", "FLOKI",
    "XMR", "ZEC", "LUNC", "LUNA",
    "OIL", "TSLA", "AMZN", "GOOGL", "META", "NFLX",
    "DANGCEM", "BUACEMENT", "AIICO", "CUSTODIAN",
    # Leverage tokens
    "BTCUP", "BTCDOWN", "ETHUP", "ETHDOWN",
}

HARAM_REASON = {
    "GTCO": "GTBank - Banking with interest (Riba) - HARAM",
    "ZENITHBANK": "Zenith Bank - Banking with interest (Riba) - HARAM",
    "UBA": "UBA Bank - Banking with interest (Riba) - HARAM",
    "ACCESSCORP": "Access Bank - Banking with interest (Riba) - HARAM",
    "FIDELITYBK": "Fidelity Bank - Banking with interest (Riba) - HARAM",
    "FCMB": "FCMB - Banking with interest (Riba) - HARAM",
    "STERLINGNG": "Sterling Bank - Banking with interest (Riba) - HARAM",
    "WEMABANK": "Wema Bank - Banking with interest (Riba) - HARAM",
    "AAVE": "Aave - Lending with interest (Riba) - HARAM",
    "COMP": "Compound - Lending with interest (Riba) - HARAM",
    "MKR": "Maker - Lending / interest (Riba) - HARAM",
    "LDO": "Lido - Staking interest (Riba) - HARAM",
    "CAKE": "PancakeSwap - Yield / interest (Riba) - HARAM",
    "RLB": "Rollbit - Gambling / Casino - HARAM",
    "FUN": "FunToken - Gambling - HARAM",
    "WIN": "Wink - Gambling - HARAM",
    "GUINNESS": "Guinness - Alcohol production - HARAM. Not doubtful, Haram. Avoid.",
    "NB": "Nigerian Breweries - Alcohol production - HARAM. Avoid.",
    "CHAMPION": "Champion Breweries - Alcohol production - HARAM. Avoid.",
    "DEO": "Diageo / Guinness - Alcohol - HARAM",
    "DGE": "Diageo - Alcohol - HARAM",
    "BUD": "Anheuser-Busch - Alcohol - HARAM",
    "HEIA": "Heineken - Alcohol - HARAM",
    "HEINEKEN": "Heineken - Alcohol - HARAM",
    "ANHEUSER": "Anheuser-Busch - Alcohol - HARAM",
    "DIAGEO": "Diageo - Alcohol - HARAM",
    "BTI": "British American Tobacco - Tobacco - HARAM",
    "PM": "Philip Morris - Tobacco - HARAM",
    "MO": "Altria - Tobacco - HARAM",
    "BAT": "British American Tobacco - Tobacco - HARAM",
    "USDT": "Tether - DOUBTFUL - Interest involved, reserves unclear. Removed. Use only for instant swap, not for holding/trading.",
    "USDC": "USD Coin - DOUBTFUL - Interest involved. Removed.",
    "BNB": "Binance Coin - DOUBTFUL - Has staking/interest, exchange token. Removed.",
    "DOGE": "Dogecoin - DOUBTFUL - Meme, no real use, pure speculation. Removed.",
    "SHIB": "Shiba Inu - DOUBTFUL - Meme, pure speculation. Removed.",
    "PEPE": "Pepe - DOUBTFUL - Meme, pure speculation. Removed.",
    "WIF": "Dogwifhat - DOUBTFUL - Meme. Removed.",
    "BONK": "Bonk - DOUBTFUL - Meme. Removed.",
    "FLOKI": "Floki - DOUBTFUL - Meme. Removed.",
    "XMR": "Monero - DOUBTFUL - Privacy coin, used to hide transactions, scholars differ. Removed.",
    "ZEC": "Zcash - DOUBTFUL - Privacy coin, hiding transactions. Removed.",
    "LUNC": "Terra Classic - DOUBTFUL - Collapsed project, pure speculation. Removed.",
    "LUNA": "Terra - DOUBTFUL - Collapsed once, high risk. Removed.",
    "OIL": "Oil - DOUBTFUL - Scholars differ on futures, only Spot allowed but removed to be safe.",
    "TSLA": "Tesla - DOUBTFUL - Cars + Bitcoin + interest debt, scholars differ. Removed.",
    "AMZN": "Amazon - DOUBTFUL - Has interest income, mixed business. Removed.",
    "GOOGL": "Google - DOUBTFUL - Has interest income, mixed. Removed.",
    "META": "Meta/Facebook - DOUBTFUL - Ads + interest, mixed. Removed.",
    "NFLX": "Netflix - DOUBTFUL - Entertainment, mixed content. Removed.",
    "DANGCEM": "Dangote Cement - DOUBTFUL - Interest-bearing debt >30% in some years. Removed to be safe.",
    "BUACEMENT": "BUA Cement - DOUBTFUL - Interest debt. Removed to be safe.",
    "AIICO": "AIICO - DOUBTFUL - Insurance, scholars differ on Riba/Gharar. Removed.",
    "CUSTODIAN": "Custodian - DOUBTFUL - Insurance, scholars differ. Removed.",
    "BTCUP": "Leveraged Token - Riba / Gambling - HARAM",
    "BTCDOWN": "Leveraged Token - Riba / Gambling - HARAM",
    "ETHUP": "Leveraged Token - Riba / Gambling - HARAM",
    "ETHDOWN": "Leveraged Token - Riba / Gambling - HARAM",
}

FALLBACK_NGX = {
    "MTNN": (796.00, 796.00),
    "JAIZBANK": (6.50, 6.50),
    "BUAFOODS": (760.60, 760.60),
    "SEPLAT": (16241.90, 16241.90),
    "PRESCO": (1656.80, 1656.80),
    "NESTLE": (1690.00, 1690.00),
    "DANGSUGAR": (63.00, 63.00),
    "NASCON": (68.00, 68.00),
    "TRANSCORP": (62.00, 62.00),
    "OKOMUOIL": (920.00, 920.00),
}

# ✅ CLEAR HALAL ONLY - No doubtful
HALAL_COINS = {
    "BTC": "✅ HALAL - Bitcoin - Digital gold",
    "ETH": "✅ HALAL - Ethereum - Smart contracts - Spot only, do NOT stake",
    "SOL": "✅ HALAL - Solana - Fast blockchain",
    "XRP": "✅ HALAL - Ripple - Bank payments",
    "ADA": "✅ HALAL - Cardano",
    "LINK": "✅ HALAL - Chainlink",
    "AVAX": "✅ HALAL - Avalanche",
    "DOT": "✅ HALAL - Polkadot",
    "LTC": "✅ HALAL - Litecoin",
    "MATIC": "✅ HALAL - Polygon",
    "TRX": "✅ HALAL - Tron",
    "XLM": "✅ HALAL - Stellar",
    "ATOM": "✅ HALAL - Cosmos",
    "NEAR": "✅ HALAL - Near",
    "ALGO": "✅ HALAL - Algorand",
    "ARB": "✅ HALAL - Arbitrum",
    "OP": "✅ HALAL - Optimism",
    "SUI": "✅ HALAL - Sui",
    "APT": "✅ HALAL - Aptos",
    "KAS": "✅ HALAL - Kaspa - Fast payments, like Bitcoin",
    "HBAR": "✅ HALAL - Hedera - Used by companies for payments",
    "VET": "✅ HALAL - VeChain - Supply chain tracking",
    "FET": "✅ HALAL - Fetch.ai - AI + blockchain",
    "RENDER": "✅ HALAL - Render - Rent computer power for graphics",
    "INJ": "✅ HALAL - Injective - Trading blockchain",
    "SEI": "✅ HALAL - Sei - Trading blockchain",
    "TIA": "✅ HALAL - Celestia - Helps blockchains scale",
    "JUP": "✅ HALAL - Jupiter - Solana exchange token, Spot only",
    "PYTH": "✅ HALAL - Pyth - Price data for blockchains",
    "GOLD": "✅ HALAL - Gold - Physical gold, best store of value",
    "XAU": "✅ HALAL - Gold",
    "SILVER": "✅ HALAL - Silver - Physical silver",
    "XAG": "✅ HALAL - Silver",
    "AAPL": "✅ HALAL - Apple - Phones, computers - Check debt ratio yearly",
    "MSFT": "✅ HALAL - Microsoft - Software, Windows, Office",
    "NVDA": "✅ HALAL - Nvidia - Computer chips for AI",
    "BUAFOODS": "✅ HALAL - BUA Foods - Food production",
    "MTNN": "✅ HALAL - MTN Nigeria - Telecom",
    "SEPLAT": "✅ HALAL - Seplat - Oil & Gas production, Spot only",
    "NESTLE": "✅ HALAL - Nestle Nigeria - Food",
    "DANGSUGAR": "✅ HALAL - Dangote Sugar - Food",
    "NASCON": "✅ HALAL - Nascon - Salt / Food",
    "JAIZBANK": "✅ HALAL - Jaiz Bank - Islamic Bank, No Riba",
    "PRESCO": "✅ HALAL - Presco - Palm Oil",
    "OKOMUOIL": "✅ HALAL - Okomu Oil - Palm Oil",
    "TRANSCORP": "✅ HALAL - Transcorp - Power / Hotels",
    "UNILEVER": "✅ HALAL - Unilever - Food / Home products",
    "FLOURMILL": "✅ HALAL - Flour Mills - Food",
    "TOTAL": "✅ HALAL - TotalEnergies - Energy, Spot only",
    "CONOIL": "✅ HALAL - Conoil - Oil & Gas",
    "ETERNA": "✅ HALAL - Eterna - Oil & Gas",
    "TRANSCORPOWER": "✅ HALAL - Transcorp Power - Power",
    "VITAFOAM": "✅ HALAL - Vitafoam - Mattress / Foam",
    "CADBURY": "✅ HALAL - Cadbury - Food",
    "JAPAULGOLD": "✅ HALAL - Japaul Gold - Mining",
    "ARADEL": "✅ HALAL - Aradel - Oil & Gas",
}

HALAL_CHECK_INFO = {
    "MTNN": "Business: Telecom - Halal. Debt: Low, mostly operational. Interest income: Very low. Verdict: HALAL - Keep, re-check yearly.",
    "JAIZBANK": "Business: Islamic Bank - No Riba by design. Uses Murabaha / Ijara. Verdict: HALAL - Only Islamic bank in NGX.",
    "BUAFOODS": "Business: Food - Flour, sugar, pasta. Halal. Debt: Moderate, check annual report. Verdict: HALAL.",
    "SEPLAT": "Business: Oil & Gas production - Halal (Spot). Avoid futures. Debt: Moderate. Verdict: HALAL - Spot only.",
    "PRESCO": "Business: Palm oil plantation - Halal. Debt: Low. Verdict: HALAL.",
    "OKOMUOIL": "Business: Palm oil - Halal. Debt: Low. Verdict: HALAL.",
    "NESTLE": "Business: Food - Halal. Debt: Low-Moderate. Verdict: HALAL.",
    "DANGSUGAR": "Business: Sugar - Halal. Verdict: HALAL.",
    "NASCON": "Business: Salt / Food - Halal. Verdict: HALAL.",
    "TRANSCORP": "Business: Power + Hotels - Power is Halal, Hotels may have alcohol. Verdict: HALAL - But check hotel alcohol %.",
    "TRANSCORPOWER": "Business: Power generation - Halal. Verdict: HALAL.",
    "TOTAL": "Business: Energy - Halal Spot. Verdict: HALAL - Spot only, no futures.",
    "CONOIL": "Business: Oil & Gas - Halal Spot. Verdict: HALAL.",
    "ETERNA": "Business: Oil & Gas - Halal Spot. Verdict: HALAL.",
    "BTC": "Business: Digital gold, no company, no interest. Verdict: HALAL - Most scholars allow.",
    "ETH": "Business: Smart contract platform, no interest in base coin. Staking = DOUBTFUL, Spot = HALAL. Verdict: HALAL Spot only, do NOT stake.",
    "GOLD": "Business: Physical gold. Verdict: HALAL - Best store of value, must be Spot, take possession.",
    "AAPL": "Business: Phones/Computers - Halal. Has some interest income <5%. Debt low. Verdict: HALAL - Re-check yearly.",
    "MSFT": "Business: Software - Halal. Interest income small. Verdict: HALAL.",
    "NVDA": "Business: Chips - Halal. Verdict: HALAL.",
    "GUINNESS": "Business: Alcohol - HARAM product. Verdict: HARAM - Avoid completely.",
    "NB": "Business: Alcohol - HARAM product. Verdict: HARAM - Avoid completely.",
    "AIICO": "Business: Insurance - Conventional insurance has Riba/Gharar. Verdict: DOUBTFUL - Removed.",
}

# ✅ CLEAR HALAL NGX ONLY - 21 stocks (was 27, removed 6 haram/doubtful)
NGX_STOCKS = {
    "BUAFOODS": "BUA Foods",
    "MTNN": "MTN Nigeria",
    "SEPLAT": "Seplat Energy",
    "NESTLE": "Nestle Nigeria", "UNILEVER": "Unilever Nigeria", "DANGSUGAR": "Dangote Sugar",
    "NASCON": "Nascon Allied", "FLOURMILL": "Flour Mills",
    "TOTAL": "TotalEnergies Nigeria", "CONOIL": "Conoil",
    "ETERNA": "Eterna Oil", "JAIZBANK": "Jaiz Bank - Islamic Bank",
    "TRANSCORP": "Transcorp", "TRANSCORPOWER": "Transcorp Power",
    "PRESCO": "Presco Palm Oil", "OKOMUOIL": "Okomu Oil",
    "VITAFOAM": "Vitafoam", "CADBURY": "Cadbury Nigeria",
    "JAPAULGOLD": "Japaul Gold", "ARADEL": "Aradel Holdings",
}

YAHOO_MAP = {
    "GOLD": "GC=F", "XAU": "GC=F", "SILVER": "SI=F", "XAG": "SI=F",
    "AAPL": "AAPL", "MSFT": "MSFT", "NVDA": "NVDA",
    "EURUSD": "EURUSD=X", "GBPUSD": "GBPUSD=X", "USDJPY": "USDJPY=X", "AUDUSD": "AUDUSD=X",
    "USDCAD": "USDCAD=X", "NZDUSD": "NZDUSD=X", "USDCHF": "USDCHF=X", "EURGBP": "EURGBP=X",
    "EURJPY": "EURJPY=X", "GBPJPY": "GBPJPY=X", "AUDJPY": "AUDJPY=X", "CADJPY": "CADJPY=X",
    "CHFJPY": "CHFJPY=X", "EURAUD": "EURAUD=X", "GBPAUD": "GBPAUD=X", "EURCAD": "EURCAD=X",
    "GBPCHF": "GBPCHF=X", "USDNGN": "USDNGN=X", "EURNGN": "EURNGN=X", "GBPNGN": "GBPNGN=X",
}
NGX_YAHOO = {
    "BUAFOODS": "BUAFOODS.LG",
    "MTNN": "MTNN.LG",
    "SEPLAT": "SEPLAT.LG",
    "NESTLE": "NESTLE.LG", "UNILEVER": "UNILEVER.LG", "DANGSUGAR": "DANGSUGAR.LG",
    "NASCON": "NASCON.LG", "FLOURMILL": "FLOURMILL.LG",
    "TOTAL": "TOTAL.LG", "CONOIL": "CONOIL.LG", "ETERNA": "ETERNA.LG",
    "JAIZBANK": "JAIZBANK.LG", "TRANSCORP": "TRANSCORP.LG",
    "TRANSCORPOWER": "TRANSCORPOWER.LG",
    "PRESCO": "PRESCO.LG", "OKOMUOIL": "OKOMUOIL.LG", "VITAFOAM": "VITAFOAM.LG",
    "CADBURY": "CADBURY.LG", "JAPAULGOLD": "JAPAULGOLD.LG",
    "ARADEL": "ARADEL.LG",
}
YAHOO_MAP.update(NGX_YAHOO)

NGX_EARNINGS = {
    "BUAFOODS": "Late Feb + Late July",
    "MTNN": "Late Feb + Late July - Q1 in May, Q3 in Oct",
    "SEPLAT": "Late Feb + Late July - Q1 May, Q3 Oct",
    "NESTLE": "Late Feb + Late July",
    "DANGSUGAR": "Late Feb + Late July",
    "NASCON": "Late Feb + Late July",
    "JAIZBANK": "Late Feb + Late July - Islamic Bank results",
    "PRESCO": "Late Feb + Late July",
    "OKOMUOIL": "Late Feb + Late July",
    "TRANSCORP": "Late Feb + Late July",
    "TOTAL": "Late Feb + Late July",
}

DIVIDENDS = {
    "MTNN": (15.50, 2.1, "May + Aug - Interim + Final", "Telecom - Pays 2x per year"),
    "PRESCO": (70.00, 4.2, "June - Final", "Palm Oil - HIGH dividend, best in NGX"),
    "OKOMUOIL": (25.00, 2.7, "June - Final", "Palm Oil - Strong dividend"),
    "SEPLAT": (180.00, 1.1, "May + Aug + Nov - Quarterly in USD", "Oil - Pays in Dollars, 3-4x per year"),
    "BUAFOODS": (5.50, 0.7, "Aug - Final", "Food - Growing dividend"),
    "NESTLE": (90.00, 5.3, "May - Final", "Food - HIGH yield, but price high"),
    "DANGSUGAR": (1.50, 2.4, "July - Final", "Sugar - Small dividend"),
    "NASCON": (1.00, 1.5, "July - Final", "Salt - Small dividend"),
    "JAIZBANK": (0.05, 0.8, "May - Final", "Islamic Bank - Small but Halal"),
    "TRANSCORP": (0.10, 0.2, "July - Final", "Power - Very small dividend"),
    "TRANSCORPOWER": (1.50, 0.6, "July - Final", "Power - Growing"),
    "TOTAL": (25.00, 3.8, "June - Final", "Energy - Good dividend"),
    "CONOIL": (2.00, 1.2, "Aug - Final", "Oil - Small dividend"),
    "UNILEVER": (2.00, 1.0, "June - Final", "Food - Small dividend"),
    "VITAFOAM": (1.50, 2.0, "April - Final", "Foam - Decent yield"),
    "CADBURY": (0.50, 1.0, "June - Final", "Food - Small dividend"),
    "ARADEL": (20.00, 1.0, "June - Final", "Oil - New listing, growing"),
}

BOT_TOKEN = os.environ.get("BOT_TOKEN")
BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"
app = Flask(__name__)

@app.route("/")
def home():
    return "HALAL BOT LIVE - CRYPTO + NGX - CLEAN HALAL ONLY - NO HARAM NO DOUBTFUL"

def send(chat_id, text):
    try:
        requests.post(f"{BASE}/sendMessage", json={"chat_id": chat_id, "text": text}, timeout=10)
    except Exception as e:
        print("SEND FAIL", e)

def parse_yahoo_json(j):
    try:
        result = j["chart"]["result"]
        if not result:
            return None, None
        closes = result[0]["indicators"]["quote"][0]["close"]
        closes = [c for c in closes if c is not None]
        if len(closes) >= 2:
            return closes[-1], closes[-2]
        elif len(closes) == 1:
            return closes[0], closes[0]
        return None, None
    except:
        return None, None

def get_yahoo_via_proxy(yahoo_symbol):
    try:
        yahoo_url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_symbol}?range=5d&interval=1d"
        proxy = f"https://api.allorigins.win/raw?url={urllib.parse.quote(yahoo_url, safe='')}"
        r = requests.get(proxy, timeout=8)
        if r.status_code != 200:
            return None, None
        j = r.json()
        return parse_yahoo_json(j)
    except Exception as e:
        print("PROXY FAIL", yahoo_symbol, e)
        return None, None

def get_google_ngx(symbol):
    try:
        s = symbol.replace(".LG", "")
        url = f"https://www.google.com/finance/quote/{s}:NGX?hl=en"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        html = requests.get(url, headers=headers, timeout=8).text
        m = re.search(r'data-last-price="([\d,\.]+)"', html)
        if m:
            price = float(m.group(1).replace(",", ""))
            m2 = re.search(r'Previous close.*?([\d,\.]+)', html, re.DOTALL)
            prev = None
            if m2:
                try:
                    prev = float(m2.group(1).replace(",", ""))
                except:
                    prev = None
            if prev and prev > 0:
                return price, prev
            return price, price
        return None, None
    except Exception as e:
        print("GOOGLE FAIL", symbol, e)
        return None, None

def get_ngx_7d_change(symbol):
    s = symbol.replace(".LG", "")
    try:
        url = f"https://koboterminal.com/stocks/{s}"
        html = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8).text
        m = re.search(r'7-day change of\s*([+-]?[\d\.]+)%', html)
        if m:
            val = float(m.group(1))
            if val != 0:
                return val
            m30 = re.search(r'30-day change of\s*([+-]?[\d\.]+)%', html)
            if m30:
                val30 = float(m30.group(1))
                if val30 != 0:
                    return val30
            m_ytd = re.search(r'year-to-date change of\s*([+-]?[\d\.]+)%', html)
            if m_ytd:
                return float(m_ytd.group(1))
            return val
        m2 = re.search(r'7-day.*?([+-]?[\d\.]+)%', html, re.DOTALL)
        if m2:
            val = float(m2.group(1))
            if val != 0:
                return val
            m30 = re.search(r'30-day.*?([+-]?[\d\.]+)%', html, re.DOTALL)
            if m30:
                val30 = float(m30.group(1))
                if val30 != 0:
                    return val30
            m_ytd = re.search(r'year-to-date.*?([+-]?[\d\.]+)%', html, re.DOTALL)
            if m_ytd:
                return float(m_ytd.group(1))
            return val
        m30_only = re.search(r'30-day change of\s*([+-]?[\d\.]+)%', html)
        if m30_only:
            val30 = float(m30_only.group(1))
            if val30 != 0:
                return val30
            m_ytd_only = re.search(r'year-to-date change of\s*([+-]?[\d\.]+)%', html)
            if m_ytd_only:
                return float(m_ytd_only.group(1))
            return val30
        m_ytd_only2 = re.search(r'year-to-date change of\s*([+-]?[\d\.]+)%', html)
        if m_ytd_only2:
            return float(m_ytd_only2.group(1))
    except Exception as e:
        print("KOBO 7D FAIL", s, e)
    for ticker in [f"ngx:{s.lower()}", s.lower(), f"ngx-{s.lower()}"]:
        try:
            url = f"https://stockanalysis.com/api/symbol/s/{ticker}/history?range=1Y&period=Daily"
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
            if r.status_code != 200:
                continue
            j = r.json()
            data = j.get("data") or j.get("rows") or []
            if isinstance(data, list) and len(data) >= 8:
                closes = []
                for row in data:
                    if isinstance(row, dict) and row.get("c") is not None:
                        closes.append(float(row["c"]))
                    elif isinstance(row, list) and len(row) >= 2:
                        closes.append(float(row[1]))
                if len(closes) >= 8:
                    today = closes[0]
                    week_ago = closes[7]
                    if week_ago and week_ago > 0:
                        chg = ((today - week_ago) / week_ago) * 100
                        if chg != 0:
                            return chg
                        if len(closes) >= 31:
                            month_ago = closes[30]
                            if month_ago and month_ago > 0:
                                chg30 = ((today - month_ago) / month_ago) * 100
                                if chg30 != 0:
                                    return chg30
                        return chg
        except Exception as e:
            print("SA API 7D FAIL", ticker, e)
            continue
    return None

def get_stockanalysis_ngx(symbol):
    try:
        s = symbol.replace(".LG", "")
        url = f"https://stockanalysis.com/stocks/NGX:{s}/"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Accept": "text/html"}
        html = requests.get(url, headers=headers, timeout=8).text
        m = re.search(r'"regularMarketPrice":\{"raw":([\d\.]+)', html)
        price = None
        if m:
            price = float(m.group(1))
        if price is None:
            m2 = re.search(r'"price":\s*([\d\.]+)', html)
            if m2:
                p = float(m2.group(1))
                if 0.1 < p < 100000:
                    price = p
        if price is None:
            return None, None
        return price, price
    except Exception as e:
        print("STOCKANALYSIS FAIL", symbol, e)
        return None, None

def get_kobo_ngx(symbol):
    try:
        s = symbol.replace(".LG", "")
        url = f"https://koboterminal.com/stocks/{s}"
        html = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8).text
        m = re.search(r'₦([\d,\.]+)', html)
        if m:
            price = float(m.group(1).replace(",", ""))
            return price, price
        return None, None
    except Exception as e:
        print("KOBO FAIL", symbol, e)
        return None, None

def get_stooq_data(symbol):
    try:
        s = symbol.replace(".LG", "").lower() + ".ng"
        url = f"https://stooq.com/q/d/l/?s={s}&i=d"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=5).text.strip().splitlines()
        closes = []
        for line in r[1:]:
            parts = line.split(",")
            if len(parts) >= 5:
                try:
                    closes.append(float(parts[4]))
                except:
                    pass
        if len(closes) >= 2:
            return closes[-1], closes[-2]
        elif len(closes) == 1:
            return closes[0], closes[0]
        return None, None
    except Exception as e:
        print("STOOQ FAIL", symbol, e)
        return None, None

def get_yahoo_data(yahoo_symbol):
    now_ts = time.time()
    if yahoo_symbol in PRICE_CACHE:
        ts, val = PRICE_CACHE[yahoo_symbol]
        if now_ts - ts < 600:
            return val
    result = None
    if yahoo_symbol.endswith(".LG"):
        p1, p2 = get_stockanalysis_ngx(yahoo_symbol)
        if p1 is not None:
            result = (p1, p2)
    if result is None and yahoo_symbol.endswith(".LG"):
        p1, p2 = get_kobo_ngx(yahoo_symbol)
        if p1 is not None:
            result = (p1, p2)
    if result is None:
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_symbol}?range=5d&interval=1d"
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=5).json()
            p1, p2 = parse_yahoo_json(r)
            if p1 is not None:
                result = (p1, p2)
        except Exception as e:
            print("YAHOO FAIL", yahoo_symbol, e)
    if result is None:
        p1, p2 = get_yahoo_via_proxy(yahoo_symbol)
        if p1 is not None:
            result = (p1, p2)
    if result is None and yahoo_symbol.endswith(".LG"):
        p1, p2 = get_stooq_data(yahoo_symbol)
        if p1 is not None:
            result = (p1, p2)
    if result is None and yahoo_symbol.endswith(".LG"):
        p1, p2 = get_google_ngx(yahoo_symbol)
        if p1 is not None:
            result = (p1, p2)
    if result is None and yahoo_symbol.endswith(".LG"):
        base = yahoo_symbol.replace(".LG", "")
        if base in FALLBACK_NGX:
            result = FALLBACK_NGX[base]
            IS_FALLBACK.add(yahoo_symbol)
        else:
            IS_FALLBACK.discard(yahoo_symbol)
    else:
        IS_FALLBACK.discard(yahoo_symbol)
    if result is None:
        result = (None, None)
    PRICE_CACHE[yahoo_symbol] = (now_ts, result)
    return result

def get_price_value(symbol):
    try:
        s = symbol.upper()
        if s in HARAM_SET:
            return None
        if s in YAHOO_MAP:
            price, _ = get_yahoo_data(YAHOO_MAP[s])
            return price
        r = requests.get(f"https://api.coinbase.com/v2/prices/{s}-USD/spot", timeout=10).json()
        return float(r["data"]["amount"])
    except:
        return None

def get_price(symbol):
    try:
        s = symbol.upper()
        if s in HARAM_SET:
            return None
        price = get_price_value(s)
        if price:
            return f"{s}: ${price:,.2f}"
        return None
    except Exception as e:
        print("PRICE FAIL", e)
        return None

def get_signal_data(symbol):
    try:
        s = symbol.upper()
        if s in HARAM_SET:
            return None
        if s in YAHOO_MAP:
            now, yesterday_close = get_yahoo_data(YAHOO_MAP[s])
            if now is None:
                return None
            if s in NGX_STOCKS:
                chg7 = get_ngx_7d_change(YAHOO_MAP[s])
                if chg7 is not None:
                    change = chg7
                else:
                    change = ((now - yesterday_close) / yesterday_close) * 100 if yesterday_close else 0
            else:
                change = ((now - yesterday_close) / yesterday_close) * 100 if yesterday_close else 0
        else:
            r = requests.get(f"https://api.coinbase.com/v2/prices/{s}-USD/spot", timeout=10).json()
            now = float(r["data"]["amount"])
            c = requests.get(f"https://api.exchange.coinbase.com/products/{s}-USD/candles?granularity=86400", timeout=10).json()
            yesterday_close = float(c[1][4])
            change = ((now - yesterday_close) / yesterday_close) * 100 if yesterday_close else 0
        if s in NGX_STOCKS:
            if change > 0.5:
                signal = "BUY"; sl = now * 0.98; tp = now * 1.04
            elif change < -0.5:
                signal = "SELL"; sl = now * 1.02; tp = now * 0.96
            else:
                signal = "HOLD"; sl = now * 0.99; tp = now * 1.015
        else:
            if change > 0.2:
                signal = "BUY"; sl = now * 0.98; tp = now * 1.04
            elif change < -0.2:
                signal = "SELL"; sl = now * 1.02; tp = now * 0.96
            else:
                signal = "HOLD"; sl = now * 0.99; tp = now * 1.015
        return {"coin": s, "price": now, "change": change, "signal": signal, "sl": sl, "tp": tp}
    except Exception as e:
        print("SIGNAL DATA FAIL", symbol, e)
        return None

def is_ngx_open():
    tz = pytz.timezone('Africa/Lagos')
    now = datetime.now(tz)
    if now.weekday() >= 5:
        return False, "NGX CLOSED - Weekend. Opens Monday 9:30am"
    mins = now.hour * 60 + now.minute
    if mins < 570:
        return False, "NGX NOT OPEN YET - Opens 9:30am today"
    if mins > 870:
        return False, "NGX CLOSED - Closed 2:30pm. Opens tomorrow 9:30am"
    return True, "NGX OPEN"

def get_trove_fee(amount_naira):
    fee_one_way = amount_naira * 0.0165
    fee_round = amount_naira * 0.033
    return fee_one_way, fee_round

def get_ngx_signal_text(symbol):
    d = get_signal_data(symbol)
    if not d:
        return f"Could not get signal for {symbol}\n\nTry again in 5 mins, or check Trove app directly."
    open_now, msg = is_ngx_open()
    now = d["price"]; change = d["change"]; sl = d["sl"]; tp = d["tp"]
    if d["signal"] == "BUY":
        signal_text = "🟢 BUY - Uptrend (7-day)" if change <= 2 else "🟢 STRONG BUY MOMENTUM (7-day)"
        extra = "\nCopy SL/TP to Trove - NGX Spot only"
    elif d["signal"] == "SELL":
        signal_text = "🔴 SELL / WAIT - Falling (7-day)"
        extra = "\n⚠️ For Trove Spot: DON'T BUY NOW. Wait."
    else:
        signal_text = "🟡 HOLD / WAIT - Sideways (7-day)"
        extra = "\nWait for breakout, check again in 2h."
    risk = abs(now - sl) * (10000 / now)
    reward = abs(tp - now) * (10000 / now)
    fee_one, fee_round = get_trove_fee(10000)
    real_reward = reward - fee_round
    prayer_now = is_prayer_time_now()
    salah_note = f"\n🕌 SALAH MODE: {prayer_now} now - Pray first, trade after!" if prayer_now else ""
    halal = HALAL_COINS.get(symbol, "")
    is_fallback = YAHOO_MAP.get(symbol, "") in IS_FALLBACK
    fallback_note = "\n⚠️ Price is last known close (delayed) - Live sources blocked, check Trove for live price." if is_fallback else ""
    return f"""{symbol} - {NGX_STOCKS.get(symbol,'')}: ₦{now:,.2f} (7-day: {change:+.2f}%)
SIGNAL: {signal_text}
Halal: {halal}
Market: {msg}{fallback_note}
Time limit: Good for today only - NGX closes 2:30pm

Entry: ₦{now:,.2f}
SL: ₦{sl:,.2f}
TP: ₦{tp:,.2f}
With ₦10,000: Risk ₦{risk:.0f} / Reward ₦{reward:.0f}
💸 Trove Fee (Buy+Sell): ~₦{fee_round:.0f}
✅ Real Profit After Fees: ~₦{real_reward:.0f}{salah_note}{extra}"""

def get_signal(symbol):
    try:
        d = get_signal_data(symbol)
        if not d:
            return f"Could not get signal for {symbol}"
        now = d["price"]; change = d["change"]; sl = d["sl"]; tp = d["tp"]
        if d["signal"] == "BUY":
            signal_text = "🟢 BUY - Small uptrend" if change <= 2 else "🟢 STRONG BUY MOMENTUM"
            extra = "\nCopy SL/TP to Bybit Spot" if d["coin"] not in YAHOO_MAP else "\nFor Gold/Stocks: Spot only, no leverage"
        elif d["signal"] == "SELL":
            signal_text = "🔴 SELL / WAIT - Falling"
            extra = "\n⚠️ For Spot: DON'T BUY NOW. Wait 4-6h."
        else:
            signal_text = "🟡 HOLD / WAIT - Sideways"
            extra = "\nRange Trade (Small) - Wait for breakout, check again in 2h."
        risk = abs(now - sl) * (10 / now)
        reward = abs(tp - now) * (10 / now)
        if d["coin"] in ["GOLD", "XAU"]:
            risk = abs(now - sl) * (100 / now)
            reward = abs(tp - now) * (100 / now)
            return f"""{d['coin']}: ${now:,.2f} (24h: {change:+.1f}%)
SIGNAL: {signal_text}
Time limit: Good for next 2-4 hours.

Entry: ${now:,.2f}
SL: ${sl:,.2f}
TP: ${tp:,.2f}
With $100: Risk ${risk:.2f} / Reward ${reward:.2f}{extra}"""
        return f"""{d['coin']}: ${now:,.2f} (24h: {change:+.1f}%)
SIGNAL: {signal_text}
Time limit: Good for next 2-4 hours.

Entry: ${now:,.2f}
SL: ${sl:,.2f}
TP: ${tp:,.2f}
With $10: Risk ${risk:.2f} / Reward ${reward:.2f}{extra}"""
    except Exception as e:
        print("SIGNAL FAIL", e)
        return f"Could not get signal for {symbol}"

def get_market():
    coins = ["BTC", "ETH", "SOL", "LINK", "XRP", "GOLD"]
    greens = 0; reds = 0; lines = ""; best = None
    for c in coins:
        d = get_signal_data(c)
        if d:
            emoji = "🟢" if d["signal"] == "BUY" else "🔴" if d["signal"] == "SELL" else "🟡"
            lines += f"{emoji} {c}: ${d['price']:,.2f} ({d['change']:+.1f}%) - {d['signal']}\n"
            if d["signal"] == "BUY":
                greens += 1
                if best is None or d["change"] > best["change"]:
                    best = d
            elif d["signal"] == "SELL":
                reds += 1
    if greens >= 3:
        verdict = "🟢 MARKET IS GREEN - Good day to trade!\nLook for BUY coins above."
    elif reds >= 3:
        verdict = "🔴 MARKET IS RED - Best to WAIT today!\nDon't force trades. Cash is a position. Set /alert for lower prices."
    else:
        verdict = "🟡 MARKET IS MIXED - Be careful, only trade strong BUY coins."
    best_txt = f"\n\n⭐ BEST TODAY: {best['coin']} ({best['change']:+.1f}%) - Entry ${best['price']:,.2f} SL ${best['sl']:,.2f} TP ${best['tp']:,.2f}" if best else ""
    return f"📊 MARKET OVERVIEW:\n\n{lines}\n{verdict}{best_txt}"

def get_kano_prayer_dict():
    try:
        r = requests.get("https://api.aladhan.com/v1/timingsByCity?city=Kano&country=Nigeria&method=5", timeout=10)
        t = r.json()["data"]["timings"]
        return {k: v.split(' ')[0] for k, v in t.items()}
    except:
        return {"Fajr": "05:15", "Dhuhr": "12:35", "Asr": "15:55", "Maghrib": "18:20", "Isha": "19:35"}

def is_prayer_time_now():
    try:
        tz = pytz.timezone('Africa/Lagos')
        now = datetime.now(tz)
        now_min = now.hour * 60 + now.minute
        prayers = get_kano_prayer_dict()
        for name in ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]:
            p = prayers.get(name, "00:00")
            h, m = map(int, p.split(':'))
            p_min = h * 60 + m
            diff = now_min - p_min
            if 0 <= diff <= 25:
                return name
        return None
    except:
        return None

def get_prayer(city="Kano"):
    try:
        r = requests.get(f"https://api.aladhan.com/v1/timingsByCity?city={city}&country=Nigeria&method=5", timeout=10)
        t = r.json()["data"]["timings"]
        return f"🕌 Prayer Times - {city}:\nFajr: {t['Fajr']}\nDhuhr: {t['Dhuhr']}\nAsr: {t['Asr']}\nMaghrib: {t['Maghrib']}\nIsha: {t['Isha']}\n\n✅ Salah Mode: ON - Bot pauses alerts during prayer (25 mins)"
    except:
        return "Could not get prayer times. Try again."

def get_usd_ngn_rate():
    try:
        r = requests.get("https://open.er-api.com/v6/latest/USD", timeout=10).json()
        official = float(r['rates']['NGN'])
        return round(official * 1.075)
    except:
        try:
            r2 = requests.get("https://api.exchangerate-api.com/v4/latest/USD", timeout=10).json()
            official2 = float(r2['rates']['NGN'])
            return round(official2 * 1.075)
        except:
            return 1480.0

def get_gold_naira_text():
    gold = get_price_value("GOLD")
    rate = get_usd_ngn_rate()
    if gold is None:
        return "Gold price not available, try again"
    per_ounce = gold * rate
    per_gram = per_ounce / 31.1035
    per_gram_22k = per_gram * 0.916
    per_gram_18k = per_gram * 0.75
    tz = pytz.timezone('Africa/Lagos')
    now_str = datetime.now(tz).strftime('%H:%M')
    return (f"🏆 GOLD IN KANO - NAIRA PRICE\n\n"
            f"💵 GOLD USD: ${gold:,.2f} / oz\n"
            f"💱 USD/NGN: ₦{rate:,.0f}\n\n"
            f"🇳🇬 PER OUNCE: ₦{per_ounce:,.0f}\n"
            f"⚖️ PER GRAM 24K: ₦{per_gram:,.0f}\n"
            f"⚖️ PER GRAM 22K: ₦{per_gram_22k:,.0f}\n"
            f"⚖️ PER GRAM 18K: ₦{per_gram_18k:,.0f}\n\n"
            f"📍 Kano Gold Shop Price (approx, before shop profit)\n"
            f"🕐 Updated: {now_str} WAT\n"
            f"Use /goldnaira anytime")

def get_full_ngx_text():
    out = "🇳🇬 NGX - ALL 21 HALAL STOCKS (Trove) - CLEAN:\n\n"
    buys = []
    sells = 0
    for c in list(NGX_STOCKS.keys()):
        d = get_signal_data(c)
        if d:
            emoji = "🟢 BUY" if d["signal"] == "BUY" else "🔴 SELL" if d["signal"] == "SELL" else "🟡 HOLD"
            out += f"{c}: ₦{d['price']:,.2f} ({d['change']:+.2f}%) - {emoji}\n"
            if d["signal"] == "BUY":
                buys.append(d)
            if d["signal"] == "SELL":
                sells += 1
    if buys:
        best = max(buys, key=lambda x: x["change"])
        out += f"\n⭐ BEST NGX TODAY: {best['coin']} ({best['change']:+.2f}%) - Entry ₦{best['price']:,.2f} SL ₦{best['sl']:,.2f} TP ₦{best['tp']:,.2f}"
    else:
        out += f"\n⚠️ No BUY today - {sells} SELL, rest HOLD. Best to WAIT."
    out += "\n\nUse /signal MTNN for details"
    return out

def get_mybag_text(chat_id):
    bag = PORTFOLIO.get(chat_id, [])
    if not bag:
        return "💼 Your bag is empty.\n\nAdd: /add MTNN 100 @ 796\nExample: You bought 100 MTNN at ₦796\nThen /mybag shows live profit."
    total_in = 0
    total_now = 0
    total_fee = 0
    lines = "💼 MY BAG - LIVE PROFIT:\n\n"
    for item in bag:
        coin = item["coin"]
        qty = item["qty"]
        entry = item["entry"]
        d = get_signal_data(coin)
        if not d:
            lines += f"{coin}: Could not get price\n"
            continue
        now = d["price"]
        invested = qty * entry
        current = qty * now
        profit = current - invested
        is_ngx = coin in NGX_STOCKS
        if is_ngx:
            fee = current * 0.033
            profit_after = profit - fee
            unit = "₦"
            lines += f"{coin}: {qty} x Entry {unit}{entry:,.2f} → Now {unit}{now:,.2f}\nInvested {unit}{invested:,.0f} | Now {unit}{current:,.0f}\nProfit: {unit}{profit:,.0f} | After Trove Fee: {unit}{profit_after:,.0f} {'🟢' if profit_after>0 else '🔴' if profit_after<0 else '🟡'}\n\n"
            total_fee += fee
        else:
            profit_after = profit
            lines += f"{coin}: {qty} x Entry ${entry:,.2f} → Now ${now:,.2f}\nProfit: ${profit:,.2f} {'🟢' if profit>0 else '🔴' if profit<0 else '🟡'}\n\n"
        total_in += invested
        total_now += current
    total_profit = total_now - total_in - total_fee
    unit_total = "₦" if any(x["coin"] in NGX_STOCKS for x in bag) else "$"
    lines += f"TOTAL Invested: {unit_total}{total_in:,.0f}\nTOTAL Now: {unit_total}{total_now:,.0f}\nTOTAL Profit After Fees: {unit_total}{total_profit:,.0f} {'🟢 PROFIT' if total_profit>0 else '🔴 LOSS' if total_profit<0 else ''}"
    return lines

def get_morning_briefing():
    tz = pytz.timezone('Africa/Lagos')
    today = datetime.now(tz).strftime('%A %d %b')
    best_ngx = None
    for c in ["MTNN", "JAIZBANK", "BUAFOODS", "SEPLAT", "PRESCO", "NESTLE", "TRANSCORP"]:
        d = get_signal_data(c)
        if d and d["signal"] == "BUY":
            if best_ngx is None or d["change"] > best_ngx["change"]:
                best_ngx = d
    ngx_line = f"⭐ TOP NGX BUY: {best_ngx['coin']} ₦{best_ngx['price']:,.2f} ({best_ngx['change']:+.2f}%) - SL ₦{best_ngx['sl']:,.2f} TP ₦{best_ngx['tp']:,.2f}" if best_ngx else "⚠️ No NGX BUY today - Market red, WAIT. Cash is a position."
    best_crypto = None
    for c in ["BTC", "ETH", "SOL", "LINK"]:
        d = get_signal_data(c)
        if d and d["signal"] == "BUY":
            if best_crypto is None or d["change"] > best_crypto["change"]:
                best_crypto = d
    crypto_line = f"⭐ TOP CRYPTO: {best_crypto['coin']} ${best_crypto['price']:,.2f} ({best_crypto['change']:+.1f}%)" if best_crypto else "No Crypto BUY today."
    gold_txt = get_gold_naira_text()
    prayer_txt = get_prayer("Kano")
    return f"☀️ GOOD MORNING - {today}\n\n{ngx_line}\n{crypto_line}\n\n{gold_txt}\n\n{prayer_txt}\n\nUse /ngx for all NGX, /mybag for your profit."

def check_alerts():
    while True:
        try:
            time.sleep(60)
            prayer_now = is_prayer_time_now()
            if prayer_now:
                continue
            for chat_id, lst in list(ALERTS.items()):
                for coin, target in lst[:]:
                    try:
                        if coin in YAHOO_MAP:
                            price, _ = get_yahoo_data(YAHOO_MAP[coin])
                        else:
                            r = requests.get(f"https://api.coinbase.com/v2/prices/{coin}-USD/spot", timeout=10).json()
                            price = float(r["data"]["amount"])
                        if price and (abs(price - target) / target < 0.005 or (price >= target and target > 0)):
                            unit = "₦" if coin in NGX_STOCKS else "$"
                            send(chat_id, f"🚨 ALERT! {coin} hit {unit}{price:,.2f} - Your target was {unit}{target:,.2f}\nTime to check /signal {coin}")
                            lst.remove((coin, target))
                    except:
                        pass
            for chat_id, lst in list(TRACKS.items()):
                for item in lst[:]:
                    try:
                        coin = item["coin"]
                        if coin in YAHOO_MAP:
                            price, _ = get_yahoo_data(YAHOO_MAP[coin])
                        else:
                            r = requests.get(f"https://api.coinbase.com/v2/prices/{coin}-USD/spot", timeout=10).json()
                            price = float(r["data"]["amount"])
                        if price is None:
                            continue
                        if item["signal"] in ["BUY", "HOLD"]:
                            unit = "₦" if coin in NGX_STOCKS else "$"
                            if price >= item["tp"]:
                                send(chat_id, f"🎉 TP HIT! {coin} hit {unit}{price:,.2f}\nYour TP was {unit}{item['tp']:,.2f}\nTake profit now! Alhamdulillah profit!")
                                lst.remove(item)
                            elif price <= item["sl"]:
                                send(chat_id, f"⚠️ SL HIT! {coin} dropped to {unit}{price:,.2f}\nYour SL was {unit}{item['sl']:,.2f}\nExit to protect capital.")
                                lst.remove(item)
                    except:
                        pass
        except Exception as e:
            print("ALERT CHECK FAIL", e)

threading.Thread(target=check_alerts, daemon=True).start()

def get_forex_text():
    out = "💱 FOREX:\n\n"
    for c in ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "NZDUSD", "USDCHF", "USDNGN"]:
        d = get_signal_data(c)
        if d:
            out += f"{c}: {d['price']:,.4f} ({d['change']:+.2f}%)\n"
    return out

def daily_gold_loop():
    sent_today = ""
    while True:
        try:
            time.sleep(60)
            tz = pytz.timezone('Africa/Lagos')
            now = datetime.now(tz)
            today = now.strftime('%Y-%m-%d')
            if now.hour == 8 and now.minute == 0 and sent_today != today:
                sent_today = today
                text = get_gold_naira_text() + "\n\n" + get_forex_text()
                for cid in list(daily_users):
                    try:
                        send(cid, "☀️ Good morning! Daily Gold + Forex:\n\n" + text)
                    except:
                        pass
        except Exception as e:
            print("DAILY GOLD FAIL", e)

threading.Thread(target=daily_gold_loop, daemon=True).start()

def morning_briefing_loop():
    sent_today = ""
    while True:
        try:
            time.sleep(60)
            tz = pytz.timezone('Africa/Lagos')
            now = datetime.now(tz)
            today = now.strftime('%Y-%m-%d')
            if now.weekday() < 5 and now.hour == 8 and now.minute == 30 and sent_today != today:
                sent_today = today
                try:
                    text = get_morning_briefing()
                    for cid in list(daily_users):
                        try:
                            send(cid, text)
                        except:
                            pass
                except Exception as e:
                    print("MORNING BRIEF FAIL", e)
        except Exception as e:
            print("MORNING LOOP FAIL", e)

threading.Thread(target=morning_briefing_loop, daemon=True).start()

def get_forex_naira_text():
    rate = get_usd_ngn_rate()
    out = "💱 FOREX IN NAIRA - 1 Unit = ?\n\n"
    try:
        eurusd = get_signal_data("EURUSD")["price"]
        gbpusd = get_signal_data("GBPUSD")["price"]
        audusd = get_signal_data("AUDUSD")["price"]
        nzdusd = get_signal_data("NZDUSD")["price"]
        usdjpy = get_signal_data("USDJPY")["price"]
        usdcad = get_signal_data("USDCAD")["price"]
        usdchf = get_signal_data("USDCHF")["price"]
        out += f"1 USD = ₦{rate:,.0f}\n"
        out += f"1 EUR = ₦{eurusd*rate:,.0f}\n"
        out += f"1 GBP = ₦{gbpusd*rate:,.0f}\n"
        out += f"1 AUD = ₦{audusd*rate:,.0f}\n"
        out += f"1 NZD = ₦{nzdusd*rate:,.0f}\n"
        out += f"1 CAD = ₦{rate/usdcad:,.0f}\n"
        out += f"1 CHF = ₦{rate/usdchf:,.0f}\n"
        out += f"1 JPY = ₦{rate/usdjpy:,.0f}\n"
    except:
        out += "Could not get Forex Naira now"
    return out

def get_halal_check_text(symbol):
    s = symbol.upper()
    if s in HARAM_SET:
        return f"❌ {s} - BLOCKED - HARAM / DOUBTFUL\n{HARAM_REASON.get(s,'Riba / Gambling / Doubtful')}\n\nBot will NOT give signal. Choose Halal instead.\n\nThis is general info, not a fatwa. Ask a scholar."
    base = HALAL_COINS.get(s, "")
    detail = HALAL_CHECK_INFO.get(s, "")
    if not base and not detail:
        return f"❓ {s}: I don't have a ruling for this yet.\n\nHalal Rules (AAOIFI):\n1. Business must be Halal (no alcohol, gambling, pork, interest)\n2. Interest-bearing debt < 30% of market cap\n3. Interest income < 5% of revenue\n4. Cash + interest assets < 30%\n\nCheck its annual report or ask a scholar."
    d = get_signal_data(s)
    price_line = ""
    if d:
        unit = "₦" if s in NGX_STOCKS else "$"
        price_line = f"\n\n📈 Live: {unit}{d['price']:,.2f} ({d['change']:+.2f}%) - {d['signal']}"
    return f"🕌 HALAL CHECK - {s}\n\n{base}\n\n{detail}\n\nHalal Rules Used:\n• Debt < 30% of market cap\n• Interest income < 5% of revenue\n• Business is Halal{price_line}\n\nThis is general info, not a fatwa. Re-check yearly from annual report. Ask a scholar for your situation."

def get_earnings_text():
    out = "📅 NGX EARNINGS CALENDAR - When Price Moves Big:\n\n"
    out += "⚠️ RULE: Don't buy 1 day before results. Price can swing 10% in 1 day.\n\n"
    for c, d in NGX_EARNINGS.items():
        sig = get_signal_data(c)
        chg = f" ({sig['change']:+.2f}%)" if sig else ""
        out += f"{c}{chg}: {d}\n"
    out += "\nUse /earnings MTNN for one stock"
    return out

def get_feesaver_text(symbol, amount):
    d = get_signal_data(symbol)
    if not d:
        return f"Could not get {symbol}"
    now = d["price"]
    sl = d["sl"]; tp = d["tp"]
    sig = d["signal"]
    chg = d["change"]
    if sig == "SELL":
        return f"💸 TROVE FEE SAVER - {symbol}\n\nEntry ₦{now:,.2f} ({chg:+.2f}%) - SIGNAL: 🔴 SELL / WAIT\nSL ₦{sl:,.2f} TP ₦{tp:,.2f}\n\n❌ DON'T BUY {symbol} NOW!\nIt is falling {chg:.2f}%. If you buy ₦{amount:,.0f} now, you will lose, not profit.\n\n✅ WAIT for BUY signal. Check /signal {symbol} again tomorrow.\nOr check /feesaver for a BUY stock like PRESCO or JAIZBANK.\n\nUse: /feesaver MTNN 10000"
    fee_round = amount * 0.033
    reward = abs(tp - now) * (amount / now)
    real = reward - fee_round
    fee_pct = (fee_round / amount) * 100
    if amount < 20000:
        verdict = f"❌ DON'T BUY with ₦{amount:,.0f} - Fee is ₦{fee_round:.0f} ({fee_pct:.1f}%) - It will eat ALL your profit!\n✅ SAVE up to ₦50,000 first."
    elif amount < 50000:
        verdict = f"⚠️ RISKY with ₦{amount:,.0f} - Fee ₦{fee_round:.0f}. Profit after fee only ₦{real:.0f}.\n✅ Better: Use ₦50,000 - Profit after fee would be ₦{abs(tp-now)*(50000/now) - 50000*0.033:.0f}"
    else:
        verdict = f"✅ GOOD - With ₦{amount:,.0f}, fee is only ₦{fee_round:.0f}. Profit after fee ₦{real:.0f}. Safe to trade."
    return f"💸 TROVE FEE SAVER - {symbol}\n\nSIGNAL: 🟢 {sig} ({chg:+.2f}%)\nEntry ₦{now:,.2f} SL ₦{sl:,.2f} TP ₦{tp:,.2f}\nWith ₦{amount:,.0f}:\nFee (Buy+Sell): ₦{fee_round:.0f}\nReward Before Fee: ₦{reward:.0f}\nReal Profit After Fee: ₦{real:.0f}\n\n{verdict}\n\nUse: /feesaver MTNN 10000"

WHALE_LAST = {}
def check_whale_once():
    try:
        c = requests.get("https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=3600", timeout=10).json()
        if len(c) >= 2:
            now_p = float(c[0][4]); hour_ago = float(c[1][4])
            chg = ((now_p - hour_ago)/hour_ago)*100
            if abs(chg) >= 2.0:
                key = f"BTC_{int(time.time()//3600)}"
                if key not in WHALE_LAST:
                    WHALE_LAST[key] = 1
                    direction = "🟢 BIG MONEY BUYING" if chg > 0 else "🔴 BIG MONEY SELLING"
                    for cid in list(daily_users):
                        send(cid, f"🐋 WHALE ALERT! BTC moved {chg:+.2f}% in 1 HOUR!\n{direction} - Price ${now_p:,.2f}\nCheck /signal BTC now!")
        for sym in ["SEPLAT", "MTNN", "BUAFOODS"]:
            d = get_signal_data(sym)
            if d and abs(d["change"]) >= 5.0:
                key = f"{sym}_{int(time.time()//3600)}"
                if key not in WHALE_LAST:
                    WHALE_LAST[key] = 1
                    for cid in list(daily_users):
                        send(cid, f"🐋 NGX WHALE! {sym} moved {d['change']:+.2f}% today!\nPrice ₦{d['price']:,.2f} - {d['signal']}\nCheck /signal {sym} - Big money is moving!")
    except Exception as e:
        print("WHALE FAIL", e)

def whale_loop():
    while True:
        try:
            time.sleep(900)
            check_whale_once()
        except:
            pass
threading.Thread(target=whale_loop, daemon=True).start()

def get_dividend_text():
    out = "💰 DIVIDEND HUNTER - Get Paid Just For Holding:\n\n"
    out += "⚠️ RULE: You must OWN the stock BEFORE the qualification date to get dividend. Don't sell before it pays!\n\n"
    sorted_div = sorted(DIVIDENDS.items(), key=lambda x: x[1][1], reverse=True)
    for sym, (per, yld, when, note) in sorted_div:
        d = get_signal_data(sym)
        price_str = f"₦{d['price']:,.0f}" if d else "₦?"
        out += f"{sym} {price_str}: ₦{per:.2f}/share ({yld:.1f}% yield) - {when}\n"
    out += "\n🏆 BEST: PRESCO + NESTLE + TOTAL = Highest yield\nUse /dividend PRESCO 100 to see your payout\nUse /dividendbag to see your bag payout"
    return out

def get_dividend_one_text(symbol, qty):
    s = symbol.upper()
    if s not in DIVIDENDS:
        return f"❓ No dividend data for {s}.\nTry: /dividend\nTop payers: PRESCO, NESTLE, TOTAL, MTNN, SEPLAT"
    per, yld, when, note = DIVIDENDS[s]
    total = per * qty
    d = get_signal_data(s)
    price_str = f"₦{d['price']:,.2f}" if d else "?"
    cost = (d["price"] * qty) if d else 0
    return f"💰 DIVIDEND - {s} - {NGX_STOCKS.get(s,'')}\n\nPrice Now: {price_str}\nDividend: ₦{per:.2f} per share ({yld:.1f}% yield)\nPays: {when}\nNote: {note}\n\nIf you own {qty:.0f} shares:\nCost to buy: ₦{cost:,.0f}\nYou will get: ₦{total:,.0f} FREE dividend\n\n⚠️ You must hold before qualification date. Check Trove for exact date - dividend amounts change yearly, verify in Trove/annual report.\n\nUse: /dividend {s} 200"

def get_dividendbag_text(chat_id):
    bag = PORTFOLIO.get(chat_id, [])
    if not bag:
        return "💰 Your bag is empty for dividends.\n\nAdd: /add PRESCO 10 @ 1656\nThen /dividendbag shows your free money."
    total_div = 0
    lines = "💰 YOUR DIVIDEND BAG - Free Money Coming:\n\n"
    for item in bag:
        coin = item["coin"]
        qty = item["qty"]
        if coin not in DIVIDENDS:
            lines += f"{coin}: No dividend data\n"
            continue
        per, yld, when, note = DIVIDENDS[coin]
        div = per * qty
        total_div += div
        lines += f"{coin}: {qty:.0f} shares x ₦{per:.2f} = ₦{div:,.0f} ({when})\n"
    lines += f"\n💸 TOTAL DIVIDEND PER YEAR: ₦{total_div:,.0f}\n"
    if total_div > 0:
        lines += f"That's ₦{total_div/12:,.0f} per month FREE - just for holding!\n\n⚠️ Don't sell before dividend date! Check /dividend for dates."
    lines += "\n\nDividend amounts are estimates from recent years - verify exact amount in Trove before buying."
    return lines

def get_why_text(symbol):
    s = symbol.upper()
    d = get_signal_data(s)
    if not d:
        return f"Could not get {s}"
    now = d["price"]; chg = d["change"]; sig = d["signal"]
    is_ngx = s in NGX_STOCKS
    unit = "₦" if is_ngx else "$"
    others = []
    if is_ngx:
        for c in ["MTNN", "PRESCO", "SEPLAT", "BUAFOODS", "NESTLE"]:
            if c != s:
                od = get_signal_data(c)
                if od:
                    others.append(od["change"])
    else:
        for c in ["BTC", "ETH", "SOL"]:
            if c != s:
                od = get_signal_data(c)
                if od:
                    others.append(od["change"])
    avg_others = sum(others)/len(others) if others else 0
    if abs(chg) < 1:
        reason = f"Nothing special - {s} is just moving sideways today ({chg:+.2f}%). Normal noise. No news needed."
        action = "HOLD - Wait for clear move. Check again tomorrow."
    elif chg > 0 and avg_others > 1:
        reason = f"Market-wide rally - Almost ALL stocks are up today (avg {avg_others:+.2f}%). {s} is just following the market. Likely Naira / NGX sentiment improved, or big investors are buying."
        action = "🟢 Good sign - Market is green. You can hold / buy on small dip."
    elif chg < 0 and avg_others < -1:
        reason = f"Market-wide fall - Almost ALL stocks are down today (avg {avg_others:+.2f}%). {s} is NOT the problem - whole NGX is red. Likely profit-taking, Naira pressure, or investors moving to cash before earnings."
        action = "🔴 DON'T PANIC SELL. This is market, not your stock. Cash is a position. Wait for green day."
    elif chg > 5:
        reason = f"Big single-stock jump (+{chg:.2f}%) - Stronger than market ({avg_others:+.2f}%). Likely: Good earnings rumour, big buyer (whale) entered, or dividend news. Check /earnings {s} and /dividend {s}."
        action = "🟢 Momentum is strong. Hold your winners. Don't chase if you missed it - wait for small dip."
    elif chg < -5:
        reason = f"Big single-stock fall ({chg:.2f}%) - Falling much more than market ({avg_others:+.2f}%). Likely: Profit-taking after rally, earnings disappointment, or big seller exiting. NOT a market crash - it's specific to {s}."
        action = "⚠️ DON'T BUY NOW. Wait 1-2 days for it to settle. Set /alert {s} for lower price. Check /earnings {s} - if earnings soon, wait for results."
    elif chg > 0:
        reason = f"Small uptrend (+{chg:.2f}%) - Slightly better than market ({avg_others:+.2f}%). Likely steady buying, no big news."
        action = "🟢 Hold. Small green is healthy."
    else:
        reason = f"Small downtrend ({chg:.2f}%) - Slightly worse than market ({avg_others:+.2f}%). Likely small profit-taking, no big news."
        action = "🟡 Hold / Wait. Not a crash."
    extra = ""
    if s in NGX_EARNINGS:
        extra += f"\n📅 Earnings: {NGX_EARNINGS[s]}"
    if s in DIVIDENDS:
        per, yld, when, note = DIVIDENDS[s]
        extra += f"\n💰 Dividend: ₦{per:.2f}/share ({yld:.1f}%) - {when}"
    return f"📰 WHY DID {s} MOVE?\n\n{NGX_STOCKS.get(s, s)}: {unit}{now:,.2f} ({chg:+.2f}%) - {sig}\nMarket Avg (others): {avg_others:+.2f}%\n\nREASON:\n{reason}\n\nWHAT TO DO:\n{action}{extra}\n\nUse: /why PRESCO | /why BTC\nCheck: /signal {s} for SL/TP"

def handle(text, chat_id):
    print("HANDLE:", text)
    text = text.strip()
    if text == "/start":
        daily_users.add(chat_id)
        send(chat_id, "Assalamu Alaikum! Crypto + Gold + NGX Stocks - Halal Only, No Haram, No Doubtful!\nSend /price BTC or /signal MTNN\n/market /ngx /ngxlist /top /track BTC /halal MTNN /prayer\nNEW: /ngx = ALL 21 HALAL NGX | /mybag = Portfolio | /briefing = Morning Briefing | /check MTNN = Halal Check\nNEW: /earnings = NGX Results | /whale = Whale Alert | /feesaver MTNN 10000 = Fee Saver\nNEW: /dividend = Dividend Hunter | /dividendbag = Your Dividend\nNEW: /why MTNN = Why Did It Move?\nNEW: /goldnaira - Gold price in Naira\n\n❌ BLOCKED: Guinness, Alcohol, Banks with Riba, Gambling, Meme coins, Privacy coins - All removed.")
    elif text.startswith("/price"):
        parts = text.split()
        coin = parts[1].upper() if len(parts) > 1 else "BTC"
        if coin in HARAM_SET:
            send(chat_id, f"❌ {coin} is BLOCKED - {HARAM_REASON.get(coin,'Riba / Gambling / Doubtful')}\nRemoved from bot. Try Halal: /price MTNN or /price JAIZBANK")
        elif coin in NGX_STOCKS:
            d = get_signal_data(coin)
            if d:
                send(chat_id, f"{coin} - {NGX_STOCKS[coin]}: ₦{d['price']:,.2f} ({d['change']:+.1f}%) - Use /signal {coin} for Trove")
            else:
                send(chat_id, f"Could not get price for {coin}")
        else:
            p = get_price(coin)
            if p:
                send(chat_id, p)
            else:
                send(chat_id, f"Could not get price for {coin}")
    elif text.startswith("/signal"):
        parts = text.split()
        coin = parts[1].upper() if len(parts) > 1 else "BTC"
        if coin in HARAM_SET:
            send(chat_id, f"❌ {coin} is BLOCKED - {HARAM_REASON.get(coin,'Riba / Gambling / Doubtful')}\n\nI will not give a signal for Haram/Doubtful. Choose Halal instead:\nHalal NGX: MTNN, JAIZBANK, BUAFOODS, PRESCO, SEPLAT\nUse /signal MTNN")
        elif coin in NGX_STOCKS:
            send(chat_id, get_ngx_signal_text(coin))
        else:
            send(chat_id, get_signal(coin))
    elif text == "/market":
        send(chat_id, get_market())
    elif text.startswith("/track"):
        try:
            parts = text.split()
            coin = parts[1].upper() if len(parts) > 1 else "BTC"
            if coin in HARAM_SET:
                send(chat_id, f"❌ Cannot track {coin} - BLOCKED HARAM/DOUBTFUL. Choose Halal.")
                return
            d = get_signal_data(coin)
            if not d:
                send(chat_id, "Could not get signal to track")
            elif d["signal"] == "SELL":
                send(chat_id, f"{coin} is SELL/WAIT now. No need to track. Wait for BUY signal. Use /alert {coin} <price> to set price alert.")
            else:
                TRACKS.setdefault(chat_id, []).append(d)
                unit = "₦" if coin in NGX_STOCKS else "$"
                send(chat_id, f"✅ TRACKING {coin}:\nEntry: {unit}{d['price']:,.2f}\nSL: {unit}{d['sl']:,.2f}\nTP: {unit}{d['tp']:,.2f}\n\nI will ping you when SL or TP hits.")
        except:
            send(chat_id, "Use: /track BTC")
    elif text == "/tracks":
        lst = TRACKS.get(chat_id, [])
        if not lst:
            send(chat_id, "No active tracks. Use /track BTC")
        else:
            msg = "👀 Tracking:\n"
            for d in lst:
                unit = "₦" if d['coin'] in NGX_STOCKS else "$"
                msg += f"{d['coin']} Entry {unit}{d['price']:,.2f} SL {unit}{d['sl']:,.2f} TP {unit}{d['tp']:,.2f}\n"
            send(chat_id, msg)
    elif text == "/cleartracks":
        TRACKS[chat_id] = []
        send(chat_id, "🗑️ All tracks cleared.")
    elif text.startswith("/convert"):
        try:
            parts = text.split()
            amt = float(parts[1])
            rate = get_usd_ngn_rate()
            send(chat_id, f"{amt} USD = {amt*rate:,.0f} NGN (rate ₦{rate:,.0f})")
        except:
            send(chat_id, "Use: /convert 100")
    elif text.startswith("/alert"):
        try:
            parts = text.split()
            coin = parts[1].upper()
            if coin in HARAM_SET:
                send(chat_id, f"❌ Cannot set alert for {coin} - BLOCKED HARAM/DOUBTFUL.")
                return
            target = float(parts[2])
            ALERTS.setdefault(chat_id, []).append((coin, target))
            unit = "₦" if coin in NGX_STOCKS else "$"
            send(chat_id, f"✅ Alert set: I will ping you when {coin} hits {unit}{target:,.2f}")
        except:
            send(chat_id, "Use: /alert BTC 65000 or /alert MTNN 400")
    elif text == "/alerts":
        lst = ALERTS.get(chat_id, [])
        if not lst:
            send(chat_id, "No active alerts.")
        else:
            msg = "🔔 Your alerts:\n"
            for c, t in lst:
                unit = "₦" if c in NGX_STOCKS else "$"
                msg += f"{c} at {unit}{t}\n"
            send(chat_id, msg)
    elif text == "/clearalerts":
        ALERTS[chat_id] = []
        send(chat_id, "🗑️ All alerts cleared.")
    elif text == "/goldnaira" or text == "/goldngn" or text == "/gold_naira":
        daily_users.add(chat_id)
        send(chat_id, get_gold_naira_text())
    elif text == "/salah" or text == "/prayer":
        send(chat_id, get_prayer("Kano"))
    elif text.startswith("/prayer"):
        parts = text.split()
        city = parts[1] if len(parts) > 1 else "Kano"
        send(chat_id, get_prayer(city))
    elif text == "/halal list":
        msg = "📋 ALL COINS - HALAL ONLY BOT - CLEAN:\n\n✅ HALAL:\nBTC ETH SOL XRP ADA LINK AVAX DOT LTC MATIC TRX XLM ATOM NEAR ALGO ARB OP SUI APT KAS HBAR VET FET RENDER INJ SEI TIA JUP PYTH\n\n❌ BLOCKED - HARAM / DOUBTFUL - Removed:\nGUINNESS NB CHAMPION - Alcohol HARAM\nUSDT USDC BNB DOGE SHIB PEPE WIF BONK FLOKI XMR ZEC LUNC LUNA - Doubtful\nTSLA AMZN GOOGL META NFLX DANGCEM BUACEMENT AIICO CUSTODIAN - Doubtful\nBanks with Riba, Lending, Gambling - Haram\n\nGOLD / STOCKS:\n✅ GOLD SILVER AAPL MSFT NVDA\n\nNGX HALAL: MTNN SEPLAT BUAFOODS JAIZBANK PRESCO\nNGX HARAM: Removed - No Riba Banks, No Alcohol\n\nCheck one: /halal GOLD or /halal MTNN or /check MTNN"
        send(chat_id, msg)
    elif text.startswith("/check"):
        try:
            coin = text.split()[1].upper()
            send(chat_id, get_halal_check_text(coin))
        except:
            send(chat_id, "Use: /check MTNN or /check GUINNESS or /check BTC")
    elif text.startswith("/halal"):
        try:
            coin = text.split()[1].upper()
            if coin in HARAM_SET:
                send(chat_id, f"{coin}: ❌ BLOCKED - {HARAM_REASON.get(coin,'Riba / Gambling / Doubtful')}\nRemoved from bot. Choose Halal instead.\n\nThis is general info, not a fatwa. Ask a scholar for your situation.")
            else:
                result = HALAL_COINS.get(coin, "❓ I don't have a ruling for this yet.")
                send(chat_id, f"{coin}: {result}\n\nThis is general info, not a fatwa. Ask a scholar for your situation.\n\nFor full check: /check {coin}")
        except:
            send(chat_id, "Use: /halal BTC or /halal MTNN or /check MTNN")
    elif text == "/top":
        out = "🏆 TOP 5 SIGNALS + GOLD:\n\n"
        for c in ["BTC", "ETH", "SOL", "LINK", "XRP", "GOLD"]:
            d = get_signal_data(c)
            if d:
                emoji = "🟢 BUY" if d["signal"] == "BUY" else "🔴 SELL" if d["signal"] == "SELL" else "🟡 HOLD"
                out += f"{c}: ${d['price']:,.2f} ({d['change']:+.1f}%) - {emoji}\nEntry ${d['price']:,.2f} SL ${d['sl']:,.2f} TP ${d['tp']:,.2f}\n\n"
        send(chat_id, out)
    elif text == "/stocks":
        out = "📈 STOCKS - HALAL ONLY:\n\n"
        for c in ["AAPL", "MSFT", "NVDA", "GOLD", "SILVER"]:
            d = get_signal_data(c)
            if d:
                emoji = "🟢 BUY" if d["signal"] == "BUY" else "🔴 SELL" if d["signal"] == "SELL" else "🟡 HOLD"
                out += f"{c}: ${d['price']:,.2f} ({d['change']:+.1f}%) - {emoji}\n"
        send(chat_id, out)
    elif text == "/forexnaira" or text == "/forexngn":
        send(chat_id, get_forex_naira_text())
    elif text == "/forex":
        out = "💱 FOREX - LIVE PRICES:\n\n"
        for c in ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "NZDUSD", "USDCHF", "EURGBP", "EURJPY", "GBPJPY", "AUDJPY", "CADJPY", "CHFJPY", "EURAUD", "GBPAUD", "EURCAD", "GBPCHF", "USDNGN", "EURNGN", "GBPNGN"]:
            d = get_signal_data(c)
            if d:
                out += f"{c}: {d['price']:,.4f} ({d['change']:+.2f}%)\n"
        out += "\nUse /price EURUSD or /signal EURUSD"
        send(chat_id, out)
    elif text == "/ngx" or text == "/trove" or text == "/nigeria":
        send(chat_id, "⏳ Loading ALL 21 HALAL NGX... please wait 30 sec...")
        send(chat_id, get_full_ngx_text())
    elif text == "/ngx5":
        send(chat_id, "⏳ Loading NGX Top 5... please wait 10 sec...")
        out = "🇳🇬 NGX - TOP 5 (Trove) - HALAL ONLY:\n\n"
        for c in ["MTNN", "JAIZBANK", "BUAFOODS", "SEPLAT", "PRESCO"]:
            d = get_signal_data(c)
            if d:
                emoji = "🟢 BUY" if d["signal"] == "BUY" else "🔴 SELL" if d["signal"] == "SELL" else "🟡 HOLD"
                out += f"{c}: ₦{d['price']:,.2f} ({d['change']:+.2f}%) - {emoji}\n"
        out += "\nUse /signal MTNN\nUse /ngx for ALL 21 Halal NGX stocks"
        send(chat_id, out)
    elif text == "/ngxlist":
        msg = "📋 ALL NGX STOCKS IN BOT - HALAL ONLY (21):\n\n" + ", ".join(list(NGX_STOCKS.keys()))
        msg += "\n\nHaram + Doubtful REMOVED: Guinness, NB, Champion, DANGCEM, BUACEMENT, AIICO, Custodian, Riba Banks.\nCheck one: /signal MTNN or /check MTNN"
        send(chat_id, msg)
    elif text.startswith("/add"):
        try:
            parts = text.replace("@", " ").split()
            coin = parts[1].upper()
            qty = float(parts[2])
            entry = float(parts[3])
            if coin in HARAM_SET:
                send(chat_id, f"❌ Cannot add {coin} - BLOCKED HARAM/DOUBTFUL.")
                return
            PORTFOLIO.setdefault(chat_id, []).append({"coin": coin, "qty": qty, "entry": entry})
            unit = "₦" if coin in NGX_STOCKS else "$"
            send(chat_id, f"✅ Added to bag: {qty} x {coin} @ {unit}{entry:,.2f}\nTotal: {unit}{qty*entry:,.0f}\n\nCheck: /mybag")
        except:
            send(chat_id, "Use: /add MTNN 100 @ 796\nOr: /add BTC 0.01 @ 95000")
    elif text == "/mybag" or text == "/bag" or text == "/portfolio":
        send(chat_id, get_mybag_text(chat_id))
    elif text.startswith("/remove"):
        try:
            coin = text.split()[1].upper()
            bag = PORTFOLIO.get(chat_id, [])
            new_bag = [x for x in bag if x["coin"] != coin]
            PORTFOLIO[chat_id] = new_bag
            send(chat_id, f"🗑️ Removed {coin} from bag.\nCheck: /mybag")
        except:
            send(chat_id, "Use: /remove MTNN")
    elif text == "/clearbag" or text == "/clearportfolio":
        PORTFOLIO[chat_id] = []
        send(chat_id, "🗑️ Bag cleared.")
    elif text == "/briefing" or text == "/morning" or text == "/daily":
        daily_users.add(chat_id)
        send(chat_id, "⏳ Loading morning briefing...")
        send(chat_id, get_morning_briefing())
        send(chat_id, "✅ You are subscribed! I will send this auto every Mon-Fri 8:30am before NGX opens.")
    elif text == "/unsubscribe" or text == "/stopdaily":
        if chat_id in daily_users:
            daily_users.remove(chat_id)
        send(chat_id, "✅ Daily briefing stopped. Send /briefing to start again.")
    elif text == "/earnings":
        send(chat_id, get_earnings_text())
    elif text.startswith("/earnings"):
        try:
            coin = text.split()[1].upper()
            if coin in NGX_EARNINGS:
                send(chat_id, f"📅 {coin} - Earnings: {NGX_EARNINGS[coin]}\n\n⚠️ Don't buy 1 day before results. Wait for results, then trade on real numbers.")
            else:
                send(chat_id, f"No earnings date for {coin}. Use /earnings for all NGX.")
        except:
            send(chat_id, get_earnings_text())
    elif text == "/whale":
        daily_users.add(chat_id)
        send(chat_id, "🐋 Checking whales... 10 sec...")
        check_whale_once()
        send(chat_id, "✅ Whale check done. If BTC moved +2% in 1h or NGX moved +5% today, you would have got an alert.\nYou are subscribed - I will auto-ping you every 15 mins when a whale moves.")
    elif text.startswith("/feesaver") or text.startswith("/feecalc") or text.startswith("/fee"):
        try:
            parts = text.split()
            coin = parts[1].upper() if len(parts) > 1 else "MTNN"
            amt = float(parts[2]) if len(parts) > 2 else 10000
            send(chat_id, get_feesaver_text(coin, amt))
        except:
            send(chat_id, "Use: /feesaver MTNN 10000\nOr: /feesaver SEPLAT 50000")
    elif text == "/dividend" or text == "/dividends" or text == "/div":
        send(chat_id, get_dividend_text())
    elif text == "/dividendbag" or text == "/divbag" or text == "/mydividend":
        send(chat_id, get_dividendbag_text(chat_id))
    elif text.startswith("/dividend"):
        try:
            parts = text.split()
            coin = parts[1].upper()
            qty = float(parts[2]) if len(parts) > 2 else 100
            if coin in HARAM_SET:
                send(chat_id, f"❌ {coin} is BLOCKED - {HARAM_REASON.get(coin,'Haram/Doubtful')}")
            else:
                send(chat_id, get_dividend_one_text(coin, qty))
        except:
            send(chat_id, "Use: /dividend PRESCO 100")
    elif text.startswith("/why"):
        try:
            coin = text.split()[1].upper()
            if coin in HARAM_SET:
                send(chat_id, f"❌ {coin} is BLOCKED - {HARAM_REASON.get(coin,'Haram/Doubtful')}")
            else:
                send(chat_id, get_why_text(coin))
        except:
            send(chat_id, "Use: /why MTNN or /why BTC")
    elif text == "/help":
        send(chat_id, "🕌 HALAL BOT - CLEAN VERSION\n\n/price BTC - Price\n/signal MTNN - Signal\n/ngx - All 21 Halal NGX\n/halal MTNN - Halal Check\n/check MTNN - Full Halal Check\n/halal list - All Halal List\n/mybag - Your Portfolio\n/dividend - Dividend Hunter\n/why MTNN - Why Did It Move?\n/goldnaira - Gold in Naira\n/prayer - Prayer Times\n/briefing - Morning Briefing\n\n❌ Guinness, Alcohol, Riba Banks, Meme, Privacy - All BLOCKED")
    else:
        # Unknown - try as symbol
        coin = text.replace("/", "").upper().split()[0]
        if coin in HARAM_SET:
            send(chat_id, f"❌ {coin} is BLOCKED - {HARAM_REASON.get(coin,'Haram/Doubtful')}")
        elif coin in HALAL_COINS or coin in NGX_STOCKS:
            if coin in NGX_STOCKS:
                send(chat_id, get_ngx_signal_text(coin))
            else:
                send(chat_id, get_signal(coin))
        else:
            send(chat_id, "Unknown command. Try /help or /signal BTC or /signal MTNN")

@app.route("/webhook", methods=["POST"])
def webhook():
    try:
        from flask import request
        data = request.get_json(force=True)
        if "message" in data:
            msg = data["message"]
            chat_id = msg["chat"]["id"]
            text = msg.get("text", "")
            if text:
                handle(text, chat_id)
        return "OK", 200
    except Exception as e:
        print("WEBHOOK FAIL", e)
        return "OK", 200

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
