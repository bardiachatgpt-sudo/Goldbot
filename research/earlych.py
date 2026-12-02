import sys, glob, pickle
sys.path.insert(0, "/home/user/Goldbot")
exec(open("label_pics.py").read().split("def ranges")[0])
from bot.phases import classify, spikes
from bot.ranges import _atr
d5 = df.resample("5min", label="left", closed="left").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
O5, H5, L5, C5 = (d5[k].values.astype(float) for k in ("Open","High","Low","Close")); A5 = _atr(H5, L5, C5)
def swings(n):
    """M5 fractal swings (2 bars each side) confirmed by bar n-1 (past only)."""
    hs, ls = [], []
    for j in range(max(2, n - 60), n - 2):
        if H5[j] > H5[j-1] and H5[j] > H5[j-2] and H5[j] >= H5[j+1] and H5[j] >= H5[j+2]: hs.append(H5[j])
        if L5[j] < L5[j-1] and L5[j] < L5[j-2] and L5[j] <= L5[j+1] and L5[j] <= L5[j+2]: ls.append(L5[j])
    return hs, ls
def feats(T, px):
    n = d5.index.searchsorted(T - pd.Timedelta(minutes=4), "right")      # closed M5 bars
    a = A5[n - 1]; f = {}
    hs, ls = swings(n)
    f["hhhl"] = 1 if len(hs) >= 2 and len(ls) >= 2 and hs[-1] > hs[-2] and ls[-1] > ls[-2] else -1 if len(hs) >= 2 and len(ls) >= 2 and hs[-1] < hs[-2] and ls[-1] < ls[-2] else 0
    y = C5[n - 12:n]; x = np.arange(12); b, c0 = np.polyfit(x, y, 1); ff = c0 + b * x
    r2 = 1 - ((y - ff) ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-9)
    f["reg"] = int(np.sign(b)) if r2 >= .7 and abs(b) * 11 >= 2 * a else 0
    seg = d5.iloc[max(0, n - 250):n]; k = classify(seg); m = len(seg)
    br = [r for r in k["R"] if m - 12 <= r["e"] < m - 1]
    f["brk"] = 1 if br and px > br[-1]["top"] else -1 if br and px < br[-1]["bot"] else 0
    sp = [z for z in k["S"] if z["e"] >= m - 6]
    f["spk"] = sp[-1]["side"] if sp and (px - (sp[-1]["lo"] + sp[-1]["hi"]) / 2) * sp[-1]["side"] > 0 else 0
    f["score"] = f["hhhl"] + f["reg"] + f["brk"] + f["spk"]
    return f
rows = []
for fn in sorted(glob.glob("day_*/rows.pkl")):
    for r in pickle.load(open(fn, "rb"))["rows"]:
        if r["kind"] != "gap" or r["res"] not in ("WIN", "LOSS"): continue
        T = r["T"]; px = df.Close[df.index <= T].iloc[-1]
        f = feats(T, px); f.update(day=fn[4:8], side=r["side"], w=int(r["res"] == "WIN"), r=r["r"], hind=r["hind"]); rows.append(f)
g = pd.DataFrame(rows)
g["truth"] = [ (1 if "UP" in h else -1) if "CHANNEL" in h else 0 for h in g.hind]
pickle.dump(g, open("earlych.pkl", "wb"))
for c in ("hhhl", "reg", "brk", "spk", "score"):
    g["rel"] = np.sign(g[c]) * g.side
    print(c, "| vs hindsight channel:", pd.crosstab(np.sign(g[c]), g.truth).to_dict(),
          "| gaps WITH:", (g.rel > 0).sum(), f"{100*g.w[g.rel>0].mean():.0f}%", g.r[g.rel>0].sum(),
          "| AGAINST:", (g.rel < 0).sum(), f"{100*g.w[g.rel<0].mean():.0f}%", g.r[g.rel<0].sum())
for th in (1, 2, 3):
    rel = np.where(g.score >= th, 1, np.where(g.score <= -th, -1, 0)) * g.side
    print("score>=", th, "WITH", (rel > 0).sum(), f"{100*g.w[rel>0].mean():.0f}%", g.r[rel>0].sum(), "AGAINST", (rel < 0).sum(), f"{100*g.w[rel<0].mean():.0f}%", g.r[rel<0].sum())
