"""Round 1: one change at a time from a plain base plan (stop 3 ATR, stop trails 5 ATR behind the best price).

    python exits_round1.py 1h trend        any chart (1h, 15m, 5m) and any entry set (trend, random, v1)

The full list runs on the trend entries; the other entry sets get a short panel of the plans that differ most.
Trade lists are saved to the folder in EXITS_OUT so that plans can be compared pair by pair afterwards.
"""
import os, sys
import exits_bench as X
from exits_bench import Plan

OUT = os.environ.get("EXITS_OUT", "/tmp")
half = lambda r, **k: Plan(tp1=r, f1=0.5, **k)

FULL_1H = {
    "target 1R": Plan(tp1=1, f1=1), "target 2R": Plan(tp1=2, f1=1), "target 3R": Plan(tp1=3, f1=1),
    "target 5R": Plan(tp1=5, f1=1), "target 8R": Plan(tp1=8, f1=1),
    "trail 2": Plan(trail=2), "trail 3": Plan(trail=3), "trail 4": Plan(trail=4), "trail 5 (base)": Plan(trail=5),
    "trail 7": Plan(trail=7), "trail 10": Plan(trail=10),
    "stop 1 trail 5": Plan(stop=1, trail=5), "stop 2 trail 5": Plan(stop=2, trail=5), "stop 5 trail 5": Plan(stop=5, trail=5),
    "stop 2 trail 7": Plan(stop=2, trail=7), "stop 4 trail 7": Plan(stop=4, trail=7), "stop 6 trail 10": Plan(stop=6, trail=10),
    "trail 5 after 1R": Plan(trail=5, start=1), "trail 5 after 2R": Plan(trail=5, start=2),
    "trail 5, even at 1R": Plan(trail=5, be=1), "trail 5, even at 2R": Plan(trail=5, be=2),
    "half 1R, trail 5": half(1, trail=5), "half 1.5R, trail 5": half(1.5, trail=5), "half 2R, trail 5": half(2, trail=5),
    "half 3R, trail 5": half(3, trail=5),
    "close beyond ema 20": Plan(ema=20), "close beyond ema 50": Plan(ema=50), "close beyond ema 100": Plan(ema=100),
    "close beyond 20-candle low": Plan(don=20), "close beyond 60-candle low": Plan(don=60), "close beyond 120-candle low": Plan(don=120),
    "time 1d": Plan(days=1), "time 3d": Plan(days=3), "time 7d": Plan(days=7), "time 14d": Plan(days=14),
    "trail 5, ATR of entry": Plan(trail=5, frozen=True), "4h ATR: stop 1.5 trail 2.5": Plan(stop=1.5, trail=2.5, unit="4h"),
}
H1, H4 = dict(unit="1h"), dict(unit="4h")
FULL_15M = {
    "target 2R": Plan(tp1=2, f1=1), "target 5R": Plan(tp1=5, f1=1), "target 8R": Plan(tp1=8, f1=1),
    "trail 5 (base)": Plan(trail=5), "trail 10": Plan(trail=10), "trail 20": Plan(trail=20),
    "1h ATR: stop 1.5 trail 5": Plan(stop=1.5, trail=5, **H1), "1h ATR: stop 3 trail 5": Plan(stop=3, trail=5, **H1),
    "1h ATR: stop 1.5 trail 10": Plan(stop=1.5, trail=10, **H1), "1h ATR: stop 3 trail 10": Plan(stop=3, trail=10, **H1),
    "1h ATR: stop 6 trail 10": Plan(stop=6, trail=10, **H1), "4h ATR: stop 1.5 trail 5": Plan(stop=1.5, trail=5, **H4),
    "half 2R, trail 20": half(2, trail=20),
    "close beyond ema 200": Plan(ema=200), "close beyond ema 400": Plan(ema=400),
    "close beyond 120-candle low": Plan(don=120), "close beyond 240-candle low": Plan(don=240), "close beyond 480-candle low": Plan(don=480),
    "time 1d": Plan(days=1), "time 3d": Plan(days=3), "time 7d": Plan(days=7), "time 14d": Plan(days=14),
}
FULL_5M = {
    "target 2R": Plan(tp1=2, f1=1), "target 5R": Plan(tp1=5, f1=1),
    "trail 5 (base)": Plan(trail=5), "trail 10": Plan(trail=10), "trail 30": Plan(trail=30),
    "1h ATR: stop 3 trail 5": Plan(stop=3, trail=5, **H1), "1h ATR: stop 1 trail 10": Plan(stop=1, trail=10, **H1),
    "1h ATR: stop 2 trail 10": Plan(stop=2, trail=10, **H1), "1h ATR: stop 3 trail 10": Plan(stop=3, trail=10, **H1),
    "1h ATR: stop 6 trail 10": Plan(stop=6, trail=10, **H1),
    "close beyond ema 1200": Plan(ema=1200), "close beyond 240-candle low": Plan(don=240),
    "close beyond 720-candle low": Plan(don=720), "close beyond 1440-candle low": Plan(don=1440),
    "time 1d": Plan(days=1), "time 3d": Plan(days=3), "time 7d": Plan(days=7),
}


