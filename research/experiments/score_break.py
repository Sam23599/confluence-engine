"""Attempts to break the trend score with its flip exit (long at +30, short at -30, leave at the opposite signal, stop 5 ATR).
    python score_break.py
1 placebo: the same score moved in time by the same random 60 days to 4 years for every coin. Keeps the exits, the fat
  tails, the market's drift and the coins' common moves; only the timing is wrong.   2 late: act 1, 6, 24 hours late.
3 wins cut at 10R and 5R.   4 each trade minus what the coin paid on average for the same side and hours.   5 per coin.
"""
from score_checks import *

if __name__ == "__main__":
    DD = {s: hourly(s) for s in lab.MAJORS}; SC = {s: score(DD[s]) for s in lab.MAJORS}
    run = lambda S, thr=30, x0=-30, stop=5: pd.concat([flip(s, thr, x0, stop, 0, D=DD[s], s1=S[s]) for s in lab.MAJORS])
    base = run(SC); ok = base[base.why != "END"]; real = ok.net.mean(); tot = ok.net.sum(); rng = np.random.default_rng(4)
    st = lab.summary(ok, boot=0); print("base", lab.line({**st, "lo": 0, "hi": 0}))

    def moved(k):                                                                 # roll inside the traded span of each coin
        out = {}
        for s in lab.MAJORS:
            a = np.flatnonzero((DD[s]["t"] >= lab.START) & (np.arange(len(SC[s])) >= lab.WARMUP["1h"])); v = SC[s].copy(); v[a] = np.roll(v[a], k % len(a)); out[s] = v
        return out
    null = []
    for k in rng.integers(24 * 60, 24 * 365 * 4, 300):
        q = run(moved(int(k))); q = q[q.why != "END"]; z = lab.summary(q, boot=0); null.append((z["net"], z["t"], q.net.sum(), q[q.dir == 1].net.mean(), q[q.dir == -1].net.mean()))
    N = np.array(null); L, H = ok[ok.dir == 1].net.mean(), ok[ok.dir == -1].net.mean()
    print(f"1 placebo x300: net mean {N[:, 0].mean():+.3f}, 95th pct {np.quantile(N[:, 0], .95):+.3f}, best {N[:, 0].max():+.3f} | real {real:+.3f}, beaten by {(N[:, 0] >= real).mean():.3f} of placebos | "
          f"t: 95th pct {np.quantile(N[:, 1], .95):+.1f}, real {st['t']:+.1f}, beaten by {(N[:, 1] >= st['t']).mean():.3f}\n"
          f"          long: placebo {N[:, 3].mean():+.3f}, real {L:+.3f}, beaten by {(N[:, 3] >= L).mean():.3f} | short: placebo {N[:, 4].mean():+.3f}, real {H:+.3f}, beaten by {(N[:, 4] >= H).mean():.3f}")
    for lag in (1, 6, 24):
        q = run({s: np.concatenate([np.zeros(lag), SC[s][:-lag]]) for s in lab.MAJORS}); lab.trial(FAM, f"1h trend score flip exit, {lag}h late", q, dict(lag=lag))
    for cap in (10, 5):
        c = ok.copy(); c["net"] = c.net.clip(upper=cap); z = lab.summary(c, boot=0); print(f"3 wins cut at {cap}R: net {z['net']:+.3f} t {z['t']:+.1f}", z["by_year"], "long", round(c[c.dir == 1].net.mean(), 3), "short", round(c[c.dir == -1].net.mean(), 3))
    adj = []
    for s in lab.MAJORS:
        b = lab.bars(s, "1h"); q = ok[ok.sym == s].copy(); a = (b["t"] >= lab.START) & (np.arange(len(b["c"])) >= lab.WARMUP["1h"]); r = np.diff(b["c"], prepend=np.nan) / lab.shift(b["c"], 1)
        q["raw"] = q.net; q["net"] = q.net - q.dir * np.nanmean(r[a]) * q.hold_h / q.riskpct; adj.append(q)
    q = pd.concat(adj); z = lab.summary(q, boot=0); print(f"4 minus the coin's average drift: net {z['net']:+.3f} t {z['t']:+.1f} | long {q[q.dir == 1].net.mean():+.3f} short {q[q.dir == -1].net.mean():+.3f}", z["by_year"])
    g = ok.groupby("sym").agg(n=("net", "size"), net=("net", "mean"), win=("net", lambda x: 100 * (x > 0).mean()), best=("net", "max"), risk_pct=("riskpct", lambda x: 100 * x.median()))
    g["long"], g["short"] = ok[ok.dir == 1].groupby("sym").net.mean(), ok[ok.dir == -1].groupby("sym").net.mean(); g["without_top3"] = ok.groupby("sym").net.apply(lambda x: x.sort_values()[:-3].mean()); print("5\n" + g.round(2).to_string())
    top = ok.sort_values("net").tail(10); print("share of all profit from the 10 best trades", round(top.net.sum() / tot, 2), "from the best 1%", round(ok.net.sort_values().tail(len(ok) // 100).sum() / tot, 2))
