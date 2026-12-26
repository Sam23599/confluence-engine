"""The alerts of the two TradingView scripts without a paid TradingView plan: this program watches the coins itself.

    python alerts.py                                      the eight default coins, notifications on this Mac
    python alerts.py BTC ETH SOL --main-risk 0.24 --scalp-risk 0.48
    python alerts.py --max-main 3 --main-risk 0.16        never more than three main trades at once, later signals are left out
    python alerts.py --longs-only                         no shorts, for spot accounts
    python alerts.py --steady --marks                     the other exit styles; --no-main or --no-scalp to leave one out
    python alerts.py --test                               send one test message and stop
    python alerts.py --report                             what became of the signals so far

On the phone, through Telegram: create a bot with @BotFather, send it any message, then start this program with the token
it gave you. The first start prints your chat number; after that use both.
    TELEGRAM_TOKEN=123:abc TELEGRAM_CHAT=4567 python alerts.py

Risk per trade: see the table in the README. The defaults fit 8 to 10 coins with both editions on one account.

It never sends an order and needs no exchange key. It only works while the computer is on (macOS: caffeinate -i python alerts.py).
Signals, exits and stops come from engine_v2, the same rules as the scripts. They are kept in ../live/alerts.jsonl.
"""
import argparse, json, os, subprocess, sys
from dataclasses import replace
import numpy as np
import pandas as pd
import requests
import engine_v2 as V, paper_v2 as T

TOKEN, CHAT = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT")
API = "https://api.telegram.org/bot%s/%s"
LATE = {"main": 12 * 3600, "scalp": 300}                    # seconds after which a new trade is no longer worth taking
READY = .75                                                # share of the needed fall at which "get ready" is sent; again only after it was below half


def num(x): return f"{x:.6g}" if abs(x) < 100_000 else f"{x:.0f}"


def send(text, quiet=False):
    print(pd.Timestamp.now().strftime("%d %b %H:%M"), text, flush=True)
    if sys.platform == "darwin":
        title, _, body = text.partition(" | "); sound = "" if quiet else ' sound name "Glass"'
        subprocess.run(["osascript", "-e", "on run a", "-e", "display notification (item 1 of a) with title (item 2 of a)" + sound, "-e", "end run", body or title, title],
                       capture_output=True)
    if TOKEN and CHAT:
        for _ in range(3):
            try:
                r = requests.post(API % (TOKEN, "sendMessage"), json=dict(chat_id=CHAT, text=text.replace(" | ", "\n"), disable_notification=quiet), timeout=15)
                if r.ok: break
                print("Telegram refused the message:", r.json().get("description", r.status_code), flush=True)
            except (requests.RequestException, ValueError):
                print("Telegram cannot be reached", flush=True)         # never print the exception: it contains the token


def words(e, sides, risk):
    """The message for one ledger line, or None. sides: trade id -> side, risk: edition -> % of the account per trade."""
    v = V.VERSIONS.get(e.get("version", "")); ev, coin = e["ev"], e.get("coin")
    if v is None: return None
    if ev == "signal":
        su = next(s for s in v.setups if s.key == e["setup"]); ref, stop, late = e["price"], e["stop"], e["lag_s"]
        sides[e["id"]] = e["side"]
        head = f"{coin} fast-fall BUY, down {100 * e['fall'] / ref:.1f}% in 4 hours" if v.edition == "scalp" else f"{coin} {e['side']} {V.SETUP_NAMES[e['setup']]}"
        if late > LATE[v.edition]: return f"{head} | MISSED {late // 60} minutes ago, do not chase it"
        out = [head, f"entry about {num(ref)}", f"stop {num(stop)} ({e['risk_pct']:.1f}%)"]
        if e.get("tp1"): out.append(f"TP1 {num(e['tp1'])} (half{', then stop to entry' if su.to_entry else ''})")
        if e.get("tp2"): out.append(f"TP2 {num(e['tp2'])}")
        if su.trail: out.append(f"then trail by {num(su.trail / su.stop * abs(ref - stop))}")
        if su.hold_h: out.append(f"sell after {su.hold_h:.0f} hours")
        return " | ".join(out + [f"position {min(100 * risk[v.edition] * e['size'] / e['risk_pct'], 500):.1f}% of the account"])
    who = f"{coin} {sides.get(e.get('id'), '')}".strip()
    if ev == "void": return f"{who} | no trade: the price opened beyond the stop"
    if ev == "tp1": return f"{who} | TP1 reached: close half now" + (" and move the stop to the entry price" if v.edition == "scalp" else "")
    if ev == "leave": return f"{who} | " + ("4 hours are over: sell now" if e["why"] == "TIME" else "price has crashed: close the short now")
    if ev == "close": return f"{who} | trade over at {num(e['exit'])}, result {e['net_R']:+.1f} R" + ("" if e["why"] in ("TIME", "COVER") else " | close yours if it is still open")
    return None                                             # opened, or the trailing stop moved: that is in the daily note


