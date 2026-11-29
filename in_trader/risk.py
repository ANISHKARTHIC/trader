"""Position sizing and pre-trade risk checks in INR. Pure functions; nothing is sent anywhere."""
import math
import re

from . import sessions
from .costs import charges

SYMBOL = re.compile(r"^[A-Z0-9&\-]{1,20}$")


def size_position(entry, stop, capital, cfg, available_cash=None):
    """Risk-based quantity: risk_per_trade_pct of capital over (entry - stop), clipped by
    max position, max order value, max qty, and available cash. Long only."""
    if not (entry > 0 and 0 < stop < entry):
        raise ValueError("long setup needs 0 < stop < entry")
    risk_inr = capital * cfg["risk_per_trade_pct"] / 100
    limits = {
        "risk": risk_inr / (entry - stop),
        "position_cap": capital * cfg["max_position_pct"] / 100 / entry,
        "order_cap": cfg["max_order_inr"] / entry,
        "qty_cap": cfg["max_qty_per_order"],
    }
    if available_cash is not None:
        usable = max(available_cash - capital * cfg["cash_buffer_pct"] / 100, 0)
        limits["cash"] = usable / (entry * 1.01)
    binding = min(limits, key=limits.get)
    qty = max(int(math.floor(limits[binding])), 0)
    return {"qty": qty, "binding": binding, "value": round(qty * entry, 2),
            "risk_inr": round(qty * (entry - stop), 2), "limits": {k: round(v, 2) for k, v in limits.items()}}


def check_order(o, cfg, holdings=None, cash=None, capital=None, orders_today=0, ts=None, day_loss=0.0):
    """Return {'verdict': PASS|BLOCK, 'reasons': [...], 'warnings': [...], 'submit_allowed': False}.
    submit_allowed is always False: this layer never authorises live placement."""
    holdings = holdings or {}
    reasons, warns = [], []
    sym = str(o.get("tradingsymbol", "")).upper()
    ex = str(o.get("exchange", "")).upper()
    side = str(o.get("transaction_type", "")).upper()
    prod = str(o.get("product", "")).upper()
    typ = str(o.get("order_type", "")).upper()
    qty, price = o.get("quantity"), o.get("price")
    lev = float(cfg.get("mis_leverage", 1)) if prod == "MIS" else 1.0
    tick = cfg.get("tick_overrides", {}).get(sym, cfg["tick_size"])

    if ex not in cfg["exchanges"]:
        reasons.append("exchange %r not in %s" % (ex, cfg["exchanges"]))
    if not SYMBOL.match(sym):
        reasons.append("bad tradingsymbol %r (use bare NSE/BSE symbol, e.g. RELIANCE)" % sym)
    if sym in [b.upper() for b in cfg["blocked"]]:
        reasons.append("%s is on the blocked list" % sym)
    if side not in ("BUY", "SELL"):
        reasons.append("transaction_type must be BUY or SELL")
    if prod not in [p.upper() for p in cfg["allowed_products"]]:
        reasons.append("product %r not allowed (allowed: %s)" % (prod, cfg["allowed_products"]))
    if typ == "MARKET" and not cfg["allow_market_orders"]:
        reasons.append("MARKET orders disabled; use LIMIT")
    elif typ not in ("MARKET", "LIMIT"):
        reasons.append("order_type must be LIMIT or MARKET")
    if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
        reasons.append("quantity must be a positive whole number")
        qty = None
    elif qty > cfg["max_qty_per_order"]:
        reasons.append("quantity %d over max_qty_per_order %d" % (qty, cfg["max_qty_per_order"]))
    if typ == "LIMIT":
        if not isinstance(price, (int, float)) or price <= 0:
            reasons.append("LIMIT order needs a positive price")
            price = None
        elif abs(round(price / tick) * tick - price) > 1e-6:
            reasons.append("price %s not a multiple of tick %s" % (price, tick))
    elif price is None:
        reasons.append("price required to value the order (pass last price)")
    if cfg.get("max_daily_loss_inr") and day_loss >= cfg["max_daily_loss_inr"]:
        reasons.append("daily loss limit %s reached (lost %.0f): stop trading today" % (cfg["max_daily_loss_inr"], day_loss))
    if orders_today >= cfg["max_orders_per_day"]:
        reasons.append("daily order limit %d reached" % cfg["max_orders_per_day"])

    if qty and isinstance(price, (int, float)) and price > 0:
        value = qty * price
        if value > cfg["max_order_inr"]:
            reasons.append("order value %.0f over max_order_inr %d" % (value, cfg["max_order_inr"]))
        if value < cfg["min_order_inr"]:
            reasons.append("order value %.0f under min_order_inr %d" % (value, cfg["min_order_inr"]))
        if side == "BUY" and capital:
            held = holdings.get(sym, 0) * price
            if (held + value / lev) / capital * 100 > cfg["max_position_pct"] + 1e-9:
                reasons.append("position would exceed max_position_pct %s%%" % cfg["max_position_pct"])
            if cash is not None:
                need = value / lev + charges("BUY", price, qty, prod or "CNC", ex if ex in ("NSE", "BSE") else "NSE")["total"]
                if cash - need < capital * cfg["cash_buffer_pct"] / 100 - 1e-9:
                    reasons.append("would breach cash buffer %s%% (cash %.0f, need %.0f)" % (cfg["cash_buffer_pct"], cash, need))
        if side == "SELL" and not cfg["allow_short"] and qty > holdings.get(sym, 0):
            reasons.append("sell %d exceeds holding %d (short selling disabled)" % (qty, holdings.get(sym, 0)))

    if prod == "MIS" and side == "BUY":
        stop = o.get("stop")
        if cfg.get("require_stop_for_mis") and not (isinstance(stop, (int, float)) and isinstance(price, (int, float)) and 0 < stop < price):
            reasons.append("MIS buy needs a 'stop' below the entry price")
        elif cfg.get("max_loss_per_trade_inr") and qty and isinstance(price, (int, float)):
            loss = (price - stop) * qty + charges("BUY", price, qty, "MIS", ex if ex in ("NSE", "BSE") else "NSE")["total"] \
                + charges("SELL", stop, qty, "MIS", ex if ex in ("NSE", "BSE") else "NSE")["total"]
            if loss > cfg["max_loss_per_trade_inr"] + 1e-9:
                reasons.append("worst-case loss %.0f over max_loss_per_trade_inr %s" % (loss, cfg["max_loss_per_trade_inr"]))
        cutoff = cfg.get("no_entry_after_ist")
        when = (ts or sessions.now_ist()).astimezone(sessions.IST).time()
        if cutoff and when >= __import__("datetime").time(*map(int, cutoff.split(":"))):
            reasons.append("no new MIS entries after %s IST" % cutoff)
    s = sessions.session(ts)
    if s != "normal":
        warns.append("market session is %s (IST); order would queue or be an AMO" % s)
    if not sessions.holidays_verified():
        warns.append("NSE holiday list unverified")
    return {"verdict": "BLOCK" if reasons else "PASS", "reasons": reasons, "warnings": warns,
            "submit_allowed": False}
