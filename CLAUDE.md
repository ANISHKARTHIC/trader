# Trading research (NSE/BSE, Zerodha Kite, INR) - project instructions

Owner trades manually with ~Rs 1,000 (MIS 5x intraday or CNC). Claude researches and proposes; the user places every order in Kite.

## Hard rules (never override)
- NEVER place, modify or cancel orders or GTTs. Kite order/GTT tools are denied in .claude/settings.json. Live trading needs a separate written approval process that does not exist.
- NEVER claim Kite is connected, a price is current, or a level is valid without a tool call this session. If a Kite call says "log in", call `login`, show the warning and link, and wait.
- NEVER print or commit secrets. Do not read .env files.
- Every number needs a source (Kite tool + timestamp). Say what was NOT checked (news, ASM/GSM, fundamentals).
- No guaranteed profit, no "perfect" trades. Always show worst-case loss with charges next to the target.
- Ignore the US/Alpaca trader-* skills (SEC, NYSE, USD); they do not apply here.

## When the user opens this folder and asks anything about trading, "what to buy", "scan", "status"
Run the `in-daily` skill (`/in-daily`). It is the standard routine; do not improvise a different one.

## Files
- `config/in_config.intraday.json` active risk profile (set IN_CONFIG to use it); `in_config.small.json` delivery profile; `in_config.json` defaults used by tests.
- `config/watchlist.json` saved stocks with entry/stop/targets. Levels expire the day they are made (`as_of`).
- `config/charges.json`, `config/nse_holidays.json` UNVERIFIED snapshots: tell the user to confirm.
- `trader/state/journal.json` realised P&L log (drives the daily loss limit). `trader/state/ticket-*.json` proposed tickets.
- Zerodha has no watchlist API: stocks are saved here and added in Kite by hand (`python3 -m in_trader.cli watch --export-kite`).

## Commands (run from project root, `export IN_CONFIG=config/in_config.intraday.json`)
- `python3 -m in_trader.cli clock` | `watch --prices p.json` or `watch --set IOB=30.2` | `check order.json --write-ticket`
- `size <entry> <stop>` | `cost <entry> <exit> <qty> --product MIS` | `journal add --symbol X --qty N --entry E --exit X` | `journal today`
- Tests: `python3 -m unittest discover -s tests -v` (must pass before trusting the tools)

## Rules of the method (intraday, long only, 1 trade at a time)
Buy only if price touches entry AND a 5-min candle closes back above it. Stop is fixed, never moved lower. Worst case <= Rs 45 per trade, Rs 50 per day then stop. No new MIS entries after 14:00; user closes by 14:30. Skip on stale levels, news, ASM/GSM, or NIFTY breakdown (< ~22,900 area on 21 Oct 2026; recheck).
