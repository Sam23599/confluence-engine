# Guide

From pasting a script to placing the first trade. The exact rules are in [RULES.md](RULES.md), how they came about and how they tested in [VERSIONS.md](../VERSIONS.md). Version 1 has [its own old guide](GUIDE_V1.md).

> **Before you use real money**
> - **Use the main edition only.** In the final test, on prices of 2026 that the rules had never seen, it earned a little (+0.07 R per trade). The scalp edition lost (−0.18 R): follow it on paper.
> - Nobody has run these scripts on tradingview.com yet. Do the [five-minute check](#five-minute-check) first.
> - Then follow a few signals without money. TradingView's *Trading Panel* has a free *Paper Trading* account for that.

**Contents:** [Which script](#which-script) · [Words](#words) · [Set it up](#set-it-up) · [Five-minute check](#five-minute-check) · [Create the alert](#create-the-alert) · [Alerts without a paid plan](#alerts-without-a-paid-plan) · [What each message means](#what-each-message-means) · [Main edition](#main-edition) · [Main in a few looks a day](#main-in-a-few-looks-a-day) · [Gold and silver](#gold-and-silver) · [Scalp edition](#scalp-edition) · [When something looks wrong](#when-something-looks-wrong)

## Which script

| You want | Use | Chart | How often it speaks, eight markets, 2021 to 2025 |
| --- | --- | --- | --- |
| Few decisions, trades that run for days, long and short | [`confluence_main.pine`](../pine/confluence_main.pine) | **1h**. 5m and 15m work too, but not on a free plan | About 6 signals a week, almost no week without one |
| Short trades of up to 4 hours after a crash, buys only. **On paper: it failed its final test** | [`confluence_scalp.pine`](../pine/confluence_scalp.pine) | 5m | About 2 a week, but in bursts: 6 weeks in 10 had none, the busiest had 32, and in 2022 it was silent for 160 days |

If you want several scalps every day: nothing tested here made money at that pace.

## Words

| Word | Meaning |
| --- | --- |
| R | The amount you risk on one trade. +2 R = twice that amount won, −1 R = the stop was hit |
| Long, short | A long earns when the price rises, a short when it falls. A short needs a futures account |
| ATR | The average size of a candle over the last 14 candles. The daily ATR is a normal day's range |
| EMA 200 | A moving average over 200 candles |
| Breakout | A price beyond the highest or lowest of the last 20 days |
| Trailing stop | A stop that follows the price at a fixed distance and never moves back |

## Set it up

1. Open **BINANCE:BTCUSDT.P** (the futures chart, with `.P`) with normal candles, not Heikin Ashi: **1 hour for the main script, 5 minutes for the scalp**.
   - **Free plan:** it loads 5,000 candles. On a 5-minute chart that is 17 days, and the main script would forget a trade that runs longer. Only 6 of 2,165 trades did, but they made a fifth of the whole profit. On a 1-hour chart nothing is forgotten.
   - **CoinDCX futures** show the same prices as Binance futures: over a week, on five coins, every hourly candle was identical. One difference: a stop you attach there is [triggered by the mark price](https://support.coindcx.com/articles/order-placing-positions/how-can-i-set-take-profit-tp-and-stop-loss-sl-for-my-position/6a59d40f440a197f3d1c49ec) and filled at the market, so it can come a little earlier, later or worse than on the chart.
   - On a spot account use `BINANCE:BTCUSDT`, take the `.P` off the watchlist coins too, and put two more coins in the places of gold and silver.
2. Open the **Pine Editor** (the *Pine* icon in the toolbar on the right). Click the script's name at its top, then **Create new** and **Strategy**. Don't paste into a script that is already open, or you overwrite it.
3. Delete the example, paste the whole file, press **Save** and name it *CE Main* or *CE Scalp*. Then press **Add to chart**.
4. Open the script's **Settings**:
   - **Inputs:** check *Risk per trade* against the [risk table](../README.md#how-much-to-risk) and choose the eight watchlist markets. The main script comes with six coins, [gold and silver](#gold-and-silver).
   - **Spot account?** Untick *Take shorts* in the main script. SELL there means opening a short, not selling coins you own.
   - **Properties:** set *Initial capital* to your account and check *Commission* (0.07% per order fits futures: CoinDCX takes 0.059% including GST, the rest is for the small loss between the price you see and the price you get; use 0.10% or more on spot). Leave *On realtime bar tick* and *On order fill* unticked.

If you use both, open the scalp in a second browser tab: a free plan has one chart per tab.

**Leverage:** the liquidation price must lie beyond the stop, otherwise the exchange closes the trade before the stop does. The positions here are small, so set it to 3 times at most. That leaves about 30% of room; in 99 of 100 main trades the first stop was within 16% of the price.

The scripts only simulate trades on the chart. They never send an order. Your real order and your real stop have to be placed at your exchange.

### Five-minute check

1. The dashboard appears at once and there is no red mark next to the script's name.
2. Every watchlist row shows a trend. "no data" means a wrong coin name.
3. Switch to a 1-minute chart and wait for two candles to close. The numbers change at each close and the dashboard stays. Then switch back.
4. On the main script's 1-hour chart, the number of trades in the **Strategy Report** below the chart matches the dashboard. (The scalp often shows no trade at all, because a free plan loads only 17 days of 5-minute candles.)
5. **Compare the numbers.** [`python/now.py`](../python/now.py) prints what both dashboards should show at this moment: trends, prices that would make a trade, size of the fall. Open the coin on a 1-hour chart for the main script and on a 5-minute chart for the scalp. If they agree, the scripts work on your chart as they did in the tests. (`python now.py`, installed like [`alerts.py`](#alerts-without-a-paid-plan).)

## Create the alert

> Alerts from a script need a **paid** TradingView plan (Essential or higher, as of December 2026). Without one, use the [free program below](#alerts-without-a-paid-plan) or [look at the dashboard a few times a day](#main-in-a-few-looks-a-day). That is enough for the main edition, not for the scalp.

One alert per script covers the chart's coin and all eight watchlist markets.

1. Finish all settings first. An alert keeps a copy of the script as it is at that moment.
2. Press **Alt+A** (Option+A on a Mac).
3. **Condition:** choose *CE Main* or *CE Scalp*, then **Order fills and alert() function calls**. The other two choices lose either the exits or the watchlist.
4. **Message:** leave the text that is there, `{{strategy.order.alert_message}}`.
5. **Expiration:** the latest date offered. On Essential and Plus that is two months; put a reminder in your calendar.
6. **Notifications:** switch on the app notification (you need the TradingView app on your phone). Press **Create**.

After any change to the script, its settings or its coins, delete the alert and create it again. TradingView stops an alert that fires more than 15 times in 3 minutes, so after a market crash check that it is still active.

## Alerts without a paid plan

[`python/alerts.py`](../python/alerts.py) watches the coins itself, with the same rules as the scripts, and sends each signal, each exit, and once a day a silent note with the current stops. It needs Python 3.9 or newer and a computer that stays on, no exchange key and no TradingView account. It reads Binance futures prices, the same as CoinDCX futures. Its main signals are those of the script on a **1-hour** chart, its scalps those on a **5-minute** chart.

Open Terminal, type `cd `, drag the project folder into the window and press Enter. Then, line by line:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd python
python alerts.py --test
python alerts.py
```

Next time, skip the first and the third line. If the test message does not appear on a Mac, allow notifications for *Script Editor* in System Settings.

| Start it like this | To get |
| --- | --- |
| `python alerts.py` | The script's six coins, gold (XAU) and silver (XAG). Main edition on all, scalp on the coins; its messages begin with **PAPER** |
| `python alerts.py --no-scalp` | The main edition only |
| `python alerts.py --breakouts` | The main edition without pullbacks: a third fewer trades |
| `python alerts.py BTC ETH SOL --main-risk 0.3` | Your own coins and risk, see the [risk table](../README.md#how-much-to-risk) |
| `python alerts.py --spot --longs-only` | Spot prices and no shorts, for a spot account |
| `python alerts.py --report` | What became of the signals so far |
| `caffeinate -i python alerts.py` | The same, and the Mac does not fall asleep |

After the first lines the program is silent, except for one line each full hour. That is normal. Ctrl+C stops it; so does closing the lid or the Terminal window. If the computer slept, the program tells you afterwards what happened: a main trade that can still be joined comes with the price and stop of now, the rest is marked as missed. After a restart it looks forward only, but follows every trade that was open to its end, also when you start it with other coins or options. A second copy is refused, because everything would come twice.

**On your phone, through Telegram**

1. In Telegram, write to **@BotFather**, send `/newbot` and follow the steps. You get a token. Keep it secret.
2. Send your new bot any message.
3. Start `TELEGRAM_TOKEN=your-token python alerts.py` once. It prints your chat number.
4. From then on, start it with both: `TELEGRAM_TOKEN=your-token TELEGRAM_CHAT=your-number python alerts.py`

## What each message means

```mermaid
flowchart LR
    A[Message: a new trade] --> B[Buy or sell short at market]
    B --> C[Place the stop order at once]
    C --> D{Which script?}
    D -- Main --> E[Once a day: move the stop to Stop now]
    D -- Scalp --> F[After 4 hours: sell]
    E --> G[Stop hit, or a message says the trade is over]
    C --> G
    F --> H[Cancel the orders that are left]
    G --> H
```

An example:

```
ETHUSDT LONG 20-day breakout | entry about 1672.99 | stop 1640.57 (1.9%) | then trail by 86.44 | position 5.2% of the account
```

With an account of $2,000 this means: buy ETH for $104 at market, and at once place a stop order that sells all of it at 1640.57. If the stop is hit, you lose about $2. "Then trail" is the distance at which the stop follows later. You move the stop yourself, once a day: *Stop now* on the dashboard shows where.

| Message | What to do |
| --- | --- |
| **LONG**, **SHORT** or **fast-fall BUY** with entry, stop and position | A new trade. Place the order and the stop. If you already hold this coin from the same script, skip it |
| **GET READY** (scalp) | Nothing yet. A fall is three quarters done; open your exchange and wait for the BUY |
| **stop hit: the trade is over** or **is over** | The script is out. If your position is still open, close it now |
| **SHORT: price has crashed, close the short now** | Close the short at market |
| **4 hours are over: sell now** (scalp) | Sell all of it at market |
| **TP1 reached** | Close half. For the scalp also move the stop to your entry price |
| **TP2 reached** (scalp) | Sell the rest |
| **trade over at …** (`alerts.py`) | Close yours if it is still open |
| **no trade: the price opened beyond the stop** (`alerts.py`) | Don't enter. Already in? Close it |
| **MISSED … do not chase it** (`alerts.py`) | Nothing. You will not hear about this trade again |
| **… signal 45 min old** (`alerts.py`) | A main trade that began a while ago. Price and stop are those of now, so you can still take it |
| **NO PRICES** (`alerts.py`) | The program is blind for this coin. Look after an open trade yourself until *prices are back* |
| **NOT FOLLOWED** (`alerts.py`) | A trade from before the last start that the program cannot follow. Look after it yourself |
| **Daily note** (`alerts.py`, also after every start) | Move each stop to the number after *stop now* |

Whenever a trade is over, cancel its stop order too, or it may open a new position later.

On TradingView you hear less about the watchlist coins than about the chart's own coin: no take-profits, and in the scalp no stops. Orders at your exchange take care of those. `alerts.py` reports everything for every coin.

No alert? The dashboard shows the same: stop and size stand next to BUY NOW and SELL NOW. Size is the position as a share of your account. You can also hold the mouse over a BUY or SELL label on the chart.

## Main edition

![An ETH trade: the hour closes above the 20-day high, the stop trails the price upwards, and the trade ends at the stop five days later](images/example-main.png)

**What it does:** buys when price closes above its 20-day high, or when a strong uptrend resumes after a deep pullback. Mirrored for shorts. It then follows with a wide stop until the trend breaks.

**Lines:** blue = 20-day high and low, orange = 1-hour EMA 200, grey = entry, red = stop, green = take-profit 1 (only with *Steady*). **Labels:** `BUY B`, `BUY P`, `SELL B`, `SELL P` (B = breakout, P = pullback), and the result in R when a trade ends.

![The dashboard of the main edition: state, trends, prices that would trigger a trade, the open trade, the script's own results on this chart, and eight watchlist coins](images/dashboard-main.png)

*The dashboard on 19 February 2024, filled by the script in a local Pine runtime. Your TradingView theme decides the background.*

- **Top line:** WAIT, BUY NOW, SELL NOW, or IN LONG / IN SHORT and for how long.
- **Breakout rows:** the prices an hour has to close beyond, and how far away they are.
- **Stop now:** where your stop belongs at the moment. −1.0 R means the full risk is still on; a plus sign means the stop has passed the entry price.
- **Watchlist:** the nearest price that would make a trade, or the trade that is running. Orange means less than 1% away. On a 1-hour chart it is one hour behind, which does not matter for this script.

**Following a trade**

1. Move your stop to *Stop now* once a day. In the tests that gave about the same result as every hour. Never move it away from the price.
2. Between messages, do nothing. No early profit. If you want some, choose *Steady* in the settings; it sells half at 1 R.

### Main in a few looks a day

You don't have to sit at the chart. Look three to five times a day, for example at 08:00, 13:00, 18:00 and 23:00. At each look:

1. **Join** every trade whose row shows a *size*. It began since your last look (up to 12 hours ago). Use the price of now, the size and the stop shown.
2. **Move the stop** of every trade you hold to the stop shown.
3. **Close** what the script has closed: a coin you still hold whose row no longer shows a trade in your direction.

| Average per signal | Always there | 5 looks | 4 looks | 3 looks | 1 look, 21:00 |
| --- | --- | --- | --- | --- | --- |
| 2020 to 2024, ten coins | +0.57 R | +0.53 R | +0.52 R | +0.52 R | +0.48 R |
| 2025, the same ten | +0.33 R | +0.29 R | +0.29 R | +0.29 R | +0.30 R |
| 2020 to 2025, 7 other coins | +0.27 R | +0.26 R | +0.25 R | +0.25 R | +0.24 R |
| 2018 to 2019, 8 coins | +0.48 R | +0.46 R | +0.45 R | +0.46 R | +0.41 R |
| **2026, 27 coins: the final test** | **+0.07 R** | **+0.10 R** | **+0.09 R** | **+0.11 R** | **+0.10 R** |
| 2009 to 2025, gold and silver | +0.19 R | +0.17 R | +0.17 R | +0.18 R | +0.12 R |

On **futures prices** the picture is the same: four looks made +0.44 R instead of +0.49 R (2020 to 2024) and +0.28 R instead of +0.34 R (2025). Funding costs another 0.03 R.

*Looks in Indian time: 08, 11:30, 15, 19, 23 / 08, 13, 18, 23 / 08, 14, 21. With one look a day, trades up to 24 hours old were joined; for that, set "Show the size of a running trade for" to 24. Between the looks only the stop order at the exchange was working. Tests: [`looks_main.py`](../research/experiments/looks_main.py), [`looks_metals.py`](../research/experiments/looks_metals.py).*

If you join late, the stop can be further away than it was at the signal. You then lose more than the planned risk when it is hit. That is part of the numbers above.

The stop has to rest at the exchange all the time. That is what makes this safe while you are away.

**Between the looks,** the three price alerts of a [free TradingView plan](https://www.tradingview.com/pricing/) can help: put them on the breakout prices that are nearest (the orange rows). When one rings, wait until the hour has closed; only the close counts.

**A to-do list for each look.** [`python/today.py`](../python/today.py) does the sums for the script's eight markets: what to join, the quantity CoinDCX accepts, where each stop belongs, and what is over.

```bash
python today.py --inr 40000
```

Give it all the money you set aside for this, in rupees (or `--account 400` in USDT), also the part that stays in the bank. It takes 0.1% risk per trade unless you say `--risk 0.3`, and sends nothing to the exchange. It is [installed](#alerts-without-a-paid-plan) like `alerts.py`. On CoinDCX, attach the stop in the order form while you place the order.

**Too many signals?** Untick *P: deep pullback* in the script's settings. That leaves about three signals a week instead of five, and on all prices the rules had never seen it made [the same profit](../VERSIONS.md#little-time-breakouts-only). Then use `python today.py --breakouts` and `python alerts.py --breakouts`. If that is still too much, follow fewer markets. But take every signal of those, never skip by feeling; the one you leave out may be the one that pays for all the others. A limit of three open trades is no way out either: it helped in the years up to 2025, but in 2026 it turned +0.13 R into −0.03 R.

**What it feels like:** two losers for every winner. Ten losses in a row are normal; with eight coins the longest losing run was 15 to 26 trades in every year from 2020 to 2025. Then one trade pays for all of them.

### Gold and silver

New in 2.4. They move on their own, not with the coins, and CoinDCX takes only 0.0118% per order for them, a fifth of the fee for coins. That is [a special offer since June 2026](https://coindcx.com/blog/announcements/coindcx-lowers-commodity-trading-brokerage) without an end date, so look at the fee in the order form now and then. In the tests, putting them in the places of ADA and LINK kept the profit and made the deepest fall a third smaller.

- **At the exchange** they are the futures **XAU** and **XAG**, in the same list as the coins.
- **On TradingView** they are `OANDA:XAUUSD` and `OANDA:XAGUSD`, already set as watchlist markets 7 and 8. Don't use the futures chart (`BINANCE:XAUUSDT.P`): it also runs at weekends, when gold hardly moves. The average candle shrinks then, and the stops end up far too close.
- **Prices differ a little.** The futures price is usually 0.1 to 0.3% above the chart. Place the stop at the same distance in % from the price you got. [`today.py`](#main-in-a-few-looks-a-day) does this for you, it reads the futures price.
- **Hours:** gold trades from Monday 04:30 to Saturday 03:30 in India (an hour earlier in the American summer), with a break of one hour each night. New signals come only in these hours. Your stop at the exchange works at weekends too.
- **Funding:** who holds a long often pays a little every four hours. In early 2026, when everybody wanted gold, that took a quarter of the planned risk per trade; since June about a twentieth.

## Scalp edition

> **Paper only.** In the final test the scalp lost: 102 trades in 2026, 37% won, −0.18 R on average. The crashes of that year did not bounce within four hours. Both exits and the easier trigger lost too. In a second test on 2013 to 2017 it did well (+0.25 R), so the bounce is real, but it does not come every year. The numbers below from 2020 to 2025 flatter, because the rules were chosen on those years.
>
> **When may it come back?** `python paper_v2.py report` keeps the record on 40 coins and says so: after 100 closed trades in 25 different weeks with an average of +0.10 R or more. Then start with half the risk.

![A SOL trade: price falls 1.9 normal days' range in four hours, closes below the blue trigger line, and rebounds to both take-profits within three hours](images/example-scalp.png)

*The picture shows the option "Two take-profits". With the default, "Hold 4 hours", the same trade is simply sold four hours after the buy.*

**What it does:** waits for a coin to fall more than a normal day's range within 4 hours while its daily trend is healthy, then buys the panic.

**Lines:** blue = a candle that *closes* at or below it is a buy, grey = entry, red = stop, green = take-profits.

![The dashboard of the scalp edition during a crash: ETH, SOL, XRP, ADA and LINK say BUY NOW with stop and size, the others are close](images/dashboard-scalp.png)

*The dashboard on 12 April 2024 at 18:40 UTC. Crashes hit all coins at once, so expect several signals together or none.*

- **Fall in 4 hours:** *0.40 of 1.25 needed* means the coin has done a third of the way to a signal. Orange means it is getting close.
- **STAND ASIDE:** the daily trend is fully down. Then there are no buys, sometimes for months.

**GET READY** announces 7 in 10 buys, typically 15 minutes ahead. 4 in 10 warnings are followed by a buy within 4 hours.

**When a BUY arrives, be quick**

1. Is the price already below the stop in the message? Skip it.
2. Buy at market. Do not leave a limit order at the blue line; that is a different and weaker rule.
3. Place the stop at the exchange at once. Keep the stop from the message even if you paid a little more.
4. Sell after 4 hours.
5. Stopped out, and another BUY comes for the same coin? That is part of the plan: the repeat buys earned the most in 2020 to 2025.

Two minutes late costs up to a third of the profit, five minutes almost half. If you cannot act within about five minutes, skip the trade. Buy orders placed in advance are no way out: tested with four looks a day, they made +0.24 R in 2020 to 2024 but nothing in 2025. Half of all signals came between 15:00 and 24:00 UTC (20:30 to 05:30 in India).

**What is left when you act on phone alerts?** Orders 5 minutes late, only between 07:00 and 23:00 in India, at most three trades at once: +0.14 R instead of +0.50 R in 2020 to 2024, +0.06 R instead of +0.42 R in 2025 ([test](../research/experiments/scalp_phone.py)). By hand the scalp is hardly worth it, even if it recovers. It would be a job for a program that places the orders by itself.

**Which exit?** *Hold 4 hours* wins about 6 in 10 and earns more. *Two take-profits* wins about 7 in 10, but it needs an order within seconds: two minutes of delay cost half of its profit.

> **Know the worst day.** On 10 October 2025 the eight default coins gave 29 buys within half an hour and hit 24 stops that day. At 0.2% risk per trade the day ended at +3% of the account if every stop was filled at its price, −1% if stops were filled a quarter of the way down to the candle's low, −5% half way, −13% at the low. Nobody can follow 29 buys by hand. Decide beforehand how many you can handle, take them in order and skip the rest. Expect less then: with at most three at once, the average per trade fell by a third or more in the tests of 2020 to 2025.

## When something looks wrong

| You see | Why |
| --- | --- |
| No scalp signal for weeks | Normal. A coin is in a full daily downtrend about a third of the time, and then there are none. |
| You want more scalps | Set *Daily trend up* to 1.0 in the script (`--fall 1.0` in `alerts.py`). That gives about 70% more signals, but each earned less: +0.35 R instead of +0.50 R in 2020 to 2024, +0.14 R instead of +0.36 R in 2025, and −0.09 R in 2026. Below 0.9 there was nothing in 2025 either. |
| Different trades on 5m and 1h (main) | About 8 in 10 are the same. The average result was alike. Follow one chart per coin. |
| The watchlist and the coin's own chart differ slightly | The coin's own chart is the reference. The main watchlist speaks one candle later. |
| Gold or silver stands still at the weekend | Normal. Their market is closed from Friday night to Sunday night, New York time. |
| TradingView stops the script because it takes too long | Free plans get less computing time. Switch off *Show the watchlist* in the settings; then look at each market on its own chart, or use [`today.py`](#main-in-a-few-looks-a-day). |
| "Use normal candles" | The chart is set to Heikin Ashi, Renko or similar. |
| The Strategy Report shows a few trades with other results than the tables | TradingView guesses the order of prices inside a candle; the tests assume the worst case. |
| Very few trades in the report | A free plan loads 5,000 candles: 17 days on a 5-minute chart, 7 months on a 1-hour chart. |
| `No module named pandas` | The environment is not active. Run `source .venv/bin/activate` in the project folder first. |
| `NotOpenSSLWarning` | Harmless. The Mac's own old Python prints it. |
| `can't open file … alerts.py` | You are in the wrong folder. Go to the project folder, then `cd python`. |

This is a research project, not financial advice.
