# Versions

Each version says what was wrong with the one before it, what changed, and what the change did to the results.
Ideas that failed are listed too, so nobody has to test them twice.

**Contents:** [Where things stand](#where-things-stand) · [Test rules](#test-rules) · Main edition: [v1.0](#v10-the-starting-point) · [v1.1](#v11-same-setups-better-exits) · [v2.0](#v20-one-simple-entry) · [v2.1](#v21-a-second-setup) · [v2.2](#v22-rules-for-shorts) · [v2.3](#v23-trade-with-the-month) · [v2.4](#v24-two-markets-that-are-not-coins) · [v2.5](#v25-only-the-ten-largest-coins) · [breakouts only](#little-time-breakouts-only) · Scalp edition: [s1.0](#s10-the-one-short-term-edge) · [s1.1](#s11-only-the-deep-falls) · [s1.2](#s12-take-profits-and-weekends) · [s1.3](#s13-risk-by-depth) · [s1.4](#s14-stricter-in-mixed-markets) · [s1.5](#s15-made-for-a-person) · [without hindsight](#the-scalp-without-hindsight) · [round 4](#round-4-looking-for-a-better-scalp) · [What the reviews found](#what-the-reviews-found) · [After the rules were frozen](#after-the-rules-were-frozen) · [Tried and rejected](#tried-and-rejected) · [Known limits](#known-limits)

## Where things stand

There are two scripts. In the final test on new data the main edition earned a little without proving itself. The scalp edition failed:

| | **Main edition 2.5** | **Scalp edition 1.5** |
| --- | --- | --- |
| Script to paste | [`pine/confluence_main.pine`](pine/confluence_main.pine) | [`pine/confluence_scalp.pine`](pine/confluence_scalp.pine) |
| Idea | Follow a trend that is already days old and give it room | Buy a crash inside a healthy market, sell the rebound |
| Chart | 1h; 5m and 15m work too, but not on a free TradingView plan | 5m (15m works, about a third less profit) |
| Markets | Six of the ten largest coins; gold and silver are [optional](#correction-gold-and-silver-are-optional) | Eight coins |
| Direction | Long and short | Buys only |
| Time in a trade | About 2 days, big winners for weeks | Up to 4 hours |
| Signals | About 40 a year per coin, 30 on gold and silver | 10 to 20 a year per coin, none in a full downtrend |
| Wins | About 1 in 3 | About 6 in 10 until 2024, 5 in 10 in 2025, 4 in 10 in 2026 |
| **Final test: coins in 2026** | **In line, not proven:** +0.07 R | **Failed:** −0.18 R |
| 30 more coins in 2026 | A loss: −0.09 R. Only [the ten largest coins](#v25-only-the-ten-largest-coins) are worth following | |
| Second test: coins from 2013 to 2017 | Passed: +0.91 R | Passed: +0.25 R |
| Third test: gold, silver and oil, 2009 to 2025 | +0.11 R. With funding +0.03 to +0.07 R: not proven | Failed: −0.04 R |
| **Plan with, per trade** | **about +0.13 R** on the ten largest coins before funding, **about +0.08 R** after funding and with a few looks a day. It could be zero | **Nothing. Paper only** |

R = the amount risked on one trade. +0.10 R means: risking $100 per trade makes $10 per trade on average, after costs.

The last line is far below the tables further down, because results shrink on new data. Before the final test an independent review had put it at +0.15 R for the main edition and +0.10 R for the scalp.

**The same rules on each chart** before the final test, average per unit of risk (number of trades):

| | 2018 to 2019, 8 coins | 2020 to 2024, 10 coins | 2025, the same 10 | 2020 to 2025, 7 other coins |
| --- | --- | --- | --- | --- |
| Main on 1h | +0.48 R (414) | +0.57 R (1,790) | +0.33 R (382) | +0.27 R (1,396) |
| Main on 15m | +0.44 R (473) | +0.53 R (1,973) | +0.29 R (409) | +0.24 R (1,526) |
| Main on 5m | +0.41 R (491) | +0.53 R (2,012) | +0.29 R (423) | +0.25 R (1,563) |
| Scalp on 5m | +0.13 R (114) | +0.50 R (781) | +0.36 R (96) | +0.44 R (429) |
| Scalp on 15m | +0.13 R (91) | +0.45 R (590) | +0.27 R (71) | +0.37 R (320) |

### The locked box

Opened once, on 26 December 2026 at 09:53, after every rule, every mark and this page had been committed. 27 coins, 1 January to 25 December 2026.

| | Trades | Weeks with a trade | Won | Average per unit of risk | 90% range | Expected | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Main 2.3** | 1,091 | 52 | 27% | +0.07 R | −0.20 to +0.37 | +0.15 R | **In line, not proven** |
| **Scalp 1.5** | 102 | 21 | 37% | −0.18 R | −0.33 to −0.01 | +0.10 R | **Failed** |

- **Main 2.3 earned a little, about half of what was expected.** On the eight default coins, at 0.1% risk per trade, the year ended at +2.3% of the account with a deepest fall of 7.4%. That is what the careful estimate had said (2 to 4% a year), and far less than the backtest. Random entries with the trend made +0.04 R, so the entry rules added little this year. The 17 known coins made +0.17 R, the ten new ones −0.11 R. Breakouts made +0.21 R, pullbacks −0.14 R.
- **Scalp 1.5 lost money.** The crashes of 2026 did not bounce within four hours: 23 buys on 22 August cost 6.3 R, 11 buys on 29 October cost 8.9 R. Its relatives lost too: *Two take-profits* −0.14 R, scalp 1.0 −0.09 R. **It is for paper only until it has earned its way back on new data.**
- **The year:** Bitcoin fell from 88,800 to 49,800, and an average coin was in a full daily downtrend on 58% of all days.

| For comparison only, 2026 | Result |
| --- | --- |
| Main with four looks a day, joining trades up to 12 hours old | +0.09 R (always there: +0.07 R) |
| Main on futures prices, ten coins | +0.06 R (422 trades) |
| Scalp on futures prices, ten coins | −0.08 R (36 trades) |
| Scalp by phone alert, eight coins | +0.10 R from 15 trades, too few to say anything |
| Main on the eight default coins, never more than three trades open | −0.03 R instead of +0.13 R: the limit of three did not hold up |
| Version 1 | −0.06 R on 15m (411 trades), +0.02 R on 1h (108), +0.06 R on 5m (607) |
| Idea 1: scalp with a trigger of 1.0 | −0.09 R, missed its mark |
| Idea 2: breakouts from calm markets only | −0.08 R instead of +0.07 R, missed |
| Idea 3: trading against the crowd | −0.02 R, missed |
| Idea 4: buying fear in a downtrend | −0.19 R, missed |

**What follows from it**

1. The numbers to plan with are lower: about +0.13 R for main before funding (the old estimate and this year weighed together), nothing for the scalp.
2. The limit of three open trades is no longer recommended.
3. One year cannot tell version 1 and main 2.3 apart; the ranges overlap. The case for 2.3 rests on 2018 to 2025, where version 1 earned nothing or lost, while 2.3 had no losing year on the default coins.
4. No new version is built from these results. The next honest evidence can only come from live trades, or from data this project has never touched.

*Two things did not go as rehearsed. Version 1 took far too long on one of the new coins, so its row was made after the others, with candles from July 2025 on. And the script for the four ideas stopped at a coin without any scalp in 2026 and was repaired. Neither touches the verdicts.*


### A second exam: 2013 to 2017

After the locked box one question was left: was 2026 just a bad year? So the same two scripts were run on years this project had never loaded, from before Binance existed: Bitfinex candles from April 2013 to December 2017, seven coins, with the fall of 2014 in them. The test and its marks were [committed](research/experiments/before_2018.py) before the first candle was read. The marks are those of the locked box, with +0.13 R expected for main.

| | Trades | Weeks with a trade | Won | Average per unit of risk | 90% range | Random entries, same exits | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Main 2.3** | 539 | 183 | 34% | +0.91 R | +0.57 to +1.27 | +0.74 R | **Passed** |
| **Scalp 1.5** | 380 | 78 | 58% | +0.25 R | +0.09 to +0.41 | −0.04 R | **Passed** |

| By year | 2013 | 2014 | 2015 | 2016 | 2017 |
| --- | --- | --- | --- | --- | --- |
| Main 2.3 | +2.20 R (27) | +0.16 R (78) | +1.02 R (68) | +0.64 R (121) | +1.02 R (245) |
| Scalp 1.5 | +0.34 R (27) | +1.07 R (20) | −0.24 R (48) | +0.33 R (58) | +0.24 R (227) |

- With the fees of that time, 0.4% for buying and selling, main made +0.81 R and the scalp +0.17 R.
- **The bounce after a crash is real, but it does not come every year.** The scalp lost in 2015 as it did in 2026.
- **Main is trend following, and trend following pays less and less.** Random entries with the trend show it best:

| | 2013 to 2017 | 2018 to 2019 | 2020 to 2024 | 2025 | 2026 |
| --- | --- | --- | --- | --- | --- |
| Main 2.3 | +0.91 R | +0.48 R | +0.57 R | +0.33 R | +0.07 R |
| Random entries with the trend | +0.74 R | +0.39 R | +0.34 R | +0.03 R | +0.04 R |

- **Nothing changes in the rules or the plan numbers.** Old markets were easier, and their candles thin: three in ten had no trade at all. What happened last counts most. The scalp stays on paper, as written down before the test.
- **When may the scalp come back?** When the live record of 40 coins ([`paper_v2.py report`](python/paper_v2.py)) shows at least 100 scalps in at least 25 different weeks, with an average of +0.10 R or more. Then with half the risk.

*Repaired after the first run: some random entries fell into hours without any trading, where the stop is almost zero, and gave nonsense. They now need a stop of at least 0.4%. The versions themselves were not affected.*


### Is it worth the trouble?

The main edition next to rules that take a minute a day ([`simple_rules.py`](research/experiments/simple_rules.py)):

| | July 2018 to 2026, per year | Deepest fall | 2026 | Fall in 2026 |
| --- | --- | --- | --- | --- |
| Hold Bitcoin | +25% | 77% | −44% | 56% |
| Bitcoin, only while it closes above its 200-day average | +34% | 56% | +3.4% | 12% |
| Eight coins, each only above its own average | +52% | 55% | −8.7% | 17% |
| Main 2.3 at 0.1% risk per trade | +12% | 7% | +2.2% | 7% |
| Main 2.4 at 0.1% risk per trade | +12% | 5% | +5.0% | 5% |

- Main earns less in good years and falls far less in bad ones. For the same fall it earned several times as much, but in the years it was made on.
- In 2026, the only fair year, main 2.3 and the simplest rule came out alike: about 0.3% earned for every 1% of fall.
- So if you want no work at all, Bitcoin above its 200-day average is the honest alternative, with a much rougher ride.

### Live so far

On 26 December 2026 both editions ran on live prices for 10 hours. The main edition gave 13 signals (all of them shorts after a pullback, in a falling market), the scalp none. Each was written down within 24 seconds of the close, and none changed afterwards. None of the trades has closed yet; together they stand at +4.5 R. That tests the plumbing, not the profit. [All numbers](docs/FORWARD_TEST.md)

## Test rules

Written on 26 December 2026, before any experiment. Testing many ideas on the same candles always "finds" something, so the data is split and part of it is kept out of reach.

| Data | Coins | Dates | Used for |
| --- | --- | --- | --- |
| Discovery | BTC, ETH, SOL, XRP, BNB, DOGE, ADA, LINK, LTC, AVAX | 2020 to 2024 | Finding and tuning ideas |
| Check 1 | The same ten | 2025 | Accepting or rejecting an idea that worked on discovery |
| Check 2 | TRX, NEAR, SUI, UNI, ZEC, BCH, DOT | 2020 to 2025 | The same, on coins the idea was not built on |
| Old years | The eight coins that existed | 2018 to 2019 | Added late; looked at once the rules were nearly final |
| Locked box | All 17 above, plus SHIB, PEPE, APT, ARB, ATOM, ETC, XLM, AAVE, HBAR, FIL | 2026, and the ten new coins' older years | Opened once, at the end |
| Second exam | BTC, LTC, ETH, ETC, ZEC, XMR, DASH in dollars | 2013 to 2017 | Loaded once, after the locked box |
| Third exam | Gold, silver, US oil, Brent | 2009 to 2025, and 2026 | Loaded once for the main edition and the scalp |
| Round 4 | The same four | Three parts: to 2018, to 2022, to November 2026 | Finding, checking and last test of day trades |
| Live | 40 pairs, gold and silver | From 26 December 2026 | Signals written down before their outcome exists |

1. **Charts:** 5m, 15m and 1h, because those are the ones to be traded.
2. **Cost:** 0.14% of position value per round trip, the same as v1. All results are after costs.
3. **Fills:** signals are read at candle close and filled from the next candle. If a stop and a target fall in the same candle, the stop counts first.
4. **To be adopted,** a change must improve the average result per trade on discovery, and the improvement must repeat on both checks.
5. **Random entries** with the same exits and costs are the yardstick. A rule that does not beat them has no edge.
6. **Coins move together,** so ranges come from resampling whole weeks, not single trades. A range that includes zero means: not proven.
7. **Every variant tried is counted** and reported.
8. "Nothing passed" is an acceptable result.

**A warning about all tables on this page.** The two checks were looked at many times while the versions were chosen, and the seven other coins crash on the same days as the ten majors. So everything before 2026 is *development data*: good for comparing versions, not proof of future profit.

### The locked box: pass mark

Written on 26 December 2026 before 07:00 (first commit at 07:04), before the box was opened.

- **What is tested:** main 2.3 and scalp 1.5 with their default settings. For comparison only: v1.0, scalp 1.0 and random entries with the trend. If scalp 1.0 does better, the default stays 1.5 and the result is reported.
- **What counts:** all 2026 candles, on the 17 known coins and the ten locked ones together. That is the only data that is new in time. The older years of the ten locked coins are shown separately, because those coins crash on the same days as the others.
- **Trades still open on the last candle** are valued at that candle's close and counted. Leaving them out would drop mostly long winners.
- **What to expect:** +0.15 R per unit of risk for the main edition and +0.10 R per scalp. That is far below the tables on this page, because results always shrink on new data.
- **Not enough evidence:** fewer than 15 different weeks with a trade. Then the verdict is "not proven", whatever the average.
- **Fail:** the average is below zero and its 90% range does not reach the expected value.
- **Pass:** the average is at or above the expected value and the whole 90% range is above zero.
- **Anything else** is "in line, not proven".
- Whatever comes out, no new version is built from it.
- **The verdict is code:** [`research/verdict.py`](research/verdict.py), written before the opening. The whole procedure was rehearsed on 2025 candles moved forward by a year and gave back the known 2025 results.
- **Added at 07:38, still before the opening, for comparison only:** main 2.3 on the eight default coins with and without the limit of three open trades.
- **Added at 08:27, still before the opening: ideas for a later version get their first honest test in the same go.** Their rules are fixed in [`next_ideas.py`](research/experiments/next_ideas.py). Nothing changes in 2.3 or 1.5; an idea that reaches its mark is worth building and following live.
  1. Scalp 1.5 with a trigger of 1.0 instead of 1.25. Mark: at least +0.10 R and the 90% range above zero.
  2. Main 2.3 with breakouts from calm markets only. Mark: at least 0.05 R better than without that filter.
  3. Trading against the crowd (Binance's account ratio) on the 17 known coins. Mark: at least +0.05 R with t of 2 or more, and better than price alone.
  4. Added at 09:41: buying in a full downtrend when Deribit's volatility index is at a 30-day high, held for 24 hours. Mark: at least +0.10 R with t of 2 or more, and better than the same buy at a high of the coin's own ATR.
- **Added at 09:27, still before the opening, for comparison only:** the way these scripts are really going to be used, by hand on a futures exchange.
  1. Main 2.3 with four looks a day (08, 13, 18 and 23 h in India), joining trades up to 12 hours old ([`looks_main.py`](research/experiments/looks_main.py)).
  2. Scalp 1.5 by phone alert: 5 minutes late, 07 to 23 h, at most three trades at once, on the eight default coins ([`scalp_phone.py`](research/experiments/scalp_phone.py)).
  3. Main 2.3 and scalp 1.5 on futures instead of spot prices, ten coins.
- **Already seen from 2026, before the box was opened:** v1's own results (its December paper trades and its check against the Pine script) and the trend of 40 coins on 26 December, which was down for 37 of them. Main 2.3 and scalp 1.5 had never been run on 2026, apart from the live paper run that started that morning.

---

## Main edition

### v1.0: the starting point

The published script: four smart-money and momentum setups, scored by 18 weighted pointers, traded at a score of 55 or more. On the 15m chart:

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 18 | 36% | +0.01 R | −0.22 to +0.21 | 1.01 |
| 2020 to 2024, 10 coins | 18 | 34% | −0.14 R | −0.23 to −0.04 | 0.82 |
| 2025, the same 10 coins | 15 | 32% | −0.19 R | −0.41 to +0.03 | 0.76 |
| 2020 to 2025, 7 other coins | 17 | 33% | −0.15 R | −0.25 to −0.06 | 0.80 |

Its live paper run from 4 to 22 December 2026 agrees: 1,192 closed trades over all setups, 35% won, −0.17 R per trade.

It was described as "roughly break-even". That came from three coins and 151 trades. On ten coins and 844 trades it loses.

**What is wrong with it**

1. **The setups do not predict anything.** After entry, price moved 1 R in favour before the stop in 50% of trades, 2 R in 32%, 3 R in 22%. A coin flip gives about the same.
2. **The stops are so tight that costs eat everything.** A stop about 1% away makes the 0.14% cost worth 0.14 R per trade on 15m and 0.19 R on 5m. The setups earn 0.02 to 0.03 R before costs.
3. **The score does not rank trades.** Above 50 points the result is no better than below zero. Ten of the 18 pointers (42 of 100 points) turned out useless or pointed the wrong way: FVG/order block, Fibonacci zone, premium/discount, MACD, RVGI, PVT, volume, DPO, Bollinger %B, power of 3.
4. **Fixed targets and a 24-hour limit cut the winners.** Every target tested, up to 8 R, did worse than letting trades run.
5. **The Pine script had never been run.** It has now, outside TradingView: 98 to 100% of its signals match the Python engine, and every difference is explained. Two were mistakes in the Python version: a candle that passes both targets was credited with only the first, and the time stop closed one candle too early.

### v1.1: same setups, better exits

**Changed:** trade the old setups only in the direction of the 4-hour trend, enter at market, put the stop 3 × the *1-hour* ATR away on every chart, then let it follow 8 ATR behind the best price. No targets, no time limit, no score.

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 104 | 33% | +0.40 R | +0.18 to +0.65 | 1.70 |
| 2020 to 2024, 10 coins | 86 | 30% | +0.20 R | +0.08 to +0.33 | 1.33 |
| 2025, the same 10 coins | 90 | 27% | −0.02 R | −0.21 to +0.20 | 0.97 |
| 2020 to 2025, 7 other coins | 92 | 30% | +0.06 R | −0.01 to +0.15 | 1.10 |

Costs fall from 0.14 R to 0.05 R per trade. **Still wrong:** random entries in the trend direction with the same exits do almost as well, so the gain is the trend and the exit, not the setups. And it made nothing in 2025.

### v2.0: one simple entry

**Changed:** the four setups and the score are gone. Buy when an hour closes above the highest high of the last 20 days, sell short below the lowest low. Same exits as v1.1. From here on, main edition results are for the 1h chart.

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 33 | 40% | +0.58 R | +0.24 to +0.93 | 2.07 |
| 2020 to 2024, 10 coins | 27 | 33% | +0.52 R | +0.29 to +0.74 | 1.86 |
| 2025, the same 10 coins | 26 | 32% | +0.21 R | −0.23 to +0.74 | 1.34 |
| 2020 to 2025, 7 other coins | 29 | 32% | +0.14 R | +0.00 to +0.28 | 1.22 |

**Still wrong:** few trades, and on coins that move sideways most breakouts fail.

### v2.1: a second setup

**Changed:** added the deep pullback: daily trend up, 4-hour trend turned down, then the first close back above the 1-hour EMA 200 (mirrored for shorts). It trades at other times than breakouts.

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 49 | 37% | +0.56 R | +0.25 to +0.90 | 2.00 |
| 2020 to 2024, 10 coins | 42 | 33% | +0.42 R | +0.25 to +0.60 | 1.71 |
| 2025, the same 10 coins | 45 | 32% | +0.21 R | −0.08 to +0.54 | 1.34 |
| 2020 to 2025, 7 other coins | 46 | 33% | +0.21 R | +0.10 to +0.33 | 1.34 |

More trades at a similar quality, so more total profit. **Still wrong:** shorts earn little, because crypto falls end in sharp rebounds.

### v2.2: rules for shorts

**Changed:** no shorts while the daily trend is fully up; a short is closed once price has crashed 1.5 daily ATRs within 4 hours. New option "Steady" closes half the position at 1 R.

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 51 | 36% | +0.48 R | +0.21 to +0.74 | 1.85 |
| 2020 to 2024, 10 coins | 42 | 33% | +0.43 R | +0.26 to +0.61 | 1.73 |
| 2025, the same 10 coins | 44 | 33% | +0.24 R | −0.06 to +0.58 | 1.40 |
| 2020 to 2025, 7 other coins | 46 | 33% | +0.22 R | +0.11 to +0.34 | 1.37 |

A small help in 2020 to 2025, a small cost in 2018 to 2019. Fifteen combinations of stop, trail and target were tried around it; all of them made money on discovery and on both checks, so the rule does not hang on exact settings. **Still wrong:** pullback trades against the 30-day move earned nothing, and shorts take the same risk as longs although they earned about a third as much in 2020 to 2024.

### v2.3: trade with the month

**Changed:** buy only above the price of 30 days ago, sell short only below it. Shorts risk half as much as longs.

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 44 | 38% | +0.48 R | +0.22 to +0.76 | 1.92 |
| 2020 to 2024, 10 coins | 38 | 34% | +0.57 R | +0.36 to +0.78 | 1.84 |
| 2025, the same 10 coins | 38 | 33% | +0.33 R | −0.04 to +0.73 | 1.47 |
| 2020 to 2025, 7 other coins | 41 | 33% | +0.27 R | +0.14 to +0.41 | 1.41 |

With the option **Steady** (half off at 1 R): a calmer ride for about half the profit.

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 44 | 50% | +0.30 R | +0.14 to +0.47 | 1.78 |
| 2020 to 2024, 10 coins | 38 | 46% | +0.32 R | +0.20 to +0.43 | 1.62 |
| 2025, the same 10 coins | 38 | 46% | +0.15 R | −0.08 to +0.39 | 1.28 |
| 2020 to 2025, 7 other coins | 41 | 45% | +0.14 R | +0.05 to +0.22 | 1.28 |

The 30-day test removes a tenth of the trades and almost none of the profit. Part of the higher average is only the smaller size on shorts, so call it a small gain that could be chance. On 5m and 15m charts the averages are alike.

**Against random entries** in the trend direction with the same exits (20 draws each):

| | 2018 to 2019 | 2020 to 2024 | 2025 | 7 other coins |
| --- | --- | --- | --- | --- |
| Random, with the trend | +0.39 R | +0.34 R | +0.03 R | +0.04 R |
| Main 2.3 | +0.48 R | +0.57 R | +0.33 R | +0.27 R |

In strong years most of the profit is plain trend following; the entry rules matter more when markets are difficult.

**Are the shorts worth it?** Alone they earn little, but the account is steadier with them. Profit per year for each unit of deepest fall, without shorts → with half-size shorts: 2.3 → 2.7 (2020 to 2024), 1.7 → 1.7 (2025), 0.8 → 1.0 (7 other coins), 1.0 → 1.9 (2018 to 2019).

**How often does the stop have to be moved?** Once a day is enough: +0.55 R, +0.60 R, +0.30 R and +0.26 R on the four groups above, against +0.48 R, +0.57 R, +0.33 R and +0.27 R when it is moved every hour.

**On perpetual futures** (ten coins, 2020 to 2025): +0.35 R per trade instead of +0.39 R on spot prices, and +0.32 R after the funding that was really paid.

### v2.4: two markets that are not coins

> **Corrected on the same day:** gold and silver are optional. The comparison below left out funding and the simplest alternative, see [the correction](#correction-gold-and-silver-are-optional).

**Gap in 2.3:** all eight markets of the watchlist are coins. Coins rise and fall together, and in 2026 they offered little: +2.3% for the year with a fall of 7.4% on the way.

**The way out:** CoinDCX also lists futures on gold (XAU), silver (XAG), oil, gas and copper, and takes 0.0118% per order for them instead of 0.059% (tax included). Buying and selling 500 USDT cost 0.02% on gold and 0.05% on silver, against 0.12 to 0.14% on coins.

**The exam:** the rules of 2.3, untouched, on gold, silver, US oil and Brent, 2009 to 2025, at 0.06% costs. The [test and its marks](research/experiments/commodities.py) were committed before the first candle was read: +0.10 R or more, and the whole 90% range above zero.

| | Trades | Won | Average per unit of risk | 90% range | Random entries, same exits |
| --- | --- | --- | --- | --- | --- |
| **All four, 2009 to 2025** | 1,836 | 33% | **+0.11 R: passed, just** | +0.02 to +0.21 | +0.10 R |
| Gold | 492 | | +0.19 R | | |
| Silver | 490 | | +0.19 R | | |
| US oil (until 2023) | 410 | | +0.04 R | | |
| Brent | 444 | | 0.00 R | | |
| Gold, silver and Brent in 2026, until 13 November | 67 | 40% | +0.77 R | +0.13 to +1.55 | +0.12 R |
| Scalp 1.5 on all four, 2009 to 2025 | 476 | 47% | −0.04 R: failed | −0.12 to +0.04 | −0.11 R |

**Changed:** gold and silver take the watchlist places of ADA and LINK, read from the charts OANDA:XAUUSD and OANDA:XAGUSD. No rule changed. The age of a trade counts only the hours in which its market is open.

| At 0.1% risk per trade, 2018 to 2026 | Per year | Deepest fall | 2026 |
| --- | --- | --- | --- |
| 2.3: eight coins | +11.0% | 7.5% | +2.3% |
| **2.4: six coins, gold and silver** | **+10.6%** | **5.1%** | **+4.9%** |
| Eight coins, gold and silver | +12.4% | 6.9% | +4.6% |
| Gold and silver alone | +1.4% | 7.2% | +2.3% |

| Year by year | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2.3: eight coins | +3.4% | +8.7% | +24.8% | +21.7% | +3.7% | +11.8% | +11.7% | +10.3% | +2.3% |
| **2.4: six coins, gold and silver** | +1.6% | +11.1% | +22.7% | +17.2% | +3.3% | +6.3% | +12.8% | +14.7% | +4.9% |

**What it seemed to bring:** about the same profit with a third less fall. The yearly numbers flatter: the rules were made on the coins' years up to 2025, and gold and silver were added after their 2026 had been seen. On a Bitcoin chart, which never closes, [167 of 170 gold and silver trades](research/pine_runner/check_metals.py) of 2022 to 2024 come out exactly as on their own charts.

**Read it with care**

- **It passed only just, and only because the costs are low.** At 0.10% costs the average is +0.08 R, below the mark. Random entries with the trend made nearly as much (+0.10 R).
- **The low fee is a special offer.** [CoinDCX cut it in June 2026](https://coindcx.com/blog/announcements/coindcx-lowers-commodity-trading-brokerage), names no end date and can take it back. At the coins' costs of 0.14% gold and silver together still make +0.11 R, but the range then reaches below zero (−0.03 to +0.25).
- The costs were measured on a holiday Saturday, with the real market closed. How wide the spread is on a working day is not known yet.
- **No live signal yet.** The market opens again on Monday, 28 December, at 04:30 in India.
- Gold and silver were picked after seeing that they did best of the four, so part of their +0.19 R is luck.
- On their own they are nothing to live on. They lost in 2021, 2022 and 2023.
- **Funding is not in these numbers.** In the gold rush of early 2026 a gold long paid 0.25 R per trade on average. At the rates since June it would be about 0.05 R. The correction below counts it.
- **Leave out the closed hours.** The futures trade at weekends and on American holidays too, but hardly move then; the average candle shrinks and with it every stop. On the gold token PAXG the same rules made +0.07 R with the weekends and +0.16 R without (June 2021 to 2025). That is why the charts are OANDA's.
- Copper and gas are too new to judge. In their first nine months they lost.

*Two faults in the data, found after the first run. The source's clock was first read an hour wrong from March to November; repaired, the average went from +0.12 to +0.11 R. And the oil candles jump whenever the source changes to the next contract month; without those jumps it is +0.11 R again (+0.01 to +0.21), with +0.07 R on Brent and −0.04 R on US oil. The verdict is the same each time.*

#### Correction: gold and silver are optional

A check of [all costs together](research/experiments/what_is_left.py), a few hours later, found two gaps in this comparison:

- **The exam passed only without funding.** The stops on gold and silver are tight, so the positions are large, and funding is paid on the whole position. Take 0.005% every 8 hours for longs, about what gold has cost since July, and all four markets together make +0.07 R (−0.02 to +0.17). Take 0.01%, the average of 2026, and it is +0.03 R. Both mean [not proven](research/experiments/gold_funding.py). Gold and silver alone keep +0.14 or +0.09 R of their +0.19 R.
- **Nobody had looked at the six coins alone.** On futures prices, with CoinDCX's costs, funding and four looks a day:

| At 0.1% risk per trade, 2021 to 2026 | Per year | Deepest fall | 2026 |
| --- | --- | --- | --- |
| 2.3: eight coins | +7.3% | 7.1% | +1.6% |
| 2.4: six coins, gold and silver | +7.2% | 6.1% | +4.3% |
| **The six coins alone** | **+6.8%** | **4.9%** | **+2.8%** |

So the smaller fall came from leaving out ADA and LINK, not from gold and silver.

These six coins were picked in 2026, which flatters all three rows. [On the lists known at the time](research/experiments/which_list.py) the six largest coins made +4.1% a year alone and +3.5 to +3.8% with gold and silver, at the same deepest fall of 6%. With two, three, eight or ten coins, gold and silver changed the result by −0.4 to +1.4 points. The rule was written down before: they stay default markets only if they improve the six largest coins. They did not.

**What follows:** gold and silver keep their two rows in the script, and nobody has to trade them. Somebody with little time leaves them out first. That is a fifth fewer trades.

The same test shows **what fewer markets cost.** At the same deepest fall of 6%, the two largest coins made +5.0% a year, three +4.4%, six +4.1%, eight +7.6% and ten +6.1%. So two to six coins earned about a third less than eight or ten. That is the price of less work. The risk behind these numbers is also smaller than in the README's table: 0.17% per trade with three coins, not 0.3%.

### v2.5: only the ten largest coins

**Gap in 2.4:** nothing said which coins to follow. Every coin tested so far is a known name today, so the dead ones were missing and the choice could flatter the results.

**The warning:** [30 more coins](research/experiments/more_coins_2026.py), picked by their turnover in December 2024 and never looked at before, lost in 2026: −0.09 R per unit of risk (−0.24 to +0.06, 1,174 trades). Together with the 27 coins of the final test that makes −0.01 R. Sorted by size, places 1 to 8 made +0.24 R, 9 to 16 +0.18 R, 17 to 30 −0.08 R and 31 to 57 −0.12 R.

**The test:** for every year the 40 pairs that had [the largest turnover on Binance in the December before](research/experiments/by_turnover.py), also those that were taken off the exchange or collapsed since, 125 coins in all. Large coins count as better if places 1 to 10 beat places 21 to 40 in at least 6 of 8 years and over all years. That was written down before loading.

| Main, average per unit of risk | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | All years (90% range) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Places 1 to 10** | +0.47 | +0.68 | +0.56 | +0.22 | +0.34 | +0.33 | +0.34 | +0.24 | **+0.40 R** (+0.26 to +0.56) |
| Places 11 to 20 | +0.13 | +0.26 | +0.23 | +0.15 | +0.04 | −0.12 | +0.19 | +0.01 | +0.11 R (+0.02 to +0.21) |
| Places 21 to 40 | too few pairs | +0.33 | +0.41 | −0.02 | +0.08 | +0.16 | +0.17 | −0.05 | +0.16 R (+0.06 to +0.27) |
| Random entries with the trend, places 1 to 10 | +0.40 | +0.25 | +0.45 | 0.00 | +0.17 | +0.01 | +0.13 | +0.09 | +0.19 R |
| Account at 0.1% risk per trade, places 1 to 10 | +10.4% | +20.5% | +17.2% | +4.7% | +10.8% | +9.4% | +9.3% | +6.3% | +11.1% a year |

**Passed:** the ten largest coins were ahead in all seven years that can be compared, and made money in every one of the eight. Inside the ten there is no clear order (places 3 to 5 +0.19 R, 6 to 8 +0.48 R). Only Bitcoin and Ether stand out: +0.72 R, above zero in each year.

**For a futures trader** a quarter less is left. The same lists on [futures prices and with the funding that was really paid](research/experiments/turnover_futures.py), 2021 to 2026: +0.28 R (+0.11 to +0.45) instead of +0.37 R on spot prices, and +0.18 R instead of +0.24 R in 2026. Longs paid 0.05 R per trade in funding, shorts almost nothing.

**The script's six did better than the rest of the ten.** After funding they made +0.40 R in the years they were on the list, the other coins of the ten +0.10 R (−0.06 to +0.29). The six were picked in 2026, when it was known which coins had done well. In those years all ten together made +0.28 R. Plan with far less, and expect nothing special from a newcomer that takes the place of one of the six.

**Changed:** a rule for choosing coins. Follow only coins that were among the ten with the largest turnover in the last December, and look again once a year. [`python largest.py`](python/largest.py) lists them. The six coins of the script are on the list, so nothing changes in the script itself.

**Read it with care:** the choice of coins is free of hindsight here, the rules are not. They were made on 2020 to 2025 and partly on the same coins. Only 2026 is new to the rules, but it is the year that suggested the idea. So the number to plan with stays at +0.13 R before funding, about +0.08 R after funding and with a few looks a day, and it is meant for the ten largest coins only. On small coins plan with nothing. Before the final test it was promised that no version would be built from its results. The idea for this one did come from 2026; the signals and exits are untouched, and the rule was tested on the seven years before.

### Little time? Breakouts only

**Gap in 2.4:** two entries mean about five signals a week. Do both earn their keep? [Looked at](research/experiments/two_entries.py) once all exams were over:

| Average per unit of risk (trades) | Breakouts | Pullbacks | Both together | Breakouts only |
| --- | --- | --- | --- | --- |
| *Data the rules were made on* | | | | |
| 10 coins, 2020 to 2024 | +0.60 R (1,022) | +0.53 R (768) | +0.57 R | +0.67 R (1,164) |
| 10 coins, 2025 | +0.40 R (193) | +0.27 R (194) | +0.33 R | +0.38 R (231) |
| 7 other coins, 2020 to 2025 | +0.13 R (784) | +0.46 R (616) | +0.27 R | +0.16 R (927) |
| *Data they had never seen* | | | | |
| 10 new coins, 2020 to 2025 | +0.55 R (965) | +0.32 R (801) | +0.45 R | +0.59 R (1,116) |
| 27 coins, 2026 | +0.21 R (615) | −0.13 R (476) | +0.07 R | +0.18 R (687) |
| 7 coins, 2013 to 2017 | +1.35 R (326) | +0.22 R (213) | +0.91 R | +1.39 R (345) |
| Gold, silver, oil, 2009 to 2025 | +0.16 R (1,116) | +0.02 R (721) | +0.11 R | +0.19 R (1,240) |
| Gold, silver, Brent, 2026 | +1.49 R (32) | +0.18 R (35) | +0.77 R | +1.10 R (40) |

- **Pullbacks were weaker than breakouts on every set of new data.** On the data they were chosen on they looked as good. That is what fitting a rule to old prices looks like.
- Added up, the new sets made 1,220 R with both entries and 1,193 R with breakouts only, in 5,300 against 3,430 trades: **the same profit with a third less work.**
- On the account (2.4, 0.1% risk, 2018 to 2026): 163 instead of 257 trades a year, +9.0% instead of +10.6% a year, deepest fall 4.3% instead of 5.1%.
- **On [the ten largest coins](#v25-only-the-ten-largest-coins) of each year pullbacks did help:** +11.1% instead of +8.1% a year from 2019 to 2026, and +6.3% instead of +4.9% in 2026. So with large coins leaving them out costs about a quarter of the profit.

**So:** with little time, first leave out gold and silver, then [follow fewer coins](docs/GUIDE.md#main-in-a-few-looks-a-day). Whoever wants to keep all markets can switch off *P: deep pullback* in the script's settings, and use `--breakouts` with `today.py` and `alerts.py`. The live record follows both from now on (`v2.3` and `v2.3 breakouts`).

**Why it is not the default:** all this was seen after the tests were over, so it got [a clean one](research/experiments/fresh_markets.py): eight currency pairs and four stock indices, 2010 to 2025, loaded for this question only, marks written down before. The answer is open. Pullbacks made −0.03 R, breakouts +0.02 R, and the difference of 0.04 R could be chance (−0.05 to +0.13). On the side that test showed that the main edition earns nothing on currencies and stock indices.

---

## Scalp edition

Made for the 5m and 15m charts. Eleven families of short-term ideas were tested; one worked.

### s1.0: the one short-term edge

**The gap it fills:** v1 lost on 5m and 15m, and the main edition holds for days.

**The rule:** in a daily uptrend, when a coin has fallen at least one normal day's range (1.0 daily ATR) within 4 hours, buy. Get out 4 hours later, or at a stop 1.5 × the 1-hour ATR below.

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 14 | 66% | +0.27 R | +0.13 to +0.46 | 1.91 |
| 2020 to 2024, 10 coins | 26 | 61% | +0.31 R | +0.25 to +0.38 | 1.91 |
| 2025, the same 10 coins | 16 | 51% | +0.09 R | −0.07 to +0.26 | 1.20 |
| 2020 to 2025, 7 other coins | 18 | 56% | +0.25 R | +0.17 to +0.33 | 1.72 |

Why it works: forced selling pushes price too far, and it snaps back within an hour or two. **Still wrong:** thin in 2025, and on the 15m chart it lost there.

### s1.1: only the deep falls

**Changed:** the fall must be 1.25 daily ATRs instead of 1.0, and a mixed daily market is allowed, not only a full uptrend.

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 16 | 54% | +0.10 R | −0.11 to +0.37 | 1.24 |
| 2020 to 2024, 10 coins | 20 | 62% | +0.43 R | +0.31 to +0.54 | 2.26 |
| 2025, the same 10 coins | 11 | 48% | +0.28 R | +0.13 to +0.47 | 1.57 |
| 2020 to 2025, 7 other coins | 15 | 58% | +0.40 R | +0.29 to +0.51 | 2.07 |

**Still wrong:** nobody is told when to take profit, and somebody has to be there after 4 hours.

### s1.2: take-profits and weekends

**Changed:** half is sold when a quarter of the fall is won back, then the stop moves to the entry price; the rest is sold at three quarters. At weekends a fall of 0.75 is enough in a daily uptrend.

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 25 | 68% | +0.07 R | −0.07 to +0.22 | 1.23 |
| 2020 to 2024, 10 coins | 31 | 73% | +0.25 R | +0.20 to +0.31 | 2.00 |
| 2025, the same 10 coins | 19 | 66% | +0.16 R | +0.09 to +0.29 | 1.48 |
| 2020 to 2025, 7 other coins | 25 | 70% | +0.23 R | +0.17 to +0.29 | 1.84 |

A trade-off, not a better edge: more wins, less profit per trade. By rule 4 it would not have passed. **Still wrong:** weekend buys win often and earn little, and every trade gets the same risk.

### s1.3: risk by depth

**Changed:** falls smaller than 1.6 daily ATRs get half the normal risk.

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 25 | 68% | +0.05 R | −0.12 to +0.25 | 1.23 |
| 2020 to 2024, 10 coins | 31 | 73% | +0.33 R | +0.26 to +0.41 | 2.00 |
| 2025, the same 10 coins | 19 | 66% | +0.19 R | +0.11 to +0.29 | 1.48 |
| 2020 to 2025, 7 other coins | 25 | 70% | +0.30 R | +0.23 to +0.37 | 1.84 |

**Still wrong:** the idea "deeper falls pay more" held in 2020 to 2025 but not in 2018 to 2019, and the deepest falls are also the ones where orders are filled worst.

### s1.4: stricter in mixed markets

**Changed:** in a mixed daily market the fall must be 1.6 instead of 1.25, because falls between the two earned close to nothing on average.

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 20 | 68% | +0.04 R | −0.14 to +0.26 | 1.18 |
| 2020 to 2024, 10 coins | 28 | 75% | +0.35 R | +0.28 to +0.44 | 2.17 |
| 2025, the same 10 coins | 18 | 67% | +0.21 R | +0.10 to +0.32 | 1.59 |
| 2020 to 2025, 7 other coins | 22 | 70% | +0.32 R | +0.24 to +0.40 | 1.92 |

**Still wrong:** five versions in, the rules were getting more complicated without a provable gain, and an independent replay on 1-minute candles showed a bigger problem: a person who acts two minutes after the signal keeps only half of the take-profit version's result.

### s1.5: made for a person

> **This version failed its [final test](#the-locked-box) on 2026: −0.18 R per trade. Paper only.**

**Changed:** simpler. No weekend rule, the same risk on every trade, and "hold 4 hours" is the default exit again because it loses less when an order goes in late. What stays: 1.25 in a daily uptrend, 1.6 in a mixed market.

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 12 | 56% | +0.13 R | −0.11 to +0.46 | 1.31 |
| 2020 to 2024, 10 coins | 16 | 63% | +0.50 R | +0.39 to +0.62 | 2.55 |
| 2025, the same 10 coins | 10 | 49% | +0.36 R | +0.18 to +0.52 | 1.70 |
| 2020 to 2025, 7 other coins | 13 | 58% | +0.44 R | +0.32 to +0.56 | 2.20 |

With the option **Two take-profits**:

| Data | Trades a year per coin | Won | Average per unit of risk | 90% range | Profit factor |
| --- | --- | --- | --- | --- | --- |
| 2018 to 2019, 8 coins | 15 | 67% | +0.08 R | −0.11 to +0.31 | 1.24 |
| 2020 to 2024, 10 coins | 19 | 74% | +0.36 R | +0.29 to +0.44 | 2.54 |
| 2025, the same 10 coins | 11 | 60% | +0.24 R | +0.12 to +0.40 | 1.59 |
| 2020 to 2025, 7 other coins | 15 | 67% | +0.31 R | +0.23 to +0.39 | 2.04 |

Random buys in an uptrend with the same exits lose 0.04 to 0.11 R on all four groups.

**How late can you be?** Average per signal, on 1-minute candles:

| You buy | Hold 4 hours: 10 coins, 2020 to 2024 | Hold 4 hours: 7 other coins | Two take-profits: 10 coins | Two take-profits: 7 other coins |
| --- | --- | --- | --- | --- |
| At once | +0.50 R | +0.44 R | +0.37 R | +0.33 R |
| 1 minute late | +0.40 R | +0.41 R | +0.26 R | +0.28 R |
| 2 minutes late | +0.34 R | +0.44 R | +0.19 R | +0.25 R |
| 5 minutes late | +0.28 R | +0.40 R | +0.13 R | +0.19 R |

If stops are filled a quarter of the way down to the candle's low instead of at the stop price, "hold 4 hours" keeps +0.46 R and +0.41 R. On futures prices it is about the same as on spot.

### The scalp without hindsight

A rule that buys crashes profits most from knowing which coins survived. So [the same test as for main 2.5](research/experiments/scalp_by_turnover.py): for every year the 20 coins with the largest turnover of the December before, Luna and the others that died included, and stops filled a quarter of the way down to the candle's low.

| Scalp 1.5, average per trade | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Twenty largest coins (trades) | +0.06 R (227) | +0.33 R (371) | +0.49 R (446) | +0.27 R (66) | +0.35 R (208) | +0.47 R (234) | +0.18 R (128) | **−0.26 R** (100) |

2019 to 2025 together: +0.34 R (+0.25 to +0.44, 1,680 trades). So the old results were not a trick of the coins chosen: buying crashes worked in seven years in a row and stopped working in 2026 (−0.42 to −0.10). 

**What was missing in 2026 was the bounce itself.** [Average move of the price](research/experiments/scalp_path.py) after the signal, in units of the stop distance, every week counted once:

| After | 5 minutes | 15 minutes | 1 hour | 4 hours | 1 day | 2 days |
| --- | --- | --- | --- | --- | --- | --- |
| 2019 to 2025, weakest and strongest year | +0.14 to +0.29 | +0.30 to +0.46 | +0.30 to +0.74 | +0.27 to +0.86 | +0.33 to +1.31 | +0.52 to +1.20 |
| 2026 | −0.04 | −0.02 | +0.02 | −0.09 | −0.11 | −0.17 |

So no faster entry and no other exit would have saved the scalp. Something that had held for seven years was gone, from the first five minutes on. That looks more like the end than like a pause, but 100 trades in one falling year cannot prove it. The condition for its return stays as it is.

### Round 4: looking for a better scalp

**Gap:** scalp 1.5 failed on 2026, and short trades on coins die of the fee. Gold, silver and oil cost a fifth to trade on CoinDCX, and their sessions open at fixed hours, which would suit somebody with a few short looks a day.

**The test:** [`metals_lab.py`](research/metals_lab.py) fixed data, costs and marks before the first idea. Candles up to 2018 to build on, 2019 to 2022 for one check run per finalist, 2023 to November 2026 for a last test. Four families of ideas, 2,263 variants, five finalists:

| Family | Variants | Finalist | Up to 2018 | Check, 2019 to 2022 |
| --- | --- | --- | --- | --- |
| Breakouts at fixed hours | 1,406 | [Gold, silver:](research/experiments/metals_sessions_final.py) after a quiet day, orders at the ten-day high and low in the morning, everything closed in the evening | +0.16 R (t 3.6) | +0.09 R (t 1.2): missed |
| Going with a move | 293 | [All four:](research/experiments/metals_momentum.py) orders at the edges of a narrow ten-day range, out a day later | +0.21 R (t 3.8) | +0.07 R (t 1.0): missed |
| | | [All four:](research/experiments/metals_momentum.py) on a big day, go with it in the last hour before the settlement | +0.26 R (t 3.5) | +0.01 R (t 0.1): missed |
| Going against a move | 270 | [None](research/experiments/metals_reversion.py) | | |
| Fixed times | 294 | [Gold:](research/experiments/metals_clock.py) sell at the London open while below the 20-day mean, out at the afternoon fix | +0.11 R (t 3.1) | −0.12 R (t −2.4): failed |
| | | [Gold, silver:](research/experiments/metals_clock.py) the same after a day that rose | +0.10 R (t 3.4) | −0.05 R (t −1.3): failed |

**Result: nothing passed, so there is no new scalp.** The mark for the check was t 1.65. The last part of the data was not opened.

**What it teaches**

- After 2,263 tries the best ones look good by luck alone. Every finalist lost half of its result or more on new data. Keep that in mind when somebody shows you one great backtest.
- Gold really did fall from the London open to the afternoon fix, year after year until 2018. Since then it no longer does.
- Breakouts pay more the longer the range is: nothing on hours, a little on ten days, most on twenty. That is what the main edition already does.

*A few minutes of the variant log were lost by mistake (26 December, 11:03 to 11:07). The numbers of variants come from the scripts' own printouts.*

---

## What the reviews found

Before the final versions were frozen, four independent reviews tried to break them.

| Review | Result | What was fixed |
| --- | --- | --- |
| Rebuild from the written rules alone | Every trade of all four lists reproduced, to the last digit | Unclear sentences in [`docs/RULES.md`](docs/RULES.md) |
| Look-ahead, outages, fills on 1-minute and 1-second candles | No use of future data; outages do not matter; the scalp needs speed; stops did not hold on 10 October 2025 | Default exit, warnings, late-entry table |
| Statistics | The scalp edge is not a product of searching (chance about 0.3%); the main edition is mostly trend following; tables here overstate the future | The "plan with" numbers, much lower default risk, honest labels, repaired yearly rates |
| TradingView behaviour | The scalp watchlist missed 29% of the buys, the ones that earned the most; the dashboard would have been empty until the first live candle closed; exit alerts would have been lost | Both watchlists rebuilt (they now announce every engine trade and nothing else), dashboard, alerts, position size in every alert |

Four more came after the rules were frozen:

| Review | Worst finding | Now |
| --- | --- | --- |
| A new reader follows the documentation from a fresh copy (25 points) | The install line failed, a position size was missing | Fixed |
| An attempt to break the alert program (12 points) | Open trades were dropped after a restart with other coins | Fixed |
| A second new reader, after the final test (25 points) | A trade shows its size for 12 hours, so somebody who looks four times a day could buy it twice | Guide rewritten, the scalp moved to [its own page](docs/SCALP.md) |
| A last look at script and programs before use (9 points) | With a small *Initial capital* TradingView would round the test trades down to nothing and the chart's own signals would have been wrong. A short that the rules were just closing was still offered for joining | The script counts with 10 million, sizes are in %. The row says *close it now*. The to-do list puts closing first, and `alerts.py` takes over trades that are already running when it starts |

The final Pine scripts were then compared with the Python engine again, trade by trade: about 2,000 trades on ten coins, all the same except a few from 2020, when DOGE and SOL cost so little that one price step mattered.

## After the rules were frozen

Changes that leave every signal and exit as it was:

| Gap | Change |
| --- | --- |
| The default risk of 0.25% did not fit the eight coins of the watchlist | Defaults are now 0.1% (main) and 0.2% (scalp), as in the [risk table](README.md#how-much-to-risk) |
| Plus and minus signs relied on a number format TradingView does not document | The scripts write the sign themselves |
| The main watchlist said "mixed" where the rows above said "mostly up" | Same words everywhere |
| Without a paid TradingView plan there are no alerts at all | [`python/alerts.py`](python/alerts.py) sends the same alerts to a Mac or to Telegram |
| Ten coins give more main signals than a person can handle | A limit of three open trades, first come first served, did better in all four test groups before 2026: +0.57, +0.40, +0.31 and +0.58 R per trade instead of +0.49, +0.28, +0.25 and +0.49 R (2020 to 2024, 2025, 7 other coins, 2018 to 2019). **It did not hold up in the final test** (−0.03 instead of +0.13 R), so it is only an option in `alerts.py`, not advice |
| The dashboards said BUY NOW, but not how much, and not how old a running trade was. Position sizes in the alerts were rounded to whole percent | Stop and size stand next to every BUY and SELL. A main trade shows its size as long as it can still be joined |
| On a free plan a 5-minute chart holds 17 days, so the main script forgets longer trades there | The guide puts the main script on the 1-hour chart. Six of 2,165 trades ran longer than 17 days and made a fifth of the whole profit |
| Two coins that fire on the same candle might have sent only one alert | The scripts use the alert mode that is documented to send every one. Found by running the real scripts on live-like candles, with five coins firing at once |
| Signals came from spot charts, the trades go to a futures exchange | The watchlists and Python tools use Binance futures prices. CoinDCX futures candles are identical to them (five coins, one week). On futures prices the main edition made +0.35 R instead of +0.39 R per trade, +0.32 R after funding |
| Working out sizes, stops and exits takes time at every look | [`python/today.py`](python/today.py) prints the to-do list with quantities CoinDCX accepts |
| Nobody sits at the chart all day | Tested for somebody who looks at the main script 1 to 5 times a day, joins what is up to 12 hours old and moves the stops then: four looks kept about 90% of the profit (+0.52 instead of +0.57 R, +0.29 instead of +0.33 R, +0.25 instead of +0.27 R, +0.45 instead of +0.48 R). The dashboard shows sizes for 12 hours, and the guide has the [routine](docs/GUIDE.md#main-in-a-few-looks-a-day) |
| And on days off? | With every cost paid, [four looks on all seven days](research/experiments/what_is_left.py) made 7.5% a year on the script's eight markets, without Sundays 7.5%, without weekends 6.9% with a smaller fall, without Wednesdays and Thursdays 4.4% |
| Every cost had been tested on its own, never all together | [Everything at once](research/experiments/what_is_left.py) for a CoinDCX trader with four looks a day: the script's eight markets kept 80% of the ideal result from 2021 to 2026, +0.32 instead of +0.40 R. In the weaker years it took 0.03 R per trade (2022), 0.10 R (2023) and nothing (2026). So about 0.05 R comes off the number to plan with |
| The tests trigger a stop when the chart's price touches it. Does CoinDCX do the same? | Yes: coin futures use the [last traded price](https://support.coindcx.com/articles/order-placing-active-positions/how-can-i-set-take-profit-tp-and-stop-loss-sl-for-my-position/6a621a631916c514c708928d). **Corrected:** this row and the guide first said mark price. That is the rule for CoinDCX's *Global Futures* (foreign shares), read on the wrong help page. The [test](research/experiments/mark_price.py) made for it (+0.48 instead of +0.44 R per trade with the mark price) does not apply; the number to plan with never used it |
| The risk table did not fit an account of about $100 | CoinDCX's [smallest orders](research/experiments/small_account.py) rule out BTC and ETH there, and at 0.3% only 1 short in 6 on SOL, BNB and XRP is large enough. The README now has a table by account size: 0.5% below $250 |
| Exit alerts read like news ("trade closed") and could be overlooked | They now say what to do: "4 hours are over: sell now" |
| The scalp needs quick hands, but its alert came without warning | A GET READY alert when a fall is three quarters done. It announces 7 in 10 buys, typically 15 minutes ahead; 4 in 10 warnings are followed by a buy within 4 hours |
| Some want more scalps than 10 to 20 a year per coin | Setting the trigger to 1.0 instead of 1.25 gives about 70% more. Each earned +0.19, +0.35, +0.14 and +0.30 R instead of +0.13, +0.50, +0.36 and +0.44 R (2018 to 2019, 2020 to 2024, 2025, 7 other coins). At 0.8 nothing was left in 2025. The default stays 1.25 |
| A person who followed the documentation from a fresh copy got stuck at the install line and was told to ignore messages that close a trade | Guide rewritten: messages and what to do, words, install steps, the worst day |
| There was no way to tell whether a script on tradingview.com shows the right numbers | [`python/now.py`](python/now.py) prints what both dashboards should show at this moment |
| Nobody had seen the dashboards filled with eight real coins | Both scripts were run whole in the local Pine runtime; the pictures are in the [guide](docs/GUIDE.md) |

## Tried and rejected

About 3,600 variants were run on discovery data and 500 on the two checks, plus about a dozen side studies that were not logged line by line. Results are after costs, average per trade.

| Idea | Result |
| --- | --- |
| Making the smart-money setups work: sweep depth, volume, gap size, order blocks, session, which level was swept | No qualifier separates good from bad setups |
| Refitting the weights of the 18 pointers, or a new score as entry filter | No better than random entries with the trend |
| Machine learning (boosted trees, ridge) on up to 57 readings | Picks crashes no better than the plain size of the fall |
| Leaving a trade when a trend score turns, instead of a trailing stop | Best of all on discovery, worse on both checks |
| Tight trailing stops, break-even stops, fixed targets for trend trades | All earn less; the few big winners pay for everything |
| A smaller position when a late join is further from its stop, or leaving such trades out | Worst losses shrink from 3 to 4 R to little more than 1 R, but the average falls too, for example +0.45 instead of +0.52 R (2020 to 2024) and +0.05 instead of +0.09 R (2026). Trades that have already run are the better ones |
| Wider trailing stops (12, 16 or 20 ATR instead of 8) and longer ranges (30 to 60 days) for the main edition | [More per trade](research/experiments/wider_trail.py), for example +0.33 instead of +0.18 R for breakouts in 2026, but the falls grow faster: on the default account the yearly profit for each unit of deepest fall drops from 2.1 to 1.4 |
| [Scalping only while Bitcoin is above its 200-day average](research/experiments/scalp_regime.py) | The trades it leaves out earned nothing on any set of data (208 trades, −0.11 R on average), so it would be a small gain. But it does not save the scalp: 2026 was lost above the average as well (−0.21 R), and on the ten largest coins too (−0.28 R) |
| Following breakouts or strong candles on 5m and 15m | Loses at every level of volatility |
| Short scalps: selling rebounds, failed rallies, spikes, range breaks (71 versions) | Average −0.07 R; six were slightly positive, none convincingly |
| Scalps in a full daily downtrend | Good on some coins, nothing in 2025, carried by a few weeks. Off by default |
| Opening-range breakouts (Asia, London, New York), day's average price, "noise area" | −0.02 to −0.08 R |
| Buying strong weekdays at 21:00 UTC | +0.10 R on discovery, −0.04 R in 2025 |
| Limit orders to save fees | The orders that never fill are the best trades; slightly worse than market orders |
| Fading candle shapes, RSI, Bollinger bands, sweeps of the previous day | No edge unless price has also crashed |
| Following Bitcoin's moves in other coins; hour of the day | At most 0.03% and 0.06% per trade against a cost of 0.14% |
| Waiting for a volatility squeeze, ADX, weekday or session filters for trend trades | Do nothing, or help in one half of the data only |
| Filtering crashes by what the rest of the market does | No better than asking for a deeper fall |
| The gap between futures and spot price as a sign of forced selling | Picks crashes no better than asking for a deeper fall |
| Open interest, 2020 to 2025 (195 versions): crash buys after it drops, the same in a full downtrend, fading squeezes, trading against sharp drops, breakouts while it rises | Crash buys: no better than a deeper fall. Downtrend: +0.25 R up to 2024, then −0.3 to −0.6 R in 2025. The rest does not pay its costs |
| Trading against the crowd: long when Binance's long/short account ratio is at a 30-day low, short at a 30-day high, for 24 hours | Positive everywhere before 2026, but small: +0.12 R on discovery, +0.05 and +0.04 R on the checks. In the final test −0.02 R |
| The Coinbase premium (US demand) as a filter or trigger | Real information about the next 4 hours, but no larger than the costs: +0.12 R up to 2024, −0.04 R in 2025. As a filter for crash buys worse than a deeper fall |
| Implied volatility (Deribit's DVOL) as a filter or trigger | Nothing for crash buys or trend trades. Buying at its 30-day high for 24 hours beats random entries, but not the same buy at a high of the ordinary ATR. In full downtrends it made +0.33, +0.16 and +0.27 R (discovery, 2025, 7 other coins) from few separate episodes. In the final test −0.19 R |
| Trend trades only when Bitcoin's own trend agrees | Better on discovery, nothing on the other coins |
| Breakouts only from calm markets | Better on both checks, but a third less profit on discovery. In the final test −0.08 R instead of +0.07 R |
| A 30- or 40-day breakout range instead of 20 days | Same quality, fewer trades |
| Orders left at the exchange to open a trade, at the prices the main script shows, instead of joining at the looks | [More profit, but deeper falls](research/experiments/marks_main.py): +8.8% instead of +6.8% a year on the six coins, with a deepest fall of 6.3% instead of 4.9% and 60% more trades. The limit set beforehand was 5.9%. For the same fall it is no better. (The first run had an error that made it look worse, +7.8%; an independent check found it) |
| A take-profit at 2, 3 or 5 times the risk for the main edition | [+1.1, +2.2 and +3.7% a year](research/experiments/marks_main.py) instead of +6.8%. If the script closes at the target as well and is free for the next signal, +2.6, +3.3 and +5.0% |
| Buying only the strongest coins and selling only the weakest, ranked over 7, 30 or 90 days | +0.12, −0.14 and +0.18 R difference, all within chance |
| Leaving out longs while funding is above its normal 0.01% per 8 hours | It [looked](research/experiments/high_funding.py) excellent on the ten largest coins: −0.07 R for those longs, +0.48 R for the others. The [test on places 11 to 40](research/experiments/funding_filter.py), written down first, showed the opposite: +0.20 and +0.08 R. The pattern was chance |
| Scalp with buy orders placed in advance (limit 0.75 to 2 daily ATRs lower, stop and target attached, four looks a day; 80 settings) | The best neighbourhood made +0.2 R with t just under 3 in 2020 to 2024, but about nothing in 2025 and +0.05 to +0.09 R on the seven other coins. Most of the edge is in buying after the fall, not in catching it |
| Scalp by phone alert: 5 minutes late, only from 07:00 to 23:00 in India, at most three at once | +0.14, +0.06 and +0.08 R (2020 to 2024, 2025, 2018 to 2019) instead of +0.50, +0.42 and +0.18 R. It needs a program that places the orders |
| Buying dips at one of four looks a day and holding them for 12 to 48 hours (54 settings) | No group of settings reaches the mark; most make 0 to +0.1 R |
| Adding to winning trades | The additions earn as much as first entries, but the falls grow by the same factor. No better than a higher risk per trade |

## Known limits

- **Not run on tradingview.com yet.** Adding a script to a chart needs a login. Both scripts passed TradingView's own compiler on 26 December 2026 and match the engine in a local Pine runtime, and the averages and ATRs they are built from agreed with TradingView's own numbers that day. The two programs that asked TradingView for this were taken out again: its [terms](https://www.tradingview.com/policies/) do not allow programs to read it. The [five-minute check](docs/GUIDE.md#five-minute-check) covers the rest.
- **A stop is not a guaranteed price.** On 10 October 2025 some coins fell 40 to 60% below their stops within one 5-minute candle. The tables count 1 R for each; the real loss could have been many times that.
- **All coins crash together.** That day, ten coins hit 25 scalp stops in 25 minutes. The risk per trade must be small when several coins are followed; see the [risk table](README.md#how-much-to-risk).
- **The main edition lives on a few trades.** About 1 trade in 35 makes the whole profit. Picking signals by feeling or closing winners early is likely to turn it into a loss. With eight coins the longest losing run was 15 to 26 trades in every year from 2020 to 2025.
- **2025 and 2026 alone prove nothing for the main edition:** both ranges include zero.
- **Taxes are not included.** A tax of 30% on every winning trade without subtracting the losing ones, as in India for spot crypto, turns the careful estimate for the main edition into about −0.09 R before funding and −0.12 R after it.
- **Survivors only,** except in the tests [by turnover](#v25-only-the-ten-largest-coins): the other tests used coins that still exist.
- **It is made for the largest coins.** On gold and silver it is [not proven once funding is paid](#correction-gold-and-silver-are-optional), on oil it earned next to nothing, and on [currencies and stock indices](research/experiments/fresh_markets.py) nothing at all.
