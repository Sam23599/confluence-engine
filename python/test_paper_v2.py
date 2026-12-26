"""The live tracker, fed with old candles as if they were arriving now, must produce the same trades as the backtest, also when it is
restarted in the middle. alerts.py must have a message for each of them, its limit on open trades must hold, and "get ready" must come
before a buy.
    python test_paper_v2.py   (needs data/research/discovery)"""
import json, os, sys, tempfile
import numpy as np
import alerts, engine_v2 as V, metals, paper_v2 as T, today

HERE = os.path.dirname(os.path.abspath(__file__))
COINS, START, DAYS = ("SOLUSDT", "ETHUSDT"), "2024-02-15", 60


def load(coin):
    z = np.load(os.path.join(HERE, "..", "data", "research", "discovery", f"{coin}_5m.npz"))
    return dict(t=z["t"], o=z["o"], h=z["h"], l=z["l"], c=z["c"], step=V.STEP["5m"])


def replay(data, t0, t1, versions=None, limit=None, longs_only=False, hop=45 * 60_000):
    """Run the tracker over old candles with a clock that jumps 45 minutes at a time. Returns the ledger."""
    clock, versions = [t0], versions or V.VERSIONS
    T.now = lambda: clock[0]
    def get(coin, tf, a):
        d = data[coin, tf]; k = (d["t"] >= a) & (d["t"] + V.STEP[tf] <= clock[0])
        return np.column_stack([d[x][k] for x in "tohlc"]).astype(float)
    T.get, T.COINS = get, list(COINS)
    T.LEDGER = os.path.join(tempfile.mkdtemp(), "ledger.jsonl")
    def fresh():
        tr = T.Tracker(versions, limit=limit, longs_only=longs_only)
        for c in COINS:
            for tf in T.KEEP: tr.fetch(c, tf)
        tr.restore()
        for v in versions.values():
            for c in COINS: tr.done.setdefault((v.name, c), int(tr.c[c, v.chart][-1, 0]))
        return tr
    out, sys.stdout = sys.stdout, open(os.devnull, "w")
    tr, k = fresh(), 0
    while clock[0] < t1:
        clock[0] += hop; k += 1
        if k % 700 == 0: tr = fresh()                      # restart now and then
        for c in COINS:
            for tf in ("1d", "4h", "1h", "5m"):
                if clock[0] >= tr.c[c, tf][-1, 0] + 2 * V.STEP[tf]: tr.fetch(c, tf)
            for v in versions.values(): tr.run(v, c)
    sys.stdout = out
    return [json.loads(x) for x in open(T.LEDGER)]


