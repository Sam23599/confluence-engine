"""Question 2: main edition 2.3, its trades sorted by the premium and by DVOL at the signal candle's close.   python -m experiments.outside_main [own] [market] [corrected] [dvol]

Results per unit of risk: a short counts half. `rest` = the trades the filter throws out, `all` = every trade with a reading (what a random choice of as many trades would make on average).
For DVOL also `calm`: the trades with the lowest rank of the 1h ATR in % within 720 hours, as many as the filter keeps."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from experiments import oi_core as O, outside_core as X


def years(d): return X.years({"v": "v30", "p": "p", "c": "p", "m": "mp"}[d])


def put(name, d, m, need, calm=False, note="", part="discovery", fam="2 main", **p):
    """Log the kept trades and print them next to the rest (and to as many calm ones)."""
    a, b = d[m], d[~m]; v, s = X.wversus(a, b), X.wversus(a); y = X.years(need, part); f5 = five(a); q = lab.trial("outside " + fam, name if part == "discovery" else f"{part} {name}", a, p | dict(risk_mean=X.wmean(a), risk_t=s["t"], rest=X.wmean(b), diff=v["diff"], diff_t=v["t"]), where=part, quiet=True)
    o = f"{name:46s} n={len(a):5d} {len(a) / y:5.1f}/yr win {q['win']:3.0f}% net {X.wmean(a):+.3f} t {s['t']:+4.1f} wks {q['weeks']:3d} | rest n={len(b):5d} {X.wmean(b):+.3f} | all {X.wmean(d):+.3f} | kept minus rest {v['diff']:+.3f} t {v['t']:+4.1f} (needs {v['see']:.2f}) | best 5 weeks {f5:.0%}"
    if calm: c = d.sort_values("calm", kind="stable").iloc[:len(a)]; w = X.wversus(a, c); o += f" | calm by ATR, as many: {X.wmean(c):+.3f}, minus this {w['diff']:+.3f} t {w['t']:+.1f}"; lab.trial("outside yardstick", f"{'' if part == 'discovery' else part + ' '}calm by ATR for {name}", c, dict(risk_mean=X.wmean(c)), where=part, quiet=True)
    print(o + ("  " + note if note else ""), flush=True); return a


def five(t): g = (t.w * t.net).groupby(t.t // lab.WEEK).sum().sort_values(ascending=False); return g.iloc[:5].sum() / g.sum()
def halves(a): return " ".join(f"{nm} {a.net[a.dir == s].mean():+.2f} ({(a.dir == s).sum()})" for nm, s in (("long", 1), ("short", -1)))


if __name__ == "__main__":
    want = sys.argv[1:] or ["own", "market", "corrected", "dvol"]; t = X.main_trades(); print(f"main 2.3 on discovery: {len(t)} trades, {X.wmean(t):+.3f} R per unit of risk (known: 1790 and +0.569)\n")
    for who, a in (("own", ""), ("market", "m")):
        if who not in want: continue
        for what, c in (("level", "p"), ("4h change", "c4"), ("24h change", "c24")): d = t[np.isfinite(t[a + c])].reset_index(drop=True); m = d.dir * d[a + c] > 0; put(f"{who} premium, {what} on the side of the trade", d, m, a + "p", reading=a + c); print(f"{'':10s}kept {halves(d[m])}; rest {halves(d[~m])}")
    if "corrected" in want: d = t[np.isfinite(t.mu)].reset_index(drop=True); m = d.dir * d.mu > 0; put("market premium, USDT rate out, on the side", d, m, "mu", reading="mu"); print(f"{'':10s}kept {halves(d[m])}; rest {halves(d[~m])}\n")
    if "dvol" not in want: raise SystemExit
    for c in ("v30", "v90"):
        d = t[np.isfinite(t[c]) & np.isfinite(t.calm)].reset_index(drop=True)
        for lim in (.67, .33): put(f"DVOL rank {c[1:]} days <= {lim}", d, d[c] <= lim, c, True, reading=c, level=lim)
    d = t[np.isfinite(t.v30) & np.isfinite(t.calm)].reset_index(drop=True); n = int((d.calm <= .67).sum()); L = np.sort(d.v30)[n - 1]; put(f"DVOL rank 30 days <= {L:.2f} (as many as calm .67)", d, d.v30 <= L, "v30", True, reading="v30", level=float(L))
    d = t[np.isfinite(t.v30) & np.isfinite(t.calm) & (t.setup == "B")].reset_index(drop=True); n = int((d.calm <= .67).sum()); L = np.sort(d.v30)[n - 1]; put(f"breakouts only, DVOL rank 30 days <= {L:.2f}", d, d.v30 <= L, "v30", True, reading="v30", level=float(L), setup="B")
    print("\n2 x 2, breakouts (R per unit of risk, trades):\n" + pd.DataFrame({nm: {rw: f"{X.wmean(d[q & p]):+.3f} ({(q & p).sum()})" for rw, p in ((f"DVOL rank <= {L:.2f}", d.v30 <= L), ("DVOL rank above", d.v30 > L))} for nm, q in (("ATR rank <= 0.67", d.calm <= .67), ("ATR rank above", d.calm > .67))}).to_string() + "\n")
    d = t[np.isfinite(t.vrp) & np.isfinite(t.calm)].reset_index(drop=True); mid = d.vrp.median(); put(f"DVOL / realised above its middle ({mid:+.2f})", d, d.vrp > mid, "v30", True, reading="vrp", level=float(mid))
