"""Gold and silver for the live programs.

Their futures (XAUUSDT and XAGUSDT on Binance, XAU and XAG on CoinDCX) trade all week, but while the real market is closed they hardly move. The average
candle shrinks then, and every stop distance with it: with the weekends in, the main edition made half as much on gold in 2021 to 2025. So the closed hours
are left out here, as on the TradingView charts OANDA:XAUUSD and OANDA:XAGUSD: a trading day runs from 18:00 to 17:00 New York time, Monday to Friday."""
import numpy as np, pandas as pd
from dateutil.easter import easter

COINS = ("XAUUSDT", "XAGUSDT")
ALIAS = dict(GOLD="XAU", SILVER="XAG", XAUUSD="XAU", XAGUSD="XAG")
HOUR, DAY = 3_600_000, 86_400_000
_hours: dict = {}                                       # coin -> (asked from, hourly candles so far)


def clock(t):
    """Time in ms on a clock whose days start when gold opens: 18:00 in New York is 00:00."""
    ny = pd.to_datetime(np.atleast_1d(np.asarray(t, "int64")), unit="ms", utc=True).tz_convert("America/New_York").tz_localize(None)
    return (ny + pd.Timedelta(hours=6)).astype("datetime64[ms]").astype("int64").to_numpy()


def is_open(t):
    """Is the real market open in the candle that starts at t? Closed: Friday 17:00 to Sunday 18:00, the hour from 17:00, Christmas, New Year, Good Friday."""
    s = clock(t); day = s // DAY; date = pd.to_datetime(day * DAY, unit="ms")
    friday = {pd.Timestamp(easter(y)) - pd.Timedelta(days=2) for y in range(date.year.min(), date.year.max() + 1)} if len(date) else ()
    off = date.isin(list(friday)) | ((date.month == 12) & (date.day == 25)) | ((date.month == 1) & (date.day == 1))
    return ~(((day + 3) % 7 >= 5) | (s % DAY >= 23 * HOUR) | np.asarray(off))


def candles(get, coin, tf, start, now):
    """Closed candles from `start` on: time in UTC, open, high, low, close. get(coin, timeframe, start) downloads the futures' own candles."""
    if tf == "5m": a = get(coin, tf, start); return a[is_open(a[:, 0])] if len(a) else a
    since, h = _hours.get(coin, (None, None))
    if h is None or start < since: since, h = start, get(coin, "1h", start)
    elif len(h): h = np.concatenate([h, get(coin, "1h", int(h[-1, 0]) + HOUR)])
    _hours[coin] = since, h; a = h[h[:, 0] >= start]; a = a[is_open(a[:, 0])] if len(a) else a
    if tf == "1h" or not len(a): return a
    step = {"4h": 4, "1d": 24}[tf] * HOUR; s = clock(a[:, 0]); i = np.flatnonzero(np.r_[True, np.diff(s // step) != 0]); z = np.r_[i[1:], len(a)] - 1
    b = np.column_stack([a[i, 0], a[i, 1], np.maximum.reduceat(a[:, 2], i), np.minimum.reduceat(a[:, 3], i), a[z, 4]])
    return b[(s[i] % step == 0) & (a[i, 0] + step <= now)]                            # whole candles only
