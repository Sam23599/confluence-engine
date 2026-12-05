"""Summarise the live tracker's ledger (../live/ledger.jsonl) as Markdown.

    python live_report.py            summary tables + one line per signal
    python live_report.py --brief    one status line (for a quick check while the tracker runs)

Signals are grouped by chart timeframe (5m, 15m, 1h). Direction checks compare the close 15 min, 1 h and
4 h after the signal candle with the signal candle's close, using the candle files the tracker keeps up to
date (a 1h chart has no 15-minute check). Open positions are marked at the
latest close and shown separately; they are not counted in the closed results.
"""
from __future__ import annotations
import sys, os, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "live", "ledger.jsonl")
DATA = os.path.join(HERE, "..", "data")
STEP = {"5m": 300_000, "15m": 900_000, "1h": 3_600_000}


def load():
    sig, starts = {}, []
    for line in open(LEDGER):
        e = json.loads(line)
        if e["ev"] == "start":
            starts.append(e["at"])
        elif e["ev"] == "signal":
            e.setdefault("tf", "15m")
            sig[e["key"]] = dict(e, state="pending" if e["pre_ok"] else "not placed")
        elif e["key"] in sig:
            g = sig[e["key"]]
            if e["ev"] == "fill":
                g.update(state="open", entry=e["entry"], fill_t=e["t"])
            elif e["ev"] == "tp1":
                g.update(tp1hit=True, tp1_t=e["t"])
            elif e["ev"] == "exit":
                g.update(state="closed", why=e["why"], R=e["R"], gross_R=e["gross_R"], exit_t=e["t"], mins=e["mins"],
                         tp1hit=e["tp1hit"])
            elif e["ev"] in ("expire", "void"):
                g.update(state="never filled" if e["ev"] == "expire" else "void")
            elif e["ev"] == "engine_result":
                g.update(eng=e)
            elif e["ev"] == "repaint":
                g.update(repaint=True)
    return sig, starts


def add_marks(sig):
    """Direction after 15m / 1h / 4h, and the mark-to-market of open positions."""
    closes = {}
    for g in sig.values():
        sym = (g["sym"], g["tf"])
        if sym not in closes:
            df = pd.read_csv(os.path.join(DATA, f"{g['sym']}_{g['tf']}.csv"), usecols=["time", "close"])
            closes[sym] = df.set_index("time")["close"]
        c = closes[sym]
        step = STEP[g["tf"]]
        for name, mins in (("d15", 15), ("d1h", 60), ("d4h", 240)):
            t = g["t"] + mins * 60_000                      # open time of the candle that closes `mins` later
            g[name] = bool((c[t] - g["close"]) * g["dir"] > 0) if (mins * 60_000 % step == 0 and t in c.index) else None
        if g["state"] == "open":
            px, e, risk, s = float(c.iloc[-1]), g["entry"], g["risk"], g["dir"]
            if g.get("tp1hit"):
                g["open_R"] = 0.5 * (g["tp1"] - e) * s / risk + 0.5 * (px - e) * s / risk
            else:
                g["open_R"] = (px - e) * s / risk
    return closes


def pct(xs):
    xs = [x for x in xs if x is not None]
    return f"{100 * np.mean(xs):.0f}% of {len(xs)}" if xs else "-"


def tier_rows(gs):
    return [("score >= 55", [g for g in gs if g["score"] >= 55 and g["vol_ok"]]),
            ("score >= 35", [g for g in gs if g["score"] >= 35 and g["vol_ok"]]),
            ("every setup", gs)]


