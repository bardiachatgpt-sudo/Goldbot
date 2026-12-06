"""Check of the pasted 'machine notebook' claim (6 Dec): when M1, M5, M15, M30 all moved the same way over their
last 3 closed candles, price tends to REVERSE. Fade it at market (spread included), stop = target = $S or 1.5×ATR60,
first touch within 30 / 120 bars, then no new trade for 30 min. Train Jan–Jun, test Jul–Nov. No Off session."""
import sys
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.config import session_of
exec(open("/home/user/Goldbot/research/m1scan.py").read().split("def outcome")[0].replace("S = float", "S0 = float"))
end = idx + pd.Timedelta(minutes=1); cser = pd.Series(c, index=idx)
dirs = {}
for k in (1, 5, 15, 30, 60):
    x = cser.resample(f"{k}min", label="right", closed="left").last().dropna()
    dd = np.sign(x - x.shift(3))
    dirs[k] = dd.reindex(end, method="ffill").values
tr_ = pd.Series(np.maximum(h, np.r_[c[0], c[:-1]]) - np.minimum(l, np.r_[c[0], c[:-1]])).rolling(60).mean().values
off = np.array([session_of(z) == "Off" for z in idx])
def run(tfs, stop, hor, fade=True):
    al = np.ones(N, bool); s0 = dirs[tfs[0]]
    for k in tfs: al &= (dirs[k] == s0)
    al &= (s0 != 0) & ~off & ~np.isnan(tr_)
    out = []; nxt = 0
    for i in np.flatnonzero(al):
        if i < nxt or i + hor >= N: continue
        d = -s0[i] if fade else s0[i]; S = stop if stop > 0 else -stop * tr_[i]
        e = c[i] + sp[i] if d > 0 else c[i]; r = 0.0
        for j in range(i + 1, i + hor + 1):
            if d > 0: lo, hi = l[j] <= e - S, h[j] >= e + S
            else: lo, hi = h[j] + sp[i] >= e + S, l[j] + sp[i] <= e - S
            if lo: r = -1; break
            if hi: r = 1; break
        else:
            ex = c[i + hor] if d > 0 else c[i + hor] + sp[i]; r = d * (ex - e) / S
        out.append((idx[i], r)); nxt = i + 30
    return pd.DataFrame(out, columns=["t", "r"])
print("tfs | stop | hor | train n/win/R | test n/win/R")
for tfs in ((1, 5, 15), (1, 5, 15, 30), (1, 5, 15, 30, 60)):
    for stop in (4, 8, -1.5):
        for hor in (30, 120):
            df_ = run(tfs, stop, hor); m = df_.t < pd.Timestamp("2026-07-01", tz="UTC")
            a, b = df_[m].r, df_[~m].r
            print(tfs, stop, hor, f"| {len(a)} {np.mean(a>0):.0%} {a.sum():+.0f}R | {len(b)} {np.mean(b>0):.0%} {b.sum():+.0f}R")
