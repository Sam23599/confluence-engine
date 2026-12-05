"""Forward (paper) tracker: logs every setup the engine finds on live Binance candles, then follows it.

    python live_tracker.py                    track the 15m chart until stopped (Ctrl-C); safe to restart,
                                              state is rebuilt from the ledger
    python live_tracker.py --tf 5m,15m,1h     track several chart timeframes at once (5m, 15m, 1h)
    python live_tracker.py --once [--tf ...]  update the candle files and exit (no tracking)

No orders are sent and no API key is used. Each time a candle closes, the tracker re-runs the
engine on the updated history and writes any new setup to ../live/ledger.jsonl BEFORE its outcome exists:
direction, score, planned entry, stop, TP1 and TP2. Every setup is logged with its score, whatever the
score; the report applies the thresholds afterwards. Each logged order is then followed on 1-minute
candles with the backtest's rules (stop first if a stop and a target fall in the same candle, half off at
TP1, time stop after 96 bars). The engine's own outcome on the chart timeframe is logged next to it
once it is final. Keys are PAIR|time|setup|direction for 15m and PAIR|timeframe|time|setup|direction
for the others; entries without a "tf" field are 15m.

The ledger is append-only: one JSON object per line, never edited.
    start          tracker (re)started
    signal         a setup was detected at a candle close
    fill           the order became a position (1-minute data)
    tp1            TP1 was reached, half closed
    exit           the position closed: why = SL | SL2 | TP2 | TIME, with the result in R
    expire / void  a limit order was never reached / price was already beyond the stop at entry
    engine_result  outcome of the same setup from the engine on the chart timeframe, for comparison
    repaint        a setup logged earlier is missing or different when history is re-read
"""
from __future__ import annotations
import sys, os, json, time, math, traceback
import numpy as np
import pandas as pd
import requests
import engine as E

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
LIVE = os.path.join(HERE, "..", "live")
LEDGER = os.path.join(LIVE, "ledger.jsonl")
STATUS = os.path.join(LIVE, "status.json")
BASE = "https://api.binance.com/api/v3/"

TESTED = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]                 # the pairs the strategy was designed and backtested on
EXTRA = ["XRPUSDT", "BNBUSDT", "DOGEUSDT", "ADAUSDT", "LINKUSDT", "LTCUSDT", "AVAXUSDT", "TRXUSDT", "NEARUSDT",
         "SUIUSDT", "UNIUSDT", "ZECUSDT", "BCHUSDT", "DOTUSDT",
         "PAXGUSDT", "XAUTUSDT"]                           # last two are gold tokens
SYMS = TESTED + EXTRA
M1 = 60_000
# Per timeframe: candle length (ms); first candle to download when there is no file yet; first candle the
# tracker loads (fixed, so a restart recomputes exactly the same history); bars the engine skips while its
# higher-timeframe averages settle (~42 days, as on 15m).
TF = {
    "5m": dict(step=300_000, dl_start="2026-04-15", load_start="2026-07-01", warmup=12096),
    "15m": dict(step=900_000, dl_start="2026-03-01", load_start="2026-06-21 06:15", warmup=4000),
    "1h": dict(step=3_600_000, dl_start="2025-06-01", load_start="2025-12-01", warmup=1008),
}
P = E.Params()


def now_ms() -> int:
    return int(time.time() * 1000)


def get(path: str, **params):
    for attempt in range(6):
        try:
            r = requests.get(BASE + path, params=params, timeout=20)
            if r.status_code in (418, 429):
                time.sleep(int(r.headers.get("Retry-After", 30)))
                continue
            r.raise_for_status()
            return r.json()
        except Exception:
            if attempt == 5:
                raise
            time.sleep(2 + 3 * attempt)


def klines(sym: str, itv: str, start_ms: int, end_ms: int | None = None) -> list[list[float]]:
    """Closed candles [open time ms, o, h, l, c, v] from start_ms on. The still-forming candle is dropped."""
    step = M1 if itv == "1m" else TF[itv]["step"]
    out, cur = [], start_ms
    while True:
        cutoff = now_ms() if end_ms is None else min(end_ms, now_ms())
        if cur + step > cutoff:
            break
        batch = get("klines", symbol=sym, interval=itv, startTime=cur, limit=1000)
        if not batch:
            break
        rows = [[int(b[0])] + [float(x) for x in b[1:6]] for b in batch if int(b[0]) + step <= cutoff]
        out += rows
        if len(batch) < 1000 or not rows:
            break
        cur = rows[-1][0] + step
    return out


COLS = ["time", "open", "high", "low", "close", "volume"]


def ms(ts: str) -> int:
    return int(pd.Timestamp(ts, tz="UTC").timestamp() * 1000)


