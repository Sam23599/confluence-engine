"""Run a second-generation Pine script and engine_v2 on the same candles and compare the trades one by one.

    python compare_v2.py <script.pine> <version> <COIN> <minutes> [candles] [--end 2024-04-01] [--set "Input title=value" ...]
    python compare_v2.py ../../pine/confluence_main.pine v2.1 BTCUSDT 60 20000

Candles come from the discovery set (data/research/discovery). Needs node and "npm install" in this folder.
"""
import json, os, subprocess, sys, tempfile
from dataclasses import replace
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "python"), os.path.join(HERE, "..")]
import engine_v2 as V
import lab

TICK = {"BTCUSDT": .01, "ETHUSDT": .01, "SOLUSDT": .01, "BNBUSDT": .01, "LTCUSDT": .01, "XRPUSDT": .0001, "ADAUSDT": .0001,
        "DOGEUSDT": .00001, "LINKUSDT": .001, "AVAXUSDT": .001}


def light_watchlist(src):
    """The script with watchlist coins 2 to 8 switched off, for the local runner."""
    first = next(x for x in src.splitlines() if x.endswith("= f_watch(w1)"))
    n = first.count(",") + 1
    kinds = {6: "float(na), float(na), false, false, float(na), float(na)", 8: "float(na), float(na), 0, 0, float(na), float(na), 0, float(na)"}[n]
    for k in range(2, 9):
        src = src.replace(f"= f_watch(w{k})", "= f_none()")
    return src.replace(first, f"f_none() =>\n    [{kinds}]\n{first}")


def pine_trades(script, coin, minutes, n, extra=(), end=None):
    """One row per trade of the Pine run: entry and exit time and price, side, setup (parts of one position merged)."""
    tf = {5: "5m", 15: "15m", 60: "1h"}[minutes]
    b = lab.bars(coin, tf)
    if end:
        k = b["t"] < pd.Timestamp(end, tz="UTC").timestamp() * 1000
        b = {x: (y[k] if isinstance(y, np.ndarray) else y) for x, y in b.items()}
    tmp = tempfile.mkdtemp(); csv, out = os.path.join(tmp, f"{coin}_{tf}.csv"), os.path.join(tmp, "out.json")
    lab.frame(b).to_csv(csv, index=False)
    src = open(script, encoding="utf-8").read()
    if "= f_watch(w2)" in src:                      # the watchlist only feeds a table and alerts: keep one coin of it, or memory runs out
        script = os.path.join(tmp, os.path.basename(script)); open(script, "w", encoding="utf-8").write(light_watchlist(src))
    cmd = ["node", os.path.join(HERE, "run_pine.mjs"), script, csv, str(minutes), str(n), out, "--deep", "--no-plots"]
    for e in extra:
        cmd += ["--set", e]
    run = subprocess.run(cmd, capture_output=True, text=True, env=dict(os.environ, MINTICK=str(TICK.get(coin, .01))))
    if run.returncode:
        raise SystemExit("the Pine run failed: " + next((x for x in run.stderr.splitlines() if "Error" in x), run.stderr[-400:])[:600])
    d = json.load(open(out))
    parts = pd.DataFrame(d["closedTrades"])
    if not len(parts):
        return parts, b, tf, d
    g = parts.groupby("entry_time")
    t = pd.DataFrame(dict(t_in=g.entry_time.first(), entry=g.entry_price.first(), dir=np.sign(g["size"].sum()).astype(int), setup=g.entry_comment.first(),
                          t_out=g.exit_time.max(), exit=g.exit_price.last(), why=g.exit_comment.last(), profit=g.profit.sum(),
                          qty=g["size"].sum().abs())).reset_index(drop=True)
    return t, b, tf, d


def main():
    a = sys.argv[1:]; extra = []
    while "--set" in a:
        k = a.index("--set"); extra.append(a[k + 1]); del a[k:k + 2]
    end = None
    if "--end" in a:
        k = a.index("--end"); end = a[k + 1]; del a[k:k + 2]
    script, name, coin, minutes = a[0], a[1], a[2], int(a[3])
    n = int(a[4]) if len(a) > 4 else 20000
    P, b, tf, raw = pine_trades(script, coin, minutes, n, extra, end)
    v = replace(V.VERSIONS[name], chart=tf)
    ch = {k: b[k] for k in "tohlc"} | dict(step=b["step"])
    first = max(len(ch["t"]) - n, 0)
    skip = int(ch["t"][min(first + lab.WARMUP[tf], len(ch["t"]) - 1)])          # both sides settle first
    Y = V.backtest(v, ch, first=first)
    P, Y = P[P.t_in >= skip], Y[Y.t_in >= skip]
    m = P.merge(Y, on=["t_in", "dir"], how="outer", suffixes=("_pine", "_py"), indicator=True)
    both = m[m._merge == "both"]
    near = lambda x, y: (x - y).abs() <= 1.01 * TICK.get(coin, .01) + 1e-6 * y                # TradingView rounds orders to the price step
    same = both[(both.t_out_pine == both.t_out_py) & near(both.entry_pine, both.entry_py) & near(both.exit_pine, both.exit_py)]
    r = both.profit / (both.qty * (both.ref - both.stop).abs())                   # Pine's money result in units of the planned risk
    print(f"{os.path.basename(script)} {name} {coin} {tf}: Pine {len(P)} trades, Python {len(Y)}, matched {len(both)}, identical {len(same)}"
          f", average result {r.mean():+.4f} / {both.net.mean():+.4f} R, largest gap {(r - both.net).abs().max():.3f} R"
          f"   (alerts {len(raw['alerts'] or [])}, runtime warnings {len(raw['warnings'])})")
    far = both.assign(R_pine=r)[(r - both.net).abs() > .05]
    if len(far):
        far = far.assign(t_in=pd.to_datetime(far.t_in, unit="ms"), t_out=pd.to_datetime(far.t_out_pine, unit="ms"))
        print("   results more than 0.05 R apart:\n" + far[["t_in", "t_out", "dir", "entry_py", "stop", "tp1", "tp2", "why_pine", "why_py", "R_pine", "net"]].head(8).round(4).to_string())
    odd = m[~m.index.isin(same.index)]
    if len(odd):
        odd = odd.assign(t_in=pd.to_datetime(odd.t_in, unit="ms"), t_out_pine=pd.to_datetime(odd.t_out_pine, unit="ms"), t_out_py=pd.to_datetime(odd.t_out_py, unit="ms"))
        print(odd[["t_in", "dir", "setup_pine", "setup_py", "entry_pine", "entry_py", "t_out_pine", "t_out_py", "exit_pine", "exit_py", "why_pine", "why_py"]].head(12).to_string())
    return len(odd)


if __name__ == "__main__":
    main()
