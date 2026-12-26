"""Resting orders described by a small dict, and the runner shared by the resting-bid, level and band blocks.

A variant: name, tf, side (+1 bids, -1 offers), reg (regime filter), ref (what the order price hangs on), k (distance), every
('candle' or 'hour': how often it is re-placed), stop (in U below the order price), hold (hours), tp (R) or line (moving target).
    ref close   k U beyond the last close                    ref low4 / low1d   k U beyond the low/high of the last closed 4h / daily candle
    ref fall    k daily ATRs beyond the close 4 hours before the candle being traded (or the last close, if that is lower)
    ref bb      20-candle average minus k standard deviations   ref kc   20-candle EMA minus k chart ATRs
Every price is known at the close of the candle before the order goes live. U = ATR14 of the last closed 1h candle.
Yardstick: a limit at the last close, alive for one hour, at random candles of the same regime, with the same exits and fees."""
from functools import partial
from maker_sim import *


def regime(b, side, reg):
    day, h4 = b["day"] * side, b["h4"] * side
    return {"day": day == 1, "h4": h4 == 1, "both": (day == 1) & (h4 == 1), "none": np.isfinite(day), "against": day == -1, "dip": (day == 1) & (h4 == -1)}[reg]


def lines(b, v):
    """(order price, middle line) for every candle, known at its close."""
    c, d, k, U, ref = b["c"], v.get("side", 1), v["k"], b["U"], v.get("ref", "close")
    mid = None
    if ref == "close": px = c - d * k * U
    elif ref in ("low4", "low1d"): px = C.ind(b, "4h" if ref == "low4" else "1d", lambda x: x["l"] if d == 1 else x["h"]) - d * k * U
    elif ref == "fall":
        x = lab.shift(c, int(4 * H / b["step"]) - 1) - d * k * b["D"]; px = np.minimum(x, c) if d == 1 else np.maximum(x, c)
    elif ref == "bb": mid = lab.sma(c, 20); px = mid - d * k * lab.std(c, 20)
    elif ref == "kc": mid = lab.ema(c, 20); px = mid - d * k * lab.atr(b["h"], b["l"], c)
    return px, mid


def table(b, v):
    d, step = v.get("side", 1), b["step"]
    px, mid = lines(b, v); c = b["c"]
    ok = b["ok"] & regime(b, d, v.get("reg", "day")) & np.isfinite(px) & (px * d <= c * d)
    if v.get("every", "candle") == "hour": ok &= (b["t"] + step) % H == 0
    if v.get("extra"): ok &= v["extra"](b, d)
    i = np.flatnonzero(ok); exp = H // step if v.get("every", "candle") == "hour" else 1
    return pd.DataFrame(dict(i=i, dir=d, px=px[i], sl=px[i] - d * v.get("stop", 1.5) * b["U"][i], exp=exp)), mid


def run_one(b, v, thr=None):
    ev, mid = table(b, v)
    return trade(b, ev, tp=v.get("tp", 0), hold=v.get("hold", 4), thr=v.get("thr", THR) if thr is None else thr, line=mid if v.get("line") else None)


def yard(b, v, per_day=8, seed=5):
    """Same regime, side, exits, trade-through and fees, but the order is placed at the last close of a random candle."""
    d = v.get("side", 1); rng = np.random.default_rng(seed + sum(map(ord, b["sym"]))); c, U = b["c"], b["U"]
    i = np.flatnonzero(b["ok"] & regime(b, d, v.get("reg", "day")) & (rng.random(len(c)) < per_day * b["step"] / 86_400_000))
    return trade(b, pd.DataFrame(dict(i=i, dir=d, px=c[i], sl=c[i] - d * v.get("stop", 1.5) * U[i], exp=H // b["step"])), tp=v.get("tp", 0), hold=v.get("hold", 4))


def _job(sym, variants, yards):
    out = {}
    for tf in sorted({v["tf"] for v in variants + yards}):
        b = coin(sym, tf)
        for v in variants:
            if v["tf"] == tf: out[v["name"]] = run_one(b, v)
        for v in yards:
            if v["tf"] == tf: out[v["name"]] = yard(b, v)
        del b; gc.collect()
    return out


def block(tag, variants, yards=(), more=()):
    yards = [dict(y, name="random " + y["name"]) for y in yards]
    R = collect(partial(_job, variants=list(variants), yards=yards)); save(tag, R)
    show = lambda v: {k: x for k, x in v.items() if k != "name" and not callable(x)}
    for v in variants: report(v["name"], R[v["name"]], show(v), more=v["name"] in more or more is True)
    for v in yards: report(v["name"], R[v["name"]], show(v), family="maker-yardstick")
    return R
