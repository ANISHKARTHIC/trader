"""Proposed order ticket. Writes a file only; there is no code path that calls place_order."""
import datetime as dt
import json
import os

from .common import ROOT, fmt_inr


def make_ticket(order, check, costs=None):
    t = {"status": "PROPOSED_NOT_SUBMITTED", "created": dt.datetime.now().isoformat(timespec="seconds"),
         "kite_place_order_args_DO_NOT_SEND": {**order, "variety": "regular"},
         "risk": check, "est_charges": costs,
         "approval": "Live placement is disabled. Needs separate written approval process."}
    return t


def render(t):
    o = t["kite_place_order_args_DO_NOT_SEND"]
    val = o["quantity"] * (o.get("price") or 0)
    lines = ["%s %d x %s:%s @ %s (%s, %s) = %s" % (o["transaction_type"], o["quantity"], o["exchange"],
             o["tradingsymbol"], o.get("price"), o["order_type"], o["product"], fmt_inr(val)),
             "Risk: %s" % t["risk"]["verdict"]]
    lines += ["  - " + r for r in t["risk"]["reasons"]] + ["  ! " + w for w in t["risk"]["warnings"]]
    lines.append("STATUS: NOT SUBMITTED. Place manually in Kite after your own review.")
    return "\n".join(lines)


def save(t):
    d = os.path.join(ROOT, "trader", "state")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "ticket-%s.json" % dt.datetime.now().strftime("%Y%m%d-%H%M%S"))
    with open(p, "w") as f:
        json.dump(t, f, indent=2)
    return p
