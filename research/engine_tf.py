import sys, pickle
exec(open("replay2.py").read().split("day = sys.argv[1]")[0])
import bot.bias_alerts as ba
htf, ltf, month = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
m0 = pd.Timestamp(month, tz="UTC"); m1_ = m0 + pd.offsets.MonthBegin(1)
A = df[(df.index >= m0 - pd.Timedelta(days=20)) & (df.index < m1_ + pd.Timedelta(days=3))]
agg = {"Open":"first","High":"max","Low":"min","Close":"last"}
HT = A.resample(f"{htf}min").agg(agg).dropna()
TR = A.resample(f"{ltf}min").agg(agg).dropna() if ltf > 1 else A
TR = TR[TR.index >= m0 - pd.Timedelta(days=1)]
w = ba.BiasGapWatch("XAUUSD", htf=htf, ltf=ltf); w.m1 = A
o,h,l,c = (TR[k].values.astype(float) for k in ("Open","High","Low","Close")); t = TR.index
H1, L1, T1 = A.High.values, A.Low.values, A.index
out = []
for i in range(3, len(TR)):
    if t[i] >= m1_: break
    g = w.step(TR,o,h,l,c,t,i,HT,live=False)
    if not g or t[i] < m0: continue
    j0 = T1.searchsorted(t[i] + pd.Timedelta(minutes=ltf)); res = {}
    for rr in (1.0, 1.5, 2.0):
        tp = ba.with_rr(g, rr)["tp"]; s = g["side"]; r = "open"
        for j in range(j0, min(j0 + 5000, len(A))):
            if (L1[j] <= g["sl"] if s>0 else H1[j] >= g["sl"]): r="SL"; break
            if (H1[j] >= tp if s>0 else L1[j] <= tp): r="TP"; break
        res[rr] = r
    out.append((t[i], g["session"], abs(g["entry"]-g["sl"]), res))
pickle.dump(out, open(f"tf_{htf}_{ltf}_{month}.pkl","wb")); print(month, len(out), flush=True)
