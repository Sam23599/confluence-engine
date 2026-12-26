"""Can any weighting of the readings rank v1's setups? Fit on the years before, judge on the next year.
    python score_walk.py 1h full      six models, both exits       python score_walk.py 15m      four models
For each model: how much gross R rises from one fifth of the score to the next, then the trades in the top fifth (limits
taken from the fit years) with one position at a time per coin. Rank correlation is printed too, but it misleads for the
trailing exit: there a better score means fewer but larger wins.
"""
import sys, warnings
from sklearn.linear_model import LogisticRegression
from score_core import *
warnings.filterwarnings("ignore")


def walk(d, p, cols, how):
    """Score of every judged row, plus the fit-year limits of the five buckets. how: raw | ridge | logit | pick"""
    r = view(d, p); r = r[r.why != "END"]; q = d.loc[r.index]
    t, fil = q["t"].to_numpy(), r["filled"].to_numpy(bool)
    y = r["gross"].clip(-2, 6).to_numpy()
    out, notes = [], []
    for Y, a, z in folds(t):
        a = a & fil
        if how == "raw":
            s = q[cols[0]].to_numpy(float)
        else:
            S = Scaler(q[cols][a]); A, wk = S(q[cols][a]), t[a] // lab.WEEK; use = np.arange(len(cols))
            if how == "logit":
                w = LogisticRegression(C=1.0 / a.sum(), max_iter=500).fit(A, r["net"].to_numpy()[a] > 0).coef_[0]
            else:
                if how == "pick":
                    use, _ = pick(A, y[a], wk, cols)
                w = np.zeros(len(cols)); w[use] = ridge(A[:, use], y[a])
                if how == "pick": notes.append((Y, {cols[k][2:]: round(float(w[k]), 3) for k in use}))
            s = np.full(len(q), np.nan); s[a | z] = S(q[cols][a | z]) @ w
        lim = np.quantile(s[a], [.2, .4, .6, .8])
        o = r[z].copy(); o["s"], o["bucket"] = s[z], 1 + np.searchsorted(lim, s[z], side="right"); out.append(o)
    return pd.concat(out), notes


def report(tf, p, name, o):
    f = o[o.filled]; yr = year(f["t"])
    y, wk = f["gross"].clip(-2, 6).to_numpy(), f["t"].to_numpy() // lab.WEEK
    b = f["bucket"].to_numpy(float)[:, None]
    per = " ".join(f"{cluster_t(b[yr == Y], y[yr == Y], wk[yr == Y])[0][0]:+.3f}" for Y in YEARS)
    slope, t = cluster_t(b, y, wk)
    print(f"   R gained per fifth, by year {per}   all {slope[0]:+.3f} (t {t[0]:+.1f}), rank corr {ic(f.s, f.gross):+.3f} | gross by fifth " +
          " ".join(f"{f.gross[f.bucket == k].mean():+.3f}" for k in range(1, 6)))
    lab.trial(FAM, f"{tf} v1 setups, {dict(v='v1 exits', w='wide trail')[p]}, {name}, top fifth", lab.one_at_a_time(o[o.bucket == 5]),
              dict(tf=tf, exits=p, model=name, judged="2021-2024 walk-forward"))


if __name__ == "__main__":
    tf, full = sys.argv[1], len(sys.argv) > 2
    d = pd.read_parquet(os.path.join(TMP, f"ev_{tf}.parquet"))
    C = ["c_" + k for k in PTR if k != "orb" or tf != "1h"]; X = [c for c in d if c.startswith("x_")]
    M = [("v1 score", ["score"], "raw"), ("18 pointers refitted", C, "ridge"), ("all readings", X, "ridge"), ("best 8", X + C, "pick")]
    if full:
        M += [("readings and pointers", X + C, "ridge"), ("all readings, win or loss", X, "logit")]
    for p in "vw":
        base, _ = walk(d, p, ["score"], "raw")
        lab.trial(FAM, f"{tf} v1 setups, {dict(v='v1 exits', w='wide trail')[p]}, no score", lab.one_at_a_time(base), dict(tf=tf, exits=p, judged="2021-2024"))
        for name, cols, how in M:
            o, notes = walk(d, p, cols, how)
            report(tf, p, name, o)
            for n in notes: print("     picked before", n[0], n[1])
