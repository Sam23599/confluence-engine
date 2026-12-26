"""Live paper tracker for the second-generation versions (engine_v2.VERSIONS). No orders are sent, no API key is used.

    python paper_v2.py            follow every version on live Binance candles until stopped (Ctrl-C); safe to restart
    python paper_v2.py report     summary of what the ledger holds

Every signal is written to ../live/ledger_v2.jsonl right after the candle that made it closes, before its outcome exists.
Trades are then followed candle by candle with engine_v2.Position, the same code as the backtest. The ledger is only ever
added to. If the computer sleeps, missed candles are processed in order afterwards; `lag_s` says how late a line was written.

    start    versions and coins being followed
    signal   version, coin, setup, side, close of the signal candle, planned stop and targets, size (risk as a share of the normal one)
    open     filled at the open of the next candle
    tp1      first take-profit reached, part of the position closed
    stop     the trailing stop moved (logged when it moved by at least 0.25 R)
    leave    the rules say: out at the next open (TIME after 4 hours, COVER for a short after a crash)
    close    out: SL (first stop), TRAIL (trailing stop), ENTRY (stop moved to entry), TP2, TIME (time exit), COVER (short closed
             after a crash); result in R before and after costs
    void     price opened beyond the stop, so no trade was taken
"""
from __future__ import annotations
import json, os, sys, time, traceback
import numpy as np
import pandas as pd
import requests
import engine_v2 as V, metals

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "live", "ledger_v2.jsonl")
STATUS = os.path.join(HERE, "..", "live", "status_v2.json")
COINS = [c + "USDT" for c in (
    "BTC ETH SOL XRP BNB DOGE ADA LINK LTC AVAX TRX NEAR SUI UNI ZEC BCH DOT PAXG SHIB PEPE APT ARB ATOM ETC XLM AAVE HBAR FIL "
    "ICP INJ WLD ENA TAO FET OP ALGO VET TIA CRV XAUT HYPE XAU XAG").split()]                      # XAU and XAG: gold and silver futures, main edition only
KEEP = {"5m": 1500, "1h": 3000, "4h": 1500, "1d": 700}       # candles held in memory per timeframe
SPOT, FUTURES = "https://api.binance.com/api/v3/klines", "https://fapi.binance.com/fapi/v1/klines"
SOURCE = SPOT                                               # alerts.py and now.py switch to futures prices
ONLY = None                                                 # alerts.py: the (version, coin) pairs that may start trades, None = all
MISSED: set = set()                                         # alerts.py: ids of trades the user was told to leave out, they take no place of the limit
TRIES, PAUSE = 7, 0                                         # attempts per request (one, once the program runs); Binance must not be asked before
_s = requests.Session()


def now(): return int(time.time() * 1000)
def first(coin, tf): return now() - int(KEEP[tf] * V.STEP[tf] * (1.5 if coin in metals.COINS else 1))      # how far back to load; gold and silver have gaps
def symbol(x): x = x.upper().removesuffix("USDT"); return metals.ALIAS.get(x, x) + "USDT"
def ts(ms): return pd.to_datetime(ms, unit="ms").strftime("%Y-%m-%d %H:%M")


def get(coin, tf, start):
    """Closed candles from `start` (ms) on: time, open, high, low, close."""
    if coin in metals.COINS: return metals.candles(lambda c, f, s: download(FUTURES, c, f, s), coin, tf, start, now())
    return download(SOURCE, coin, tf, start)


