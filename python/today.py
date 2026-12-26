"""Your to-do list for one look at the market, main edition: what is over, where the stops belong, what can still be joined.

    python today.py --account 500                       account size in USDT, the eight default markets: six coins, gold (XAU) and silver (XAG)
    python today.py --inr 40000 SOL BNB XRP --risk 0.3  account size in rupees, own coins, 0.3% risk per trade
    python today.py BTC ETH SOL XRP BNB DOGE            without gold and silver
    python today.py --hours 24                          for one look a day: also join trades up to 24 hours old
    python today.py --breakouts                         only 20-day breakouts, for those who switched off pullbacks in the script

Prices are Binance perpetual futures; CoinDCX futures show the same prices. Gold and silver are read without the hours in which the real market is
closed, like the TradingView charts OANDA:XAUUSD and OANDA:XAGUSD, but the prices are those of the futures you trade. Quantities are rounded down to what CoinDCX accepts. Nothing is sent
to an exchange. The list does not know what you really hold: it says what the rules hold."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import requests
import engine_v2 as V, paper_v2 as T

DCX = "https://api.coindcx.com"
v = V.VERSIONS["v2.3"]
num = lambda x: f"{x:.6g}" if abs(x) < 100_000 else f"{x:.1f}"
NOW: dict = {}                      # coin -> its hourly candles and readings, left there by state()


def ask(path, **q):
    try: return requests.get(DCX + path, params=q, timeout=15).json()
    except (requests.RequestException, ValueError): return {}


def levels(h, r):
    """The prices beyond which the next hour has to close for a trade: (breakout up, breakout down, state of the pullback, nearest price above, nearest below).
    None = no shorts while the daily trend is up. A breakout has to be beyond the 20-day range and the price of 30 days ago."""
    d, q, px, avg, ago = r["d_trend"][-1], r["q_trend"][-1], h["c"][-1], r["e200"][-1], h["c"][-1 - V.MONTH]; n = v.days * 24
    buy, sell = max(h["h"][-n:].max(), ago), min(h["l"][-n:].min(), ago); both = len(v.setups) > 1; long_, short = both and d > .9 and q < -.3 and avg > ago, both and d < -.9 and q > .3 and avg < ago
    pull = f"buy above {num(avg)}" if long_ and px < avg else f"sell below {num(avg)}" if short and px > avg else "armed" if long_ or short else "not set up"
    return buy, sell, pull, avg if long_ and px < avg else buy, avg if short and px > avg else None if d > .9 else sell


def state(coin, v=None):
    """The rules' trade on this coin: the open one, or the last one that ended. One trade at a time over the last four months."""
    v = v or globals()["v"]
    now = T.now(); arr = {}
    for tf in ("1h", "4h", "1d"):
        a = T.get(coin, tf, T.first(coin, tf)); arr[tf] = dict(t=a[:, 0].astype("int64"), o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4], step=V.STEP[tf])
    h = arr["1h"]; r = V.readings(h, V.HOUR, arr); s = V.signals(v, r); p = last = None; T1, i, n = h["t"], V.MONTH + 1, len(h["c"])
    while i < n:
        if p is None and s["dir"][i]:
            d = int(s["dir"][i]); e = h["o"][i + 1] if i + 1 < n else h["c"][i]
            if (e - s["stop"][i]) * d > 0:
                p = V.Position(v.setups[s["which"][i]], d, h["c"][i], s["stop"][i], e, int(T1[i]) + V.HOUR, V.HOUR); p.size, p.since = float(s["size"][i]), int(T1[i]) + V.HOUR
        elif p is not None:
            p.on_candle(int(T1[i]), h["o"][i], h["h"][i], h["l"][i], h["c"][i], r["a1"][i], s["cover"][i])
            if p.why: last, p = p, None; last.ended = int(T1[i]) + V.HOUR; continue                   # a new signal at the close of the same candle counts
        i += 1
    if p: p.age = int((T1 >= p.since).sum())                                                              # hours since the signal in which the market was open
    NOW[coin] = h, r
    f = T.download(T.FUTURES, coin, "5m", now - 6 * V.STEP["5m"]) if coin in T.metals.COINS else T.get(coin, "5m", now - 6 * V.STEP["5m"]); return p, last, float(f[-1, 4])


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("coins", nargs="*", default="BTC ETH SOL XRP BNB DOGE XAU XAG".split()); a.add_argument("--account", type=float, help="account in USDT"); a.add_argument("--inr", type=float, help="account in rupees")
    a.add_argument("--risk", type=float, default=.1, help="%% of the account per trade (0.1 for 8 to 10 markets, see the README)"); a.add_argument("--hours", type=float, default=12, help="how old a trade may be to join it (12)")
    a.add_argument("--breakouts", action="store_true", help="only 20-day breakouts, no pullbacks")
    a.add_argument("--spot", action="store_true", help="Binance spot prices, no CoinDCX quantities"); a = a.parse_args(); global v; v = V.VERSIONS["v2.3 breakouts" if a.breakouts else "v2.3"]; T.SOURCE = T.SPOT if a.spot else T.FUTURES; coins = [T.symbol(c).removesuffix("USDT") for c in a.coins]
    money = a.account
    if a.inr:
        rate = [x.get("conversion_price") for x in ask("/api/v1/derivatives/futures/data/conversions") if x.get("symbol") == "USDTINR"]
        if not rate: raise SystemExit("CoinDCX's rupee rate cannot be read now. Give the account in USDT with --account.")
        money = a.inr / float(rate[0]); print(f"Rs {a.inr:,.0f} = {money:,.0f} USDT at CoinDCX's rate of {float(rate[0]):.2f}")
    try:
        with ThreadPoolExecutor(8) as ex: st = dict(zip(coins, ex.map(lambda c: state(c + "USDT"), coins)))
    except requests.RequestException: raise SystemExit("Binance cannot be reached, or one of the coins does not exist there.")
    now = T.now(); ago = lambda t: f"{(now - t) / V.HOUR:.0f} h ago"; join, hold, over, quiet = [], [], [], []
    for c, (p, last, px) in st.items():
        if last is not None and now - last.ended < 24 * V.HOUR:
            over.append(f"{c:5s} {'LONG' if last.dir == 1 else 'SHORT'} ended {ago(last.ended)}" + (" (a new trade in the same direction has begun since)" if p is not None and p.dir == last.dir else ""))
        if p is not None:
            side = "LONG" if p.dir == 1 else "SHORT"; away = 100 * (p.stop / px - 1)
            if p.leave: over.append(f"{c:5s} {side}: price has crashed, close the short now"); continue
            if (px - p.stop) * p.dir <= 0: over.append(f"{c:5s} {side}: the price of {num(px)} is already beyond the stop of {num(p.stop)}, close it now. Don't join"); continue
            if p.age >= a.hours: hold.append(f"{c:5s} {side}: stop now {num(p.stop)} ({away:+.1f}% from the price of {num(px)})"); continue
            line = f"{c:5s} {'buy (LONG)' if p.dir == 1 else 'sell short (SHORT)'} at market, about {num(px)}, stop {num(p.stop)} ({away:+.1f}%), signal {p.age} h ago{' (hours of trading)' if c + 'USDT' in T.metals.COINS else ''}"
            if money:
                q = money * a.risk / 100 * p.size / p.risk; info = {} if a.spot else ask("/exchange/v1/derivatives/futures/data/instrument", pair=f"B-{c}_USDT", margin_currency_short_name="INR" if a.inr else "USDT").get("instrument", {})
                step, least = float(info.get("quantity_increment") or 0), float(info.get("min_notional") or 0)
                if step: q = np.floor(q / step + 1e-9) * step
                if not step and not a.spot: line += "\n      CoinDCX's order sizes cannot be read now: round the quantity down yourself and check the smallest order"
                line += f"\n      quantity {q:.8g} {c} = {q * px:,.2f} USDT, you lose about {q * abs(px - p.stop):,.2f} USDT if the stop is hit"
                if q * px < least or q <= 0: line += f"\n      TOO SMALL for CoinDCX (at least {least:.0f} USDT): leave it out, don't round up. A small account follows fewer coins with more risk on each, see the README"
            join.append(line)
        else: quiet.append(c)
    print(f"\n{pd.to_datetime(now, unit='ms'):%d %B %Y %H:%M} UTC ({pd.to_datetime(now, unit='ms') + pd.Timedelta(hours=5.5):%H:%M} in India), main edition{', breakouts only' if a.breakouts else ''}, risk {a.risk}% per trade")
    for head, x in (("1. CLOSE, if you still hold it, and cancel its stop order", over), ("2. MOVE YOUR STOP, if you hold it (too old to join)", hold), ("3. JOIN, if you have not taken it yet (already in it? Then only move your stop)", join)): print(f"\n{head}\n   " + ("\n   ".join(x) or "nothing"))
    near = []
    for c in quiet:
        px = st[c][2]; _, _, _, up, dn = levels(*NOW[c + "USDT"]); near += [(abs(x / px - 1), f"{c} {w} {num(x)} ({100 * (x / px - 1):+.1f}%)") for w, x in (("buy above", up), ("sell below", dn)) if x]
    print("\nNo trade: " + (", ".join(quiet) or "none"))
    if near: print("Nearest signals, good places for price alerts (only a closed hour beyond the price counts):\n   " + "\n   ".join(x for _, x in sorted(near)[:3]))


if __name__ == "__main__":
    main()
