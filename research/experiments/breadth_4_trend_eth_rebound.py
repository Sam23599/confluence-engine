"""Breadth 4: other contexts for falls of at least 1.0 daily ATR in 4 hours: own against Bitcoin's daily trend, Ethereum's fall, the fall beyond
the coin's usual reaction to Bitcoin (beta), and whether Bitcoin's last 5m candle already closed up (buying only then is the same as waiting
for Bitcoin's first up close, because the fall condition stays true for a while)."""
from breadth_lib import *

d = load(); up, deep, alt = d["T"] == 1, d.f4 >= 1, d.sym != "BTCUSDT"
print("own daily trend x Bitcoin's daily trend (coins other than Bitcoin)")
for a, m in (("own up", up), ("own not up", d["T"] < 1)):
    for b_, q in (("BTC up", d.B_T == 1), ("BTC mixed", d.B_T == 0), ("BTC down", d.B_T == -1)):
        take(d, alt & deep & m & q, f"5m f4>=1 {a}, {b_}", dict(own=a, btc=b_))
print("\nBitcoin's last 5m candle")
A = take(d, alt & up & deep & (d.B_up == 1), "5m f4>=1 BTC last candle up", dict(B_up=1))
B = take(d, alt & up & deep & (d.B_up == 0), "5m f4>=1 BTC last candle down", dict(B_up=0)); versus(A, B, "up minus down")
take(d, alt & up & deep & (d.B_up == 0) & (d.up == 0), "5m f4>=1 BTC and own last candle down", dict(B_up=0, up=0))
for c, who, txt in (("E_f4", ~d.sym.isin(["ETHUSDT"]), "Ethereum's 4h fall"), ("res4", alt, "fall beyond beta x Bitcoin")):
    base = up & deep & who; e1, e2 = np.nanquantile(d.loc[base, c], [1 / 3, 2 / 3]); print(f"\n{txt}, edges {e1:.2f} / {e2:.2f}")
    T = [take(d, base & p, f"5m f4>=1 x {c} {q}", dict(reading=c, part=q, e1=float(e1), e2=float(e2))) for q, p in (("low", d[c] <= e1), ("mid", (d[c] > e1) & (d[c] <= e2)), ("high", d[c] > e2))]
    versus(T[2], T[0], "high minus low")
