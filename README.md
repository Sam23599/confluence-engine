# Confluence Engine

Two crypto trading strategies for TradingView (Pine Script v6), and the Python engine they were tested with. A script shows on the chart when to buy or sell, how large the position should be, and where the stop goes. It never sends an order; you place that yourself.

| | **Main edition 2.3** | **Scalp edition 1.5** |
| --- | --- | --- |
| Paste this file | [`pine/confluence_main.pine`](pine/confluence_main.pine) | [`pine/confluence_scalp.pine`](pine/confluence_scalp.pine) |
| Idea | Follow a trend that is already days old | Buy a crash in a healthy market, sell 4 hours later |
| Chart | 1h (5m and 15m work too, but not on a free TradingView plan) | 5m; 15m works, with about a third less profit |
| Direction | Long and short (shorts need a futures account) | Buys only |
| Signals per coin | About 40 a year | 10 to 20 a year, none in a falling market |
| Wins | About 1 in 3; the winners are large | About 6 in 10 (5 in 10 in 2025) |
| Your time | [3 to 5 short looks a day](docs/GUIDE.md#main-in-a-few-looks-a-day) are enough | An order within minutes, at any hour: by hand hardly possible |
| Plan with, per trade | +0.15 R | +0.05 R by hand, +0.10 R if the order goes in at once |

R is the amount you risk on one trade, so +0.10 R is $10 for every $100 risked, after costs. These are careful estimates, far below the backtest tables. The true result could be zero, or a small loss for the main edition.

> **Before you use real money:** nobody has run these scripts on tradingview.com yet, so do the [five-minute check](docs/GUIDE.md#five-minute-check) first. The final test, on prices of 2026 that the rules have never seen, is not done yet. And where winning trades are taxed but losing trades cannot be subtracted, as in India for spot crypto, expect a loss.

![An ETH trade of the main edition: the hour closes above the 20-day high, the stop trails the price upwards, and the trade ends at the stop five days later](docs/images/example-main.png)

## Start

The **[guide](docs/GUIDE.md)** takes you from pasting a script to the first trade: setup, a check that everything works, the alert, and what to do with each message. Alerts from a script need a paid TradingView plan. Without one, [`python/alerts.py`](docs/GUIDE.md#alerts-without-a-paid-plan) sends the same alerts to your Mac or to Telegram.

Used version 1 before? Remove it from your charts and delete its alerts. It lost money.

## How much to risk

Share of the account per trade. Coins fall together, so the more of them you follow, the less you risk on each.

| Coins you follow | Main | Scalp |
| --- | --- | --- |
| 1 | 0.5% | 1.0% |
| 3 | 0.3% | 0.6% |
| 5 | 0.2% | 0.4% |
| 8 to 10 | 0.1% (default) | 0.2% (default) |
| 8 to 10, but never more than 3 main trades open at once | 0.2% | 0.2%, take every signal |

- **Both scripts on one account:** a fifth less on each, so 0.08% and 0.16% for 8 to 10 coins.
- **Too much to handle?** Hold at most three main trades at a time: take the first three, leave out later signals until one closes. With the doubled risk in the table this earned a little more per year in the simulations, with a third fewer trades and somewhat deeper falls.
- **Stop and review** when the account is 15% below its peak.

What to expect at these sizes:

| | Typical year, before tax | Years that lose |
| --- | --- | --- |
| Main edition | +2 to +4% | About 1 in 3 |
| Scalp, orders at once, stops filled at their price | +2% | About 1 in 4 |
| Scalp, by hand or with badly filled stops | 0 to +1% | Almost 1 in 2 |

In the simulations the account stayed less than 20% below its peak in 19 of 20 three-year periods. **Why not risk more?** At 2% per trade on ten coins, the main edition's typical worst fall within one year was 73% of the account.

These numbers come from [`research/risk_simulation.py`](research/risk_simulation.py), which reshuffles the real weeks of 2020 to 2025 with the careful estimates above instead of the backtest results. It assumes badly filled scalp stops when it sets the sizes.

- **A stop is not a guaranteed price.** In a flash crash it can be filled far below. On 10 October 2025 a single scalp could have lost up to 14 times the planned amount. The guide shows [that day](docs/GUIDE.md#scalp-edition).
- **Small accounts:** CoinDCX futures takes no order below $60 for BTC, $24 for ETH and LINK, and $6 for the other default coins (Binance: 50, 20 and 5). For all eight coins at the default risk you need about $3,300 (main) or $850 (scalp). With less than $1,000 follow only three of SOL, XRP, BNB, DOGE and ADA at 0.3%: about $250 is enough for that. Never round a position up.

## Does it work?

Average result per unit of risk, after 0.14% costs for buying and selling together:

| | 2018 to 2019, 8 coins | 2020 to 2024, 10 coins | 2025, the same 10 | 2020 to 2025, 7 other coins |
| --- | --- | --- | --- | --- |
| Version 1, 15m chart | +0.01 R | −0.14 R | −0.19 R | −0.15 R |
| **Main 2.3** | +0.48 R | +0.57 R | +0.33 R | +0.27 R |
| Random entries with the trend, same exits as Main | +0.39 R | +0.34 R | +0.03 R | +0.04 R |
| **Scalp 1.5** | +0.13 R | +0.50 R | +0.36 R | +0.44 R |
| Random buys in an uptrend, same exits as Scalp | −0.04 R | −0.07 R | −0.11 R | −0.07 R |

- The rules were chosen with these results in view, so they flatter.
- The main edition is mostly trend following. A few trades a year make the whole profit.
- The scalp depends on speed. Two minutes of delay cost up to a third of the profit.

The whole story is in **[VERSIONS.md](VERSIONS.md)**: every version, what was wrong with the one before it, what changed, and the ideas that failed.

## What's in the repo

| Path | What it is |
| --- | --- |
| [`pine/`](pine/) | The scripts to paste: `confluence_main.pine` and `confluence_scalp.pine`. `confluence_engine.pine` is the old version 1, which lost money |
| [`VERSIONS.md`](VERSIONS.md) | Version log, test rules, reviews, rejected ideas, known limits |
| [`docs/GUIDE.md`](docs/GUIDE.md) | Setup, alerts, reading the chart, acting on a signal |
| [`docs/RULES.md`](docs/RULES.md) | The exact rules of both editions |
| [`docs/FORWARD_TEST.md`](docs/FORWARD_TEST.md) | Live paper runs |
| [`python/engine_v2.py`](python/engine_v2.py) | The engine: main versions 2.0 to 2.3 and every scalp version |
| [`python/alerts.py`](python/alerts.py) | The scripts' alerts without a paid TradingView plan, on a Mac or through Telegram |
| [`python/today.py`](python/today.py) | To-do list for one look at the market: what to join, how much, where the stops go, what is over. Knows CoinDCX's order sizes |
| [`python/now.py`](python/now.py) | Prints what both dashboards should show right now, to check the scripts on your own chart |
| [`python/paper_v2.py`](python/paper_v2.py) | Paper-trades every version on 40 coins and writes each signal to `live/ledger_v2.jsonl` before its outcome exists. `python paper_v2.py report` sums it up, `python check_live.py` tests it against candles downloaded again |
| [`research/`](research/) | The test bench: data download, experiments, a log of every variant tried, and a runner that compares Pine with Python |
| `python/engine.py`, `backtest.py`, `live_tracker.py` and the rest | Version 1, unchanged. Its guide is [`docs/GUIDE_V1.md`](docs/GUIDE_V1.md) |

How to install and start the Python side is in the [guide](docs/GUIDE.md#alerts-without-a-paid-plan), the research tools in [`research/README.md`](research/README.md).

## Limits

- **Taxes are not included.** Where every winning trade is taxed and losing trades cannot be subtracted, the careful estimates turn into a loss: at 30% about −0.08 R per trade for the main edition and −0.03 R for the scalp. India taxes spot crypto [this way](https://www.incometaxindia.gov.in/w/section-115bbh). For futures CoinDCX says there is [no fixed 30%](https://support.coindcx.com/articles/tax-in-crypto/what-tax-rate-is-applicable-on-gains-from-crypto-futures-and-options/6a578c07733d5685554f01fb), but advisers disagree. Ask yours before you use real money.
- Both scripts pass TradingView's own compiler and match the Python engine trade by trade in a local Pine runtime. That is not the same as having run on tradingview.com.
- Only crypto was tested, and only coins that still exist.
- This is a research project, not financial advice. Simulated results do not predict future ones, and trading with leverage can lose more than you planned.
