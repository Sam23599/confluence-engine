# Confluence Engine

Two crypto trading strategies for TradingView (Pine Script v6), and the Python engine they were tested with. A script shows on the chart when to buy or sell, how large the position should be, and where the stop goes. It never sends an order; you place that yourself.

| | **Main edition 2.3** | **Scalp edition 1.5** |
| --- | --- | --- |
| Paste this file | [`pine/confluence_main.pine`](pine/confluence_main.pine) | [`pine/confluence_scalp.pine`](pine/confluence_scalp.pine) |
| Idea | Follow a trend that is already days old | Buy a crash in a healthy market, sell 4 hours later |
| Chart | 5m, 15m or 1h | 5m; 15m works, with about a third less profit |
| Direction | Long and short | Buys only |
| Signals per coin | About 40 a year | 10 to 20 a year, none in a falling market |
| Wins | About 1 in 3; the winners are large | About 6 in 10 |
| Plan with, per trade | +0.15 R | +0.10 R, about half of that if you place orders by hand |

R is the amount you risk on one trade, so +0.10 R is $10 for every $100 risked, after costs. These two numbers are careful estimates, far below the [backtest tables](VERSIONS.md). They could turn out to be zero.

![An ETH trade of the main edition: the hour closes above the 20-day high, the stop trails the price upwards, and the trade ends at the stop five days later](docs/images/example-main.png)

## Start

1. In TradingView open **BINANCE:BTCUSDT** on a 5-minute chart.
2. Open the **Pine Editor**, delete what is there, paste the whole file, press **Save**, then **Add to chart**.
3. In the script's settings, check **Risk per trade** against the table below. The default fits 8 to 10 coins.

The [guide](docs/GUIDE.md) goes on from there: a five-minute check that everything works, how to create the alert, and what to do when a signal comes. Alerts from a script need a paid TradingView plan. Without one, [`python/alerts.py`](docs/GUIDE.md#alerts-without-a-paid-plan) sends the same alerts to your Mac or to Telegram.

## How much to risk

Share of the account per trade. Coins fall together, so the more of them you follow, the less you risk on each.

| Coins you follow | Main | Scalp |
| --- | --- | --- |
| 1 | 0.5% | 1.0% |
| 3 | 0.3% | 0.6% |
| 5 | 0.2% | 0.4% |
| 8 to 10 | 0.1% | 0.2% |
| 8 to 10, but never more than 3 main trades open at once | 0.2% | (no limit) |

- **Too much to handle?** Hold at most three main trades at a time: take the first three, leave out later signals until one closes. In the tests this earned about the same per year with a third fewer trades. Don't do it with the scalp, where the later buys in a crash earn the most.
- **Both scripts on one account:** take a fifth less on each.
- **What to expect at these sizes:** the main edition about 2 to 4% a year, with a loss in 1 year out of 3. The scalp about 2% a year if its stops are filled at their price; if they are filled a quarter of the way down to the candle's low, 0.5 to 1%, and almost every second year is a loss.
- **Falls:** the account stayed less than 20% below its peak in 19 of 20 simulated three-year periods.
- **Stop and review** when the account is 15% below its peak.
- **Why not more?** At 2% per trade on ten coins, the main edition's typical worst fall within one year was 73% of the account.

All of this comes from simulations that reshuffle the real weeks of 2020 to 2025, with the careful estimates above instead of the backtest results. Two warnings:

- In a flash crash a stop can be filled far below its price. One trade can then lose several times the planned amount.
- On a small account the exchange's smallest order may be larger than the position the alert asks for. Follow fewer coins then; don't round up.

## Does it work?

Average result per unit of risk, after 0.14% costs per round trip:

| | 2018 to 2019, 8 coins | 2020 to 2024, 10 coins | 2025, the same 10 | 2020 to 2025, 7 other coins |
| --- | --- | --- | --- | --- |
| Version 1, 15m chart | +0.01 R | −0.14 R | −0.19 R | −0.15 R |
| **Main 2.3** | +0.48 R | +0.57 R | +0.33 R | +0.27 R |
| Random entries with the trend, same exits as Main | +0.39 R | +0.34 R | +0.03 R | +0.04 R |
| **Scalp 1.5** | +0.13 R | +0.50 R | +0.36 R | +0.44 R |
| Random buys in an uptrend, same exits as Scalp | −0.04 R | −0.07 R | −0.11 R | −0.07 R |

Read it with care:

- The rules were chosen with these results in view, so they flatter. That is why the numbers to plan with are so much lower.
- The main edition is mostly trend following. A few trades a year make the whole profit.
- The scalp depends on speed. Two minutes of delay already cost up to a third of the profit.

The whole story is in **[VERSIONS.md](VERSIONS.md)**: every version, what was wrong with the one before it, what changed, and the ideas that failed.

## What's in the repo

| Path | What it is |
| --- | --- |
| [`pine/`](pine/) | The scripts to paste: `confluence_main.pine`, `confluence_scalp.pine`, and version 1 (`confluence_engine.pine`) |
| [`VERSIONS.md`](VERSIONS.md) | Version log, test rules, reviews, rejected ideas, known limits |
| [`docs/GUIDE.md`](docs/GUIDE.md) | Setup, alerts, reading the chart, acting on a signal |
| [`docs/RULES.md`](docs/RULES.md) | The exact rules of both editions |
| [`docs/FORWARD_TEST.md`](docs/FORWARD_TEST.md) | Live paper runs |
| [`python/engine_v2.py`](python/engine_v2.py) | The engine. Every version from 2.0 and s1.0 on is in it and can be run |
| [`python/alerts.py`](python/alerts.py) | The scripts' alerts without a paid TradingView plan, on a Mac or through Telegram |
| [`python/paper_v2.py`](python/paper_v2.py) | Live paper tracker: follows 40 coins and writes each signal to `live/ledger_v2.jsonl` before its outcome exists |
| [`research/`](research/) | The test bench: data download, experiments, a log of every variant tried, and a runner that compares Pine with Python |
| `python/engine.py`, `backtest.py`, `live_tracker.py` and the rest | Version 1, unchanged. Its guide is [`docs/GUIDE_V1.md`](docs/GUIDE_V1.md) |

## Run the Python side

Needs Python 3.10 or newer.

```bash
pip install -r requirements.txt
cd python
python alerts.py              # tell me when to trade
python paper_v2.py            # paper-trade every version on 40 coins, stop with Ctrl+C
python paper_v2.py report     # summary of that paper run
```

The research tools also need `numba scipy scikit-learn matplotlib pyarrow`, about 3.5 GB of disk space, and Node.js for the Pine runner. How to run them is in [`research/README.md`](research/README.md).

## Limits

- Not run on tradingview.com yet, because that needs a login. Both scripts pass TradingView's own compiler and match the Python engine trade by trade in a local Pine runtime.
- **Taxes are not included.** Where every winning trade is taxed and losing trades cannot be subtracted, the careful estimates turn into a loss: at 30% about −0.08 R per trade for the main edition and −0.03 R for the scalp. India taxes spot crypto [this way](https://www.incometaxindia.gov.in/w/section-115bbh). Ask a tax adviser before you use real money.
- Only crypto was tested, and only coins that still exist.
- This is a research project, not financial advice. Simulated results do not predict future ones, and trading with leverage can lose more than you planned.
