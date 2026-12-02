"""ادامه‌ی روند: ساختار تایم بالا (HH+HL، سوئینگ تأییدشده) + FVG هم‌جهت در تایم پایین، ورود برگشتی، استاپ زیر HL،
هدف = بالاترین سقف از HL تا الان (BSL). فقط گذشته. طلا. استفاده: python trendfvg.py <HTF min> <LTF min> [k]"""
import sys, pickle
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.gap import find_gap
from bot.config import session_of
HTF, LTF = int(sys.argv[1]), int(sys.argv[2]); K = int(sys.argv[3]) if len(sys.argv) > 3 else 2
FIRST = "first" in sys.argv
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
PP, WAIT = .01, {1: 60, 5: 24}[LTF]          # FVG تا ۶۰ دقیقه / ۲ ساعت منتظر برگشت
agg = {"o": "first", "h": "max", "l": "min", "c": "last", "sp": "last"}

def run(side):
    m1 = pd.DataFrame({"o": df.OPEN * side, "c": df.CLOSE * side, "sp": df.SPREAD * .01,
                       "h": (df.HIGH if side > 0 else df.LOW) * side, "l": (df.LOW if side > 0 else df.HIGH) * side}, index=df.index)
    lt = m1 if LTF == 1 else m1.resample(f"{LTF}min", label="left", closed="left").agg(agg).dropna()
    ht = m1.resample(f"{HTF}min", label="left", closed="left").agg(agg).dropna()
    hh, hl_, hc = ht.h.values, ht.l.values, ht.c.values; nh = len(ht)
    # وضع ساختار پس از بسته شدن هر کندل تایم بالا m (سوئینگ j با K کندل هر طرف، تأیید در j+K)
    up = np.zeros(nh, bool); HLp = np.full(nh, np.nan); HLt = np.empty(nh, dtype="datetime64[ns]")
    SH, SL = [], []
    for m in range(nh):
        j = m - K
        if j >= K:
            if hh[j] > hh[j - K:j].max() and hh[j] >= hh[j + 1:m + 1].max(): SH.append((j, hh[j]))
            if hl_[j] < hl_[j - K:j].min() and hl_[j] <= hl_[j + 1:m + 1].min(): SL.append((j, hl_[j]))
        if len(SH) >= 2 and len(SL) >= 2 and SH[-1][1] > SH[-2][1] and SL[-1][1] > SL[-2][1] and hc[m] > SL[-1][1]:
            up[m] = True; HLp[m] = SL[-1][1]; HLt[m] = ht.index[SL[-1][0]].to_datetime64()
    hclose = (ht.index + pd.Timedelta(minutes=HTF)).values
    lo, lh, ll, lc = lt.o.values, lt.h.values, lt.l.values, lt.c.values
    lclose = (lt.index + pd.Timedelta(minutes=LTF)).values
    mi = np.searchsorted(hclose, lclose, "right") - 1          # آخرین کندل تایم بالای بسته‌شده
    # بالاترین سقف از HL تا الان (روی M1) برای هدف
    m1h = m1.h.values; m1t = m1.index.values; cm = None
    pend, out, n = [], [], len(lt)
    used = set()
    for i in range(3, n):
        m = mi[i]
        if m < 0: continue
        # پر شدن FVG‌های منتظر
        keep = []
        for p in pend:
            if ll[i] < p["hl"] or i > p["dead"] or not up[m]: continue
            done = False
            for name, ent in (("edge", p["top"]), ("mid", p["mid"])):
                if p.get("f_" + name) or ll[i] > ent: continue
                p["f_" + name] = True
                e = min(ent, lo[i]); sl = p["hl"] - PP; risk = e - sl
                if risk <= 0: continue
                a = np.searchsorted(m1t, p["hlt"]); b = np.searchsorted(m1t, lt.index.values[i])
                liq = m1h[a:b].max() if b > a else np.nan
                res = {}
                for tn, tp in (("1R", e + risk), ("2R", e + 2 * risk), ("liq", liq if liq > e else None)):
                    if tp is None or not np.isfinite(tp): res[tn] = None; continue
                    if ll[i] <= sl: res[tn] = -1.0; continue
                    r = None
                    for kk in range(i + 1, min(i + 1 + 3 * 1440 // LTF, n)):
                        if ll[kk] <= sl: r = -1.0; break
                        if lh[kk] >= tp: r = (tp - e) / risk; break
                    if r is None: r = (lc[min(i + 3 * 1440 // LTF, n - 1)] - e) / risk
                    res[tn] = r
                out.append(dict(T=lt.index[i], side=side, entry=name, risk=risk, cost=lt.sp.values[i] / risk,
                                rr_liq=(liq - e) / risk if np.isfinite(liq) else np.nan, sess=session_of(lt.index[i]), **res))
            if not (p.get("f_edge") and p.get("f_mid")): keep.append(p)
        pend = keep
        # FVG تازه‌ی هم‌جهت، بالای HL، وقتی ساختار تایم بالا صعودی است
        if up[m]:
            sd, zone = find_gap(lo, lh, ll, lc, i)
            if sd == 1 and zone[1] > HLp[m] and lt.index.values[i - 2] > HLt[m] and not (FIRST and HLt[m] in used):
                used.add(HLt[m])
                pend.append(dict(top=zone[0], mid=(zone[0] + zone[1]) / 2, hl=HLp[m], hlt=HLt[m], dead=i + WAIT))
    return out

g = pd.DataFrame(run(1) + run(-1)); pickle.dump(g, open(f"trend_{HTF}_{LTF}_{K}{'_first' if FIRST else ''}.pkl", "wb"))
g["mo"] = g["T"].dt.month; days = g["T"].dt.tz_convert("Asia/Tehran").dt.date.nunique()
tradedays = pd.bdate_range("2026-01-02", "2026-11-17").size
print(f"HTF M{HTF} / LTF M{LTF} K={K} first={FIRST}: fills {len(g)}, median stop ${g.risk.median():.2f}")
for ses_name, sk in (("all hours", g.sess == g.sess), ("no Off", g.sess != "Off")):
    for ent in ("edge", "mid"):
        for tg in ("1R", "2R", "liq"):
            s = g[sk & (g.entry == ent) & g[tg].notna()]; r = s[tg].astype(float); ra = r - s.cost
            mon = [ra[s.mo == mm].sum() for mm in range(1, 12)]
            print(f"{ses_name:9} {ent:4} {tg:3}: n={len(s):5} ({len(s)/tradedays:.1f}/day) win {100*(r>0).mean():4.1f}% R {r.sum():+7.1f} after spread {ra.sum():+7.1f} avg {ra.mean():+.3f} months+ {sum(x>0 for x in mon)}/11")
