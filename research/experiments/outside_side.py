"""Main 2.3 only with the true Coinbase premium of Bitcoin on the side of the trade: what is behind it?   python -m experiments.outside_side [part]

The rule: at the close of the signal's hour, u = middle value over the last hour of ln(Coinbase BTC-USD / (Binance BTC-USDT x Coinbase USDT-USD)). Longs only when u > 0, shorts only when u < 0.
The premium's level moves slowly, so it could be Bitcoin's trend in other words. Yardsticks with as many trades (not variants): Bitcoin's own move over 1, 7 or 30 days on the side of the trade (in
daily ATRs, level by counts), the coin's own 7- and 30-day move, and Bitcoin's daily trend (yes or no). Then a 2 x 2 table, years, setups, and t from blocks of 4 and 8 weeks."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, candidates as C
from evaluate import PARTS
from experiments import outside_core as X


def moves(sym, part):
    """Moves over 1, 7 and 30 days in daily ATRs and the daily trend at each hourly close, by time."""
    k = X.coin(sym, part, "1h"); b = k["b"]; c = b["c"]; return pd.DataFrame({f"d{n}": (c - lab.shift(c, 24 * n)) / k["D"] for n in (1, 7, 30)} | dict(T=k["T"]), index=b["t"])


def tagged(part="discovery"):
    t = X.main_trades(part); m = moves("BTCUSDT", part); q = m.reindex(t.t).reset_index(drop=True)
    for c in m: t["btc_" + c] = q[c]
    own = {s: moves(s, part) for s in PARTS[part][1]}; z = pd.concat([own[s].reindex(g.t).set_axis(g.index) for s, g in t.groupby("sym")]).reindex(t.index)
    for c in m: t["own_" + c] = z[c]
    return t


def blocks(a, b, weeks): return X.wversus(a.assign(t=a.t // weeks), b.assign(t=b.t // weeks))["t"]
def r(t): return f"{X.wmean(t):+.3f} ({len(t)})" if len(t) else "none"


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else "discovery"; t = tagged(part); d = t[np.isfinite(t.mu)].reset_index(drop=True); m = d.dir * d.mu > 0; a, b = d[m].reset_index(drop=True), d[~m].reset_index(drop=True); v = X.wversus(a, b)
    print(f"kept {r(a)}, rest {r(b)}, difference {v['diff']:+.3f}, t by week {v['t']:+.1f}, by 4 weeks {blocks(a, b, 4):+.1f}, by 8 weeks {blocks(a, b, 8):+.1f}")
    y = lambda q: pd.to_datetime(q.t, unit="ms").dt.year; print("by year, kept / rest: " + " | ".join(f"{n}: {r(a[y(a) == n])} / {r(b[y(b) == n])}" for n in sorted(set(y(d)))))
    print("by setup, kept / rest: " + " | ".join(f"{n}: {r(a[a.setup == n])} / {r(b[b.setup == n])}" for n in ("B", "P")) + " || long " + r(a[a.dir == 1]) + " / " + r(b[b.dir == 1]) + ", short " + r(a[a.dir == -1]) + " / " + r(b[b.dir == -1]))
    print("by coin, kept / rest: " + " | ".join(f"{s[:-4]} {r(a[a.sym == s])} / {r(b[b.sym == s])}" for s in PARTS[part][1]))
    h = X.coin("BTCUSDT", part, "1h"); lv = h["live"] & np.isfinite(h["mu"]); up = pd.Series(h["mu"][lv] > 0); print(f"the premium is positive {up.mean():.0%} of the hours; an unbroken stretch lasts {len(up) / ((up != up.shift()).sum()):.0f} hours on average; by year " + " ".join(f"{k}: {g:.0%}" for k, g in up.groupby(pd.to_datetime(h['b']['t'][lv], unit='ms').year).mean().items()))
    q = pd.DataFrame(dict(mu=h["mu"], T=h["T"]) | {c: moves("BTCUSDT", part)[c].to_numpy() for c in ("d1", "d7", "d30")})[lv]; print("rank correlation of the premium with Bitcoin's own state: " + ", ".join(f"{c} {q.mu.corr(q[c], method='spearman'):+.2f}" for c in ("T", "d1", "d7", "d30")))
    print("yardsticks with as many trades:")
    for c in ("btc_d1", "btc_d7", "btc_d30", "own_d7", "own_d30"):
        z = d.assign(s=d.dir * d[c]).sort_values("s", ascending=False, kind="stable"); k, l = z.iloc[:len(a)], z.iloc[len(a):]; w = X.wversus(k, l); lab.trial("outside yardstick", f"{'' if part == 'discovery' else part + ' '}main 2.3, {c} on the side, as many as the premium keeps", k, dict(risk_mean=X.wmean(k)), where=part, quiet=True); print(f"  {c:8s} level {k.s.min():+6.2f}: kept {r(k)}, rest {r(l)}, difference {w['diff']:+.3f} t {w['t']:+.1f} | premium's choice minus this {X.wversus(a, k)['diff']:+.3f} t {X.wversus(a, k)['t']:+.1f}")
    s = d.dir * d.btc_T; print("  Bitcoin's daily trend with the trade / mixed / against: " + " / ".join(r(d[q_]) for q_ in (s == 1, s == 0, s == -1)))
    print("2 x 2, premium on the side (rows) and Bitcoin's 7-day move on the side (columns):"); f = d.dir * d.btc_d7 > 0; print(pd.DataFrame({nm: {rw: r(d[p & q_]) for rw, p in (("premium with", m), ("premium against", ~m))} for nm, q_ in (("BTC week with", f), ("BTC week against", ~f))}).to_string())
