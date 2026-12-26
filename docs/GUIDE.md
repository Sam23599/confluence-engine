# Guide

From pasting the main script to the first trade. The exact rules are in [RULES.md](RULES.md), how they came about and how they tested in [VERSIONS.md](../VERSIONS.md). The scalp script has [its own page](SCALP.md), version 1 [its own old guide](GUIDE_V1.md).

> **Before you use real money**
> - **Use the main script only.** In its final test, on prices of 2026 that it had never seen, it made a small profit: +0.07 R per trade before funding, about half of what was expected. That proves nothing yet. The scalp script lost money and is for paper only.
> - Nobody has run these scripts on tradingview.com yet. Do the [five-minute check](#five-minute-check) first.
> - Then [practise on paper](#start-on-paper) for a few weeks.

**Contents:** [Words](#words) · [Set it up](#set-it-up) · [Five-minute check](#five-minute-check) · [Start on paper](#start-on-paper) · [Main in a few looks a day](#main-in-a-few-looks-a-day) · [What the script shows](#what-the-script-shows) · [Gold and silver](#gold-and-silver) · [Alerts](#alerts) · [Automating it later](#automating-it-later) · [When something looks wrong](#when-something-looks-wrong)

## Words

| Word | Meaning |
| --- | --- |
| Account | All the money you set aside for this, also the part that stays in the bank |
| R | The amount you risk on one trade. +2 R = twice that amount won, −1 R = the stop was hit |
| Long, short | A long earns when the price rises, a short when it falls. A short needs a futures account |
| ATR | The average size of a candle over the last 14 candles. The daily ATR is a normal day's range |
| EMA 200 | A moving average over 200 candles |
| Breakout | A price beyond the highest or lowest of the last 20 days |
| Trailing stop | A stop that follows the price at a fixed distance and never moves back |

## Set it up

1. **Copy the script.** On GitHub open [`confluence_main.pine`](../pine/confluence_main.pine) and press *Copy raw file* (two squares, top right). If you have the project on your computer, open the file in a text editor, select everything and copy it.
2. **Open the chart** `BINANCE:BTCUSDT.P` (the futures chart, with `.P`) with normal candles, not Heikin Ashi, and choose **1 hour**.
   - Not 5 or 15 minutes: a free plan loads 5,000 candles. On a 5-minute chart that is 17 days, and the script would forget the trades that run longer, which are the best ones.
   - CoinDCX futures show the same prices as Binance futures: over a week, on five coins, every hourly candle was identical.
3. **Open the Pine Editor** (the *Pine* icon in the toolbar on the right). Click the script's name at its top, then **Create new** and **Strategy**. Don't paste into a script that is already open, or you overwrite it.
4. Delete the example, paste, press **Save** and name it *CE Main*. Then press **Add to chart**.
5. **Open the script's settings:**
   - **Inputs:** set *Risk per trade* to the number in the [risk table](../README.md#how-much-to-risk). The watchlist comes with six coins, gold and silver. Gold and silver are [optional](#gold-and-silver). If you follow fewer than eight markets, ignore the other rows. **Other coins? Only from the ten with the largest turnover.** Small coins earned much less in every year and lost in 2026. [`python largest.py`](../python/largest.py) lists the ten; look again once a year, in the first days of January.
   - **Properties:** leave *Initial capital* at 10,000,000. Every size is shown in % of your account, so the script does not need to know it. *Commission* is right for coin futures (0.07% per order: CoinDCX takes 0.059% including GST, the rest is for the small loss between the price you see and the price you get). Leave *On realtime bar tick* and *On order fill* unticked.
   - Later on, change settings only while you hold no trade. The script works out its past trades again after every change.
   - **Spot account?** Untick *Take shorts*. SELL means opening a short there, not selling coins you own. Take the `.P` off the coins, and put two more coins in the places of gold and silver.

**Leverage:** choose 3x or less in the exchange's order form. The liquidation price must lie beyond the stop, otherwise the exchange closes the trade before the stop does. At 3x there is about 30% of room; in 99 of 100 trades the first stop was within 16% of the price. The script's own *Maximum leverage* only limits the size of a position; leave it.

The script only simulates trades on the chart. It never sends an order. Your real order and your real stop have to be placed at your exchange.

### Five-minute check

1. The dashboard appears at once and there is no red mark next to the script's name.
2. Every watchlist row shows a trend. "no data" means a wrong name.
3. Switch to a 1-minute chart and wait for two candles to close. The numbers change at each close and the dashboard stays. Then switch back to 1 hour.
4. The number of trades in the **Strategy Report** below the chart is the number on the dashboard.
5. **Compare the numbers.** [`python/now.py`](../python/now.py) prints what the dashboard should show in this hour ([how to start it](#alerts-without-a-paid-plan)). *Daily trend*, *4-hour trend*, *Breakout* and *Pullback* must agree, coin by coin. The watchlist is one hour behind.
   - No Python? Then check one number by eye: *Breakout: sell below* is the lowest price of the last 20 days, or the price of 30 days ago if that is lower.

If a check fails, don't trade. Take a screenshot and find out why first.

## Start on paper

1. On TradingView press *Trade* (top right), choose [*Paper Trading*](https://www.tradingview.com/support/solutions/43000516466/) and *Connect*. It is there on every plan. It starts with a large sum of play money; reset it to your own amount, or simply use the *size* in % of whatever is in it.
2. Take every trade as described below, with its stop, as if it were real.
3. Stay on paper for at least ten closed trades. With three markets that takes about five weeks.

This tests your routine, not the profit. Ten trades say nothing about profit: of the trades that end within ten hours, 9 in 10 lose, even in good years.

## Main in a few looks a day

You don't have to sit at the chart. Look three to five times a day, for example at 08:00, 13:00, 18:00 and 23:00. At each look:

1. **Close** what the script has closed: a coin you still hold whose row no longer shows a trade in your direction, or says *close it now*. The same if the price is already beyond the stop shown. Cancel its stop order too, or it may open a new position later.
2. **Move the stop** of every trade you hold to the stop shown. Once a day is enough. Never move it away from the price.
3. **Join** every trade whose row shows a *size* and that **you have not taken yet**. Use the price of now, and the size and the stop shown. The size is the position in % of your account; for a short it is already halved.
   - A size stays for 12 hours, so you will see the same trade at two or three looks. **Take it once.** The hours tell trades apart: "long 3 h" after "long 9 h" is a new one.
   - Your stop was hit, but the row still shows the same trade? Stay out until a new one begins.
   - A trade without a size is too old to join. Leave it alone.

Between the looks do nothing. No early profit.

**The stop has to rest at the exchange all the time.** That is what makes this safe while you are away. On CoinDCX, attach it in the order form while you place the order. It is [triggered by the last traded price](https://support.coindcx.com/articles/order-placing-active-positions/how-can-i-set-take-profit-tp-and-stop-loss-sl-for-my-position/6a621a631916c514c708928d), the one your chart shows, and filled at the market, so the price you get can be a little worse than the stop. Its order form has no stop that follows the price by itself: you move it at your looks.

**Can the exchange do more while you are away?** It also takes waiting orders that open a trade (*Stop Market*) and take-profits. Both were [tested](../research/experiments/marks_main.py) on the script's six coins from 2021 to 2026, with every cost paid and four looks a day:

| Left at the exchange | Compared with joining by hand | Use it? |
| --- | --- | --- |
| **Stop loss** | Part of the rules | **Always** |
| Waiting orders at the prices where the script would buy or sell | +8.8% instead of +6.8% a year, but a deepest fall of 6.3% instead of 4.9% and 60% more trades, because every false break fills them. For the same fall it is no better | No. Set a price alert there and join at the next look |
| Take-profit at 2, 3 or 5 times the risk | +1.1%, +2.2% or +3.7% instead of +6.8% a year | **No.** A few big winners pay for all the losers |

(These yearly numbers are far too good, because most of these years shaped the rules. Compare them only with each other.)

**The script says a trade is over, but your position is still open?** The script moves its stop every hour, you only at your looks, so yours can be further away. Close the position now.

**Joined late?** Then the stop can be further away than at the signal, and a hit costs more than planned: in 1 of 20 joins more than twice as much, at worst three to four times. Making such positions smaller did not help in the tests: trades that had already run were the better ones.

**What you give up by looking only now and then:** in [the tests](../research/experiments/looks_main.py) three to five looks a day kept about 90% of the profit, on gold and silver too, and in 2026 all of it. One look at 21:00 kept most of it as well; then set *Show the size of a running trade for* to 24.

**Weekends off?** That is fine, as long as the stops rest at the exchange. With four looks a day the eight markets made 7.5% a year in [the test](../research/experiments/what_is_left.py), without Sundays 7.5%, without Saturdays and Sundays 6.9%. Two weekdays without a look cost much more: 4.4% were left. (All these numbers are far too good, because most of these years shaped the rules. Compare them only with each other.)

**Times:** the script counts in UTC. India is 5 hours 30 minutes ahead, so an hourly candle closes at half past: 08:30, 09:30 and so on. Only a closed candle counts.

**On the phone:** open the same saved chart in the TradingView app. Leave *Small dashboard for phones* off, because it hides the watchlist.

**Between the looks** the three price alerts of a [free TradingView plan](https://www.tradingview.com/pricing/) can help: put them on the prices in the orange rows. When one rings, wait until the hour has closed.

**A to-do list for each look.** [`python/today.py`](../python/today.py) does the sums: what to join, the quantity CoinDCX accepts, where each stop belongs, what is over, and which prices are worth a price alert. For Rs 40,000 and three coins:

```bash
python today.py --inr 40000 SOL BNB XRP --risk 0.3
```

Without names it takes the script's eight markets, without `--risk` 0.1%. `python today.py BTC ETH SOL XRP BNB DOGE` leaves out gold and silver. `--account 400` is the account in USDT. It sends nothing to the exchange and does not know what you hold. It is [installed](#alerts-without-a-paid-plan) like `alerts.py`.

**Too many signals?** Three ways, in this order:

1. **Leave out gold and silver.** A fifth fewer trades, and [nothing lost that the tests could prove](../VERSIONS.md#correction-gold-and-silver-are-optional).
2. **Follow only two or three coins,** at 0.3% risk: one or two signals a week instead of five. That has a price. For the same deepest fall [they earned about a third less](../research/experiments/which_list.py) than the eight or ten largest coins. And with 0.3% the falls are deeper than with eight markets at 0.1%: typically 10% instead of 7% within three years.
3. **Switch off pullbacks** if you want to keep all markets: untick *P: deep pullback* in the script's settings, at a moment when you hold no trade, and use `python today.py --breakouts` and `python alerts.py --breakouts`. About three signals a week are left, but on the ten largest coins that [cost about a quarter of the profit](../VERSIONS.md#little-time-breakouts-only).

Choose once, and then take **every** signal. Never skip by feeling: the one you leave out may be the one that pays for all the others. A limit of three open trades is no way out either: in 2026 it turned +0.13 R into −0.03 R.

**What it feels like:** two losers for every winner, in 2026 almost three. Ten losses in a row are normal; with eight coins the longest losing run was 15 to 26 trades in every year from 2020 to 2025. Then one trade pays for all of them.

## What the script shows

![An ETH trade: the hour closes above the 20-day high, the stop trails the price upwards, and the trade ends at the stop five days later](images/example-main.png)

**It buys** when an hour closes above the 20-day high, or when a strong uptrend resumes after a deep pullback, **but only if the price is also above that of 30 days ago**. For shorts the same upside down. It then follows with a wide stop until the trend breaks.

**Lines:** blue = 20-day high and low, orange = 1-hour EMA 200, grey = entry, red = stop, green = take-profit 1 (only with *Steady*). **Labels:** `BUY B`, `BUY P`, `SELL B`, `SELL P` (B = breakout, P = pullback), and the result in R when a trade ends. Hold the mouse over a label for the plan.

![The dashboard of the main edition: state, trends, prices that would trigger a trade, the open trade, the script's own results on this chart, and eight watchlist markets](images/dashboard-main.png)

*The dashboard on 19 February 2024, filled by the script in a local Pine runtime. Your TradingView theme decides the background.*

- **Top line:** WAIT, BUY NOW, SELL NOW, or IN LONG / IN SHORT and for how long.
- **Breakout rows:** the prices an hour has to close beyond, and how far away they are. They can be further away than the blue line; then the price of 30 days ago decides.
- **Pullback:** "ready" and a price when a pullback is set up. An hour that closes beyond that price is a signal.
- **Stop now:** where your stop belongs at the moment. −1.0 R means the full risk is still on; a plus sign means the stop has passed the entry price.
- **Watchlist:** the nearest price that would make a trade, or the trade that is running, with its stop and how far away that is. Orange means less than 1% away. On a 1-hour chart it is one hour behind, which does not matter for this script. It needs the chart of a coin: gold's own chart closes at weekends and would miss trades.

**Steady** in the settings sells half at 1 R. It wins almost half of its trades, but makes only about half the profit. It works on the chart's own coin; the watchlist does not show its take-profits.

## Gold and silver

**They are optional.** They move on their own, not with the coins, and CoinDCX takes only 0.0118% per order for them, a fifth of the fee for coins. That is [a special offer since June 2026](https://coindcx.com/blog/announcements/coindcx-lowers-commodity-trading-brokerage) without an end date, so look at the fee in the order form now and then. But funding takes a third to a half of what they earn, and then their profit is [not proven](../VERSIONS.md#correction-gold-and-silver-are-optional). With everything paid, the six coins alone did about as well from 2021 to 2026: +6.8% a year with a deepest fall of 4.9%, against +7.2% and 6.1% with gold and silver. (These are mostly the years the rules were made on, so all of this looks far too good. Plan with 1 to 2% a year.) So take them if you want something that is not a coin, and leave them out if you have little time.

- **At the exchange** they are the futures **XAU** and **XAG**, in the same list as the coins. Their stops are tight, so the positions are large: at 0.3% risk a gold position is typically 39% of the account. Keep half of your money at the exchange then, at 0.1% a quarter.
- **On TradingView** they are `OANDA:XAUUSD` and `OANDA:XAGUSD`, already set as watchlist markets 7 and 8. Don't use the futures chart (`BINANCE:XAUUSDT.P`): it also runs at weekends, when gold hardly moves. The average candle shrinks then, and the stops end up far too close.
- **Prices differ a little.** The futures price is usually 0.1 to 0.3% above the chart. So use the % that stands next to the stop: place your stop that far from the futures price **of now**. The same later, when you move it: always from the price of now, not from your entry price. `today.py` does this for you, it reads the futures price.
- **Hours:** gold trades from Monday 04:30 to Saturday 03:30 in India (an hour earlier in the American summer), with a break of one hour each night. New signals come only in these hours. Your stop at the exchange works at weekends too.
- **Funding:** who holds a long often pays a little every four hours. In early 2026, when everybody wanted gold, that took a quarter of the planned risk per trade; since June about a twentieth. CoinDCX's rates were the same as Binance's when compared on 26 December 2026.

## Alerts

With three to five looks a day the main script needs no alerts. If you want them:

### Alerts without a paid plan

[`python/alerts.py`](../python/alerts.py) watches the markets itself, with the same rules as the scripts, and sends each signal, each exit, and once a day a silent note with the current stops. It needs a computer that stays on, no exchange key and no TradingView account. It reads Binance futures prices, the same as CoinDCX futures.

No copy of the project yet? On GitHub press *Code*, then *Download ZIP*, and open the file. Then open Terminal, type `cd `, drag the project folder into the window and press Enter. Then, line by line:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd python
python alerts.py --test
python alerts.py
```

If the Mac offers to install *command line developer tools*, press *Install*, wait, and type the line again. Next time, skip the first and the third line. If the test message does not appear on a Mac, allow notifications for *Script Editor* in System Settings.

| Start it like this | To get |
| --- | --- |
| `python alerts.py` | The script's six coins, gold (XAU) and silver (XAG). Messages of the scalp begin with **PAPER** |
| `python alerts.py --no-scalp` | The main edition only |
| `python alerts.py --breakouts` | The main edition without pullbacks: a third fewer trades |
| `python alerts.py SOL BNB XRP --main-risk 0.3` | Your own markets and risk, see the [risk table](../README.md#how-much-to-risk) |
| `python alerts.py --spot --longs-only` | Spot prices and no shorts, for a spot account |
| `python alerts.py --report` | What became of the signals so far |
| `caffeinate -i python alerts.py` | The same, and the Mac does not fall asleep |

After the first lines the program is silent, except for one line each full hour (half past in India). That is normal. Ctrl+C stops it; so does closing the lid or the Terminal window. At the start it tells you which running trades can still be joined and names the others. If the computer slept, it tells you afterwards what happened: a main trade that can still be joined comes with the price and stop of now, the rest is marked as missed. After a restart it follows every trade that was open to its end. A second copy is refused, because everything would come twice.

**On your phone, through Telegram**

1. In Telegram, write to **@BotFather**, send `/newbot` and follow the steps. You get a token. Keep it secret.
2. Send your new bot any message.
3. Start `TELEGRAM_TOKEN=your-token python alerts.py` once. It prints your chat number.
4. From then on, start it with both: `TELEGRAM_TOKEN=your-token TELEGRAM_CHAT=your-number python alerts.py`

### Alerts from TradingView

They need a **paid** plan (Essential or higher, as of December 2026). One alert covers the chart's coin and all eight watchlist markets.

1. Finish all settings first. An alert keeps a copy of the script as it is at that moment.
2. Press **Alt+A** (Option+A on a Mac).
3. **Condition:** choose *CE Main*, then **Order fills and alert() function calls**. The other two choices lose either the exits or the watchlist.
4. **Message:** leave the text that is there, `{{strategy.order.alert_message}}`.
5. **Expiration:** the latest date offered. On Essential and Plus that is two months; put a reminder in your calendar.
6. **Notifications:** switch on the app notification (you need the TradingView app on your phone). Press **Create**.

After any change to the script, its settings or its markets, delete the alert and create it again. TradingView stops an alert that fires more than 15 times in 3 minutes, so after a market crash check that it is still active.

### What each message means

```
ETHUSDT LONG 20-day breakout | entry about 1672.99 | stop 1640.57 (1.9%) | then trail by 86.44 | position 5.2% of the account
```

With an account of $2,000 this means: buy ETH for $104 at market, with a stop order that sells all of it at 1640.57. If the stop is hit, you lose about $2. "Then trail" is the distance at which the stop follows later. You move the stop yourself, once a day.

| Message | What to do |
| --- | --- |
| **LONG** or **SHORT** with entry, stop and position | A new trade. Place the order and the stop. If you already hold this coin, skip it |
| **stop hit: the trade is over** or **is over** | The script is out. If your position is still open, close it now |
| **SHORT: price has crashed, close the short now** | Close the short at market |
| **TP1 reached** (only with *Steady*) | Close half |
| **trade over at …** (`alerts.py`) | Close yours if it is still open |
| **no trade: the price opened beyond the stop** (`alerts.py`) | Don't enter. Already in? Close it |
| **MISSED … do not chase it** (`alerts.py`) | Nothing. You will not hear about this trade again |
| **… signal 45 min old** (`alerts.py`) | A trade that began a while ago. Price and stop are those of now, so you can still take it |
| **NO PRICES** (`alerts.py`) | The program is blind for this market. Look after an open trade yourself until *prices are back* |
| **NOT FOLLOWED** (`alerts.py`) | A trade from before the last start that the program cannot follow. Look after it yourself |
| **Daily note** (`alerts.py`, about 05:30 in India and after every start) | Move each stop to the number after *stop now* |
| **PAPER: …** (`alerts.py`) | The scalp. See [its page](SCALP.md), no real money |

Whenever a trade is over, cancel its stop order too.

## Automating it later

Not built, and not worth it for the main edition: a few looks a day already keep about 90% of its profit. The scalp would need it, because by hand it lost more than half of its profit in the tests. But the scalp first has to earn its way [off paper](SCALP.md). If that day comes:

- **Start from `alerts.py`, not from TradingView.** TradingView's [terms](https://www.tradingview.com/policies/) do not allow its charts, alerts or webhooks to place orders by program. `alerts.py` reads the exchange's own prices.
- **CoinDCX has an [official interface](https://docs.coindcx.com/) for futures:** market orders, stop orders, and a stop attached to an open position. Its documentation mentions no test mode. So the first version should only write down what it would send.
- **Guard the key.** The documentation knows no keys with fewer rights. Tie yours to your internet address, never save it in this project, and keep only the trading money on the exchange.
- **Then start small:** one market at the smallest order size, for some weeks, next to the paper record.

## When something looks wrong

| You see | Why |
| --- | --- |
| "no data" in the watchlist | The name is wrong or the market is too new. |
| Gold or silver stands still at the weekend | Normal. Their market is closed from Friday night to Sunday night, New York time. |
| Different trades on 5m and 1h | About 8 in 10 are the same. The average result was alike. Follow one chart per coin, on a free plan the 1-hour chart. |
| The watchlist and the coin's own chart differ slightly | The coin's own chart is the reference. The watchlist speaks one candle later. |
| "Use normal candles" | The chart is set to Heikin Ashi, Renko or similar. |
| TradingView stops the script because it takes too long | Free plans get less computing time. Switch off *Show the watchlist* in the settings; then look at each market on its own chart, or use `today.py`. |
| The Strategy Report shows a few trades with other results than the tables | TradingView guesses the order of prices inside a candle; the tests assume the worst case. |
| `command not found: python` or `No module named 'numpy'` | The environment is not active. Go to the project folder and run `source .venv/bin/activate`. |
| `can't open file … alerts.py` | You are in the wrong folder. Go to the project folder, then `cd python`. |
| `NotOpenSSLWarning` | Harmless. The Mac's own old Python prints it. |

This is a research project, not financial advice.
