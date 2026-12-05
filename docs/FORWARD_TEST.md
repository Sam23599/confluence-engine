# Recent backtest and live forward test

Two checks of the published configuration, with nothing re-tuned: a backtest over the most recent months, and a live paper run in which every signal was written down before its outcome existed.

## What the recent months show

- **On BTC, ETH and SOL the default (score ≥ 55) did well, but on 19 trades.** Over the last 180 days it won 63% and averaged +0.66 R after costs. That is too few trades to rely on.
- **The same rule on 16 other pairs, with 107 trades, was about break-even:** 37% won, −0.03 R after costs. The larger sample is the better guide.
- **Score ≥ 35 and "every setup" were no better than random entries** over 180 days on the tested pairs (−0.19 R against −0.21 R for random).
- **Direction was right about half the time.** One hour and four hours after entry, price was on the right side of the entry in 46–52% of cases for the large samples.
- **TP and SL marks:** over the large samples, TP1 (2× the risk) was reached in about 30–37% of trades and the stop came first in about 62–66%. These exits need TP1 about 34% of the time to break even before costs.
- **The days after 17 November 2026**, which no earlier test had seen, were good at every level (score ≥ 35: 25 trades, +0.50 R). Random entries also did better than usual in that stretch, so part of it is the market, not the signal.

R = the amount risked on one trade. "Right after 1h" means the close one hour after entry was beyond the entry price in the trade's direction. Positions still open when the data ends are left out. Random entries use a random candle and direction with a stop 1–3 ATR away, through the same exits and costs.

Data to 2026-12-05 07:15 UTC. Cost 0.14% per round trip.

**last 180 days - BTC, ETH, SOL (tested pairs)**

| Signals | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 19 | 63.2% | 68.4% | 36.8% | 52.6% | 31.6% | 36.8% | 21.1% | +0.83 R | +0.66 R | +12.5 R |
| score >= 35 | 198 | 33.3% | 48.5% | 47.5% | 29.3% | 19.7% | 66.2% | 10.1% | +0.00 R | -0.19 R | -38.0 R |
| every setup | 1875 | 34.5% | 48.4% | 48.6% | 31.0% | 18.2% | 63.9% | 11.6% | +0.01 R | -0.19 R | -349.0 R |
| random entries | 3453 | 33.9% | 50.6% | 49.2% | 30.0% | 19.7% | 64.0% | 10.4% | -0.02 R | -0.22 R | -748.2 R |

**last 180 days - 16 other pairs (not in the original test)**

| Signals | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 107 | 37.4% | 50.5% | 41.1% | 37.4% | 26.2% | 62.6% | 0.9% | +0.12 R | -0.03 R | -3.2 R |
| score >= 35 | 1033 | 36.7% | 50.8% | 48.4% | 34.7% | 23.2% | 62.3% | 7.6% | +0.10 R | -0.06 R | -63.1 R |
| every setup | 10474 | 34.8% | 48.9% | 48.7% | 31.6% | 18.6% | 64.1% | 10.3% | +0.02 R | -0.14 R | -1496.5 R |
| random entries | 18782 | 34.0% | 49.1% | 49.6% | 30.7% | 20.3% | 64.5% | 9.6% | -0.01 R | -0.17 R | -3103.7 R |

**last 90 days - BTC, ETH, SOL (tested pairs)**

| Signals | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 11 | 63.6% | 54.5% | 36.4% | 54.5% | 36.4% | 36.4% | 18.2% | +0.93 R | +0.76 R | +8.4 R |
| score >= 35 | 101 | 38.6% | 52.5% | 52.5% | 33.7% | 25.7% | 61.4% | 10.9% | +0.22 R | +0.03 R | +2.9 R |
| every setup | 971 | 34.3% | 46.2% | 48.1% | 30.8% | 19.5% | 64.2% | 10.4% | +0.02 R | -0.18 R | -172.3 R |
| random entries | 3563 | 33.6% | 49.3% | 49.0% | 29.8% | 20.0% | 64.2% | 10.6% | -0.02 R | -0.21 R | -748.6 R |

**last 90 days - 16 other pairs (not in the original test)**

