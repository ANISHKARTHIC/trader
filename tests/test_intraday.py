import datetime as dt
import os
import tempfile
import unittest

from in_trader import risk, watchlist
from in_trader.common import load_json

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
CFG = load_json("config/in_config.intraday.json")
T = lambda h, m: dt.datetime(2026, 10, 21, h, m, tzinfo=IST)  # a Wednesday
SB = {"exchange": "NSE", "tradingsymbol": "SOUTHBANK", "transaction_type": "BUY", "quantity": 85,
      "product": "MIS", "order_type": "LIMIT", "price": 55.10, "stop": 54.70}


def chk(o=None, ts=T(10, 30), **kw):
    kw.setdefault("cash", 1000.0)
    kw.setdefault("capital", 1000.0)
    return risk.check_order(dict(SB, **(o or {})), CFG, ts=ts, **kw)


class Intraday(unittest.TestCase):
    def test_southbank_plan_passes(self):
        r = chk()
        self.assertEqual(r["verdict"], "PASS", r["reasons"])
        self.assertFalse(r["submit_allowed"])

    def test_mis_margin_not_full_value(self):  # 4,684 exposure fits Rs1,000 only via 5x margin
        r = chk(cash=500.0)
        self.assertTrue(any("cash buffer" in x for x in r["reasons"]))

    def test_stop_required_and_valid(self):
        self.assertEqual(chk({"stop": None})["verdict"], "BLOCK")
        self.assertEqual(chk({"stop": 56.0})["verdict"], "BLOCK")

    def test_worst_case_loss_cap(self):
        r = chk({"stop": 53.5})  # (55.10-53.5)*85 = 136 > 45
        self.assertTrue(any("worst-case loss" in x for x in r["reasons"]))

    def test_no_entry_after_cutoff(self):
        self.assertEqual(chk(ts=T(14, 0))["verdict"], "BLOCK")
        self.assertEqual(chk(ts=T(13, 59))["verdict"], "PASS")

    def test_tick_override(self):
        self.assertEqual(chk({"price": 55.11})["verdict"], "PASS")      # SOUTHBANK tick 0.01
        r = chk({"tradingsymbol": "RELIANCE", "price": 1222.03, "quantity": 4, "stop": 1212.8})
        self.assertTrue(any("tick" in x for x in r["reasons"]))          # default tick 0.05

    def test_daily_loss_limit(self):
        self.assertEqual(chk(day_loss=50.0)["verdict"], "BLOCK")
        self.assertEqual(chk(day_loss=49.0)["verdict"], "PASS")

    def test_position_limit_uses_margin(self):
        r = chk({"quantity": 500, "price": 55.0, "stop": 54.99})  # 27,500 value: over max order
        self.assertEqual(r["verdict"], "BLOCK")


class Watch(unittest.TestCase):
    W = {"as_of": "2026-10-21", "stocks": [
        {"symbol": "IOB", "entry": 30.15, "stop": 29.85, "t1": 31.0, "t2": 31.45, "trigger": "x", "avoid": False},
        {"symbol": "NBCC", "entry": 0, "stop": 0, "t1": 0, "t2": 0, "trigger": "no base", "avoid": True}]}

    def st(self, px, today="2026-10-21"):
        return {r[0]: r[2] for r in watchlist.status({"IOB": px, "NBCC": 70.0}, self.W, today)}

    def test_states(self):
        self.assertEqual(self.st(30.20)["IOB"], "IN_ENTRY_ZONE")
        self.assertEqual(self.st(30.50)["IOB"], "WAIT")
        self.assertEqual(self.st(29.80)["IOB"], "INVALIDATED")
        self.assertEqual(self.st(31.20)["IOB"], "MISSED")
        self.assertEqual(self.st(30.50)["NBCC"], "AVOID")

    def test_stale_levels_next_day(self):
        self.assertEqual(self.st(30.20, "2026-10-22")["IOB"], "STALE")

    def test_parse_kite_ltp(self):
        self.assertEqual(watchlist.parse_prices({"NSE:IOB": {"last_price": 30.2, "instrument_token": 1}}), {"IOB": 30.2})

    def test_journal_and_day_loss(self):
        p = os.path.join(tempfile.mkdtemp(), "j.json")
        watchlist.journal_add("IOB", 120, 30.15, 29.85, path=p, date="2026-10-21")
        self.assertGreater(watchlist.day_loss("2026-10-21", p), 30)
        self.assertEqual(watchlist.day_loss("2026-10-22", p), 0)


class Files(unittest.TestCase):
    def test_live_trading_stays_off(self):
        for f in ("in_config.json", "in_config.small.json", "in_config.intraday.json"):
            self.assertFalse(load_json("config/" + f)["live_trading_enabled"], f)

    def test_watchlist_levels_are_sane(self):
        for s in load_json("config/watchlist.json")["stocks"]:
            if not s["avoid"]:
                self.assertTrue(0 < s["stop"] < s["entry"] < s["t1"] < s["t2"], s["symbol"])


if __name__ == "__main__":
    unittest.main()
