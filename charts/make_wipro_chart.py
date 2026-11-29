"""Builds a standalone SVG candlestick page from the 5-min WIPRO candles (Kite MCP, 2026-10-21, read-only)."""
import sys
sys.path.insert(0, "/home/anish/Downloads/trading")
from in_trader.costs import round_trip

C = [  # time, open, high, low, close, volume
("09:15",183.99,188.99,183.72,188.61,2796090),("09:20",188.61,189.38,188.26,189,2160321),("09:25",188.94,189.12,187.27,188,1994918),
("09:30",188,188.75,188,188.65,1216828),("09:35",188.59,188.8,188.36,188.51,815930),("09:40",188.44,189.32,188.4,189.04,1564098),
("09:45",189.06,189.24,188.65,189.07,1195621),("09:50",189.05,189.15,188.69,188.96,802277),("09:55",188.99,189.05,188.66,188.95,545059),
("10:00",188.96,189.44,188.76,188.97,1046704),("10:05",188.96,189.19,188.74,188.94,536595),("10:10",188.97,189.19,188.64,189.19,753595),
("10:15",189.15,189.33,188.87,188.94,669933),("10:20",188.89,189.35,188.88,189.21,602678),("10:25",189.24,189.5,189.14,189.34,561023),
("10:30",189.3,189.7,189,189.5,755555),("10:35",189.55,189.75,189.34,189.48,461594),("10:40",189.42,189.49,189.1,189.32,385239),
("10:45",189.32,189.35,189,189.25,444904),("10:50",189.25,189.27,189.01,189.1,302372),("10:55",189.1,189.18,188.81,188.97,373852),
("11:00",188.97,189.2,188.92,188.96,264730),("11:05",189.02,189.03,188.8,188.85,325944),("11:10",188.83,188.9,188.33,188.83,588134),
("11:15",188.83,188.83,188.83,188.83,60)]
LV = [("Target 189.50 (near day high)",189.50,"t"),("Entry zone 188.00 (support retest)",188.00,"e"),("Stop 187.20",187.20,"s"),
      ("Breakout trigger 189.85 (not met)",189.85,"x")]
ENTRY, STOP, TGT, QTY = 188.00, 187.20, 189.50, 26
up = round_trip(ENTRY, TGT, QTY, "MIS"); dn = round_trip(ENTRY, STOP, QTY, "MIS")

W, H, L, R, T, B = 980, 520, 56, 190, 24, 70
pmin, pmax = 186.8, 190.2
n = len(C); step = (W - L - R) / n
y = lambda p: T + (pmax - p) / (pmax - pmin) * (H - T - B - 70)
vy0 = H - 24; vmax = max(c[5] for c in C)
s = []
for g in range(0, 8):
    p = 187.0 + g * 0.5
    s.append(f'<line class="grid" x1="{L}" x2="{W-R}" y1="{y(p):.1f}" y2="{y(p):.1f}"/><text class="ax" x="{L-8}" y="{y(p)+4:.1f}" text-anchor="end">{p:.2f}</text>')
for name, p, k in LV:
    s.append(f'<line class="lv {k}" x1="{L}" x2="{W-R}" y1="{y(p):.1f}" y2="{y(p):.1f}"/><text class="lt" x="{W-R+8}" y="{y(p)+4:.1f}">{name}</text>')
for i, (t, o, h, l, c, v) in enumerate(C):
    x = L + step * (i + .5); bw = step * .55; dirn = "up" if c >= o else "dn"
    top, bot = y(max(o, c)), y(min(o, c))
    s.append(f'<g class="c {dirn}"><title>{t}  O {o} H {h} L {l} C {c}  Vol {v:,}</title>'
             f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y(h):.1f}" y2="{y(l):.1f}"/>'
             f'<rect x="{x-bw/2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{max(bot-top,1.5):.1f}"/></g>')
    vh = v / vmax * 60
    s.append(f'<rect class="vol" x="{x-bw/2:.1f}" y="{vy0-vh:.1f}" width="{bw:.1f}" height="{vh:.1f}"/>')
    if i % 4 == 0:
        s.append(f'<text class="ax" x="{x:.1f}" y="{H-6}" text-anchor="middle">{t}</text>')
s.append(f'<text class="ax" x="{L}" y="{vy0-64}">Volume (bars)</text>')
svg = "\n".join(s)
html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WIPRO Intraday Chart</title><style>
:root{{--bg:#fff;--ink:#1a1a1a;--ink2:#555;--grid:#e6e6e6;--up:#0b6e4f;--dn:#b3261e;--vol:#c9c9c9;--t:#0b6e4f;--e:#1a5fb4;--s:#b3261e;--x:#8a6d00}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#16181c;--ink:#ececec;--ink2:#a8a8a8;--grid:#2c2f35;--up:#4cc38a;--dn:#ff7b72;--vol:#4a4d54;--t:#4cc38a;--e:#79b8ff;--s:#ff7b72;--x:#e3b341}}}}
body{{margin:0;padding:16px;background:var(--bg);color:var(--ink);font:14px/1.5 system-ui,sans-serif}}
h1{{font-size:18px;margin:0 0 4px}}p{{margin:4px 0;color:var(--ink2);max-width:62em}}
svg{{width:100%;max-width:{W}px;height:auto;display:block;margin-top:12px}}
.grid{{stroke:var(--grid);stroke-width:1}}.ax{{fill:var(--ink2);font-size:11px}}.lt{{fill:var(--ink);font-size:11px}}
.lv{{stroke-width:1.5;stroke-dasharray:6 4}}.lv.t{{stroke:var(--t)}}.lv.e{{stroke:var(--e)}}.lv.s{{stroke:var(--s)}}.lv.x{{stroke:var(--x)}}
.c line{{stroke-width:1.5}}.c.up line{{stroke:var(--up)}}.c.up rect{{fill:var(--bg);stroke:var(--up);stroke-width:1.5}}
.c.dn line{{stroke:var(--dn)}}.c.dn rect{{fill:var(--dn);stroke:var(--dn)}}.vol{{fill:var(--vol)}}
table{{border-collapse:collapse;margin-top:12px}}td,th{{border:1px solid var(--grid);padding:4px 10px;text-align:left}}
</style></head><body>
<h1>WIPRO 5-minute candles, 21 Oct 2026 (to 11:15 IST)</h1>
<p>Hollow candle = closed up, solid = closed down. Hover a candle for OHLC and volume. Data: Zerodha Kite MCP (read-only). Not investment advice.</p>
<svg viewBox="0 0 {W} {H}" role="img" aria-label="WIPRO 5 minute candlestick chart with entry, stop, target and trigger levels">
{svg}
</svg>
<table><caption style="text-align:left;color:var(--ink2)">Plan: wait for a support retest (MIS, {QTY} shares, long only)</caption>
<tr><th>Entry</th><th>Stop</th><th>Target</th><th>Net if target</th><th>Net if stop</th></tr>
<tr><td>{ENTRY}</td><td>{STOP}</td><td>{TGT}</td><td>{up["net_pnl"]:+.2f}</td><td>{dn["net_pnl"]:+.2f}</td></tr></table>
</body></html>'''
open("/home/anish/Downloads/trading/charts/wipro-intraday-20261021.html", "w").write(html)
print("target net", up["net_pnl"], "stop net", dn["net_pnl"], "charges", up["charges"], dn["charges"])
