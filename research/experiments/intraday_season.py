"""Two last questions about the evening buy, 5m chart: does it need the weekday filter (one new variant), and is it a winter effect
or tied to New York's clock (a split of trades already counted: April to October against November to March)?"""
from intraday_core import *
from intraday_final import B, E

NY17, NY17W, WE = ("B at 17:00 New York", "late", dict(E, at=17, ny=True)), ("22h", "late", dict(E, at=22)), ("evening buy 21h .5D at weekends", "late", dict(E, days="weekend"))

if __name__ == "__main__":
    R = collect("5m", [B, NY17, NY17W, WE])
    report("5m", WE[0], *R[WE[0]], dict(fn="late", **WE[2]))
    mo = lambda t: pd.to_datetime(t.t, unit="ms").dt.month
    for n, nm in ((B[0], "21:00 UTC"), (NY17W[0], "22:00 UTC"), (NY17[0], "17:00 New York (21:00 UTC in summer, 22:00 in winter)")):
        t = R[n][0]; y = R[n][1]; s, w = (lambda t: mo(t).between(4, 10)), (lambda t: ~mo(t).between(4, 10))
        print(f"{nm}: Apr-Oct {m(t, s)} random {m(y, s)} | Nov-Mar {m(t, w)} random {m(y, w)}")
