"""Stage 6: last questions about the entry, all with the final exit (stop 3, trail 8 ATR of the 1h chart).

- 15m and 5m charts that wait for the hourly close: do they match the 1h chart?
- Pullback of half an ATR, or a retest of the broken level, with a limit order that lives 24 hours.
- The 20-day extreme of closes instead of highs and lows.
- "Always in with the 4h trend": random with-trend entries, one position at a time, the fair rival for trade frequency.
python breakout_entry.py
"""
import pandas as pd
import breakout_core as B
import lab
from breakout_final import P

r = lambda **k: {**P, **k}
H1 = {"limit 0.5 ATR pullback": r(limit_atr=0.5), "limit at the broken level": r(limit_level=True), "20d extreme of closes": r(closes=True)}
FAST = {"FINAL on the hourly close": r(hour_close=True)}

if __name__ == "__main__":
    F = pd.read_parquet(B.OUT + "/final_1h.parquet"); base = F[F.vid == "FINAL 20d 3/8"]
    again = B.run("1h", {"again": P}, "again")
    assert abs(again[again.why != "END"].net.mean() - base[base.why != "END"].net.mean()) < 1e-12          # the edits changed nothing
    print("final rule, 1h:", lab.line(lab.summary(base)), "\n")
    T = B.run("1h", H1, "entry"); B.report(T, H1, "1h", "entry")
    E = pd.read_parquet(B.OUT + "/exits2_1h.parquet")
    a = lab.one_at_a_time(E[E.vid == "random with-trend stop 3 trail 8"]).assign(vid="always in with the 4h trend"); B.report(a, {}, "1h", "yardstick")
    print("1h final minus always-in:", lab.diff(base, a))
    for nm, d in (("long", 1), ("short", -1)):
        print("   ", nm, lab.diff(base[base.dir == d], a[a.dir == d]))
    for nm, g in (("20-22", lambda x: x[x.t < B.CUT]), ("23-24", lambda x: x[x.t >= B.CUT])):
        print("   ", nm, lab.diff(g(base), g(a)))
    for tf in ("15m", "5m"):
        t = B.run(tf, FAST, "hourclose"); B.report(t, FAST, tf, "entry")
        print(f"   {tf} on the hourly close minus 1h:", lab.diff(t, base))
    for v in ("+ BTC 4h trend 2 of 3", "+ a third off at 3R", "+ break-even after 2R", "entry one candle late"):
        t = F[F.vid == v]; print(f"{v} minus final:", lab.diff(t, base), "| 20-22", lab.diff(t[t.t < B.CUT], base[base.t < B.CUT])["diff"], "| 23-24", lab.diff(t[t.t >= B.CUT], base[base.t >= B.CUT])["diff"])
    # all ten coins together, one unit of risk per trade
    for v in ("FINAL 20d 3/8", "FINAL 20d 5/8"):
        t = F[(F.vid == v) & (F.why != "END")].sort_values("exit_i")
        w = t.groupby(t.t // lab.WEEK).net.sum(); w = w.reindex(range(w.index.min(), w.index.max() + 1), fill_value=0)
        eq = w.cumsum(); y = pd.to_datetime(w.index * lab.WEEK, unit="ms").year
        print(f"{v}, ten coins: {w.sum():.0f}R in total, deepest drop {(eq.cummax() - eq).max():.0f}R, weeks with a gain {100 * (w > 0).mean():.0f}%, by year", w.groupby(y).sum().round(0).to_dict())
