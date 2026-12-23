import sys, pandas as pd, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
m1=pd.read_pickle("m1.pkl"); ev=pd.read_pickle("ev.pkl")
a,z=[pd.Timestamp(x,tz="Asia/Tehran") for x in sys.argv[1:3]]
d=m1[(m1.index>=a)&(m1.index<=z)]; o,h,l,c=(d[k].values for k in ("Open","High","Low","Close")); T=d.index
fig,ax=plt.subplots(figsize=(13,6.5),dpi=110); fig.patch.set_facecolor("#E8F2FD"); ax.set_facecolor("#E8F2FD")
for x in range(len(d)):
    ax.plot([x,x],[l[x],h[x]],color="black",lw=.6)
    ax.add_patch(plt.Rectangle((x-.35,min(o[x],c[x])),.7,max(abs(c[x]-o[x]),.01),fc="white" if c[x]>=o[x] else "black",ec="black",lw=.5))
import re
n_lab=[0]
col={"SELL":"#DC2626","BUY":"#16A34A","WAIT":"#7C3AED"}
for q,(t,st,why,lv) in enumerate(ev):
    if not (a<=t<=z): continue
    nx=min(len(d)-1, T.searchsorted(ev[q+1][0])-1) if q+1<len(ev) else len(d)-1
    x=T.searchsorted(t)-1
    ax.axvline(x,color=col[st],ls=":",lw=1.2)
    y=ax.get_ylim()[1] if False else h.max()
    txt={"WAIT":"WAIT\n(M5 broke the swing)","BUY":"BUY\n(M1 closed above the top)","SELL":"SELL"}[st]
    if st=="SELL" and "channel" in why: txt="SELL\n(M1 channel broken)"
    if st=="SELL" and "M5" in why: txt="SELL\n(M5 new low)"
    if st=="SELL" and "top" in why: txt="SELL\n(M1 closed below the bottom)"
    if st=="BUY" and "top" not in why: txt="BUY"
    n_lab[0]+=1; yy=h.max()+.5+(3 if n_lab[0]%2==0 else 0)
    ax.text(x,yy,txt,color=col[st],fontsize=9,ha="center",va="bottom",fontweight="bold")
    if st=="WAIT":
        lv5=float(re.findall(r"\(([0-9.]+)\)",why)[0]); ax.plot([0,x],[lv5,lv5],color="#7C3AED",ls="--",lw=1.2)
        ax.text(1,lv5,f"M5 last swing before the lowest low {lv5:.2f}",color="#7C3AED",va="bottom",fontsize=9)
    if st=="WAIT": ax.plot([x,nx],[lv,lv],color="black",lw=1.4); ax.text(nx,lv,f" top {lv:.2f}",va="bottom",fontsize=9)
ax.set_ylim(l.min()-2,h.max()+9)
tk=list(range(0,len(d),15)); ax.set_xticks(tk); ax.set_xticklabels([f"{T[x]:%H:%M}" for x in tk],fontsize=8); ax.grid(alpha=.2)
ax.set_title(f"GOLD M1 · {a:%a %d %b} (Tehran) · your rules"); fig.tight_layout(); fig.savefig(sys.argv[3])
