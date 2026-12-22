import sys, pandas as pd, numpy as np
rr=float(sys.argv[2]); F=pd.read_pickle(sys.argv[1]); F=F[F.res.isin(["TP","SL"])].copy()
th=F.t+pd.Timedelta(hours=3,minutes=30); h=th.dt.hour
F=F[(h>=18)&(h<20)&(th.dt.dayofweek<5)].copy()
F["R"]=np.where(F.res=="TP",rr,-1.0); F["Rs"]=F.R-F.sp/F.risk
F["m"]=(F.t+pd.Timedelta(hours=3,minutes=30)).dt.strftime("%Y-%m")
g=F.groupby("m").agg(n=("R","size"),tp=("res",lambda s:(s=="TP").sum()),R=("R","sum"),Rs=("Rs","sum"))
g["win"]=(g.tp/g.n*100).round(0); g["cum"]=g.Rs.cumsum()
print(g.round(0).to_string()); print("total",len(F),round((F.res=="TP").mean()*100,1),round(F.R.sum()),round(F.Rs.sum()))