| Signals | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 58 | 50.0% | 60.3% | 53.4% | 50.0% | 37.9% | 50.0% | 1.7% | +0.58 R | +0.44 R | +25.4 R |
| score >= 35 | 529 | 40.5% | 51.4% | 50.7% | 39.1% | 28.4% | 58.8% | 6.6% | +0.26 R | +0.12 R | +63.2 R |
| every setup | 5336 | 34.7% | 50.1% | 48.3% | 31.7% | 19.7% | 64.2% | 9.4% | +0.04 R | -0.11 R | -592.5 R |
| random entries | 19387 | 34.3% | 49.2% | 50.1% | 30.9% | 20.6% | 64.1% | 9.6% | +0.00 R | -0.14 R | -2773.8 R |

**after 17 Nov 2026 (unseen) - BTC, ETH, SOL (tested pairs)**

| Signals | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 7 | 71.4% | 71.4% | 57.1% | 57.1% | 42.9% | 28.6% | 14.3% | +1.25 R | +1.11 R | +7.8 R |
| score >= 35 | 25 | 48.0% | 72.0% | 60.0% | 48.0% | 40.0% | 52.0% | 4.0% | +0.66 R | +0.50 R | +12.5 R |
| every setup | 217 | 40.1% | 55.3% | 51.2% | 38.7% | 28.1% | 59.4% | 6.5% | +0.30 R | +0.14 R | +29.9 R |
| random entries | 4320 | 35.8% | 50.6% | 50.7% | 33.5% | 23.7% | 63.7% | 6.6% | +0.07 R | -0.09 R | -384.5 R |

**after 17 Nov 2026 (unseen) - 16 other pairs (not in the original test)**

| Signals | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 15 | 60.0% | 80.0% | 60.0% | 60.0% | 46.7% | 40.0% | 0.0% | +0.84 R | +0.71 R | +10.6 R |
| score >= 35 | 122 | 43.4% | 53.3% | 57.4% | 43.4% | 36.9% | 55.7% | 2.5% | +0.45 R | +0.29 R | +35.7 R |
| every setup | 1090 | 32.8% | 48.8% | 47.2% | 31.8% | 23.5% | 66.8% | 4.8% | +0.06 R | -0.09 R | -99.4 R |
| random entries | 20933 | 35.0% | 48.9% | 49.2% | 32.8% | 22.2% | 64.1% | 7.7% | +0.04 R | -0.11 R | -2293.8 R |

**Each setup on its own, last 180 days - BTC, ETH, SOL (tested pairs)**

| Signals | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Setup A | 330 | 33.3% | 57.6% | 48.2% | 30.0% | 16.1% | 65.2% | 11.8% | -0.04 R | -0.25 R | -82.9 R |
| Setup B | 163 | 33.7% | 52.1% | 47.2% | 31.3% | 21.5% | 64.4% | 8.6% | +0.03 R | -0.15 R | -25.0 R |
| Setup C | 133 | 30.8% | 45.1% | 46.6% | 30.1% | 22.6% | 67.7% | 6.0% | +0.04 R | -0.18 R | -24.6 R |
| Setup D | 1249 | 35.2% | 45.8% | 49.2% | 31.3% | 17.9% | 63.1% | 12.6% | +0.02 R | -0.17 R | -216.5 R |

**Each setup on its own, last 180 days - 16 other pairs (not in the original test)**

| Signals | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Setup A | 1800 | 36.4% | 51.9% | 50.2% | 33.7% | 20.1% | 62.7% | 9.1% | +0.07 R | -0.10 R | -181.1 R |
| Setup B | 901 | 35.5% | 47.6% | 51.9% | 31.2% | 18.1% | 63.5% | 11.0% | -0.00 R | -0.15 R | -134.3 R |
| Setup C | 802 | 35.0% | 48.0% | 44.9% | 34.8% | 23.7% | 64.8% | 2.9% | +0.10 R | -0.11 R | -86.1 R |
| Setup D | 6971 | 34.2% | 48.3% | 48.4% | 30.8% | 17.6% | 64.5% | 11.5% | -0.00 R | -0.16 R | -1095.0 R |

**Per pair, score >= 35, last 180 days**