def panel(tf):
    """Short list for the random entries. The slow channel exits cover the same clock time on every chart (60 and 120 hours)."""
    k = {"1h": 1, "15m": 4, "5m": 12}[tf]
    return {
        "target 1R": Plan(tp1=1, f1=1), "target 2R": Plan(tp1=2, f1=1), "target 5R": Plan(tp1=5, f1=1), "trail 3": Plan(trail=3),
        "trail 5 (base)": Plan(trail=5), "trail 10": Plan(trail=10), "1h ATR: stop 6 trail 10": Plan(stop=6, trail=10, **H1),
        "close beyond 60h low": Plan(don=60 * k), "close beyond 120h low": Plan(don=120 * k), "time 7d": Plan(days=7),
    }


def panel_v1(tf):
    k = {"1h": 1, "15m": 4, "5m": 12}[tf]
    return {
        "v1 exits (half 2R, rest 3-5R, 96 candles)": Plan(stop=0, tp1=2, f1=0.5, tp2=-1, days={"5m": 1 / 3, "15m": 1, "1h": 4}[tf]),
        "own stop, target 1R": Plan(stop=0, tp1=1, f1=1), "own stop, trail 5": Plan(stop=0, trail=5),
        "own stop, close beyond 60h low": Plan(stop=0, don=60 * k), "trail 5 (base)": Plan(trail=5), "trail 10": Plan(trail=10),
        "1h ATR: stop 3 trail 10": Plan(stop=3, trail=10, **H1), "1h ATR: stop 3, close beyond 60h low": Plan(stop=3, don=60 * k, **H1),
    }


def plans_for(tf, kind):
    if kind == "trend":
        return {"1h": FULL_1H, "15m": FULL_15M, "5m": FULL_5M}[tf]
    d = panel(tf) if kind == "random" else panel_v1(tf)
    if tf == "5m":                                            # fewer variants on the slowest chart to test
        d["1h ATR: stop 3 trail 10"] = Plan(stop=3, trail=10, **H1)
        keep = ("target 2R", "trail 5 (base)", "1h ATR: stop 6 trail 10", "1h ATR: stop 3 trail 10", "close beyond 60h low",
                "v1 exits (half 2R, rest 3-5R, 96 candles)", "own stop, trail 5", "1h ATR: stop 3, close beyond 60h low")
        d = {k: v for k, v in d.items() if k in keep}
    return d


if __name__ == "__main__":
    tf, kind = sys.argv[1], sys.argv[2]
    plans = plans_for(tf, kind)
    res = X.run(tf, kind, plans)
    d = X.report(tf, kind, plans, res)
    os.makedirs(OUT, exist_ok=True)
    d.drop(columns="by_year").to_csv(os.path.join(OUT, f"r1_{tf}_{kind}.csv"), index=False)
    X.pd.concat([t.assign(plan=n) for n, t in res.items()], ignore_index=True).to_parquet(os.path.join(OUT, f"r1_{tf}_{kind}.parquet"))
