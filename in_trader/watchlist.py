"""Rule-based status of the saved watchlist against live prices, plus a trade journal.
Reads prices saved from Kite (get_ltp/get_ohlc JSON) or given as SYMBOL=price. Never places orders."""
import datetime as dt
import json
import os

from .common import ROOT, load_json
from .costs import round_trip

ZONE = 0.003  # within 0.3% above entry counts as "in the entry zone"


def evaluate(item, price, today=None):
    today = today or dt.date.today().isoformat()
    if item.get("avoid"):
        return "AVOID", item["trigger"]
    if price is None:
        return "NO_PRICE", "fetch a quote"
    e, s, t1 = item["entry"], item["stop"], item["t1"]
    if price <= s:
        return "INVALIDATED", "price %.2f at/below stop %.2f: skip" % (price, s)
    if price >= t1:
        return "MISSED", "price %.2f already at/above T1 %.2f: do not chase" % (price, t1)
    if price <= e * (1 + ZONE):
        return "IN_ENTRY_ZONE", "needs a 5-min close back above %.2f before buying" % e
    return "WAIT", "%.1f%% above entry %.2f" % ((price / e - 1) * 100, e)


def status(prices, wl=None, today=None):
    wl = wl or load_json("config/watchlist.json")
    today = today or dt.date.today().isoformat()
    stale = wl["as_of"] != today
    rows = []
    for it in wl["stocks"]:
        st, msg = evaluate(it, prices.get(it["symbol"]), today)
        if stale and st not in ("AVOID", "NO_PRICE"):
            st, msg = "STALE", "levels are from %s: re-validate before use" % wl["as_of"]
        rows.append((it["symbol"], prices.get(it["symbol"]), st, msg))
    return rows


def parse_prices(obj):
    """Accept Kite get_ltp/get_ohlc JSON ({'NSE:X': {'last_price': n}}) or {'X': n}."""
    out = {}
    for k, v in obj.items():
        sym = k.split(":")[-1]
        out[sym] = v.get("last_price") if isinstance(v, dict) else float(v)
    return out


JOURNAL = os.path.join(ROOT, "trader", "state", "journal.json")


def _load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def journal_add(symbol, qty, entry, exit_, product="MIS", note="", date=None, path=None):
    r = round_trip(entry, exit_, qty, product)
    rec = {"date": date or dt.date.today().isoformat(), "symbol": symbol.upper(), "qty": qty, "entry": entry,
           "exit": exit_, "product": product, "net_pnl": r["net_pnl"], "charges": r["charges"], "note": note}
    path = path or JOURNAL
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = _load(path)
    data.append(rec)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    return rec


def day_loss(date=None, path=None):
    """Realised loss for the day as a positive number (0 when net positive)."""
    date = date or dt.date.today().isoformat()
    data = _load(path or JOURNAL)
    net = sum(r["net_pnl"] for r in data if r["date"] == date)
    return round(max(-net, 0.0), 2)
