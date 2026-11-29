import datetime as dt
import unittest

from in_trader import costs, kite, risk, sessions
from in_trader.common import config, fmt_inr

IST = sessions.IST
CFG = dict(config(), blocked=["BADCO"], max_position_pct=15, cash_buffer_pct=10)
MON = lambda h, m: dt.datetime(2026, 10, 19, h, m, tzinfo=IST)  # a Monday
ORDER = {"exchange": "NSE", "tradingsymbol": "RELIANCE", "transaction_type": "BUY", "quantity": 10,
         "product": "CNC", "order_type": "LIMIT", "price": 1400.05}


class Inr(unittest.TestCase):
    def test_format(self):
        self.assertEqual(fmt_inr(1234567.5), "₹12,34,567.50")
        self.assertEqual(fmt_inr(999), "₹999.00")
        self.assertEqual(fmt_inr(-100000), "-₹1,00,000.00")

    def test_cnc_charges(self):
        b = costs.charges("BUY", 1000, 100, "CNC", "NSE")  # turnover 1,00,000
        self.assertEqual(b["brokerage"], 0)
        self.assertEqual(b["stt"], 100.0)
        self.assertEqual(b["stamp"], 15.0)
        self.assertEqual(b["dp"], 0)
        s = costs.charges("SELL", 1000, 100, "CNC", "NSE")
        self.assertEqual(s["stt"], 100.0)
        self.assertEqual(s["dp"], 15.34)
        self.assertEqual(s["stamp"], 0)

    def test_mis_brokerage_cap(self):
        self.assertEqual(costs.charges("BUY", 5000, 100, "MIS")["brokerage"], 20.0)  # 0.03% = 150 -> cap 20
        self.assertEqual(costs.charges("BUY", 1000, 10, "MIS")["brokerage"], 3.0)

    def test_round_trip_net(self):
        r = costs.round_trip(1000, 1100, 100)
        self.assertEqual(r["gross_pnl"], 10000)
        self.assertLess(r["net_pnl"], r["gross_pnl"])


class Sessions(unittest.TestCase):
    def test_hours(self):
        self.assertEqual(sessions.session(MON(9, 5)), "pre_open")
        self.assertEqual(sessions.session(MON(9, 15)), "normal")
        self.assertEqual(sessions.session(MON(15, 29)), "normal")
        self.assertEqual(sessions.session(MON(15, 30)), "closed")
        self.assertEqual(sessions.session(MON(8, 59)), "closed")

    def test_weekend_and_utc_input(self):
        sat = dt.datetime(2026, 10, 24, 10, 0, tzinfo=IST)
        self.assertEqual(sessions.session(sat), "closed")
        utc = dt.datetime(2026, 10, 19, 4, 0, tzinfo=dt.timezone.utc)  # 09:30 IST
        self.assertEqual(sessions.session(utc), "normal")

    def test_next_open_skips_weekend(self):
        fri_eve = dt.datetime(2026, 10, 23, 16, 0, tzinfo=IST)
        self.assertEqual(sessions.next_open(fri_eve).date(), dt.date(2026, 10, 26))


