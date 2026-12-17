"""Flag test (user 17 Dec: "most stops are inside a flag"). Past-only on closed M5 candles before the entry candle.
Bull flag at bar b: E = highest high of the last 18 closed bars, 3..15 bars ago; impulse = H[E] - lowest low of the 6
bars up to E >= 2 ATR14(M5); pullback = H[E] - lowest low after E, > 0 and < 50% of the impulse. Bear mirror.
Breakout: flag present on bar b-1 and bar b closes beyond E (direction of the impulse)."""
import numpy as np, pandas as pd, sys
exec(open("replay2.py").read().split("day = sys.argv[1]")[0])
R = pd.read_pickle("waves_1.0_0.5.pkl")
m5 = df.resample("5min").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
H, L, C = m5.High.values, m5.Low.values, m5.Close.values
tr = np.r_[H[0]-L[0], np.maximum(H[1:], C[:-1]) - np.minimum(L[1:], C[:-1])]
A = pd.Series(tr).rolling(14).mean().bfill().values
IMP, MAXR = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0, 0.5
def flag(b):           # flags on closed bars 0..b ; returns (dir, E index, level) or None
    best = None
    for d in (1, -1):
        w0 = max(0, b - 17)
        seg = H[w0:b+1] if d > 0 else -L[w0:b+1]
        e = w0 + int(np.argmax(seg)); k = b - e
        if not 3 <= k <= 15 or e < 6: continue
        if d > 0:
            imp = H[e] - L[e-5:e+1].min(); pb = H[e] - L[e+1:b+1].min()
        else:
            imp = H[e-5:e+1].max() - L[e]; pb = H[e+1:b+1].max() - L[e]
        if imp >= IMP * A[e] and 0 < pb < MAXR * imp and (best is None or imp > best[3]):
            best = (d, e, H[e] if d > 0 else L[e], imp)
    return best
end = m5.index + pd.Timedelta(minutes=5)
rows = []
for _, r in R.iterrows():
    b = int(end.searchsorted(r.t, side="right")) - 1          # last M5 bar closed by the entry candle
    f = flag(b); fp = flag(b - 1)
    brk = fp is not None and (C[b] > fp[2] if fp[0] > 0 else C[b] < fp[2])
    if f is not None: lab = "in flag WITH" if f[0] == r.side else "in flag AGAINST"
    elif brk: lab = "flag breakout WITH" if fp[0] == r.side else "flag breakout AGAINST"
    else: lab = "no flag"
    rows.append(lab)
R["flag"] = rows
R["oos"] = R.m.astype(int) >= 9
def tab(X):
    g = X.groupby("flag").agg(n=("r1","size"), win=("r1", lambda x: 100*(x>0).mean()), R=("r1","sum"), sp=("sp","sum"))
    g["R_sp"] = g.R - g.sp; g["share_n"] = 100*g.n/len(X)
    g["share_of_SL"] = 100*X[X.r1<0].groupby("flag").size()/ (X.r1<0).sum()
    return g.drop(columns="sp").round(1)
print("IMP", IMP, "signals", len(R)); print(tab(R))
print("\nJan-Aug"); print(tab(R[~R.oos])); print("\nSep-Nov"); print(tab(R[R.oos]))
m = R.groupby(["m","flag"]).r1.sum().unstack().round(0); print("\nR by month\n", m)
