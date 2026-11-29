"""Normalise Kite MCP read-only output (get_holdings / get_margins / get_positions) that Claude
saved to a JSON file. This module never talks to Kite; connection state is only what the file proves."""
import datetime as dt
import json


def _unwrap(x):
    return x.get("data", x) if isinstance(x, dict) and "data" in x else x


def normalise(holdings, margins, positions=None, fetched_at=None):
    holdings = _unwrap(holdings) or []
    margins = _unwrap(margins) or {}
    eq = margins.get("equity", margins)
    cash = (eq.get("available") or {}).get("live_balance", (eq.get("available") or {}).get("cash"))
    held = {}
    for h in holdings:
        key = h["tradingsymbol"].upper()
        held[key] = held.get(key, 0) + int(h.get("quantity", 0)) + int(h.get("t1_quantity", 0))
    value = sum(float(h.get("last_price", 0)) * (int(h.get("quantity", 0)) + int(h.get("t1_quantity", 0))) for h in holdings)
    pos = _unwrap(positions) or {}
    return {"source": "kite_mcp_read_only", "fetched_at": fetched_at or dt.datetime.now().isoformat(),
            "cash": cash, "holdings_value": round(value, 2), "capital": round((cash or 0) + value, 2),
            "holdings": held, "open_positions": [p for p in pos.get("net", []) if p.get("quantity")]}


def from_files(h_path, m_path, p_path=None):
    ld = lambda p: json.load(open(p)) if p else None
    return normalise(ld(h_path), ld(m_path), ld(p_path))
