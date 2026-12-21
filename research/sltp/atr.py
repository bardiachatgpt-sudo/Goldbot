import numpy as np, pandas as pd
exec(open("exp.py").read().split("def show")[0])  # F with st, m5 arrays
d1 = pd.read_csv("/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz", sep="\t")
H1,L1,C1 = df.h.values, df.l.values, df.c.values
pc=np.r_[C1[0],C1[:-1]]; TR=np.maximum(H1-L1,np.maximum(abs(H1-pc),abs(L1-pc)))
w=pd.Series(TR).ewm(alpha=1/14,adjust=False).mean().values
i=df.index.get_indexer(F.t)-1
F["wr"]=w[i]/w[i-15]
F["c_atr"]=F.wr<0.9
F["c_st"]=F.st=="with"
F["c_brk"]=np.where(F.side==1, C[J]>H[J-1], C[J]<L[J-1])
F["c_stop"]=F.stop_atr>=3
F["n"]=F[["c_atr","c_st","c_brk","c_stop"]].sum(axis=1)
def onepos(X):
    keep=[]; busy={}
    for k,r in X.sort_values("t").iterrows():
        if r.t>=busy.get(0,r.t- pd.Timedelta(1)): keep.append(k); busy[0]=r["at"]
    return X.loc[keep]
def show(n,X):
    mp=(X.groupby('mo').R.sum()>0).sum()
    print(f"{n:30s} {len(X):6d} {(X.res=='TP').mean()*100:5.1f}% R {X.R.sum():6.0f} after spread {X.Rs.sum():6.0f} months+ {mp}/11")
B=F[(F.hh>=18)&(F.hh<20)&(F.wd<5)]
show("18-20 all",B); show("18-20 one position",onepos(B))
show("ATR drop >10%",B[B.c_atr]); show("ATR drop, one position",onepos(B[B.c_atr]))
show("M5 structure with",B[B.c_st]); show("M5 break+close with",B[B.c_brk]); show("stop >= 3 ATR",B[B.c_stop])
show(">=3 of 4",B[B.n>=3]); show("all 4",B[B.n==4]); show(">=3 of 4, one position",onepos(B[B.n>=3]))