def update_csv(sym: str, tf: str = "15m") -> pd.DataFrame:
    """Bring data/<sym>_<tf>.csv up to the last closed candle and return it."""
    path = os.path.join(DATA, f"{sym}_{tf}.csv")
    if os.path.exists(path):
        df = pd.read_csv(path)
        start = int(df["time"].iloc[-1]) + TF[tf]["step"]
    else:
        df = pd.DataFrame(columns=COLS)
        start = ms(TF[tf]["dl_start"])
    rows = klines(sym, tf, start)
    if rows:
        new = pd.DataFrame(rows, columns=COLS)
        df = new if df.empty else pd.concat([df, new], ignore_index=True)
        df = df.drop_duplicates("time").reset_index(drop=True)
        df["time"] = df["time"].astype("int64")
        df.to_csv(path, index=False)
    return df


def key_of(sym, t_ms, st, tf: str = "15m") -> str:
    return f"{sym}|{t_ms}|{st['trig']}|{st['dir']}" if tf == "15m" else f"{sym}|{tf}|{t_ms}|{st['trig']}|{st['dir']}"


def plan(F, st):
    """Order levels exactly as engine.simulate fixes them. Returns None if the order would not be placed."""
    s, a = st["dir"], st["atr"]
    limit = st["kind"] == "limit"
    ref = st["px"] if limit else F["c"][st["i"]]
    risk = (ref - st["sl"]) * s
    rf = risk / ref if ref > 0 else 0.0
    pre_ok = bool(P.minRiskATR * a <= risk <= P.maxRiskATR * a and rf > 0 and P.fee_rt / rf <= P.maxCostR)
    d = dict(ref=float(ref), risk=float(risk), pre_ok=pre_ok)
    if risk > 0:
        d.update(tp1=float(ref + s * P.tp1R * risk), tp2=float(E.calc_tp2(st["tpv"], s, ref, risk, P)))
    return d


