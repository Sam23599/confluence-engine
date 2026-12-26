# Confluence Engine

Two trading strategies for TradingView (Pine Script v6), and the Python engine they were tested with. A script shows on the chart when to buy or sell, how large the position should be, and where the stop goes. It never sends an order; you place that yourself.

| | **Main edition 2.4** | **Scalp edition 1.5** |
| --- | --- | --- |
| **Use it for** | **Paper first, then small amounts** | **Paper only** |
| Final test: 27 coins in 2026, prices it had never seen | A small profit, +0.07 R per trade. About half of what was expected, no proof | A loss, −0.18 R per trade |
| Paste this file | [`pine/confluence_main.pine`](pine/confluence_main.pine) | [`pine/confluence_scalp.pine`](pine/confluence_scalp.pine) |
| How to use it | [Guide](docs/GUIDE.md) | [Its own page](docs/SCALP.md) |
| Idea | Follow a trend that is already days old | Buy a crash in a healthy market, sell 4 hours later |
| Markets | Six coins, gold and silver, all listed as futures on CoinDCX | Eight coins |
| Chart | 1 hour | 5 minutes |
| Direction | Long and short (shorts need a futures account) | Buys only |
| Signals per market | 30 to 40 a year | 4 to 20 a year, none in a falling market |
| Wins | About 1 in 3, in 2026 about 1 in 4; the winners are large | About 6 in 10 before 2026, 4 in 10 in 2026 |
| Your time | [3 to 5 short looks a day](docs/GUIDE.md#main-in-a-few-looks-a-day) are enough. Still too much? [Breakouts only](VERSIONS.md#little-time-breakouts-only): a third fewer trades | An order within minutes, at any hour: by hand hardly possible |
| Plan with, per trade | About +0.13 R; it could be zero | Nothing |

R is the amount you risk on one trade, so +0.10 R is $10 for every $100 risked. All results are after trading costs, but before funding (about 0.03 R per trade on coin futures) and tax.

> **Before you use real money**
> - Nobody has run these scripts on tradingview.com yet. Do the [five-minute check](docs/GUIDE.md#five-minute-check) first, then [practise on paper](docs/GUIDE.md#start-on-paper).
> - Where winning trades are taxed but losing trades cannot be subtracted, expect a loss. In India that is the rule for spot crypto; for futures it is not settled, see [Limits](#limits).

![An ETH trade of the main edition: the hour closes above the 20-day high, the stop trails the price upwards, and the trade ends at the stop five days later](docs/images/example-main.png)

## Start

The **[guide](docs/GUIDE.md)** takes you from pasting the script to the first trade: setup, a check that everything works, and what to do at each look. A free TradingView plan is enough. You need no alerts and no Python for the main edition; if you want alerts anyway, [`python/alerts.py`](docs/GUIDE.md#alerts-without-a-paid-plan) sends them to your Mac or to Telegram.

Used version 1 before? Remove it from your charts and delete its alerts. It lost money.

## How much to risk

As a share of the account per trade, for the main edition. *Account* means all the money you set aside for this, also the part that stays in the bank. Coins fall together, so the more markets you follow, the less you risk on each.

| Markets you follow | Risk per trade |
| --- | --- |
| 1 | 0.5% |
| 3 | 0.3% |
| 5 | 0.2% |
| 8 to 10 | 0.1% (default) |

- **Shorts risk half of that.** The script and the Python programs already do this, so never double it.
- **Small accounts:** CoinDCX takes no futures order below $60 for BTC, $24 for ETH and $6 for the other default markets. With less than $1,000 follow only three at 0.3%, for example SOL, BNB and gold; about $250 is enough for that. Up to about $1,900 leave out BTC and ETH, up to $3,400 leave out BTC. Never round a position up.
- **What to expect:** a typical year brings 2 to 3% before tax. After the first month 6 in 10 are in the red, after three months half, after a year still 1 in 3.
- **That is less than a bank pays.** A one-year deposit at India's largest bank [earns 6.5%](https://www.businessworld.in/article/sbi-raises-fd-rates-by-up-to-30-bps-from-december-15-638317) (December 2026), without work or risk. So see this as something next to a deposit, not instead of one. The positions are small enough for that: at the default risk and 3 times leverage, a quarter of the money at the exchange was always enough in [the tests](research/experiments/exposure.py).
- **Stop and review** when the account is 15% below its peak.
- **Why not risk more?** At 2% per trade on ten coins, the typical worst fall within one year was 74% of the account.
- **A stop is not a guaranteed price.** In a flash crash it can be filled far below.

These numbers come from [`research/risk_simulation.py`](research/risk_simulation.py), which reshuffles the real weeks of 2020 to 2025 with a careful estimate (+0.12 to +0.13 R) instead of the backtest results. In the simulations the account stayed less than 20% below its peak in 19 of 20 three-year periods; with the default eight markets the typical deepest fall in three years was 6%.

**In 2026** the eight coins of version 2.3 made +2.3% at 0.1% risk per trade, with a deepest fall of 7.4%. With gold and silver instead of two of them it would have been +4.9% and 5.1%, but those two were added after their 2026 had been seen. [Older years](VERSIONS.md#v24-two-markets-that-are-not-coins) look much better, because the rules were made on them.

## Does it work?

Average result per unit of risk, after 0.14% for buying and selling together. Versions 2.3 and 2.4 have the same rules; new in 2.4 are only gold and silver.

| | 2018 to 2019, 8 coins | 2020 to 2024, 10 coins | 2025, the same 10 | 2020 to 2025, 7 other coins | **2026, 27 coins: the final test** |
| --- | --- | --- | --- | --- | --- |
| Version 1, 15m chart | +0.01 R | −0.14 R | −0.19 R | −0.15 R | −0.06 R |
| **Main 2.3** | +0.48 R | +0.57 R | +0.33 R | +0.27 R | **+0.07 R** |
| Random entries with the trend, same exits as Main | +0.39 R | +0.34 R | +0.03 R | +0.04 R | +0.04 R |
| **Scalp 1.5** | +0.13 R | +0.50 R | +0.36 R | +0.44 R | **−0.18 R** |
| Random buys in an uptrend, same exits as Scalp | −0.04 R | −0.07 R | −0.11 R | −0.07 R | −0.11 R |

![Running total on ten coins from 2020 to 2026: the main edition and the scalp climb until 2025; in 2026 the main edition gains 2 percent, the scalp nothing](docs/images/results.png)

- Only the last column is a test. The rules were chosen with the others in view, so those numbers look better than they are.
- **2026 was a falling year:** Bitcoin lost 44%, and the crashes did not bounce. The scalp lives on bounces.
- **A second test on 2013 to 2017,** older years this project had never touched either, went well for both: main +0.91 R, scalp +0.25 R. Markets were easier then, so 2026 counts more.
- **A third test on gold, silver and oil,** 2009 to 2025, was passed by the main edition, but only just: +0.11 R at the low costs those markets have, about as much as random entries with the trend. The scalp failed it.
- **The main edition is mostly trend following, and that pays less and less.** Random entries with the trend made +0.74 R in 2013 to 2017 and next to nothing since 2025. A few trades a year make the whole profit.
- **Next to something simple:** holding Bitcoin only while it closes above its 200-day average takes a minute a day. In 2026 that made +3.4% with a fall of 12% on the way; the main edition's eight coins made about +2% with a fall of 7%. [All years](VERSIONS.md#is-it-worth-the-trouble)

The whole story is in **[VERSIONS.md](VERSIONS.md)**: every version, what was wrong with the one before it, what changed, and the ideas that failed.

## What's in the repo

| Path | What it is |
| --- | --- |
| [`pine/`](pine/) | The scripts to paste: `confluence_main.pine` and `confluence_scalp.pine`. `confluence_engine.pine` is the old version 1, which lost money |
| [`VERSIONS.md`](VERSIONS.md) | Version log, test rules, reviews, rejected ideas, known limits |
| [`docs/GUIDE.md`](docs/GUIDE.md), [`docs/SCALP.md`](docs/SCALP.md) | Setup, reading the chart, what to do at each look, alerts; the scalp has its own page |
| [`docs/RULES.md`](docs/RULES.md) | The exact rules of both editions |
| [`docs/FORWARD_TEST.md`](docs/FORWARD_TEST.md) | Live paper runs |
| [`python/engine_v2.py`](python/engine_v2.py) | The engine: main versions 2.0 to 2.3 (2.4 has the rules of 2.3) and every scalp version |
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
- Only coins that still exist were tested. Besides coins the main edition earns something on gold and silver, next to nothing on oil, and nothing on currencies and stock indices.
- This is a research project, not financial advice. Simulated results do not predict future ones, and trading with leverage can lose more than you planned.
