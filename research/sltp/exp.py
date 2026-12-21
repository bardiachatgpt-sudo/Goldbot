import numpy as np, pandas as pd
d = pd.read_csv("/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz", sep="\t")
t = pd.to_datetime(d["<DATE>"] + " " + d["<TIME>"])
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df = pd.DataFrame({"h": d["<HIGH>"].values, "l": d["<LOW>"].values, "c": d["<CLOSE>"].values}, index=pd.DatetimeIndex(ny).tz_convert("UTC"))
df = df[~df.index.isna()]; df = df[~df.index.duplicated()]
m5 = df.resample("5min").agg({"h":"max","l":"min","c":"last"}).dropna()
H,L,C = m5.h.values, m5.l.values, m5.c.values
F=pd.read_pickle("feat.pkl"); F=F[F.res.isin(["TP","SL"])].copy().reset_index(drop=True)
F["R"]=np.where(F.res=="TP",2.0,-1.0); F["Rs"]=F.R-F.sp/F.risk; F["mo"]=F.t.dt.month
J = m5.index.searchsorted(pd.DatetimeIndex(F.t.dt.floor("5min"))) - 1   # last closed M5
st=[]; pos=[]
for k,j in enumerate(J):
    a=j-14
    hs=[q for q in range(a+1,j) if H[q]>H[q-1] and H[q]>H[q+1]]
    ls=[q for q in range(a+1,j) if L[q]<L[q-1] and L[q]<L[q+1]]
    s=F.side[k]
    if len(hs)<2 or len(ls)<2: st.append("na")
    else:
        hh=H[hs[-1]]>H[hs[-2]]; hl=L[ls[-1]]>L[ls[-2]]
        if hh and hl: x="up"
        elif not hh and not hl: x="down"
        elif hh and not hl: x="expanding"
        else: x="contracting"
        if x=="up": x="with" if s==1 else "against"
        elif x=="down": x="with" if s==-1 else "against"
        st.append(x)
    mid=(H[j-4:j+1].max()+L[j-4:j+1].min())/2
    pos.append((C[j]-mid)*s<0)  # buy below mid / sell above mid
F["st"]=st; F["bad"]=pos
def show(n,X): print(f"{n:34s} {len(X):6d} {(X.res=='TP').mean()*100:5.1f}% R {X.R.sum():6.0f} afterSpr {X.Rs.sum():6.0f} months+ {(X.groupby('mo').R.sum()>0).sum()}/11")
for win,M in [("18-24 Tehran",(F.hh>=18)&(F.wd<5)),("20-24",(F.hh>=20)&(F.wd<5)),("all day",F.wd<5)]:
    B=F[M]; print("==",win); show("all",B)
    for x in ["with","against","contracting","expanding","na"]: show(x,B[B.st==x])
    show("expanding + buy<mid / sell>mid",B[(B.st=="expanding")&B.bad])
    show("expanding, other side of mid",B[(B.st=="expanding")&~B.bad])
