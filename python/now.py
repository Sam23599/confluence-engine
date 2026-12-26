"""What both TradingView dashboards should show right now, worked out from Binance candles. For checking the scripts on your own chart.

    python now.py                 the script's default markets, futures prices (charts like BINANCE:BTCUSDT.P), gold and silver without the closed hours
    python now.py BTC ETH SOL
    python now.py --spot          spot prices (charts like BINANCE:BTCUSDT)
    python now.py --scalp         the scalp's dashboard too

Main: open the coin on a 1-hour chart. The upper rows of the dashboard must agree within the same hour. The watchlist (last column here) is one hour behind on a
1-hour chart, so there the price can still be the one of an hour ago. Scalp: on a 5-minute chart, within the same five minutes. A difference of one price step is
normal. Gold and silver: compare with OANDA:XAUUSD and OANDA:XAGUSD, whose spot prices are usually 0.1 to 0.3% below the futures prices printed here."""
import sys
import numpy as np
import pandas as pd
import engine_v2 as V, paper_v2 as T, today

word = lambda t: "no history" if not np.isfinite(t) else "up" if t > .9 else "down" if t < -.9 else "mostly up" if t > 0 else "mostly down"
num = lambda x: f"{x:.6g}" if abs(x) < 100_000 else f"{x:.1f}"


def coin(name, scalp):
    c = {tf: T.get(name, tf, T.first(name, tf)) for tf in ("1h", "4h", "1d", "5m")[:4 if scalp else 3]}
    c = {tf: dict(t=a[:, 0].astype("int64"), o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4], step=V.STEP[tf]) for tf, a in c.items()}
    hi = {tf: c[tf] for tf in ("1h", "4h", "1d")}; main, sc = V.VERSIONS["v2.3"], V.VERSIONS["s1.5"]
    h, r = c["1h"], V.readings(c["1h"], V.HOUR, hi); d, q, px, avg = r["d_trend"][-1], r["q_trend"][-1], h["c"][-1], r["e200"][-1]
    ago, top, low = h["c"][-1 - V.MONTH], h["h"][-main.days * 24:].max(), h["l"][-main.days * 24:].min(); buy, sell = max(top, ago), min(low, ago)      # beyond the 20-day range and the price of 30 days ago
    long_, short = d > .9 and q < -.3 and avg > ago, d < -.9 and q > .3 and avg < ago                                # a pullback is set up
    pull = f"buy above {num(avg)}" if long_ and px < avg else f"sell below {num(avg)}" if short and px > avg else "armed" if long_ or short else "not set up"
    up, dn = avg if long_ and px < avg else buy, avg if short and px > avg else None if d > .9 else sell
    p, _, _ = today.state(name)
    near = f"{'long' if p.dir == 1 else 'short'} {p.age} h, stop {num(p.stop)}" if p else f"buy above {num(up)} ({100 * (up / px - 1):+.1f}%)" if dn is None or up - px < px - dn else f"sell below {num(dn)} ({100 * (dn / px - 1):+.1f}%)"
    m = {"Daily": word(d), "4-hour": word(q), "Breakout: buy above": num(buy), "sell below": "no shorts now" if d > .9 else num(sell), "Pullback": pull, "Watchlist: nearest signal": near, "last close": num(px)}
    if not scalp or name in T.metals.COINS: return m, None, h["t"][-1] + V.HOUR, 0
    f, r = c["5m"], V.readings(c["5m"], V.STEP["5m"], hi); d = r["d_trend"][-1]; k = V.FALL_H * V.HOUR // V.STEP["5m"]
    need = sc.fall_up if d > .9 else sc.fall_mixed if d >= -.9 else np.nan; fall = max(r["fall"][-1], 0)
    level = f["c"][-k] - need * V.seen(f, c["1d"], V.atr(c["1d"]))[-1]
    s = {"Daily trend": word(d) if abs(d) > .9 else "mixed", "Fall in 4 hours": f"{fall:.2f} of {need:.2f} needed" if need == need else f"{fall:.2f} daily ATRs (STAND ASIDE)",
         "Buy if it closes below": num(level) if need == need else "-", "last close": num(f["c"][-1])}
    return m, s, h["t"][-1] + V.HOUR, f["t"][-1] + V.STEP["5m"]


if __name__ == "__main__":
    T.SOURCE = T.SPOT if "--spot" in sys.argv else T.FUTURES; scalp = "--scalp" in sys.argv
    names = [T.symbol(x).removesuffix("USDT") for x in sys.argv[1:] if x[0] != "-"] or "BTC ETH SOL XRP BNB DOGE".split() + (["ADA", "LINK"] if scalp else []) + ["XAU", "XAG"] * ("--spot" not in sys.argv)
    rows = {n: coin(n + "USDT", scalp) for n in names}; india = pd.Timedelta(hours=5.5)
    stamp = lambda ms: f"{pd.to_datetime(ms, unit='ms'):%d %B %Y %H:%M} UTC ({pd.to_datetime(ms, unit='ms') + india:%H:%M} in India)"; pd.set_option("display.width", 250); pd.set_option("display.max_columns", 20)
    print("MAIN, 1-hour chart, candle closed at", stamp(max(x[2] for x in rows.values()))); print(pd.DataFrame({n: x[0] for n, x in rows.items()}).T.to_string())
    rows = {n: x for n, x in rows.items() if x[1]}
    if rows: print("\nSCALP, 5-minute chart, candle closed at", stamp(max(x[3] for x in rows.values()))); print(pd.DataFrame({n: x[1] for n, x in rows.items()}).T.to_string())
