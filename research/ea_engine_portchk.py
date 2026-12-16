import sys, numpy as np, pandas as pd
exec(open("replay2.py").read().split("day = sys.argv[1]")[0])
sys.path.insert(0,"/home/user/Goldbot")
from bot.engine import engine_state
def mq(h,l,c,mx,mn,hasP,pMax,pMin):
    n=len(c)
    if n<30: return -99
    S=[1]
    Hs=lambda i:h[i] if S[0]>0 else -l[i]
    Ls=lambda i:l[i] if S[0]>0 else -h[i]
    Cs=lambda i:c[i] if S[0]>0 else -c[i]
    CF=lambda i:mx[i] if S[0]>0 else -mn[i]
    def amax(a,b):
        k=a
        for x in range(a+1,b+1):
            if Hs(x)>Hs(k): k=x
        return k
    s=0
    for x in range(1,20):
        if l[x]<l[s]: s=x
    mode="trend"; A=-1; ic=-1; lastsw=-1; b=s
    for x in range(s+1,21):
        if h[x]>h[b]: b=x
    i=s+1
    while i<n:
        if Cs(i)<Ls(s):
            ns=amax(s,i); S[0]=-S[0]; s=ns; mode="trend"; A=-1; lastsw=-1; b=amax(s,i); i+=1; continue
        j=i-1
        swLo= j>0 and Ls(j)<Ls(j-1) and Ls(j)<Ls(i)
        if mode=="trend":
            if A>=0 and Cs(i)<Ls(A): mode="wait"; ic=i; i+=1; continue
            if swLo and j>s: lastsw=j
        else:
            if i==ic+1 and CF(i)>Hs(A):
                A=ic
                for x in range(ic+1,i+1):
                    if Ls(x)<Ls(A): A=x
                mode="trend"; i+=1; continue
            ns=b; S[0]=-S[0]; s=ns; mode="trend"; b=amax(s,i); A=-1; lastsw=-1
            for k in range(s+1,i):
                if Ls(k)<Ls(k-1) and Ls(k)<Ls(k+1):
                    if k<b: A=k
                    lastsw=k
            i+=1; continue
        if Hs(i)>Hs(b):
            b=i
            if mode=="trend" and lastsw>=0 and (A<0 or lastsw>A): A=lastsw
        i+=1
    if mode=="wait" and ic==n-1 and hasP:
        pc=pMax if S[0]>0 else -pMin
        if pc>Hs(A): mode="trend"
    return S[0] if mode=="trend" else 0
A_=df[(df.index>="2026-10-01")&(df.index<"2026-10-29")]
m5=A_.resample("5min").agg({"High":"max","Low":"min","Close":"last"}).dropna()
g=A_.Close.groupby(A_.index.floor("5min"))
mx=g.max().reindex(m5.index).values; mn=g.min().reindex(m5.index).values
rng=np.random.default_rng(1); bad=0; N=400
for e in rng.integers(1000,len(m5),N):
    w=slice(e-1000,e); h,l,c=(m5[k].values[w] for k in ("High","Low","Close"))
    x,y=mx[w],mn[w]
    pm,pn=float(rng.normal(c[-1],3)),float(rng.normal(c[-1],3)); pM,pN=max(pm,pn),min(pm,pn)
    st=engine_state(h,l,c,x,y,(pM,pN)); a=st["bias"]
    xx=np.where(np.isnan(x),c,x); yy=np.where(np.isnan(y),c,y)
    bb=mq(h,l,c,xx,yy,True,pM,pN)
    bad+= a!=bb
print("mismatch",bad,"of",N)
