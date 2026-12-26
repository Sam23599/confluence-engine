# Exact rules

This page describes **main edition 2.5** and **scalp edition 1.5**, in words. The main edition has the signals and exits of 2.3; 2.4 added gold and silver, 2.5 the choice of coins. The Python engine ([`python/engine_v2.py`](../python/engine_v2.py)) and the Pine scripts in [`pine/`](../pine/) follow it; where they disagree with it, that is a bug. An independent rebuild from this text (of the versions before these two) reproduced every single trade.

## Shared definitions

- **Candles** are UTC. For gold and silver they are those of the charts OANDA:XAUUSD and OANDA:XAGUSD: a day starts at 18:00 in New York, 4-hour candles too, and the hours in which the market is closed do not exist. "480 one-hour candles" then means about 21 trading days. A candle is named by its opening time. A signal is read when a candle closes and filled at the **open of the next candle**.
- **Higher-timeframe values** (1-hour, 4-hour, daily) come from the last candle of that timeframe that had fully closed **when the current chart candle opened**. One exception: on a 1-hour chart, 1-hour values come from the candle that just closed.
- **EMA(n)**: exponential average with weight 2/(n+1), starting at the first close. **ATR**: 14-candle average true range with Wilder smoothing (weight 1/14), starting at the first candle's range.
- **Trend** of a timeframe: three tests on its closes: close above EMA50, EMA20 above EMA50, close above EMA200. **Fully up** = all three true. **Fully down** = all three reversed. Anything else is **mixed**. A coin gets a trend from the 201st closed candle of that timeframe on; before that there is no trade that depends on it.
- **A1** = 1-hour ATR. **AD** = daily ATR.
- **4 hours** = 48 candles on 5m, 16 on 15m, 4 on 1h.
- **Fall** = (close 4 hours ago − close now) / AD.
- **Risk (1 R)** = distance from the signal candle's close to the first stop. Targets are also measured from the signal candle's close.
- **One trade at a time** per coin and chart. Signals during a trade are ignored, also on the candle whose close tells the trade to leave. A signal on the candle in which the trade really ended counts.
- **Inside one candle** the stop is checked first, then targets. If a later candle opens beyond the stop, the exit is at that open. If the entry candle itself opens beyond the stop, there is no trade. TradingView's own report guesses the order of prices inside a candle, so a few of its trades differ.
- **Cost**: 0.14% of the entry value per round trip.
- **Size**: each trade risks a set share of the account. A position is never larger than 5 times the account.

## Main edition, version 2.5

**Markets:** coins that were among the ten with the largest turnover against USDT on Binance in the last December (stable coins do not count), looked up once a year. Gold and silver are optional.

Read on 1-hour candles. On 5m and 15m charts the breakout is checked only on the candle that completes an hour.

| | Buy | Sell short |
| --- | --- | --- |
| **B: 20-day breakout** | Close above the highest high of the 480 one-hour candles before the current hour | Close below the lowest low of those 480 candles |
| **P: deep pullback** | Daily trend fully up, 4-hour trend with at least two of the three tests down, and this close above the 1-hour EMA200 while the previous close was at or below it | Mirror image |
| **Both** | Only if the close is above the price of 30 days (720 hours) ago | Only if it is below, and never while the daily trend is fully up |

If both fire, B counts. On a chart faster than 1 hour, "this close" and "previous close" are chart candles, the EMA200 is the last closed 1-hour value, and "30 days ago" is counted back from the last closed hour.

- **First stop:** 3 × A1 from the signal close.
- **Trailing stop:** at every candle close from the entry candle on: the highest high since entry (starting at the entry price) minus 8 × the current A1 for a long; the lowest low plus 8 × A1 for a short. It only moves in the trade's favour and works from the next candle.
- **Cover:** if a short is open and the fall is 1.5 or more at a candle close, it is closed at the next open.
- **Steady option:** half the position closes at a profit of 1 R; the rest trails as above.
- **Shorts** risk half as much as longs.
- No time limit.

## Scalp edition, version 1.5

Read on 5-minute candles (15-minute works too). Buys only.

- **Buy** when the fall is at least
  - **1.25** if the daily trend is fully up,
  - **1.6** if it is mixed,
  - never if it is fully down.
- **Stop:** 1.5 × A1 below the signal close. It never moves.
- **Time exit:** at the close of the candle that opens 4 hours after the entry candle, everything is told to leave and goes out at the next open.
- It may buy again straight after a stop if the fall is still large enough.
- **Two take-profits option:** half closes at signal close + 25% of the 4-hour fall in price; from the next candle on, the stop for the rest is the entry price. The rest closes at signal close + 75% of the fall, or at the time exit.
- **Same risk** on every trade.

## Get-ready alert

Not part of the rules, only a warning: it is sent when the fall reaches 75% of the size needed for a buy while no trade is open on that coin, and again only after the fall has been below half of that size.

## Watchlists

Each script follows eight more coins with the same rules, one trade at a time per coin, and alerts every new trade. The main watchlist reads the last closed hour, so it speaks one chart candle later than the coin's own chart.