def download(source, coin, tf, start):
    """Closed candles from Binance. An answer has to end with the candle that is still running: until Binance shows that one, the candle
    before it can still change (on futures up to 5 seconds after its close), or this computer's clock is fast."""
    global PAUSE
    out = []
    while start + V.STEP[tf] <= now():
        for k in range(TRIES):
            try:
                if now() < PAUSE: raise requests.RequestException("Binance asked for a pause")
                r = _s.get(source, params=dict(symbol=coin, interval=tf, startTime=start, limit=1000), timeout=20)
                if r.status_code in (418, 429): PAUSE = now() + 1000 * int(r.headers.get("Retry-After", 30))
                r.raise_for_status(); raw, t = r.json(), now()
                if not raw or len(raw) < 1000 and int(raw[-1][0]) + V.STEP[tf] <= t: raise requests.RequestException("the newest candle is not final yet")
                break
            except requests.RequestException:
                if k == TRIES - 1: raise
                time.sleep(1 + 3 * k)
        rows = [[int(b[0])] + [float(x) for x in b[1:5]] for b in raw if int(b[0]) + V.STEP[tf] <= t]
        out += rows
        if len(raw) < 1000:
            break
        start = rows[-1][0] + V.STEP[tf]
    return np.array(out, float).reshape(-1, 5)


def alone(program, ledger=None):
    """A second copy would write every signal twice into the same ledger. The lock goes away with the program; keep the result in a variable."""
    f = open(ledger or LEDGER, "a")
    try:
        import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except ImportError: pass                                    # Windows
    except OSError: raise SystemExit(f"{program} is already running, perhaps in the background. A second copy would do everything twice.")
    return f


def read():
    """The ledger. A line that was cut off (power failure) is left out; the trade it ended is then simply followed again."""
    out = []
    for x in open(LEDGER, errors="replace") if os.path.exists(LEDGER) else []:
        try: out.append(json.loads(x))
        except ValueError: print("left out a damaged line of the ledger", flush=True)
    return out


