"""Run the Pine script and the Python engine on the same candles and list every difference between them.

    python compare.py <candles.csv> <minutes per candle> <last N candles> <score threshold> [options]
    python compare.py ../../data/BTCUSDT_15m.csv 15 30000 35            (0 candles = the whole file)

How it works
  1. Copies the candle file first, because the live tracker keeps adding rows to it.
  2. Runs the Pine script on the last N candles (run_pine.mjs) and the Python engine on the same candles. Both build
     their 4-hour, 1-hour and daily values from the whole file, so slow averages have settled on both sides.
  3. Leaves the first candles out of the comparison (--warmup), because each side starts its averages its own way.
  4. Matches signals by candle, setup and direction, then compares the trades those signals opened.

Both sides hold one order or trade at a time, so one different exit can hide or reveal later signals. Those are listed as
"knock-on". Every other line is a difference of its own, and "not explained" means a cause this file does not know yet.
R is the result in units of the planned risk, after costs.

Options
  --warmup 4000     candles left out at the start
  --short-history   let the Pine side load higher timeframes from only 30 days before its first candle (runtime default)
  --pine FILE       another Pine script (it must keep the input "Minimum confluence score" and the alert text)
  --engine NAME     another engine module in the python folder
  --rows 40         longest table to print          --json FILE   also save the numbers and the table
Set MINTICK for coins whose price step is not 0.01. Needs node, and "npm install" in this folder.
"""
import argparse, importlib, json, os, re, subprocess, sys, tempfile
from collections import Counter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "python"))
import numpy as np
import pandas as pd

ALERT = re.compile(r"(LONG|SHORT) (\w).*?score (\S+) \| entry (\S+) \| SL (\S+) \| TP1 (\S+) \| TP2 (\S+)")
SAME_R = 0.05                      # results closer than this count as equal (price steps and fee rounding)
TICK = float(os.environ.get("MINTICK", 0.01))


# ------------------------------------------------------------------ the two runs, brought to the same shape
def run_pine(args, p, csv, out):
    """Signals of the Pine run, oldest first, each with the trade it opened (if any) and the time it was over."""
    cmd = ["node", os.path.join(HERE, "run_pine.mjs"), args.pine, csv, str(args.minutes), str(args.candles), out,
           "--set", f"Minimum confluence score={args.threshold:g}", "--no-plots"] + ([] if args.short_history else ["--deep"])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    with open(out) as f:
        run = json.load(f)
    signals = []
    for a in run["alerts"]:
        side, setup, *numbers = ALERT.search(a["message"]).groups()
        signals.append(dict(zip(("score", "entry", "sl", "tp1", "tp2"), map(float, numbers)), t=a["time"], setup=setup,
                            dir=1 if side == "LONG" else -1, parts=[]))
    times = np.array([s["t"] for s in signals])
    for part in run["closedTrades"] + run["openTrades"]:                    # a trade belongs to the last signal before it
        signals[np.searchsorted(times, part["entry_time"]) - 1]["parts"].append(part)
    for s in signals:
        s["filled"], s["open"] = bool(s["parts"]), any(x["status"] == "open" for x in s["parts"])
        expiry = s["t"] + p.zoneExpiry * args.minutes * 60000
        s["over"] = np.inf if s["open"] else max((x["exit_time"] for x in s["parts"]), default=expiry)
    return signals


def run_python(args, p, E, csv):
    """The same list from the Python engine, plus every setup it saw (taken or not). This is the only part tied to the
    functions of engine.py: an engine built differently needs its own version of it that returns the same fields."""
    F = E.build_features(pd.read_csv(csv))
    t = F["index"].as_unit("ms").asi8
    seen = [E.simulate(F, s, p) for s in E.detect(F, p, max(len(t) - args.candles, 0) + 300)]
    for s in seen:
        s.update(t=int(t[s["i"]]), setup=s["trig"], rank=F["bbrank"][s["i"]], over=int(t[s["res_i"]]), open=s.get("why") == "EOD")
    signals = E.portfolio([dict(s, filled=True, really=s["filled"]) for s in seen], p)       # keeps orders that never filled
    for s in signals:
        s["filled"] = s.pop("really")
        s["entry"] = s["px"] if s["kind"] == "limit" else F["c"][s["i"]]
        s["plan_risk"] = abs(s["entry"] - s["sl"])
        s["tp1"] = s["entry"] + s["dir"] * p.tp1R * s["plan_risk"]
        s["tp2"] = E.calc_tp2(s["tpv"], s["dir"], s["entry"], s["plan_risk"], p)
        if s["filled"]:
            half = "TP1+" if s["tp1hit"] and p.tp1Frac > 0 else ""
            why = dict(SL2=half + "SL", BE=half + "BE", TP2=half + "TP2", TIME=half + "Time").get(s["why"], s["why"])
            s["trade"] = dict(fill=int(t[s["fill_i"]]), exit=int(t[s["res_i"]]), why=why, R=s["R"])
    return signals, seen, t


def pine_trade(parts, risk):
    parts = sorted(parts, key=lambda x: (x["exit_time"], x["exit_comment"] != "TP1"))
    return dict(fill=parts[0]["entry_time"], first_exit=parts[0]["exit_time"], exit=parts[-1]["exit_time"],
                why="+".join(dict.fromkeys(x["exit_comment"] for x in parts)),
                R=sum(x["profit"] for x in parts) / (risk * sum(abs(x["size"]) for x in parts)))


# ------------------------------------------------------------------ causes known so far
def signal_cause(busy, setup, p):
    if busy:
        return "knock-on: the other side was still in an order or trade"
    if setup is None:
        return "not explained: Python has no such setup"
    if abs(setup["rank"] - p.minVolRank) < 0.0051:
        return "volatility rank sits on the cut-off"
    return "score sits on the threshold" if abs(setup["score"] - p.thr) < 0.1 else "not explained"


