"""Wave speed / retracement / progress test (user 17 Dec). Run from a folder with replay2.py and sigw_5_1_2026-*.pkl.
M5 = direction (the bot signal side), M1 = waves: zigzag on M1 highs/lows, a wave counts when it is >= MINW x ATR14
(M1) and its end is confirmed by a CONF x ATR reversal; a smaller wave that is broken through is merged (the earlier
pivot is removed). Everything is past-only: features of a signal use M1 bars CLOSED before the entry candle."""
import glob, pickle, sys, numpy as np, pandas as pd
exec(open("replay2.py").read().split("day = sys.argv[1]")[0])
MINW, CONF = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0, float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
H, L, C, T = df.High.values, df.Low.values, df.Close.values, df.index
tr = np.maximum(H[1:], C[:-1]) - np.minimum(L[1:], C[:-1]); tr = np.r_[H[0] - L[0], tr]
ATR = pd.Series(tr).rolling(14).mean().bfill().values

sigs = []
for f in sorted(glob.glob("sigw_5_1_2026-*.pkl")): sigs += pickle.load(open(f, "rb"))
sigs = [s for s in sigs if s["session"] != "Off"]
need = {}                                   # bar index k (entry candle) -> signals; snapshot uses bars < k
for s in sigs:
    need.setdefault(int(T.searchsorted(s["t"])), []).append(s)

# ---- online zigzag, snapshots at the needed bars
piv = []                                     # (price, idx, kind +1 high / -1 low)
d = 0; ext = (H[0], 0); lo0 = (L[0], 0)
snap = {}
keys = sorted(need)
ki = 0
for i in range(len(H)):
    while ki < len(keys) and keys[ki] == i:   # state after bar i-1 closed
        snap[i] = (list(piv[-6:]), d, ext, ATR[i - 1]); ki += 1
    a = ATR[i]
    if d == 0:                               # start: first move of 1 ATR decides
        if H[i] - lo0[0] >= MINW * a: piv.append((lo0[0], lo0[1], -1)); d, ext = 1, (H[i], i)
        elif ext[0] - L[i] >= MINW * a: piv.append((ext[0], ext[1], 1)); d, ext = -1, (L[i], i)
        else:
            if H[i] > ext[0]: ext = (H[i], i)
            if L[i] < lo0[0]: lo0 = (L[i], i)
        continue
    if d > 0:
        if H[i] > ext[0]: ext = (H[i], i)
        P = piv[-1][0]
        if ext[0] - P >= MINW * a and ext[0] - L[i] >= CONF * a:
            piv.append((ext[0], ext[1], 1)); d, ext = -1, (L[i], i)
        elif L[i] < P and len(piv) >= 2:     # small up wave broken: the down wave goes on
            piv.pop(); d, ext = -1, (L[i], i)
    else:
        if L[i] < ext[0]: ext = (L[i], i)
        P = piv[-1][0]
        if P - ext[0] >= MINW * a and H[i] - ext[0] >= CONF * a:
            piv.append((ext[0], ext[1], -1)); d, ext = 1, (H[i], i)
        elif H[i] > P and len(piv) >= 2:
            piv.pop(); d, ext = 1, (H[i], i)

def outcome(s, rr):
    side, e, sl = s["side"], s["entry"], s["sl"]; risk = abs(e - sl); tp = e + side * rr * risk
    j = T.searchsorted(s["t"]) + 1
    for k in range(j, min(j + 5000, len(T))):
        if (L[k] <= sl if side > 0 else H[k] >= sl): return -1
        if (H[k] >= tp if side > 0 else L[k] <= tp): return rr
    return None

rows = []
for k, ss in need.items():
    pv, dd, ex, a = snap[k]
    pts = pv[:]                              # + the current wave if it is already >= MINW ATR
    if dd and pts and abs(ex[0] - pts[-1][0]) >= MINW * a:
        pts = pts + [(ex[0], ex[1], dd)]
    waves = [(pts[j - 1], pts[j]) for j in range(1, len(pts))][-5:]
    for s in ss:
        side = s["side"]
        f = dict(t=s["t"], m=s["t"].strftime("%m"), side=side, risk=abs(s["entry"] - s["sl"]), atr=a)
        W = []
        for p0, p1 in waves:
            dist = abs(p1[0] - p0[0]); bars = max(1, p1[1] - p0[1])
            W.append(dict(dir=np.sign(p1[0] - p0[0]), dist=dist, bars=bars, spd=dist / bars, end=p1[0]))
        withw = [w for w in W if w["dir"] == side]; cnt = [w for w in W if w["dir"] == -side]
        f["nw"] = len(W)
        if len(withw) >= 2 and len(cnt) >= 2:
            sw = np.mean([w["spd"] for w in withw[-2:]]); sc = np.mean([w["spd"] for w in cnt[-2:]])
            f["SR"] = sw / sc
            f["SR_last"] = withw[-1]["spd"] / cnt[-1]["spd"]
            retr = [W[j]["dist"] / W[j - 1]["dist"] for j in range(1, len(W))]
            f["retr"] = np.mean(retr[-4:])                       # each wave vs the one before it
            f["retr_min"] = np.min(retr[-4:])
            prog = [side * (withw[j]["end"] - withw[j - 1]["end"]) / a for j in range(1, len(withw))]
            f["prog"] = prog[-1]; f["prog2"] = sum(prog[-2:])     # ATR units, + = new extreme in the trend direction
            f["exh"] = (withw[-1]["spd"] < withw[-2]["spd"]) and (cnt[-1]["spd"] > cnt[-2]["spd"])
        f["r1"], f["r2"] = outcome(s, 1), outcome(s, 2)
        rows.append(f)
R = pd.DataFrame(rows).sort_values("t").dropna(subset=["r1", "r2"]).reset_index(drop=True)
R["sp"] = 0.3 / R.risk
R.to_pickle(f"waves_{MINW}_{CONF}.pkl")
print("signals", len(R), "with wave features", R.SR.notna().sum())
