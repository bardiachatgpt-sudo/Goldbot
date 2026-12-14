import sys; sys.path.insert(0, "/home/user/Goldbot")
import pandas as pd, numpy as np
exec(open("replay2.py").read().split("day = sys.argv[1]")[0])
import bot.bias_alerts as ba
from bot.bias import bias_state
class Old(ba.BiasGapWatch):
    def state_at(self, m5, t):
        w = m5[m5.index + pd.Timedelta(minutes=5) <= t].tail(1000)
        if len(w) < 50: return None
        return bias_state(w["High"].values, w["Low"].values, w["Close"].values)
def run(cls, trig, M5, use_m1):
    w = cls("XAUUSD"); w.m1 = trig if use_m1 else None
    o,h,l,c = (trig[k].values.astype(float) for k in ("Open","High","Low","Close")); t = trig.index
    out = []
    for i in range(3, len(trig)):
        g = w.step(trig,o,h,l,c,t,i,M5,live=False)
        if not g or g["session"] == "Off": continue
        res = {}
        for rr in (1.0, 1.5, 2.0):
            tp = ba.with_rr(g, rr)["tp"]; s = g["side"]; r = "open"
            for j in range(i+1, min(i+1500, len(trig))):
                if (l[j] <= g["sl"] if s>0 else h[j] >= g["sl"]): r="SL"; break
                if (h[j] >= tp if s>0 else l[j] <= tp): r="TP"; break
            res[rr] = r
        out.append((t[i], res))
    return out
month = sys.argv[1]
m0 = pd.Timestamp(month, tz="UTC"); m1_ = m0 + pd.offsets.MonthBegin(1)
A = df[(df.index >= m0 - pd.Timedelta(days=5)) & (df.index < m1_)]
M5 = A.resample("5min", label="left", closed="left").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
trig = A[A.index >= m0 - pd.Timedelta(hours=6)]
for name, cls, um in (("old", Old, False), ("new", ba.BiasGapWatch, True)):
    tr = [x for x in run(cls, trig, M5, um) if x[0] >= m0]
    line = [name, month, len(tr)]
    for rr in (1.0, 1.5, 2.0):
        tp = sum(x[1][rr]=="TP" for x in tr); sl = sum(x[1][rr]=="SL" for x in tr)
        line += [rr, tp, sl, round(tp*rr - sl, 1)]
    print(*line, flush=True)