def ready(tr, v, armed):
    """GET READY messages for the last closed candle: a fall that is three quarters done. Not a signal."""
    out = []
    for coin in T.COINS:
        ch = tr.arr(coin, v.chart); r = V.readings(ch, ch["step"], {tf: tr.arr(coin, tf) for tf in ("1h", "4h", "1d")}); t = r["d_trend"][-1]
        need = v.fall_up if t > .9 else v.fall_mixed if t >= -.9 else np.nan                       # nan: full downtrend or no trend yet
        done = r["fall"][-1] / need
        if done < .5: armed[coin] = True
        elif done >= READY:
            if armed.get(coin, True) and done < 1 and (v.name, coin) not in tr.pos:
                k, day = V.FALL_H * V.HOUR // ch["step"], tr.arr(coin, "1d")
                level = ch["c"][-k] - need * V.seen(ch, day, V.atr(day))[-1]                      # what the next candle has to close at
                out.append(f"{coin} GET READY, no buy yet | fell {r['fall'][-1]:.2f} of the {need:.2f} daily ATRs needed | buy only if a 5-minute candle closes at or below {num(level)} | price now {num(ch['c'][-1])}")
            armed[coin] = False
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("coins", nargs="*", default="BTC ETH SOL XRP BNB DOGE ADA LINK".split())
    a.add_argument("--main-risk", type=float, help="%% of the account per main trade (0.08, or 0.1 without the scalp)")
    a.add_argument("--scalp-risk", type=float, help="%% of the account per scalp (0.16, or 0.2 without the main edition)")
    a.add_argument("--spot", action="store_true", help="read Binance spot prices (default: perpetual futures, the same prices as CoinDCX futures)")
    a.add_argument("--fall", type=float, default=1.25, help="fall that makes a scalp in a daily uptrend, in daily ATRs (1.25; 1.0 gives more signals and less profit on each)")
    a.add_argument("--max-main", type=int, default=999, help="most main trades open at once (the scalp has no limit: its later buys earn the most)")
    for f, h in (("longs-only", "no shorts, for spot accounts"), ("steady", "main: sell half at a profit of 1 R"), ("marks", "scalp: two take-profits instead of 4 hours"),
                 ("no-main", "leave out the main edition"), ("no-scalp", "leave out the scalp edition"), ("test", "send one test message and stop"), ("report", "show what became of the signals so far")):
        a.add_argument("--" + f, action="store_true", help=h)
    a = a.parse_args()
    if TOKEN and not CHAT:
        got = requests.get(API % (TOKEN, "getUpdates"), timeout=15).json().get("result", [])
        chats = {m["message"]["chat"]["id"]: m["message"]["chat"].get("first_name", "") for m in got if "message" in m}
        raise SystemExit("\n".join(f"Start again with TELEGRAM_CHAT={k}   ({n})" for k, n in chats.items()) or "Send your bot a message in Telegram first, then start again.")
    if a.test: return send("Test | alerts from Confluence Engine arrive here")
    use = ([] if a.no_main else ["v2.3 steady" if a.steady else "v2.3"]) + ([] if a.no_scalp else ["s1.5 marks" if a.marks else "s1.5"])
    T.COINS = [c.upper().removesuffix("USDT") + "USDT" for c in a.coins]
    T.LEDGER, T.STATUS = (os.path.join(T.HERE, "..", "live", f) for f in ("alerts.jsonl", "status_alerts.json"))
    if a.report: return T.report() if os.path.exists(T.LEDGER) else print("Nothing recorded yet.")
    T.SOURCE = T.SPOT if a.spot else T.FUTURES
    try:
        info = requests.get(T.SOURCE.replace("klines", "exchangeInfo"), timeout=30).json()["symbols"]
    except requests.RequestException:
        raise SystemExit("Binance cannot be reached. Check the internet connection and start again.")
    trading = {x["symbol"] for x in info if x["status"] == "TRADING"}; wrong = [c.removesuffix("USDT") for c in T.COINS if c not in trading]
    if wrong: raise SystemExit(f"Not traded against USDT on Binance {'spot' if a.spot else 'futures'}: " + ", ".join(wrong))
    old = [json.loads(x) for x in open(T.LEDGER)] if os.path.exists(T.LEDGER) else []
    share = .8 if len(use) == 2 else 1                                     # both editions on one account: a fifth less on each
    risk = dict(main=a.main_risk or .1 * share, scalp=a.scalp_risk or .2 * share)
    sides, day = {e["id"]: e["side"] for e in old if e["ev"] == "signal"}, [T.now() // V.STEP["1d"]]

    def tell(e):
        w = words(e, sides, risk)
        if w: send(w)

    def after_scan(tr):
        if scalp:
            for w in ready(tr, rules[scalp[0]], armed): send(w)
        # once a day, silently: still running, and where the stops of the open trades belong now
        if T.now() // V.STEP["1d"] == day[0]: return
        day[0] = T.now() // V.STEP["1d"]
        open_ = [f"{k[1]} {'LONG' if p.dir == 1 else 'SHORT'}: stop now {num(p.stop)}" for k, p in tr.pos.items()]
        send("Daily note | still watching " + str(len(T.COINS)) + " coins | " + (" | ".join(open_) or "no open trades"), quiet=True)

    scalp, armed = [k for k in use if k[0] == "s"], {}
    rules = {k: replace(V.VERSIONS[k], fall_up=a.fall) if k in scalp else V.VERSIONS[k] for k in use}
    send("Watching | " + ", ".join(c.removesuffix("USDT") for c in T.COINS) + f" ({'spot' if a.spot else 'futures'} prices) | risk per trade: " + ", ".join(f"{V.VERSIONS[k].edition} {risk[V.VERSIONS[k].edition]:.2g}%" for k in use)
         + " | silent until something happens; Ctrl+C stops it", quiet=True)
    try:
        T.main(rules, tell, after_scan, {k: a.max_main for k in use if k[0] == "v"}, a.longs_only)
    except KeyboardInterrupt:
        print("Stopped. Signals from now on are not seen; trades that are open are picked up again at the next start.")


if __name__ == "__main__":
    main()