class Risk(unittest.TestCase):
    def chk(self, **kw):
        o = dict(ORDER, **{k: v for k, v in kw.items() if k in ORDER})
        extra = {k: v for k, v in kw.items() if k not in ORDER}
        return risk.check_order(o, CFG, extra.get("holdings"), extra.get("cash", 500000),
                                extra.get("capital", 500000), extra.get("orders_today", 0), MON(10, 0))

    def test_pass_and_never_submittable(self):
        r = self.chk()
        self.assertEqual(r["verdict"], "PASS", r["reasons"])
        self.assertFalse(r["submit_allowed"])

    def test_quantity_limits(self):
        for q in (0, -1, 1.5, True):
            self.assertEqual(self.chk(quantity=q)["verdict"], "BLOCK", q)
        self.assertEqual(self.chk(quantity=5001, price=10.0)["verdict"], "BLOCK")

    def test_value_limits(self):
        self.assertEqual(self.chk(quantity=100, price=2000.0)["verdict"], "BLOCK")  # 2L > max order 1L
        self.assertEqual(self.chk(quantity=1, price=100.0)["verdict"], "BLOCK")     # under min

    def test_position_and_cash_buffer(self):
        self.assertEqual(self.chk(quantity=50, price=2000.0)["verdict"], "BLOCK")  # 1L = 20% > 15%
        r = self.chk(quantity=10, price=1400.05, cash=60000)  # cash after < 10% of 5L
        self.assertTrue(any("cash buffer" in x for x in r["reasons"]))

    def test_existing_holding_counts(self):
        r = self.chk(holdings={"RELIANCE": 50})  # 50*1400 + 14000 > 15% of 5L
        self.assertTrue(any("max_position_pct" in x for x in r["reasons"]))

    def test_tick_market_product_symbol(self):
        self.assertEqual(self.chk(price=1400.03)["verdict"], "BLOCK")
        self.assertEqual(self.chk(order_type="MARKET")["verdict"], "BLOCK")
        self.assertEqual(self.chk(product="MIS")["verdict"], "BLOCK")
        self.assertEqual(self.chk(tradingsymbol="NSE:RELIANCE")["verdict"], "BLOCK")
        self.assertEqual(self.chk(tradingsymbol="BADCO")["verdict"], "BLOCK")
        self.assertEqual(self.chk(exchange="NYSE")["verdict"], "BLOCK")

    def test_short_and_daily_limit(self):
        self.assertEqual(self.chk(transaction_type="SELL")["verdict"], "BLOCK")
        self.assertEqual(self.chk(transaction_type="SELL", holdings={"RELIANCE": 10})["verdict"], "PASS")
        self.assertEqual(self.chk(orders_today=5)["verdict"], "BLOCK")

    def test_closed_market_warns(self):
        r = risk.check_order(ORDER, CFG, None, 500000, 500000, 0, MON(20, 0))
        self.assertTrue(any("session is closed" in w for w in r["warnings"]))

    def test_sizing(self):
        s = risk.size_position(1000, 950, 500000, CFG)  # risk 5000/50=100 sh; cap 75000/1000=75
        self.assertEqual((s["qty"], s["binding"]), (75, "position_cap"))
        s = risk.size_position(100, 98, 500000, CFG)  # risk 2500 sh; pos cap 750; order cap 1000 -> 750
        self.assertEqual(s["qty"], 750)
        s = risk.size_position(1000, 950, 500000, CFG, available_cash=60000)  # 10k above buffer
        self.assertEqual((s["qty"], s["binding"]), (9, "cash"))
        self.assertEqual(risk.size_position(1000, 950, 500000, CFG, available_cash=50000)["qty"], 0)
        with self.assertRaises(ValueError):
            risk.size_position(100, 105, 1000, CFG)


class Kite(unittest.TestCase):
    def test_normalise(self):
        h = {"data": [{"tradingsymbol": "infy", "quantity": 10, "t1_quantity": 2, "last_price": 1500.0}]}
        m = {"equity": {"available": {"live_balance": 50000.0}}}
        s = kite.normalise(h, m)
        self.assertEqual(s["holdings"], {"INFY": 12})
        self.assertEqual(s["capital"], 68000.0)
        self.assertEqual(s["source"], "kite_mcp_read_only")


class NoLiveOrders(unittest.TestCase):
    def test_no_order_placement_code(self):
        import pathlib
        for p in pathlib.Path("in_trader").glob("*.py"):
            txt = p.read_text()
            self.assertNotIn("requests", txt)
            self.assertNotIn("urllib", txt)
            self.assertNotIn("kiteconnect", txt)
        self.assertFalse(config()["live_trading_enabled"])


if __name__ == "__main__":
    unittest.main()
