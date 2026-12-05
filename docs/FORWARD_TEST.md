# Recent backtest and live forward test

Two checks of the published configuration, with nothing re-tuned: a backtest over the most recent months on the 5-minute, 15-minute and 1-hour charts, and a live paper run on the 15-minute chart in which every signal is written down before its outcome exists.

## What the recent months show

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

## Live forward test

`python/live_tracker.py` has watched 19 Binance pairs on the 15-minute chart since 4 December 2026, 22:21 UTC. At each candle close it logs every new setup, whatever its score, to [`live/ledger.jsonl`](../live/ledger.jsonl), then follows each order on 1-minute candles with the backtest's exit rules. No orders are sent. It can track 5m and 1h as well (`--tf 5m,15m,1h`).

Read these numbers as a check that the tracker and the engine agree, not as a measure of accuracy:

- **The sample is small.** A position can run for 24 hours, and score ≥ 55 signals come about once every few weeks per pair.
- **Signals in the first nine hours were logged late.** The laptop running the tracker slept for most of that time and woke every 15–50 minutes, so the tracker caught up from exchange history; those entries were written a median of about 7 minutes after the candle closed, the longest 27 minutes. From 07:52 UTC on 5 December it ran awake. Outcomes come from exchange 1-minute candles, so they are unaffected, but a late entry is not a prediction made at the close. The ledger records the delay for each signal (`lag_s`).
- **The ledger matches the engine.** Re-running detection on the stored candles after the first nine hours gave the same setups, and none changed on re-reading (no repaints).
- **Stock and commodity markets were closed** for the weekend. The two gold tokens (PAXG, XAUT) are the only non-crypto exposure.

Tracker started 2026-12-04T22:21:16Z UTC (2 start(s)); 26 setups logged; report at 2026-12-05 10:34 UTC.

**15m chart - BTC, ETH, SOL**

| Signals | Logged | Right after 15m | Right after 1h | Right after 4h | Orders placed | Filled | Closed | Won | Reached TP1 | Reached TP2 | Stopped before TP1 | Avg after costs | Total closed | Still open (marked) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 0 | - | - | - | 0 | 0 | 0 | - | - | - | - | +0.00 R | +0.0 R | 0 at +0.0 R |
| score >= 35 | 0 | - | - | - | 0 | 0 | 0 | - | - | - | - | +0.00 R | +0.0 R | 0 at +0.0 R |
| every setup | 0 | - | - | - | 0 | 0 | 0 | - | - | - | - | +0.00 R | +0.0 R | 0 at +0.0 R |

**15m chart - all 19 pairs**

| Signals | Logged | Right after 15m | Right after 1h | Right after 4h | Orders placed | Filled | Closed | Won | Reached TP1 | Reached TP2 | Stopped before TP1 | Avg after costs | Total closed | Still open (marked) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 0 | - | - | - | 0 | 0 | 0 | - | - | - | - | +0.00 R | +0.0 R | 0 at +0.0 R |
| score >= 35 | 6 | 20% of 5 | 40% of 5 | 0% of 1 | 5 | 3 | 1 | 0% of 1 | 0% of 1 | 0% of 1 | 100% of 1 | -1.06 R | -1.1 R | 2 at +0.3 R |
| every setup | 26 | 30% of 23 | 62% of 16 | 43% of 7 | 19 | 17 | 5 | 0% of 5 | 0% of 5 | 0% of 5 | 100% of 5 | -1.05 R | -5.3 R | 12 at +10.9 R |

1-minute follower vs chart-timeframe engine on 3 closed trades: same exit reason in 3; mean difference +0.000 R.
Repaints (a logged setup that changed or vanished on re-reading history): 0.
Delay between candle close and the ledger entry: median 11 s, max 1632 s.

