exec(open("m1feat.py").read().split("R = pickle.load")[0])
import inspect
from bot import gap
src = inspect.getsource(gap.trades).replace("                sl = _r(h[i1] + pp if s < 0 else l[i1] - pp)", "                sl = SL_FN(o, h, l, c, i, i1, s, entry, pp)")
ns = dict(vars(gap)); exec(src, ns)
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
from bot.config import session_of
ts = [x for x in ns["trades"](O, H, L, C, sym="XAUUSD", max_leg=0) if x.get("exit_i") is not None]
out = []
for x in ts:
    i = x["gap"][0] + 2
    if i < 300 or session_of(df.index[i]) == "Off": continue
    f = m1(i); f.update(T=df.index[i], side=x["side"], w=int(x["r"] > 0), r=x["r"]); out.append(f)
g = pd.DataFrame(out); pickle.dump(g, open("m1feat_all.pkl", "wb"))
g["mo"] = g["T"].dt.month
print("ALL", len(g), f"{100*g.w.mean():.1f}%", g.r.sum())
for name, rel in (("choch WITH", np.sign(g.choch) * g.side > 0), ("hhhl AGAINST", np.sign(g.hhhl) * g.side < 0),
                  ("hhhl>=2 AGAINST", np.where(g.hhhl >= 2, 1, np.where(g.hhhl <= -2, -1, 0)) * g.side < 0),
                  ("bos WITH", np.sign(g.bos) * g.side > 0), ("bos AGAINST", np.sign(g.bos) * g.side < 0)):
    print(name, "  ".join(f"{m}:{int(rel[g.mo==m].sum())}/{100*g.w[rel & (g.mo==m)].mean():.0f}%/{g.r[rel & (g.mo==m)].sum():+.0f}" for m in range(1, 12)),
          "| total", int(rel.sum()), f"{100*g.w[rel].mean():.1f}%", g.r[rel].sum())
