import sys, re, pandas as pd, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
pre, sym = sys.argv[4], sys.argv[5]
m1=pd.read_pickle(pre+"m1.pkl"); ev=pd.read_pickle(pre+"ev2.pkl")
a,z=[pd.Timestamp(x,tz="Asia/Tehran") for x in sys.argv[1:3]]
d=m1[(m1.index>=a)&(m1.index<=z)]; o,h,l,c=(d[k].values for k in ("Open","High","Low","Close")); T=d.index
fig,ax=plt.subplots(figsize=(13,6.5),dpi=110); fig.patch.set_facecolor("#E8F2FD"); ax.set_facecolor("#E8F2FD")
for x in range(len(d)):
    ax.plot([x,x],[l[x],h[x]],color="black",lw=.6)
    ax.add_patch(plt.Rectangle((x-.35,min(o[x],c[x])),.7,max(abs(c[x]-o[x]),1e-3),fc="white" if c[x]>=o[x] else "black",ec="black",lw=.5))
col={"SELL":"#DC2626","BUY":"#16A34A","WAIT":"#7C3AED"}
lab={"M1 closed beyond the top":"M1 closed beyond the top","M1 closed beyond the middle low":"M1 took the M5 middle low",
     "M1 broke the channel":"M1 channel broken","M1 closed beyond the lowest low":"M1 closed beyond the extreme"}
rng=h.max()-l.min(); n=0
for q,(t,st,why,lv,sw) in enumerate(ev):
    if not (a<=t<=z): continue
    x=T.searchsorted(t)-1
    nx=min(len(d)-1, T.searchsorted(ev[q+1][0])-1) if q+1<len(ev) else len(d)-1
    ax.axvline(x,color=col[st],ls=":",lw=1.2); n+=1
    txt="WAIT\n(M5 broke the last swing)" if st=="WAIT" else f"{st}\n({lab.get(why,why)})"
    ax.text(x,h.max()+rng*(.03 if n%2 else .12),txt,color=col[st],fontsize=9,ha="center",va="bottom",fontweight="bold")
    if st=="WAIT":
        ax.plot([max(0,x-40),x],[sw,sw],color="#7C3AED",ls="--",lw=1.2)
        ax.text(max(0,x-40),sw,f"M5 last swing {sw:.2f}",color="#7C3AED",va="bottom",fontsize=9)
    elif q>0 and ev[q-1][1]=="WAIT":
        xw=T.searchsorted(ev[q-1][0])-1; tp=ev[q-1][3]
    if st!="WAIT" and why!="M1 closed beyond the top":
        ax.plot([x-6,x+2],[lv,lv],color=col[st],lw=1.6); ax.text(x+2,lv,f" {lv:.2f}",color=col[st],va="center",fontsize=9)
ax.set_ylim(l.min()-rng*.05,h.max()+rng*.25)
tk=list(range(0,len(d),15)); ax.set_xticks(tk); ax.set_xticklabels([f"{T[x]:%H:%M}" for x in tk],fontsize=8); ax.grid(alpha=.2)
ax.set_title(f"{sym} M1 · {a:%a %d %b} (Tehran) · your rules"); fig.tight_layout(); fig.savefig(sys.argv[3])
