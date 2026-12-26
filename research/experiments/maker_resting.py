"""Block 2: bids resting k x ATR(1h) below the last close in a daily uptrend, re-placed every 5m candle or every hour, and the mirror
image: offers above price in a daily downtrend. Out after 4 hours or at the stop. Stop size is part of the grid because fees weigh
more on tight stops."""
from maker_orders import *

G = [dict(name=f"5m bid -{k}U/{ev} stop{s}", tf="5m", k=k, every=ev, stop=s) for ev in ("candle", "hour") for s in (.5, 1.5) for k in (.5, 1.0, 1.5, 2.0, 2.5)]
S = [dict(name=f"5m offer +{k}U/{ev} stop1.5", tf="5m", side=-1, k=k, every=ev, stop=1.5) for ev in ("candle", "hour") for k in (1.0, 2.0)]
F = [dict(name=f"5m bid at 4h fall {k}D", tf="5m", ref="fall", k=k, stop=1.5) for k in (.7, 1.0, 1.25)]
Y = [dict(name=f"5m stop{s} 4h", tf="5m", k=0, stop=s) for s in (.5, 1.5)] + [dict(name="5m short stop1.5 4h", tf="5m", side=-1, k=0, stop=1.5)]

if __name__ == "__main__":
    block("resting", G + S + F, Y, more=[v["name"] for v in F])
