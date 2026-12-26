"""Gold and silver for the live programs.

Their futures (XAUUSDT and XAGUSDT on Binance, XAU and XAG on CoinDCX) trade all week, but while the real market is closed they hardly move. The average
candle shrinks then, and every stop distance with it: with the weekends in, the main edition made half as much on gold in 2021 to 2025. So the closed hours
are left out here, as on the TradingView charts OANDA:XAUUSD and OANDA:XAGUSD: a trading day runs from 18:00 to 17:00 New York time, Monday to Friday, and American holidays end it early."""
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


def short_days(y):
    """Days on which gold stops early or stays shut -> hours after the start of the trading day (18:00 in New York the evening before). American holidays: 14:30,
    on a Friday 13:00; the day after Thanksgiving and Christmas Eve: 13:45; Good Friday, Christmas, New Year: shut. As in the quotes of 2022 to 2026."""
    T, D = pd.Timestamp, lambda n: pd.Timedelta(days=n)
    near = lambda d: d - D(1) if d.dayofweek == 5 else d + D(1) if d.dayofweek == 6 else d                   # a holiday at the weekend is kept on the nearest working day
    nth = lambda m, day, n: T(y, m, 1) + D((day - T(y, m, 1).dayofweek) % 7 + 7 * (n - 1)); thanks = nth(11, 3, 4)
    half = [nth(1, 0, 3), nth(2, 0, 3), T(y, 5, 31) - D(T(y, 5, 31).dayofweek), near(T(y, 6, 19)), near(T(y, 7, 4)), nth(9, 0, 1), thanks]
    out = {d: 19.0 if d.dayofweek == 4 else 20.5 for d in half} | {thanks + D(1): 19.75, T(y, 12, 24): 19.75, T(easter(y)) - D(2): 0.0, near(T(y, 12, 25)): 0.0}
    return out | ({} if T(y, 1, 1).dayofweek == 5 else {near(T(y, 1, 1)): 0.0})


def is_open(t):
    """Is the real market open when the candle that starts at t begins? Shut: Friday 17:00 to Sunday 18:00 in New York, the hour from 17:00, holidays."""
    s = clock(t); day, hours = s // DAY, s % DAY / HOUR
    if not len(s): return np.zeros(0, bool)
    ends = {int(d.timestamp()) // 86_400: h for y in range(1970 + int(day.min() // 366), 1971 + int(day.max() // 365)) for d, h in short_days(y).items()}
    u, k = np.unique(day, return_inverse=True); end = np.array([ends.get(int(d), 23.0) if (d + 3) % 7 < 5 else 0.0 for d in u])[k]
    return hours < end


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
