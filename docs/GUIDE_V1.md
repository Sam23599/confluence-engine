# Guide to version 1

> **Kept for reference only.** Version 1 loses money: tested later on ten coins from 2020 to 2024 it made −0.14 R per trade, no better than random entries. What was wrong with it is in [VERSIONS.md](../VERSIONS.md#v10-the-starting-point). The current scripts have [their own guide](GUIDE.md). The text below is as it was written for version 1.

Confluence Engine turns popular smart-money setups and momentum indicators into one score from −100 to +100, and from that score into a clear call: buy, sell or no trade, with an entry, a stop loss and two targets. Tested on 15-minute BTC, ETH and SOL from January 2022 to November 2026, it came out roughly break-even after trading costs. The score does rank trades — better scores won more often — but it does not predict the market closely.

This guide explains every strategy and indicator in the engine, what each means, how the Pine Script v6 strategy works, what it shows on a TradingView chart, and how accurate it was. Setup is in the [last section](#setting-it-up-and-its-limits).

**Contents**

1. [At a glance](#at-a-glance)
2. [Key terms](#key-terms)
3. [The four strategies](#the-four-strategies)
4. [The 18 indicators](#the-18-indicators)
5. [How the script decides and manages a trade](#how-the-script-decides-and-manages-a-trade)
6. [What you will see on TradingView](#what-you-will-see-on-tradingview)
7. [How accurate it was](#how-accurate-it-was)
8. [Setting it up and its limits](#setting-it-up-and-its-limits)

## At a glance

![How one trade decision is made, checked at every 15-minute candle close](images/decision-flow.png)

Most candles stop at the first question: no setup has completed. Of the setups that do complete, most fail the score of 55, which is why the default setting averages about 14 trades a year per symbol.

## Key terms

The setups come from "smart money" trading. Its core idea: large players need many orders to fill, so they push price into areas where stop orders cluster, fill there, then move price the other way.

| Term | What it means |
| --- | --- |
| Liquidity | A price where many stop orders wait: just above a swing high, just below a swing low, the previous day's high and low, a session's high and low. |
| Liquidity sweep | Price pokes past such a level, triggers those stops, then closes back inside within 2 candles. Read as a trap before a reversal. |
| Swing high / low | A candle whose high (or low) is the most extreme of the 3 candles either side of it. |
| Break of structure (BOS) | A candle closes beyond the last swing high (or low). It shows the market has changed direction or is continuing. |
| Fair value gap (FVG) | A gap across 3 candles: the first candle's high is below the third candle's low (or the reverse). Price moved through that zone too fast and often returns to it. |
| Inverse FVG | An FVG that price closes straight back through. It flips role: a zone that pushed price down now supports it. |
| Order block | The last candle of the opposite colour before a strong move that breaks structure. It counts as valid only if it took the previous candle's low (or high) and the move left an FVG. |
| Premium / discount | The upper half / lower half of the recent range. Buy in discount, sell in premium. |
| Opening range | The high and low of the first 15 minutes after 09:30 New York time. |
| Power of 3 | A 4-hour candle often opens, fakes one way, then runs the other. Buy below its open in an uptrend, sell above it in a downtrend. |
| ATR | Average true range: the typical size of one candle. Distances such as stops are measured in ATRs so they suit any market. |
| R | The amount risked on one trade. A +2 R trade made twice what it risked; −1 R is a full stop-out. |
| Confluence | Several independent signals agreeing on the same trade. |

## The four strategies

A trade can only start from one of these four setups. Each is a widely taught strategy; the engine then scores it before deciding. Short trades are the exact mirror of the long rules below.

| Setup | What it looks for (long) | What it means | Entry | Stop loss |
| --- | --- | --- | --- | --- |
| **A. Sweep, break, FVG** | Price sweeps a liquidity level below, then a candle closes above the last swing high, and the move leaves a fair value gap | Stops were taken, a large buyer stepped in, and the gap marks where they bought | Limit order at the middle of the FVG, live for 24 candles (6 hours) | 0.15 ATR below the lowest point of the sweep |
| **D. Sweep, inverse FVG** | After a sweep, price closes back up through the most recent bearish FVG | The push down has failed: nothing is more bullish than a failed bearish move | Market order at the next candle's open | 0.15 ATR below the lowest point of the sweep |
| **B. MACD + EMA 188 pullback** | Price is above the 188 EMA and dips to within 0.5 ATR of it. MACD then crosses above its signal line while both are still below zero, RVGI agrees, and the 4H trend is strong | A dip in an uptrend where momentum has just turned back up | Market order at the next candle's open | 0.1 ATR below the pullback low or the 188 EMA, whichever is lower |
| **C. Opening range breakout** | A 15-minute candle closes above the opening range. Between 09:45 and 11:30 New York, price dips back to the range high and closes above it again | The opening auction was won by buyers, and the retest confirms the level now holds | Market order at the next candle's open | 0.1 ATR below the retest candle |

The levels a sweep can take, from strongest to weakest: the previous day's high and low and the opening range; the Asia session (19:00–24:00 New York) and London session (02:00–05:00 New York) highs and lows; 15-minute swing points; 1-hour swing points.

Three more rules were built and tested but left out because they did worse: an OTE entry at the 0.618 Fibonacci level, entering an inverse FVG on its first retest, and a stricter break-of-structure rule that waits for a close back through the highest-closing candle of the leg. They remain in `python/engine.py` as switches, off by default.

## The 18 indicators

Every setup is scored by 18 pointers. Each reads from −1 (against the trade) to +1 (supports it); multiplied by its weight and added up, they give a score from −100 to +100. A trade needs 55 or more by default. Readings below are for a long trade; shorts are mirrored.

| # | Pointer | What it is | What it tells the engine | Weight |
| --- | --- | --- | --- | --- |
| 1 | 4H trend | Price vs the 188 EMA, 21 EMA vs 50 EMA, and the MACD histogram on the 4-hour chart, scaled by ADX (trend strength, 0–100) | +1 when the bigger picture points the same way and the trend is strong | 10 |
| 2 | 1H trend | The same EMA and MACD checks on the 1-hour chart | The strongest single pointer in testing | 14 |
| 3 | Daily bias | Yesterday closed above the high of the day before (bullish) or below its low (bearish) | +1, 0 or −1 | 4 |
| 4 | Liquidity sweep | Which level the sweep took | 1.0 for the previous day or opening range, 0.7 for a session, 0.5 for a 15m swing, 0.4 for a 1H swing | 10 |
| 5 | FVG / order block | The size of the gap, and whether a valid order block sits behind it | A gap of 0.8 ATR or more scores the first 60%, a valid order block adds 40% | 8 |
| 6 | Fibonacci golden zone | How far back into the move the entry sits | Full score at 50–79%, half at 38–50% or 79–90% | 4 |
| 7 | Premium / discount | Where the entry sits in the range of the last 30 four-hour candles | +1 at the bottom of the range, −1 at the top | 4 |
| 8 | MACD (12, 26, 9) | The gap between a 12 and a 26 EMA, and that gap's 9 EMA (the signal line) | +1 when the histogram is positive and rising, −1 when negative and falling | 4 |
| 9 | RVGI (10) | Where candles close within their range: in strong up moves they close near the top | +1 when RVGI is above its signal line | 4 |
| 10 | EMA 7 / 21 | A fast and a slow moving average | +1 when the 7 is above the 21 and price is above the 21 | 4 |
| 11 | PVT | Price-volume trend: a running total of volume times the % price change | +1 when it is above its 21 EMA: money is flowing in | 4 |
| 12 | RSI (14) | Momentum on a 0–100 scale | Read as momentum: +1 at RSI 70, −1 at 30. In testing, using it as overbought/oversold made results worse | 6 |
| 13 | Volume | This candle's volume against its 20-candle average | +1 at twice the average, negative below average | 4 |
| 14 | DPO (20) | Detrended price oscillator: price minus an older average, which strips out the trend and leaves short cycles | +1 when price is stretched downward, a likely bounce | 3 |
| 15 | Bollinger %B (20, 2) | Where price sits between the Bollinger Bands | +1 at the lower band, −1 at the upper band | 3 |
| 16 | Power of 3 | Price against the current 4-hour candle's open | +1 when buying below the open | 4 |
| 17 | Opening range side | Which side of the 09:30 opening range price last broke | +1 if it broke upward | 4 |
| 18 | New York morning | Whether the signal falls between 09:30 and 11:00 New York time | 1 inside the window, 0 outside | 6 |

The weights started as a judgement call and were adjusted once using 2022–2024 data only. Most pointers made no clear difference on their own; the 1H trend, RSI momentum, the sweep level and the New York morning mattered most.

## How the script decides and manages a trade

The script checks everything once per closed 15-minute candle, for longs and shorts at the same time, and holds at most one order or position.

1. **Context.** It reads the 4-hour and 1-hour trends, yesterday's high and low, the Asia, London and opening-range levels, and all indicators. Higher-timeframe values come only from candles that have already closed, so signals never repaint.
2. **Setup.** It tracks each setup's stage: no sweep yet, swept and waiting for a break, broke structure with a zone set. When a setup completes, it builds the trade plan.
3. **Score.** The 18 pointers are scored for that plan.
4. **Filters.** The trade is placed only if all of these hold:
    - the score is 55 or more
    - volatility is not dead: Bollinger width is above the bottom 15% of the last 200 candles
    - the stop is between 0.4 and 3 ATR away
    - trading costs are no more than 35% of the amount risked
    - no other order or position is open
5. **Order.** Setup A rests a limit order in the gap for 24 candles. The others enter at the next candle's open.
6. **Exits.**
    - Stop loss: fixed where the setup put it.
    - TP1: at 2 R, closing half the position.
    - TP2: the nearest opposite liquidity level at least 3 R away, capped at 5 R. If there is none, 3 R.
    - Time stop: after 96 candles (24 hours).
7. **Size.** The position is sized so that a stop-out loses 1% of the account, capped at 5× leverage.
8. **Alert.** Each new trade fires one alert, for example: `BTCUSDT SHORT A sweep+BOS+FVG | score 62.9 | entry 60233.58 | SL 60832.11 | TP1 59036.50 | TP2 58437.96`. In TradingView, create an alert on the script and choose "alert() function calls only".

Two options are off by default because they did not help in testing: requiring the 4H trend to agree (it still counts through the score) and moving the stop to break-even after TP1.

## What you will see on TradingView

Once added, the script marks sweeps and structure breaks as they happen, draws each trade's plan on the chart, and keeps a dashboard in the top-right corner. The picture below shows a BTC short from 29 June 2026, at the moment it was signalled.

![Mock-up of the Confluence Engine on a 15-minute BTCUSDT chart: a short signal with entry, stop loss, TP1 and TP2 lines, the fair value gap box, sweep and structure-break markers, and the pointer dashboard](images/chart-mockup.png)

This is a mock-up drawn from the backtest engine's own values, not a TradingView screenshot. That order filled at 17:00 UTC and reached TP2 the next day: +2.5 R before costs. It was one of 13 trades the default settings took on BTC in 2026; 7 of those 13 were stopped out.

| On the chart | What it means |
| --- | --- |
| Thin orange line / thick blue line | EMA 21 / EMA 188 |
| Grey step lines | The previous day's high and low |
| Purple lines | The opening range high and low, shown from 09:30 to 16:00 New York |
| Small triangle above or below a candle | Liquidity was swept there: ▼ above a high, ▲ below a low |
| Dot | A break of structure |
| Label such as "SHORT A 63" | A trade was placed: direction, setup letter, setup score |
| Shaded box | The fair value gap the limit order waits in, for 24 candles |
| Grey line | Entry: dashed for a waiting limit order, solid for a market entry |
| Red line / thin green / thick green | Stop loss / TP1 / TP2, each priced at its right end |

The dashboard:

- **Pointer rows** show each of the 18 readings on the current candle, for a long and for a short. Green supports that direction, red is against it, and a stronger shade means a stronger reading.
- **SCORE** is the weighted total for each direction on the current candle. A setup's own score (63 in the picture) differs because it is measured at the planned entry price, which changes the Fibonacci, premium/discount and power-of-3 readings.
- **Setup stage** says where each direction stands: no sweep, swept and waiting for a break, or broke structure with a zone set.
- **The coloured verdict row** reads IN LONG or IN SHORT, BUY or SELL LIMIT ARMED, LONG or SHORT BIAS (wait for a trigger), or NO TRADE (confluence below threshold).
- **Entry, Stop loss, TP1 and TP2** give the live plan's prices, with the targets in multiples of the risk.

The **Strategy Tester** tab under the chart shows TradingView's own backtest of the script on the chart's history: net profit, every trade, win rate and drawdown.

## How accurate it was

On 2025–2026 data it had never seen, the default setting won 41% of its 78 trades and lost 0.07 R per trade after costs: close to break-even. Random entries with the same exits lost 0.18 R per trade.

How it was tested: Binance 15-minute candles for BTC, ETH and SOL, January 2022 to November 2026, with a cost of 0.14% per round trip. Signals are read at the candle close and filled from the next candle. When a stop and a target fall inside the same candle, the stop is assumed to hit first. All settings were chosen on 2022–2024 only, then frozen and run on 2025–2026.

| Setting | Period | Trades | Win rate | Avg before costs | Avg after costs | Profit factor |
| --- | --- | --- | --- | --- | --- | --- |
| Default (score 55+) | 2022–2024, used to design it | 151 | 39.7% | +0.21 R | +0.05 R | 1.08 |
| Default (score 55+) | 2025–2026, unseen | 78 | 41.0% | +0.11 R | −0.07 R | 0.89 |
| Score 35+ | 2022–2024, used to design it | 1,255 | 38.2% | +0.13 R | −0.03 R | 0.95 |
| Score 35+ | 2025–2026, unseen | 796 | 35.8% | +0.08 R | −0.09 R | 0.88 |
| Random entries, same exits | 2025–2026 | 9,804 | 34.3% | 0.00 R | −0.18 R | 0.76 |

Win rate alone misleads here. With targets at 2–3 R, a 34% win rate already breaks even before costs. Profit factor is the money won divided by the money lost; above 1 is profitable.

![Average result per setup before costs by confluence score, in R. Only the top band beat the average cost of 0.17 R, and only on the design data](images/score-vs-result.png)

The score does sort trades: the higher the band, the better the average, on both periods. But costs average 0.17 R a trade, and only the top band cleared that, on the design data.

![Running total of results after costs by month for the default setting. It ended 2.4 R up after 229 trades, having peaked at +17.6 R in September 2022](images/running-total.png)

Nearly all the gain came in mid-2022. Since then the default setting has drifted sideways to down, including the unseen period.

Costs decide the result. On the unseen data the default setting made +0.15 R per trade with no costs, +0.05 R at 0.07% per round trip, and −0.07 R at 0.14%. Each setup taken on its own, with no score filter, won 34–37% of the time, about the same as random entries.

### Tested but not adopted

Three more rules were tested on 2022–2024 only. A change was to be kept only if it improved the result per trade at both score thresholds (55 and 35). None did.

| Rule | Every setup, before costs | After costs | Compared with |
| --- | --- | --- | --- |
| **E:** limit at the 0.618 retracement of the impulse leg while the 0.618–0.786 band overlaps the FVG; stop just past 0.786 | −0.02 R (866 trades) | −0.25 R | Setup A: +0.09 R / −0.09 R |
| **F:** buy the first retest of an inverse FVG | −0.03 R (2,057 trades) | −0.26 R | Setup D: +0.01 R / −0.15 R |
| Swing highs count only after a close below the low of the highest-closing bullish candle in the leg | Setup A fell from +0.09 R to +0.01 R | | |

They remain in `python/engine.py` as switches, off by default: `useE`, `useF`, `structure="close"`. They are not in the Pine script.

## Setting it up and its limits

The script is [`pine/confluence_engine.pine`](../pine/confluence_engine.pine). It needs a free TradingView account to add to a chart.

1. Open a 15-minute chart. It was tested on BINANCE:BTCUSDT, ETHUSDT and SOLUSDT.
2. Open the Pine Editor, paste the script, and click **Add to chart**.
3. In the script's **Properties**, set commission to your real cost per order (default 0.07%), and set the input **Round-trip cost %** to twice that.
4. Open the **Strategy Tester** tab for TradingView's own backtest of the script.
5. To get alerts: create an alert, choose Confluence Engine as the condition and **alert() function calls only**.

| Setting | Default | What it changes |
| --- | --- | --- |
| Minimum confluence score | 55 | Lower means more trades: 35 gives about 140 a year per symbol instead of 14 |
| Round-trip cost % | 0.14 | Your fees plus slippage; trades whose cost is over 35% of the risk are skipped |
| Risk per trade | 1% | What one stop-out costs the account |
| Setups A, D, B, C | All on | Switch any setup off |
| Pointer weights | As in the indicator table | How much each pointer counts |
| TP1 at / close at TP1 | 2 R / 50% | The first target and how much it closes |
| Require 4H trend agreement | Off | Makes the 4H trend a hard rule instead of a score input |
| Session time zone | America/New_York | Times of the opening range and the morning window |

Limits:

- Only the Python version was backtested, on Binance crypto, on the 15-minute chart. Forex, indices, stocks and other timeframes are untested.
- The Pine script compiles with no errors or warnings under TradingView's v6 compiler. It has not yet been run on a chart, and its trades have not been matched one by one against the Python version. [`python/trades_BTCUSDT_recent.csv`](../python/trades_BTCUSDT_recent.csv) lists recent Python trades at score 35 to compare against.
- TradingView's Strategy Tester has less 15-minute history and fills orders inside a candle differently, so its numbers will not match exactly.
- The opening range setup was built for markets with an opening bell. On 24-hour crypto it is an adaptation.
- The tutorials these setups come from show hand-picked examples. The engine takes every occurrence, including the ones a trader would skip.
- This is a research tool, not financial advice.
