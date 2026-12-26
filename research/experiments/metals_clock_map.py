"""First map of the clock effects: average moves by hour of the day, by weekday and by session, without trades or costs. Every number is a plain average of
returns in % of the price; for oil without the days on which the candles change to the next contract. A cell counts as interesting only if it is there in 2009-13 and in 2014-18, in both metals or both oils, and next door too.

    python experiments/metals_clock_map.py          about ten seconds"""
from metals_clock import *
from metals_clock_oil import change_days


def prices(b):
    """Price at every 5-minute mark of every trading day (open of the candle there), as logs; NaN without a candle."""
    D = days(b).copy(); a = b["at"]; P = np.where(a >= 0, np.log(b["o"])[a], np.nan)
    if b["sym"] in OILS: k = np.isin(D.index, change_days()); P[k] = np.nan; D.loc[k, "c"] = np.nan
    return D, P


def tw(x, d):
    """Average in % and its t-value, whole weeks resampled."""
    k = np.isfinite(x); x, d = x[k] * 100, d[k]
    if len(x) < 20: return np.nan, np.nan, len(x)
    w = np.unique((d + 3) // 7, return_inverse=True)[1]; m = x.mean(); s = np.bincount(w, x - m); return m, m / (np.sqrt((s ** 2).sum()) / len(x)), len(x)


if __name__ == "__main__":
    pd.set_option("display.width", 220); cells = 0; H = {}
    print("Average move per hour of the New York clock, % of the price (t over weeks). Both halves: 2009-13 | 2014-18. The closed hour 17:00 is left out.")
    rows = []
    for h in range(1, 24):
        r = {"NY": f"{(17 + h) % 24:02d}:00", "minute": 60 * h}
        for s in M.MARKETS:
            if s not in H: H[s] = prices(M.load(s))
            D, P = H[s]; d, y = D.index.to_numpy(), D.year.to_numpy(); x = P[:, 12 * h + 12] - P[:, 12 * h] if h < 23 else np.log(D.c.to_numpy()) - P[:, 12 * h]
            a, b1, b2 = tw(x, d), tw(x[y < 2014], d[y < 2014]), tw(x[y >= 2014], d[y >= 2014]); cells += 1; r[s] = f"{a[0]:+.3f} ({a[1]:+.1f}) {b1[0]:+.3f}|{b2[0]:+.3f}"
        rows.append(r)
    print(pd.DataFrame(rows).to_string(index=False))
    print("\nThe same by blocks (New York)")
    B = [("night 18:00-03:00", 60, 600), ("  Asia early 18:00-22:30", 60, 330), ("  Asia late 22:30-03:00", 330, 600), ("London 03:00-08:20", 600, 920), ("pit to fix 08:20-10:00", 920, 1020), ("fix to 13:30", 1020, 1230), ("13:30 to 17:00", 1230, 1435)]
    rows = []
    for nm, lo, hi in B:
        r = {"block": nm}
        for s in M.MARKETS:
            D, P = H[s]; d, y = D.index.to_numpy(), D.year.to_numpy(); x = P[:, hi // 5] - P[:, lo // 5]; a, b1, b2 = tw(x, d), tw(x[y < 2014], d[y < 2014]), tw(x[y >= 2014], d[y >= 2014]); cells += 1
            r[s] = f"{a[0]:+.3f} ({a[1]:+.1f}) {b1[0]:+.3f}|{b2[0]:+.3f}"
        rows.append(r)
    r = {"block": "closed hour and gap 17:00-18:05"}
    for s in M.MARKETS:
        D, P = H[s]; d, y = D.index.to_numpy(), D.year.to_numpy(); x = P[:, 13] - np.log(D.c1.to_numpy()); a, b1, b2 = tw(x, d), tw(x[y < 2014], d[y < 2014]), tw(x[y >= 2014], d[y >= 2014]); r[s] = f"{a[0]:+.3f} ({a[1]:+.1f}) {b1[0]:+.3f}|{b2[0]:+.3f}"; cells += 1
    rows.append(r); r = {"block": "whole day, close to close"}
    for s in M.MARKETS:
        D, P = H[s]; d, y = D.index.to_numpy(), D.year.to_numpy(); x = np.log(D.c / D.c1).to_numpy(); a, b1, b2 = tw(x, d), tw(x[y < 2014], d[y < 2014]), tw(x[y >= 2014], d[y >= 2014]); r[s] = f"{a[0]:+.3f} ({a[1]:+.1f}) {b1[0]:+.3f}|{b2[0]:+.3f}"; cells += 1
    rows.append(r); print(pd.DataFrame(rows).to_string(index=False)); print("cells looked at:", cells)
