"""Regime study, part 8: neighbours of the finalists. Discovery data only.   python experiments/regime_neighbours.py

Same rules as in regime_final.py with one thing changed at a time: stop and trail tighter or wider, and for the 1h rule
the place in the range that switches it on.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import regime_final as RF
import lab

if __name__ == "__main__":
    for title, a in (("1h any candle, trend + range", ("1h", "any", "1h", True)), ("15m break120, trend + range, 15m ATR", ("15m", "break", "chart", True)),
                     ("5m any candle, trend + range, 1h ATR", ("5m", "any", "1h", True)), ("1h break120, trend + range", ("1h", "break", "1h", True)),
                     ("5m break120, trend + range, 1h ATR", ("5m", "break", "1h", True))):
        cells = [(.9, 2, 3.5), (.9, 4, 7)] + ([(.8, 3, 5), (.95, 3, 5)] if a[0] == "1h" else []) + ([(.9, 5, 9)] if a[0] != "15m" else [])
        for thr, stop, trail in cells:
            o = RF.run(f"{title} | place {thr} stop {stop} trail {trail}", (*a, thr, stop, trail))
            print(f"{title:40s} place>{thr} stop {stop} trail {trail}: {lab.line(lab.summary(o))}  halves {RF.halves(o)}", flush=True)
