# Live paper runs

## Main 2.3 and scalp 1.5

[`python/paper_v2.py`](../python/paper_v2.py) follows 41 Binance pairs, gold and silver since 26 December 2026 with the current editions and every version before them. Each signal is written to [`live/ledger_v2.jsonl`](../live/ledger_v2.jsonl) right after its candle closes, before the outcome exists. `python paper_v2.py report` prints the current state.

<!-- live results -->
**The first day, 26 December 2026, 05:08 to 15:33 in India:**

| What was checked | Result |
| --- | --- |
| Signals of the main edition | 13, all of them shorts after a pullback, in a falling market |
| Closed | None yet. 12 are open and stand at +4.5 R together, each counted in its own risk, and one began at the last close |
| Signals of the scalp | None. Nearly every coin is in a daily downtrend, and there it stands aside |
| Written down after the close of the candle | After 16 seconds (median), 24 at most |
| Compared with candles downloaded again later (`python check_live.py`) | All 13 signals unchanged: nothing repaints |
| The TradingView script itself on the same candles, in a local Pine runtime | 8 signals at the same candle, with the same side and stop. On the other 5 coins the script was still in a trade from the day before, while the paper record had started without any |
| The script running live all day on the script's own coins, next to `alerts.py` | 2 signals (ADA in the morning, DOGE at 15:30), the same in both with the same stop |
| The price on CoinDCX about 16 seconds after the close (5 signals) | 0.02 R worse than the closing price on average |
| A market order and back on CoinDCX, fees and spread | 0.12 to 0.14% on the script's six coins, 0.02% on gold and 0.05% on silver, measured on a holiday weekend |
| Version 1, live since 4 December | 1,264 closed trades, 35% won, −191 R |

This run checks the plumbing: signals appear at the candle close, match the engine, and trades are followed to their end. It says nothing about profit. Main trades last about two days, and of those that close within the first ten hours 9 in 10 lose, even in good years. A fair verdict on profit needs years: about 1,000 scalps or 6,000 main trades over ten coins.

## Version 1

