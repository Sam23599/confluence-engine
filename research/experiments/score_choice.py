"""Was the choice of the eight readings lucky?   python score_choice.py
1 the same rule with 100 random sets of eight trend readings out of the 21 available (a spread, not a search)
2 one reading alone   3 no score: always long / always short with the same stop, closed after 72 hours
"""
from score_checks import *
POOL = ["move4h", "macd4h", "macd1d", "rsi4h", "rsi1d", "tr4h", "tr1d", "tr1h", "mom1d", "rsi1h", "dist1h", "macd1h", "mom7d", "pos1d", "pos7d", "pos30d", "btc1d", "btc7d", "btctr", "btctr4", "btctrd"]

if __name__ == "__main__":
    DD = {s: hourly(s) for s in lab.MAJORS}; rng = np.random.default_rng(8)
    run = lambda names: (lambda q: q[q.why != "END"])(pd.concat([flip(s, 30, -30, 5, 0, D=DD[s], names=names) for s in lab.MAJORS]))
    rows = []
    for _ in range(100):
        q = run(list(rng.choice(POOL, 8, replace=False))); z = lab.summary(q, boot=0); yr = year(q.t)
        rows.append((z["net"], z["t"], z["per_year"], q[yr <= 2022].net.mean(), q[yr >= 2023].net.mean(), q[q.dir == 1].net.mean(), q[q.dir == -1].net.mean(), q.net.sum() / 48.4))
    R = pd.DataFrame(rows, columns=["net", "t", "per_year", "net_20_22", "net_23_24", "long", "short", "R_per_coin_year"]); print("100 random sets of eight\n" + R.quantile([0, .05, .25, .5, .75, .95, 1]).round(2).to_string())
    q = run(READ); print("the chosen eight:", lab.summary(q, boot=0)["net"], "t", lab.summary(q, boot=0)["t"], "R per coin and year", round(q.net.sum() / 48.4, 1))
    for one in ("rsi4h", "pos30d", "pos7d", "tr4h", "btctr", "macd1d"):
        lab.trial(FAM, f"1h flip exit, {one} alone", pd.concat([flip(s, 30, -30, 5, 0, D=DD[s], names=[one]) for s in lab.MAJORS]), dict(names=[one]))
    for side, nm in ((1, "long"), (-1, "short")):
        lab.trial(FAM, f"1h always {nm}, stop 5, closed after 72h", pd.concat([always(s, side, lab.Exits(tp1R=0, tp2R=0, max_bars=72), 5) for s in lab.MAJORS]), dict(side=side, stop=5, hours=72))
