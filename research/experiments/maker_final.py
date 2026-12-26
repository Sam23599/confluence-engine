"""Facts for the write-up, from saved trades only (no new rules): the hot-market fall split by daily trend, by the fast fall, by year,
coin and concentration; harsher costs; and the list of rules whose sign depends on the fee. Needs the other maker scripts to have run."""
import json
from maker_sim import *
from maker_overlap import job, q

if __name__ == "__main__":
    P = {s: job(s).set_index("i") for s in lab.MAJORS}
    R = pd.read_pickle(f"{OUT}/hotfall.pkl"); ff = pd.read_pickle(f"{OUT}/fastfall.pkl")["5m ff market entry"][0]
    for nm in ("hot fall centre", "hot fall ATR 1.5x its 30-day mean", "hot fall rolling hour"):
        t = R[nm][0]; t = t[t.why != "END"]
        t = pd.concat([g.assign(**{k: P[s][k].reindex(g.i).to_numpy() for k in ("day", "ff", "atr_pct")}) for s, g in t.groupby("sym")]); off = ~t.ff.astype(bool)
        print("\n" + nm)
        for lab_, m in (("daily up", t.day == 1), ("daily mixed", t.day == 0), ("daily down", t.day == -1), ("fast fall on in last hour", ~off), ("fast fall off", off), ("fast fall off, daily up", off & (t.day == 1)), ("fast fall off, not daily up", off & (t.day != 1)), ("2023-24, fast fall off", off & (t.t >= pd.Timestamp("2023-01-01").value // 10**6))):
            print(f"   {lab_:28s}", q(t[m]))
        y = pd.to_datetime(t.t, unit="ms").dt.year; print("   by year", {int(k): (round(float(g.net.mean()), 3), len(g)) for k, g in t.groupby(y)})
        print("   by coin", {k: (round(float(g.net.mean()), 3), len(g)) for k, g in t.groupby("sym")})
        w = t.groupby(t.t // lab.WEEK).net.sum(); print("   weeks", len(w), "positive", round(float((w > 0).mean()), 2), "| share of total R from best 5 weeks", round(float(w.nlargest(5).sum() / w.sum()), 2), "| best 10", round(float(w.nlargest(10).sum() / w.sum()), 2))
        for m in (.0007, .0012, .0022): print(f"   market fill costs {100 * m:.2f}% a side: net {fees(t, LIMIT, m).mean():+.3f}", end="")
        print("\n   median 1h ATR %", round(float(t.atr_pct.median()), 2), "| median stop distance %", round(float(100 / t.lev.median()), 2), "| exits", t.why.value_counts(normalize=True).round(2).to_dict())
    n, flips = 0, []
    for l in open(lab.REGISTRY):
        d = json.loads(l)
        if d["family"] == "maker":
            n += 1; p, r = d["params"], d["result"]
            if r.get("n", 0) >= 5 and r["net"] > 0 and p.get("net_flat14", 1) <= 0: flips.append((d["name"], r["n"], r["net"], p["net_flat14"], r["t"], p["breakeven_pct"]))
    print("\nvariants logged:", n, "\npositive with limit fees, not at 0.14%:"); [print("  ", *f) for f in flips]
    L = [json.loads(l) for l in open(lab.REGISTRY)]; L = [d for d in L if d["family"] == "maker" and d["result"].get("n", 0) >= 5]
    be = lambda key: [(d["name"], d["params"]["breakeven_pct"], d["params"]["fill_rate"], d["result"]["n"]) for d in L if key(d["name"])]
    for nm, key in (("resting bids, day up", lambda s: s.startswith("5m bid -")), ("offers", lambda s: s.startswith("5m offer")), ("bands", lambda s: s.startswith(("5m bb", "5m kc", "15m bb"))), ("levels", lambda s: "low4" in s or "low1d" in s)):
        x = be(key); v = np.array([a[1] for a in x]); print(f"{nm:22s} {len(x)} variants, break-even cost % min {v.min():+.3f} median {np.median(v):+.3f} max {v.max():+.3f}")
