"""Was the live tracker right? Downloads the candles again, runs the backtest over the hours the tracker was running, and compares every signal and
result with the ledger. A signal that changed or vanished afterwards would be a repaint.      python check_live.py [version ...]"""
import json, sys
import numpy as np
import pandas as pd
import engine_v2 as V, paper_v2 as T


def main(names):
    ev = [json.loads(x) for x in open(T.LEDGER)]; first, now, bad, seen = {}, T.now(), 0, 0
    for e in ev:                                                        # when each version was first followed
        if e["ev"] == "start":
            for n in e["versions"]: first.setdefault(n, int(pd.Timestamp(e["at"], tz="UTC").timestamp() * 1000))
    live = {e["id"]: dict(e) for e in ev if e["ev"] == "signal"}; done = {e["id"]: e["net_R"] for e in ev if e["ev"] == "close"}
    data = {(c, tf): T.get(c, tf, T.first(c, tf)) for c in T.COINS for tf in T.KEEP}
    arr = lambda c, tf: dict(t=data[c, tf][:, 0].astype("int64"), o=data[c, tf][:, 1], h=data[c, tf][:, 2], l=data[c, tf][:, 3], c=data[c, tf][:, 4], step=V.STEP[tf])
    for n in names:
        v = V.VERSIONS[n]; want, got = {}, {k: e for k, e in live.items() if e["version"] == n}
        for c in T.COINS:
            if v.edition == "scalp" and c in T.metals.COINS: continue
            ch = arr(c, v.chart); r = V.readings(ch, ch["step"], {tf: arr(c, tf) for tf in ("1h", "4h", "1d")}); s = V.signals(v, r); k = int(np.searchsorted(ch["t"] + ch["step"], first[n], side="right")); p = None; i = k
            while i < len(ch["c"]):                                     # one trade at a time, from the first candle that closed after the start
                if p is None and s["dir"][i]:
                    d = int(s["dir"][i]); key = f"{n}|{c}|{int(ch['t'][i])}|{v.setups[s['which'][i]].key}"; want[key] = None
                    if i + 1 >= len(ch["c"]): break
                    e = ch["o"][i + 1]
                    if (e - s["stop"][i]) * d <= 0: i += 1; continue
                    p = V.Position(v.setups[s["which"][i]], d, ch["c"][i], s["stop"][i], e, int(ch["t"][i + 1]), ch["step"], V.fall_price(r, i)); i += 1
                    while i < len(ch["c"]) and not p.why: p.on_candle(int(ch["t"][i]), ch["o"][i], ch["h"][i], ch["l"][i], ch["c"][i], r["a1"][i], s["cover"][i]); i += 1
                    if p.why: want[key] = round(p.net, 3); i -= 1
                    p = None if p.why else p
                    if p: break
                    continue
                i += 1
        same = [k for k in got if k in want]; missing, extra = sorted(set(want) - set(got)), sorted(set(got) - set(want)); off = [k for k in same if k in done and want[k] is not None and abs(done[k] - want[k]) > .002]
        print(f"{n:12s} live signals {len(got)}, backtest {len(want)}, the same {len(same)}; closed {sum(k in done for k in same)}, with another result {len(off)}"); bad += len(missing) + len(extra) + len(off); seen += len(got)
        for t, x in (("only in the backtest", missing), ("only live", extra), ("other result", off)):
            for k in x[:5]: print("   ", t, k)
    print("nothing changed afterwards" if not bad else f"{bad} differences", f"({seen} live signals)")


if __name__ == "__main__":
    main(sys.argv[1:] or list(V.VERSIONS))
