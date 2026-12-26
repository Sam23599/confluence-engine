"""Run a candidate on any part of the data split and print it next to random entries with the same exits.

    from evaluate import run;  run("name", signal_function, "15m", part="valid-time")

parts:  discovery     majors 2020-2024
        valid-time    the same majors in 2025
        valid-coins   seven other coins 2020-2025
        old-years     eight coins 2018-2019, before the period the rules were built on
        lock-time     17 coins in 2026                (locked until the final check)
        lock-coins    ten never-loaded coins, all years (locked until the final check)
A signal function gets the candles and Bitcoin's candles of the same chart and returns (signals, exits, atr) or (signals, exits, atr, leave).
"""
from __future__ import annotations
import numpy as np
import pandas as pd
import lab

MS = lambda s: int(pd.Timestamp(s, tz="UTC").timestamp() * 1000)
PARTS = {
    "discovery": ("discovery", lab.MAJORS, MS("2020-01-01"), MS("2025-01-01")),
    "valid-time": ("open", lab.MAJORS, MS("2025-01-01"), MS("2026-01-01")),
    "valid-coins": ("open", lab.VALID_COINS, MS("2020-01-01"), MS("2026-01-01")),
    "old-years": ("open", ["BTCUSDT", "ETHUSDT", "XRPUSDT", "BNBUSDT", "ADAUSDT", "LINKUSDT", "LTCUSDT", "TRXUSDT"], MS("2018-01-01"), MS("2020-01-01")),
}


def trades(fn, tf, part, workers=4, **kw):
    where, coins, lo, hi = PARTS[part]
    parts = lab.pmap(_one, [(fn, s, tf, where, lo, hi, kw) for s in coins], workers)
    return pd.concat([p for p in parts if len(p)], ignore_index=True)


def _one(j):
    fn, sym, tf, where, lo, hi, kw = j
    b, btc = lab.bars(sym, tf, where), lab.bars("BTCUSDT", tf, where)
    ev, x, a, *leave = fn(b, btc, **kw)
    ev = ev[(ev.i >= lab.WARMUP[tf]) & (b["t"][ev.i] >= lo) & (b["t"][ev.i] < hi)]
    return lab.one_at_a_time(lab.simulate(b, ev, x, a, *leave)) if len(ev) else pd.DataFrame()


def run(name, fn, tf, part="discovery", family="candidate", quiet=False, workers=4, **kw):
    tr = trades(fn, tf, part, workers, **kw)
    lab.trial(family, f"{tf} {part} {name}", tr, kw, where=part, quiet=quiet)
    return tr
