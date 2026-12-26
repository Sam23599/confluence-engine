"""Shorts study, part 6: the early-exit idea on longs. Leave a long after a very fast rise? Discovery data, 1h.

    python shorts_longs.py

Out at the next open once the close is k daily ATRs above the close four hours before. All four rules, long side only.
"""
from shorts_core import *
from shorts_exits import table

RISE = lambda k: (lambda R: np.nan_to_num(R["fall4"]) <= -k)

if __name__ == "__main__":
    B = Bench()
    table(B, "long", {f"leave after a 4h rise of {k} daily ATR": dict(cover=RISE(k)) for k in (0.8, 1.25)})
