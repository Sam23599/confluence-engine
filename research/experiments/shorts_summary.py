"""Shorts study, part 10: checks on the final short side. No new variants, only trades that were already counted. Discovery, 1h.

    python shorts_summary.py

1. The final shorts written again from their description in the form evaluate.py uses; must give the same trades.
2. Gain over the rule's old shorts, result at twice the cost, trades opened while the fast fall was still on, best five weeks.
3. The account with the final shorts at no, half and full size, and the size with the best Sharpe ratio.
"""
from shorts_core import *
import evaluate
from shorts_account import weekly, boot, row, best_weight, sharpe, fall, YR
from shorts_final import NOTUP, COVER


def final_short(b, btc, rule="breakout", k=1.5):
    """Short side of a rule: only while the daily trend is not up; also out after a 4-hour fall of k daily ATRs."""
    ev, x, A, *lv = RULES[rule](b, btc, side="short")
    n = 4 * 3_600_000 // b["step"]
    T, D = C.ind(b, "1d", C.daily_up), C.ind(b, "1d", lambda z: lab.atr(z["h"], z["l"], z["c"]))
    out = lv[0].copy() if lv else np.zeros(len(b["c"]), np.int8)
    out[lab.shift(b["c"], n) - b["c"] >= k * D] = -1
    return ev[T[ev.i.to_numpy()] < 1], x, A, out                       # NaN (fewer than 200 daily candles) compares False


if __name__ == "__main__":
    B = Bench(); W = {}
    for n in RULES:
        t = B.run(B.signals(n, "short", NOTUP), n, "short", cover=COVER); old = B.run(B.signals(n, "short"), n, "short"); a = closed(t)
        e = pd.concat([evaluate._one((final_short, s, "1h", "discovery", T0, T1, dict(rule=n))) for s in lab.MAJORS], ignore_index=True)
        z = t.merge(e, on=["sym", "i"], how="outer", suffixes=("", "_e"), indicator=True)
        assert (z._merge == "both").all() and np.allclose(z.net, z.net_e, equal_nan=True), n
        q = lab.diff(t, old); on = np.concatenate([np.nan_to_num(B.R[s]["fall4"])[g.i.to_numpy()] >= 1.5 for s, g in a.groupby("sym", sort=False)])
        o = pd.concat([g for _, g in a.groupby("sym", sort=False)]); w = a.groupby(a.t // lab.WEEK).net.agg(["sum", "size"]).sort_values("sum").iloc[-5:][::-1]
        why = a.why.value_counts(normalize=True)
        print(f"{n:9s} same trades when written again. final minus old shorts {q['diff']:+.3f} [{q['lo']:+.2f},{q['hi']:+.2f}] chance {q['p_better']:.2f}; twice the cost {(2 * a.net - a.gross).mean():+.3f}; "
              f"stop size {100 * a.riskpct.median():.1f}% of price; opened during a fast fall {on.sum()} trades, {o.net[on].mean() if on.any() else 0:+.2f}R each; covered by the fast fall or flip {100 * why.get('FLIP', 0):.0f}%")
        print("          best weeks: " + ", ".join(f"{pd.to_datetime(k * lab.WEEK, unit='ms'):%d %b %Y} {r['sum']:+.0f}R ({int(r['size'])})" for k, r in w.iterrows()) + f"; all others together {a.net.sum() - w['sum'].sum():+.0f}R")
        W[n] = weekly(B, B.run(B.signals(n, "long"), n, "long")), weekly(B, t)
    W["all four"] = tuple(np.sum([W[n][k] for n in RULES], 0) for k in (0, 1))
    print("\nR of the account, ten coins, 1 R per long            2020    2021    2022    2023    2024")
    for n, (l, s) in W.items():
        print(n); row("longs only", l); row("final shorts alone", s)
        for w in (.5, 1.0):
            p, lo, hi = boot(l, s, w); row(f"longs + {w:.1f} x final shorts", l + w * s); print(f"      Sharpe better in {100 * p:.0f}% of resamples, change {lo:+.2f} to {hi:+.2f}")
        print(f"      correlation {np.corrcoef(l, s)[0, 1]:+.2f}, best size {best_weight(l, s):.2f} (20-22 {best_weight(l[YR <= 2022], s[YR <= 2022]):.2f}, 23-24 {best_weight(l[YR >= 2023], s[YR >= 2023]):.2f})", flush=True)
