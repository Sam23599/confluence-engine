"""What a market order really costs on CoinDCX futures: spread and price impact from the public order book, next to the 0.14% per round trip in all tests.

    python coindcx_costs.py sample [minutes between samples, 5]     adds lines to data/research/coindcx_costs.csv until stopped
    python coindcx_costs.py report                                  table per coin

Cost of an order = average price paid against the middle of the best bid and ask, in %. A round trip = buying and selling, plus twice the fee of 0.059%
(taker, GST included, read from CoinDCX's contract data)."""
import csv, os, sys, time
import numpy as np, pandas as pd, requests

HERE = os.path.dirname(os.path.abspath(__file__)); FILE = os.path.join(HERE, "..", "data", "research", "coindcx_costs.csv"); COINS = "BTC ETH SOL XRP BNB DOGE ADA LINK".split(); SIZES = (50, 500, 5000); FEE = .059


def cost(book, usd):
    """Average of buying and selling `usd` worth, in % of the middle price; nan if the visible book is too thin."""
    side = lambda x, rev: sorted(((float(p), float(q)) for p, q in x.items()), reverse=rev); asks, bids = side(book["asks"], False), side(book["bids"], True); mid = (asks[0][0] + bids[0][0]) / 2; out = []
    for levels, sign in ((asks, 1), (bids, -1)):
        left, paid, got = usd, 0.0, 0.0
        for p, q in levels:
            take = min(left, p * q); got += take / p; paid += take; left -= take
            if left <= 1e-9: break
        out.append(np.nan if left > 1e-9 else sign * (paid / got / mid - 1) * 100)
    return mid, 100 * (asks[0][0] - bids[0][0]) / mid, float(np.mean(out))


if __name__ == "__main__":
    if sys.argv[1:2] == ["sample"]:
        wait = 60 * float(sys.argv[2] if len(sys.argv) > 2 else 5)
        while True:
            for c in COINS:
                try: b = requests.get(f"https://public.coindcx.com/market_data/v3/orderbook/B-{c}_USDT-futures/50", timeout=15).json(); r = [cost(b, s) for s in SIZES]
                except Exception as e: print(c, type(e).__name__, flush=True); continue
                new = not os.path.exists(FILE)
                with open(FILE, "a", newline="") as f:
                    w = csv.writer(f)
                    if new: w.writerow(["time", "coin", "mid", "spread"] + [f"cost{s}" for s in SIZES])
                    w.writerow([pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M:%S"), c, r[0][0], round(r[0][1], 5)] + [round(x[2], 5) for x in r])
            time.sleep(wait)
    d = pd.read_csv(FILE); g = d.groupby("coin"); t = pd.DataFrame({"samples": g.size(), "spread %": g.spread.median()} | {f"round trip {s} USDT %": 2 * (g[f"cost{s}"].median() + FEE) for s in SIZES} | {"worst of 20, 500 USDT %": 2 * (g.cost500.quantile(.95) + FEE)})
    print(t.loc[[c for c in COINS if c in t.index]].round(3).to_string()); print(f"\nassumed in all tests: 0.14%   ({d.time.min()} to {d.time.max()} UTC)")
