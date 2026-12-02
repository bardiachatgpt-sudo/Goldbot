import time, pickle
from classify import *
import inspect
from bot import gap
src = inspect.getsource(gap.trades)
old = "                sl = _r(h[i1] + pp if s < 0 else l[i1] - pp)"
src = src.replace(old, "                sl = SL_FN(o, h, l, c, i, i1, s, entry, pp)")
ns = dict(vars(gap)); exec(src, ns); trades_mod = ns["trades"]
def swing(o, h, l, c, i, i1, s, entry, pp):
    for k in range(i - 2, 0, -1):
        if s > 0 and l[k] < l[k - 1] and l[k] < l[k + 1]:
            v = gap._r(l[k] - pp)
            if v < entry: return v
        if s < 0 and h[k] > h[k - 1] and h[k] > h[k + 1]:
            v = gap._r(h[k] + pp)
            if v > entry: return v
    return entry
ns["SL_FN"] = swing
END = pd.Timestamp(sys.argv[1] if len(sys.argv) > 1 else "2026-03-01", tz="UTC")
d1 = df[df.index < END]
o, h, l, c = (d1[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
ts = [x for x in trades_mod(o, h, l, c, sym="XAUUSD", max_leg=0) if x.get("exit_i") is not None]
d5 = d1.resample("5min", label="left", closed="left").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
cache = {}; rows = []; t0 = time.time()
for x in ts:
    i3 = x["gap"][0] + 2; T = d1.index[i3]; sd = x["side"]
    n5 = d5.index.searchsorted(T - pd.Timedelta(minutes=4), "right")
    if n5 < 250: continue
    if n5 not in cache:
        seg = d5.iloc[n5 - 250:n5]; cache[n5] = (classify(seg), seg.Close.values.astype(float))
    k, c5 = cache[n5]; n = 250; px = c[i3]
    lab = "no clear M5 structure"
    R = [r for r in k["R"]]; live = [r for r in R if r["e"] >= n - 2]
    if live:
        r = live[-1]; p = (px - r["bot"]) / max(r["top"] - r["bot"], 1e-9)
        if (sd < 0 and p >= .67) or (sd > 0 and p <= .33): lab = "M5 range: gap at the edge, toward the middle"
        elif (sd > 0 and p >= .67) or (sd < 0 and p <= .33): lab = "M5 range: gap at the edge, toward outside"
        else: lab = "M5 range: gap in the middle"
    else:
        brk = [r for r in R if n - 8 <= r["e"] < n - 2]
        S = [z for z in k["S"] if z["e"] >= n - 3]
        C = [z for z in k["C"] if z["e"] >= n - 6]
        if brk and (px > brk[-1]["top"] or px < brk[-1]["bot"]):
            up = px > brk[-1]["top"]; lab = "M5 range just broken: gap " + ("WITH" if (sd > 0) == up else "AGAINST") + " the breakout"
        elif S:
            lab = "right after an M5 spike: gap " + ("WITH" if S[-1]["side"] == sd else "AGAINST") + " it"
        elif C:
            lab = "M5 channel: gap " + ("WITH" if C[-1]["side"] == sd else "AGAINST") + " it"
    rows.append(dict(t=T, side=sd, lab=lab, r=x["r"], risk=abs(x["sl"] - x["entry"])))
pickle.dump(rows, open(f"ctx_{END:%m%d}.pkl", "wb"))
print(len(ts), "trades,", len(rows), "with context,", f"{time.time()-t0:.0f}s")
R_ = pd.DataFrame(rows)
g = R_.groupby("lab").agg(n=("r", "size"), win=("r", lambda v: 100 * (v > 0).mean()), R=("r", "sum"))
print(g.sort_values("R").round(1).to_string()); print("ALL", len(R_), f"{100*(R_.r>0).mean():.1f}%", f"{R_.r.sum():+.1f}R")
for m, gg in R_.groupby(R_.t.dt.month):
    print("month", m, gg.groupby("lab").r.agg(["size", "sum"]).round(1).to_dict("index"))