def main():
    ms = lambda d: int(np.datetime64(d, "ms").astype("int64"))
    t0, t1 = ms(START), ms(START) + DAYS * 86_400_000; bad = 0
    data = {(c, tf): (load(c) if tf == "5m" else V.resample(load(c), tf)) for c in COINS for tf in ("5m", "1h", "4h", "1d")}
    # 1. the same trades as the backtest
    ev = replay(data, t0, t1)
    for v in V.VERSIONS.values():
        for c in COINS:
            live = {e["id"].split("|")[2]: e["net_R"] for e in ev if e["ev"] == "close" and e["version"] == v.name and e["coin"] == c}
            ch = data[c, v.chart]; first = int(np.searchsorted(ch["t"], t0))
            bt = V.backtest(v, ch, first=first); bt = bt[bt.t_out + V.STEP[v.chart] <= t1] if len(bt) else bt
            want = {str(int(t)): round(x, 3) for t, x in zip(bt.t, bt.net)} if len(bt) else {}
            same = sum(abs(live.get(k, 9) - x) < .002 for k, x in want.items())
            print(f"{v.name} {c}: backtest {len(want)} trades, tracker {len(live)}, identical {same}")
            bad += len(want) != same or len(live) != len(want)
    # 2. one message to open each trade and one when it is over
    sides = {}
    told = [(e, alerts.words(e, sides, dict(main=.1, scalp=.2))) for e in ev if e.get("version") in ("v2.3", "v2.3 steady", "s1.5", "s1.5 marks")]
    for e in [e for e, _ in told if e["ev"] == "signal"]:
        w = [x for y, x in told if y["id"] == e["id"] and x]
        over = sum("trade over" in x for x in w); closed = any(y["ev"] == "close" and y["id"] == e["id"] for y in ev if "id" in y)
        bad += not ("position" in w[0] or "MISSED" in w[0]) or over != closed
    print(sum(e["ev"] == "signal" for e, _ in told), "signals, example messages:", *{(e["ev"], e["version"]): x for e, x in told if x and "MISSED" not in x}.values(), sep="\n  ")
    # 3. with a limit of one trade there is never a second one, and it still trades
    held, most, n = set(), 0, 0
    for e in replay(data, t0, t1, {"v2.3": V.VERSIONS["v2.3"]}, {"v2.3": 1}):
        if e["ev"] == "signal": held.add(e["id"]); n += 1
        if e["ev"] in ("close", "void"): held.discard(e["id"])
        most = max(most, len(held))
    longs = [e["side"] for e in replay(data, t0, t1, {"v2.3": V.VERSIONS["v2.3"]}, longs_only=True) if e["ev"] == "signal"]
    print("longs only:", len(longs), "trades,", longs.count("SHORT"), "shorts"); bad += "SHORT" in longs or not longs
    print("limit of one:", n, "trades, most at once", most, "| without it:", sum(e["ev"] == "signal" and e["version"] == "v2.3" for e in ev))
    bad += (most != 1) + (n == 0)
    # 4. "get ready" comes once, before the crash buy of 12 April 2024 (signal at 18:40 UTC)
    class Then:
        pos = {}
        def arr(self, coin, tf):
            d = data[coin, tf]; k = d["t"] + V.STEP[tf] <= T.now()
            return {x: (d[x][k] if x != "step" else d[x]) for x in d}
    T.COINS, armed, said = ["ETHUSDT"], {}, []
    for t in range(ms("2024-04-12T12:00"), ms("2024-04-12T18:41"), V.STEP["5m"]):
        T.now = lambda: t
        said += [(np.datetime64(t, "ms"), w) for w in alerts.ready(Then(), V.VERSIONS["s1.5"], armed)]
    print("get ready:", *said); bad += len(said) != 1
    # 5. today.py: the trade it reports at any moment is the one of the backtest on the same candles
    get = lambda coin, tf, a: (lambda d, k: np.column_stack([d[x][k] for x in "tohlc"]).astype(float))(data[coin, tf], (data[coin, tf]["t"] >= a) & (data[coin, tf]["t"] + V.STEP[tf] <= T.now()))
    T.get = get; right = wrong = open_ = 0
    for t in range(ms("2023-01-05T02:30"), ms("2024-12-20"), 53 * V.HOUR):
        T.now = lambda: t
        for c in COINS:
            p, last, _ = today.state(c); a = {tf: get(c, tf, t - T.KEEP[tf] * V.STEP[tf]) for tf in ("1h",)}["1h"]; ch = dict(t=a[:, 0].astype("int64"), o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4], step=V.HOUR)
            hi = {tf: (lambda x: dict(t=x[:, 0].astype("int64"), o=x[:, 1], h=x[:, 2], l=x[:, 3], c=x[:, 4], step=V.STEP[tf]))(get(c, tf, t - T.KEEP[tf] * V.STEP[tf])) for tf in ("1h", "4h", "1d")}
            keep, V.readings = V.readings, (lambda q, step, higher=None, _r=V.readings: _r(q, step, higher or hi)); bt = V.backtest(V.VERSIONS["v2.3"], ch, first=V.MONTH + 1, keep_open=True); V.readings = keep
            b = bt.iloc[-1]; is_open = b.why == "OPEN"
            if p is not None and p.since == int(ch["t"][-1]) + V.HOUR: continue                       # a signal on the very last candle: the backtest needs one more
            ok = (p is not None) == is_open and (abs((p or last).ref - b.ref) < 1e-9 and (p or last).dir == b["dir"]); right += ok; wrong += not ok; open_ += is_open
    print(f"today.py: {right} moments as in the backtest ({open_} with an open trade), {wrong} different")
    # 6. gold: made-up futures candles that never stop, around the American clock change of 8 March 2026; the closed hours must be gone
    a, z = ms("2026-02-23T00:00"), ms("2026-03-23T00:00"); t = np.arange(a, z, V.HOUR); x = 100 + np.arange(len(t)) % 7
    full = np.column_stack([t, x, x + 2, x - 1, x + 1]).astype(float); raw = lambda coin, tf, start: full[full[:, 0] >= start]
    metals._hours.clear(); h, q, d = (metals.candles(raw, "XAUUSDT", tf, a, z) for tf in ("1h", "4h", "1d")); hour = lambda b: {str(np.datetime64(int(v), "ms"))[5:13] for v in b[:, 0]}
    good = [len(h) == 4 * 5 * 23 - 1 + 2,                                                          # 20 days of 23 candles: the first hour is missing, two of the next Sunday night are in
            {"02-27T21", "03-01T23", "03-06T21", "03-08T22", "03-13T20"} <= hour(h), not {"02-27T22", "03-01T22", "03-08T21", "03-13T21", "03-14T12"} & hour(h),
            hour(d) == {f"{m}T{u}" for m, u in [(f"02-{k}", 23) for k in (23, 24, 25, 26)] + [(f"03-{k:02d}", 23) for k in (1, 2, 3, 4, 5)] + [(f"03-{k:02d}", 22) for k in (8, 9, 10, 11, 12, 15, 16, 17, 18, 19)]},
            len(q) == 4 * 5 * 6 - 1, bool(np.isclose(d[:, 2].max(), x.max() + 2)), len(metals.candles(raw, "XAUUSDT", "1h", z, z)) == 0]
    print("gold without its closed hours:", "right" if all(good) else f"WRONG {good}, {len(h)} hours, {len(q)} four-hour candles, days {sorted(hour(d))}")
    return bad + wrong + (not all(good))


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
