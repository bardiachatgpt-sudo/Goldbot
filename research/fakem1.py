import pickle, glob, sys, numpy as np, pandas as pd
exec(open("replay2.py").read().split("day = sys.argv[1]")[0])
sys.path.insert(0, "/home/user/Goldbot")
from bot.engine import engine_state
H, L, C, T = df.High.values, df.Low.values, df.Close.values, df.index
sigs = []
for f in sorted(glob.glob("sigw_5_1_2026-*.pkl")): sigs += pickle.load(open(f,"rb"))
sigs = [s for s in sigs if s["session"] != "Off"]
def m1side(tt):                       # engine on the last 1000 M1 candles closed by tt
    k = T.searchsorted(tt)            # bars < k are closed by tt (bar time + 1 min <= tt)
    a = max(0, k - 1000)
    st = engine_state(H[a:k], L[a:k], C[a:k])
    return st["bias"] if st else None
def outcome(s, rr):
    side, e, sl = s["side"], s["entry"], s["sl"]; risk = abs(e - sl); tp = e + side*rr*risk
    j = T.searchsorted(s["t"]) + 1
    for k in range(j, min(j + 5000, len(T))):
        if (L[k] <= sl if side > 0 else H[k] >= sl): return -1, risk
        if (H[k] >= tp if side > 0 else L[k] <= tp): return rr, risk
    return None, risk
rows = []
for s in sigs:
    fake = s["why"].startswith("fake breakout")
    ok = None
    if fake:
        a = m1side(s["t3"] + pd.Timedelta(minutes=1)); b = m1side(s["t"])
        ok = (a == s["side"]) and (b == s["side"])
    r1, risk = outcome(s, 1); r2, _ = outcome(s, 2)
    rows.append(dict(m=s["t"].strftime("%m"), why=s["why"], fake=fake, ok=ok, r1=r1, r2=r2, risk=risk))
R = pd.DataFrame(rows).dropna(subset=["r1","r2"]); R["sp"] = 0.3/R.risk
def rep(name, d):
    print(f"{name:40s} n={len(d):5d} win1R {100*(d.r1>0).mean():5.1f}%  1R {d.r1.sum():6.0f}  2R {d.r2.sum():6.0f}  spread {-d.sp.sum():5.0f}  "
          + " ".join(f"{m}:{d[d.m==m].r1.sum():+.0f}/{d[d.m==m].r2.sum():+.0f}" for m in sorted(d.m.unique())))
rep("all signals", R)
rep("not after a fake (unchanged)", R[~R.fake])
rep("after an M5 fake: ALL", R[R.fake])
rep("after an M5 fake: M1 agrees -> KEPT", R[R.fake & (R.ok == True)])
rep("after an M5 fake: M1 not yet -> DROPPED", R[R.fake & (R.ok == False)])
rep("EA v1.50 (unchanged + kept)", R[~R.fake | (R.ok == True)])
print(R.why.value_counts())
R.to_pickle("fakem1_rows.pkl")
