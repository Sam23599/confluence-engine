"""Round 4: the rebound happens within about 4 hours. How short can the hold be, does it exist on the short side or against the
daily trend, on the other charts, at other strengths, and does it survive entering one candle later?"""
from reversal_run import *

if __name__ == "__main__":
    B = dict(tf="15m", ev=[("mv4", .8)], side=1, trend="up1d", stop=1.5, hold=4, base=True)
    v = lambda name, **k: dict(B, name=name, **k)
    V = [v("15m long up1d hold1", hold=1), v("15m long up1d hold2", hold=2), v("15m long up1d hold8", hold=8),
         v("15m long DOWN1d hold4", trend="dn1d"),
         v("15m short dn1d hold4", side=-1, trend="dn1d"), v("15m short UP1d hold4", side=-1, trend="up1d"),
         v("5m long up1d hold4", tf="5m"), v("1h long up1d hold4", tf="1h"),
         v("5m long up1d hold4 delay1", tf="5m", delay=1, base=False), v("15m long up1d hold4 delay1", delay=1, base=False), v("1h long up1d hold4 delay1", tf="1h", delay=1, base=False),
         v("15m long up1d hold4 k.5", ev=[("mv4", .5)], base=False), v("15m long up1d hold4 k.65", ev=[("mv4", .65)], base=False),
         v("15m long up1d hold4 k1", ev=[("mv4", 1)], base=False), v("15m long up1d hold4 k1.25", ev=[("mv4", 1.25)], base=False),
         v("15m long up1d hold4 mv1 .5", ev=[("mv1", .5)], base=False), v("15m long up1d hold4 mv24 1", ev=[("mv24", 1)], base=False)]
    run("r4", V, years=True)
