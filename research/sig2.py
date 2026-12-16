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
out = []
for i in range(3, len(TR)):
    if t[i] >= m1_: break
    g = w.step(TR,o,h,l,c,t,i,HT,live=False)
    if not g or t[i] < m0: continue
    out.append(dict(t=t[i], t3=g["t3"], side=g["side"], entry=g["entry"], sl=g["sl"], session=g["session"], why=g["st"]["why"]))
pickle.dump(out, open(f"sigw_{htf}_{ltf}_{month}.pkl","wb")); print(month, len(out), flush=True)