| Signals | Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 | Time stop | Avg before costs | Avg after costs | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BTCUSDT | 54 | 35.2% | 53.7% | 44.4% | 31.5% | 20.4% | 63.0% | 13.0% | +0.07 R | -0.14 R | -7.8 R |
| ETHUSDT | 63 | 30.2% | 54.0% | 50.8% | 30.2% | 22.2% | 69.8% | 6.3% | +0.01 R | -0.20 R | -12.4 R |
| SOLUSDT | 81 | 34.6% | 40.7% | 46.9% | 27.2% | 17.3% | 65.4% | 11.1% | -0.04 R | -0.22 R | -17.8 R |
| XRPUSDT | 68 | 36.8% | 47.1% | 47.1% | 36.8% | 22.1% | 60.3% | 8.8% | +0.09 R | -0.08 R | -5.5 R |
| BNBUSDT | 53 | 41.5% | 64.2% | 49.1% | 39.6% | 28.3% | 58.5% | 9.4% | +0.25 R | +0.02 R | +1.1 R |
| DOGEUSDT | 76 | 36.8% | 42.1% | 47.4% | 35.5% | 25.0% | 61.8% | 6.6% | +0.15 R | -0.04 R | -3.0 R |
| ADAUSDT | 80 | 32.5% | 48.8% | 50.0% | 31.2% | 21.2% | 66.2% | 6.2% | -0.02 R | -0.16 R | -13.0 R |
| LINKUSDT | 85 | 36.5% | 51.8% | 54.1% | 34.1% | 24.7% | 63.5% | 4.7% | +0.09 R | -0.08 R | -7.0 R |
| LTCUSDT | 77 | 42.9% | 54.5% | 44.2% | 40.3% | 28.6% | 57.1% | 6.5% | +0.26 R | +0.08 R | +6.2 R |
| AVAXUSDT | 83 | 33.7% | 54.2% | 45.8% | 32.5% | 22.9% | 66.3% | 4.8% | +0.05 R | -0.11 R | -8.9 R |
| TRXUSDT | 6 | 50.0% | 50.0% | 66.7% | 50.0% | 50.0% | 33.3% | 16.7% | +0.86 R | +0.57 R | +3.4 R |
| NEARUSDT | 84 | 27.4% | 47.6% | 39.3% | 25.0% | 15.5% | 71.4% | 6.0% | -0.24 R | -0.33 R | -27.7 R |
| SUIUSDT | 92 | 38.0% | 54.3% | 48.9% | 34.8% | 21.7% | 60.9% | 8.7% | +0.09 R | -0.07 R | -6.2 R |
| UNIUSDT | 62 | 30.6% | 48.4% | 46.8% | 30.6% | 17.7% | 67.7% | 8.1% | -0.11 R | -0.22 R | -13.9 R |
| ZECUSDT | 84 | 38.1% | 44.0% | 51.2% | 32.1% | 25.0% | 61.9% | 8.3% | +0.17 R | +0.06 R | +4.7 R |
| BCHUSDT | 69 | 43.5% | 50.7% | 50.7% | 42.0% | 29.0% | 56.5% | 7.2% | +0.34 R | +0.18 R | +12.6 R |
| DOTUSDT | 64 | 34.4% | 45.3% | 48.4% | 31.2% | 12.5% | 65.6% | 10.9% | -0.10 R | -0.23 R | -14.8 R |
| PAXGUSDT | 26 | 50.0% | 65.4% | 50.0% | 50.0% | 34.6% | 50.0% | 11.5% | +0.58 R | +0.31 R | +8.0 R |
| XAUTUSDT | 24 | 37.5% | 66.7% | 62.5% | 37.5% | 29.2% | 54.2% | 16.7% | +0.30 R | +0.03 R | +0.8 R |

Reproduce with `python live_tracker.py --once` (updates the candle files) and `python recent_backtest.py`.

## Live forward test

`python/live_tracker.py` watched 19 Binance pairs from 4 December 2026, 22:21 UTC. At each 15-minute close it logged every new setup, whatever its score, to [`live/ledger.jsonl`](../live/ledger.jsonl), then followed each order on 1-minute candles with the backtest's exit rules. No orders were sent.

Read these numbers as a check that the tracker and the engine agree, not as a measure of accuracy:

- **The sample is tiny.** Nine setups in about nine hours, none on BTC, ETH or SOL and none at score ≥ 55. No position had closed when this was written; each can run for 24 hours.
- **Signals were logged late.** The laptop running the tracker slept for most of the run and woke every 15–50 minutes, so the tracker caught up from exchange history. The median delay between a candle closing and its ledger entry was about 7 minutes and the longest 27 minutes. Outcomes come from exchange 1-minute candles, so they are unaffected, but a late entry is not a prediction made at the close.
- **The ledger matches the engine.** Re-running detection on the stored candles afterwards gave the same nine setups, and none changed on re-reading (no repaints).
- **Stock and commodity markets were closed** for the weekend. The two gold tokens (PAXG, XAUT) are the only non-crypto exposure.

