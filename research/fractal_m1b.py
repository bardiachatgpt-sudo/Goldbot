exec(open("fractal_m1.py").read().split("rows = []")[0])
def recent(k, side, N):
    j = k - 2; arr = flo if side < 0 else fhi
    while j > k - 400 and not arr[j]: j -= 1
    if not arr[j]: return None
    lvl = L[j] if side < 0 else H[j]
    for q in range(j + 2, k):
        if (L[q] < lvl if side < 0 else H[q] > lvl): return (k - q) <= N
    return False
rows=[]
for s in sigs:
    k = T.searchsorted(s["t"]); r1, risk = outcome(s,1); r2,_ = outcome(s,2)
    rows.append(dict(m=s["t"].strftime("%m"), r1=r1, r2=r2, risk=risk, f5=recent(k,s["side"],5), f15=recent(k,s["side"],15)))
R = pd.DataFrame(rows).dropna(subset=["r1","r2"]); R["sp"]=0.3/R.risk
exec(open("fractal_m1.py").read().split("def rep")[1].join(["def rep",""]).split('rep("all"')[0]) if False else None
def rep(name,d):
    mo=d.groupby("m").r2.sum()
    print(f"{name:30s} n={len(d):6d} win1R {100*(d.r1>0).mean():5.1f}% 1R {d.r1.sum():6.0f} 2R {d.r2.sum():6.0f} spread {-d.sp.sum():6.0f} 2R months+ {(mo>0).sum()}/11")
for c in ("f5","f15"):
    rep(f"taken in last {c[1:]} M1 bars", R[R[c]==True]); rep(f"  rest", R[R[c]!=True])
