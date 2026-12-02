"""ICT: liquidity sweep → MSS → FVG retrace entry. Gold M1, 11 months, past-only. Mirror for sells."""
import sys, pickle
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.gap import find_gap
from bot.config import session_of
import os
SYM = os.environ.get("SYM", "XAUUSD")
G = {"XAUUSD": "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz",
     "EURUSD": "/home/user/Goldbot/data/EURUSD_M1_202601010000_202611171258.csv.gz",
     "USDJPY": "/home/user/Goldbot/data/USDJPY_M1_202601020010_202606172241.csv.gz"}[SYM]
POINT = {"XAUUSD": .01, "EURUSD": .00001, "USDJPY": .001}[SYM]
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
TF = int(os.environ.get("TF", "1"))
if TF > 1:
    df = df.resample(f"{TF}min", label="left", closed="left").agg(
        {"OPEN": "first", "HIGH": "max", "LOW": "min", "CLOSE": "last", "SPREAD": "last"}).dropna()
O, H, L, C, SP = (df[k].values.astype(float) for k in ("OPEN", "HIGH", "LOW", "CLOSE", "SPREAD")); SP *= POINT
T = df.index; n = len(C); PP = POINT
SW = int(sys.argv[1]) if len(sys.argv) > 1 else 10          # «کف واضح»: کمترین کف در ±SW کندل
LH, BODY = "lh" in sys.argv, "body" in sys.argv
RECLAIM, MSS_WIN, FILL_WIN, LOOK, CAP = 3, 30, 30, (240 if TF == 1 else 96), 1440 // TF
sess = np.array([session_of(x) for x in T])
okses = np.array([("London" in s) or ("NY" in s) for s in sess])

ASIA = "asia" in sys.argv
_ny = T.tz_convert("America/New_York")
nyh = np.asarray(_ny.hour); nyd = np.asarray(_ny.normalize().tz_localize(None).values.astype("datetime64[D]"))
# روز معاملاتی = تاریخ نیویورک؛ رنج آسیا = ۱۹:۰۰ تا ۲۴:۰۰ نیویورکِ شب قبل
tday = np.where(nyh >= 19, nyd + np.timedelta64(1, "D"), nyd)
asia_bar = nyh >= 19

