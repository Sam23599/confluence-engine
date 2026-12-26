"""Open the locked box once, for the final check. Joins the 2026 candles to the older ones and writes data/research/all/.
    python open_lockbox.py"""
import hashlib, os, stat, time
import numpy as np
import lab

BOX, OUT, OPEN = (os.path.join(lab.ROOT, x) for x in ("lockbox", "all", "open"))

if __name__ == "__main__":
    os.chmod(BOX, 0o755)
    for line in open(os.path.join(lab.ROOT, "lockbox.sha256")):                      # untouched since the download?
        want, name = line.split(); got = hashlib.sha256(open(os.path.join(BOX, name), "rb").read()).hexdigest()
        assert got == want, f"{name} has changed"
    print("28 files unchanged since", time.strftime("%H:%M", time.localtime(os.path.getmtime(os.path.join(lab.ROOT, "lockbox.sha256")))))
    os.makedirs(OUT, exist_ok=True)
    for f in sorted(os.listdir(BOX)):
        z = np.load(os.path.join(BOX, f)); a = {k: z[k] for k in z.files}; old = os.path.join(OPEN, f)
        if os.path.exists(old):
            y = np.load(old); k = a["t"] > y["t"][-1]; a = {c: np.concatenate([y[c], a[c][k]]) for c in a}
        assert (np.diff(a["t"]) > 0).all(); np.savez(os.path.join(OUT, f), **a)
        print(f[:-7], len(a["t"]), np.datetime64(int(a["t"][0]), "ms"), "->", np.datetime64(int(a["t"][-1]), "ms"))
