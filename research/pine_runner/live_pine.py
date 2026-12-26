"""The two Pine scripts themselves on live candles, outside TradingView. After every closed candle they run in the local Pine runtime on fresh Binance
futures candles; what they say on that candle is written to ../../live/ledger_pine.jsonl and compared with the Python engine.

    python live_pine.py            until stopped (Ctrl+C). Main: 1-hour charts of the eight default coins. Scalp: 5-minute chart with its watchlist
    python live_pine.py once       one round now, with the dashboards printed

Lines in the ledger: run (script, chart, candle, number of alerts, seconds), alert (the message), dash (dashboard rows once an hour)."""
import json, os, re, subprocess, sys, tempfile, time
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", ".."); sys.path.insert(0, os.path.join(ROOT, "python"))
import engine_v2 as V, paper_v2 as T

LEDGER = os.path.join(ROOT, "live", "ledger_pine.jsonl"); COINS = [c + "USDT" for c in "BTC ETH SOL XRP BNB DOGE ADA LINK".split()]
T.SOURCE = T.FUTURES; KEEP = {"5m": 1500, "1h": 3000, "4h": 1500, "1d": 700}; NAME = {"1h": "60", "4h": "240", "1d": "D"}; store = {}


def refresh(tf):
    """Bring the closed candles of one timeframe up to date for all coins."""
    for c in COINS:
        old = store.get((c, tf)); start = int(old[-1, 0]) + V.STEP[tf] if old is not None else T.now() - KEEP[tf] * V.STEP[tf]
        if old is not None and T.now() < old[-1, 0] + 2 * V.STEP[tf]: continue
        new = T.get(c, tf, start); store[c, tf] = new if old is None else np.concatenate([old, new])[-KEEP[tf] - 300:]


def run(script, chart, tf, last):
    """One run of a script; returns its table rows, its alerts on the last closed candle and that candle's opening time."""
    tmp = tempfile.mkdtemp(); src = open(os.path.join(ROOT, "pine", script), encoding="utf-8").read()
    src, n = re.subn(r"if showWatch and barstate\.isconfirmed and barstate\.isrealtime and ", "if showWatch and ", src); assert n == 1       # the runtime treats every candle as history
    open(os.path.join(tmp, script), "w", encoding="utf-8").write(src); out = os.path.join(tmp, "out.json")
    for c in COINS:
        for f in dict.fromkeys((tf, "1h", "4h", "1d")):
            d = pd.DataFrame(store[c, f], columns=["time", "open", "high", "low", "close"]); d["time"] = d.time.astype("int64"); d["volume"] = 0
            if f == tf: d.to_csv(os.path.join(tmp, f"{c}.csv"), index=False)
            if f != tf:                                                       # TradingView also has the candle that is still running; the scripts only read the one before it
                z = d.iloc[-1]; d.loc[len(d)] = [int(z.time) + V.STEP[f], z.close, z.close, z.close, z.close, 0]; d["time"] = d.time.astype("int64")
                d.to_csv(os.path.join(tmp, f"{c}_{NAME[f]}.csv"), index=False)
    p = subprocess.run(["node", "--max-old-space-size=8000", os.path.join(HERE, "dashboard.mjs"), os.path.join(tmp, script), tmp, chart + ".P", str(V.STEP[tf] // 60_000), str(last), out], capture_output=True, text=True)
    if p.returncode: raise RuntimeError(p.stderr[-600:])
    q = json.load(open(out)); t = int(store[chart, tf][-1, 0]); rows = [[c["text"] for c in r if c and not c["_merged"] and c["text"]] for r in q["cells"]]
    subprocess.run(["rm", "-rf", tmp]); return [r for r in rows if r], [a["message"] for a in q["alerts"] if a["time"] == t], t


def log(**kw):
    rec = dict(at=pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M:%S"), **kw)
    with open(LEDGER, "a") as f: f.write(json.dumps(rec) + "\n")
    if rec["ev"] == "alert": print(rec["at"], rec["script"], rec["message"], flush=True)


def round_(main, show=False):
    refresh("1d"); refresh("4h"); refresh("1h"); refresh("5m"); jobs = [("scalp", "confluence_scalp.pine", "BTCUSDT", "5m", 700)] + ([("main", "confluence_main.pine", c, "1h", 2900) for c in COINS] if main else [])
    for name, script, chart, tf, last in jobs:
        t0 = time.time(); rows, alerts, t = run(script, chart, tf, last); candle = str(pd.to_datetime(t + V.STEP[tf], unit="ms"))[:16]
        alerts = [m for m in alerts if chart == "BTCUSDT" or m.startswith(chart)]              # the other charts speak for their own coin only
        for m in alerts: log(ev="alert", script=name, chart=chart, candle=candle, message=m)
        log(ev="run", script=name, chart=chart, candle=candle, alerts=len(alerts), secs=round(time.time() - t0, 1))
        if main and chart == "BTCUSDT": log(ev="dash", script=name, candle=candle, rows=rows[:6] + rows[-9:-1])
        if show and chart == "BTCUSDT": print(f"\n{name}, {chart}.P {tf}, candle closed {candle} UTC\n  " + "\n  ".join(" | ".join(r) for r in rows))


if __name__ == "__main__":
    if "once" in sys.argv: round_(True, show=True); raise SystemExit
    log(ev="start", coins=COINS); print("running", flush=True); hour = T.now() // V.HOUR
    while True:
        try:
            now = T.now() // V.HOUR; round_(now != hour); hour = now
        except KeyboardInterrupt: raise SystemExit("stopped")
        except Exception as e: print("round failed:", str(e)[-300:], flush=True)
        time.sleep(300 - (time.time() - 8) % 300)