def run(side):
    """side=+1 خرید (شکار کف)، -1 فروش (شکار سقف)."""
    # به شکل قرینه: برای فروش قیمت‌ها را منفی کن
    if side > 0: o, h, l, c = O, H, L, C
    else: o, h, l, c = -O, -L, -H, -C
    out = []
    levels = []                 # (index, price) swing lows not yet swept
    highs = []                  # confirmed 2-bar fractal swing highs (index)
    big_highs = []              # significant swing highs (targets)
    st = None                   # active setup
    if ASIA:
        a_lo, a_hi = {}, {}
        for i in np.where(asia_bar)[0]:
            d = tday[i]
            if d not in a_lo or l[i] < l[a_lo[d]]: a_lo[d] = i
            if d not in a_hi or h[i] > h[a_hi[d]]: a_hi[d] = i
        swept_day = set()
    for i in range(30, n):
        # confirm swings (past only): bar j=i-SW is a significant low if min of [j-SW, j+SW]
        j = i - SW
        if j >= SW and l[j] == l[j - SW:i + 1].min(): levels.append((j, l[j]))
        if j >= SW and h[j] == h[j - SW:i + 1].max(): big_highs.append((j, h[j]))
        k = i - 2
        if h[k] > h[k - 1] and h[k] > h[k - 2] and h[k] >= h[k + 1] and h[k] >= h[k + 2]: highs.append(k)
        levels = [(a, p) for a, p in levels if i - a <= LOOK and l[a + 1:i].min(initial=np.inf) >= p] if levels else levels
        big_highs = [(a, p) for a, p in big_highs if i - a <= LOOK * 2 and h[a + 1:i + 1].max(initial=-np.inf) <= p]
        if ASIA:            # فقط کف آسیا، از ۰۰:۰۰ تا ۱۲:۰۰ نیویورک، یک بار در روز
            d = tday[i]
            levels = [(a_lo[d], l[a_lo[d]])] if (d in a_lo and 0 <= nyh[i] < 12 and d not in swept_day) else []
        if st is None:
            # sweep: this bar trades below a clear low and closes back above it (or within RECLAIM bars)
            swept = [(a, p) for a, p in levels if l[i] < p - PP + 1e-9 and a < i - 1]
            if swept:
                lvl = max(p for a, p in swept)
                st = dict(stage="reclaim", sweep_i=i, lvl=lvl, low=l[i], deadline=i + RECLAIM)
                if ASIA: st["asia_hi"] = h[a_hi[tday[i]]]; st["deadline"] = i + 30   # Judas: برگشت تا ۳۰ دقیقه
                levels = [(a, p) for a, p in levels if p < l[i]]
            else:
                continue
        if st["stage"] == "reclaim":
            st["low"] = min(st["low"], l[i])
            if c[i] > st["lvl"]:
                prior = [x for x in highs if x < st["sweep_i"]]
                if LH:      # inducement: آخرین قله‌ی اصلاحی = سقفی که از سقف قبلی‌اش پایین‌تر است
                    prior = [b for a, b in zip(prior[:-1], prior[1:]) if h[b] < h[a]]
                if not prior: st = None; continue
                st.update(stage="mss", ref=h[prior[-1]], deadline=i + MSS_WIN)
            elif i >= st["deadline"]: st = None
            continue
        if st["stage"] == "mss":
            if l[i] < st["low"]: st = None; continue
            body_ok = (not BODY) or (c[i] > o[i] and o[i] < st["ref"] and (c[i] - o[i]) >= .6 * (h[i] - l[i]))
            if c[i] > st["ref"] and body_ok:
                # FVG in the leg from the sweep to the MSS bar (latest one)
                gaps = []
                for g3 in range(st["sweep_i"] + 2, i + 1):
                    sd, zone = find_gap(o, h, l, c, g3)
                    if sd == 1: gaps.append((g3, zone))
                if not gaps: st = None; continue
                g3, (ztop, zbot) = gaps[-1]
                tg = [p for a, p in big_highs if p > c[i]]
                if ASIA and st["asia_hi"] > c[i]: tg = [st["asia_hi"]]
                st.update(stage="fill", mss_i=i, ztop=ztop, zmid=(ztop + zbot) / 2, deadline=i + FILL_WIN,
                          sl=st["low"] - PP, liq=min(tg) if tg else None)
            elif i >= st["deadline"]: st = None
            continue
        if st["stage"] == "fill":
            if i == st["mss_i"]: continue
            kq = i - 2              # inducement: کف کوچک (فرکتال ۲ کندلی) بعد از شکست ساختار، بالای FVG
            if kq > st["mss_i"] and l[kq] < l[kq - 1] and l[kq] < l[kq - 2] and l[kq] <= l[kq + 1] and \
                    l[kq] <= l[kq + 2] and l[kq] > st["ztop"]:
                st["idm"] = True
            for name, ent in (("edge", st["ztop"]), ("mid", st["zmid"])):
                if st.get("done_" + name) or l[i] > ent: continue
                st["done_" + name] = True
                if not okses[i]: continue
                risk = ent - st["sl"]
                leg_hi = h[st["sweep_i"]:i + 1].max(); pd_pos = (ent - st["low"]) / max(leg_hi - st["low"], 1e-9)
                if risk <= 0: continue
                res = {}
                for tname, tp in (("2R", ent + 2 * risk), ("1R", ent + risk), ("liq", st["liq"])):
                    if tp is None or tp <= ent: res[tname] = None; continue
                    r = None
                    if l[i] <= st["sl"]: r = -1.0
                    else:
                        for kk in range(i + 1, min(i + CAP, n)):
                            if l[kk] <= st["sl"]: r = -1.0; break
                            if h[kk] >= tp: r = (tp - ent) / risk; break
                        if r is None:
                            kk = min(i + CAP, n) - 1; r = (c[kk] - ent) / risk
                    res[tname] = r
                out.append(dict(T=T[i], side=side, entry=name, idm=bool(st.get("idm")), pd=pd_pos, risk=risk, cost=SP[i] / risk, sess=sess[i], **res))
            if (st.get("done_edge") and st.get("done_mid")) or l[i] < st["sl"] or i >= st["deadline"] or \
                    (st["liq"] is not None and h[i] >= st["liq"]):
                st = None
    return out

rows = run(1) + run(-1)
g = pd.DataFrame(rows); pickle.dump(g, open(f"ict_{SYM}{'' if TF == 1 else f'_M{TF}'}_{SW}{'_idm' if 'idm' in sys.argv else ''}{'_lh' if LH else ''}{'_body' if BODY else ''}{'_asia' if ASIA else ''}.pkl", "wb"))
g["mo"] = g["T"].dt.month
print(f"{SYM} M{TF} SW={SW} LH={LH} BODY={BODY}: setups filled", len(g), "| median stop", round(g.risk.median(), 5), "median spread/stop", round(g.cost.median(), 3))
for ent in ("edge", "mid"):
    for tg in ("1R", "2R", "liq"):
        s = g[(g.entry == ent) & g[tg].notna()]
        r = s[tg].astype(float); ra = r - s.cost
        mon = [r[s.mo == m].sum() for m in range(1, 12)]
        print(f"entry {ent:4} target {tg:3}: n={len(s):5} win {100*(r>0).mean():4.1f}% R {r.sum():+7.1f} avg {r.mean():+.3f} | after spread {ra.sum():+7.1f} | months+ {sum(x>0 for x in mon)}/11 | " +
              " ".join(f"{x:+.0f}" for x in mon))
