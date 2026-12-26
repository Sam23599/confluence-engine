"""Order simulator for the "maker" family: resting limit orders with careful fills, and fees that depend on the order type.

Fills
- An order is priced at the close of candle i and lives from candle i+1 for `exp` candles.
- A limit order fills only when price trades THROUGH it by `thr` (0.02%), and always at its own price, never better.
- If the first open is already through the price, the order would cross the spread: it pays the market fee.
- The stop is a market order triggered at touch and is checked before the target. A target never counts in the candle in
  which a limit entry filled. The target is a resting limit and also needs the trade-through.
- One order or position at a time per coin, so every order counted here was placed while flat.
Fees (part of position value): limit 0.02%, market 0.05% + 0.02% slippage. `flat` prices the same trades at 0.14%.
compat=True switches to the fills of lab.simulate (touch, better open) for the comparison in maker_check.py.
"""
import gc, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import pandas as pd
import numba as nb
import lab
import candidates as C

LIMIT, MARKET, THR, H = 0.0002, 0.0007, 0.0002, 3_600_000
OUT = os.environ.get("MAKER_OUT", os.path.join(tempfile.gettempdir(), "maker_out"))       # trades of every variant, for later slicing
os.makedirs(OUT, exist_ok=True)


@nb.njit(cache=True)
def _run(o, h, l, c, line, I, D, PX, SL, EXP, TP, hold, thr, compat, fallback, wait):
    n, m, free = len(c), len(I), -1
    R = np.full((m, 11), np.nan)       # fill_i, exit_i, entry, risk, exit price, why, limit in, limit out, best, worst, state
    for k in range(m):
        i, d, sl = I[k], D[k], SL[k]
        R[k, 10] = -2                                                    # busy: another order or position was open
        if i < free:
            continue
        lim = not np.isnan(PX[k]); ref = PX[k] if lim else c[i]
        risk = (ref - sl) * d
        free = i + 1; R[k, 10] = -3                                      # not a valid order
        if not risk > 0 or i + 1 >= n:
            continue
        R[k, 10] = -1                                                    # placed, not filled
        fi, e, mk = i + 1, o[i + 1], False
        if lim:
            fi, last = -1, min(i + EXP[k], n - 1)
            need = ref if compat else ref * (1 - d * thr)
            for j in range(i + 1, last + 1):
                if (l[j] <= need) if d == 1 else (h[j] >= need):
                    fi, e = j, ref
                    if compat:
                        e = min(ref, o[j]) if d == 1 else max(ref, o[j])
                    mk = not (j == i + 1 and ((o[j] < need) if d == 1 else (o[j] > need)))
                    break
            if fi < 0:
                free = last
                if not fallback or last + 1 >= n:
                    continue
                fi, e, mk, lim = last + 1, o[last + 1], False, False     # not filled in time: buy at market, same stop distance
                sl = e - d * risk
        if (e - sl) * d <= 0:
            free = fi
            continue
        tp = ref + d * TP[k] * risk if TP[k] > 0 else np.nan
        best, worst, why, xi, xp, mx, rest, j0 = e, e, 7, n - 1, c[n - 1], False, np.nan, 0
        for j in range(fi, n):
            if (l[j] <= sl) if d == 1 else (h[j] >= sl):
                xp = o[j] if j > fi and ((o[j] < sl) if d == 1 else (o[j] > sl)) else sl
                why, xi = 1, j
                worst = min(worst, xp) if d == 1 else max(worst, xp)
                break
            can = (not lim) or j > fi
            if can:
                best = max(best, h[j]) if d == 1 else min(best, l[j])
            worst = min(worst, l[j]) if d == 1 else max(worst, h[j])
            goal = rest if not np.isnan(rest) else (line[j - 1] if len(line) else tp)
            if can and not np.isnan(goal):
                x = goal if compat else goal * (1 + d * thr)
                if (h[j] >= x) if d == 1 else (l[j] <= x):
                    why, xi, xp, mx = 3, j, goal, True
                    if not np.isnan(rest):
                        why = 4
                    break
            if hold > 0 and j - fi >= hold:
                if wait > 0 and np.isnan(rest):                          # time is up: rest a limit at this close first
                    rest, j0 = c[j], j
                elif wait == 0 or j - j0 >= wait:
                    why, xi, xp = 4, j, c[j]
                    break
        free = xi
        R[k, 0], R[k, 1], R[k, 2], R[k, 3], R[k, 4], R[k, 5] = fi, xi, e, risk, xp, why
        R[k, 6], R[k, 7] = 1.0 if mk else 0.0, 1.0 if mx else 0.0
        R[k, 8], R[k, 9], R[k, 10] = (best - e) * d / risk, (worst - e) * d / risk, 1.0
    return R


