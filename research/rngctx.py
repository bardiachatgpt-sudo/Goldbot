import sys, pickle
sys.path.insert(0, "/home/user/Goldbot")
exec(open("label_pics.py").read().split("def ranges")[0])
from bot.edge_alerts import live_range
d5 = df.resample("5min", label="left", closed="left").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
g = pickle.load(open("m1feat_all.pkl", "rb"))
part, nparts = int(sys.argv[1]), int(sys.argv[2])
g = g.iloc[part::nparts]; cache = {}; out = []
for T in g["T"]:
    n5 = d5.index.searchsorted(T - pd.Timedelta(minutes=4), "right")
    if n5 not in cache: cache[n5] = live_range(d5.iloc[max(0, n5 - 250):n5])
    r = cache[n5]; px = df.Close.at[T]
    out.append(dict(T=T, rng=r is not None, pos=(px - r["bot"]) / (r["top"] - r["bot"]) if r else np.nan,
                    hgt=(r["top"] - r["bot"]) if r else np.nan))
pickle.dump(pd.DataFrame(out), open(f"rngctx_{part}.pkl", "wb")); print("done", part, len(out))
