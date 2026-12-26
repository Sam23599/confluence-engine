"""Is the main edition better than something much simpler?      python -m experiments.simple_rules      (2026 needs open_lockbox.py)

Next to it: holding Bitcoin, holding Bitcoin only while the last daily close is above its 200-day average (EMA), and the same for each of the eight coins with an
eighth of the money. Daily closes from Binance, traded one day later, 0.07% per order. Main 2.3 = eight coins, 2.4 = six coins, gold and silver, open trades
valued every hour. The rules of main were made on 2020 to 2025, so only 2026 is a fair year (and for gold and silver not even that one)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd, requests
import lab, engine_v2 as V

EIGHT = [c + "USDT" for c in "BTC ETH SOL XRP BNB DOGE ADA LINK".split()]; SIX = EIGHT[:6] + ["XAUUSD", "XAGUSD"]; H = 3_600_000
COINS = "all" if os.access(os.path.join(lab.ROOT, "all"), os.R_OK) else "open"; METALS = os.path.join(os.environ.get("METALS_OUT", ""), "commodities-2026")


def daily(s):
    out, start = [], 0
    while True:
        r = requests.get("https://api.binance.com/api/v3/klines", params=dict(symbol=s, interval="1d", limit=1000, startTime=start), timeout=30).json(); out += r
        if len(r) < 1000: break
        start = r[-1][0] + 1
    a = np.array(out, float)[:-1]; return pd.Series(a[:, 4], index=pd.to_datetime(a[:, 0], unit="ms"))


def main_edition(s):
    """Daily result of main on one market in units of the planned risk, open trades valued at every hourly close."""
    metal = s in SIX[6:]; v = V.VERSIONS["v2.3"]; b = lab.bars(s, "1h", METALS if metal else COINS); cost = .06 if metal else .14
    t = V.backtest(v, {k: b[k] for k in "tohlc"} | dict(step=b["step"]), first=lab.WARMUP["1h"], keep_open=True); T, C = b["t"], b["c"]; when, what = [], []
    for q in t.itertuples():
        a, z = np.searchsorted(T, q.t_in), np.searchsorted(T, q.t_out); far = abs(q.ref - q.stop); x = np.diff(np.r_[0.0, (C[a:z] - q.entry) * q.dir / far, q.gross]); x[0] -= cost / (100 * far / q.ref); when.append(np.r_[T[a:z], q.t_out]); what.append(q.size * x)
    return pd.Series(np.concatenate(what), index=pd.to_datetime(np.concatenate(when), unit="ms")).resample("D").sum()


if __name__ == "__main__":
    C = pd.DataFrame({s: daily(s) for s in EIGHT}); R = C.pct_change(); mean = C.ewm(span=200, adjust=False).mean().where(C.notna().cumsum() > 200); W = ((C > mean) & mean.notna()).astype(float).shift(1).fillna(0)
    net = lambda w: (w * R).sum(axis=1) - w.diff().abs().fillna(0).sum(axis=1) * .0007
    M = pd.DataFrame(dict(zip(dict.fromkeys(EIGHT + SIX), lab.pmap(main_edition, list(dict.fromkeys(EIGHT + SIX)), 5)))).reindex(C.index).fillna(0)
    x = {"hold Bitcoin": R.BTCUSDT.fillna(0), "Bitcoin only above its 200-day average": net(W[["BTCUSDT"]].reindex(columns=EIGHT, fill_value=0)), "eight coins, each only above its own": net(W / 8),
         "main 2.3, 0.1% risk per trade": M[EIGHT].sum(axis=1) * .001, "main 2.4, 0.1% risk per trade": M[SIX].sum(axis=1) * .001}
    last = pd.to_datetime(lab.bars("BTCUSDT", "1h", COINS)["t"][-1], unit="ms")
    for title, lo in (("20 July 2018", "2018-07-20"), ("1 January 2026", "2026-01-01")):
        if pd.Timestamp(lo) > last: continue
        print(f"\nfrom {title} to {last:%d %B %Y}{'per year':>38s}  deepest fall")
        for k, v in x.items(): q = v[(v.index >= lo) & (v.index <= last)]; e = (1 + q).cumprod(); print(f"  {k:52s}{100 * (e.iloc[-1] ** (365.25 / len(q)) - 1):+9.1f}% {100 * (1 - e / np.maximum(e.cummax(), 1)).max():12.1f}%")