def main():
    sig, starts = load()
    gs = sorted(sig.values(), key=lambda g: g["t"])
    add_marks(sig)
    closed = [g for g in gs if g["state"] == "closed"]
    opn = [g for g in gs if g["state"] == "open"]
    if "--brief" in sys.argv:
        print(f"signals={len(gs)} (>=35: {sum(g['score'] >= 35 for g in gs)}, >=55: {sum(g['score'] >= 55 for g in gs)}) "
              f"pending={sum(g['state'] == 'pending' for g in gs)} open={len(opn)} closed={len(closed)} "
              f"wins={sum(g['R'] > 0 for g in closed)} netR={sum(g['R'] for g in closed):+.2f} "
              f"openR={sum(g['open_R'] for g in opn):+.2f} repaints={sum(1 for g in gs if g.get('repaint'))} "
              + " ".join(f"{tf}:{sum(g['tf'] == tf for g in gs)}/{sum(g['tf'] == tf and g['state'] == 'closed' for g in gs)}closed"
                         for tf in STEP))
        return

    last = max(g["t"] for g in gs) if gs else 0
    print(f"Tracker started {starts[0]} UTC ({len(starts)} start(s)); {len(gs)} setups logged; "
          f"report at {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC.\n")
    for title, sel in [(f"{tf} chart - {nm}", [g for g in gs if g["tf"] == tf and ok(g)])
                       for tf in STEP if any(g["tf"] == tf for g in gs)
                       for nm, ok in (("BTC, ETH, SOL", lambda g: g["tested"]), ("all 19 pairs", lambda g: True))]:
        print(f"**{title}**\n")
        print("| Signals | Logged | Right after 15m | Right after 1h | Right after 4h | Orders placed | Filled | Closed "
              "| Won | Reached TP1 | Reached TP2 | Stopped before TP1 | Avg after costs | Total closed | Still open (marked) |")
        print("| --- " * 15 + "|")
        for name, t in tier_rows(sel):
            cl = [g for g in t if g["state"] == "closed"]
            op = [g for g in t if g["state"] == "open"]
            filled = [g for g in t if g["state"] in ("open", "closed")]
            R = [g["R"] for g in cl]
            print(f"| {name} | {len(t)} | {pct([g['d15'] for g in t])} | {pct([g['d1h'] for g in t])} "
                  f"| {pct([g['d4h'] for g in t])} | {sum(g['pre_ok'] for g in t)} | {len(filled)} | {len(cl)} "
                  f"| {pct([r > 0 for r in R])} | {pct([bool(g.get('tp1hit')) for g in cl])} "
                  f"| {pct([g['why'] == 'TP2' for g in cl])} | {pct([g['why'] == 'SL' for g in cl])} "
                  f"| {(np.mean(R) if R else 0):+.2f} R | {sum(R):+.1f} R "
                  f"| {len(op)} at {sum(g['open_R'] for g in op):+.1f} R |")
        print()

    # 1-minute follower against the 15-minute engine
    both = [g for g in closed if g.get("eng", {}).get("filled")]
    if both:
        same = sum(g["why"] == g["eng"]["why"] for g in both)
        print(f"1-minute follower vs chart-timeframe engine on {len(both)} closed trades: same exit reason in {same}; "
              f"mean difference {np.mean([g['R'] - g['eng']['R'] for g in both]):+.3f} R.")
    print(f"Repaints (a logged setup that changed or vanished on re-reading history): "
          f"{sum(1 for g in gs if g.get('repaint'))}.")
    lags = [g["lag_s"] for g in gs]
    if lags:
        print(f"Delay between candle close and the ledger entry: median {np.median(lags):.0f} s, max {max(lags):.0f} s.\n")

    print("| Candle close (UTC) | Chart | Pair | Setup | Side | Score | Entry | Stop | TP1 | TP2 | Status | TP1 hit | Result |")
    print("| --- " * 13 + "|")
    f = lambda x: "-" if x is None else f"{x:.6g}"
    for g in gs:
        res = (f"{g['R']:+.2f} R ({g['why']}, {g['mins']} min)" if g["state"] == "closed"
               else f"{g['open_R']:+.2f} R so far" if g["state"] == "open" else "")
        entry = g.get("entry", g["entry_plan"] if g["entry_plan"] is not None else g["close"])
        print(f"| {g['bar_close']} | {g['tf']} | {g['sym']} | {g['trig']} {g['kind']} | {g['side']} | {g['score']:.0f} | {f(entry)} "
              f"| {f(g['sl'])} | {f(g['tp1'])} | {f(g['tp2'])} | {g['state']} | {'yes' if g.get('tp1hit') else ''} | {res} |")


if __name__ == "__main__":
    main()
