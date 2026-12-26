"""Which coins may be on the watchlist? The ten with the largest turnover on Binance in the last full month (spot, against USDT).

    python largest.py           once a year, best in the first days of January

Tested with the list of every December from 2018 on, without hindsight: the main edition made +0.40 R per unit of risk on the ten largest coins, above zero in every
year from 2019 to 2026, and much less on smaller ones (research/experiments/by_turnover.py)."""
import re
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, requests

SPOT, FUT, DCX = "https://api.binance.com/api/v3/", "https://fapi.binance.com/fapi/v1/", "https://api.coindcx.com/exchange/v1/derivatives/futures/data/active_instruments"
DEFAULT = "BTC ETH SOL XRP BNB DOGE".split(); bare = lambda x: re.sub(r"^(1000000|1000|1M)(?=[A-Z])", "", x)          # 1000PEPE -> PEPE
STABLE = set("USDC FDUSD TUSD USDP DAI USDE USD1 USDS RLUSD BFUSD XUSD EUR EURI AEUR PAXG XAUT WBTC WBETH BNSOL".split())


def main():
    get = lambda url, **q: requests.get(url, params=q, timeout=60).json()
    coins = {bare(x["baseAsset"]) for x in get(FUT + "exchangeInfo")["symbols"] if x["quoteAsset"] == "USDT" and x["contractType"] == "PERPETUAL" and x["underlyingType"] == "COIN" and x["status"] == "TRADING"} - STABLE       # leaves out shares and other things with a price
    pairs = [x["baseAsset"] for x in get(SPOT + "exchangeInfo")["symbols"] if x["quoteAsset"] == "USDT" and x["status"] == "TRADING" and bare(x["baseAsset"]) in coins]
    month = lambda c: (lambda k: float(k[-2][7]) if len(k) > 1 else 0.0)(get(SPOT + "klines", symbol=c + "USDT", interval="1M", limit=2))
    with ThreadPoolExecutor(8) as ex: vol = dict(zip(pairs, ex.map(month, pairs)))
    try: dcx = {bare(x[2:].removesuffix("_USDT")): x[2:].removesuffix("_USDT") for x in get(DCX, **{"margin_currency_short_name[]": "USDT"})}
    except (requests.RequestException, ValueError): dcx = {}
    now = pd.Timestamp.now(tz="UTC").tz_localize(None); last = now.normalize().replace(day=1) - pd.Timedelta(days=1); rank = sorted(vol, key=vol.get, reverse=True); top = rank[:10]
    print(f"The ten coins with the largest turnover on Binance in {last:%B %Y}:\n")
    for i, c in enumerate(top, 1): print(f"{i:3d}  {c:6s}{vol[c] / 1e9:7.1f} billion USDT   {'CoinDCX futures ' + dcx[c] if c in dcx else 'no CoinDCX futures found':26s}{'in the script' if c in DEFAULT else ''}".rstrip())
    out = [f"{c} (place {rank.index(c) + 1})" if c in rank else c for c in DEFAULT if c not in top]
    print("\nAll six coins of the script are among them." if not out else f"\nOf the script's six coins not among them: {', '.join(out)}.")
    if last.month != 12: print("The tests used the list of each December for the whole next year. Look again in the first days of January, and change the script's coins only then.")
    elif out: print("Replace them in the script's settings by coins of this list. If you are in a trade, finish it first.")


if __name__ == "__main__":
    main()
