import sys, pickle
sys.path.insert(0, "/home/user/Goldbot")
exec(open("label_pics.py").read().split("def ranges")[0])
from bot.phases import classify
from bot.ranges import _atr
O, H, L, C = (df[k].values.astype(float) for k in ("Open","High","Low","Close")); A1 = _atr(H, L, C)
d5 = df.resample("5min", label="left", closed="left").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
# ---- hindsight M5 channel truth: classify each Tehran day (+6h before, +4h after)
truth_cache = {}
def truth(T):
    day = T.tz_convert("Asia/Tehran").normalize()
    if day not in truth_cache:
        seg = d5[(d5.index >= day - pd.Timedelta(hours=6)) & (d5.index < day + pd.Timedelta(hours=28))]
        truth_cache[day] = (seg.index, classify(seg))
    idx, k = truth_cache[day]; j = idx.searchsorted(T - pd.Timedelta(minutes=4), "right") - 1
    for z in k["C"]:
        if z["s"] <= j <= z["e"]: return z["side"]
    return 0
def m1(i):
    """features at closed M1 bar i (past only). fractal swings 2 bars each side over the last 180 bars."""
    a = A1[i]; f = {}
    hs, ls = [], []
    for j in range(i - 180, i - 1):
        if H[j] > H[j-1] and H[j] > H[j-2] and H[j] >= H[j+1] and H[j] >= H[j+2]: hs.append(j)
        if L[j] < L[j-1] and L[j] < L[j-2] and L[j] <= L[j+1] and L[j] <= L[j+2]: ls.append(j)
    # last break of structure: walk bars after each swing; most recent break wins
    last_bos, last_t = 0, -1
    for j in hs[-6:]:
        k = next((k for k in range(j + 3, i + 1) if C[k] > H[j]), None)
        if k is not None and k > last_t: last_bos, last_t = 1, k
    for j in ls[-6:]:
        k = next((k for k in range(j + 3, i + 1) if C[k] < L[j]), None)
        if k is not None and k > last_t: last_bos, last_t = -1, k
    f["bos"] = last_bos if i - last_t <= 30 else 0
    # HH/HL count (consecutive) up to 3 for each side
    def run(v, up):
        n = 0
        for x, y in zip(v[::-1][1:], v[::-1][:-1]):
            if (y > x) == up: n += 1
            else: break
        return n
    hv, lv = [H[j] for j in hs[-5:]], [L[j] for j in ls[-5:]]
    up = min(run(hv, True), run(lv, True)); dn = min(run(hv, False), run(lv, False))
    f["hhhl"] = min(up, 3) if up > dn else -min(dn, 3) if dn > up else 0
    # change of character: the last break is against the previous swing sequence
    f["choch"] = f["bos"] if f["bos"] and np.sign(f["hhhl"]) == -f["bos"] else 0
    # pullback depth: from last 60-bar extreme back toward the 60-bar opposite extreme
    hi, lo = H[i-59:i+1].max(), L[i-59:i+1].min(); rng = max(hi - lo, 1e-9)
    f["pos"] = (C[i] - lo) / rng                     # 0 bottom .. 1 top of the last hour
    up_leg = np.argmax(H[i-59:i+1]) > np.argmin(L[i-59:i+1])
    f["pb"] = (hi - C[i]) / rng if up_leg else (C[i] - lo) / rng   # how much of the last leg is given back
    f["leg"] = 1 if up_leg else -1
    b = C[i-19:i+1] - O[i-19:i+1]; f["bars"] = b.sum() / max(np.abs(b).sum(), 1e-9)   # -1..1
    return f
R = pickle.load(open("ctx_0301.pkl", "rb")); out = []
for r in R:
    T = r["t"]; i = df.index.get_loc(T)
    f = m1(i); f.update(T=T, side=r["side"], w=int(r["r"] > 0), r=r["r"], truth=truth(T)); out.append(f)
g = pd.DataFrame(out); pickle.dump(g, open("m1feat.pkl", "wb")); print(len(g), "done")
