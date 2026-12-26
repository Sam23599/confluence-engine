# The scalp script

[`confluence_scalp.pine`](../pine/confluence_scalp.pine), scalp edition 1.5. Setting it up works like in the [guide](GUIDE.md#set-it-up), but on a **5-minute chart** and, on a free plan, in a second browser tab.

> **Paper only.** In the final test the scalp lost: 102 trades in 2026, 37% won, −0.18 R on average. The crashes of that year did not bounce within four hours. Both exits and the easier trigger lost too. Before that it had worked for seven years in a row, [also on coins that have died since](../VERSIONS.md#the-scalp-without-hindsight). In 2026 the price did not rise after the signals at any time between five minutes and two days, so no other exit would have helped. That looks more like the end than like a pause. The numbers below from 2020 to 2025 look better than they are, because the rules were chosen on those years.
>
> **When may it come back?** After 100 closed trades in 25 different weeks with an average of +0.10 R or more. [`python/paper_v2.py`](../python/paper_v2.py) keeps the record on 40 coins, but only while it is running: start `python paper_v2.py` on a computer that stays on, and ask now and then with `python paper_v2.py report`. It will take half a year or longer. Then start with half the risk. That is the least, not a proof: a scalp that earns nothing passes this mark by luck now and then. A fair verdict takes about 1,000 trades.

## What it does

It waits for a coin to fall more than a normal day's range within 4 hours while its daily trend is healthy, buys the panic, and sells four hours later. Buys only. If you want several scalps every day: nothing tested here made money at that pace.

![A SOL trade: price falls 1.9 normal days' range in four hours, closes below the blue trigger line, and rebounds to both take-profits within three hours](images/example-scalp.png)

*The picture shows the option "Two take-profits". With the default, "Hold 4 hours", the same trade is simply sold four hours after the buy.*

**Lines:** blue = a candle that *closes* at or below it is a buy, grey = entry, red = stop, green = take-profits.

![The dashboard of the scalp edition during a crash: ETH, SOL, XRP, ADA and LINK say BUY NOW with stop and size, the others are close](images/dashboard-scalp.png)

*The dashboard on 12 April 2024 at 18:40 UTC. Crashes hit all coins at once, so expect several signals together or none.*

- **Fall in 4 hours:** *0.40 of 1.25 needed* means the coin has done a third of the way to a signal. Orange means it is getting close.
- **STAND ASIDE:** the daily trend is fully down. Then there are no buys, sometimes for months. In 2021 to 2025 eight coins gave about two signals a week on average, but 6 weeks in 10 had none.
- **GET READY** (alert) announces 7 in 10 buys, typically 15 minutes ahead. 4 in 10 warnings are followed by a buy within 4 hours.

## When a BUY arrives

1. Is the price already below the stop in the message? Skip it.
2. Buy at market. Do not leave a limit order at the blue line; that is a different and weaker rule.
3. Place the stop at once. Keep the stop from the message even if you paid a little more.
4. Sell after 4 hours.
5. Stopped out, and another BUY comes for the same coin? That is part of the plan: the repeat buys earned the most in 2020 to 2025.

**It needs quick hands.** Two minutes late cost up to a third of the profit, five minutes almost half. Acting on phone alerts five minutes late, only between 07:00 and 23:00 in India and with at most three trades at once, left +0.14 R instead of +0.50 R in 2020 to 2024 and +0.06 R instead of +0.42 R in 2025 ([test](../research/experiments/scalp_phone.py)). Orders placed in advance made nothing in 2025. Half of all signals come between 20:30 and 05:30 in India. So by hand it is hardly worth it, even if it recovers. It would be a job for [a program that places the orders by itself](GUIDE.md#automating-it-later).

**Which exit?** *Hold 4 hours* won about 6 in 10 until 2025 and earned more. *Two take-profits* won about 7 in 10, but it needs an order within seconds: two minutes of delay cost half of its profit.

**Know the worst day.** On 10 October 2025 the eight coins gave 29 buys within half an hour and hit 24 stops that day. At 0.2% risk per trade the day ended at +3% of the account if every stop was filled at its price, −1% if stops were filled a quarter of the way down to the candle's low, −5% half way, −13% at the low.

## More messages

| Message | What to do |
| --- | --- |
| **GET READY** | Nothing yet. A fall is three quarters done |
| **fast-fall BUY** with entry, stop and position | The signal |
| **4 hours are over: sell now** | Sell all of it at market |
| **TP1 reached**, **TP2 reached** (only with *Two take-profits*) | Sell half and move the stop to your entry price; then sell the rest |

## Questions

| You see | Why |
| --- | --- |
| No signal for weeks | Normal. A coin is in a full daily downtrend about a third of the time, and then there are none. |
| Very few trades in the report | A free plan loads 5,000 candles: 17 days on a 5-minute chart. |
| You want more scalps | Set *Daily trend up* to 1.0 in the script (`--fall 1.0` in `alerts.py`). That gives about 70% more signals, but each earned less: +0.35 R instead of +0.50 R in 2020 to 2024, +0.14 R instead of +0.36 R in 2025, −0.09 R in 2026. |
