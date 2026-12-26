"""Part (a): more signals. First the plain rule at different sizes (the line every other idea has to beat at the same number of
trades), then one rule for all windows, then small falls (0.5 to 0.9 daily ATR) split by signs of exhaustion.
All: 5m chart, strict daily uptrend, stop 1.5 ATR of 1h, out after 4 hours."""
from fallmore_core import *

UP = "sig & T==1 & "


def versus(a, b):
    """What a looser rule a does to the trades of the base rule b: same trade kept, base trade blocked by an earlier one, new trades."""
    a, b = done(a), done(b); kept = blocked = 0; new = np.ones(len(a), bool); a = a.reset_index(drop=True)
    for s, q in b.groupby("sym"):
        w = a[a.sym == s]; i0, i1, ix = w.i.to_numpy(), w.exit_i.to_numpy(), w.index.to_numpy()
        for i, x in zip(q.i, q.exit_i):
            hit = (i0 < x) & (i1 > i); new[ix[hit]] = False
            if (i0 == i).any(): kept += 1
            elif hit.any(): blocked += 1
    return dict(kept=kept, blocked=blocked, new=int(new.sum()), new_net=float(a.net[new].mean()) if new.any() else np.nan)


def line_at(S, names, n):
    """Net R of the plain rule at n trades a year, read off between the sizes that were run."""
    p = sorted((S[k]["a_year"], S[k]["net"]) for k in names); return float(np.interp(np.log(n), np.log([x for x, _ in p]), [y for _, y in p]))


if __name__ == "__main__":
    ks = (.5, .6, .7, .8, .9, 1.0, 1.1, 1.25, 1.5)
    V = [dict(name=f"plain 4h {k}", q=UP + f"f4>={k}") for k in ks]
    R, S = run("a", V); plain = [v["name"] for v in V]; base = R["plain 4h 1.0"]
    pd.to_pickle({k: {x: S[k][x] for x in ("a_year", "net", "R_year")} for k in plain}, f"{OUT}/plain_5m.pkl")
    print("\none size for all windows: fall over w hours >= k x (w/4)^0.2 daily ATR")
    V2 = [dict(name=f"{s} {k}", q=UP + f"{s}>={k}") for s in ("Smid", "Sall") for k in (.8, .9, 1.0, 1.1, 1.25)]
    R2, S2 = run("a", V2)
    for v in V2:
        n = v["name"]; q = versus(R2[n], base)
        print(f"   {n:12s} plain rule at the same count {line_at(S, plain, S2[n]['a_year']):+.3f} -> {S2[n]['net'] - line_at(S, plain, S2[n]['a_year']):+.3f} | base trades kept {q['kept']} blocked {q['blocked']} | new trades {q['new']} at {q['new_net']:+.3f}")
    print("\nsmall falls only (0.5 to 0.9), split by signs of exhaustion")
    band = UP + "f4>=.5 & f4<.9 & "
    Q = dict(all="f4>0", vr_lt2="vr<2", vr_2to5="vr>=2 & vr<5", vr_ge5="vr>=5", vrh_lt2="vrh<2", vrh_2to4="vrh>=2 & vrh<4", vrh_ge4="vrh>=4", rsi_ge30="rsi>=30", rsi_20to30="rsi>=20 & rsi<30", rsi_lt20="rsi<20",
             tk1_no="tk1==0", tk1_yes="tk1==1", tk7_no="tk7==0", tk7_yes="tk7==1", above_e200h="e200h<=0", below_e200h="e200h>0 & e200h<1", far_below_e200h="e200h>=1", e50h_lt1="e50h<1", e50h_ge1="e50h>=1",
             last_hour_most="f1>=.7*f4", last_hour_little="f1<.35*f4")
    R3, S3 = run("a band .5-.9", [dict(name=k, q=band + x) for k, x in Q.items()])
    for k in Q: print(f"   {k:18s} plain rule at the same count {line_at(S, plain, S3[k]['a_year']):+.3f} -> {S3[k]['net'] - line_at(S, plain, S3[k]['a_year']):+.3f}")
