"""User's own rules (22–23 Dec). Downtrend shown, uptrend = mirror. No other rules.
SELL while the trend is down. Watched level = the last M5 swing high (3-candle) before the lowest low.
An M5 candle CLOSES above it -> WAIT (think nothing). On M1:
  top    = the highest high since the lowest low; if the move is still going at the break, it grows until the
           first M1 candle with a lower high
  middle = the last M5 swing low formed after the lowest low (between the lowest low and the top)
  M1 close above the top                       -> BUY (trend flips)
  M1 close below the middle low                -> SELL
  M1 close below the falling M1 channel (line through its last two, lower, M1 swing lows) -> SELL
  M1 close below the lowest low                -> SELL
The M5 picture keeps updating every closed M5 candle."""
import numpy as np, pandas as pd


SWEEP = False  # True: a WICK beyond the extreme that closes back inside = sweep -> WAIT, M1 decides
RANGE = False  # True: also a range after the extreme (2nd swing NOT beyond the 1st) -> WAIT
CORR = 'm5'   # None = off; 'm5' / 'm1' = where the lower swing high (step 5) is looked for

def run(m5, m1, htf=5):
    """m5 / m1: High/Low/Close with a tz-aware index (bar open time). Returns [(time, state, why, level, extra)]
    (time = close time of the candle that decided it). Past-only: an event at time T uses only candles closed by T."""
    m5 = m5[m5.index >= m1.index[0]]
    if len(m5) < 30:
        return [], 0
    t5, t1 = m5.index, m1.index
    R5 = [m5[k].values.astype(float) for k in ("High", "Low", "Close")]
    R1 = [m1[k].values.astype(float) for k in ("High", "Low", "Close")]
    side = -1 if R5[2][20] < R5[2][0] else 1

    def co(R, d):                       # "down" coordinates: the trend we look at is always down
        return (R[0], R[1], R[2]) if d < 0 else (-R[1], -R[0], -R[2])
    H, L, C = co(R5, side); h, l, c = co(R1, side)
    real = (lambda x: x) if side < 0 else (lambda x: -x)
    out, mode, w, lvl = [], "trend", None, None
    b = int(np.argmin(L[:21]))
    ref, cs = b, None
    k_done = 0
    for i in range(21, len(C)):
        end5 = t5[i] + pd.Timedelta(minutes=htf)
        k_end = int(np.searchsorted(t1, end5))
        if mode == "watch":
            # middle low = last M5 swing low after the lowest low, confirmed by closed M5 bars (<= i-1)
            mids = [j for j in range(b + 1, i - 1) if L[j] < L[j - 1] and L[j] < L[j + 1] and L[j] > L[b]]
            mid = L[mids[-1]] if mids else None
            for k in range(max(k_done, w["k0"]), k_end):
                if w["peak"] is None:
                    w["top"] = max(w["top"], h[k])
                    if h[k] >= w["top"] - 1e-9:
                        pass
                    elif h[k] < w["top"]:
                        w["peak"] = int(np.argmax(h[w["k0"] - 1:k])) + w["k0"] - 1
                elif k - 2 >= w["peak"] and l[k - 1] < l[k - 2] and l[k - 1] < l[k]:
                    w["lows"].append(k - 1)
                tk = t1[k] + pd.Timedelta(minutes=1)
                why = None
                if w["peak"] is not None and c[k] > w["top"]:
                    out.append((tk, "BUY" if side < 0 else "SELL", "M1 closed beyond the top", real(w["top"]), None))
                    side = -side; H, L, C = co(R5, side); h, l, c = co(R1, side)
                    real = (lambda x: x) if side < 0 else (lambda x: -x)
                    b = int(np.argmin(L[w["b"]:i])) + w["b"] if i > w["b"] else w["b"]
                    mode, w, lvl = "trend", None, None
                    ref, cs = i, None
                    break
                lo = w["lows"]
                line = None
                if len(lo) >= 2 and l[lo[-1]] < l[lo[-2]]:          # a FALLING M1 channel (lower lows)
                    a = (l[lo[-1]] - l[lo[-2]]) / (lo[-1] - lo[-2]); line = l[lo[-1]] + a * (k - lo[-1])
                if c[k] < L[b]:
                    why, lv = "M1 closed beyond the lowest low", L[b]
                elif mid is not None and c[k] < mid:
                    why, lv = "M1 closed beyond the middle low", mid
                elif line is not None and c[k] < line:
                    why, lv = "M1 broke the channel", line
                if why:
                    out.append((tk, "SELL" if side < 0 else "BUY", why, real(lv), None))
                    mode, lvl, w = "trend", w["top"], None
                    ref, cs = i, None
                    break
        if mode == "trend" and cs is not None:
            for k in range(k_done, k_end):
                tk = t1[k] + pd.Timedelta(minutes=1)
                if cs["ph"] == "corr":
                    cs["top"] = max(cs["top"], h[k])
                    if cs["hl"] is not None and c[k] < L[cs["hl"]]:
                        cs.update(ph="guard", kb=k, lowk=l[k], i5=i, lh=False)
                        out.append((tk, "WAIT", "guard: M1 closed beyond the correction's last swing", real(L[cs["hl"]]), None))
                else:
                    if h[k] > cs["top"]:
                        cs.update(ph="corr", top=h[k], hl=None, minhl=i)
                        continue
                    if CORR == "m1" and k - 1 > cs["kb"] and h[k - 1] > h[k - 2] and h[k - 1] > h[k]:
                        cs["lh"] = True
                    if cs["lh"] and c[k] < cs["lowk"]:
                        out.append((tk, "SELL" if side < 0 else "BUY", "M1 closed beyond the breaking candle after a lower swing",
                                    real(cs["lowk"]), None))
                        cs, ref = None, i
                        break
        k_done = k_end
        if SWEEP and mode == "trend" and L[i] < L[b] and C[i] > L[b] and i - b >= 3:
            k0 = int(np.searchsorted(t1, t5[i])); j = k0 + int(np.argmax(h[k0:k_end]))
            b, lvl, ref, cs = i, None, i, None
            w = dict(k0=k_end, top=h[j], peak=j, lows=[], b=i)
            mode = "watch"
            out.append((end5, "WAIT", "sweep: wick beyond the extreme, close back inside", real(h[j]), real(L[i])))
            continue
        if L[i] < L[b]:
            if mode == "trend" and cs is not None:      # was WAIT (correction / range): a new extreme -> trend goes on
                out.append((end5, "SELL" if side < 0 else "BUY", "new extreme: the trend goes on", real(L[i]), None))
            b, lvl, ref, cs = i, None, i, None
        if mode == "trend" and CORR and i > ref + 2:
            shs = [j for j in range(ref + 1, i) if H[j] > H[j - 1] and H[j] > H[j + 1]]
            sls = [j for j in range(ref + 1, i) if L[j] < L[j - 1] and L[j] < L[j + 1]]
            if cs is None:
                if len(shs) >= 2 and (RANGE or H[shs[-1]] > H[shs[-2]]) and any(shs[-2] < j < shs[-1] for j in sls):
                    k0 = int(np.searchsorted(t1, t5[b]))
                    cs = dict(ph="corr", top=float(np.max(h[k0:k_end])), hl=None, minhl=ref)
                    out.append((end5, "WAIT", "correction: a higher swing", real(H[shs[-1]]), None))
            if cs is not None and cs["ph"] == "corr":
                c_ = [j for j in sls if j > cs["minhl"]]
                if c_:
                    cs["hl"] = c_[-1]
            if cs is not None and cs["ph"] == "guard" and CORR == "m5" and any(j > cs["i5"] for j in shs):
                cs["lh"] = True
        if mode == "trend" and i > b:
            sw = [j for j in range(max(1, b - 80), b) if H[j] > H[j - 1] and H[j] > H[j + 1]]
            if sw:
                need = H[sw[-1]] if lvl is None else max(H[sw[-1]], lvl)
                if C[i] > need:
                    k0 = int(np.searchsorted(t1, t5[b]))
                    j = k0 + int(np.argmax(h[k0:k_end]))
                    top = h[j]
                    peak = j if j < k_end - 1 else None     # pullback already started -> top fixed; else it grows
                    w = dict(k0=k_end, top=top, peak=peak, lows=[], b=b)
                    mode, cs = "watch", None
                    out.append((end5, "WAIT", "M5 closed beyond the last swing before the extreme", real(top),
                                real(H[sw[-1]])))
    return out, (-1 if R5[2][20] < R5[2][0] else 1)


def bias_at(events, first, t):
    """Direction at time t: +1 BUY, -1 SELL, 0 WAIT (last event closed by t)."""
    side = first
    for ev in events:
        if ev[0] > t:
            break
        side = {"BUY": 1, "SELL": -1, "WAIT": 0}[ev[1]]
    return side
