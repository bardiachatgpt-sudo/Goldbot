import sys, pickle
exec(open("choch_oos.py").read().split("out = []")[0])        # df, O/H/L/C, ns trades (swing SL), session_of, m1()
from bot.phases import classify
d5 = df.resample("5min", label="left", closed="left").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
part, nparts = int(sys.argv[1]), int(sys.argv[2])
BUF = .10            # استاپ: ۱۰٪ ارتفاع رنج / پهنای کانال بیرون از لبه
def sim(ei, e, sl, tp, side, N=720):
    if side > 0 and not (sl < e < tp): return None
    if side < 0 and not (tp < e < sl): return None
    risk = abs(e - sl)
    for k in range(ei, min(ei + N, len(C))):
        if (L[k] <= sl) if side > 0 else (H[k] >= sl): return -1.0
        if k > ei and ((H[k] >= tp) if side > 0 else (L[k] <= tp)): return abs(tp - e) / risk
    k = min(ei + N, len(C)) - 1
    return (C[k] - e) * side / risk
ts = [x for x in ts if x["gap"][0] + 2 >= 300 and session_of(df.index[x["gap"][0] + 2]) != "Off"][part::nparts]
cache, out = {}, []
for x in ts:
    i3 = x["gap"][0] + 2; T = df.index[i3]; sd = x["side"]; ei, e = x["entry_i"], x["entry"]
    n5 = d5.index.searchsorted(T - pd.Timedelta(minutes=4), "right")
    if n5 not in cache: cache[n5] = classify(d5.iloc[max(0, n5 - 250):n5])
    k = cache[n5]; m = min(n5, 250); px = C[i3]
    row = dict(T=T, side=sd, r=x["r"], w=int(x["r"] > 0), choch=m1(i3)["choch"], hhhl=m1(i3)["hhhl"], kind="none")
    R = [r for r in k["R"] if r["e"] >= m - 5]
    Cc = [z for z in k["C"] if z["e"] >= m - 6]
    if R:
        r = R[-1]; hgt = r["top"] - r["bot"]; p = (px - r["bot"]) / hgt
        if (sd > 0 and p <= .33) or (sd < 0 and p >= .67):
            edge = r["bot"] - BUF * hgt if sd > 0 else r["top"] + BUF * hgt
            mid = (r["top"] + r["bot"]) / 2; far = r["top"] if sd > 0 else r["bot"]
            row.update(kind="range edge", rmid=sim(ei, e, edge, mid, sd), rfar=sim(ei, e, edge, far, sd))
        else:
            row.update(kind="range other")
    elif Cc:
        z = Cc[-1]; j = m - 1 + (1 if True else 0)
        line = z["a"] + z["b"] * (j - z["s"]); top, bot = line + z["up"], line + z["dn"]; wdt = top - bot
        p = (px - bot) / wdt
        if sd == z["side"] and ((sd > 0 and p <= .4) or (sd < 0 and p >= .6)):
            edge = bot - BUF * wdt if sd > 0 else top + BUF * wdt
            mid = (top + bot) / 2; far = top if sd > 0 else bot
            row.update(kind="channel pullback WITH", rmid=sim(ei, e, edge, mid, sd), rfar=sim(ei, e, edge, far, sd))
        else:
            row.update(kind="channel WITH other" if sd == z["side"] else "channel AGAINST")
    out.append(row)
pickle.dump(pd.DataFrame(out), open(f"m5trade_{part}.pkl", "wb")); print("done", part, len(out))
