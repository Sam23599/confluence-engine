# Guide

How to put the two scripts on a TradingView chart, read them, and act on them. For the exact rules see [RULES.md](RULES.md), for how they came about and how they tested see [VERSIONS.md](../VERSIONS.md). The guide to the first version is in [GUIDE_V1.md](GUIDE_V1.md).

**Contents:** [Which script](#which-script) · [Set it up](#set-it-up) · [Five-minute check](#five-minute-check) · [Create the alert](#create-the-alert) · [Main edition](#main-edition) · [Scalp edition](#scalp-edition) · [When something looks wrong](#when-something-looks-wrong)

## Which script

| You want | Use | Chart |
| --- | --- | --- |
| Few decisions, trades that run for days, long and short | [`confluence_main.pine`](../pine/confluence_main.pine) | 5m, 15m or 1h |
| Short trades of up to 4 hours after a crash, buys only | [`confluence_scalp.pine`](../pine/confluence_scalp.pine) | 5m |

You can run both, each on its own chart. They rarely trade at the same time.

## Set it up

1. Open **BINANCE:BTCUSDT**, 5-minute chart, normal candles (not Heikin Ashi).
2. Open the **Pine Editor**, delete what is there, paste the whole script, press **Save**, then **Add to chart**.
3. Open the script's **Settings**:
   - **Inputs:** set *Risk per trade* from the [risk table](../README.md#how-much-to-risk) and choose the eight watchlist coins.
   - **Properties:** set *Initial capital* to your account and check *Commission* (0.07% per order fits futures including some slippage; use 0.10% or more on spot). Leave *On realtime bar tick* and *On order fill* unticked.

The scripts only simulate trades on the chart. They never send an order. Your real order and your real stop have to be placed at your exchange.

### Five-minute check

1. The dashboard appears at once and there is no red mark next to the script's name.
2. Every watchlist row shows a trend. "no data" means a wrong coin name.
3. Switch to a 1-minute chart and wait for two candles to close. The numbers change at each close and the dashboard stays. Switch back to 5 minutes.
4. The percentages carry a plus or minus sign.
5. The number of trades in the **Strategy Report** below the chart matches the dashboard. With fewer than 30 trades the win rate means nothing.

## Create the alert

> Alerts from a script need a **paid** TradingView plan (Essential or higher, as of December 2026). On the free plan the script and dashboard work, but you have to look at the chart yourself after a candle closes.

One alert per script covers the chart's coin and all eight watchlist coins.

1. Finish all settings first. An alert keeps a copy of the script as it is at that moment.
2. Press **Alt+A** (Option+A on a Mac).
3. **Condition:** choose *CE Main* or *CE Scalp*, then **Order fills and alert() function calls**. The other two choices lose either the exits or the watchlist.
4. **Message:** exactly `{{strategy.order.alert_message}}` and nothing else.
5. **Expiration:** the latest date offered. On Essential and Plus that is two months; put a reminder in your calendar.
6. **Notifications:** switch on the app notification. Press **Create**.

After any change to the script, its settings or its coins, delete the alert and create it again. TradingView stops an alert that fires more than 15 times in 3 minutes, so after a market crash check that it is still active.

## Main edition

![An ETH trade: the hour closes above the 20-day high, the stop trails the price upwards, and the trade ends at the stop five days later](images/example-main.png)

**What it does:** buys when price closes above its 20-day high, or when a strong uptrend resumes after a deep pullback. Mirrored for shorts. It then follows with a wide stop until the trend breaks.

**Lines:** blue = 20-day high and low, orange = 1-hour EMA 200, grey = entry, red = stop, green = take-profit 1 (only with *Steady*). **Labels:** `BUY B`, `BUY P`, `SELL B`, `SELL P` (B = breakout, P = pullback), and the result in R when a trade ends.

**When an alert arrives**

1. Already in this coin? Ignore it.
2. Place the order with the position size from the message. It already includes your risk setting and the half risk on shorts.
3. Place the stop at the exchange at once.
4. Move the stop to the red line once a day. In the tests that gave about the same result as every hour. Never move it away from the price.
5. Do nothing else. No early profit. If you want some, choose *Steady* in the settings; it sells half at 1 R.

There is no hurry: entering a few hours late changed little in the tests.

**What it feels like:** two losers for every winner, often ten in a row, and now and then a trade that pays for all of them.

## Scalp edition

![A SOL trade: price falls 1.9 normal days' range in four hours, closes below the blue trigger line, and rebounds to both take-profits within three hours](images/example-scalp.png)

*The picture shows the option "Two take-profits". With the default, "Hold 4 hours", the same trade is simply sold four hours after the buy.*

**What it does:** waits for a coin to fall more than a normal day's range within 4 hours while its daily trend is healthy, then buys the panic.

**Lines:** blue = a candle that *closes* at or below it is a buy, grey = entry, red = stop, green = take-profits.

**Dashboard:** *Fall in 4 hours: 0.40 of 1.25 needed* means the coin has done a third of the way to a signal. *STAND ASIDE* means the daily trend is fully down; then there are no buys, sometimes for months.

**When an alert arrives, be quick**

1. Is the price already below the stop in the message? Skip it.
2. Buy at market with the position size from the message. Do not leave a limit order at the blue line; that is a different and weaker rule.
3. Place the stop at the exchange at once. Keep the stop from the message even if you paid a little more.
4. After 4 hours, sell. The script sends a message.
5. Stopped out, and another alert comes for the same coin? That is part of the plan: the repeat buys earned the most in 2020 to 2025.

If you cannot act within about five minutes, skip the trade.

**Which exit?** *Hold 4 hours* wins about 6 in 10, earns more, and forgives a late order. *Two take-profits* wins about 7 in 10, but two minutes of delay cost half of its profit, so it only suits orders that go in within seconds.

## When something looks wrong

| You see | Why |
| --- | --- |
| No scalp signal for weeks | Normal. In a falling market there are none; in a good year 10 to 20 per coin. |
| Different trades on 5m and 1h (main) | About 8 in 10 are the same. The average result was alike. Follow one chart per coin. |
| The watchlist and the coin's own chart differ slightly | The coin's own chart is the reference. The main watchlist speaks one candle later. |
| "Use normal candles" | The chart is set to Heikin Ashi, Renko or similar. |
| The Strategy Report shows a few trades with other results than the tables | TradingView guesses the order of prices inside a candle; the tests assume the worst case. |
| Very few trades in the report | A free plan loads 5,000 candles: 17 days on a 5-minute chart. Use the 1-hour chart to see more of the main edition's history. |

This is a research project, not financial advice.
