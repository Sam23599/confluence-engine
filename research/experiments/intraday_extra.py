"""Questions about the two survivors that need no new rules: what the extra weekend trades earn on their own, whether weekend falls
really beat weekday falls, how many separate evenings carry the evening buy, and the whole scalp book on one chart (fast fall with
the smaller weekend size plus the evening buy, one position at a time)."""
from intraday_core import *
from intraday_final import A, B, C1, E, without_best

WD = ("weekday fall .5D", "fall", dict(k=.5, days="week"))


def sizes(j):
    """Size of the 4-hour fall in daily ATRs at given candles."""
    sym, tf, i = j; b = lab.bars(sym, tf); D = C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"]))
    return (b["c"][i] - lab.shift(b["c"], 4 * HOUR // b["step"])[i]) / D[i]


if __name__ == "__main__":
    for tf in ("5m", "15m"):
        R = collect(tf, [A, WD, B, C1]); a, w, e, c = (R[k[0]][0].reset_index(drop=True) for k in (A, WD, B, C1))
        a["mv"] = np.concatenate([sizes((s, tf, g.i.to_numpy())) for s, g in a.groupby("sym", sort=False)])
        q = done(a); print(f"\n{tf} weekend falls by size at the signal:", {f"{lo}-{hi}D": f"{q[(-q.mv >= lo) & (-q.mv < hi)].net.mean():+.3f} (n={((-q.mv >= lo) & (-q.mv < hi)).sum()})" for lo, hi in ((.5, .6), (.6, .75), (.75, 1.0), (1.0, 9))})
        print(f"{tf} weekend against weekday falls of half a daily ATR:", lab.diff(a, w))
        z = done(e); day = z.groupby(z.t // DAY).net.agg(["mean", "size"])
        print(f"{tf} evening buy: {len(day)} separate evenings, average of the evening averages {day['mean'].mean():+.3f} (t {day['mean'].mean() / day['mean'].std() * np.sqrt(len(day)):.1f}); evenings with 1-2 coins {day[day['size'] <= 2]['mean'].mean():+.3f} "
              f"({(day['size'] <= 2).sum()}), 3-5 {day[day['size'].between(3, 5)]['mean'].mean():+.3f} ({day['size'].between(3, 5).sum()}), 6+ {day[day['size'] >= 6]['mean'].mean():+.3f} ({(day['size'] >= 6).sum()})")
        book = lab.one_at_a_time(pd.concat([c.assign(rule="fall"), e.assign(rule="evening")], ignore_index=True))
        s = lab.trial("intraday", f"{tf} scalp book: fast fall (weekend .5D) + evening buy", book, dict(parts=["C", "B"]))
        print(f"      years {s['by_year']} | 20-22 {m(book, lambda t: YEAR(t) <= 2022)} 23-24 {m(book, lambda t: YEAR(t) > 2022)} | {without_best(book)} | kept {book.rule.value_counts().to_dict()} R/yr/coin {s['net'] * s['per_year']:.1f}")
        d = done(book); mon = d.groupby(pd.to_datetime(d.t, unit="ms").dt.to_period("M")).net.sum() / 10
        print(f"      months positive {100 * (mon > 0).mean():.0f}% of {len(mon)}, worst month {mon.min():+.1f} R per coin, longest losing run of trades on one coin {max(int((g.net <= 0).astype(int).groupby((g.net > 0).cumsum()).sum().max()) for _, g in d.sort_values('t').groupby('sym'))}")
