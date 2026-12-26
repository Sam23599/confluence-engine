"""Shorts study, part 11: do prices go on after a fast rise and turn after a fast fall by more than the market did anyway?

    python shorts_events.py        discovery data, 1h; a look at prices, no trades and nothing written to the registry

Same events as in shorts_yardstick.py (first hour in 24 hours with a 4-hour move of k daily ATRs). From each event's later move
the average move of the same coin, in the same year and the same daily trend, is taken off. That average is only known
afterwards, so this is a diagnostic and not a rule.
"""
from shorts_core import *
from shorts_yardstick import cl

H = (4, 24, 72, 120)

if __name__ == "__main__":
    B = Bench(rules={}); print("move in % beyond the usual move of the same coin, year and daily trend (week-clustered t)")
    for sign, word in ((1, "FALL"), (-1, "RISE")):
        for k in (1.0, 1.5):
            for nm, regs in (("trend not up", (-1, 0)), ("trend up", (1,))):
                acc, wk = {h: [] for h in H}, []
                for s, b in B.B.items():
                    R, c, o = B.R[s], b["c"], b["o"]; n = len(c); yr = pd.to_datetime(b["t"], unit="ms").year.to_numpy()
                    on = np.nan_to_num(sign * R["fall4"]) >= k
                    first = on & (pd.Series(on.astype(float)).rolling(24, min_periods=1).max().shift(1).fillna(0).to_numpy() == 0) & R["ok"] & np.isin(R["d"], regs)
                    i = np.flatnonzero(first); i = i[i < n - 130]; wk.append(b["t"][i] // lab.WEEK)
                    for h in H:
                        f = np.full(n, np.nan); f[:n - h - 1] = 100 * (c[h:n - 1] / o[1:n - h] - 1)
                        f[~R["ok"]] = np.nan; base = pd.Series(f).groupby([yr, R["d"]]).transform("mean").to_numpy(); acc[h].append((f - base)[i])
                w = np.concatenate(wk); t = (pd.to_datetime(w * lab.WEEK, unit="ms").year <= 2022)
                print(f"  {word} {k:.1f} daily ATR in 4h, daily {nm:13s} n={len(w):4d}  " + "  ".join(
                    f"{h}h {m:+.2f} (t {q:+.1f}; {np.nanmean(x[t]):+.1f} / {np.nanmean(x[~t]):+.1f})" for h in H for x in [np.concatenate(acc[h])] for m, q, _ in [cl(x, w)]))
    print("in brackets after the t: 2020-22 / 2023-24")
