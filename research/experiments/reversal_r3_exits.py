"""Round 3: buy a fall of 0.8 daily ATR within 4 hours while the daily trend is up (15m chart). Which stop and holding time?
Each line is compared with random buys under the same daily trend and the same exits."""
from reversal_run import *

if __name__ == "__main__":
    base = dict(tf="15m", ev=[("mv4", .8)], side=1, trend="up1d", base=True)
    V = [dict(base, name=f"15m mv4 .8 long up1d stop{s} hold{h}", stop=s, hold=h) for s in (1.5, 2.5, 4) for h in (4, 12, 24, 48)]
    run("r3", V)
