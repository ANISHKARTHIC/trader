import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_json(name, default=None):
    path = name if os.path.isabs(name) else os.path.join(ROOT, name)
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        if default is not None:
            return default
        raise


def config():
    """IN_CONFIG=config/in_config.small.json selects the Rs 1,000 profile."""
    return load_json(os.environ.get("IN_CONFIG", "config/in_config.json"))


def fmt_inr(x):
    """12,34,567.50 style (lakh/crore grouping) with the rupee sign."""
    neg = x < 0
    s = "%.2f" % abs(x)
    whole, frac = s.split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return ("-" if neg else "") + "₹" + whole + "." + frac
