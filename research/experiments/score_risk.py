"""What it is like to trade the score with the flip exit: losing runs, drawdown in R, exits, sides by year, wider error bars.
    python score_risk.py
"""
from score_checks import *


def dd(x): c = np.cumsum(x); return float((np.maximum.accumulate(np.concatenate([[0], c])) - np.concatenate([[0], c])).max())
def streak(x): m = k = 0; return max([(k := k + 1 if v <= 0 else 0) for v in x], default=0)


if __name__ == "__main__":
    DD = {s: hourly(s) for s in lab.MAJORS}
    T = pd.concat([flip(s, 30, -30, 5, 0, D=DD[s]) for s in lab.MAJORS]); T = T[T.why != "END"]; T["y"] = year(T.t)
    print("exits", T.why.value_counts(normalize=True).round(2).to_dict(), "| net R when stopped", round(T[T.why == "SL"].net.mean(), 2), "| when the score flipped", round(T[T.why == "SCORE"].net.mean(), 2), "| median trade", round(T.net.median(), 2), "| cost per trade", round((T.gross - T.net).mean(), 3))
    print("side by year\n" + T.pivot_table(index="dir", columns="y", values="net", aggfunc=["mean", "size"]).round(3).to_string())
    for weeks in (1, 4, 13):
        u, inv = np.unique(T.t.to_numpy() // (weeks * lab.WEEK), return_inverse=True); e = np.bincount(inv, T.net - T.net.mean()); print(f"error bars from blocks of {weeks} weeks: t = {T.net.mean() / (np.sqrt((e ** 2).sum()) / len(T)):.1f}")
    for s, q in T.sort_values("exit_i").groupby("sym"):
        print(s, f"R a year {q.net.sum() / ((q.t.max() - q.t.min()) / 3.156e10):+.0f}  largest drawdown {dd(q.net.to_numpy()):.0f}R  longest losing run {streak(q.net.to_numpy())}  time in market {q.hold_h.sum() / ((q.t.max() - q.t.min()) / 3.6e6):.0%}  years with a loss {int((q.groupby('y').net.sum() < 0).sum())}/{q.y.nunique()}")
    T["end"] = [DD[s]["t"][x] for s, x in zip(T.sym, T.exit_i)]; m = T.sort_values("end"); mo = T.groupby(pd.to_datetime(T.end, unit="ms").dt.to_period("Q")).net.sum()
    print(f"ten coins together: {m.net.sum() / 5:.0f}R a year, largest drawdown {dd(m.net.to_numpy()):.0f}R, losing quarters {(mo < 0).sum()}/{len(mo)}:", mo.round(0).to_dict() and {str(k): int(v) for k, v in mo.items()})
    old = ["move4h", "macd4h", "macd1d", "rsi1h", "btctr4", "btctrd", "pos7d", "pos30d"]
    for nm, names in (("picked up to 2022", old), ("final eight", READ)):
        q = pd.concat([flip(s, 30, -30, 5, 0, D=DD[s], names=names) for s in lab.MAJORS]); q = q[year(q.t) >= 2023]; lab.trial(FAM, f"1h flip exit, {nm}, judged 2023-2024", q, dict(names=names)); print("       long", round(q[q.dir == 1].net.mean(), 3), "short", round(q[q.dir == -1].net.mean(), 3))
