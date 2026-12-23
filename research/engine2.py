"""User's own rules (22–23 Dec), no BOS/CHoCH. Downtrend shown, uptrend mirror.
SELL while the trend is down. Watched level = the last M5 swing high (3-candle) before the lowest low (moves with each
new lowest low). An M5 candle CLOSES above it -> go to M1: top = highest M1 high from the lowest low to the M5 break (fixed); WAIT while price pulls back in a small M1 channel; an M1 candle CLOSES above the top -> BUY (trend
up from the lowest low); an M1 candle CLOSES below the channel's lower line (through the last two M1 swing lows, or
flat through one) -> SELL again. The M5 structure keeps updating every closed M5 candle and has priority."""
import numpy as np, pandas as pd

def run(m5, m1):
    """m5 / m1: DataFrames (High, Low, Close) with a tz-aware index (bar open time). Returns a list of
    (time, state, why, level) changes, state in SELL / BUY / WAIT, evaluated at bar closes."""
    t5 = m5.index; t1 = m1.index
    H5, L5, C5 = (m5[k].values for k in ("High", "Low", "Close"))
    H1, L1, C1 = (m1[k].values for k in ("High", "Low", "Close"))
    out = []; side = -1 if C5[20] < C5[0] else 1
    def co5(d): return (H5, L5, C5) if d < 0 else (-L5, -H5, -C5)       # "down" coords: trend down = side -1
    def co1(d): return (H1, L1, C1) if d < 0 else (-L1, -H1, -C1)
    H, L, C = co5(side); h, l, c = co1(side)
    b = int(np.argmin(L[:21])); mode = "trend"; w = None; lvl = None   # lvl = top of a failed attempt
    j1 = 0                                                              # next M1 bar to process
    for i in range(21, len(C5)):
        end5 = t5[i] + pd.Timedelta(minutes=5)
        # M1 bars that closed inside this M5 bar (while watching)
        k_end = int(np.searchsorted(t1, end5))
        if mode == "watch":
            for k in range(max(j1, w["k0"]), k_end):
                # top = fixed: the highest M1 high from the lowest low to the M5 break (user's sketch: the C line)
                if k - 1 > w["k0"] and l[k - 1] < l[k - 2] and l[k - 1] < l[k]:
                    w["lows"].append(k - 1)
                if c[k] > w["top"]:
                    side = -side; H, L, C = co5(side); h, l, c = co1(side)
                    b = int(np.argmin(L[w["b"]:i + 1])) + w["b"]       # extreme of the new trend so far
                    out.append((t1[k] + pd.Timedelta(minutes=1), "BUY" if side > 0 else "SELL",
                                "M1 closed beyond the top", float(w["topr"](w["top"]))))
                    mode = "trend"; w = None; lvl = None; break
                lo = w["lows"]
                if len(lo) >= 2:                                       # a channel needs two M1 swing lows
                    a = (l[lo[-1]] - l[lo[-2]]) / (lo[-1] - lo[-2]); line = l[lo[-1]] + a * (k - lo[-1])
                    if c[k] < line:
                        w["fail"] = w["top"]
                        out.append((t1[k] + pd.Timedelta(minutes=1), "SELL" if side < 0 else "BUY",
                                    "M1 broke the channel", float(w["topr"](line))))
                        mode = "trend"; lvl = w["top"]; w = None; break
        j1 = k_end
        # M5 update (priority)
        if L[i] < L[b]:
            b = i; lvl = None
            if mode == "watch":
                out.append((end5, "SELL" if side < 0 else "BUY", "M5 new extreme", float(w["topr"](L[i]))))
                mode = "trend"; w = None
        if mode == "trend":
            sw = [j for j in range(max(1, b - 60), b) if H[j] > H[j - 1] and H[j] > H[j + 1]]
            need = H[sw[-1]] if sw else None
            if need is not None and lvl is not None: need = max(need, lvl)
            if sw and C[i] > need and i > b:
                lvl = None
                k0 = int(np.searchsorted(t1, t5[b]))
                top = h[k0:int(np.searchsorted(t1, end5))].max()
                topr = (lambda x: x) if side < 0 else (lambda x: -x)
                w = dict(k0=int(np.searchsorted(t1, end5)), top=top, peak=None, lows=[], b=b, topr=topr)
                mode = "watch"
                out.append((end5, "WAIT", f"M5 closed beyond the last swing before the extreme ({topr(H[sw[-1]]):.2f})",
                            float(topr(top))))
    return out
