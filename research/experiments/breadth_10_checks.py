"""Breadth 10: last checks. (a) Company on the 15m chart. (b) Buying again after a stop: the worst day had 28 trades because the signal stays on
while price keeps falling. (c) Yardstick: the same signals moved by whole days, still in a daily uptrend, with the same exits. (d) Risk of the
caps measured on the ten worst days, not only on the single worst one. Risk figures of (d) belong to variants that were already counted."""
from breadth_lib import *
from breadth_8_company import add_company
from breadth_7_crowding import capped, curve, show, STEP, HOUR, DAY
from candidates import ind, atr1h, daily_up


def cooled(d, m, cap=99, cool_h=4):
    """capped() with a pause: after a stop the coin is not bought again for cool_h hours."""
    s = d[np.asarray(m, bool) & d.filled.to_numpy()].sort_values(["t", "f4"], ascending=[True, False]); keep, open_, wait = [], {}, {}
    for ix, t, sym, out, why in zip(s.index, s.t, s.sym, s.t_out, s.why):
        now = t + STEP; open_ = {k: v for k, v in open_.items() if v > now}
        if sym not in open_ and len(open_) < cap and wait.get(sym, 0) <= now:
            keep.append(ix); open_[sym] = out
            if why == "SL": wait[sym] = out + int(cool_h * HOUR)
    return d.loc[keep]


def slid(t, days):
    """The trades of t moved by a number of days, kept if the coin's daily trend is up there too."""
    box = []
    for s, x in t.groupby("sym"):
        b = lab.bars(s, "5m"); c = b["c"]; T, U = ind(b, "1d", daily_up), atr1h(b)
        for k in days:
            i = np.searchsorted(b["t"], x.t.to_numpy() + k * DAY); i = np.unique(i[(i < len(c) - 60) & (i > lab.WARMUP["5m"])]); i = i[(T[i] == 1) & np.isfinite(U[i])]
            q = lab.simulate(b, pd.DataFrame(dict(i=i, dir=1, sl=c[i] - 1.5 * U[i])), lab.Exits(0, 0, 0, max_bars=48), U); q["tf"] = f"{k:+d}"; box.append(lab.one_at_a_time(q))
    q = pd.concat(box, ignore_index=True); q["yr"] = pd.to_datetime(q.t, unit="ms").dt.year; return q


def risk(nm, t):
    c = curve(t); h = ok(t); r = h.net.groupby(h.t_out // DAY).sum().sort_values(); no = h[h.t_out // DAY != r.index[0]]; c2 = curve(no)
    print(f"  {nm:34s} n {len(h):5d} net {h.net.mean():+.3f} | R a year {c['per_year']:+.0f} worst day {c['worst_day']:+.1f}, mean of the ten worst days {r.head(10).mean():+.1f} | drawdown {c['dd']:.1f} (without the worst day {c2['dd']:.1f}) | losing days {100 * (r < 0).mean():.0f}% of {len(r)}")


if __name__ == "__main__":
    print("(a) 15m chart"); q = add_company(load(tf="15m"), "15m"); u = (q["T"] == 1) & (q.f4 >= 1)
    A = take(q, u & (q.q100 >= 1), "15m f4>=1, 1+ of the four references", dict(k=1, q100=1)); B = take(q, u & (q.q100 == 0), "15m f4>=1, none of the four references", dict(k=1, q100=0)); versus(A, B, "in company over alone")
    y, k = matched(q, len(A), name="15m company", quiet=True); print(f"        plain rule with k {k:.2f}: {ok(y).net.mean():+.3f} R on {len(y)} trades"); versus(A, y, "over the plain rule")
    d = add_company(load()); base = (d["T"] == 1) & (d.f4 >= 1); t = ok(lab.one_at_a_time(d[base])).sort_values(["sym", "t_in"])
    print("\n(b) buying again after a stop"); pw, po = t.groupby("sym").why.shift(), t.groupby("sym").t_out.shift(); again = (pw == "SL") & (t.t_in - po <= 4 * HOUR)
    a = take(t, again, "5m f4>=1, bought again within 4h of a stop", dict(again=1)); f = take(t, ~again, "5m f4>=1, not after a stop", dict(again=0)); versus(a, f, "again minus fresh")
    x = t[(t.t_out // DAY) == pd.Timestamp("2024-03-05", tz="UTC").value // 10 ** 6 // DAY]; print("  5 March 2024:", len(x), "trades,", (x.why == "SL").sum(), "stopped,", round(x.net.sum(), 1), "R; trades per coin", x.groupby("sym").size().to_dict())
    P = show("5m f4>=1, pause 4h after a stop", cooled(d, base), dict(k=1, pause_h=4)); Q = show("5m f4>=1, pause 4h after a stop, cap 3", cooled(d, base, 3), dict(k=1, pause_h=4, cap=3))
    print("\n(c) the same signals moved by whole days"); s = slid(t, (-7, -5, -3, 3, 5, 7)); lab.trial("breadth-yardstick", "5m f4>=1 moved by 3, 5, 7 days", s, dict(days=[-7, -5, -3, 3, 5, 7])); versus(t, s, "real over moved")
    print("\n(d) risk"); risk("no cap", t)
    for c in (1, 2, 3, 4, 5): risk(f"cap {c}", capped(d, base, c))
    risk("pause after a stop, no cap", P); risk("pause after a stop, cap 3", Q); risk("company 1+ of four, cap 3", capped(d, base & (d.q100 >= 1), 3)); risk("own fall >= 1.25, cap 3", capped(d, (d["T"] == 1) & (d.f4 >= 1.25), 3))
