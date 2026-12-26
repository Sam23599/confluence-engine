"""The alerts of the two TradingView scripts without a paid TradingView plan: this program watches the coins itself.

    python alerts.py                                      six coins, gold (XAU) and silver (XAG); notifications on this Mac
    python alerts.py BTC ETH SOL --main-risk 0.3          your own coins and risk
    python alerts.py --no-scalp                           the main edition only
    python alerts.py --longs-only                         no shorts, for spot accounts
    python alerts.py --breakouts                          the main edition without pullbacks: a third fewer trades
    python alerts.py --steady --marks                     the other exit styles
    python alerts.py --test                               send one test message and stop
    python alerts.py --report                             what became of the signals so far

On the phone, through Telegram: create a bot with @BotFather, send it any message, then start this program with the token
it gave you. The first start prints your chat number; after that use both.
    TELEGRAM_TOKEN=123:abc TELEGRAM_CHAT=4567 python alerts.py

Messages of the scalp edition begin with PAPER: it lost money in its final test on 2026, so follow it without real money.
Risk per trade: see the table in the README. The default fits 8 to 10 markets.

It never sends an order and needs no exchange key. It only works while the computer is on (macOS: caffeinate -i python alerts.py).
Signals, exits and stops come from engine_v2, the same rules as the scripts. They are kept in ../live/alerts.jsonl.
"""
import argparse, json, os, queue, subprocess, sys, threading, time
from dataclasses import replace
import numpy as np
import pandas as pd
import requests
import engine_v2 as V, paper_v2 as T, today

TOKEN, CHAT = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT")
API = "https://api.telegram.org/bot%s/%s"
LATE = {"main": 12 * 3600, "scalp": 300}                    # seconds after which a new trade is no longer worth taking
OUT = queue.Queue()                                        # messages on their way to the phone
PAPER = "PAPER: "                                          # in front of every scalp message, since the scalp failed its final test
READY = .75                                                # share of the needed fall at which "get ready" is sent; again only after it was below half


def num(x): return f"{x:.6g}" if abs(x) < 100_000 else f"{x:.0f}"


def send(text, quiet=False):
    print(pd.Timestamp.now().strftime("%d %b %H:%M"), text, flush=True)
    if sys.platform == "darwin":
        title, _, body = text.partition(" | "); sound = "" if quiet else ' sound name "Glass"'
        subprocess.run(["osascript", "-e", "on run a", "-e", "display notification (item 1 of a) with title (item 2 of a)" + sound, "-e", "end run", body or title, title],
                       capture_output=True)
    if TOKEN and CHAT: OUT.put((time.time(), text.replace(" | ", "\n"), quiet))


def phone():
    """Runs beside the program: a slow Telegram must not hold up the next coin, and a message is tried again until it has arrived."""
    while True:
        t, text, quiet = OUT.get()
        while True:
            late = int(time.time() - t) // 60
            try:
                r = requests.post(API % (TOKEN, "sendMessage"), json=dict(chat_id=CHAT, text=text + (f"\n(sent {late} min late)" if late else ""), disable_notification=quiet), timeout=15)
                if r.ok: break
                print("Telegram refused the message:", r.json().get("description", r.status_code), flush=True)
                if r.status_code < 429: break                           # wrong token or chat number: trying again does not help
            except (requests.RequestException, ValueError):
                print("Telegram cannot be reached, trying again", flush=True)         # never print the exception: it contains the token
            time.sleep(5)
        OUT.task_done()


def lateness(e):
    """Seconds since the signal; for gold and silver only the hours in which their market was open."""
    late = e["lag_s"]
    return late if e["coin"] not in T.metals.COINS else min(late, 3600 * int(T.metals.is_open(np.arange(e["t"], e["t"] + 1000 * late, V.HOUR)).sum()))