Tracker started 2026-12-04T22:21:16Z UTC (1 start(s)); 9 setups logged; report at 2026-12-05 07:36 UTC.

**BTC, ETH, SOL (tested pairs)**

| Signals | Logged | Right after 15m | Right after 1h | Right after 4h | Orders placed | Filled | Closed | Won | Reached TP1 | Reached TP2 | Stopped before TP1 | Avg after costs | Total closed | Still open (marked) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 0 | - | - | - | 0 | 0 | 0 | - | - | - | - | +0.00 R | +0.0 R | 0 at +0.0 R |
| score >= 35 | 0 | - | - | - | 0 | 0 | 0 | - | - | - | - | +0.00 R | +0.0 R | 0 at +0.0 R |
| every setup | 0 | - | - | - | 0 | 0 | 0 | - | - | - | - | +0.00 R | +0.0 R | 0 at +0.0 R |

**16 other pairs**

| Signals | Logged | Right after 15m | Right after 1h | Right after 4h | Orders placed | Filled | Closed | Won | Reached TP1 | Reached TP2 | Stopped before TP1 | Avg after costs | Total closed | Still open (marked) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 0 | - | - | - | 0 | 0 | 0 | - | - | - | - | +0.00 R | +0.0 R | 0 at +0.0 R |
| score >= 35 | 3 | 0% of 3 | 0% of 1 | - | 3 | 3 | 0 | - | - | - | - | +0.00 R | +0.0 R | 3 at -2.1 R |
| every setup | 9 | 33% of 9 | 43% of 7 | 50% of 6 | 7 | 7 | 0 | - | - | - | - | +0.00 R | +0.0 R | 7 at +1.7 R |

**All pairs**

| Signals | Logged | Right after 15m | Right after 1h | Right after 4h | Orders placed | Filled | Closed | Won | Reached TP1 | Reached TP2 | Stopped before TP1 | Avg after costs | Total closed | Still open (marked) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| score >= 55 | 0 | - | - | - | 0 | 0 | 0 | - | - | - | - | +0.00 R | +0.0 R | 0 at +0.0 R |
| score >= 35 | 3 | 0% of 3 | 0% of 1 | - | 3 | 3 | 0 | - | - | - | - | +0.00 R | +0.0 R | 3 at -2.1 R |
| every setup | 9 | 33% of 9 | 43% of 7 | 50% of 6 | 7 | 7 | 0 | - | - | - | - | +0.00 R | +0.0 R | 7 at +1.7 R |

Repaints (a logged setup that changed or vanished on re-reading history): 0.
Delay between candle close and the ledger entry: median 450 s, max 1632 s.

| Candle close (UTC) | Pair | Setup | Side | Score | Entry | Stop | TP1 | TP2 | Status | TP1 hit | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-04 22:45 | PAXGUSDT | D market | SHORT | -14 | 3762.88 | 3782.63 | 3723.38 | 3664.13 | open | yes | +1.16 R so far |
| 2026-12-04 23:00 | ZECUSDT | D market | SHORT | -2 | 914.09 | 988.011 | 767.359 | 683.12 | open |  | +0.84 R so far |
| 2026-12-04 23:00 | ZECUSDT | A limit | SHORT | 7 | 940.195 | 988.011 | 844.564 | 701.117 | open | yes | +1.92 R so far |
| 2026-12-04 23:00 | XAUTUSDT | D market | SHORT | -1 | 3747.03 | 3778.72 | 3684.81 | 3630.92 | open |  | -0.15 R so far |
| 2026-12-04 23:00 | XAUTUSDT | A limit | SHORT | 12 | 3767.79 | 3778.72 | 3745.92 | 3713.12 | not placed |  |  |
| 2026-12-04 23:15 | PAXGUSDT | A limit | SHORT | 10 | 3768.6 | 3783.12 | 3739.56 | 3696 | not placed |  |  |
| 2026-12-05 06:00 | XRPUSDT | D market | SHORT | 39 | 0.7344 | 0.753357 | 0.696786 | 0.6461 | open |  | -0.79 R so far |
| 2026-12-05 06:45 | AVAXUSDT | D market | SHORT | 45 | 5.443 | 5.54271 | 5.24358 | 5 | open |  | -0.59 R so far |
| 2026-12-05 06:45 | DOTUSDT | D market | SHORT | 44 | 0.504 | 0.519175 | 0.470651 | 0.454476 | open |  | -0.68 R so far |

Run `python live_report.py` for the current state; the tracker can be left running or restarted, and rebuilds its state from the ledger.
