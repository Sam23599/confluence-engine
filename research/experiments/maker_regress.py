"""Do the scripts still give the saved trades? Every block is run again in memory (nothing is logged) and compared row for row."""
from functools import partial
import maker_orders as O, maker_fastfall, maker_resting as RS, maker_bands as BD, maker_scalps, maker_hot, maker_through, maker_hotfall
from maker_sim import *

if __name__ == "__main__":
    y = lambda Y: [dict(v, name="random " + v["name"]) for v in Y]
    jobs = dict(fastfall=maker_fastfall.job, resting=partial(O._job, variants=RS.G + RS.S + RS.F, yards=y(RS.Y)), bands=partial(O._job, variants=BD.L + BD.B + BD.K + BD.Q + BD.W + BD.S + BD.R4, yards=y(BD.Y)),
                scalps=maker_scalps.job, hot=maker_hot.job, through=maker_through.job, hotfall=maker_hotfall.job)
    for tag, job in jobs.items():
        old, new = pd.read_pickle(f"{OUT}/{tag}.pkl"), collect(job); bad = []
        for k in new:
            a, b = old[k][0], new[k][0]
            same = len(a) == len(b) and old[k][1] == new[k][1] and np.allclose(a.gross, b.gross) and (a.fill_i.to_numpy() == b.fill_i.to_numpy()).all()
            if not same: bad.append((k, "TRADES DIFFER"))
            elif not np.allclose(a.net, b.net): bad.append((k, f"fees only: {a.net.mean():+.4f} -> {b.net.mean():+.4f}, limit entries {a.lim_in.mean():.2f} -> {b.lim_in.mean():.2f}"))
        print(f"{tag:9s} {len(new):3d} sets compared, not compared: {sorted(set(old) - set(new))}, changed: {len(bad)}"); [print("     ", *x) for x in bad]