class Tracker:
    def __init__(self, versions=None, tell=None, limit=None, longs_only=False):
        self.versions = versions or V.VERSIONS
        self.limit = limit or {}                # optional: version -> most trades open at once; signals beyond that are skipped
        self.longs_only = longs_only
        self.tell = tell                        # optional: called with every new ledger line (alerts.py)
        self.c: dict = {}                       # (coin, timeframe) -> array of candles: t o h l c
        self.pos: dict = {}                     # (version, coin) -> Position
        self.plan: dict = {}                    # (version, coin) -> signal waiting for the next open
        self.done: dict = {}                    # (version, coin) -> open time of the last chart candle processed
        self.last_stop: dict = {}
        self.news: list = []                    # ledger lines not told yet
        self.old = read()
        if os.path.exists(LEDGER) and open(LEDGER, errors="replace").read()[-1:] not in ("", "\n"): open(LEDGER, "a").write("\n")

    def log(self, ev, t=None, **kw):
        rec = dict(ev=ev, at=pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M:%S"), **kw)
        if t is not None:
            rec.update(t=int(t), lag_s=round((now() - t) / 1000))
        with open(LEDGER, "a") as f:
            f.write(json.dumps(rec) + "\n")
        self.news.append(rec)
        if ev in ("signal", "tp1", "close"):
            print(ev.upper(), *(kw.get(k, "") for k in ("version", "coin", "setup", "side", "why", "net_R")), flush=True)

    def flush(self):
        """Tell the news of a coin after all its waiting candles, so that a late signal comes with the price and stop of now, or as over."""
        over = {e["id"] for e in self.news if e["ev"] in ("leave", "close", "void")}
        while self.news:
            e = self.news.pop(0)
            if e["ev"] == "signal":
                p = self.pos.get((e["version"], e["coin"])); px, stop = float(self.c[e["coin"], "5m"][-1, 4]), p.stop if p and p.id == e["id"] else e["stop"]
                e = dict(e, px=px, stop_now=stop, over=e["id"] in over or (px - stop) * (1 if e["side"] == "LONG" else -1) <= 0)
            if self.tell: self.tell(e)

    # ---- candles
    def fetch(self, coin, tf):
        old = self.c.get((coin, tf))
        start = int(old[-1, 0]) + V.STEP[tf] if old is not None and len(old) else first(coin, tf)
        new = get(coin, tf, start)
        self.c[coin, tf] = new if old is None else np.concatenate([old, new])[-KEEP[tf] - 500:]
        return len(new)

    def arr(self, coin, tf):
        a = self.c[coin, tf]
        return dict(t=a[:, 0].astype("int64"), o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4], step=V.STEP[tf])

    # ---- one version on one coin
    def run(self, v: V.Version, coin):
        if v.edition == "scalp" and coin in metals.COINS: return                # the scalp failed on gold, silver and oil
        key, step = (v.name, coin), V.STEP[v.chart]
        chart = self.arr(coin, v.chart)
        t = chart["t"]
        first = self.done.get(key, int(t[-1]))
        todo = np.flatnonzero(t > first)
        if not len(todo):
            return
        higher = {tf: self.arr(coin, tf) for tf in ("1h", "4h", "1d")}
        r = V.readings(chart, step, higher)
        s = V.signals(v, r)
        for j in todo:
            close_t = int(t[j]) + step
            plan = self.plan.pop(key, None)
            if plan and key not in self.pos:
                o = chart["o"][j]; d = plan["dir"]
                if (o - plan["stop"]) * d <= 0:
                    self.log("void", t[j], version=v.name, coin=coin, id=plan["id"], open=o)
                else:
                    self.pos[key] = V.Position(next(x for x in v.setups if x.key == plan["setup"]), d, plan["ref"], plan["stop"], o, int(t[j]), step, plan["fall"])
                    self.pos[key].id = plan["id"]
                    self.log("open", t[j], version=v.name, coin=coin, id=plan["id"], entry=o)
            p = self.pos.get(key)
            if p:
                for ev in p.on_candle(int(t[j]), chart["o"][j], chart["h"][j], chart["l"][j], chart["c"][j], r["a1"][j], s["cover"][j]):
                    if ev == "TP1":
                        self.log("tp1", close_t, version=v.name, coin=coin, id=p.id, price=p.tp1, banked_R=round(p.got, 3))
                    elif ev == "STOP" and abs(p.stop - self.last_stop.get(p.id, p.ref - p.dir * p.risk)) >= .25 * p.risk:
                        self.last_stop[p.id] = p.stop
                        self.log("stop", close_t, version=v.name, coin=coin, id=p.id, stop=p.stop)
                if p.why:
                    self.log("close", close_t, version=v.name, coin=coin, id=p.id, setup=p.s.key, side="LONG" if p.dir == 1 else "SHORT", why=p.why,
                             exit=p.out, gross_R=round(p.gross, 3), net_R=round(p.net, 3), hours=round((p.t_out - p.t_in) / V.HOUR, 1))
                    del self.pos[key]
                elif p.leave:
                    self.log("leave", close_t, version=v.name, coin=coin, id=p.id, why=p.leave)
            busy = sum(self.versions[k[0]].edition == v.edition and (x["id"] if isinstance(x, dict) else x.id) not in MISSED for k, x in (*self.pos.items(), *self.plan.items()))
            wanted = s["dir"][j] > 0 if self.longs_only else s["dir"][j] != 0
            if key not in self.pos and wanted and busy < self.limit.get(v.name, 999) and (ONLY is None or key in ONLY):
                d, ref, stop = int(s["dir"][j]), float(chart["c"][j]), float(s["stop"][j])
                su = v.setups[s["which"][j]]; fall = V.fall_price(r, j)
                sid = f"{v.name}|{coin}|{int(t[j])}|{su.key}"
                self.plan[key] = dict(id=sid, dir=d, ref=ref, stop=stop, setup=su.key, fall=fall)
                p0 = V.Position(su, d, ref, stop, ref, 0, step, fall)                  # only to read the planned targets
                self.log("signal", close_t, version=v.name, coin=coin, id=sid, setup=su.key, side="LONG" if d == 1 else "SHORT", candle=ts(t[j]),
                         price=ref, stop=stop, tp1=p0.tp1, tp2=p0.tp2, fall=fall, risk_pct=round(100 * abs(ref - stop) / ref, 2), size=float(s["size"][j]))
            self.done[key] = int(t[j])

    # ---- restart: put open trades back by replaying their candles
    def restore(self):
        sig = {e["id"]: e for e in self.old if e["ev"] == "signal"}
        ended = {e["id"] for e in self.old if e["ev"] in ("close", "void")}
        for sid, e in sig.items():
            v = self.versions.get(e["version"])
            if sid in ended or v is None or e["coin"] not in COINS:
                continue
            key, t0 = (e["version"], e["coin"]), int(sid.split("|")[2])
            self.done[key] = t0
            self.plan[key] = dict(id=sid, dir=1 if e["side"] == "LONG" else -1, ref=e["price"], stop=e["stop"], setup=e["setup"], fall=e.get("fall", 0.0))
        # what was already logged for these trades must not be logged again
        seen = {(x["ev"], x["id"]) for x in self.old if "id" in x}
        real, count = self.log, [0]
        def quiet(ev, t=None, **kw):
            if (ev, kw.get("id")) in seen and ev != "close":
                count[0] += 1
            else:
                real(ev, t, **kw)
        self.log = quiet
        for (name, coin) in list(self.plan):
            self.run(self.versions[name], coin)
        self.log = real; self.flush()
        print(f"restored {len(self.pos) + len(self.plan)} open trades, {count[0]} known lines skipped", flush=True)

    def status(self, started):
        with open(STATUS, "w") as f:
            json.dump(dict(heartbeat=pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M:%S"), started=started, coins=len(COINS),
                           versions=list(self.versions), open=[dict(version=k[0], coin=k[1], side=p.dir, setup=p.s.key, entry=p.entry, stop=p.stop,
                                                                 since=ts(p.t_in)) for k, p in self.pos.items()]), f, indent=1)