def words(e, sides, risk):
    """The message for one ledger line, or None. sides: trade id -> side, risk: edition -> % of the account per trade."""
    v = V.VERSIONS.get(e.get("version", ""))
    if v is None: return None
    ev, coin = e["ev"], (PAPER if v.edition == "scalp" else "") + e.get("coin", "")
    if ev == "signal":
        su = next(s for s in v.setups if s.key == e["setup"]); ref, stop, late = e["price"], e["stop"], lateness(e)
        sides[e["id"]] = e["side"]
        head = f"{coin} fast-fall BUY, down {100 * e['fall'] / (ref + e['fall']):.1f}% in 4 hours" if v.edition == "scalp" else f"{coin} {e['side']} {V.SETUP_NAMES[e['setup']]}"
        if late > LATE[v.edition] or e.get("over"): return f"{head} | MISSED {late // 60} minutes ago, do not chase it"
        px, now = (e.get("px", ref), e.get("stop_now", stop)) if late > 60 else (ref, stop)            # late: the price and the stop of now
        out = [head + (f", signal {late // 60} min old" if late > 60 else ""), f"entry about {num(px)}", f"stop {num(now)} ({100 * abs(px - now) / px:.1f}%)"]
        if e.get("tp1"): out.append(f"TP1 {num(e['tp1'])} (half{', then stop to entry' if su.to_entry else ''})")
        if e.get("tp2"): out.append(f"TP2 {num(e['tp2'])}")
        if su.trail: out.append(f"then trail by {num(su.trail / su.stop * abs(ref - stop))}")
        if su.hold_h: out.append(f"sell after {su.hold_h:.0f} hours")
        return " | ".join(out + [f"position {min(100 * risk[v.edition] * e['size'] / e['risk_pct'], 500):.1f}% of the account"])
    who = f"{coin} {sides.get(e['id'], '')} {V.SETUP_NAMES[e['id'].split('|')[-1]]}"                # a coin can have a main trade and a scalp at once
    if ev == "void": return f"{who} | no trade: the price opened beyond the stop"
    if ev == "tp1": return f"{who} | TP1 reached: close half now" + (" and move the stop to the entry price" if v.edition == "scalp" else "")
    if ev == "leave": return f"{who} | " + ("4 hours are over: sell now" if e["why"] == "TIME" else "price has crashed: close the short now")
    if ev == "close": return f"{who} | trade over at {num(e['exit'])}, result {e['net_R']:+.1f} R" + ("" if e["why"] in ("TIME", "COVER") else " | close yours if it is still open")
    return None                                             # opened, or the trailing stop moved: that is in the daily note


def ready(tr, v, armed):
    """GET READY messages for the last closed candle: a fall that is three quarters done. Not a signal."""
    out = []
    for coin in T.COINS:
        if T.ONLY and (v.name, coin) not in T.ONLY: continue
        ch = tr.arr(coin, v.chart); r = V.readings(ch, ch["step"], {tf: tr.arr(coin, tf) for tf in ("1h", "4h", "1d")}); t = r["d_trend"][-1]
        need = v.fall_up if t > .9 else v.fall_mixed if t >= -.9 else np.nan                       # nan: full downtrend or no trend yet
        done = r["fall"][-1] / need
        if done < .5: armed[coin] = True
        elif done >= READY:
            if armed.get(coin, True) and done < 1 and (v.name, coin) not in tr.pos:
                k, day = V.FALL_H * V.HOUR // ch["step"], tr.arr(coin, "1d")
                level = ch["c"][-k] - need * V.seen(ch, day, V.atr(day))[-1]                      # what the next candle has to close at
                out.append(f"{PAPER}{coin} GET READY, no buy yet | fell {r['fall'][-1]:.2f} of the {need:.2f} daily ATRs needed | wait for the BUY message; now it would take a 5-minute close at or below {num(level)}, and that level moves | price now {num(ch['c'][-1])}")
            armed[coin] = False
    return out


