"""Every trade the engine takes must be announced by the watchlist, once, and nothing else. The local runner serves the chart coin's
candles for every symbol, so watchlist coin 1 is compared with the engine's own trades on that coin.
    python check_watchlist.py [COIN ...]"""
import json, os, subprocess, sys, tempfile
import numpy as np
import compare_v2 as X
import engine_v2 as V, lab

for coin in sys.argv[1:] or ["BTCUSDT"]:
    for script, name, tf, minutes, n, end, watch in (("confluence_main.pine", "v2.3", "1h", 60, 20000, "2024-12-31", "g1"),
                                                     ("confluence_scalp.pine", "s1.5", "5m", 5, 45000, "2021-09-20", "b1 ? 1 : 0")):
        tmp = tempfile.mkdtemp(); b = lab.bars(coin, tf); k = b["t"] < np.datetime64(end, "ms").astype("int64")
        b = {x: (y[k] if isinstance(y, np.ndarray) else y) for x, y in b.items()}
        csv, out, add, src = (os.path.join(tmp, x) for x in (f"{coin}_{tf}.csv", "out.json", "add.pine", script))
        lab.frame(b).to_csv(csv, index=False); open(add, "w").write(f'plot({watch}, "watch")\n')
        open(src, "w").write(X.light_watchlist(open(os.path.join(X.HERE, "..", "..", "pine", script)).read()))
        r = subprocess.run(["node", os.path.join(X.HERE, "run_pine.mjs"), src, csv, str(minutes), str(n), out, "--deep", "--add", add],
                           capture_output=True, text=True, env=dict(os.environ, MINTICK=str(X.TICK.get(coin, .01))))
        assert r.returncode == 0, r.stderr[-400:]
        W = json.load(open(out))["plots"]["watch"]; t = np.array([x[0] for x in W]); w = np.array([x[1] or 0 for x in W], float)
        ch = {x: b[x] for x in "tohlc"} | dict(step=b["step"])
        T = V.backtest(V.VERSIONS[name], ch, first=len(ch["t"]) - n)
        shift = b["step"] if tf == "1h" else 0                       # the main watchlist reports an hour's signal on the next chart candle
        lo = t[lab.WARMUP[tf]]; want = {int(a) + shift: int(d) for a, d in zip(T.t, T.dir) if a >= lo}
        got = {int(a): int(d) for a, d in zip(t[w != 0], w[w != 0]) if a - shift >= lo}
        last = max(want) if want else 0; got = {a: d for a, d in got.items() if a <= last}        # a trade still open at the end is not in the engine's list
        same = sum(got.get(a) == d for a, d in want.items())
        print(f"{script} {coin} {tf}: engine trades {len(want)}, announced {same}, missed {len(want) - same}, extra {len(set(got) - set(want))}")
