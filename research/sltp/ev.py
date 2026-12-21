import pandas as pd, numpy as np
F=pd.read_pickle("feat.pkl"); F=F[F.res.isin(["TP","SL"])].copy()
F["R"]=np.where(F.res=="TP",2.0,-1.0); F["Rs"]=F.R-F.sp/F.risk
F["mo"]=F.t.dt.month
pats={
"S1":(F.mins<=15)&(F.chg<0)&(F.m5ratio>=1.5),
"S2":(F.live>=2)&(F.sma_side<0),
"S3":(F.hh>=22)&(F.fvg>=0.5),
"T1":(F.hh>=18.5)&(F.hh<19.5)&(F.body_atr>=1.5),
"T2":(F.eff>=0.5)&(F.stop_atr>=3),
"T3":(F.hh>=18.5)&(F.hh<19.5)&(F.atr_ratio>=1.10),
}
def show(name,X):
    n=len(X); w=(X.res=="TP").mean()*100 if n else 0
    mp=(X.groupby("mo").R.sum()>0).sum()
    print(f"{name:28s} {n:6d} {w:5.1f}% R {X.R.sum():7.0f} afterSpr {X.Rs.sum():7.0f} avg {X.R.mean() if n else 0:+.2f} months+ {mp}/{X.mo.nunique()}")
for win,M in [("18-24 Tehran",(F.hh>=18)&(F.wd<5)),("all day",F.wd<5)]:
    print("==",win); B=F[M]; show("all",B)
    for k,m in pats.items(): show(k,B[m[M]]); 
    S=pats["S1"]|pats["S2"]|pats["S3"]; T=pats["T1"]|pats["T2"]|pats["T3"]
    show("any S",B[S[M]]); show("any T (no S)",B[(T&~S)[M]]); show("neither",B[(~S&~T)[M]]); show("all minus S",B[(~S)[M]])
