"""Zerodha equity trade charges in INR. Rates live in config/charges.json (unverified snapshot)."""
from .common import load_json


def charges(side, price, qty, product="CNC", exchange="NSE", cfg=None):
    c = cfg or load_json("config/charges.json")
    p = c[product.lower()]
    turnover = price * qty
    brokerage = turnover * p["brokerage_pct"] / 100
    if p["brokerage_cap"]:
        brokerage = min(brokerage, p["brokerage_cap"])
    buy = side.upper() == "BUY"
    stt = turnover * (p["stt_buy_pct"] if buy else p["stt_sell_pct"]) / 100
    stamp = turnover * p["stamp_buy_pct"] / 100 if buy else 0.0
    exch = turnover * c["exchange_txn_pct"][exchange] / 100
    sebi = turnover * c["sebi_pct"] / 100
    gst = (brokerage + exch + sebi) * c["gst_pct"] / 100
    dp = c["dp_charge_per_scrip_sell"] if (not buy and product.upper() == "CNC") else 0.0
    parts = {"brokerage": brokerage, "stt": stt, "stamp": stamp, "exchange": exch,
             "sebi": sebi, "gst": gst, "dp": dp}
    parts = {k: round(v, 2) for k, v in parts.items()}
    parts["total"] = round(sum(parts.values()), 2)
    return parts


def round_trip(entry, exit_, qty, product="CNC", exchange="NSE", cfg=None):
    b = charges("BUY", entry, qty, product, exchange, cfg)["total"]
    s = charges("SELL", exit_, qty, product, exchange, cfg)["total"]
    gross = (exit_ - entry) * qty
    return {"buy_charges": b, "sell_charges": s, "charges": round(b + s, 2),
            "gross_pnl": round(gross, 2), "net_pnl": round(gross - b - s, 2)}
