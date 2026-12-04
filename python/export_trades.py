"""Write the engine's recent trades to CSV, for comparison with TradingView's Strategy Tester.

    python export_trades.py [SYMBOL] [DAYS] [MIN_SCORE]      default: BTCUSDT 150 35

Times are UTC and are bar OPEN times, as TradingView labels bars. A signal is read at the close of the
signal bar; market orders fill at the next bar's open, limit orders when price reaches them.
"""
import sys, os
from dataclasses import replace
import pandas as pd
import engine as E

sym = sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT"
days = int(sys.argv[2]) if len(sys.argv) > 2 else 150
thr = float(sys.argv[3]) if len(sys.argv) > 3 else 35.0
here = os.path.dirname(os.path.abspath(__file__))
F = E.build_features(pd.read_csv(os.path.join(here, "..", "data", f"{sym}_15m.csv")))
p = replace(E.Params(), thr=thr)
trades, _ = E.run(F, p)
idx = F["index"]
start = idx[-1] - pd.Timedelta(days=days)
names = {"A": "A sweep+BOS+FVG", "B": "B MACD+EMA188", "C": "C ORB retest", "D": "D sweep+IFVG"}
rows = []
for t in trades:
    if idx[t["i"]] < start:
        continue
    f = lambda t_: idx[t_].strftime("%Y-%m-%d %H:%M")
    rows.append(dict(signal_bar_utc=f(t["i"]), entry_bar_utc=f(t["fill_i"]), side="LONG" if t["dir"] == 1 else "SHORT",
                     setup=names[t["trig"]], order=t["kind"], score=round(t["score"], 1), entry=round(t["entry"], 2),
                     stop=round(t["sl0"], 2), tp1=round(t["tp1"], 2), tp2=round(t["tp2"], 2), exit_bar_utc=f(t["res_i"]),
                     exit=t["why"], result_R_before_costs=round(t["gross_R"], 2), result_R_after_costs=round(t["R"], 2)))
out = os.path.join(here, f"trades_{sym}_recent.csv")
pd.DataFrame(rows).to_csv(out, index=False)
print(f"{len(rows)} trades since {start.date()} at score >= {thr:g} -> {out}")