def trade_cause(pine, py, step, limit):
    if pine["fill"] != py["fill"]:
        return "limit order filled on different candles"
    if pine["why"] == py["why"] and pine["why"].endswith("Time") and pine["exit"] == py["exit"] + step:
        return "time stop: Pine leaves at the next open"
    if "Margin call" in pine["why"]:
        return "margin call: position at the 5x limit of the script"
    if pine["why"].startswith("TP1"):
        if limit and pine["first_exit"] == pine["fill"]:
            return "target on the candle that filled the limit order"
        if py["why"] == "SL" or (py["why"] == "TP1+SL" and pine["exit"] == py["exit"]):
            return "stop and target inside one candle"
        if pine["why"] == "TP1+TP2" and pine["first_exit"] == pine["exit"]:
            return "TP1 and TP2 inside one candle"
    return "price step or fee rounding" if (pine["why"], pine["exit"]) == (py["why"], py["exit"]) else "not explained"


# ------------------------------------------------------------------ the comparison
def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("csv"); a.add_argument("minutes", type=int); a.add_argument("candles", type=int); a.add_argument("threshold", type=float)
    a.add_argument("--warmup", type=int, default=4000); a.add_argument("--short-history", action="store_true")
    a.add_argument("--pine", default=os.path.join(HERE, "..", "..", "pine", "confluence_engine.pine")); a.add_argument("--engine", default="engine")
    a.add_argument("--rows", type=int, default=40); a.add_argument("--json")
    args = a.parse_args()
    E = importlib.import_module(args.engine)
    p = E.Params(thr=args.threshold)
    with tempfile.TemporaryDirectory() as tmp:
        csv = os.path.join(tmp, os.path.basename(args.csv))
        candles = pd.read_csv(args.csv)
        candles.to_csv(csv, index=False)
        args.candles = min(args.candles or len(candles), len(candles))
        pine = run_pine(args, p, csv, os.path.join(tmp, "out.json"))
        py, seen, t = run_python(args, p, E, csv)

    first, last = int(t[max(len(t) - args.candles, 0) + args.warmup]), int(t[-1])
    key = lambda s: (s["t"], s["setup"], s["dir"])
    A, B = ({key(s): s for s in side if first <= s["t"] < last} for side in (pine, py))
    seen = {key(s): s for s in seen}
    when = lambda ms: pd.Timestamp(ms, unit="ms").strftime("%Y-%m-%d %H:%M")
    rows, count, moved = [], Counter(), Counter()

    def note(k, where, cause, detail, dR=0.0):
        count[cause] += 1; moved[cause] += dR
        rows.append(dict(candle=when(k[0]), setup=k[1], side="LONG" if k[2] == 1 else "SHORT", where=where, cause=cause, detail=detail))

    trades = same = 0
    total_pine = total_python = 0.0
    for k in sorted(A.keys() | B.keys()):
        if (k in A) != (k in B):
            mine, other = (A[k], py) if k in A else (B[k], pine)
            busy = any(s["t"] < k[0] < s["over"] for s in other)
            rank = f", volatility rank {seen[k]['rank']:.3f}" if k in seen else ""
            note(k, "only in Pine" if k in A else "only in Python", signal_cause(busy, seen.get(k), p), f"score {mine['score']:.1f}{rank}")
            continue
        x, y = A[k], B[k]
        for name in ("score", "entry", "sl", "tp1", "tp2"):                 # the alert rounds the score to 0.1, prices to a tick
            if abs(x[name] - y[name]) > (0.0501 if name == "score" else 1.01 * TICK):
                note(k, "signal", f"{name} differs", f"Pine {x[name]:g}, Python {y[name]:g}")
        if x["open"] or y["open"]:
            continue
        if x["filled"] != y["filled"]:
            note(k, "trade", "order filled on one side only", "Pine" if x["filled"] else "Python")
        elif x["filled"]:
            u, v = pine_trade(x["parts"], y["plan_risk"]), y["trade"]
            trades += 1; total_pine += u["R"]; total_python += v["R"]
            if all(u[f] == v[f] for f in ("fill", "exit", "why")) and abs(u["R"] - v["R"]) <= SAME_R:
                same += 1
            else:
                show = lambda r: f"{r['why']} {when(r['exit'])[5:]} {r['R']:+.2f}R"
                note(k, "trade", trade_cause(u, v, args.minutes * 60000, y["kind"] == "limit"), f"Pine {show(u)}, Python {show(v)}", u["R"] - v["R"])

    both = len(A.keys() & B.keys())
    print(f"{os.path.basename(args.csv)}  score >= {args.threshold:g}  {when(first)} to {when(last)} UTC")
    print(f"signals: {both} matched, {len(A) - both} only in Pine, {len(B) - both} only in Python")
    print(f"trades on both sides: {trades}, of which {same} the same (fill, exit candle, exit reason, result within {SAME_R}R)")
    print(f"result of those trades: Pine {total_pine:+.2f}R, Python {total_python:+.2f}R")
    for cause, n in count.most_common():
        print(f"  {n:4d}  {cause}" + (f"  (Pine {moved[cause]:+.2f}R against Python)" if moved[cause] else ""))
    if rows:
        print(pd.DataFrame(rows[:args.rows]).to_string(index=False))
        if len(rows) > args.rows:
            print(f"... {len(rows) - args.rows} more (use --rows)")
    if args.json:
        with open(args.json, "w") as f:
            json.dump(dict(matched=both, only_pine=len(A) - both, only_python=len(B) - both, trades=trades, same=same,
                           total_pine=total_pine, total_python=total_python, causes=count, moved=moved, rows=rows), f, indent=1)


if __name__ == "__main__":
    main()
