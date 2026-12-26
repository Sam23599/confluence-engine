# Research

The test bench behind [`VERSIONS.md`](../VERSIONS.md). Results and conclusions are there; this page says how to run things again.

```bash
pip install numba scipy scikit-learn matplotlib pyarrow
cd research
python get_history.py              # 5-minute candles of 28 coins, about 20 minutes and 1 GB
python make_split.py               # cut the discovery set out of them
python test_no_lookahead.py        # readings must not change when later candles are removed
python v1_events.py discovery      # every setup of version 1, needed by the scoreboard
python scoreboard.py discovery     # one table for all versions
```

| File | What it does |
| --- | --- |
| `lab.py` | Candles, trade simulation, statistics, and `lab.trial()`, which writes every variant to `registry.jsonl` |
| `evaluate.py` | The parts of the data: discovery, the two checks, the old years |
| `candidates.py`, `feats.py`, `experiments/` | Ideas that were tried. Each file says at the top what it asks |
| `scoreboard.py`, `yardsticks.py` | All versions side by side, and what random entries earn under the same conditions |
| `get_before_2018.py`, `experiments/before_2018.py` | The second exam: Bitfinex candles from 2013 to 2017 |
| `get_commodities.py`, `experiments/commodities.py` | The third exam: gold, silver and oil from 2009 on |
| `experiments/by_turnover.py`, `scalp_by_turnover.py`, `turnover_futures.py` | Both editions on the coins that were large at the time, dead ones included; on futures prices with funding |
| `experiments/what_is_left.py`, `gold_funding.py`, `which_list.py`, `mark_price.py` | What a CoinDCX trader with four looks a day keeps once every cost is paid; the gold exam with funding; which markets belong on the list; stops triggered by the mark price (does not apply to coin futures on CoinDCX) |
| `experiments/marks_main.py`, `small_account.py` | Waiting orders to open and fixed targets instead of joining by hand; which signals are large enough for a small account |
| `metals_lab.py`, `experiments/metals_*.py` | Round 4: day trades on gold, silver and oil, with their own three parts, costs and marks |
| `get_futures.py`, `funding.py`, `perps_check.py` | The versions on futures prices, with the funding really paid |
| `coindcx_costs.py` | Real cost of market orders on CoinDCX futures, from its public order book |
| `risk_simulation.py` | Where the risk table in the main README comes from |
| `open_lockbox.py`, `verdict.py` | The final check on sealed data |
| `make_charts.py` | The pictures in the docs |
| `pine_runner/` | Runs the Pine scripts outside TradingView (`npm install` first). `compare_v2.py` compares every trade with the Python engine, `check_watchlist.py` the alerts, `check_metals.py` gold and silver on a chart that never closes, `live_pine.py` runs them on live candles, `dashboard.mjs` fills the dashboard. Whether TradingView accepts a changed script only its Pine Editor can tell: paste it there. Its [terms](https://www.tradingview.com/policies/) do not allow a program to ask |

**Sealed folders:** `lockbox`, `all`, `metals-check` and `metals-final` under `data/research/` have no access rights, so that nobody tunes on them by accident. `chmod 700 data/research/all` opens one, `chmod 000` closes it again. `metals-final` (day trades on gold, silver and oil, 2023 to 2026) has never been used and can still serve as an honest last test.

## Testing a new idea

1. Write down the rule and what would count as success before the first run.
2. Test it on the discovery set only, through `lab.trial()`, next to random entries with the same exits. For crash buys the yardstick is harder: it must beat *asking for a deeper fall* at the same number of trades.
3. Only then look at the two checks. They have been looked at more than 200 times already, so a pass there means little. New candles and live trades are the real test.
