"""Blocks 3 and 4: bids at (or a bit below) the low of the last closed 4h or daily candle, and fades of the Bollinger and Keltner
bands placed as resting limits, re-placed every candle. Exits: after 4 hours, or a resting target at the middle line.
The middle-line exits have no random yardstick: from a random candle that target is often already behind the price, so the comparison
is not fair (a first attempt was logged as "random 5m bb to mid stop1.5"; ignore it). They lose before fees anyway."""
from maker_orders import *

L = [dict(name=f"5m bid at {r} low -{k}U", tf="5m", ref=r, k=k) for r, ks in (("low4", (0, .25, .5)), ("low1d", (0, .5))) for k in ks]
B = [dict(name=f"5m bb{k} {'to mid' if ln else '4h'}", tf="5m", ref="bb", k=k, line=ln) for ln in (False, True) for k in (2, 2.5, 3, 4)]
K = [dict(name=f"5m kc{k} {'to mid' if ln else '4h'}", tf="5m", ref="kc", k=k, line=ln) for ln in (False, True) for k in (3, 5)]
Q = [dict(name=f"15m bb{k} {'to mid' if ln else '4h'}", tf="15m", ref="bb", k=k, line=ln) for ln in (False, True) for k in (2, 3)]
W = [dict(name="5m bb3 4h stop3", tf="5m", ref="bb", k=3, stop=3.0), dict(name="5m bb3 to mid stop3", tf="5m", ref="bb", k=3, stop=3.0, line=True)]
S = [dict(name=f"5m short bb3 {'to mid' if ln else '4h'}", tf="5m", side=-1, ref="bb", k=3, line=ln) for ln in (False, True)]
R4 = [dict(name=f"5m bb3 4h regime {g}", tf="5m", ref="bb", k=3, reg=g) for g in ("h4", "both", "dip", "none")]
Y = [dict(name="15m stop1.5 4h", tf="15m", k=0), dict(name="5m stop3 4h", tf="5m", k=0, stop=3.0),
     dict(name="5m stop1.5 4h dip", tf="5m", k=0, reg="dip"), dict(name="5m stop1.5 4h h4", tf="5m", k=0, reg="h4")]

if __name__ == "__main__":
    block("bands", L + B + K + Q + W + S + R4, Y)
