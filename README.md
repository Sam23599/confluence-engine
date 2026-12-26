# Confluence Engine

Two trading strategies for TradingView (Pine Script v6), and the Python engine they were tested with. A script shows on the chart when to buy or sell, how large the position should be, and where the stop goes. It never sends an order; you place that yourself.

| | **Main edition 2.5** | **Scalp edition 1.5** |
| --- | --- | --- |
| **Use it for** | **Paper first, then small amounts** | **Paper only** |
| Final test: 2026, prices it had never seen | 27 coins: a small profit, +0.07 R per trade, no proof. The large coins earned, the small ones lost | 27 coins: a loss, −0.18 R per trade |
| Paste this file | [`pine/confluence_main.pine`](pine/confluence_main.pine) | [`pine/confluence_scalp.pine`](pine/confluence_scalp.pine) |
| How to use it | [Guide](docs/GUIDE.md) | [Its own page](docs/SCALP.md) |
| Idea | Follow a trend that is already days old | Buy a crash in a healthy market, sell 4 hours later |
| Markets | Six of the ten largest coins; gold and silver are [optional](docs/GUIDE.md#gold-and-silver). All are futures on CoinDCX | Eight coins |
| Chart | 1 hour | 5 minutes |
| Direction | Long and short (shorts need a futures account) | Buys only |
| Signals per market | 30 to 40 a year | 4 to 20 a year, none in a falling market |
| Wins | About 1 in 3, in 2026 about 1 in 4; the winners are large | About 6 in 10 before 2026, 4 in 10 in 2026 |
| Your time | [3 to 5 short looks a day](docs/GUIDE.md#main-in-a-few-looks-a-day) are enough. Still too much? [Two or three coins](docs/GUIDE.md#main-in-a-few-looks-a-day) are far less work, but for the same fall they earned about a third less | An order within minutes, at any hour: by hand hardly possible |
| Plan with, per trade | About +0.08 R on large coins, with funding paid and a few looks a day (+0.13 R without both). It could be zero | Nothing |

R is the amount you risk on one trade, so +0.10 R is $10 for every $100 risked. Unless something else is said, results are after trading costs, but before funding and tax. Funding took about 0.04 R per trade on coins, and 0.05 to 0.1 R on gold and silver.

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
| 2 or 3 | 0.3% |
| 4 or 5 | 0.2% |
| 6 to 10 | 0.1% (default) |

- **Shorts risk half of that.** The script and the Python programs already do this, so never double it.
- **Small accounts:** an exchange takes no order below a minimum, and shorts reach it first, because they are half as large. On CoinDCX futures the smallest order is about $99 for BTC at today's price, $25 for ETH, $9 for BNB and $6 for SOL, XRP and DOGE. [`small_account.py`](research/experiments/small_account.py) prints it, with the share of signals that fit your account. A signal that is too small is left out, never rounded up.

  | Account | Follow | Risk per trade |
  | --- | --- | --- |
  | About $100 to $250 | SOL, BNB, XRP | 0.5%. At 0.3% only 1 short in 6 is large enough, at 0.5% 7 in 10. The falls grow as well: typically 17% instead of 11% within three years, and 29% instead of 19% in 1 period of 20 |
  | $250 to $2,500 | SOL, BNB, XRP | 0.3% |
  | $2,500 to $5,000 | BTC, ETH, SOL | 0.3% |
  | From $5,000 | All eight, or the six coins | 0.1% |

- **What to expect:** a typical year brings 1 to 2% after funding and before tax, with eight markets at 0.1% as well as with three coins at 0.3%. But with three the falls are deeper: typically 10% instead of 7% at some point within three years. After the first month 6 in 10 are in the red, after three months half, after a year still 4 in 10.
- **That is less than a bank pays.** A one-year deposit at India's largest bank [earns 6.5%](https://www.businessworld.in/article/sbi-raises-fd-rates-by-up-to-30-bps-from-december-15-638317) (December 2026), without work or risk. So see this as something next to a deposit, not instead of one. The positions are small enough for that: with coins, the risk from the table and 3 times leverage, a quarter of the money at the exchange was always enough in [the tests](research/experiments/exposure.py). Gold needs more, see the [guide](docs/GUIDE.md#gold-and-silver).
- **Stop and review** when the account is 15% below its peak.
- **Why not risk more?** At 2% per trade on ten coins, the typical worst fall within one year was 74% of the account.
- **A stop is not a guaranteed price.** In a flash crash it can be filled far below.

These numbers come from [`research/risk_simulation.py`](research/risk_simulation.py), which reshuffles the real weeks of 2020 to 2025 with a careful estimate instead of the backtest results: +0.12 to +0.13 R, less 0.05 R for funding and for looking only a few times a day. In the simulations the account stayed less than 20% below its peak in 19 of 20 three-year periods; with the default eight markets the typical deepest fall in three years was 7%.

**In 2026** the eight coins of version 2.3 made +2.3% at 0.1% risk per trade, with a deepest fall of 7.4%. With gold and silver instead of two of them it would have been +4.9% and 5.1%, but those two were added after their 2026 had been seen. With CoinDCX's costs, funding and four looks a day it was +4.3%, and +2.8% for the six coins alone, each with a fall of about 5% on the way.

## Does it work?

**The main edition,** average per unit of risk after 0.14% for buying and selling together. Each year on the ten coins that had the largest turnover in the December before, [also those that have disappeared since](research/experiments/by_turnover.py):

| | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | **2026** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **The ten largest coins** | +0.47 R | +0.68 R | +0.56 R | +0.22 R | +0.34 R | +0.33 R | +0.34 R | **+0.24 R** |
| Random entries with the trend, same exits | +0.40 R | +0.25 R | +0.45 R | 0.00 R | +0.17 R | +0.01 R | +0.13 R | **+0.09 R** |
| Smaller coins, places 21 to 40 | | +0.33 R | +0.41 R | −0.02 R | +0.08 R | +0.16 R | +0.17 R | **−0.05 R** |

- **Only 2026 is a test.** The rules were made on the prices of 2020 to 2025, so those years look better than they are. One good year on ten coins is no proof.
- **What is left for you.** With [every cost included](research/experiments/what_is_left.py), CoinDCX's fees, funding and only four looks a day, the script's eight markets kept 80% of the ideal result from 2021 to 2026. In weak years that is about 0.05 R less per trade, which is a lot when you expect only +0.13 R. That is why the number to plan with is +0.08 R.
- **The ten largest coins on futures prices and after funding** kept [three quarters](research/experiments/turnover_futures.py): +0.28 R instead of +0.37 R from 2021 to 2026, and +0.18 R instead of +0.24 R in 2026.
- **Stay with the large coins.** They were ahead in every year. In the final test on 2026 27 coins together made +0.07 R, and 30 more, mostly small ones, lost 0.09 R. [`python largest.py`](python/largest.py) names the ten largest.
- **It is mostly trend following, and that pays less and less.** Random entries with the trend made +0.74 R in 2013 to 2017 and little since 2024. A few trades a year make the whole profit.
- **Two tests on other data** it had never seen: seven coins from 2013 to 2017 (+0.91 R, easier markets), and gold, silver and oil from 2009 to 2025: +0.11 R, about as much as random entries with the trend. That passed only without funding; with it, +0.03 to +0.07 R prove nothing.
- **Next to something simple:** holding Bitcoin only while it closes above its 200-day average takes a minute a day. In 2026 that made +3.4% with a fall of 12% on the way; the main edition's eight coins made about +2% with a fall of 7%. [All years](VERSIONS.md#is-it-worth-the-trouble)

**The scalp** made money in every year from 2019 to 2025, [also with the coins that have died since](VERSIONS.md#the-scalp-without-hindsight), and lost 0.18 R per trade in 2026. Bitcoin fell by 44% that year, and the crashes did not bounce. The scalp lives on bounces.

**Version 1** has lost on nearly every set of data since 2020.

![Running total on ten coins from 2020 to 2026: the main edition and the scalp climb until 2025; in 2026 the main edition gains 2 percent, the scalp nothing](docs/images/results.png)

The whole story is in **[VERSIONS.md](VERSIONS.md)**: every version, what was wrong with the one before it, what changed, and the ideas that failed.

## What's in the repo

| Path | What it is |
| --- | --- |
| [`pine/`](pine/) | The scripts to paste: `confluence_main.pine` and `confluence_scalp.pine`. `confluence_engine.pine` is the old version 1, which lost money |
| [`VERSIONS.md`](VERSIONS.md) | Version log, test rules, reviews, rejected ideas, known limits |
| [`docs/GUIDE.md`](docs/GUIDE.md), [`docs/SCALP.md`](docs/SCALP.md) | Setup, reading the chart, what to do at each look, alerts; the scalp has its own page |
| [`docs/RULES.md`](docs/RULES.md) | The exact rules of both editions |
| [`docs/FORWARD_TEST.md`](docs/FORWARD_TEST.md) | Live paper runs |
| [`python/engine_v2.py`](python/engine_v2.py) | The engine: main versions 2.0 to 2.3 (2.4 and 2.5 have the rules of 2.3) and every scalp version |
| [`python/alerts.py`](python/alerts.py) | The scripts' alerts without a paid TradingView plan, on a Mac or through Telegram |
| [`python/today.py`](python/today.py) | To-do list for one look at the market: what to join, how much, where the stops go, what is over. Knows CoinDCX's order sizes |
| [`python/largest.py`](python/largest.py) | The ten largest coins, the only ones worth following. Once a year, in January |
| [`python/now.py`](python/now.py) | Prints what both dashboards should show right now, to check the scripts on your own chart |
| [`python/paper_v2.py`](python/paper_v2.py) | Paper-trades every version on 40 coins, gold and silver, and writes each signal to `live/ledger_v2.jsonl` before its outcome exists. `python paper_v2.py report` sums it up, `python check_live.py` tests it against candles downloaded again |
| [`research/`](research/) | The test bench: data download, experiments, a log of every variant tried, and a runner that compares Pine with Python |
| `python/engine.py`, `backtest.py`, `live_tracker.py` and the rest | Version 1, unchanged. Its guide is [`docs/GUIDE_V1.md`](docs/GUIDE_V1.md) |

How to install and start the Python side is in the [guide](docs/GUIDE.md#alerts-without-a-paid-plan), the research tools in [`research/README.md`](research/README.md).

## Limits

- **Taxes are not included.** Where every winning trade is taxed and losing trades cannot be subtracted, the careful estimate turns into a loss: at 30% about −0.12 R per trade. India taxes spot crypto [this way](https://www.incometaxindia.gov.in/w/section-115bbh). For futures CoinDCX says there is [no fixed 30%](https://support.coindcx.com/articles/tax-in-crypto/what-tax-rate-is-applicable-on-gains-from-crypto-futures-and-options/6a578c07733d5685554f01fb), but advisers disagree. Ask yours before you use real money.
- Both scripts passed TradingView's own compiler on 26 December 2026 and match the Python engine trade by trade in a local Pine runtime. The averages and ATRs they are built from agreed with TradingView's own numbers that day, for eight coins. That is still not the same as having run on tradingview.com.
- Besides large coins the main edition earned a little on gold and silver ([not proven once funding is paid](VERSIONS.md#correction-gold-and-silver-are-optional)), next to nothing on oil, and nothing on small coins, currencies and stock indices.
- This is a research project, not financial advice. Simulated results do not predict future ones, and trading with leverage can lose more than you planned.