> Version 1 lost money and is kept for reference only. See [what was wrong with it](../VERSIONS.md#v10-the-starting-point). The text below was written on 6 December 2026.

Two checks of the published configuration, with nothing re-tuned: a backtest over the most recent months on the 5-minute, 15-minute and 1-hour charts, and a live paper run on the 15-minute chart in which every signal is written down before its outcome exists.

### What the recent months show

- **On BTC, ETH and SOL the default (score ≥ 55) did well on every chart, but on very few trades:** 14 on 5m, 19 on 15m and 9 on 1h over 180 days, averaging +0.6 to +0.8 R after costs. That is too few to rely on.
- **The same rule on 16 other pairs, with more trades, was close to break-even or worse:** +0.06 R on 5m (171 trades), −0.03 R on 15m (107), −0.45 R on 1h (31). The larger samples are the better guide.
- **Score ≥ 35 and "every setup" were about the same as random entries** on 5m and 15m. The one exception is score ≥ 35 on 1h for BTC, ETH and SOL (43 trades, +0.52 R), which the other 16 pairs did not repeat (233 trades, −0.07 R).
- **5m is the most expensive chart to trade.** Stops are closer, so the same 0.14% cost is a larger share of the risk: every setup averaged −0.28 R after costs on 5m against −0.19 R on 15m and −0.09 R on 1h.
- **Direction was right about half the time.** One hour and four hours after entry, price was on the right side of the entry in 47–53% of cases for the large samples.
- **TP and SL marks:** over the large samples, TP1 (2× the risk) was reached in about 27–35% of trades and the stop came first in about 62–66%. These exits need TP1 about 34% of the time to break even before costs.
- **The days after 17 November 2026**, which no earlier test had seen, were good on 15m and 1h at score ≥ 35. Random entries also did better than usual in that stretch, so part of it is the market, not the signal.

R = the amount risked on one trade. "Right after 1h" means the close one hour after entry was beyond the entry price in the trade's direction. Positions still open when the data ends are left out. Random entries use a random candle and direction with a stop 1–3 ATR away, through the same exits and costs.

The strategy was designed on 15m only. On 5m and 1h the same settings and bar counts are used, as the TradingView script does on those charts: the time stop is 96 bars (8 hours on 5m, 4 days on 1h), and the opening-range setup (C) cannot fire on 1h because no candle opens at 09:30 New York time.

Data to 2026-12-05 07:30 UTC. Cost 0.14% per round trip.

**Last 180 days**

| Chart | Pairs | Signals | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5m | BTC, ETH, SOL | score >= 55 | 14 | 64.3% | 64.3% | 76.9% | 42.9% | 28.6% | 35.7% | 35.7% | +0.81 R | +0.59 R | +8.3 R |
| 5m | BTC, ETH, SOL | score >= 35 | 285 | 33.3% | 48.1% | 53.0% | 26.7% | 16.1% | 62.5% | 19.3% | -0.00 R | -0.24 R | -68.2 R |
| 5m | BTC, ETH, SOL | every setup | 2447 | 33.1% | 48.0% | 50.7% | 27.7% | 12.7% | 62.9% | 19.5% | -0.04 R | -0.28 R | -695.7 R |
| 5m | BTC, ETH, SOL | random entries | 1723 | 34.6% | 48.7% | 50.4% | 28.6% | 16.9% | 60.9% | 18.0% | -0.02 R | -0.26 R | -441.3 R |
| 5m | 16 other pairs | score >= 55 | 171 | 40.4% | 59.1% | 50.3% | 35.1% | 25.7% | 57.9% | 12.3% | +0.26 R | +0.06 R | +10.7 R |
| 5m | 16 other pairs | score >= 35 | 2074 | 34.8% | 49.2% | 49.1% | 31.2% | 18.9% | 62.4% | 12.7% | +0.03 R | -0.17 R | -354.5 R |
| 5m | 16 other pairs | every setup | 19625 | 33.8% | 48.4% | 49.2% | 30.3% | 14.8% | 64.2% | 14.3% | -0.01 R | -0.22 R | -4394.0 R |
| 5m | 16 other pairs | random entries | 12886 | 34.0% | 49.4% | 48.6% | 30.0% | 18.7% | 64.1% | 12.1% | -0.02 R | -0.23 R | -2900.0 R |
| 15m | BTC, ETH, SOL | score >= 55 | 19 | 63.2% | 68.4% | 36.8% | 52.6% | 31.6% | 36.8% | 21.1% | +0.83 R | +0.66 R | +12.5 R |
| 15m | BTC, ETH, SOL | score >= 35 | 198 | 33.3% | 48.5% | 47.5% | 29.3% | 19.7% | 66.2% | 10.1% | +0.00 R | -0.19 R | -38.0 R |
| 15m | BTC, ETH, SOL | every setup | 1874 | 34.4% | 48.4% | 48.6% | 30.9% | 18.2% | 63.9% | 11.6% | +0.01 R | -0.19 R | -350.3 R |
| 15m | BTC, ETH, SOL | random entries | 3453 | 33.6% | 49.7% | 49.5% | 29.8% | 19.7% | 64.5% | 10.4% | -0.03 R | -0.22 R | -767.1 R |
| 15m | 16 other pairs | score >= 55 | 107 | 37.4% | 50.5% | 41.1% | 37.4% | 26.2% | 62.6% | 0.9% | +0.12 R | -0.03 R | -3.2 R |
| 15m | 16 other pairs | score >= 35 | 1033 | 36.7% | 50.8% | 48.4% | 34.7% | 23.2% | 62.3% | 7.6% | +0.10 R | -0.06 R | -63.1 R |
| 15m | 16 other pairs | every setup | 10470 | 34.7% | 48.9% | 48.7% | 31.6% | 18.5% | 64.1% | 10.3% | +0.02 R | -0.14 R | -1500.7 R |
| 15m | 16 other pairs | random entries | 18802 | 33.9% | 49.0% | 49.5% | 30.8% | 20.4% | 64.6% | 9.6% | -0.01 R | -0.17 R | -3100.8 R |
| 1h | BTC, ETH, SOL | score >= 55 | 9 | 66.7% | 66.7% | 77.8% | 66.7% | 44.4% | 33.3% | 0.0% | +0.89 R | +0.78 R | +7.0 R |
| 1h | BTC, ETH, SOL | score >= 35 | 43 | 53.5% | 55.8% | 48.8% | 48.8% | 37.2% | 46.5% | 14.0% | +0.62 R | +0.52 R | +22.4 R |
| 1h | BTC, ETH, SOL | every setup | 519 | 34.7% | 47.2% | 49.7% | 31.8% | 22.0% | 63.8% | 8.5% | +0.03 R | -0.09 R | -47.1 R |
| 1h | BTC, ETH, SOL | random entries | 4402 | 34.1% | 49.0% | 49.4% | 31.2% | 20.6% | 64.8% | 8.2% | -0.02 R | -0.14 R | -609.4 R |
| 1h | 16 other pairs | score >= 55 | 31 | 19.4% | 45.2% | 51.6% | 19.4% | 16.1% | 80.6% | 0.0% | -0.36 R | -0.45 R | -13.8 R |
| 1h | 16 other pairs | score >= 35 | 233 | 34.8% | 51.1% | 46.8% | 32.2% | 22.7% | 63.9% | 6.0% | +0.02 R | -0.07 R | -17.2 R |
| 1h | 16 other pairs | every setup | 2770 | 33.9% | 48.0% | 48.2% | 31.0% | 19.6% | 65.0% | 9.2% | -0.03 R | -0.12 R | -337.9 R |
| 1h | 16 other pairs | random entries | 22305 | 34.5% | 49.1% | 49.5% | 31.3% | 20.4% | 64.2% | 9.2% | -0.01 R | -0.10 R | -2321.7 R |

**Last 90 days**

| Chart | Pairs | Signals | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5m | BTC, ETH, SOL | score >= 55 | 12 | 66.7% | 66.7% | 81.8% | 41.7% | 25.0% | 33.3% | 41.7% | +0.82 R | +0.60 R | +7.1 R |
| 5m | BTC, ETH, SOL | score >= 35 | 164 | 33.5% | 47.0% | 51.2% | 26.8% | 15.9% | 62.2% | 20.1% | -0.00 R | -0.24 R | -39.3 R |
| 5m | BTC, ETH, SOL | every setup | 1390 | 33.1% | 48.5% | 50.1% | 28.1% | 13.4% | 62.9% | 18.6% | -0.03 R | -0.27 R | -377.9 R |
| 5m | BTC, ETH, SOL | random entries | 1897 | 36.5% | 50.7% | 50.9% | 29.6% | 17.1% | 59.4% | 18.8% | +0.03 R | -0.20 R | -384.6 R |
| 5m | 16 other pairs | score >= 55 | 108 | 44.4% | 63.9% | 51.9% | 38.9% | 26.9% | 54.6% | 13.0% | +0.38 R | +0.19 R | +20.5 R |
| 5m | 16 other pairs | score >= 35 | 1187 | 35.5% | 48.8% | 49.0% | 31.7% | 19.0% | 62.1% | 13.5% | +0.05 R | -0.14 R | -166.8 R |
| 5m | 16 other pairs | every setup | 11123 | 33.5% | 48.3% | 49.0% | 30.1% | 15.0% | 64.8% | 13.3% | -0.02 R | -0.22 R | -2491.1 R |
| 5m | 16 other pairs | random entries | 14394 | 33.8% | 49.1% | 49.6% | 30.0% | 19.4% | 64.5% | 10.9% | -0.02 R | -0.22 R | -3159.8 R |
| 15m | BTC, ETH, SOL | score >= 55 | 11 | 63.6% | 54.5% | 36.4% | 54.5% | 36.4% | 36.4% | 18.2% | +0.93 R | +0.76 R | +8.4 R |
| 15m | BTC, ETH, SOL | score >= 35 | 101 | 38.6% | 52.5% | 52.5% | 33.7% | 25.7% | 61.4% | 10.9% | +0.22 R | +0.03 R | +2.9 R |
| 15m | BTC, ETH, SOL | every setup | 971 | 34.3% | 46.2% | 48.1% | 30.8% | 19.5% | 64.2% | 10.4% | +0.02 R | -0.18 R | -172.3 R |
| 15m | BTC, ETH, SOL | random entries | 3555 | 34.1% | 49.0% | 49.6% | 30.3% | 20.5% | 63.2% | 11.1% | +0.00 R | -0.19 R | -665.3 R |
| 15m | 16 other pairs | score >= 55 | 58 | 50.0% | 60.3% | 53.4% | 50.0% | 37.9% | 50.0% | 1.7% | +0.58 R | +0.44 R | +25.4 R |
| 15m | 16 other pairs | score >= 35 | 529 | 40.5% | 51.4% | 50.7% | 39.1% | 28.4% | 58.8% | 6.6% | +0.26 R | +0.12 R | +63.2 R |
| 15m | 16 other pairs | every setup | 5336 | 34.7% | 50.1% | 48.3% | 31.7% | 19.7% | 64.2% | 9.4% | +0.04 R | -0.11 R | -592.5 R |
| 15m | 16 other pairs | random entries | 19398 | 34.7% | 49.4% | 49.5% | 31.4% | 21.0% | 63.8% | 9.5% | +0.01 R | -0.13 R | -2548.2 R |
| 1h | BTC, ETH, SOL | score >= 55 | 4 | 50.0% | 25.0% | 50.0% | 50.0% | 50.0% | 50.0% | 0.0% | +0.75 R | +0.66 R | +2.6 R |
| 1h | BTC, ETH, SOL | score >= 35 | 26 | 57.7% | 50.0% | 46.2% | 53.8% | 46.2% | 42.3% | 11.5% | +0.90 R | +0.80 R | +20.7 R |
| 1h | BTC, ETH, SOL | every setup | 260 | 37.7% | 49.6% | 54.6% | 34.6% | 25.8% | 60.8% | 7.3% | +0.13 R | +0.01 R | +3.6 R |
| 1h | BTC, ETH, SOL | random entries | 4439 | 34.2% | 48.6% | 49.0% | 31.2% | 20.3% | 65.0% | 7.8% | -0.03 R | -0.14 R | -612.2 R |
| 1h | 16 other pairs | score >= 55 | 13 | 23.1% | 30.8% | 46.2% | 23.1% | 15.4% | 76.9% | 0.0% | -0.32 R | -0.39 R | -5.1 R |
| 1h | 16 other pairs | score >= 35 | 111 | 35.1% | 45.0% | 40.5% | 32.4% | 26.1% | 64.9% | 2.7% | +0.06 R | -0.03 R | -3.2 R |
| 1h | 16 other pairs | every setup | 1336 | 32.7% | 48.3% | 48.7% | 31.0% | 20.1% | 66.2% | 7.2% | -0.04 R | -0.13 R | -179.0 R |
| 1h | 16 other pairs | random entries | 22333 | 34.6% | 48.9% | 49.1% | 31.9% | 20.8% | 64.3% | 8.4% | -0.00 R | -0.09 R | -2084.5 R |

**After 17 Nov 2026 (unseen)**

| Chart | Pairs | Signals | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5m | BTC, ETH, SOL | score >= 55 | 5 | 60.0% | 60.0% | 75.0% | 20.0% | 20.0% | 40.0% | 40.0% | +0.46 R | +0.25 R | +1.3 R |
| 5m | BTC, ETH, SOL | score >= 35 | 44 | 34.1% | 47.7% | 52.4% | 31.8% | 27.3% | 59.1% | 13.6% | +0.20 R | -0.02 R | -0.9 R |
| 5m | BTC, ETH, SOL | every setup | 444 | 35.6% | 48.9% | 47.6% | 32.0% | 18.2% | 61.9% | 14.9% | +0.10 R | -0.12 R | -54.2 R |
| 5m | BTC, ETH, SOL | random entries | 3037 | 33.1% | 48.6% | 49.2% | 29.8% | 19.2% | 64.1% | 12.0% | -0.02 R | -0.24 R | -728.4 R |
| 5m | 16 other pairs | score >= 55 | 21 | 47.6% | 61.9% | 33.3% | 33.3% | 28.6% | 47.6% | 19.0% | +0.45 R | +0.28 R | +6.0 R |
| 5m | 16 other pairs | score >= 35 | 240 | 38.3% | 53.3% | 50.4% | 35.0% | 22.5% | 58.3% | 10.8% | +0.14 R | -0.04 R | -10.7 R |
| 5m | 16 other pairs | every setup | 2254 | 33.6% | 48.1% | 48.9% | 30.8% | 17.2% | 65.0% | 11.2% | +0.02 R | -0.18 R | -416.6 R |
| 5m | 16 other pairs | random entries | 15499 | 34.6% | 48.7% | 49.6% | 31.1% | 20.1% | 63.8% | 10.8% | +0.01 R | -0.19 R | -2981.1 R |
| 15m | BTC, ETH, SOL | score >= 55 | 7 | 71.4% | 71.4% | 57.1% | 57.1% | 42.9% | 28.6% | 14.3% | +1.25 R | +1.11 R | +7.8 R |
| 15m | BTC, ETH, SOL | score >= 35 | 25 | 48.0% | 72.0% | 60.0% | 48.0% | 40.0% | 52.0% | 4.0% | +0.66 R | +0.50 R | +12.5 R |
| 15m | BTC, ETH, SOL | every setup | 217 | 40.1% | 55.3% | 51.2% | 38.7% | 28.1% | 59.4% | 6.5% | +0.30 R | +0.14 R | +29.9 R |
| 15m | BTC, ETH, SOL | random entries | 4319 | 36.1% | 49.8% | 50.2% | 33.9% | 23.8% | 63.5% | 6.7% | +0.08 R | -0.08 R | -340.8 R |
| 15m | 16 other pairs | score >= 55 | 15 | 60.0% | 80.0% | 60.0% | 60.0% | 46.7% | 40.0% | 0.0% | +0.84 R | +0.71 R | +10.6 R |
| 15m | 16 other pairs | score >= 35 | 122 | 43.4% | 53.3% | 57.4% | 43.4% | 36.9% | 55.7% | 2.5% | +0.45 R | +0.29 R | +35.7 R |
| 15m | 16 other pairs | every setup | 1090 | 32.8% | 48.8% | 47.2% | 31.8% | 23.5% | 66.8% | 4.8% | +0.06 R | -0.09 R | -99.4 R |
| 15m | 16 other pairs | random entries | 20924 | 34.9% | 48.7% | 49.0% | 32.8% | 22.3% | 64.1% | 7.6% | +0.04 R | -0.11 R | -2333.7 R |
| 1h | BTC, ETH, SOL | score >= 55 | 2 | 100.0% | 50.0% | 100.0% | 100.0% | 100.0% | 0.0% | 0.0% | +2.50 R | +2.43 R | +4.9 R |
| 1h | BTC, ETH, SOL | score >= 35 | 7 | 100.0% | 85.7% | 85.7% | 100.0% | 100.0% | 0.0% | 0.0% | +2.50 R | +2.44 R | +17.1 R |
| 1h | BTC, ETH, SOL | every setup | 57 | 45.6% | 50.9% | 61.4% | 45.6% | 36.8% | 54.4% | 3.5% | +0.46 R | +0.37 R | +21.3 R |
| 1h | BTC, ETH, SOL | random entries | 4500 | 33.6% | 50.2% | 50.9% | 32.4% | 21.3% | 66.1% | 3.3% | -0.05 R | -0.13 R | -579.9 R |
| 1h | 16 other pairs | score >= 55 | 2 | 0.0% | 0.0% | 50.0% | 0.0% | 0.0% | 100.0% | 0.0% | -1.00 R | -1.06 R | -2.1 R |
| 1h | 16 other pairs | score >= 35 | 32 | 46.9% | 50.0% | 43.8% | 46.9% | 43.8% | 53.1% | 0.0% | +0.58 R | +0.50 R | +16.1 R |
| 1h | 16 other pairs | every setup | 261 | 37.9% | 47.1% | 52.1% | 37.5% | 27.2% | 62.1% | 2.7% | +0.14 R | +0.06 R | +16.4 R |
| 1h | 16 other pairs | random entries | 23325 | 35.4% | 49.3% | 49.7% | 34.3% | 23.4% | 64.2% | 4.2% | +0.03 R | -0.06 R | -1348.2 R |

**Each setup on its own, last 180 days**

| Chart | Pairs | Setup | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5m | BTC, ETH, SOL | A | 430 | 32.8% | 52.6% | 50.3% | 29.1% | 13.0% | 63.7% | 19.3% | -0.03 R | -0.28 R | -119.2 R |
| 5m | BTC, ETH, SOL | B | 248 | 42.7% | 56.9% | 52.4% | 36.3% | 18.5% | 54.4% | 20.6% | +0.24 R | -0.01 R | -1.5 R |
| 5m | BTC, ETH, SOL | C | 86 | 38.4% | 48.8% | 51.2% | 37.2% | 19.8% | 60.5% | 8.1% | +0.17 R | -0.09 R | -7.7 R |
| 5m | BTC, ETH, SOL | D | 1683 | 31.6% | 45.5% | 50.5% | 25.7% | 11.3% | 64.1% | 20.0% | -0.10 R | -0.34 R | -567.3 R |
| 5m | 16 other pairs | A | 3478 | 33.4% | 49.9% | 49.0% | 30.2% | 15.0% | 64.4% | 13.3% | -0.03 R | -0.24 R | -852.2 R |
| 5m | 16 other pairs | B | 2091 | 32.7% | 46.7% | 47.4% | 29.7% | 17.6% | 64.8% | 12.1% | -0.01 R | -0.22 R | -453.6 R |
| 5m | 16 other pairs | C | 703 | 34.6% | 46.5% | 47.9% | 33.6% | 19.2% | 64.9% | 4.8% | +0.01 R | -0.22 R | -155.7 R |
| 5m | 16 other pairs | D | 13353 | 34.1% | 48.4% | 49.6% | 30.2% | 14.1% | 64.0% | 15.4% | -0.01 R | -0.22 R | -2932.5 R |
| 15m | BTC, ETH, SOL | A | 330 | 33.3% | 57.6% | 48.2% | 30.0% | 16.1% | 65.2% | 11.8% | -0.04 R | -0.25 R | -82.9 R |
| 15m | BTC, ETH, SOL | B | 162 | 33.3% | 52.5% | 46.9% | 30.9% | 21.6% | 64.8% | 8.0% | +0.02 R | -0.16 R | -26.4 R |
| 15m | BTC, ETH, SOL | C | 133 | 30.8% | 45.1% | 46.6% | 30.1% | 22.6% | 67.7% | 6.0% | +0.04 R | -0.18 R | -24.6 R |
| 15m | BTC, ETH, SOL | D | 1249 | 35.2% | 45.8% | 49.2% | 31.3% | 17.9% | 63.1% | 12.6% | +0.02 R | -0.17 R | -216.5 R |
| 15m | 16 other pairs | A | 1799 | 36.4% | 51.9% | 50.1% | 33.6% | 20.0% | 62.7% | 9.1% | +0.06 R | -0.10 R | -183.5 R |
| 15m | 16 other pairs | B | 900 | 35.4% | 47.7% | 51.9% | 31.1% | 18.1% | 63.6% | 10.9% | -0.00 R | -0.15 R | -135.9 R |
| 15m | 16 other pairs | C | 802 | 35.0% | 48.0% | 44.9% | 34.8% | 23.7% | 64.8% | 2.9% | +0.10 R | -0.11 R | -86.1 R |
| 15m | 16 other pairs | D | 6969 | 34.2% | 48.3% | 48.4% | 30.8% | 17.6% | 64.5% | 11.5% | -0.00 R | -0.16 R | -1095.2 R |
| 1h | BTC, ETH, SOL | A | 95 | 43.2% | 55.8% | 57.9% | 41.1% | 29.5% | 56.8% | 7.4% | +0.28 R | +0.15 R | +14.0 R |
| 1h | BTC, ETH, SOL | B | 38 | 31.6% | 55.3% | 50.0% | 28.9% | 18.4% | 68.4% | 5.3% | -0.10 R | -0.21 R | -8.1 R |
| 1h | BTC, ETH, SOL | C | 0 | | | | | | | | | | |
| 1h | BTC, ETH, SOL | D | 386 | 32.9% | 44.3% | 47.7% | 29.8% | 20.5% | 65.0% | 9.1% | -0.03 R | -0.14 R | -53.0 R |
| 1h | 16 other pairs | A | 530 | 35.1% | 52.3% | 51.9% | 32.5% | 23.2% | 64.0% | 7.0% | +0.04 R | -0.07 R | -34.7 R |
| 1h | 16 other pairs | B | 175 | 37.1% | 46.3% | 50.3% | 36.0% | 20.0% | 58.9% | 13.1% | +0.08 R | -0.01 R | -2.5 R |
| 1h | 16 other pairs | C | 0 | | | | | | | | | | |
| 1h | 16 other pairs | D | 2065 | 33.3% | 47.0% | 47.0% | 30.2% | 18.6% | 65.8% | 9.5% | -0.05 R | -0.15 R | -300.8 R |

Reproduce with `python live_tracker.py --once --tf 5m,15m,1h` (updates the candle files) and `python recent_backtest.py`.

### Live forward test

`python/live_tracker.py` has watched 19 Binance pairs on the 15-minute chart since 4 December 2026, 22:21 UTC. At each candle close it logs every new setup, whatever its score, to [`live/ledger.jsonl`](../live/ledger.jsonl), then follows each order on 1-minute candles with the backtest's exit rules. No orders are sent. It can track 5m and 1h as well (`--tf 5m,15m,1h`).

Read these numbers as a check that the tracker and the engine agree, not as a measure of accuracy:

- **The sample is small.** About a day and a half of signals, a position can run for 24 hours, and score ≥ 55 signals come about once every few weeks per pair.
- **Signals in the first nine hours were logged late.** The laptop running the tracker slept for most of that time and woke every 15–50 minutes, so the tracker caught up from exchange history; those entries were written a median of about 7 minutes after the candle closed, the longest 27 minutes. From 07:52 UTC on 5 December it ran awake for some hours, then slept again at times; the delay line below covers the whole run. Outcomes come from exchange 1-minute candles, so they are unaffected, but a late entry is not a prediction made at the close. The ledger records the delay for each signal (`lag_s`).
- **The ledger matches the engine.** Re-running detection on the stored candles after the first nine hours gave the same setups, and none changed on re-reading (no repaints).
- **Stock and commodity markets were closed** for the weekend. The two gold tokens (PAXG, XAUT) are the only non-crypto exposure.

Tracker started 2026-12-04T22:21:16Z UTC (2 start(s)); 115 setups logged; report at 2026-12-06 09:42 UTC.

**15m chart - BTC, ETH, SOL**

| Signals | Logged | Right after 15m | Right after 1h | Right after 4h | Orders placed | Filled | Closed | Won | Reached TP1 | Reached TP2 | Stopped before TP1 | Avg after costs | Total closed | Still open (marked) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 1 | 100% of 1 | 100% of 1 | 100% of 1 | 1 | 0 | 0 | - | - | - | - | +0.00 R | +0.0 R | 0 at +0.0 R |
| score >= 35 | 4 | 75% of 4 | 50% of 4 | 25% of 4 | 4 | 3 | 3 | 33% of 3 | 33% of 3 | 0% of 3 | 67% of 3 | -0.59 R | -1.8 R | 0 at +0.0 R |
| every setup | 18 | 61% of 18 | 56% of 18 | 50% of 16 | 15 | 13 | 6 | 17% of 6 | 17% of 6 | 0% of 6 | 83% of 6 | -0.82 R | -4.9 R | 7 at +7.8 R |

**15m chart - all 19 pairs**

| Signals | Logged | Right after 15m | Right after 1h | Right after 4h | Orders placed | Filled | Closed | Won | Reached TP1 | Reached TP2 | Stopped before TP1 | Avg after costs | Total closed | Still open (marked) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 1 | 100% of 1 | 100% of 1 | 100% of 1 | 1 | 0 | 0 | - | - | - | - | +0.00 R | +0.0 R | 0 at +0.0 R |
| score >= 35 | 17 | 41% of 17 | 53% of 17 | 47% of 17 | 14 | 11 | 11 | 36% of 11 | 36% of 11 | 9% of 11 | 64% of 11 | -0.17 R | -1.8 R | 0 at +0.0 R |
| every setup | 115 | 48% of 112 | 47% of 112 | 50% of 107 | 88 | 81 | 44 | 30% of 44 | 30% of 44 | 9% of 44 | 68% of 44 | -0.30 R | -13.0 R | 37 at +25.0 R |

1-minute follower vs chart-timeframe engine on 41 closed trades: same exit reason in 41; mean difference +0.000 R.
Repaints (a logged setup that changed or vanished on re-reading history): 0.
Delay between candle close and the ledger entry: median 878 s, max 4601 s.

| Candle close (UTC) | Chart | Pair | Setup | Side | Score | Entry | Stop | TP1 | TP2 | Status | TP1 hit | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-04 22:45 | 15m | PAXGUSDT | D market | SHORT | -14 | 3762.88 | 3782.63 | 3723.38 | 3664.13 | closed | yes | +0.98 R (TIME, 1455 min) |
| 2026-12-04 23:00 | 15m | ZECUSDT | D market | SHORT | -2 | 914.09 | 988.011 | 767.359 | 683.12 | closed | yes | +1.50 R (TIME, 1455 min) |
| 2026-12-04 23:00 | 15m | ZECUSDT | A limit | SHORT | 7 | 940.195 | 988.011 | 844.564 | 701.117 | closed | yes | +2.18 R (TIME, 1453 min) |
| 2026-12-04 23:00 | 15m | XAUTUSDT | D market | SHORT | -1 | 3747.03 | 3778.72 | 3684.81 | 3630.92 | closed |  | -0.31 R (TIME, 1455 min) |
| 2026-12-04 23:00 | 15m | XAUTUSDT | A limit | SHORT | 12 | 3767.79 | 3778.72 | 3745.92 | 3713.12 | not placed |  |  |
| 2026-12-04 23:15 | 15m | PAXGUSDT | A limit | SHORT | 10 | 3768.6 | 3783.12 | 3739.56 | 3696 | not placed |  |  |
| 2026-12-05 06:00 | 15m | XRPUSDT | D market | SHORT | 39 | 0.7344 | 0.753357 | 0.696786 | 0.6461 | closed |  | -1.06 R (SL, 156 min) |
| 2026-12-05 06:45 | 15m | AVAXUSDT | D market | SHORT | 45 | 5.443 | 5.54271 | 5.24358 | 5 | closed | yes | +1.03 R (TIME, 1455 min) |
| 2026-12-05 06:45 | 15m | DOTUSDT | D market | SHORT | 44 | 0.504 | 0.519175 | 0.470651 | 0.454476 | closed | yes | +0.86 R (TIME, 1455 min) |
| 2026-12-05 09:00 | 15m | NEARUSDT | D market | SHORT | 24 | 2.836 | 2.91205 | 2.6839 | 2.60784 | closed | yes | +2.45 R (TP2, 229 min) |
| 2026-12-05 09:00 | 15m | ZECUSDT | D market | SHORT | 15 | 828.29 | 861.786 | 761.028 | 727.443 | closed | yes | +0.47 R (SL2, 753 min) |
| 2026-12-05 09:00 | 15m | XAUTUSDT | D market | LONG | 14 | 3755.21 | 3745.37 | 3774.89 | 3784.73 | not placed |  |  |
| 2026-12-05 09:15 | 15m | LINKUSDT | D market | SHORT | 27 | 7.557 | 7.66611 | 7.34177 | 7.186 | closed | yes | +2.61 R (TP2, 192 min) |
| 2026-12-05 09:15 | 15m | BCHUSDT | D market | SHORT | 44 | 166.6 | 173.478 | 152.845 | 145.967 | not placed |  |  |
| 2026-12-05 09:30 | 15m | ADAUSDT | D market | SHORT | 35 | 0.1217 | 0.123918 | 0.117565 | 0.115 | closed | yes | +2.48 R (TP2, 200 min) |
| 2026-12-05 09:30 | 15m | LINKUSDT | A limit | SHORT | 51 | 7.577 | 7.66649 | 7.39802 | 7.186 | never filled |  |  |
| 2026-12-05 10:15 | 15m | LTCUSDT | D market | LONG | -24 | 34.16 | 33.6798 | 35.1203 | 36.5608 | closed |  | -1.10 R (SL, 15 min) |
| 2026-12-05 10:15 | 15m | TRXUSDT | D market | LONG | -12 | 0.26 | 0.254058 | 0.271884 | 0.2847 | not placed |  |  |
| 2026-12-05 10:15 | 15m | SUIUSDT | D market | LONG | -19 | 0.5665 | 0.558036 | 0.583427 | 0.608818 | closed |  | -1.09 R (SL, 15 min) |
| 2026-12-05 10:15 | 15m | UNIUSDT | D market | LONG | -16 | 3.831 | 3.74239 | 4.01722 | 4.29204 | closed |  | -1.03 R (SL, 16 min) |
| 2026-12-05 10:15 | 15m | DOTUSDT | D market | LONG | -20 | 0.509 | 0.497068 | 0.535864 | 0.574661 | closed |  | -0.98 R (SL, 16 min) |
| 2026-12-05 10:15 | 15m | PAXGUSDT | D market | LONG | 24 | 3761.36 | 3749.24 | 3785.59 | 3797.71 | not placed |  |  |
| 2026-12-05 10:15 | 15m | XAUTUSDT | A limit | LONG | 13 | 3754.16 | 3745.51 | 3771.45 | 3782.72 | not placed |  |  |
| 2026-12-05 10:30 | 15m | BNBUSDT | D market | SHORT | 38 | 435.81 | 446.537 | 414.386 | 398.65 | open | yes | +0.82 R so far |
| 2026-12-05 10:30 | 15m | LTCUSDT | A limit | SHORT | 51 | 34.095 | 34.5443 | 33.1964 | 31.8485 | closed | yes | +3.39 R (TP2, 137 min) |
| 2026-12-05 10:30 | 15m | SUIUSDT | D market | SHORT | 41 | 0.5565 | 0.572914 | 0.523973 | 0.498 | closed | yes | +0.45 R (SL2, 934 min) |
| 2026-12-05 10:45 | 15m | ETHUSDT | D market | LONG | 3 | 1407.89 | 1361.72 | 1500.41 | 1597.87 | closed |  | -1.04 R (SL, 66 min) |
| 2026-12-05 11:45 | 15m | XRPUSDT | D market | SHORT | 37 | 0.7382 | 0.751873 | 0.710854 | 0.669835 | closed | yes | +0.42 R (SL2, 1218 min) |
| 2026-12-05 11:45 | 15m | BNBUSDT | A limit | SHORT | 42 | 443.24 | 446.678 | 436.364 | 426.051 | never filled |  |  |
| 2026-12-05 12:00 | 15m | PAXGUSDT | D market | SHORT | 15 | 3755.19 | 3766.2 | 3733.17 | 3721.28 | not placed |  |  |
| 2026-12-05 12:00 | 15m | XAUTUSDT | D market | SHORT | 28 | 3752.02 | 3759.01 | 3738.03 | 3717.05 | not placed |  |  |
| 2026-12-05 12:15 | 15m | ETHUSDT | A limit | SHORT | 58 | 1387.91 | 1427.16 | 1309.4 | 1270.15 | never filled |  |  |
| 2026-12-05 12:15 | 15m | XRPUSDT | A limit | SHORT | 50 | 0.73645 | 0.751882 | 0.705585 | 0.659288 | closed |  | -1.07 R (SL, 1073 min) |
| 2026-12-05 12:15 | 15m | UNIUSDT | A limit | SHORT | 52 | 3.7825 | 3.8825 | 3.58249 | 3.374 | closed |  | -1.05 R (SL, 880 min) |
| 2026-12-05 12:30 | 15m | NEARUSDT | A limit | SHORT | 55 | 2.721 | 2.91307 | 2.33686 | 2.14479 | not placed |  |  |
| 2026-12-05 13:00 | 15m | PAXGUSDT | A limit | SHORT | 35 | 3756.68 | 3766.25 | 3737.55 | 3708.85 | not placed |  |  |
| 2026-12-05 13:45 | 15m | ADAUSDT | D market | LONG | -15 | 0.1166 | 0.112496 | 0.124508 | 0.13652 | open |  | +1.57 R so far |
| 2026-12-05 13:45 | 15m | SUIUSDT | D market | LONG | -22 | 0.5354 | 0.512296 | 0.581607 | 0.650918 | open |  | +1.42 R so far |
| 2026-12-05 13:45 | 15m | UNIUSDT | D market | LONG | -10 | 3.645 | 3.46105 | 4.00691 | 4.55276 | open |  | +1.13 R so far |
| 2026-12-05 13:45 | 15m | DOTUSDT | D market | LONG | -9 | 0.483 | 0.458592 | 0.534815 | 0.611038 | open |  | +1.14 R so far |
| 2026-12-05 14:00 | 15m | DOGEUSDT | D market | LONG | -12 | 0.04361 | 0.0421803 | 0.0464694 | 0.0507586 | closed |  | -1.04 R (SL, 108 min) |
| 2026-12-05 14:00 | 15m | LINKUSDT | D market | LONG | -9 | 7.138 | 6.84037 | 7.73926 | 8.63814 | open |  | +0.72 R so far |
| 2026-12-05 14:00 | 15m | LTCUSDT | D market | LONG | -11 | 32.36 | 31.049 | 34.982 | 38.915 | open |  | +0.25 R so far |
| 2026-12-05 14:30 | 15m | XRPUSDT | D market | LONG | -9 | 0.7419 | 0.69786 | 0.82998 | 0.87402 | not placed |  |  |
| 2026-12-05 15:15 | 15m | BNBUSDT | C market | SHORT | 36 | 416.08 | 420.531 | 407.209 | 398.65 | closed |  | -1.13 R (SL, 4 min) |
| 2026-12-05 15:15 | 15m | TRXUSDT | C market | SHORT | 36 | 0.2553 | 0.255943 | 0.254013 | 0.25337 | not placed |  |  |
| 2026-12-05 15:45 | 15m | BTCUSDT | C market | SHORT | 26 | 42804.4 | 43119.4 | 42174.4 | 41229.3 | not placed |  |  |
| 2026-12-05 15:45 | 15m | ETHUSDT | C market | SHORT | 36 | 1305.51 | 1315.54 | 1285.54 | 1255.54 | closed | yes | +0.31 R (SL2, 74 min) |
| 2026-12-05 15:45 | 15m | BCHUSDT | C market | SHORT | 33 | 151.2 | 154.293 | 145.014 | 141.921 | closed |  | -1.07 R (SL, 73 min) |
| 2026-12-05 16:45 | 15m | SOLUSDT | D market | LONG | -25 | 54.87 | 53.3833 | 57.8435 | 62.3037 | open | yes | +2.49 R so far |
| 2026-12-05 16:45 | 15m | PAXGUSDT | C market | LONG | 7 | 3754.42 | 3748.59 | 3766.08 | 3773.11 | not placed |  |  |
| 2026-12-05 16:45 | 15m | XAUTUSDT | C market | LONG | 7 | 3751.64 | 3748.77 | 3757.39 | 3762.02 | not placed |  |  |
| 2026-12-05 17:00 | 15m | ETHUSDT | D market | LONG | -32 | 1314.03 | 1269.57 | 1403.39 | 1537.21 | open | yes | +1.99 R so far |
| 2026-12-05 17:00 | 15m | AVAXUSDT | D market | LONG | -17 | 5.273 | 5.0929 | 5.63919 | 6.18548 | open |  | +0.89 R so far |
| 2026-12-05 17:30 | 15m | BTCUSDT | D market | LONG | 12 | 44392 | 41312.8 | 50550.3 | 53637.5 | not placed |  |  |
| 2026-12-05 17:30 | 15m | BNBUSDT | D market | LONG | 6 | 430.68 | 410.11 | 472.301 | 526.71 | open |  | +0.43 R so far |
| 2026-12-05 17:30 | 15m | TRXUSDT | D market | LONG | 11 | 0.2569 | 0.254942 | 0.261116 | 0.2664 | closed |  | -1.13 R (SL, 141 min) |
| 2026-12-05 17:30 | 15m | ZECUSDT | D market | LONG | 12 | 825.66 | 742.395 | 992.19 | 1075.45 | not placed |  |  |
| 2026-12-05 17:30 | 15m | BCHUSDT | A limit | LONG | 7 | 154.25 | 148.961 | 164.829 | 171.4 | open | yes | +2.30 R so far |
| 2026-12-05 17:45 | 15m | ADAUSDT | A limit | LONG | 15 | 0.12135 | 0.112482 | 0.139087 | 0.147955 | not placed |  |  |
| 2026-12-05 17:45 | 15m | NEARUSDT | A limit | LONG | 9 | 2.638 | 2.52623 | 2.86155 | 3.19687 | never filled |  |  |
| 2026-12-05 18:15 | 15m | LTCUSDT | D market | SHORT | 20 | 32.43 | 33.3633 | 30.5934 | 29.6701 | open |  | -0.28 R so far |
| 2026-12-05 18:15 | 15m | XAUTUSDT | D market | SHORT | 9 | 3750.26 | 3756.26 | 3738.26 | 3720.25 | not placed |  |  |
| 2026-12-05 18:30 | 15m | BCHUSDT | D market | SHORT | 20 | 156.1 | 160.705 | 146.891 | 142.286 | closed |  | -1.05 R (SL, 459 min) |
| 2026-12-05 18:30 | 15m | XAUTUSDT | A limit | SHORT | 32 | 3750.5 | 3756.27 | 3738.96 | 3721.65 | not placed |  |  |
| 2026-12-05 18:45 | 15m | DOGEUSDT | D market | SHORT | 34 | 0.04352 | 0.0454552 | 0.0396496 | 0.0377144 | closed |  | -1.03 R (SL, 438 min) |
| 2026-12-05 18:45 | 15m | ADAUSDT | D market | SHORT | 31 | 0.1206 | 0.124789 | 0.111922 | 0.107633 | open |  | -0.54 R so far |
| 2026-12-05 18:45 | 15m | AVAXUSDT | D market | SHORT | 34 | 5.29 | 5.43936 | 4.99128 | 4.84192 | closed |  | -1.05 R (SL, 394 min) |
| 2026-12-05 19:15 | 15m | BTCUSDT | D market | SHORT | 32 | 43415.9 | 44514.7 | 41212.4 | 40111.7 | closed |  | -1.05 R (SL, 493 min) |
| 2026-12-05 19:30 | 15m | UNIUSDT | D market | SHORT | 33 | 3.678 | 3.78856 | 3.45688 | 3.34632 | closed |  | -1.05 R (SL, 114 min) |
| 2026-12-05 19:30 | 15m | ETHUSDT | D market | SHORT | 46 | 1315.12 | 1364.89 | 1215.58 | 1165.81 | closed |  | -1.04 R (SL, 404 min) |
| 2026-12-05 19:30 | 15m | SOLUSDT | D market | SHORT | 40 | 55.69 | 57.1902 | 52.6596 | 51.1494 | closed |  | -1.04 R (SL, 123 min) |
| 2026-12-05 19:30 | 15m | XRPUSDT | D market | SHORT | 33 | 0.7298 | 0.746157 | 0.697087 | 0.648017 | closed |  | -1.06 R (SL, 155 min) |
| 2026-12-05 19:30 | 15m | BNBUSDT | D market | SHORT | 32 | 422.46 | 434.928 | 397.524 | 385.056 | closed |  | -1.05 R (SL, 389 min) |
| 2026-12-05 19:30 | 15m | LINKUSDT | D market | SHORT | 33 | 7.18 | 7.37511 | 6.78977 | 6.59466 | closed |  | -1.05 R (SL, 123 min) |
| 2026-12-05 19:45 | 15m | SUIUSDT | D market | SHORT | 35 | 0.5467 | 0.572706 | 0.494988 | 0.469082 | closed |  | -1.03 R (SL, 379 min) |
| 2026-12-05 20:00 | 15m | XAUTUSDT | D market | LONG | 12 | 3750.97 | 3746.26 | 3760.38 | 3767 | not placed |  |  |
| 2026-12-05 20:15 | 15m | DOGEUSDT | D market | LONG | -7 | 0.04415 | 0.0433114 | 0.0458272 | 0.04675 | open | yes | +2.01 R so far |
| 2026-12-05 20:45 | 15m | ZECUSDT | D market | SHORT | 0 | 824.07 | 843.564 | 784.452 | 742 | closed |  | -1.05 R (SL, 39 min) |
| 2026-12-05 21:15 | 15m | SOLUSDT | D market | LONG | 10 | 56.71 | 55.3454 | 59.4393 | 63.5332 | open | yes | +1.95 R so far |
| 2026-12-05 21:15 | 15m | AVAXUSDT | D market | LONG | 4 | 5.351 | 5.21167 | 5.63266 | 6.05366 | open |  | +0.60 R so far |
| 2026-12-05 21:15 | 15m | SUIUSDT | D market | LONG | 9 | 0.5617 | 0.543676 | 0.598047 | 0.652418 | open |  | +0.35 R so far |
| 2026-12-05 21:15 | 15m | UNIUSDT | D market | LONG | 9 | 3.755 | 3.64982 | 3.96835 | 4.28689 | open |  | +0.90 R so far |
| 2026-12-05 21:30 | 15m | XRPUSDT | D market | LONG | 12 | 0.7414 | 0.724085 | 0.77633 | 0.828576 | open |  | +0.42 R so far |
| 2026-12-05 21:30 | 15m | BNBUSDT | D market | LONG | 11 | 429.01 | 418.308 | 450.565 | 482.822 | open |  | +0.99 R so far |
| 2026-12-05 21:30 | 15m | LINKUSDT | D market | LONG | 3 | 7.338 | 7.11362 | 7.79277 | 8.47192 | open |  | +0.08 R so far |
| 2026-12-05 21:45 | 15m | DOTUSDT | A limit | LONG | 14 | 0.507 | 0.49307 | 0.53486 | 0.576651 | open |  | +0.36 R so far |
| 2026-12-05 22:30 | 15m | ETHUSDT | D market | LONG | 2 | 1344.54 | 1297.81 | 1437.99 | 1578.18 | open |  | +1.23 R so far |
| 2026-12-05 23:00 | 15m | ZECUSDT | D market | SHORT | 7 | 835.96 | 870.5 | 766.851 | 732.301 | open |  | +0.60 R so far |
| 2026-12-05 23:15 | 15m | ZECUSDT | B market | SHORT | 6 | 837.35 | 869.613 | 773.244 | 741.121 | open |  | +0.69 R so far |
| 2026-12-05 23:30 | 15m | SOLUSDT | A limit | SHORT | 31 | 56.775 | 57.7415 | 54.8421 | 53.02 | closed |  | -1.08 R (SL, 70 min) |
| 2026-12-05 23:30 | 15m | DOTUSDT | D market | SHORT | 34 | 0.503 | 0.51685 | 0.4753 | 0.46 | open |  | -0.65 R so far |
| 2026-12-05 23:30 | 15m | PAXGUSDT | D market | SHORT | 23 | 3752.17 | 3756.21 | 3744.08 | 3731.95 | not placed |  |  |
| 2026-12-06 00:15 | 15m | LTCUSDT | D market | LONG | -14 | 32.41 | 31.7907 | 33.6786 | 34.49 | open |  | +0.44 R so far |
| 2026-12-06 00:30 | 15m | ADAUSDT | A limit | LONG | 11 | 0.1226 | 0.120327 | 0.127146 | 0.129418 | open |  | +0.13 R so far |
| 2026-12-06 00:45 | 15m | BTCUSDT | D market | LONG | 7 | 43358.5 | 42536 | 45003.5 | 45937.5 | open |  | +0.77 R so far |
| 2026-12-06 00:45 | 15m | SOLUSDT | A limit | LONG | 16 | 57.045 | 55.3667 | 60.4016 | 62.0799 | not placed |  |  |
| 2026-12-06 01:15 | 15m | ADAUSDT | D market | SHORT | 10 | 0.1223 | 0.123764 | 0.119371 | 0.115 | closed |  | -1.12 R (SL, 407 min) |
| 2026-12-06 01:15 | 15m | ZECUSDT | D market | LONG | 4 | 833.77 | 816.469 | 868.612 | 920.755 | closed |  | -1.06 R (SL, 60 min) |
| 2026-12-06 01:45 | 15m | PAXGUSDT | D market | SHORT | -10 | 3753.57 | 3758.01 | 3744.68 | 3740.24 | not placed |  |  |
| 2026-12-06 02:00 | 15m | NEARUSDT | D market | LONG | 9 | 2.849 | 2.7656 | 3.01581 | 3.09921 | open |  | +0.19 R so far |
| 2026-12-06 02:15 | 15m | ZECUSDT | A limit | SHORT | 23 | 830.57 | 870.154 | 751.401 | 711.817 | open |  | +0.39 R so far |
| 2026-12-06 02:30 | 15m | XAUTUSDT | D market | SHORT | -7 | 3750.66 | 3754.4 | 3743.18 | 3739.44 | not placed |  |  |
| 2026-12-06 03:15 | 15m | BTCUSDT | A limit | LONG | 15 | 43378.9 | 42543.9 | 45048.9 | 45937.5 | pending |  |  |
| 2026-12-06 03:30 | 15m | ZECUSDT | D market | LONG | 8 | 828.36 | 805.277 | 874.767 | 928.7 | closed |  | -1.05 R (SL, 190 min) |
| 2026-12-06 04:15 | 15m | DOTUSDT | D market | SHORT | 9 | 0.508 | 0.515716 | 0.492569 | 0.469422 | open |  | -0.52 R so far |
| 2026-12-06 04:30 | 15m | SOLUSDT | B market | SHORT | 4 | 59.05 | 59.8565 | 57.4069 | 56.55 | open |  | -0.29 R so far |
| 2026-12-06 04:30 | 15m | XAUTUSDT | D market | LONG | 23 | 3753.01 | 3749.28 | 3760.47 | 3767 | not placed |  |  |
| 2026-12-06 04:45 | 15m | LTCUSDT | D market | SHORT | 16 | 32.85 | 33.3029 | 31.9741 | 31.13 | open |  | +0.36 R so far |
| 2026-12-06 04:45 | 15m | UNIUSDT | D market | SHORT | 13 | 3.81 | 3.85498 | 3.72004 | 3.591 | closed |  | -1.12 R (SL, 171 min) |
| 2026-12-06 05:00 | 15m | XRPUSDT | D market | SHORT | 19 | 0.7394 | 0.751335 | 0.71583 | 0.6996 | closed |  | -1.10 R (SL, 183 min) |
| 2026-12-06 06:45 | 15m | BTCUSDT | D market | SHORT | 21 | 43755.9 | 44399.3 | 42469.2 | 40832.9 | open |  | -0.36 R so far |
| 2026-12-06 08:00 | 15m | BNBUSDT | A limit | LONG | 20 | 437.755 | 433.876 | 445.514 | 449.393 | pending |  |  |
| 2026-12-06 08:30 | 15m | SUIUSDT | D market | SHORT | 15 | 0.5681 | 0.57608 | 0.552141 | 0.528202 | open |  | -0.00 R so far |
| 2026-12-06 08:45 | 15m | BCHUSDT | A limit | LONG | 13 | 166.2 | 163.388 | 171.823 | 174.635 | pending |  |  |

Run `python live_report.py` for the current state; the tracker can be left running or restarted, and rebuilds its state from the ledger.