def trade(b, ev, tp=0.0, hold=4.0, thr=THR, compat=False, fallback=False, wait=0.0, line=None):
    """ev: i, dir, sl and optionally px (limit price), exp (candles it lives). tp in R (0 = none), hold and wait in hours.
    line: moving target, one price per candle, used from the candle after it was known. Returns (filled trades, orders placed)."""
    m = len(ev); per = lambda x: int(round(x * H / b["step"]))
    get = lambda q, v, ty: ev[q].to_numpy(ty) if q in ev else np.full(m, v, ty)
    r = _run(b["o"], b["h"], b["l"], b["c"], np.empty(0) if line is None else np.asarray(line, float), get("i", 0, np.int64), get("dir", 1, np.int64),
             get("px", np.nan, float), get("sl", np.nan, float), get("exp", 1, np.int64), get("tpR", tp, float), per(hold), thr, compat, fallback, per(wait))
    f = r[:, 10] == 1; placed = int((r[:, 10] >= -1).sum()); r = r[f]
    i = get("i", 0, np.int64)[f]; d = get("dir", 1, np.int64)[f]
    t = pd.DataFrame(dict(sym=b["sym"], tf=b["tf"], i=i, t=b["t"][i], dir=d, fill_i=r[:, 0].astype(int), exit_i=r[:, 1].astype(int), entry=r[:, 2],
                          risk=r[:, 3], xp=r[:, 4], why=np.array(lab.WHY, dtype=object)[r[:, 5].astype(int)], lim_in=r[:, 6] == 1, lim_out=r[:, 7] == 1,
                          mfe=r[:, 8], mae=r[:, 9], filled=True))
    t["gross"] = (t.xp - t.entry) * t.dir / t.risk
    t["lev"] = t.entry / t.risk                                          # cost in R = cost as a fraction x lev
    t["hold_h"] = (t.exit_i - t.fill_i + 1) * b["step"] / H
    t["net"] = fees(t)
    return t, placed


def fees(t, limit=LIMIT, market=MARKET):
    """Net R when limit fills cost `limit` and market fills cost `market` (fee plus slippage), each per side."""
    return t.gross - (np.where(t.lim_in, limit, market) + np.where(t.lim_out, limit, market)) * t.lev


def flat(t, cost=lab.COST): return t.gross - cost * t.lev


def coin(sym, tf):
    """Candles and the readings most rules need; higher timeframes with TradingView's non-repainting timing."""
    b = lab.bars(sym, tf)
    b["U"] = C.atr1h(b); b["D"] = C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"]))
    b["day"], b["h4"] = C.ind(b, "1d", C.daily_up), C.ind(b, "4h", C.tr4)
    ok = (b["t"] >= lab.START) & np.isfinite(b["U"]) & np.isfinite(b["D"]); ok[:lab.WARMUP[tf]] = False; ok[-2:] = False
    b["ok"] = ok
    return b


def collect(job, syms=lab.MAJORS, workers=2):
    """job(sym) -> {name: (trades, orders placed)}; one coin at a time in two processes."""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(workers) as ex:
        parts = list(ex.map(job, syms))
    gc.collect()
    return {k: (pd.concat([p[k][0] for p in parts], ignore_index=True), sum(p[k][1] for p in parts)) for k in parts[0]}


def less_best(t, k=5):
    """Average net R without the k best calendar weeks."""
    w = t.t // lab.WEEK; g = t.groupby(w).net.sum().nlargest(k).index
    return t[~w.isin(g)].net.mean()


def halves(t):
    y = pd.to_datetime(t.t, unit="ms").dt.year; f = lambda m: f"{t[m].net.mean():+.3f}({int(m.sum())})" if m.any() else "-"
    return f"{f(y <= 2022)} {f(y >= 2023)}"


def report(name, res, params, family="maker", more=False):
    """Log a variant and print it: orders, fill rate, result with limit fees, the same trades at 0.14%, break-even cost."""
    t, placed = res; t = t[t.why != "END"]
    if len(t) < 5:
        lab.trial(family, name, t, params, quiet=True); print(f"{name:44s} n={len(t)}"); return {}
    be = 100 * t.gross.mean() / t.lev.mean(); paid = 100 * (t.gross - t.net).mean() / t.lev.mean(); f14 = flat(t).mean()
    s = lab.trial(family, name, t, dict(params, orders=placed, fill_rate=round(len(t) / max(placed, 1), 4), net_flat14=round(f14, 4), breakeven_pct=round(be, 4), paid_pct=round(paid, 4)), quiet=True)
    s.update(be=be, paid=paid, net14=f14, fill=len(t) / max(placed, 1), Ryr=s["per_year"] * s["net"])
    print(f"{name:44s} n={s['n']:6d} {s['per_year']:5.0f}/yr fill={100 * s['fill']:5.1f}% win={s['win']:4.1f} gross={s['gross']:+.3f} net={s['net']:+.3f} [{s['lo']:+.3f},{s['hi']:+.3f}] t={s['t']:+5.1f} "
          f"PF={s['pf']:.2f} at.14={f14:+.3f} b/e={be:+.3f}% paid={paid:.3f}% R/yr={s['Ryr']:+5.1f} coins+={s['coins_pos']}/{s['coins']} halves {halves(t)}", flush=True)
    if more:
        q = t.groupby("dir").net.agg(["mean", "size"]); print(" " * 8, "years", s["by_year"], "| sides", {int(k): (round(v["mean"], 3), int(v["size"])) for k, v in q.iterrows()},
              f"| without best 5 weeks {less_best(t):+.3f} | exits", t.why.value_counts(normalize=True).round(2).to_dict(), f"| cost paid {(t.gross - t.net).mean():.3f} R | hold {t.hold_h.median():.1f}h")
    return s


def save(tag, R): pd.to_pickle(R, os.path.join(OUT, tag + ".pkl"))
