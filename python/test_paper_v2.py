"""The live tracker, fed with old candles as if they were arriving now, must produce the same trades as the backtest,
also when it is restarted in the middle, and alerts.py must have a message for each of them.
    python test_paper_v2.py   (needs data/research/discovery)"""
import json, os, sys, tempfile
import numpy as np
import alerts, engine_v2 as V, paper_v2 as T

HERE = os.path.dirname(os.path.abspath(__file__))


def load(coin):
    z = np.load(os.path.join(HERE, "..", "data", "research", "discovery", f"{coin}_5m.npz"))
    return dict(t=z["t"], o=z["o"], h=z["h"], l=z["l"], c=z["c"], step=V.STEP["5m"])


def main(coins=("SOLUSDT", "ETHUSDT"), start="2024-02-15", days=60, hop=45 * 60_000):
    ms = lambda d: int(np.datetime64(d, "ms").astype("int64"))
    t0, t1 = ms(start), ms(start) + days * 86_400_000
    data = {(c, tf): (load(c) if tf == "5m" else V.resample(load(c), tf)) for c in coins for tf in ("5m", "1h", "4h", "1d")}
    clock = [t0]
    T.now = lambda: clock[0]
    def get(coin, tf, a):
        d = data[coin, tf]; k = (d["t"] >= a) & (d["t"] + V.STEP[tf] <= clock[0])
        return np.column_stack([d[x][k] for x in "tohlc"]).astype(float)
    T.get, T.COINS = get, list(coins)
    T.LEDGER = os.path.join(tempfile.mkdtemp(), "ledger.jsonl")
    def fresh():
        tr = T.Tracker()
        for c in coins:
            for tf in T.KEEP: tr.fetch(c, tf)
        tr.restore()
        for v in V.VERSIONS.values():
            for c in coins: tr.done.setdefault((v.name, c), int(tr.c[c, v.chart][-1, 0]))
        return tr
    tr, k = fresh(), 0
    sys.stdout = open(os.devnull, "w")
    while clock[0] < t1:
        clock[0] += hop; k += 1
        if k % 700 == 0: tr = fresh()                      # restart now and then
        for c in coins:
            for tf in ("1d", "4h", "1h", "5m"):
                if clock[0] >= tr.c[c, tf][-1, 0] + 2 * V.STEP[tf]: tr.fetch(c, tf)
            for v in V.VERSIONS.values(): tr.run(v, c)
    sys.stdout = sys.__stdout__
    ev = [json.loads(x) for x in open(T.LEDGER)]
    bad = 0
    for v in V.VERSIONS.values():
        for c in coins:
            live = {e["id"].split("|")[2]: e["net_R"] for e in ev if e["ev"] == "close" and e["version"] == v.name and e["coin"] == c}
            ch = data[c, v.chart]; first = int(np.searchsorted(ch["t"], t0))
            bt = V.backtest(v, ch, first=first); bt = bt[bt.t_out + V.STEP[v.chart] <= t1] if len(bt) else bt
            want = {str(int(t)): round(x, 3) for t, x in zip(bt.t, bt.net)} if len(bt) else {}
            same = sum(abs(live.get(k, 9) - x) < .002 for k, x in want.items())
            print(f"{v.name} {c}: backtest {len(want)} trades, tracker {len(live)}, identical {same}")
            bad += len(want) != same or len(live) != len(want)
    sides = {}
    told = [(e, alerts.words(e, sides, dict(main=.1, scalp=.2))) for e in ev if e.get("version") in ("v2.3", "v2.3 steady", "s1.5", "s1.5 marks")]
    for e in [e for e, _ in told if e["ev"] == "signal"]:             # each trade: one message to open it and one when it is over
        w = [x for y, x in told if y["id"] == e["id"] and x]
        over = sum("trade over" in x for x in w); closed = any(y["ev"] == "close" and y["id"] == e["id"] for y in ev if "id" in y)
        bad += not ("position" in w[0] or "MISSED" in w[0]) or over != closed
    print(sum(e["ev"] == "signal" for e, _ in told), "signals, example messages:", *{(e["ev"], e["version"]): x for e, x in told if x and "MISSED" not in x}.values(), sep="\n  ")
    return bad


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
