import pickle, glob, numpy as np, pandas as pd
exec(open("replay2.py").read().split("day = sys.argv[1]")[0])
H, L, C, T = df.High.values, df.Low.values, df.Close.values, df.index
sigs = []
for f in sorted(glob.glob("sig_5_1_2026-*.pkl")): sigs += pickle.load(open(f,"rb"))
sigs = [s for s in sigs if s["session"] != "Off"]
# M1 fractal lows / highs (3 candles), confirmed at bar j+1
n = len(H)
flo = np.zeros(n, bool); fhi = np.zeros(n, bool)
flo[1:-1] = (L[1:-1] < L[:-2]) & (L[1:-1] < L[2:])
fhi[1:-1] = (H[1:-1] > H[:-2]) & (H[1:-1] > H[2:])
def m1_state(k, side, body):
    """k = entry bar index; look at closed bars < k. sell: last confirmed swing LOW taken?"""
    j = k - 2                                    # newest swing that is confirmed by bar k-1
    arr = flo if side < 0 else fhi
    while j > k - 400 and not arr[j]: j -= 1
    if not arr[j]: return None
    lvl = L[j] if side < 0 else H[j]
    seg = slice(j + 2, k)                         # bars after confirmation, before the entry bar
    if side < 0:
        x = C[seg] if body else L[seg]
        return bool((x < lvl).any())
    x = C[seg] if body else H[seg]
    return bool((x > lvl).any())
def outcome(s, rr):
    side, e, sl = s["side"], s["entry"], s["sl"]; risk = abs(e - sl); tp = e + side*rr*risk
    j = T.searchsorted(s["t"]) + 1
    for k in range(j, min(j + 5000, n)):
        if (L[k] <= sl if side > 0 else H[k] >= sl): return -1, risk
        if (H[k] >= tp if side > 0 else L[k] <= tp): return rr, risk
    return None, risk
rows = []
for s in sigs:
    k = T.searchsorted(s["t"])
    r1, risk = outcome(s, 1); r2, _ = outcome(s, 2)
    rows.append(dict(m=s["t"].strftime("%m"), side=s["side"], wick=m1_state(k, s["side"], False),
                     body=m1_state(k, s["side"], True), r1=r1, r2=r2, risk=risk))
R = pd.DataFrame(rows).dropna(subset=["r1","r2"])
R["sp"] = 0.3 / R.risk
def rep(name, d):
    mo = d.groupby("m").r2.sum()
    print(f"{name:28s} n={len(d):6d} /month {len(d)/10.5:6.0f} win1R {100*(d.r1>0).mean():5.1f}% "
          f"1R {d.r1.sum():7.0f} 2R {d.r2.sum():7.0f} spread {-d.sp.sum():7.0f} "
          f"2R months+ {(mo>0).sum()}/11 stop ${d.risk.median():.2f}")
rep("all", R)
for col in ("wick","body"):
    rep(f"M1 {col}: inducement TAKEN", R[R[col]==True])
    rep(f"M1 {col}: NOT taken (skip)", R[R[col]==False])
R.to_pickle("fractal_rows.pkl")
