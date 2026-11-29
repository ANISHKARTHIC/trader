"""NSE/BSE equity-segment sessions in IST. Holidays come from config/nse_holidays.json."""
import datetime as dt

from .common import load_json

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
PRE_OPEN = (dt.time(9, 0), dt.time(9, 15))
NORMAL = (dt.time(9, 15), dt.time(15, 30))


def now_ist():
    return dt.datetime.now(IST)


def _holidays():
    d = load_json("config/nse_holidays.json", default={"holidays": [], "verified": False})
    return {dt.date.fromisoformat(h) for h in d.get("holidays", [])}, d.get("verified", False)


def is_trading_day(d):
    return d.weekday() < 5 and d not in _holidays()[0]


def session(ts=None):
    """Return 'closed', 'pre_open' or 'normal' for an aware datetime (default now)."""
    ts = (ts or now_ist()).astimezone(IST)
    if not is_trading_day(ts.date()):
        return "closed"
    t = ts.time()
    if NORMAL[0] <= t < NORMAL[1]:
        return "normal"
    if PRE_OPEN[0] <= t < PRE_OPEN[1]:
        return "pre_open"
    return "closed"


def next_open(ts=None):
    ts = (ts or now_ist()).astimezone(IST)
    d = ts.date()
    if is_trading_day(d) and ts.time() < NORMAL[0]:
        return dt.datetime.combine(d, NORMAL[0], IST)
    d += dt.timedelta(days=1)
    while not is_trading_day(d):
        d += dt.timedelta(days=1)
    return dt.datetime.combine(d, NORMAL[0], IST)


def holidays_verified():
    return _holidays()[1]
