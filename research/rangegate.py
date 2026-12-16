import pickle, glob, numpy as np, pandas as pd
exec(open("replay2.py").read().split("day = sys.argv[1]")[0])
NB, MAXER, WATR, BATR, BCL, RET = 12, 0.30, 4.0, 0.15, 2, 3
A = df[(df.index >= pd.Timestamp("2026-08-20", tz="UTC")) & (df.index < pd.Timestamp("2026-11-03", tz="UTC"))]
M5 = A.resample("5min").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
H, L, C, T5 = M5.High.values, M5.Low.values, M5.Close.values, M5.index
def measure(end):
    st = end - NB + 1
    hi, lo = H[st:end+1].max(), L[st:end+1].min()
    tr = sum(max(H[j], C[j-1]) - min(L[j], C[j-1]) for j in range(st, end+1))
    path = np.abs(np.diff(C[st:end+1])).sum()
    atr = tr / NB
    er = abs(C[end]-C[st]) / path if path > 0 else 0
    return dict(lo=lo, hi=hi, pad=BATR*atr), (er <= MAXER and hi - lo <= WATR*atr)
def beyond(b, p): return 1 if p > b["hi"]+b["pad"] else (-1 if p < b["lo"]-b["pad"] else 0)
def rejected(b, i):
    return (H[i] > b["hi"]+b["pad"] and C[i] < b["hi"]-b["pad"] and C[i] >= b["lo"]) or \
           (L[i] < b["lo"]-b["pad"] and C[i] > b["lo"]+b["pad"] and C[i] <= b["hi"])
s = dict(box=None, locked=False, failed=False, streak=0, ws=0, wl=0, rel=T5[0])
state = []      # state AFTER bar i closed: (locked, released)
def lock(b, failed): s.update(box=b, locked=True, failed=failed, streak=0, wl=0, ws=0)
for i in range(len(T5)):
    if i >= NB + 1:
        p = C[i]; nxt = T5[i] + pd.Timedelta(minutes=5)
        if s["locked"]:
            b = s["box"]; side = beyond(b, p)
            if rejected(b, i) or (s["streak"] > 0 and p <= b["hi"]) or (s["streak"] < 0 and p >= b["lo"]): s["failed"] = True
            s["streak"] = 0 if side == 0 else (s["streak"] + side if side * s["streak"] > 0 else side)
            if abs(s["streak"]) >= BCL:
                s.update(locked=False, failed=False, streak=0, ws=side, wl=RET, rel=nxt)
        else:
            done = False
            if s["wl"] > 0:
                ret = p <= s["box"]["hi"] if s["ws"] > 0 else p >= s["box"]["lo"]
                if ret: lock(s["box"], True); done = True
                else: s["wl"] -= 1
            if not done:
                prev, _ = measure(i-1)
                if rejected(prev, i): lock(prev, True)
                else:
                    cur, ok = measure(i)
                    if ok: lock(cur, False)
                    elif s["wl"] <= 0:
                        bo = beyond(prev, p)
                        if bo: s.update(box=prev, ws=bo, wl=RET)
    state.append((s["locked"], s["rel"]))
st = pd.DataFrame(state, index=T5 + pd.Timedelta(minutes=5), columns=["locked","rel"])   # known at close time
print("share of M5 bars locked:", round(st.locked.mean()*100,1), "%")
HH, LL, TT = df.High.values, df.Low.values, df.index
def outcome(sg, rr):
    side, e, sl = sg["side"], sg["entry"], sg["sl"]; risk = abs(e-sl); tp = e + side*rr*risk
    j = TT.searchsorted(sg["t"]) + 1
    for k in range(j, min(j+5000, len(TT))):
        if (LL[k] <= sl if side > 0 else HH[k] >= sl): return -1, risk
        if (HH[k] >= tp if side > 0 else LL[k] <= tp): return rr, risk
    return None, risk
def gate_at(t):
    k = st.index.searchsorted(t, side="right") - 1
    return st.iloc[k]
sigs = []
for f in sorted(glob.glob("sigw_5_1_2026-*.pkl")): sigs += pickle.load(open(f,"rb"))
sigs = [x for x in sigs if x["session"] != "Off"]
rows = []
for sg in sigs:
    g3 = gate_at(sg["t3"] + pd.Timedelta(minutes=1)); ge = gate_at(sg["t"])
    t1 = sg["t3"] - pd.Timedelta(minutes=2)
    blocked = g3.locked or ge.locked or t1 < g3.rel
    r1, risk = outcome(sg, 1); r2, _ = outcome(sg, 2)
    rows.append(dict(m=sg["t"].strftime("%m"), blocked=blocked, r1=r1, r2=r2, risk=risk))
R = pd.DataFrame(rows).dropna(subset=["r1","r2"]); R["sp"] = 0.3/R.risk
def rep(n, d): print(f"{n:22s} n={len(d):5d} win1R {100*(d.r1>0).mean():5.1f}% 1R {d.r1.sum():6.0f} 2R {d.r2.sum():6.0f} spread {-d.sp.sum():5.0f} " +
                     " ".join(f"{m}:{d[d.m==m].r1.sum():+.0f}/{d[d.m==m].r2.sum():+.0f}" for m in sorted(d.m.unique())))
rep("all", R); rep("KEPT by the filter", R[~R.blocked]); rep("BLOCKED", R[R.blocked])
