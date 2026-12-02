import sys, time, pickle, os
sys.path.insert(0, "/home/user/Goldbot")
exec(open("label_pics.py").read().split("def ranges")[0])
import inspect
from bot import gap
from bot.phases import classify
from bot.edge_alerts import EdgeWatch
from bot.config import session_of
src = inspect.getsource(gap.trades)
src = src.replace("                sl = _r(h[i1] + pp if s < 0 else l[i1] - pp)", "                sl = SL_FN(o, h, l, c, i, i1, s, entry, pp)")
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
TZ = "Asia/Tehran"
D0 = pd.Timestamp(sys.argv[1], tz=TZ); D1 = D0 + pd.Timedelta(days=1)
OUT = f"day_{D0:%m%d}"; os.makedirs(OUT, exist_ok=True)
sub = df[(df.index >= D0 - pd.Timedelta(days=3)) & (df.index < D1 + pd.Timedelta(hours=6))]
o, h, l, c = (sub[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
ts = [x for x in trades_mod(o, h, l, c, sym="XAUUSD", max_leg=0)]
d5 = sub.resample("5min", label="left", closed="left").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
# ---- hindsight M5: whole period incl. the future
H5 = d5[d5.index >= D0 - pd.Timedelta(hours=16)]; kH = classify(H5)
def phase_at(k, idx, T):
    j = idx.searchsorted(T - pd.Timedelta(minutes=4), "right") - 1     # M5 bar containing T
    best = None
    for kind in ("S", "R", "C"):
        for z in k[kind]:
            if z["s"] <= j <= z["e"]:
                best = (kind, z)
    return j, best
def name(kind, z, px=None):
    if kind is None: return "nothing clear"
    if kind == "R":
        p = "" if px is None else f", {'top' if (px - z['bot']) / (z['top'] - z['bot']) >= .67 else 'bottom' if (px - z['bot']) / (z['top'] - z['bot']) <= .33 else 'middle'}"
        return f"RANGE {z['bot']:.1f}-{z['top']:.1f}{p}"
    if kind == "C": return "CHANNEL " + ("UP" if z["side"] > 0 else "DOWN")
    return "SPIKE " + ("UP" if z["side"] > 0 else "DOWN")
def live_view(T, px):
    n5 = d5.index.searchsorted(T - pd.Timedelta(minutes=4), "right"); seg = d5.iloc[max(0, n5 - 250):n5]; k = classify(seg); n = len(seg)
    R = [r for r in k["R"] if r["e"] >= n - 5]; S = [z for z in k["S"] if z["e"] >= n - 3]; C = [z for z in k["C"] if z["e"] >= n - 6]
    if R: return name("R", R[-1], px)
    if S: return name("S", S[-1])
    if C: return name("C", C[-1])
    return "nothing clear"
def after(T, mins=30):
    w = sub[(sub.index > T) & (sub.index <= T + pd.Timedelta(minutes=mins))]; p0 = sub.Close[sub.index <= T].iloc[-1]
    return w.High.max() - p0, p0 - w.Low.min(), w.Close.iloc[-1] - p0
rows = []
for x in ts:
    i3 = x["gap"][0] + 2; T = sub.index[i3]
    if not (D0 <= T < D1) or session_of(T) == "Off": continue
    px = c[i3]; j, ph = phase_at(kH, H5.index, T)
    up, dn, net = after(T)
    # نشانه‌های لحظه (فقط گذشته): اسپایک ۱ دقیقه در ۱۰ کندل اخیر، و روند زود = رگرسیون ۳۰ کلوز اخیر
    from bot.phases import spikes as _sp
    from bot.ranges import _atr as _a
    w = sub.iloc[max(0, i3 - 119):i3 + 1]; wo, wh, wl, wc = (w[k].values.astype(float) for k in ("Open","High","Low","Close"))
    sp = [z for z in _sp(wo, wh, wl, wc) if z["e"] >= len(wc) - 10]
    spk = "none" if not sp else ("with" if sp[-1]["side"] == x["side"] else "against")
    y = wc[-30:]; xx = np.arange(30); bb, aa = np.polyfit(xx, y, 1); ff = aa + bb * xx
    r2 = 1 - ((y - ff) ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-9); at = _a(wh, wl, wc)[-1]
    early = "none" if not (r2 >= .6 and abs(bb) * 29 >= 3 * at) else ("with" if np.sign(bb) == x["side"] else "against")
    rows.append(dict(spk=spk, early=early, r=x.get("r", 0), kind="gap", T=T, side=x["side"], res=("WIN" if x.get("r", 0) > 0 else "LOSS") if x.get("exit_i") is not None else "open",
                     entry=x["entry"], sl=x["sl"], live=live_view(T, px), hind=name(*(ph or (None, None)), px), up=up, dn=dn, net=net))
# ---- edge alerts (live replay)
ew = EdgeWatch()
if os.environ.get('NOEDGE'): sub_e = []

for i in ([] if os.environ.get('NOEDGE') else np.where((sub.index >= D0 - pd.Timedelta(minutes=30)) & (sub.index < D1))[0]):
    win = sub.iloc[max(0, i - 299):i + 2]
    for ev in ew.poll(win, lambda: d5[d5.index < win.index[-1]]):
        if ev["t"] < D0: continue
        j, ph = phase_at(kH, H5.index, ev["t"]); up, dn, net = after(ev["t"])
        rows.append(dict(spk="", early="", r=0, kind="edge", T=ev["t"], side=ev["side"], res="", entry=None, sl=None,
                         live=f"RANGE {ev['bot']:.1f}-{ev['top']:.1f}, {'top' if ev['side'] > 0 else 'bottom'} (visit {ev['visit']})",
                         hind=name(*(ph or (None, None)), ev["price"]), up=up, dn=dn, net=net))
rows.sort(key=lambda r: r["T"])
for k, r in enumerate(rows): r["num"] = k + 1
pickle.dump(dict(rows=rows, kH=kH, H5=H5), open(f"{OUT}/rows.pkl", "wb"))
for r in rows:
    print(f"#{r['num']:>2} {r['T'].tz_convert(TZ):%H:%M} {r['kind']:4} {'BUY ' if r['side']>0 else 'SELL'} {r['res']:4} | live: {r['live']:32} | hindsight: {r['hind']:32} | 30m: +{r['up']:.1f} / -{r['dn']:.1f} net {r['net']:+.1f}")
