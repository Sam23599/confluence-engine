"""The compact score on the three charts, its ranking table, and what it does to v1's setups.
    python score_charts.py charts 5m|15m|1h       flip exit and trailing exits
    python score_charts.py rank                   score bucket against the next 2 days and against R, 1-hour chart
    python score_charts.py v1 5m|15m|1h           v1 setups split by the score in the setup's direction
    python score_charts.py fewer                  the same rule with 4 or 5 readings
"""
from score_checks import *


def one(j):
    sym, tf, what = j; D = hourly(sym)
    if what == "flip": return flip(sym, 30, -30, 5, 0, D=D, tf=tf)
    return trades(sym, tf, 30, lab.replace(WIDE, trail_atr=float(what)), 3, D=D)


def rank(P, label, y0):
    """Every fourth hour, both sides, each trade on its own. Bucket = score seen from the trade's side."""
    G = pd.read_parquet(os.path.join(TMP, "grid_1h.parquet"), columns=["sym", "i", "t", "dir", "gross", "net", "filled", "why", "y48"]); G = G[(year(G.t) >= y0)].copy()
    G["s"] = 0.0
    for s in lab.MAJORS: q = G.sym == s; G.loc[q, "s"] = G.loc[q, "dir"] * P[s][G.loc[q, "i"].to_numpy(int)]
    w8 = []
    for s in lab.MAJORS:
        b = lab.bars(s, "1h"); q = G[G.sym == s]; w = wide_trades(b, q["i"].to_numpy(int), q["dir"].to_numpy(int), lab.atr(b["h"], b["l"], b["c"]), lab.replace(WIDE, trail_atr=8.0)); w.index = q.index; w8.append(w[["gross", "net"]])
    G[["g8", "n8"]] = pd.concat(w8); G = G[G.filled & (G.why != "END")]
    b = pd.cut(G.s, [-101, -60, -40, -20, 0, 20, 40, 60, 101]); wk = G.t.to_numpy() // lab.WEEK
    T = G.groupby(b, observed=True).agg(n=("net", "size"), move2d=("y48", lambda x: x.clip(-3, 3).mean()), gross_t5=("gross", "mean"), net_t5=("net", "mean"), gross_t8=("g8", "mean"), net_t8=("n8", "mean"))
    T["net_long_t5"] = G[G.dir == 1].groupby(pd.cut(G.s[G.dir == 1], b.cat.categories), observed=True).net.mean(); T["net_short_t5"] = G[G.dir == -1].groupby(pd.cut(G.s[G.dir == -1], b.cat.categories), observed=True).net.mean()
    k = b.cat.codes.to_numpy(float)[:, None]
    tt = {c: round(float(cluster_t(k, G[c].clip(-3 if c == "y48" else -2, 3 if c == "y48" else 10).fillna(0).to_numpy(), wk)[1][0]), 1) for c in ("y48", "gross", "net", "g8", "n8")}
    print(f"\n{label}   slope t-values {tt}\n" + T.round(3).to_string())


def v1(tf):
    e = pd.read_parquet(os.path.join(TMP, f"ev_{tf}.parquet")); e["s"] = 0.0
    for s in lab.MAJORS:
        D = hourly(s); q = e.sym == s; tc = e.loc[q, "t"].to_numpy() + lab.STEP[tf]; j = np.searchsorted(D["t"] + 3_600_000, tc, side="right") - 1
        e.loc[q, "s"] = e.loc[q, "dir"] * score(D)[j]
    for p, nm in (("v", "v1 exits"), ("w", "wide trail 5")):
        r = view(e, p); r = r[r.why != "END"]; r["s"] = e["s"]; f = r[r.filled]; b = pd.cut(f.s, [-101, -40, -20, 0, 20, 40, 101])
        t = cluster_t(f.s.to_numpy()[:, None], f.gross.clip(-2, 6).to_numpy(), f.t.to_numpy() // lab.WEEK)[1][0]
        print(f"{tf} {nm}: slope t {t:+.1f} | " + "  ".join(f"{k}: n {len(x)} g {x.gross.mean():+.3f} net {x.net.mean():+.3f}" for k, x in f.groupby(b, observed=True)))
        lab.trial(FAM, f"{tf} v1 setups with trend score >= 30, {nm}", lab.one_at_a_time(r[r.s >= 30]), dict(tf=tf, exits=p, thr=30))


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "charts":
        tf = sys.argv[2]
        for x in ("flip", 8, 5):
            tr = pd.concat(lab.pmap(one, [(s, tf, x) for s in lab.MAJORS], 2)); lab.trial(FAM, f"{tf} trend score, " + ("flip exit stop 5" if x == "flip" else f"stop 3 trail {x}"), tr, dict(tf=tf, thr=30, exit=str(x))); split(tr)
    if what == "rank":
        DD = {s: hourly(s) for s in lab.MAJORS}
        rank({s: past_score(DD[s]) for s in lab.MAJORS}, "walk-forward lists, 2021-2024", 2021); rank({s: score(DD[s]) for s in lab.MAJORS}, "final eight, 2020-2024", 2020)
    if what == "v1": v1(sys.argv[2])
    if what == "fewer":
        DD = {s: hourly(s) for s in lab.MAJORS}
        for names in (["rsi4h", "pos30d", "btctr", "macd1d"], ["move4h", "rsi4h", "macd1d", "btctr", "pos30d"], ["macd4h", "macd1d", "btctr", "pos30d"]):
            tr = pd.concat([flip(s, 30, -30, 5, 0, D=DD[s], names=names) for s in lab.MAJORS]); lab.trial(FAM, "1h flip exit, only " + "+".join(names), tr, dict(names=names)); split(tr)
