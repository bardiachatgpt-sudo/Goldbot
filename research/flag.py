"""User's FLAG (22 Dec): pole (fast move >= 3 ATR in <= 12 M5 candles) -> flag = channel / rectangle / triangle against
the pole; the with-pole line is anchored at the pole extreme (user's sketch) -> break (close beyond that line) or fail
(close beyond the other line / pole origin). M5, past-only. No retracement-% limit (user). Bear case coded, bull mirror."""
import numpy as np, pandas as pd

POLE_ATR, POLE_MAX, MIN_BARS, MAX_BARS = 3.0, 12, 4, 40
BRK = 0.25          # a break / fail needs a close at least 0.25 ATR beyond the line (user's 7 Jan markup)

def atr(h, l, c, n=14):
    tr = np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]
    return pd.Series(tr).rolling(n, min_periods=1).mean().values

def _pole(h, l, o, c, A, i):
    """Pole ending at bar i (its low = lowest since the start), start = highest high of the last POLE_MAX bars."""
    a = max(0, i - POLE_MAX); s = a + int(np.argmax(h[a:i + 1]))
    if s < i and l[i] <= l[s:i + 1].min() and h[s] - l[i] >= POLE_ATR * A[s] and (c[s:i + 1] < o[s:i + 1]).mean() >= .5:
        return s
    return None

def _lines(h, l, c, p, i, A):
    """User's markup 22 Dec. Bear coords (pole DOWN). With-pole line (lower) = from the pole low through a later swing
    low, the STEEPEST one with no close below it up to bar i (wicks may poke). Other line (upper): the line over the
    swing highs (widest span, no swing high above it) if it CONVERGES with the lower line (triangle); otherwise a
    PARALLEL to the lower line through the highest swing high (channel / rectangle)."""
    sh = [j for j in range(p + 1, i) if h[j] > h[j - 1] and h[j] > h[j + 1]]
    sl = [j for j in range(p + 1, i) if l[j] < l[j - 1] and l[j] < l[j + 1]]
    if len(sh) < 2 or not sl: return None
    xs = np.arange(p + 1, i + 1); la = None
    for j in sorted(sl, key=lambda j: -(l[j] - l[p]) / (j - p)):
        a = (l[j] - l[p]) / (j - p)
        if not (c[xs] < l[p] + a * (xs - p) - 1e-9).any(): la = a; break
    if la is None: return None
    lb = l[p] - la * p
    best = None
    for x in range(len(sh)):
        for y in range(x + 1, len(sh)):
            j1, j2 = sh[x], sh[y]; a = (h[j2] - h[j1]) / (j2 - j1); b = h[j1] - a * j1
            if all(h[j] <= a * j + b + 1e-9 for j in sh) and (best is None or j2 - j1 > best[2]): best = (a, b, j2 - j1)
    pb = max(h[j] - la * j for j in sh)                        # parallel through the highest swing high
    w0 = pb + la * p - l[p]
    if best is not None:
        ua, ub, _ = best; w1 = (ua - la) * i + ub - lb
        # triangle only when the other line is flat or slopes the other way (user's sketch); both lines the same way
        # (7 Jan markup) = a channel, drawn parallel
        if w0 > 0 and 0 < w1 < .6 * ((ua - la) * p + ub - lb) and ua <= .05 * A[p]:
            return ua, ub, la, lb, "triangle"
    return la, pb, la, lb, ("rectangle" if abs(la) <= .05 * A[p] else "channel")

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
        L = _lines(h, l, c, p, i - 1, A)                        # lines from the bars BEFORE this one
        if f["state"] == "pole":
            if i - p > MAX_BARS: cur = None; continue
            if L is None or i - p < MIN_BARS: continue
            ua, ub, la, lb, typ = L
            if la < -.05 * A[p]: continue                       # lower line still falling = trend, not a flag
            if c[i] < la * i + lb or c[i] > ua * i + ub: continue
            f.update(state="flag", seen=i, typ=typ, lines=L[:4])
            continue
        if L is not None and L[2] >= -.05 * A[p]:
            f["lines"] = L[:4]; f["typ"] = L[4]
        ua, ub, la, lb = f["lines"]; tol = BRK * A[i]; up, lo = ua * i + ub + tol, la * i + lb - tol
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
        for k in ("lines",):
            ua, ub, la, lb = f[k]; g[k] = (-la, -lb, -ua, -ub)
        res.append(g)
    return sorted(res, key=lambda f: f["seen"])
