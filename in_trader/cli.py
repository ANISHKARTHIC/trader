"""python3 -m in_trader.cli {clock|cost|size|check|ticket|snapshot} ..."""
import argparse
import json
import sys

from . import kite, risk, sessions, ticket, watchlist
from .common import config, fmt_inr
from .costs import charges, round_trip


def main(argv=None):
    ap = argparse.ArgumentParser(prog="in_trader")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("clock")
    c = sub.add_parser("cost"); c.add_argument("entry", type=float); c.add_argument("exit", type=float)
    c.add_argument("qty", type=int); c.add_argument("--product", default="CNC")
    s = sub.add_parser("size"); s.add_argument("entry", type=float); s.add_argument("stop", type=float)
    s.add_argument("--capital", type=float); s.add_argument("--cash", type=float)
    k = sub.add_parser("check"); k.add_argument("order_json")
    k.add_argument("--portfolio"); k.add_argument("--write-ticket", action="store_true")
    n = sub.add_parser("snapshot"); n.add_argument("holdings"); n.add_argument("margins")
    n.add_argument("--positions"); n.add_argument("--out", default="trader/portfolio.json")
    w = sub.add_parser("watch"); w.add_argument("--prices", help="JSON saved from Kite get_ltp/get_ohlc")
    w.add_argument("--set", nargs="*", default=[], help="SYMBOL=price")
    w.add_argument("--export-kite", action="store_true")
    j = sub.add_parser("journal"); j.add_argument("action", choices=["add", "today"])
    j.add_argument("--symbol"); j.add_argument("--qty", type=int); j.add_argument("--entry", type=float)
    j.add_argument("--exit", type=float); j.add_argument("--product", default="MIS"); j.add_argument("--note", default="")
    a = ap.parse_args(argv)
    cfg = config()

    if a.cmd == "clock":
        t = sessions.now_ist()
        print("IST %s | session=%s | next_open=%s | holidays_verified=%s" %
              (t.strftime("%Y-%m-%d %H:%M"), sessions.session(t), sessions.next_open(t).isoformat(), sessions.holidays_verified()))
    elif a.cmd == "cost":
        r = round_trip(a.entry, a.exit, a.qty, a.product)
        print(json.dumps(r, indent=2), "\nnet", fmt_inr(r["net_pnl"]))
    elif a.cmd == "size":
        cap = a.capital or cfg["capital_inr"]
        if not cap:
            sys.exit("give --capital or set capital_inr")
        print(json.dumps(risk.size_position(a.entry, a.stop, cap, cfg, a.cash), indent=2))
    elif a.cmd == "check":
        o = json.load(open(a.order_json))
        p = json.load(open(a.portfolio)) if a.portfolio else {}
        res = risk.check_order(o, cfg, p.get("holdings"), p.get("cash"), p.get("capital") or cfg["capital_inr"],
                               day_loss=watchlist.day_loss())
        costs = charges(o["transaction_type"], o.get("price") or 0, o["quantity"], o.get("product", "CNC"), o.get("exchange", "NSE")) \
            if res["verdict"] == "PASS" else None
        t = ticket.make_ticket(o, res, costs)
        print(ticket.render(t))
        if a.write_ticket:
            print("saved", ticket.save(t))
        return 0 if res["verdict"] == "PASS" else 1
    elif a.cmd == "watch":
        if a.export_kite:
            print("Add by hand in Kite (no API for watchlists):", ", ".join("NSE:" + s["symbol"] for s in watchlist.load_json("config/watchlist.json")["stocks"] if not s.get("avoid")))
            return 0
        prices = watchlist.parse_prices(json.load(open(a.prices))) if a.prices else {}
        prices.update({k: float(v) for k, v in (x.split("=") for x in a.set)})
        for sym, px, st, msg in watchlist.status(prices):
            print("%-11s %8s  %-13s %s" % (sym, px if px is not None else "-", st, msg))
    elif a.cmd == "journal":
        if a.action == "add":
            print(json.dumps(watchlist.journal_add(a.symbol, a.qty, a.entry, a.exit, a.product, a.note), indent=2))
        dl = watchlist.day_loss()
        print("today's realised loss: %s | limit %s%s" % (fmt_inr(dl), fmt_inr(cfg.get("max_daily_loss_inr", 0)),
              " -> STOP TRADING TODAY" if cfg.get("max_daily_loss_inr") and dl >= cfg["max_daily_loss_inr"] else ""))
    elif a.cmd == "snapshot":
        snap = kite.from_files(a.holdings, a.margins, a.positions)
        json.dump(snap, open(a.out, "w"), indent=2)
        print("wrote %s (capital %s, %d holdings)" % (a.out, fmt_inr(snap["capital"]), len(snap["holdings"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
