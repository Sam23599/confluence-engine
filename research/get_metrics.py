"""Open interest, long/short ratios and taker ratio of Binance USDT perpetuals, one row every 5 minutes, up to the end of 2025
(up to 24 December 2026 once open_lockbox.py has been run).

    python get_metrics.py [COIN ...]        fetch whatever is missing (safe to stop and start again)

Source: the daily "metrics" files on data.binance.vision. Writes data/research/metrics/<COIN>.npz with
    t      snapshot time in ms (column create_time)
    oi     open interest in coins                                 oiv    the same in USDT
    topn   long/short ratio of the top traders by accounts        topv   the same by position size
    acc    long/short ratio of all accounts                       tak    taker buy volume / taker sell volume
    days   days that were read (days since 1970)                  gone   days for which there is no file
Rows are sorted by time and double rows are dropped (the 2020 files hold every row twice, the late 2025 files are not in order).
Nothing after LAST is asked for, and a row with a later time would be thrown away."""
from __future__ import annotations
import io, os, sys, threading, time, zipfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import requests
import lab

OUT = os.path.join(lab.ROOT, "metrics")
URL = "https://data.binance.vision/data/futures/um/daily/metrics/{0}/{0}-metrics-{1}.zip"
OPENED = os.path.isdir(os.path.join(lab.ROOT, "all"))                 # written by open_lockbox.py
LAST = np.datetime64("2026-12-24" if OPENED else "2025-12-31")        # hard cap: 2026 stays locked until then
CAP = int((LAST + 1).astype("datetime64[ms]").astype("int64"))        # first millisecond that may not be stored
FIRST = {"BTCUSDT": "2020-09-01", "SUIUSDT": "2023-05-03"}            # every other coin starts on 2021-12-01
HEAD = ("create_time,symbol,sum_open_interest,sum_open_interest_value,count_toptrader_long_short_ratio,"
        "sum_toptrader_long_short_ratio,count_long_short_ratio,sum_taker_long_short_vol_ratio")
COLS = ["t", "oi", "oiv", "topn", "topv", "acc", "tak"]
THREADS, BLOCK = 32, 320
_local = threading.local()


def fetch(sym: str, day: np.datetime64) -> str | None:
    """Text of one daily file without its header, None if there is no such file."""
    if day > LAST: raise ValueError(f"{day} is after the last allowed date")
    s = _local.s = getattr(_local, "s", None) or requests.Session()
    for k in range(9):
        try:
            r = s.get(URL.format(sym, day), timeout=30)
            if r.status_code == 404: return None
            r.raise_for_status()
            z = zipfile.ZipFile(io.BytesIO(r.content)); head, _, body = z.read(z.namelist()[0]).decode().partition("\n")
            if head.strip() != HEAD: raise ValueError(f"{sym} {day}: unknown columns {head[:200]}")
            return body if body.endswith("\n") or not body else body + "\n"
        except (requests.RequestException, zipfile.BadZipFile):
            if k == 8: raise
            time.sleep(1 + 2 * k)


def parse(text: str, sym: str) -> np.ndarray:
    d = pd.read_csv(io.StringIO(text), header=None, names=["time", "symbol"] + COLS[1:])
    if not (d.symbol == sym).all(): raise ValueError(f"{sym}: rows of another coin")
    t = (pd.to_datetime(d.time, format="ISO8601") - pd.Timestamp(0)) // pd.Timedelta(milliseconds=1)
    return np.column_stack([t.to_numpy(float)] + [pd.to_numeric(d[c], errors="coerce").to_numpy(float) for c in COLS[1:]])


def tidy(a: np.ndarray) -> tuple[np.ndarray, int, int]:
    """Sorted, one row per time (the first one read), nothing from after the cap. Also: double rows, and those that disagree."""
    a = a[a[:, 0] < CAP]; a = a[np.argsort(a[:, 0], kind="stable")]
    same = np.concatenate([[False], np.diff(a[:, 0]) == 0]); k = np.flatnonzero(same)
    differ = int((~np.isclose(a[k, 1:], a[k - 1, 1:], rtol=1e-9, equal_nan=True)).any(1).sum())
    return a[~same], len(k), differ


def load(sym: str) -> dict:
    with np.load(os.path.join(OUT, f"{sym}.npz")) as z: return {k: z[k] for k in z.files}


def get(sym: str, ex: ThreadPoolExecutor) -> None:
    path = os.path.join(OUT, f"{sym}.npz"); have = load(sym) if os.path.exists(path) else {}
    a = np.column_stack([have[c] for c in COLS]) if have else np.empty((0, 7))
    days, gone = set(have.get("days", [])), set(have.get("gone", []))
    want = np.arange(np.datetime64(FIRST.get(sym, "2021-12-01")), LAST + 1)
    todo = [d for d in want if int(d.astype(int)) not in days | gone]; twice = differ = 0; t0 = time.time()
    for k in range(0, len(todo), BLOCK):
        block = todo[k:k + BLOCK]; text = list(ex.map(lambda d: fetch(sym, d), block))
        body = "".join(x for x in text if x)
        if body:
            b, n, m = tidy(parse(body, sym)); twice += n; differ += m; a, n, m = tidy(np.concatenate([a, b])); twice += n; differ += m
        for d, x in zip(block, text): (gone if x is None else days).add(int(d.astype(int)))
        np.savez_compressed(path + ".part.npz", **{c: a[:, i].astype("int64") if i == 0 else a[:, i] for i, c in enumerate(COLS)},
                            days=np.array(sorted(days), "int64"), gone=np.array(sorted(gone), "int64"))
        os.replace(path + ".part.npz", path)
    s = lambda x: str(np.datetime64(int(x), "ms"))[:16]; gap = np.diff(a[:, 0]) / 300_000
    print(f"{sym:9s} {len(a):7d} rows {s(a[0, 0])} -> {s(a[-1, 0])}  days {len(days)}, no file {len(gone)}, double rows {twice} ({differ} disagree), "
          f"holes {int((gap > 1.01).sum())} (longest {gap.max() / 12:.1f} h)  {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with ThreadPoolExecutor(THREADS) as pool:
        for coin in sys.argv[1:] or lab.MAJORS + lab.VALID_COINS: get(coin, pool)
