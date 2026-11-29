---
name: in-research
description: >-
  India equity research pipeline for NSE/BSE via Zerodha Kite (read-only): market scan, stock analysis,
  news/catalyst review, entry/exit scenario, INR position sizing, risk checks, proposed order ticket
  (never submitted). Use for "research RELIANCE", "scan NSE", "size a trade", "order ticket", "Indian stocks".
argument-hint: "[symbol or scan criteria]"
---

# in-research (India, read-only)

Hard rules: never call Kite `place_order`, `modify_order`, `cancel_order`, or any `*_gtt_order` tool (denied in
`.claude/settings.json`). Never claim Kite is connected unless a Kite tool call in THIS session returned real data
(start with `get_profile`; if it fails, run `login`, give the user the link, and say "not connected"). Never print secrets.
Not investment advice; user reviews everything. Cite the source of every number (tool name, URL, filing).

Run from the project root. Symbols are bare (`RELIANCE`), exchange separate (`NSE`/`BSE`). Money in INR.

1. **Clock**: `python3 -m in_trader.cli clock` (IST session; holidays unverified until config/nse_holidays.json is filled).
2. **Scan**: Kite `search_instruments`, `get_ohlc`/`get_historical_data` (daily) for the watchlist; rank by trend, volume,
   relative strength vs NIFTY 50. Shortlist <=5.
3. **Analysis**: price/volume structure from candles; fundamentals from NSE/BSE filings, company results, screener-style
   sources the user trusts. Mark each data point's source and date. No US EDGAR data.
4. **News/catalysts**: web search for the symbol (NSE/BSE announcements, results dates, board meetings, bulk/block deals,
   SEBI/RBI actions, F&O ban list, corporate actions). List date, source, impact, and uncertainty.
5. **Scenario**: entry, stop, target(s), invalidation, time horizon. Long CNC only by default.
   `python3 -m in_trader.cli cost <entry> <exit> <qty>` for round-trip charges and net P&L.
6. **Portfolio**: Kite `get_holdings`, `get_margins`, `get_positions` -> save JSON to `trader/state/` ->
   `python3 -m in_trader.cli snapshot <holdings.json> <margins.json> [--positions p.json]` writes `trader/portfolio.json`.
7. **Sizing**: `python3 -m in_trader.cli size <entry> <stop> [--capital N] [--cash N]`.
8. **Risk + ticket**: write the order as JSON (`exchange, tradingsymbol, transaction_type, quantity, product, order_type, price`),
   then `python3 -m in_trader.cli check order.json --portfolio trader/portfolio.json --write-ticket`.
   A PASS only means "within limits". The ticket is `PROPOSED_NOT_SUBMITTED`; the user places it manually in Kite.

Limits: config/in_config.json. Charges: config/charges.json (unverified; check zerodha.com/charge-list).
Live trading needs a separate, explicit written approval process that does not exist yet.
