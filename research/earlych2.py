exec(open("earlych.py").read().split("rows = []")[0])
R = pickle.load(open("ctx_0301.pkl", "rb")); out = []; cache = {}
for r in R:
    T = r["t"]; px = df.Close[df.index <= T].iloc[-1]
    f = feats(T, px); f.update(T=T, side=r["side"], w=int(r["r"] > 0), r=r["r"]); out.append(f)
g = pd.DataFrame(out); pickle.dump(g, open("earlych2.pkl", "wb"))
for mo, gg in [("Jan", g[g["T"].dt.month == 1]), ("Feb", g[g["T"].dt.month == 2]), ("both", g)]:
    print("==", mo, len(gg), f"{100*gg.w.mean():.1f}%", gg.r.sum())
    for c in ("hhhl", "reg", "brk", "spk", "score"):
        rel = np.sign(gg[c]) * gg.side
        print(f"  {c:5} WITH {int((rel>0).sum()):4} {100*gg.w[rel>0].mean():4.0f}% {gg.r[rel>0].sum():+5.0f} | AGAINST {int((rel<0).sum()):4} {100*gg.w[rel<0].mean():4.0f}% {gg.r[rel<0].sum():+5.0f} | none {int((rel==0).sum())} {gg.r[rel==0].sum():+.0f}")
