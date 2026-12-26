"""FAST FALL WITH VOLUME, written only from what a chart script has. Same layout as candidates.py.

Tested and NOT adopted: at the same number of trades it earns the same as the plain fast fall with a slightly higher level (1.11 instead
of 1.0), see mlscalp_check.py. Kept as the independent re-write that confirmed the quick evaluator trade by trade.

Read at the close of a 5m or 15m candle, buy at the next open, one position per coin, when all of this holds:
  1. Daily uptrend: daily close > EMA(50), daily close > EMA(200), daily EMA(20) > EMA(50). At least 200 daily candles exist.
  2. fall = (close 4 hours ago - close) / ATR(14, daily). 4 hours = 48 candles on 5m, 16 on 15m.
  3. fall >= deep (4/3), or fall >= base (1.0) and the volume of the last 15 minutes (3 candles on 5m, 1 on 15m) is at least volx (4) times
     the average 15-minute volume of the last 7 days (2016 candles on 5m, 672 on 15m, the current ones included).
Stop: signal close - 1.5 x ATR(14, 1 hour). Time exit: close of the 48th candle after the entry candle on 5m (16th on 15m). No target.
After a stop the next candle that qualifies is bought again (these re-entries matter, see mlscalp_check.py).
Daily and 1-hour values come from the last such candle that closed before the chart candle opened.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import pandas as pd
import lab
from candidates import ind, daily_up, H


def fall_volume(b, btc, base=1.0, deep=4 / 3, volx=4.0, stop=1.5, hold_h=4, look_h=4, late=0):
    c, v, n = b["c"], b["v"], lambda h: int(round(h * H / b["step"]))
    atr = lambda x: lab.atr(x["h"], x["l"], x["c"])
    D, U, T = ind(b, "1d", atr), ind(b, "1h", atr), ind(b, "1d", daily_up)
    fall = (lab.shift(c, n(look_h)) - c) / D
    with np.errstate(invalid="ignore"):
        burst = lab.sma(v, n(.25)) >= volx * lab.sma(v, n(168))
        i = np.flatnonzero((T == 1) & ((fall >= deep) | ((fall >= base) & burst)) & np.isfinite(U))
    i = i[i + late < len(c) - 2]
    return pd.DataFrame(dict(i=i + late, dir=1, sl=c[i + late] - stop * U[i + late])), lab.Exits(tp1R=0, f1=0, tp2R=0, max_bars=n(hold_h)), U