class Tracker:
    def __init__(self):
        os.makedirs(LIVE, exist_ok=True)
        self.df: dict[tuple[str, str], pd.DataFrame] = {}      # (pair, timeframe) -> candles
        self.sig: dict[str, dict] = {}       # key -> signal event + live state
        self.engine_done: set[str] = set()
        self.repainted: set[str] = set()
        self.replay()

    # ---------------------------------------------------------------- ledger
    def log(self, ev: str, **kw):
        rec = dict(ev=ev, at=pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"), **kw)
        with open(LEDGER, "a") as f:
            f.write(json.dumps(rec, default=float) + "\n")
        return rec

    def replay(self):
        if not os.path.exists(LEDGER):
            return
        for line in open(LEDGER):
            e = json.loads(line)
            k = e.get("key")
            if e["ev"] == "signal":
                e.setdefault("tf", "15m")
                self.sig[k] = dict(e, state="pending" if e["pre_ok"] else "skipped", realR=0.0, rem=1.0,
                                   next_1m=e["t"] + TF[e["tf"]]["step"])
            elif k in self.sig:
                g = self.sig[k]
                if e["ev"] == "fill":
                    g.update(state="open", entry=e["entry"], fill_t=e["t"], next_1m=e["t"] + M1)
                elif e["ev"] == "tp1":
                    g.update(state="tp1", realR=e["realR"], rem=e["rem"], next_1m=e["t"] + M1)
                elif e["ev"] in ("exit", "expire", "void"):
                    g.update(state="closed", why=e.get("why", e["ev"]), R=e.get("R"))
                elif e["ev"] == "engine_result":
                    self.engine_done.add(k)
                elif e["ev"] == "repaint":
                    self.repainted.add(k)

    # ---------------------------------------------------------------- candle close: detect
    def load_all(self):
        for tf, cfg in TF.items():
            for sym in SYMS:
                df = update_csv(sym, tf)
                self.df[sym, tf] = df[df["time"] >= ms(cfg["load_start"])].reset_index(drop=True)
            d = self.df[SYMS[-1], tf]
            print(tf, len(SYMS), "pairs,", len(d), "bars to", pd.to_datetime(d["time"].iloc[-1], unit="ms"), flush=True)

    def on_close(self, tf: str):
        t_start, step = time.time(), TF[tf]["step"]
        for sym in SYMS:
            try:
                df = self.df[sym, tf]
                last = int(df["time"].iloc[-1])
                rows = klines(sym, tf, last + step)
                if not rows:
                    continue
                new = pd.DataFrame(rows, columns=COLS)
                with open(os.path.join(DATA, f"{sym}_{tf}.csv"), "a") as f:
                    new.to_csv(f, header=False, index=False)
                df = pd.concat([df, new], ignore_index=True)     # the window only grows while running,
                df["time"] = df["time"].astype("int64")          # so earlier bars are computed identically
                self.df[sym, tf] = df
                self.scan(sym, tf, first_new=last + step)
            except Exception:
                print(tf, "error", sym, traceback.format_exc(), flush=True)
        print(f"{pd.Timestamp.now(tz='UTC'):%H:%M:%S} {tf} scan took {time.time() - t_start:.1f}s", flush=True)

    def scan(self, sym: str, tf: str, first_new: int):
        df = self.df[sym, tf]
        step, warmup = TF[tf]["step"], TF[tf]["warmup"]
        F = E.build_features(df)
        tms = df["time"].values
        n = len(tms)
        setups = E.detect(F, P, warmup)
        found = {}
        for st in setups:
            t = int(tms[st["i"]])
            k = key_of(sym, t, st, tf)
            found[k] = st
            if t < first_new or k in self.sig:
                continue
            pl = plan(F, st)
            s = st["dir"]
            rec = self.log(
                "signal", key=k, sym=sym, tf=tf, tested=sym in TESTED, t=t,
                bar_close=pd.to_datetime(t + step, unit="ms", utc=True).strftime("%Y-%m-%d %H:%M"),
                lag_s=round((now_ms() - (t + step)) / 1000, 1),
                trig=st["trig"], side="LONG" if s == 1 else "SHORT", dir=s, kind=st["kind"],
                score=round(float(st["score"]), 2), vol_ok=st["vol_ok"], gate_ok=st["gate_ok"], pre_ok=pl["pre_ok"],
                close=float(F["c"][st["i"]]), entry_plan=(float(st["px"]) if st["kind"] == "limit" else None),
                sl=float(st["sl"]), tp1=pl.get("tp1"), tp2=pl.get("tp2"), ref=pl["ref"], risk=pl["risk"],
                exp_t=int(tms[st["i"]] + step * (st["exp"] - st["i"] + 1)),    # limit order dead from this time
                atr=float(st["atr"]), sweep=st["sw"], comp={c: round(float(v), 3) for c, v in st["comp"].items()})
            self.sig[k] = dict(rec, state="pending" if pl["pre_ok"] else "skipped", realR=0.0, rem=1.0,
                               next_1m=t + step)
            print("SIGNAL", k, rec["side"], rec["score"], flush=True)

        # engine's own outcome for logged setups, and a repaint check
        t0 = int(tms[warmup]) if n > warmup else 0
        for k, g in self.sig.items():
            if g["sym"] != sym or g["tf"] != tf or g["t"] < t0:
                continue
            st = found.get(k)
            if st is None or abs(st["score"] - g["score"]) > 0.02 or abs(st["sl"] - g["sl"]) > 1e-9 * abs(g["sl"]):
                if k not in self.repainted:
                    self.repainted.add(k)
                    self.log("repaint", key=k, missing=st is None,
                             score_now=None if st is None else round(float(st["score"]), 2),
                             sl_now=None if st is None else float(st["sl"]))
                continue
            if k in self.engine_done or not g["pre_ok"]:
                continue
            r = E.simulate(F, st, P)
            if r["filled"]:
                if r["why"] != "EOD":
                    self.engine_done.add(k)
                    self.log("engine_result", key=k, filled=True, why=r["why"], tp1hit=bool(r["tp1hit"]),
                             entry=float(r["entry"]), gross_R=round(float(r["gross_R"]), 4), R=round(float(r["R"]), 4),
                             fill_t=int(tms[r["fill_i"]]), exit_t=int(tms[r["res_i"]]))
            elif st["exp"] <= n - 1:                 # the last candle the order could fill in has closed
                self.engine_done.add(k)
                self.log("engine_result", key=k, filled=False)

    # ---------------------------------------------------------------- 1m: follow orders
    def on_1m(self):
        by_sym: dict[str, list[dict]] = {}
        for g in self.sig.values():
            if g["state"] in ("pending", "open", "tp1"):
                by_sym.setdefault(g["sym"], []).append(g)
        for sym, gs in by_sym.items():
            try:
                rows = klines(sym, "1m", min(g["next_1m"] for g in gs))
                for g in gs:
                    for t, o, h, l, c, _ in rows:
                        if t < g["next_1m"]:
                            continue
                        if g["state"] == "closed":
                            break
                        self.step(g, t, o, h, l, c)
                        g["next_1m"] = t + M1
            except Exception:
                print("1m error", sym, traceback.format_exc(), flush=True)

    def close(self, g, t, why, px):
        s, e, risk = g["dir"], g["entry"], g["risk"]
        xR = (px - e) * s / risk
        gross = g["realR"] + g["rem"] * xR
        net = gross - P.fee_rt * e / risk
        g.update(state="closed", why=why, R=net)
        self.log("exit", key=g["key"], t=t, why=why, px=px, tp1hit=g["rem"] < 1.0, gross_R=round(gross, 4),
                 R=round(net, 4), mins=round((t + M1 - g["fill_t"]) / 60000))
        print("EXIT", g["key"], why, round(net, 2), flush=True)

    def step(self, g, t, o, h, l, c):
        """One closed 1-minute candle, same rules as engine._run_exits."""
        s, sl = g["dir"], g["sl"]
        can_tp = True
        if g["state"] == "pending":
            if g["kind"] == "market":
                e = o
            else:
                if t >= g["exp_t"]:
                    g.update(state="closed", why="expire")
                    self.log("expire", key=g["key"], t=t)
                    return
                e = g["entry_plan"]
                if not ((l <= e) if s == 1 else (h >= e)):
                    return
                e = min(e, o) if s == 1 else max(e, o)
                can_tp = False                       # a limit fill and a target in the same candle is not credited
            if (e - sl) * s <= 0:
                g.update(state="closed", why="void")
                self.log("void", key=g["key"], t=t, px=e)
                return
            g.update(state="open", entry=e, fill_t=t)
            self.log("fill", key=g["key"], t=t, entry=e)
        e, risk = g["entry"], g["risk"]
        sl_hit = (l <= sl) if s == 1 else (h >= sl)
        if g["state"] == "open":
            if sl_hit:
                return self.close(g, t, "SL", sl)
            if can_tp and ((h >= g["tp1"]) if s == 1 else (l <= g["tp1"])):
                g.update(state="tp1", realR=P.tp1Frac * (g["tp1"] - e) * s / risk, rem=1 - P.tp1Frac)
                self.log("tp1", key=g["key"], t=t, px=g["tp1"], realR=round(g["realR"], 4), rem=g["rem"])
        else:
            if sl_hit:
                return self.close(g, t, "SL2", sl)
            if (h >= g["tp2"]) if s == 1 else (l <= g["tp2"]):
                return self.close(g, t, "TP2", g["tp2"])
        step = TF[g["tf"]]["step"]
        fill_bar = g["fill_t"] // step * step
        if t + M1 >= fill_bar + (P.maxBars + 1) * step:   # end of the 96th chart bar after the fill bar
            self.close(g, t, "TIME", c)

    # ---------------------------------------------------------------- status
    def status(self, started):
        gs = list(self.sig.values())
        cnt = lambda f: sum(1 for g in gs if f(g))
        closed = [g for g in gs if g["state"] == "closed" and g.get("R") is not None]
        st = dict(heartbeat=pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M:%S"), started=started,
                  signals=len(gs), by_tf={tf: cnt(lambda g: g["tf"] == tf) for tf in TF},
                  tested=cnt(lambda g: g["tested"]),
                  score55=cnt(lambda g: g["score"] >= 55), score35=cnt(lambda g: g["score"] >= 35),
                  skipped=cnt(lambda g: g["state"] == "skipped"), pending=cnt(lambda g: g["state"] == "pending"),
                  open=cnt(lambda g: g["state"] in ("open", "tp1")), closed=len(closed),
                  wins=sum(1 for g in closed if g["R"] > 0), net_R=round(sum(g["R"] for g in closed), 2),
                  repaints=len(self.repainted))
        with open(STATUS, "w") as f:
            json.dump(st, f)


def main():
    if "--tf" in sys.argv:                               # keep only the requested timeframes
        want = sys.argv[sys.argv.index("--tf") + 1].split(",")
    else:
        want = ["15m"]                                   # the timeframe the strategy was designed and tested on
    for tf in list(TF):
        if tf not in want:
            del TF[tf]
    tr = Tracker()
    tr.load_all()
    if "--once" in sys.argv:
        return
    drift = get("time")["serverTime"] - now_ms()
    started = pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M:%S")
    tr.log("start", symbols=SYMS, timeframes=list(TF), clock_drift_ms=drift, fee_rt=P.fee_rt)
    forming = {tf: min(int(d["time"].iloc[-1]) for (_, f), d in tr.df.items() if f == tf) // c["step"] + 1
               for tf, c in TF.items()}                  # index of the bar now forming, per timeframe
    while True:
        try:
            for tf, c in TF.items():
                if now_ms() // c["step"] != forming[tf]:
                    forming[tf] = now_ms() // c["step"]
                    tr.on_close(tf)
            tr.on_1m()
            tr.status(started)
        except Exception:
            print("loop error", traceback.format_exc(), flush=True)
        time.sleep(60 - (time.time() - 4) % 60)          # wake 4 seconds after each minute boundary


if __name__ == "__main__":
    main()
