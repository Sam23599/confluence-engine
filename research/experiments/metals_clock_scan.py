"""Are there more strong time windows than chance would give? Every window from any half hour to any later half hour of the day (closed hour left out), for all
days and for each weekday, in the metals and in the oils. A window PASSES when the average move is 0.08% or more in the same direction in both halves and in
both markets. The same count is made on 200 copies of the data in which every week keeps its moves but gets a random sign (all markets the same sign), which
destroys any drift tied to the clock and keeps everything else. Oil without the days of contract change.

    python experiments/metals_clock_scan.py          a few seconds"""
from metals_clock import *
from metals_clock_oil import change_days


def cube(s, marks):
    b = ny(M.load(s)); D = days(b); a = b["at"][:, marks]; return D, np.where(a >= 0, np.log(b["o"])[a], np.nan)


def count(X, w, y, wd, pairs, flips):
    """X: list of (days x marks) price tables on the same days. Returns for each flip the number of windows that pass, and the list for flip 0 (the real data)."""
    lo, hi = pairs; h1 = y < 2014; out = np.zeros(flips.shape[0], int); real = []
    for g in [None, 0, 1, 2, 3, 4]:
        q = np.ones(len(y), bool) if g is None else wd == g; W = np.unique(w[q], return_inverse=True)[1]; nw = W.max() + 1; tot = None
        parts = []
        for x in X:
            r = (x[q][:, hi] - x[q][:, lo]) * 100; ok = np.isfinite(r); r = np.where(ok, r, 0)
            for hh in (h1[q], ~h1[q]): parts.append((np.stack([np.bincount(W[hh], r[hh, k], nw) for k in range(r.shape[1])]), np.maximum(ok[hh].sum(0), 1)))        # pairs x weeks
        for f in range(flips.shape[0]):
            sg = flips[f, :nw]; a = np.stack([(S @ sg) / n for S, n in parts]); hit = (np.abs(a).min(0) >= .08) & (np.abs(np.sign(a).sum(0)) == len(parts)); out[f] += hit.sum()
            if f == 0: real += [(("all", "Mon", "Tue", "Wed", "Thu", "Fri")[0 if g is None else g + 1], int(lo[k]), int(hi[k]), a[:, k].round(2).tolist()) for k in np.flatnonzero(hit)]
    return out, real


if __name__ == "__main__":
    marks = np.arange(12, 288, 6); lo, hi = np.triu_indices(len(marks), 1); rng = np.random.default_rng(1); clk = lambda k: f"{(17 + marks[k] // 12) % 24:02d}:{marks[k] % 12 * 5:02d}"
    print("windows per group:", len(lo), " groups: all days + 5 weekdays, metals and oils: ", 12 * len(lo), "cells")
    for nm, mk in (("metals", METALS), ("oil", OILS)):
        T = [cube(s, marks) for s in mk]; common = T[0][0].index.intersection(T[1][0].index); common = common[~np.isin(common, change_days())] if mk is OILS else common; X = [x[np.isin(D.index, common)] for D, x in T]; D = T[0][0].loc[common]; w = (common.to_numpy() + 3) // 7
        F = rng.choice([1, -1], (201, 700)); F[0] = 1; n, real = count(X, w, D.year.to_numpy(), D.wd.to_numpy(), (lo, hi), F)
        print(f"\n{nm}: {n[0]} windows pass; with random signs per week {n[1:].mean():.0f} on average, {np.percentile(n[1:], 95):.0f} at the 95th percentile, chance of at least as many {np.mean(n[1:] >= n[0]):.2f}")
        for g in ("all", "Mon", "Tue", "Wed", "Thu", "Fri"):
            z = sorted([r for r in real if r[0] == g], key=lambda r: -min(map(abs, r[3])))
            print("  ", g, len(z), "|", "; ".join(f"{clk(r[1])}-{clk(r[2])} {r[3]}" for r in z[:4]))
