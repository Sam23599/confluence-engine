"""The numbers behind the write-up, from saved trades only (nothing is logged): each candidate with its yardstick, the limit order against
the market order on the same signal, and what a limit order saves in fees against what it loses in gross result."""
from maker_sim import *

if __name__ == "__main__":
    P = {k: pd.read_pickle(f"{OUT}/{k}.pkl") for k in ("fastfall", "resting", "bands", "scalps", "through", "hotfall")}
    g = lambda blk, nm: P[blk][nm][0][lambda x: x.why != "END"]
    C5 = [("5m fast fall, market", ("fastfall", "5m ff market entry"), ("scalps", "random fall-type market 4h")), ("5m fast fall, limit at close", ("fastfall", "5m ff limit -0U 5m"), ("through", "random ff limit -0U 5m")),
          ("5m level bid 0.7D", ("resting", "5m bid at 4h fall 0.7D"), ("resting", "random 5m stop1.5 4h")), ("5m level bid 1.0D", ("resting", "5m bid at 4h fall 1.0D"), ("resting", "random 5m stop1.5 4h")),
          ("5m level bid 1.25D", ("resting", "5m bid at 4h fall 1.25D"), ("resting", "random 5m stop1.5 4h")), ("15m fast fall, limit at close", ("fastfall", "15m ff limit -0U 15m"), ("bands", "random 15m stop1.5 4h")),
          ("5m hot fall", ("hotfall", "hot fall centre"), ("hotfall", "slid hot fall centre")), ("15m hot fall", ("hotfall", "hot fall 15m centre"), ("hotfall", "slid hot fall 15m centre"))]
    for nm, a, y in C5:
        t, z = g(*a), g(*y); s = lab.summary(t); yr = pd.to_datetime(t.t, unit="ms").dt.year
        print(f"\n{nm}\n  ", lab.line(s), f"\n   by year {({int(k): (round(float(q.net.mean()), 3), len(q)) for k, q in t.groupby(yr)})}\n   halves {halves(t)} | without best 5 weeks {less_best(t):+.3f} | at 0.14% {flat(t).mean():+.3f}"
              f" | break-even {100 * t.gross.mean() / t.lev.mean():.3f}% | stop distance median {100 / t.lev.median():.2f}% | exits {t.why.value_counts(normalize=True).round(2).to_dict()}\n   yardstick {z.net.mean():+.3f} (n {len(z)}), gap {lab.diff(t, z)}")
    print("\nlimit at the close minus market, same signal:", {k: lab.diff(g(b, l), g(b, m)) for k, b, l, m in (("5m 1.0D", "fastfall", "5m ff limit -0U 5m", "5m ff market entry"), ("15m 1.0D", "fastfall", "15m ff limit -0U 15m", "15m ff market entry"),
          ("5m 0.7D", "fastfall", "5m ff fall 0.7 limit -0U 5m", "5m ff fall 0.7 market"), ("5m 0.5D", "fastfall", "5m ff fall 0.5 limit -0U 5m", "5m ff fall 0.5 market"), ("5m 0.3D", "scalps", "5m fall 0.3 limit", "5m fall 0.3 market"))})
    print("\nwhat a limit at the signal close saves and loses, % of price per trade")
    for k, b, l, m in ((.2, "scalps", "5m fall 0.2 limit", "5m fall 0.2 market"), (.3, "scalps", "5m fall 0.3 limit", "5m fall 0.3 market"), (.4, "scalps", "5m fall 0.4 limit", "5m fall 0.4 market"),
                       (.5, "fastfall", "5m ff fall 0.5 limit -0U 5m", "5m ff fall 0.5 market"), (.7, "fastfall", "5m ff fall 0.7 limit -0U 5m", "5m ff fall 0.7 market"), (1.0, "fastfall", "5m ff limit -0U 5m", "5m ff market entry")):
        L, M = g(b, l), g(b, m); be = lambda t: 100 * t.gross.mean() / t.lev.mean(); paid = lambda t: 100 * (t.gross - t.net).mean() / t.lev.mean()
        print(f"   fall {k}: gross market {be(M):.3f} limit {be(L):.3f} -> lost {be(M) - be(L):.3f} | fees market {paid(M):.3f} limit {paid(L):.3f} -> saved {paid(M) - paid(L):.3f} | net R market {M.net.mean():+.3f} limit {L.net.mean():+.3f}")
    t = g("through", "ff limit -0U 5m | through 0.00%"); print("\nfast-fall limit filled at touch: as logged", round(fees(t).mean(), 4), "| every entry at the limit fee", round((t.gross - (LIMIT + np.where(t.lim_out, LIMIT, MARKET)) * t.lev).mean(), 4), "| gross", round(t.gross.mean(), 4))
