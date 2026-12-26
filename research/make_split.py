"""Cut the discovery set (majors, up to the end of 2024) out of data/research/open into data/research/discovery."""
import os
import numpy as np
from lab import ROOT, MAJORS
CUT = int(np.datetime64("2025-01-01", "ms").astype("int64"))
os.makedirs(os.path.join(ROOT, "discovery"), exist_ok=True)
for s in MAJORS:
    src, dst = os.path.join(ROOT, "open", f"{s}_5m.npz"), os.path.join(ROOT, "discovery", f"{s}_5m.npz")
    if os.path.exists(src) and not os.path.exists(dst):
        z = np.load(src); k = z["t"] < CUT
        np.savez(dst, **{c: z[c][k] for c in z.files})
        print(s, int(k.sum()), "bars to", np.datetime64(int(z["t"][k][-1]), "ms"))