def main(versions=None, tell=None, after_scan=None, limit=None, longs_only=False):
    tr, started = Tracker(versions, tell, limit, longs_only), pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M:%S")
    global TRIES
    slot, left, t0 = now() // V.STEP["5m"], [], time.time()         # read before the download: a candle that closes meanwhile is looked at right after it
    for coin in COINS:
        for tf in KEEP:
            tr.fetch(coin, tf)
            if not len(tr.c[coin, tf]): raise SystemExit(f"{coin} is too new: it has no closed {tf} candle yet. Start without it.")
    TRIES = 1
    tr.restore()
    for v in tr.versions.values():                                  # start at the newest closed candle, no back-dated signals
        for coin in COINS:
            tr.done.setdefault((v.name, coin), int(tr.c[coin, v.chart][-1, 0]))
    tr.log("start", versions={v.name: v.note for v in tr.versions.values()}, coins=COINS)
    print(started, "following", len(COINS), "coins,", len(tr.versions), "versions", flush=True)
    while True:
        try:
            if now() // V.STEP["5m"] != slot:
                slot, left, t0 = now() // V.STEP["5m"], sorted(COINS, key=lambda c: not any(k[1] == c for k in tr.pos)), time.time()      # coins with a trade first: one that ends frees its place
            if left:
                todo, left = left, []
                for coin in todo:
                    try:                                            # one coin in trouble must not hold up the others
                        for tf in ("1d", "4h", "1h", "5m"):
                            a = tr.c[coin, tf]
                            if now() >= a[-1, 0] + 2 * V.STEP[tf]:  # a new candle of this timeframe has closed
                                tr.fetch(coin, tf)
                        for v in tr.versions.values():
                            tr.run(v, coin)
                        tr.flush()
                    except requests.RequestException as e:          # asked again after the others, every few seconds until it answers
                        left.append(coin)
                        if time.time() - t0 > 60: print("no prices for", coin, type(e).__name__, flush=True)
                    except Exception:
                        print("error on", coin, traceback.format_exc(), flush=True)
                tr.status(started)
                if after_scan:
                    after_scan(tr)
                if slot % 12 == 0 and not left:
                    print(f"{pd.Timestamp.now(tz='UTC'):%H:%M:%S} scan {time.time() - t0:.0f}s, open trades {len(tr.pos)}", flush=True)
        except Exception:
            print("loop error", traceback.format_exc(), flush=True)
        end = time.time() + min(1 + (time.time() - t0) / 10, 15) if left else slot * 300 + 303         # 3 seconds after the next 5-minute boundary
        while 0 < (w := end - time.time()) < 400: time.sleep(min(2, w))         # short naps: after the computer slept it goes on at once


