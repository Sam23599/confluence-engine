"""The scan of metals_clock_scan.py once more, but split by what is known when the window starts: price below or above the mean of its last 20 daily closes,
yesterday up or down, and the four mixtures. A window passes when the average move is 0.08% or more in the same direction in both halves and in both markets;
the count is compared with 200 copies in which every week gets a random sign. Only windows that start and end while a person in India is awake. Oil without the days of contract change.

    python experiments/metals_clock_states.py          a few seconds"""
from metals_clock import *
from metals_clock_oil import change_days

STATES = {"below": (-1, 0), "above": (1, 0), "after up day": (0, 1), "after down day": (0, -1), "below, up day": (-1, 1), "below, down day": (-1, -1), "above, up day": (1, 1), "above, down day": (1, -1)}


def table(s, marks):
    b = ny(M.load(s)); D = days(b); a = b["at"][:, marks]; P = np.where(a >= 0, np.log(b["o"])[a], np.nan); last = np.where(a > 0, b["c"][a - 1], np.nan)
    return D, P, np.sign(last - D.ma20.to_numpy()[:, None]), np.sign(D.ret1.to_numpy())[:, None] * np.ones((1, len(marks)))


if __name__ == "__main__":
    marks = np.arange(HANDS[0] // 5, HANDS[1] // 5 + 1, 6); lo, hi = np.triu_indices(len(marks), 1); clk = lambda k: f"{(17 + marks[k] // 12) % 24:02d}:{marks[k] % 12 * 5:02d}"
    F = np.random.default_rng(1).choice([1, -1], (201, 700)); F[0] = 1; print(len(lo), "windows x", len(STATES), "states x 2 pairs =", 2 * len(STATES) * len(lo), "cells")
    for nm, mk in (("metals", METALS), ("oil", OILS)):
        T = [table(s, marks) for s in mk]; com = T[0][0].index.intersection(T[1][0].index); com = com[~np.isin(com, change_days())] if mk is OILS else com; y = pd.to_datetime(com * M.DAY, unit="ms").year.to_numpy(); w = (com.to_numpy() + 3) // 7; W = w - w.min(); nw = W.max() + 1; total = np.zeros(201, int)
        for st, (tr, up) in STATES.items():
            parts = []
            for D, P, S1, S2 in T:
                q = np.isin(D.index, com); r = (P[q][:, hi] - P[q][:, lo]) * 100; ok = np.isfinite(r)
                if tr: ok &= S1[q][:, lo] == tr
                if up: ok &= S2[q][:, lo] == up
                r = np.where(ok, r, 0)
                for h in (y < 2014, y >= 2014): parts.append((np.stack([np.bincount(W[h], r[h, k], nw) for k in range(r.shape[1])]), np.maximum(ok[h].sum(0), 1)))
            A = np.stack([(S @ F[:, :nw].T) / n[:, None] for S, n in parts]); hit = (np.abs(A).min(0) >= .08) & (np.abs(np.sign(A).sum(0)) == 4); c = hit.sum(0); total += c; k = np.flatnonzero(hit[:, 0]); k = k[np.argsort(-np.abs(A[:, k, 0]).min(0))][:5]
            print(f"{nm:7s}{st:18s}{c[0]:4d} pass (chance: {c[1:].mean():.0f} on average, as many or more in {100 * np.mean(c[1:] >= c[0]):.0f}% of the copies) | " + "; ".join(f"{clk(lo[j])}-{clk(hi[j])} {A[:, j, 0].round(2).tolist()}" for j in k))
        print(f"{nm:7s}all states together: {total[0]} pass, chance {total[1:].mean():.0f} on average, as many or more in {100 * np.mean(total[1:] >= total[0]):.1f}% of the copies")
