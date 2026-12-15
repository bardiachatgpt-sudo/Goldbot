import pickle, glob, numpy as np, pandas as pd
exec(open("replay2.py").read().split("day = sys.argv[1]")[0])
H, L, T = df.High.values, df.Low.values, df.index
sigs = []
for f in sorted(glob.glob("sig_5_1_2026-*.pkl")): sigs += pickle.load(open(f,"rb"))
print("signals", len(sigs))
SPREAD = 0.3
def run(s, f, win, tpmode):
    side, e, sl = s["side"], s["entry"], s["sl"]; risk = abs(e - sl)
    tp0 = e + side*risk
    lim = e - side*f*risk
    j = T.searchsorted(s["t"] + pd.Timedelta(minutes=1)); end = min(j + 5000, len(T))
    fill = None
    if f == 0: fill = j - 1
    else:
        for k in range(j, min(j + win, end)):
            hi, lo = H[k], L[k]
            if side > 0:
                if lo <= lim: fill = k; break
                if hi >= tp0: return ("miss", 0, risk)
            else:
                if hi >= lim: fill = k; break
                if lo <= tp0: return ("miss", 0, risk)
        if fill is None: return ("nofill", 0, risk)
    r2 = abs(lim - sl) if f else risk
    tp = tp0 if tpmode == "same" else lim + side*r2
    rew = abs(tp - lim) / r2
    for k in range(fill + (1 if f == 0 else 0), end):
        hi, lo = H[k], L[k]
        if (lo <= sl if side > 0 else hi >= sl): return ("SL", -1 - SPREAD/r2, r2)
        if k == fill: continue          # fill bar: only SL counts
        if (hi >= tp if side > 0 else lo <= tp): return ("TP", rew - SPREAD/r2, r2)
    return ("open", 0, r2)
rows = []
for f in (0, 0.1, 0.2, 0.3, 0.5):
    for win in ((1,) if f == 0 else (5, 15, 60, 5000)):
        for tpm in (("same",) if f == 0 else ("same", "one")):
            res = [run(s, f, win, tpm) for s in sigs]
            k = [r[0] for r in res]; R = np.array([r[1] for r in res])
            tr = [r for r in res if r[0] in ("TP","SL")]
            Rg = sum((abs(r[1]) if r[0]=="SL" else r[1]) * 0 for r in tr)
            nt = len(tr); w = sum(r[0]=="TP" for r in tr)
            # R before spread
            Rb = sum((1+f)/(1-f) if (r[0]=="TP" and tpm=="same" and f) else (1 if r[0]=="TP" else -1) for r in tr)
            rows.append((f, win, tpm, nt, round(100*w/max(nt,1),1), round(Rb,0), round(R.sum(),0), k.count("miss"), k.count("nofill")))
            print(rows[-1], flush=True)
pickle.dump(rows, open("better_rows.pkl","wb"))
