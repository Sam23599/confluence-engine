"""Gold, silver and oil since 2009 as 5-minute candles, made from the free 1-minute quotes of histdata.com.

    python get_commodities.py            about two minutes: everything up to 2025
    python get_commodities.py 2026       the same candles plus the months of 2026, into data/research/commodities-2026/

Time is New York time plus 7 hours, so that a trading day runs from 00:00 to 24:00, Monday to Friday, like the daily candles on TradingView.
Hours in which the market is closed are left out. Holes of up to two hours inside a session are filled with the last price, so that 48 candles
are 4 hours. Stored in data/research/commodities/, in the same layout as the coins."""
import io, os, re, sys, time, zipfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, requests

HERE = os.path.dirname(os.path.abspath(__file__))
NEW = "2026" in sys.argv
OUT = os.path.join(os.environ.get("METALS_OUT") or os.path.join(HERE, "..", "data", "research"), "commodities-2026" if NEW else "commodities")
PAIRS = {"XAUUSD": "gold", "XAGUSD": "silver", "WTIUSD": "US crude oil", "BCOUSD": "Brent crude oil"}
STEP = 300_000


def year(job):
    pair, y = job; url = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{pair.lower()}/{y}"
    for k in range(5):
        try:
            s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0"; r = s.get(url, timeout=60)
            form = dict(re.findall(r'<input type="hidden" name="(\w+)" id="\w+" value="([^"]*)"', r.text))
            if not form.get("tk"): return None
            z = s.post("https://www.histdata.com/get.php", data=form, headers={"Referer": url}, timeout=300); z.raise_for_status()
            a = zipfile.ZipFile(io.BytesIO(z.content)); name = next(n for n in a.namelist() if n.endswith(".csv"))
            d = pd.read_csv(io.BytesIO(a.read(name)), sep=";", header=None, usecols=range(5), names=["t", "o", "h", "l", "c"]); break
        except (requests.RequestException, zipfile.BadZipFile, StopIteration):
            time.sleep(5 + 10 * k)
    else: return None
    # The quotes come in New York time, summer time included: gold is closed from 17:00 to 18:00 all year. (The source calls it "EST without summer time".)
    d["t"] = (pd.to_datetime(d.t, format="%Y%m%d %H%M%S") + pd.Timedelta(hours=7)).astype("datetime64[ms]").astype("int64")
    return d


def main():
    os.makedirs(OUT, exist_ok=True)
    for pair in PAIRS:
        path = os.path.join(OUT, f"{pair}_5m.npz")
        if os.path.exists(path): continue
        with ThreadPoolExecutor(3) as ex: parts = [p for p in ex.map(year, [(pair, y) for y in [*range(2009, 2026)] + [f"2026/{m}" for m in range(1, 13)] * NEW]) if p is not None and len(p)]
        d = pd.concat(parts).drop_duplicates("t").sort_values("t"); d = d[pd.to_datetime(d.t, unit="ms").dt.dayofweek < 5]
        g = d.groupby(d.t // STEP * STEP).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")); t = g.index.to_numpy()
        hole = np.diff(t); add = [np.arange(t[i] + STEP, t[i + 1], STEP) for i in np.flatnonzero((hole > STEP) & (hole <= 7_200_000))]
        full = np.sort(np.concatenate([t, *add])); k = np.searchsorted(t, full, side="right") - 1; real = t[k] == full; c = g.c.to_numpy()[k]
        o, h, l = (np.where(real, g[x].to_numpy()[k], c) for x in "ohl"); one = np.ones(len(full))
        np.savez_compressed(path, t=full, o=o, h=h, l=l, c=c, v=one, qv=one, n=one, tb=one)
        print(f"{pair}: {len(parts)} files, {len(full)} candles from {np.datetime64(int(full[0]), 'ms')} to {np.datetime64(int(full[-1]), 'ms')}, {100 * (1 - real.mean()):.1f}% filled, longest hole {hole.max() / 86_400_000:.1f} days", flush=True)


if __name__ == "__main__":
    main()
