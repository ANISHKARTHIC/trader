# Manual trading guide: ₹1,000, NSE, Zerodha (Claude researches, you place the order)

Not investment advice. Claude never places orders; you do, in the Kite app.

## 0. Status (checked 2026-10-21)
- Kite MCP connected and authenticated (read-only calls returned data).
- Account: cash ₹0, no holdings, no positions. **Add funds in Kite (Funds > Add) before any order.**
- Daily login: the Kite session expires; run `login` in Claude each day.

## 1. Reality of ₹1,000
Round-trip costs (CNC, buy + sell, includes STT, stamp, exchange fee, GST, ₹15.34 DP charge on sell):

| Symbol | Price (ltp) | Qty | Value | Round-trip charges | Break-even move |
|---|---|---|---|---|---|
| GOLDBEES | 118.12 | 8 | ₹944.96 | ₹17.44 | +1.85% |
| WIPRO | 189.23 | 5 | ₹946.15 | ₹17.46 | +1.85% |
| IOC | 130.65 | 7 | ₹914.55 | ₹17.38 | +1.90% |
| ONGC | 225.44 | 4 | ₹901.76 | ₹17.34 | +1.92% |
| TATASTEEL | 174.10 | 5 | ₹870.50 | ₹17.27 | +1.98% |
| NIFTYBEES | 261.81 | 3 | ₹785.43 | ₹17.08 | +2.17% |
| ITC | 264.00 | 3 | ₹792.00 | ₹17.08 | +2.16% |

(Prices are one snapshot; charges use config/charges.json, an unverified snapshot. Check zerodha.com/charge-list.)

Rules that follow:
1. Hold **one** position. Splitting ₹1,000 across stocks multiplies the ₹15.34 DP charge.
2. Do not trade in and out. Each round trip costs about 1.9%. Hold for weeks or months, and expect the fee to be earned back only on a longer hold.
3. Prefer a price that fits whole shares (leftover cash small).
4. Never use MIS/intraday, F&O or leverage at this size. CNC (delivery) only, LIMIT orders only.
5. Treat the money as money you can lose. The goal at ₹1,000 is learning the process.

## 2. Setup
```bash
cd ~/Downloads/trading
export IN_CONFIG=config/in_config.small.json   # ₹1,000 limits: 1 order of ≤₹1,000, CNC, LIMIT, 2 orders/day
python3 -m unittest discover -s tests -v       # expect 18 tests OK
python3 -m in_trader.cli clock                 # IST session
claude                                         # then ask Claude to run login if the session expired
```
Fill `config/nse_holidays.json` from the NSE holiday circular.

## 3. Weekly workflow (about 20 minutes)
1. **Clock:** NSE open 09:15–15:30 IST (pre-open 09:00–09:15). Place orders after 09:30 to avoid opening volatility.
2. **Login + data:** ask Claude `/in-research` with your watchlist. It pulls `get_margins`, `get_holdings`, `get_positions`, `get_ohlc`/`get_ltp`.
3. **Scan:** shortlist ≤3 liquid names priced ≤₹950. Prefer large caps or broad ETFs (NIFTYBEES, GOLDBEES). Skip anything with a circuit hit, ASM/GSM listing, or results due within 3 days.
4. **Analysis:** trend (price vs 50/200-day), what the company does, latest results, debt, dividend. Every number needs a source and date.
5. **News/catalysts:** NSE announcements, results dates, regulatory news. Claude lists them with sources.
6. **Scenario:** entry (LIMIT near last price), stop (your exit if wrong), target, time horizon, and what would change your mind.
7. **Size + cost:**
   `python3 -m in_trader.cli size <entry> <stop> --cash <your cash>`
   `python3 -m in_trader.cli cost <entry> <target> <qty>`
   Skip the trade if net profit at target is under ~3% of the value.
8. **Risk check + ticket:** write `order.json`, then
   `python3 -m in_trader.cli check order.json --portfolio trader/portfolio.json --write-ticket`
   PASS means "within your limits", not "good trade".

`order.json` example:
```json
{"exchange":"NSE","tradingsymbol":"TATASTEEL","transaction_type":"BUY","quantity":5,"product":"CNC","order_type":"LIMIT","price":174.1}
```

## 4. Placing the order yourself (Kite web/app)
1. Open the stock, click Buy.
2. Product: **CNC (Longterm)**. Type: **Limit**. Qty and price exactly as in the ticket.
3. Re-read: symbol, qty, price, total value, available funds.
4. Place. Check Orders tab: status COMPLETE.
5. Log it (below). Set a Kite GTT stop-loss yourself if you want an automatic exit. That is your action, not Claude's.

## 5. After the trade
- Ask Claude to run `get_orders`, `get_holdings` and reconcile against the ticket.
- Record: date, symbol, qty, price, charges (from Kite contract note), reason, stop, target.
- T+1 settlement: shares reach holdings the next trading day.
- Review monthly: did you follow the plan? Charges paid vs profit.

## 6. Stop rules
- Stop trading after 2 losing trades in a row and review.
- Never add money to recover a loss.
- Never act on tips, Telegram groups, or an unverified number from Claude.
- If any data looks stale or odd (e.g. open far from previous close), re-pull before acting.

## 7. What is not covered
- Tax on gains (short vs long-term capital gains rates): confirm with a CA. The US tax skill does not apply.
- Circuit limits, bulk/block deals, corporate actions: check NSE manually.
- Historical candles may need a paid Kite plan; the free hosted MCP may not return them.
- Live order automation: disabled. Needs a separate approval process.