| Candle close (UTC) | Chart | Pair | Setup | Side | Score | Entry | Stop | TP1 | TP2 | Status | TP1 hit | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-04 22:45 | 15m | PAXGUSDT | D market | SHORT | -14 | 3762.88 | 3782.63 | 3723.38 | 3664.13 | open | yes | +1.12 R so far |
| 2026-12-04 23:00 | 15m | ZECUSDT | D market | SHORT | -2 | 914.09 | 988.011 | 767.359 | 683.12 | open |  | +1.66 R so far |
| 2026-12-04 23:00 | 15m | ZECUSDT | A limit | SHORT | 7 | 940.195 | 988.011 | 844.564 | 701.117 | open | yes | +2.55 R so far |
| 2026-12-04 23:00 | 15m | XAUTUSDT | D market | SHORT | -1 | 3747.03 | 3778.72 | 3684.81 | 3630.92 | open |  | -0.30 R so far |
| 2026-12-04 23:00 | 15m | XAUTUSDT | A limit | SHORT | 12 | 3767.79 | 3778.72 | 3745.92 | 3713.12 | not placed |  |  |
| 2026-12-04 23:15 | 15m | PAXGUSDT | A limit | SHORT | 10 | 3768.6 | 3783.12 | 3739.56 | 3696 | not placed |  |  |
| 2026-12-05 06:00 | 15m | XRPUSDT | D market | SHORT | 39 | 0.7344 | 0.753357 | 0.696786 | 0.6461 | closed |  | -1.06 R (SL, 156 min) |
| 2026-12-05 06:45 | 15m | AVAXUSDT | D market | SHORT | 45 | 5.443 | 5.54271 | 5.24358 | 5 | open |  | +0.26 R so far |
| 2026-12-05 06:45 | 15m | DOTUSDT | D market | SHORT | 44 | 0.504 | 0.519175 | 0.470651 | 0.454476 | open |  | +0.06 R so far |
| 2026-12-05 09:00 | 15m | NEARUSDT | D market | SHORT | 24 | 2.836 | 2.91205 | 2.6839 | 2.60784 | open | yes | +1.64 R so far |
| 2026-12-05 09:00 | 15m | ZECUSDT | D market | SHORT | 15 | 828.29 | 861.786 | 761.028 | 727.443 | open |  | +1.09 R so far |
| 2026-12-05 09:00 | 15m | XAUTUSDT | D market | LONG | 14 | 3755.21 | 3745.37 | 3774.89 | 3784.73 | not placed |  |  |
| 2026-12-05 09:15 | 15m | LINKUSDT | D market | SHORT | 27 | 7.557 | 7.66611 | 7.34177 | 7.186 | open | yes | +1.55 R so far |
| 2026-12-05 09:15 | 15m | BCHUSDT | D market | SHORT | 44 | 166.6 | 173.478 | 152.845 | 145.967 | not placed |  |  |
| 2026-12-05 09:30 | 15m | ADAUSDT | D market | SHORT | 35 | 0.1217 | 0.123918 | 0.117565 | 0.115 | open | yes | +1.24 R so far |
| 2026-12-05 09:30 | 15m | LINKUSDT | A limit | SHORT | 51 | 7.577 | 7.66649 | 7.39802 | 7.186 | pending |  |  |
| 2026-12-05 10:15 | 15m | LTCUSDT | D market | LONG | -24 | 34.16 | 33.6798 | 35.1203 | 36.5608 | closed |  | -1.10 R (SL, 15 min) |
| 2026-12-05 10:15 | 15m | TRXUSDT | D market | LONG | -12 | 0.26 | 0.254058 | 0.271884 | 0.2847 | not placed |  |  |
| 2026-12-05 10:15 | 15m | SUIUSDT | D market | LONG | -19 | 0.5665 | 0.558036 | 0.583427 | 0.608818 | closed |  | -1.09 R (SL, 15 min) |
| 2026-12-05 10:15 | 15m | UNIUSDT | D market | LONG | -16 | 3.831 | 3.74239 | 4.01722 | 4.29204 | closed |  | -1.03 R (SL, 16 min) |
| 2026-12-05 10:15 | 15m | DOTUSDT | D market | LONG | -20 | 0.509 | 0.497068 | 0.535864 | 0.574661 | closed |  | -0.98 R (SL, 16 min) |
| 2026-12-05 10:15 | 15m | PAXGUSDT | D market | LONG | 24 | 3761.36 | 3749.24 | 3785.59 | 3797.71 | not placed |  |  |
| 2026-12-05 10:15 | 15m | XAUTUSDT | A limit | LONG | 13 | 3754.16 | 3745.51 | 3771.45 | 3782.72 | not placed |  |  |
| 2026-12-05 10:30 | 15m | BNBUSDT | D market | SHORT | 38 | 435.81 | 446.537 | 414.386 | 398.65 | open |  | -0.00 R so far |
| 2026-12-05 10:30 | 15m | LTCUSDT | A limit | SHORT | 51 | 34.095 | 34.5443 | 33.1964 | 31.8485 | pending |  |  |
| 2026-12-05 10:30 | 15m | SUIUSDT | D market | SHORT | 41 | 0.5565 | 0.572914 | 0.523973 | 0.498 | open |  | -0.01 R so far |

Run `python live_report.py` for the current state; the tracker can be left running or restarted, and rebuilds its state from the ledger.
