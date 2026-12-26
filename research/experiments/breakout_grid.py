"""Stage 1: which breakout length and which stop width, on each chart?   python breakout_grid.py 1h|15m|5m [anchor]

Same grid on every chart, fixed in advance: six lookbacks (1 to 20 days) x three exits, with the 4h trend agreeing.
How the centre is picked (decided before looking): the cell with the best AVERAGE t-value of itself and its direct
neighbours in the grid, among cells with at least 20 trades a year per coin. Never the best single cell.

Afterwards: that rule was NOT followed. It picked 5 or 10 days with the widest exit, but random entries in the direction of
the 4h trend do just as well with that exit (the market rose, and a wide stop simply rides it). The later stages therefore
judge a cell by its gap to random entries with the identical exit. Only 20 days and longer pass that test.

Run order for all stages: grid 1h, extend, filters 1h, exits, final 1h/15m/5m, entry, check. Every run except `check` adds its
variants to the registry again. BREAKOUT_OUT sets the folder for the trade lists.
"""
import sys
import numpy as np
import pandas as pd
import breakout_core as B
import lab

LB = (1, 2, 3, 5, 10, 20)
EXITS = dict(tight=dict(unit="1h", stop=3.0, trail=5.0), mid=dict(unit="4h", stop=2.5, trail=4.0), wide=dict(unit="4h", stop=4.0, trail=6.0))
GRID = {f"{lb}d {e}": dict(lb=lb, tr4=0.9, **x) for lb in LB for e, x in EXITS.items()}
RND = {f"random with-trend {e}": dict(tr4=0.9, **x) for e, x in EXITS.items()}

if __name__ == "__main__":
    tf = sys.argv[1]
    if "anchor" in sys.argv:                                             # does the known result come back?
        r = {"anchor 5d tight": GRID["5d tight"]}
        B.report(B.run(tf, r, "anchor", coins=lab.MAJORS[:6]), r, tf, "anchor(6 coins)")
        raise SystemExit
    T = B.run(tf, GRID, "grid", RND)
    S = B.report(T, {**GRID, **RND}, tf, "grid")
    t = np.array([[S.loc[f"{lb}d {e}", "t"] for e in EXITS] for lb in LB], float)
    py = np.array([[S.loc[f"{lb}d {e}", "per_year"] for e in EXITS] for lb in LB], float)
    nb = np.array([[np.mean([t[a, b] for a, b in ((i, j), (i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= a < len(LB) and 0 <= b < 3])
                    for j in range(3)] for i in range(len(LB))])
    show = lambda m, nm: print(f"\n{nm}\n" + pd.DataFrame(m, index=[f"{x}d" for x in LB], columns=list(EXITS)).round(2).to_string())
    show(t, "t-value"); show(nb, "t-value averaged with direct neighbours"); show(py, "trades a year per coin")
    ok = np.where(py >= 20, nb, -9)
    i, j = np.unravel_index(ok.argmax(), ok.shape)
    print("\ncentre by the fixed rule:", f"{LB[i]}d {list(EXITS)[j]}")
    for e in EXITS:
        for lb in LB:
            print(f"  {lb}d {e} minus random with-trend entries:", lab.diff(T[T.vid == f"{lb}d {e}"], T[T.vid == f"random with-trend {e}"]))
