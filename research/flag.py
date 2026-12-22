"""User's FLAG (22 Dec): pole (fast move >= 3 ATR in <= 12 M5 candles) -> flag = channel / rectangle / triangle against
the pole; the with-pole line is anchored at the pole extreme (user's sketch) -> break (close beyond that line) or fail
(close beyond the other line / pole origin). M5, past-only. No retracement-% limit (user). Bear case coded, bull mirror."""
import numpy as np, pandas as pd

POLE_ATR, POLE_MAX, MIN_BARS, MAX_BARS, TOL = 3.0, 12, 4, 40, 0.05

def atr(h, l, c, n=14):
    tr = np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]
    return pd.Series(tr).rolling(n, min_periods=1).mean().values

def _pole(h, l, o, c, A, i):
    """Pole ending at bar i (its low = lowest since the start), start = highest high of the last POLE_MAX bars."""
    a = max(0, i - POLE_MAX); s = a + int(np.argmax(h[a:i + 1]))
    if s < i and l[i] <= l[s:i + 1].min() and h[s] - l[i] >= POLE_ATR * A[s] and (c[s:i + 1] < o[s:i + 1]).mean() >= .5:
        return s
    return None

def _lines(h, l, p, i, tol):
    """Upper = tightest line over the flag's swing highs (no swing high above it); lower = from the pole low through the
    swing low with the smallest slope (all swing lows on/above it). Swings need a closed right neighbour."""
    sh = [j for j in range(p + 1, i) if h[j] > h[j - 1] and h[j] > h[j + 1]]
    sl = [j for j in range(p + 1, i) if l[j] < l[j - 1] and l[j] < l[j + 1]]
    if len(sh) < 2 or not sl: return None
    best = None
    for x in range(len(sh)):
        for y in range(x + 1, len(sh)):
            j1, j2 = sh[x], sh[y]; a = (h[j2] - h[j1]) / (j2 - j1); b = h[j1] - a * j1
            if all(h[j] <= a * j + b + tol for j in sh):
                m = (-(j2 - j1), (a * np.arange(p, i + 1) + b).mean())   # widest span, then tightest
                if best is None or m < best[0]: best = (m, a, b, j1, j2)
    if best is None: return None
    js = min(sl, key=lambda j: (l[j] - l[p]) / (j - p)); la = (l[js] - l[p]) / (js - p)
    return best[1], best[2], la, l[p] - la * p, (best[3], best[4]), js

def _typ(ua, ub, la, lb, p, i, l, A):
    w0, w1 = ua * p + ub - l[p], (ua - la) * i + ub - lb
    if w0 <= 0 or w1 <= 0: return None
    ratio, su, slo = w1 / w0, ua / A[p], la / A[p]
    if ratio > 1.5 or (su < -.05 and slo < -.05): return None
    return "triangle" if ratio < .6 else ("rectangle" if abs(su) <= .05 and abs(slo) <= .05 else "channel")

def scan_side(h, l, c, o, A):
    n = len(c); out = []; cur = None
    for i in range(1, n):
        if cur is not None and cur["state"] == "pole" and l[i] < l[cur["p"]]:
            s = _pole(h, l, o, c, A, i)
            cur = dict(s=s, p=i, state="pole") if s is not None else None
            continue
        if cur is None:
            s = _pole(h, l, o, c, A, i)
            if s is not None: cur = dict(s=s, p=i, state="pole")
            continue
        f = cur; s, p = f["s"], f["p"]
        if c[i] > h[s] or h[i] > h[s]:
            if f["state"] == "flag": f.update(end=i, how="failed (beyond the pole start)"); out.append(f)
            cur = None; continue
        L = _lines(h, l, p, i, TOL * A[p])
        if f["state"] == "pole":
            if i - p > MAX_BARS: cur = None; continue
            if L is None or i - p < MIN_BARS: continue
            ua, ub, la, lb, _, _ = L; xs = np.arange(p + 1, i + 1)
            if (c[xs] > ua * xs + ub).any() or (c[xs] < la * xs + lb).any(): continue
            w0, w1 = ua * p + ub - l[p], (ua - la) * i + ub - lb
            if w0 <= 0 or w1 <= 0: continue
            typ = _typ(ua, ub, la, lb, p, i, l, A)
            if typ is None: continue                                # widening, or still trending with the pole
            f.update(state="flag", seen=i, typ=typ, lines=L[:4], seen_lines=L[:4], touches=L[4:])
            continue
        if L is not None and _typ(*L[:4], p, i, l, A):
            f["lines"] = L[:4]; f["touches"] = L[4:]; f["typ"] = _typ(*L[:4], p, i, l, A)
        ua, ub, la, lb = f["lines"]; up, lo = ua * i + ub, la * i + lb
        if c[i] < lo:   f.update(end=i, how="BREAK with the pole"); out.append(f); cur = None
        elif c[i] > up: f.update(end=i, how="failed (close above the upper line)"); out.append(f); cur = None
        elif up <= lo:  f.update(end=i, how="apex reached"); out.append(f); cur = None
        elif i - p > 2 * MAX_BARS: f.update(end=i, how="too long"); out.append(f); cur = None
    return out

def scan(df):
    o, h, l, c = (df[k].values.astype(float) for k in ("OPEN", "HIGH", "LOW", "CLOSE"))
    A = atr(h, l, c)
    res = [dict(f, side="SELL") for f in scan_side(h, l, c, o, A)]
    for f in scan_side(-l, -h, -c, -o, A):
        g = dict(f, side="BUY", how=f["how"].replace("close above the upper line", "close below the lower line"))
        for k in ("lines", "seen_lines"):
            ua, ub, la, lb = f[k]; g[k] = (-la, -lb, -ua, -ub)
        res.append(g)
    return sorted(res, key=lambda f: f["seen"])
