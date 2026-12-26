"""Ask TradingView's own Pine compiler whether a script is valid (the same check the Pine Editor makes; no login, nothing saved).

    python tv_compile.py file.pine [file2.pine ...]
"""
import json, sys
import requests

URL = "https://pine-facade.tradingview.com/pine-facade/translate_light?user_name=Guest&pine_id=00000000-0000-0000-0000-000000000000"


def check(source: str) -> dict:
    r = requests.post(URL, files={"source": (None, source)}, headers={"Referer": "https://www.tradingview.com/", "User-Agent": "Mozilla/5.0"}, timeout=60)
    r.raise_for_status()
    return r.json()


def show(name, d):
    res = d.get("result") or {}
    errs, warns = res.get("errors2") or res.get("errors") or [], res.get("warnings2") or res.get("warnings") or []
    if not d.get("success", True) and not errs:
        errs = [dict(message=str(d.get("reason") or d)[:400])]
    print(f"{name}: {'OK' if not errs else 'FAILED'}  errors {len(errs)}  warnings {len(warns)}")
    for kind, xs in (("error", errs), ("warning", warns)):
        for e in xs:
            s = e.get("start") or {}
            print(f"   {kind} line {s.get('line', '?')}, column {s.get('column', '?')}: {e.get('message')}")
    return not errs


if __name__ == "__main__":
    ok = True
    for f in sys.argv[1:]:
        ok &= show(f, check(open(f, encoding="utf-8").read()))
    raise SystemExit(0 if ok else 1)