def running(version, coins, longs_only):
    """The trades the main rules hold right now on these coins, as ledger lines. Without them a program started in the middle of a trade would announce
    entries the scripts do not take."""
    out = []
    for c in coins:
        p, _, px = today.state(c, V.VERSIONS[version])
        if p is None or p.leave or (px - p.stop) * p.dir <= 0 or longs_only and p.dir < 0: continue
        t = p.since; out.append(dict(ev="signal", at=pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M:%S"), version=version, coin=c, id=f"{version}|{c}|{t - V.HOUR}|{p.s.key}", setup=p.s.key,
                                      side="LONG" if p.dir == 1 else "SHORT", candle=T.ts(t - V.HOUR), price=float(p.ref), stop=float(p.ref - p.dir * p.risk), tp1=p.tp1, tp2=None, fall=0.0,
                                      risk_pct=round(100 * p.risk / p.ref, 2), size=p.size, t=t, lag_s=round((T.now() - t) / 1000), px=px, stop_now=float(p.stop)))
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("coins", nargs="*", default="BTC ETH SOL XRP BNB DOGE XAU XAG".split())
    a.add_argument("--main-risk", type=float, default=.1, help="%% of the account per main trade (0.1)")
    a.add_argument("--scalp-risk", type=float, default=.2, help="%% of the account per scalp (0.2), on paper")
    a.add_argument("--spot", action="store_true", help="read Binance spot prices (default: perpetual futures, the same prices as CoinDCX futures)")
    a.add_argument("--fall", type=float, default=1.25, help="fall that makes a scalp in a daily uptrend, in daily ATRs (1.25; 1.0 gives more signals and less profit on each)")
    a.add_argument("--max-main", type=int, default=999, help="most main trades open at once, later signals are left out (3 did better than no limit until 2025 and worse in 2026)")
    for f, h in (("longs-only", "no shorts, for spot accounts"), ("breakouts", "main: only 20-day breakouts, no pullbacks"), ("steady", "main: sell half at a profit of 1 R"), ("marks", "scalp: two take-profits instead of 4 hours"),
                 ("no-main", "leave out the main edition"), ("no-scalp", "leave out the scalp edition"), ("test", "send one test message and stop"), ("report", "show what became of the signals so far")):
        a.add_argument("--" + f, action="store_true", help=h)
    a = a.parse_args()
    if TOKEN and not CHAT:
        got = requests.get(API % (TOKEN, "getUpdates"), timeout=15).json().get("result", [])
        chats = {m["message"]["chat"]["id"]: m["message"]["chat"].get("first_name", "") for m in got if "message" in m}
        raise SystemExit("\n".join(f"Start again with TELEGRAM_CHAT={k}   ({n})" for k, n in chats.items()) or "Send your bot a message in Telegram first, then start again.")
    if TOKEN and CHAT: threading.Thread(target=phone, daemon=True).start()
    if a.test: send("Test | alerts from Confluence Engine arrive here"); return OUT.join()
    use = ([] if a.no_main else ["v2.3 steady" if a.steady else "v2.3 breakouts" if a.breakouts else "v2.3"]) + ([] if a.no_scalp else ["s1.5 marks" if a.marks else "s1.5"])
    T.COINS = [T.symbol(c) for c in a.coins if not (a.spot and T.symbol(c) in T.metals.COINS)]                     # gold and silver: futures only
    T.LEDGER, T.STATUS = (os.path.join(T.HERE, "..", "live", f) for f in ("alerts.jsonl", "status_alerts.json"))
    if a.report: return T.report() if os.path.exists(T.LEDGER) else print("Nothing recorded yet.")
    if not use: raise SystemExit("--no-main and --no-scalp together leave nothing to watch.")
    lock = open(T.LEDGER, "a")
    try:
        import fcntl; fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except ImportError: pass                                               # Windows
    except OSError: raise SystemExit("alerts.py is already running, perhaps in the background. A second copy would send everything twice.")
    T.SOURCE = T.SPOT if a.spot else T.FUTURES
    try:
        info = requests.get(T.SOURCE.replace("klines", "exchangeInfo"), timeout=30).json()["symbols"]
    except (requests.RequestException, KeyError):
        raise SystemExit("Binance cannot be reached. Check the internet connection and start again.")
    trading = {x["symbol"] for x in info if x["status"] == "TRADING"}; wrong = [c.removesuffix("USDT") for c in T.COINS if c not in trading]
    if wrong: raise SystemExit(f"Not traded against USDT on Binance {'spot' if a.spot else 'futures'}: " + ", ".join(wrong))
    old = T.read()
    risk = dict(main=a.main_risk, scalp=a.scalp_risk)
    sides, day = {e["id"]: e["side"] for e in old if e["ev"] == "signal"}, [0]                  # 0: the note with the stops also comes right after every start

    T.MISSED = {e["id"] for e in old if e["ev"] == "signal" and e["version"] in V.VERSIONS and lateness(e) > LATE[V.VERSIONS[e["version"]].edition]}

    def tell(e):
        w = words(e, sides, risk)
        if e["ev"] == "signal" and "| MISSED" in w: T.MISSED.add(e["id"]); send(w)
        elif w and e["id"] not in T.MISSED: send(w)                         # nothing more about a trade the user was told to leave out

    def after_scan(tr):
        t = T.now()
        for c in T.COINS:                                                  # no new candles: say so once, the user has to look after his trades himself
            if c in T.metals.COINS and not T.metals.is_open([t - 900_000, t]).all(): continue                       # gold and silver are closed now
            if t - tr.c[c, "5m"][-1, 0] < 3 * V.STEP["5m"]:
                if blind.pop(c, t) == 0: send(f"{c} | prices are back")
            elif blind.setdefault(c, t) and t - blind[c] > 600_000: blind[c] = 0; send(f"{c} NO PRICES | since {T.ts(tr.c[c, '5m'][-1, 0] + V.STEP['5m'])} UTC | nothing comes for this coin until they are back, look after an open trade yourself")
        if scalp:
            for w in ready(tr, rules[scalp[0]], armed): send(w)
        # once a day, silently: still running, and where the stops of the open trades belong now
        if T.now() // V.STEP["1d"] == day[0] or any(blind.values()): return
        day[0] = T.now() // V.STEP["1d"]
        # plan: signalled in the hour that is still running, so the user may hold it already
        held = [(k, x["dir"], x["setup"], x["stop"], x["id"]) if isinstance(x, dict) else (k, x.dir, x.s.key, x.stop, x.id) for k, x in (*tr.pos.items(), *tr.plan.items())]
        open_ = [f"{PAPER if rules[k[0]].edition == 'scalp' else ''}{k[1]} {'LONG' if d == 1 else 'SHORT'} {V.SETUP_NAMES[su]}: stop now {num(stop)}" for k, d, su, stop, i in held if i not in T.MISSED]
        send("Daily note | still watching " + str(len(T.COINS) - len(blind)) + " markets | " + (" | ".join(open_) or "no open trades"), quiet=True)

    scalp, armed, blind = [k for k in use if k[0] == "s"], {}, {}         # blind: coin -> since when it has no prices, 0 once the user knows
    rules = {k: replace(V.VERSIONS[k], fall_up=a.fall) if k in scalp else V.VERSIONS[k] for k in use}
    send("Watching | " + ", ".join(c.removesuffix("USDT") for c in T.COINS) + f" ({'spot' if a.spot else 'futures'} prices) | risk per trade: " + ", ".join(f"{V.VERSIONS[k].edition} {risk[V.VERSIONS[k].edition]:.2g}%" + " on paper" * (k in scalp) for k in use)
         + " | silent until something happens; Ctrl+C stops it", quiet=True)
    # trades that were open at the last start are followed to their end, whatever the coins and options are now
    T.ONLY, ended = {(k, c) for k in use for c in T.COINS if k not in scalp or c not in T.metals.COINS}, {e["id"] for e in old if e["ev"] in ("close", "void")}
    for e in old:
        if e["ev"] == "signal" and e["id"] not in ended and e["version"] in V.VERSIONS and (e["version"], e["coin"]) not in T.ONLY:
            what = f"{e['coin']} {e['side']} {V.SETUP_NAMES[e['setup']]}"
            if e["coin"] not in trading: send(f"NOT FOLLOWED | {what} | this coin has no prices here, look after the trade yourself"); continue
            rules.setdefault(e["version"], V.VERSIONS[e["version"]]); T.COINS += [e["coin"]] * (e["coin"] not in T.COINS)
            send(f"Still following | {what} until it is over", quiet=True)
    # trades the rules hold already: those that can still be joined are told, the others only named
    open_now = {(e["version"], e["coin"]) for e in old if e["ev"] == "signal" and e["id"] not in ended}; known = {e["id"] for e in old if e["ev"] == "signal"}; version = next((k for k in use if k[0] == "v"), None); late, taken = [], sum(k[0] == version for k in open_now)
    for e in running(version, [c for c in T.COINS if (version, c) in T.ONLY and (version, c) not in open_now], a.longs_only) if version else ():
        if e["id"] in known: continue
        with open(T.LEDGER, "a") as f: f.write(json.dumps({k: x for k, x in e.items() if k not in ("px", "stop_now")}) + "\n")
        if lateness(e) <= LATE["main"] and taken < a.max_main: send(words(e, sides, risk)); taken += 1
        else: T.MISSED.add(e["id"]); sides[e["id"]] = e["side"]; late.append(f"{e['coin']} {e['side']}")
    if late: send("Already running | " + ", ".join(late) + " | too late to join, nothing more is said about them", quiet=True)
    try:
        T.main(rules, tell, after_scan, {k: a.max_main for k in use if k[0] == "v"}, a.longs_only)
    except KeyboardInterrupt:
        print("Stopped. Signals from now on are not seen; trades that are open are picked up again at the next start.")


if __name__ == "__main__":
    main()
