"""Gold and silver in the main script: do their trades come out right on a chart that never closes?

    python check_metals.py                 Bitcoin's 1-hour chart with OANDA:XAUUSD and OANDA:XAGUSD as watchlist coins 1 and 2, 2022 to 2024

Gold trades 23 hours a day, five days a week, Bitcoin always. The script must neither count a Friday candle again all weekend nor miss the trades that
start or end around the closed hours. Every trade of the engine on gold's own candles must be announced once, with the same stop, on the first Bitcoin
candle after gold's next candle has opened. Needs get_history.py and get_commodities.py.

Result on 26 December 2026: 167 of 170 trades are the same. The others: one before both sides had settled, one while Binance's spot market stood still
(24 March 2023, no Bitcoin candle), one where the daily close was within 0.03% of an average (15 February 2022)."""
import json, os, re, subprocess, sys, tempfile
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "..", "python"), os.path.join(HERE, "..")]
import engine_v2 as V, lab

WHERE = os.environ.get("METALS", "commodities"); H, SCRIPT = 3_600_000, os.path.join(HERE, "..", "..", "pine", "confluence_main.pine")


def utc(t):
    """From the clock used here (New York + 6 hours, so that a day starts when gold opens at 18:00) to UTC."""
    ny = pd.to_datetime(np.asarray(t), unit="ms") - pd.Timedelta(hours=6)
    return ny.tz_localize("America/New_York", ambiguous=np.ones(len(ny), bool), nonexistent="shift_forward").tz_convert("UTC").tz_localize(None).astype("datetime64[ms]").astype("int64").to_numpy()


def metal(sym, lo, hi):
    """Hourly candles as on an OANDA chart (no candle for 17:00-18:00 New York), and the 4-hour and daily ones made from them."""
    b = lab.bars(sym, "1h", WHERE); k = ((b["t"] // H) % 24 != 0) & (b["t"] >= lo) & (b["t"] < hi); b = {x: b[x][k] for x in ("t", "o", "h", "l", "c", "v", "qv", "n", "tb")}; b["t"] = b["t"] - H
    return b, {tf: lab.resample(b, s) for tf, s in (("240", 4 * H), ("D", 24 * H))}


def write(path, b, times=None):
    d = pd.DataFrame(dict(time=b["t"] if times is None else times, open=b["o"], high=b["h"], low=b["l"], close=b["c"], volume=0)); d.to_csv(path, index=False)


if __name__ == "__main__":
    ms = lambda s: int(pd.Timestamp(s).timestamp() * 1000); lo, hi, start = ms("2020-06-01"), ms("2025-01-01"), ms("2021-12-01"); tmp = tempfile.mkdtemp(); names = ["XAUUSD", "XAGUSD"]
    btc = lab.bars("BTCUSDT", "1h", "open"); k = (btc["t"] >= start) & (btc["t"] < hi); btc = {x: btc[x][k] for x in "tohlc"}; write(os.path.join(tmp, "BTCUSDT.csv"), btc)
    src = open(SCRIPT, encoding="utf-8").read(); src, n = re.subn(r"if (showWatch|watchOk) and barstate\.isconfirmed and barstate\.isrealtime and ", r"if \1 and ", src); assert n == 1
    first = next(x for x in src.splitlines() if x.endswith("= f_watch(w1)"))
    for j in range(3, 9): src = src.replace(f"= f_watch(w{j})", "= f_none()")                       # two metals only, to save memory
    src = src.replace(first, "f_none() =>\n    [float(na), float(na), 0, 0, float(na), float(na), 0, float(na)]\n" + first); open(os.path.join(tmp, "s.pine"), "w", encoding="utf-8").write(src)
    want = {}
    for s in names:
        b, up = metal(s, lo, hi); write(os.path.join(tmp, s + ".csv"), b, utc(b["t"]))
        for tf, a in up.items(): write(os.path.join(tmp, f"{s}_{tf}.csv"), a, utc(a["t"]))
        ch = {x: b[x] for x in "tohlc"} | dict(step=H); u = utc(b["t"]); f = int(np.searchsorted(u, btc["t"][0])) + 1; T = V.backtest(V.VERSIONS["v2.3"], ch, first=f, keep_open=True)
        i = np.searchsorted(b["t"], T.t.to_numpy()); nxt = np.where(i + 1 < len(u), u[np.minimum(i + 1, len(u) - 1)], -1)            # opening time of gold's next candle: from then on the script can see the signal
        want[s] = {int(a): (int(d), float(x)) for a, d, x in zip(nxt, T.dir, T.stop) if a > 0}
    out = os.path.join(tmp, "out.json")
    p = subprocess.run(["node", "--max-old-space-size=12000", os.path.join(HERE, "dashboard.mjs"), os.path.join(tmp, "s.pine"), tmp, "BTCUSDT", "60", str(len(btc["t"])), out, "Coin 1=OANDA:XAUUSD", "Coin 2=OANDA:XAGUSD"], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr[-800:]
    got = {s: {} for s in names}
    for a in json.load(open(out))["alerts"]:
        m = re.match(r"(XA[UG]USD) (LONG|SHORT) .*?stop ([\d.]+)", a["message"])
        if m and " is over" not in a["message"]: got[m[1]][int(a["time"])] = (1 if m[2] == "LONG" else -1, float(m[3]))
    skip = btc["t"][0] + 40 * 24 * H                                                              # both sides settle first
    for s in names:
        w, g = ({t: x for t, x in d[s].items() if t > skip} for d in (want, got)); same = [t for t in w if t in g and g[t][0] == w[t][0] and abs(g[t][1] / w[t][1] - 1) < 1e-4]
        print(f"{s}: engine {len(w)} trades, announced by the script {len(g)}, same candle, side and stop {len(same)}")
        for t in sorted(set(w) ^ set(g))[:12]: print("   only", "engine" if t in w else "script", pd.to_datetime(t, unit="ms"), (w.get(t) or g.get(t)))
