---
name: in-daily
description: >-
  Standard daily routine for this folder (NSE/BSE via Zerodha Kite, read-only): clock, login check, account,
  market snapshot, watchlist status against live prices, fresh scan, ranked proposals with entry/stop/targets
  and worst-case loss, then a proposed ticket. Use for "what should I buy", "status", "scan", "today", "plan".
---

# in-daily (read-only; never places orders)

Follow CLAUDE.md hard rules. Run from the project root with `export IN_CONFIG=config/in_config.intraday.json`.

1. **Clock**: `python3 -m in_trader.cli clock`. Closed market -> say so, use last close, label plans "for next session". Warn if after 14:00 (no new entries).
2. **Connection**: call Kite `get_margins`. On "log in": call `login`, show warning + link, stop until the user confirms. Report cash/live_balance; if 0, say nothing can be traded.
3. **Journal**: `python3 -m in_trader.cli journal today`. If it says STOP TRADING TODAY, stop and say so.
4. **Market**: `get_ohlc` for NIFTY 50, NIFTY BANK, NIFTY IT, INDIA VIX and the watchlist. Report breadth (% moves, near high/low).
5. **Watchlist**: save the `get_ltp`/`get_ohlc` result to trader/state/prices.json, then `python3 -m in_trader.cli watch --prices trader/state/prices.json`.
   STALE means levels are from an earlier day: re-validate with `get_historical_data` (day + 15minute) before use, update config/watchlist.json (`as_of` = today).
6. **Scan** (only if no usable setup): `get_ohlc` on mid/small caps the user wants (not index heavyweights unless asked); candidates = holding above support, closing near highs, or support retests. Check `search_instruments` for circuit limits and tick size. Read 15-minute candles for finalists.
7. **Proposal per stock**: price, trigger, entry, stop, T1, T2, qty, net P&L at stop/T1/T2 (`cost`), exposure vs margin, what was not checked. Max one live idea at a time. If nothing qualifies, say "no trade today".
8. **Ticket**: write order.json (include `"stop"`), run `check order.json --write-ticket`. PASS = within limits only. Remind: place manually in Kite, set stop immediately, close by 14:30, then `journal add`.
9. Update config/watchlist.json with any new levels. Remind the user Kite watchlists are manual (`watch --export-kite`).
