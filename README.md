# Confluence Engine

A trading strategy that combines popular smart-money setups and momentum indicators into one weighted score, then turns that score into a clear call — **long, short or no trade — with entry, stop loss and two take-profit levels**. It comes as a TradingView strategy (Pine Script v6) and a Python reference implementation with a full backtest.

![Confluence Engine on a 15-minute BTCUSDT chart: a short signal with entry, stop loss, TP1 and TP2 lines, the fair value gap box, sweep and structure-break markers, and the pointer dashboard](docs/images/chart-mockup.png)

*A mock-up drawn from the backtest engine's own values for a real BTC signal (29 June 2026) — not a TradingView screenshot.*

> **Result up front.** Tested on 15-minute BTC, ETH and SOL from 2022 to November 2026, the strategy is roughly break-even to slightly losing after a 0.14% round-trip trading cost. Higher scores did go with better trades, on unseen data too, but the effect is small — about the size of trading costs — and only suggestive statistically. It does not predict the market closely. Read [How accurate it was](#backtest-results) before relying on anything here.

## Documentation

**[docs/GUIDE.md](docs/GUIDE.md)** is the full guide: every strategy and indicator, what each one means and how much it counts, how the Pine script decides and manages a trade, what it shows on a TradingView chart, and the backtest in detail.

**[docs/FORWARD_TEST.md](docs/FORWARD_TEST.md)** has a backtest of the last 90 and 180 days with direction and TP/SL hit rates, and a live paper run.

## What's in the repo

| Path | What it is |
| --- | --- |
| [`pine/confluence_engine.pine`](pine/confluence_engine.pine) | TradingView strategy, Pine Script v6: dashboard, signals, entry/SL/TP lines, alerts. |
| [`python/engine.py`](python/engine.py) | The same logic in Python. This is the version that was backtested. |
| [`python/backtest.py`](python/backtest.py) | Runs the backtest and prints every table below. |
| [`python/fetch_data.py`](python/fetch_data.py) | Downloads candles from Binance's public API (no key needed). |
| [`python/export_trades.py`](python/export_trades.py) | Writes a recent trade list for comparing with TradingView's Strategy Tester. |
| [`python/backtest_results.json`](python/backtest_results.json) | Raw numbers from the last backtest run. |
| [`python/trades_BTCUSDT_recent.csv`](python/trades_BTCUSDT_recent.csv) | BTC trades from the last 150 days at score ≥ 35. |
| [`python/live_tracker.py`](python/live_tracker.py) | Live paper tracker: logs every setup on 19 Binance pairs to `live/ledger.jsonl` and follows it to its exit. |
| [`python/live_report.py`](python/live_report.py) | Summarises the live ledger. |
| [`python/recent_backtest.py`](python/recent_backtest.py) | Backtest of the last 90 and 180 days with direction and TP/SL hit rates. |
| [`docs/`](docs/) | The guide and its images. |
| `data/` | Empty; candle CSVs are downloaded here by `fetch_data.py` and are git-ignored. |

## Quick start

**TradingView.** Open a 15-minute chart, open the Pine Editor, paste `pine/confluence_engine.pine`, and click **Add to chart**. The Strategy Tester tab then shows TradingView's own backtest. Commission is set to 0.07% per order; change it under Properties if your costs differ, and keep the **Round-trip cost %** input in step with it.

**Python** (tested with Python 3.13, pandas 3.1, numpy 2.5; needs Python 3.10+):

```bash
pip install -r requirements.txt
cd python
python fetch_data.py BTCUSDT 15m 2022-01-01     # once per symbol; takes a few minutes
python fetch_data.py ETHUSDT 15m 2022-01-01
python fetch_data.py SOLUSDT 15m 2022-01-01
python backtest.py BTCUSDT ETHUSDT SOLUSDT
```

## How it decides

```mermaid
flowchart LR
    A[Candle closes] --> B{Setup complete?}
    B -- no --> N[No trade]
    B -- yes --> C[Score it: 18 pointers, -100 to +100]
    C --> D{Score and filters pass?}
    D -- no --> N
    D -- yes --> E[Place the order, draw the plan, fire an alert]
```

1. **A setup must trigger.** Four setups can open a trade:

   | Setup | Rule | Entry | Stop |
   | --- | --- | --- | --- |
   | **A** | Liquidity sweep, then a close beyond the last swing (break of structure), leaving a fair value gap | Limit at the middle of the gap, live for 24 candles | Beyond the sweep extreme |
   | **D** | Liquidity sweep, then a close back through the opposing fair value gap (inverse FVG) | Market, next candle | Beyond the sweep extreme |
   | **B** | MACD crosses its signal line on the far side of zero during a pullback to EMA 188, with RVGI agreeing and a strong 4H trend | Market, next candle | Beyond EMA 188 and the pullback extreme |
   | **C** | Close outside the 09:30 New York opening range, then a retest that holds | Market, next candle | Beyond the retest candle |

2. **It is scored by 18 weighted pointers**, each from −1 to +1: 4H, 1H and daily trend; sweep quality; FVG and order block; Fibonacci zone; premium/discount; MACD; RVGI; EMA 7/21; PVT; RSI momentum; volume; DPO; Bollinger %B; power of 3; opening-range side; New York morning window. The weights total 100, so the score runs from −100 to +100.
3. **It is traded only if** the score is at least 55 (35 for more trades), volatility is not dead, the stop is 0.4–3 ATR away, and costs are no more than 35% of the amount risked. One order or position at a time.
4. **The plan it prints:** fixed stop; TP1 at 2× the risk closing half; TP2 at the nearest opposing liquidity level at least 3× the risk away (capped at 5×); a 24-hour time stop; size so a stop-out loses 1% of equity, capped at 5× leverage.

The full pointer table and explanations are in the [guide](docs/GUIDE.md).

## Backtest results

**Setup.** Binance spot candles, 15-minute, BTCUSDT / ETHUSDT / SOLUSDT, 1 Jan 2022 to 17 Nov 2026. Signals are read at the candle close and filled from the next candle. If a stop and a target fall inside the same candle, the stop is assumed to hit first. Costs are 0.14% of position value per round trip (0.07% each way): roughly a futures taker fee plus slippage. On spot, fees are nearer 0.10% each way — see the 0.20% row in the cost table.

**Honest-test rules.** All design choices (weights, exits, threshold) were made on data before 2025 and then frozen. 2025–2026 was run twice with that same configuration: once, and again after a change to how orders are placed (risk and cost checks moved to order time, so Python and Pine behave alike). The default result moved from −0.11 R to −0.07 R per trade; nothing was tuned between the runs.

R = the amount risked on one trade.

| Configuration | Period | Trades | Win rate | Avg before costs | Avg after costs | Profit factor |
| --- | --- | --- | --- | --- | --- | --- |
| Score ≥ 55 (default) | 2022–2024 | 151 | 39.7% | +0.21 R | +0.05 R | 1.08 |
| Score ≥ 55 (default) | **2025–2026** | 78 | 41.0% | +0.11 R | **−0.07 R** | 0.89 |
| Score ≥ 35 | 2022–2024 | 1,255 | 38.2% | +0.13 R | −0.03 R | 0.95 |
| Score ≥ 35 | **2025–2026** | 796 | 35.8% | +0.08 R | **−0.09 R** | 0.88 |
| Random entries, same exits | 2025–2026 | 9,804 | 34.3% | 0.00 R | −0.18 R | 0.76 |

Account effect in 2025–2026 at 1% risk per trade: score ≥ 55 returned −3.8% (BTC), −6.3% (ETH), +3.8% (SOL) with drawdowns of 6–9%. Score ≥ 35 returned −22% to −28% with drawdowns of 28–36%. None of these results is statistically distinguishable from zero, except the random baseline, which loses its costs.

**Does a higher score mean a better trade?** Modestly, and the pattern repeated on unseen data. Average result before costs, every setup counted:

| Score | 2022–2024 | 2025–2026 | Win rate 2025–2026 |
| --- | --- | --- | --- |
| below 10 | −0.04 R | −0.03 R | 33.8% |
| 10–25 | +0.02 R | +0.04 R | 36.0% |
| 25–40 | +0.10 R | +0.05 R | 35.6% |
| 40–55 | +0.09 R | +0.09 R | 36.2% |
| above 55 | +0.22 R | +0.16 R | 42.2% |

![Average result per setup before costs by confluence score, against the average cost of 0.17 R](docs/images/score-vs-result.png)

**It turns on costs.** Average result per trade in 2025–2026 at different round-trip costs:

| Cost | Score ≥ 55 | Score ≥ 35 |
| --- | --- | --- |
| 0% | +0.15 R | +0.09 R |
| 0.07% | +0.05 R | −0.01 R |
| 0.14% | −0.07 R | −0.09 R |
| 0.20% | +0.04 R | −0.08 R |

(The 0.20% row has fewer trades because the cost filter rejects more of them.) On the 15-minute chart a typical stop is under 1% of price, so a 0.14% cost is about 0.15 R per trade; the edge the score finds is about 0.1 R.

**Each setup on its own**, no score filter, 2025–2026: A 1,356 trades, 35.6% win, +0.03 R before costs; B 655, 33.9%, +0.03 R; C 624, 36.5%, +0.07 R; D 5,154, 34.5%, +0.02 R. After costs all are around −0.15 R. Break-even win rate for these exits is about 34%, so taken mechanically each setup wins about as often as a random entry.

### Tested but not adopted

Three more rules were added to the Python engine and tested on 2022–2024 only. The adoption rule, set before testing, was to keep a change only if it improved the result per trade at both score thresholds (55 and 35). None did.

| Rule | Every setup, before costs | After costs | Compared with |
| --- | --- | --- | --- |
| **E:** limit at the 0.618 retracement of the impulse leg while the 0.618–0.786 band overlaps the FVG; stop just past 0.786 | −0.02 R (866 trades) | −0.25 R | Setup A: +0.09 R / −0.09 R |
| **F:** buy the first retest of an inverse FVG | −0.03 R (2,057 trades) | −0.26 R | Setup D: +0.01 R / −0.15 R |
| Swing highs count only after a close below the low of the highest-closing bullish candle in the leg | Setup A fell from +0.09 R to +0.01 R | | |

They remain in `engine.py` as switches, off by default: `useE`, `useF`, `structure="close"`. They are not in the Pine script, and were not run on 2025–2026.

## What this does and does not show

- **Tested:** the Python engine, on three crypto pairs, on one timeframe.
- **Checked but not run:** the Pine script compiles with no errors or warnings under TradingView's v6 compiler. It has not been run on a chart (adding a script to a chart needs a TradingView login), and its trades have not been compared one by one with the Python version. `python/trades_BTCUSDT_recent.csv` lists recent Python trades at score ≥ 35 so you can compare against the Strategy Tester (set **Minimum confluence score** to 35 first).
- **Checked:** the Python signals do not use future data. Signals found on data cut off at three different points were identical to those found on the full history.
- **Expect differences in TradingView's Strategy Tester:** it has far less 15-minute history, and it guesses the order of prices inside a candle differently from the stop-first rule used here.
- **Not tested:** forex, indices, stocks, or other timeframes. The opening-range setup was designed for markets with a real opening bell; on 24-hour crypto it is an adaptation.
- **Not captured:** discretion. Tutorials show hand-picked examples; a mechanical rule takes every occurrence, including the ones a trader would have skipped.

## Disclaimer

This is a research project, not financial advice. Past and simulated results do not predict future results, and trading leveraged products can lose more than you intend to risk. Use it at your own risk.
