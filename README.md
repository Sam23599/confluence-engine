# Confluence Engine

Two crypto trading strategies for TradingView (Pine Script v6), and the Python engine they were tested with. A script shows on the chart when to buy or sell, how large the position should be, and where the stop goes. It never sends an order; you place that yourself.

| | **Main edition 2.4** | **Scalp edition 1.5** |
| --- | --- | --- |
| **Final test: 27 coins in 2026, prices it had never seen** | **+0.07 R per trade: in line, not proven** | **−0.18 R per trade: failed. Paper only** |
| Paste this file | [`pine/confluence_main.pine`](pine/confluence_main.pine) | [`pine/confluence_scalp.pine`](pine/confluence_scalp.pine) |
| Idea | Follow a trend that is already days old | Buy a crash in a healthy market, sell 4 hours later |
| Markets | Six coins, gold and silver, all listed as futures on CoinDCX | Eight coins |
| Chart | 1h (5m and 15m work too, but not on a free TradingView plan) | 5m; 15m works, with less profit in the tests |
| Direction | Long and short (shorts need a futures account) | Buys only |
| Signals per market | 30 to 40 a year | 4 to 20 a year, none in a falling market |
| Wins | About 1 in 3; the winners are large | About 6 in 10 before 2026, 4 in 10 in 2026 |
| Your time | [3 to 5 short looks a day](docs/GUIDE.md#main-in-a-few-looks-a-day) are enough. Still too much? [Breakouts only](VERSIONS.md#little-time-breakouts-only): a third fewer trades | An order within minutes, at any hour: by hand hardly possible |
| Plan with, per trade | About +0.13 R; it could be zero | Nothing |

R is the amount you risk on one trade, so +0.10 R is $10 for every $100 risked, after costs.

> **Before you use real money**
> - **Use the main edition only.** The scalp lost money in its final test. Follow it on paper until it has earned its way back.
> - Nobody has run these scripts on tradingview.com yet. Do the [five-minute check](docs/GUIDE.md#five-minute-check) first.
> - Where winning trades are taxed but losing trades cannot be subtracted, as in India for spot crypto, expect a loss.

![An ETH trade of the main edition: the hour closes above the 20-day high, the stop trails the price upwards, and the trade ends at the stop five days later](docs/images/example-main.png)

## Start

The **[guide](docs/GUIDE.md)** takes you from pasting a script to the first trade: setup, a check that everything works, the alert, and what to do with each message. Alerts from a script need a paid TradingView plan. Without one, [`python/alerts.py`](docs/GUIDE.md#alerts-without-a-paid-plan) sends the same alerts to your Mac or to Telegram.

Used version 1 before? Remove it from your charts and delete its alerts. It lost money.

## How much to risk

For the main edition, as a share of the account per trade. Coins fall together, so the more markets you follow, the less you risk on each.

| Markets you follow | Risk per trade |
| --- | --- |
| 1 | 0.5% |
| 3 | 0.3% |
| 5 | 0.2% |
| 8 to 10 | 0.1% (default) |

- **What to expect:** a typical year brings 2 to 3% before tax. About 1 year in 3 ends with a loss.
- **That is less than a bank pays.** A one-year deposit at India's largest bank [earns 6.5%](https://www.businessworld.in/article/sbi-raises-fd-rates-by-up-to-30-bps-from-december-15-638317) (December 2026), without work or risk. So see this as something next to a deposit, not instead of one. The positions are small enough for that: at the default risk and 3 times leverage, a quarter of the money at the exchange was always enough in [the tests](research/experiments/exposure.py). The rest can stay in the bank.
- **Stop and review** when the account is 15% below its peak.
- **Why not risk more?** At 2% per trade on ten coins, the typical worst fall within one year was 74% of the account.

These numbers come from [`research/risk_simulation.py`](research/risk_simulation.py), which reshuffles the real weeks of 2020 to 2025 with a careful estimate (+0.12 to +0.13 R) instead of the backtest results. In the simulations the account stayed less than 20% below its peak in 19 of 20 three-year periods; with the default eight markets the typical deepest fall in three years was 6%.

**Real years** at 0.1% risk per trade:

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | **2026** | Deepest fall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Six coins, gold and silver** (2.4) | +1.6% | +11.1% | +22.7% | +17.2% | +3.3% | +6.3% | +12.8% | +14.7% | **+4.9%** | 5.1% |
| Eight coins (2.3) | +3.4% | +8.7% | +24.8% | +21.7% | +3.7% | +11.8% | +11.7% | +10.3% | **+2.3%** | 7.5% |

Read this table with care. The rules were built on the coins' years before 2026, so those flatter, and gold and silver were added after their 2026 had been seen. The honest guide is the +2.3% of the eight coins in 2026. What gold and silver add with some certainty is not more profit but smaller falls. Funding is not included.

- **A stop is not a guaranteed price.** In a flash crash it can be filled far below.
- **Small accounts:** CoinDCX futures takes no order below $60 for BTC, $24 for ETH and $6 for the other default markets. For all eight at 0.1% you need about $3,400. With less than $1,000 follow only three at 0.3%, for example SOL, BNB and gold: about $250 is enough for that. Never round a position up.

## Does it work?

Average result per unit of risk, after 0.14% costs for buying and selling together:

| | 2018 to 2019, 8 coins | 2020 to 2024, 10 coins | 2025, the same 10 | 2020 to 2025, 7 other coins | **2026, 27 coins: the final test** |
| --- | --- | --- | --- | --- | --- |
| Version 1, 15m chart | +0.01 R | −0.14 R | −0.19 R | −0.15 R | −0.06 R |
| **Main 2.3** | +0.48 R | +0.57 R | +0.33 R | +0.27 R | **+0.07 R** |
| Random entries with the trend, same exits as Main | +0.39 R | +0.34 R | +0.03 R | +0.04 R | +0.04 R |
| **Scalp 1.5** | +0.13 R | +0.50 R | +0.36 R | +0.44 R | **−0.18 R** |
| Random buys in an uptrend, same exits as Scalp | −0.04 R | −0.07 R | −0.11 R | −0.07 R | −0.11 R |

![Running total on ten coins from 2020 to 2026: the main edition and the scalp climb until 2025; in 2026 the main edition gains 2 percent, the scalp nothing](docs/images/results.png)

- Only the last column is a test. The rules were chosen with the others in view, so those flatter.
- **2026 was a falling year:** Bitcoin lost 44%, and the crashes did not bounce. The scalp lives on bounces.
- **A second test on 2013 to 2017,** older years this project had never touched either, went well for both: main +0.91 R, scalp +0.25 R. Markets were easier then, so 2026 counts more.
- **A third test on gold, silver and oil,** 2009 to 2025, was passed by the main edition, but only just: +0.11 R at the low costs those markets have, about as much as random entries with the trend. The scalp failed it.
- **The main edition is mostly trend following, and that pays less and less.** Random entries with the trend made +0.74 R in 2013 to 2017 and next to nothing since 2025. A few trades a year make the whole profit.
- **Next to something simple:** holding Bitcoin only while it closes above its 200-day average takes a minute a day. In 2026 that made +3.4% with a fall of 12% on the way; the main edition's eight coins made +2.2% with a fall of 7%. [All years](VERSIONS.md#is-it-worth-the-trouble)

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
| [`python/paper_v2.py`](python/paper_v2.py) | Paper-trades every version on 40 coins, gold and silver, and writes each signal to `live/ledger_v2.jsonl` before its outcome exists. `python paper_v2.py report` sums it up, `python check_live.py` tests it against candles downloaded again |
| [`research/`](research/) | The test bench: data download, experiments, a log of every variant tried, and a runner that compares Pine with Python |
| `python/engine.py`, `backtest.py`, `live_tracker.py` and the rest | Version 1, unchanged. Its guide is [`docs/GUIDE_V1.md`](docs/GUIDE_V1.md) |

How to install and start the Python side is in the [guide](docs/GUIDE.md#alerts-without-a-paid-plan), the research tools in [`research/README.md`](research/README.md).

## Limits

- **Taxes are not included.** Where every winning trade is taxed and losing trades cannot be subtracted, the careful estimate turns into a loss: at 30% about −0.09 R per trade. India taxes spot crypto [this way](https://www.incometaxindia.gov.in/w/section-115bbh). For futures CoinDCX says there is [no fixed 30%](https://support.coindcx.com/articles/tax-in-crypto/what-tax-rate-is-applicable-on-gains-from-crypto-futures-and-options/6a578c07733d5685554f01fb), but advisers disagree. Ask yours before you use real money.
- Both scripts pass TradingView's own compiler and match the Python engine trade by trade in a local Pine runtime. The averages and ATRs they are built from [agree with TradingView's own numbers](research/pine_runner/tv_values.py) for all eight coins. That is still not the same as having run on tradingview.com.
- Only coins that still exist were tested, and besides them gold, silver and oil. No stocks, no currencies.
- This is a research project, not financial advice. Simulated results do not predict future ones, and trading with leverage can lose more than you planned.