def report():
    ev = read()
    sig = {e["id"]: dict(e) for e in ev if e["ev"] == "signal"}
    for e in ev:
        if e["ev"] in ("open", "close", "void", "tp1") and e["id"] in sig:
            sig[e["id"]][e["ev"]] = e
    if not sig:
        return print("No signals yet.")
    print("R = result in units of the risk of that trade; the total counts half-size trades as half.\n")
    print("| Version | Signals | Filled | Closed | Won | Average after costs | Total | Still open |\n" + "| --- " * 8 + "|")
    for name in sorted({s["version"] for s in sig.values()}):
        g = [s for s in sig.values() if s["version"] == name]; cl = [s["close"]["net_R"] for s in g if "close" in s]
        op = sum("open" in s and "close" not in s for s in g)
        print(f"| {name} | {len(g)} | {sum('open' in s for s in g)} | {len(cl)} | {sum(x > 0 for x in cl)} | "
              + (f"{np.mean(cl):+.2f} R | {sum(s['close']['net_R'] * s.get('size', 1) for s in g if 'close' in s):+.1f} R" if cl else "- | -") + f" | {op} |")
    eight = [c + "USDT" for c in "BTC ETH SOL XRP BNB DOGE XAU XAG".split()]
    for name in ("v2.3", "v2.3 breakouts"):
        x = [s for s in sig.values() if s["version"] == name and s["coin"] in eight]; r = [s["close"]["net_R"] * s.get("size", 1) for s in x if "close" in s]
        if x: print(f"\n{name} on the script's own eight markets: {len(x)} signals, {len(r)} closed" + (f", {sum(r):+.1f} R of full risk in all" if r else ""))
    g = [s for s in sig.values() if s["version"] == "s1.5" and "close" in s]
    if any("s1.5" in e.get("versions", ()) for e in ev):
        weeks = len({s["t"] // (7 * V.STEP["1d"]) for s in g}); avg = np.mean([s["close"]["net_R"] for s in g]) if g else np.nan
        ok = len(g) >= 100 and weeks >= 25 and avg >= .1
        print(f"\nScalp 1.5 stays on paper until 100 closed trades in 25 different weeks average +0.10 R or more. So far: {len(g)} trades, {weeks} weeks" + (f", {avg:+.2f} R." if g else ".") + (" REACHED: start with half the risk." if ok else ""))
    print("\n| Signal candle (UTC) | Version | Coin | Setup | Side | Price | Stop | Result |\n" + "| --- " * 8 + "|")
    for s in sorted(sig.values(), key=lambda s: s["t"]):
        c = s.get("close")
        res = f"{c['net_R']:+.2f} R ({c['why']}, {c['hours']} h)" if c else "open" if "open" in s else "void" if "void" in s else "waiting"
        print(f"| {s['candle']} | {s['version']} | {s['coin']} | {V.SETUP_NAMES[s['setup']]} | {s['side']} | {s['price']:.6g} | {s['stop']:.6g} | {res} |")


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]: report()
    elif sys.argv[1:]: print(__doc__)                           # --help or a typing error: nothing is started
    else:
        lock = alone("paper_v2.py")
        try: main()
        except KeyboardInterrupt: print("Stopped. Open trades are picked up again at the next start.")
