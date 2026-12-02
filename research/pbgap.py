"""پایان پولبک ۱۵ دقیقه (ساختار کندل‌به‌کندل کاربر) → اولین گپ ۱ دقیقه هم‌جهت → معامله با قانون گپ ربات
(ورود ۱ پیپت پشت کندل قبلی، استاپ سوئینگ، ۱:۱ / ۲:۱). فقط گذشته. طلا ۱۱ ماه."""
import sys, pickle
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.gap import find_gap
from bot.config import session_of
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
O, H, L, C, SP = (df[k].values.astype(float) for k in ("OPEN", "HIGH", "LOW", "CLOSE", "SPREAD")); SP *= .01
T = df.index; n = len(C); PP = .01
TF = int(sys.argv[1]) if len(sys.argv) > 1 else 15
HH = "hh" in sys.argv
d = df.resample(f"{TF}min", label="left", closed="left").agg({"HIGH": "max", "LOW": "min"}).dropna()
dh, dl = d.HIGH.values, d.LOW.values; dclose = d.index + pd.Timedelta(minutes=TF)

def pb_ends(h, l):
    """زمان تأیید هر پایان پولبک در روند صعودی فرضی (کف بالاتر بعد از نقض کف)."""
    out, cmp_i, phase, ext_i = [], 0, "main", None
    for i in range(1, len(h)):
        c = cmp_i
        if h[i] <= h[c] and l[i] >= l[c]: continue
        if phase == "main":
            if l[i] < l[c]: phase, ext_i = "pb", i
        else:
            if l[i] < l[ext_i]: ext_i = i
            elif l[i] > l[c] and (not HH or h[i] > h[c]): out.append((i, ext_i)); phase = "main"   # کف بالاتر (+ سقف بالاتر)
        cmp_i = i
    return out

def trend_series(tf, K=2):
    b = df.resample(f"{tf}min", label="left", closed="left").agg({"HIGH": "max", "LOW": "min"}).dropna()
    h, l = b.HIGH.values, b.LOW.values; st = np.zeros(len(b), int); SH, SL = [], []
    for m in range(len(b)):
        j = m - K
        if j >= K:
            if h[j] > h[j-K:j].max() and h[j] >= h[j+1:m+1].max(): SH.append(h[j])
            if l[j] < l[j-K:j].min() and l[j] <= l[j+1:m+1].min(): SL.append(l[j])
        if len(SH) >= 2 and len(SL) >= 2:
            st[m] = 1 if (SH[-1] > SH[-2] and SL[-1] > SL[-2]) else -1 if (SH[-1] < SH[-2] and SL[-1] < SL[-2]) else 0
    return (b.index + pd.Timedelta(minutes=tf)).values, st
TRD = {tf: trend_series(tf) for tf in (15, 60)}
def trend_at(tf, t):
    cl, st = TRD[tf]; k = np.searchsorted(cl, np.datetime64(t.tz_convert("UTC").tz_localize(None)), "right") - 1
    return st[k] if k >= 0 else 0

def swing_sl(i, side, entry):
    for k in range(i - 2, max(i - 1000, 1), -1):
        if side > 0 and L[k] < L[k-1] and L[k] < L[k+1] and L[k] - PP < entry: return L[k] - PP
        if side < 0 and H[k] > H[k-1] and H[k] > H[k+1] and H[k] + PP > entry: return H[k] + PP
    return None

def trade(i3, side):
    """قانون ربات: بعد از کندل ۳، ورود وقتی کف (خرید) کندلی ۱ پیپت زیر کف کندل قبلی برود؛ تا ۳۰ کندل."""
    for k in range(i3 + 1, min(i3 + 31, n)):
        lvl = L[k-1] - PP if side > 0 else H[k-1] + PP
        hit = L[k] <= lvl if side > 0 else H[k] >= lvl
        if not hit: continue
        e = lvl; sl = swing_sl(k, side, e)
        if sl is None or (e - sl) * side <= 0: return None
        risk = abs(e - sl); res = {}
        for name, R in (("1R", 1), ("2R", 2)):
            tp = e + side * R * risk; r = None
            for j in range(k, min(k + 1440, n)):
                if (L[j] <= sl) if side > 0 else (H[j] >= sl): r = -1.0; break
                if j > k and ((H[j] >= tp) if side > 0 else (L[j] <= tp)): r = float(R); break
            res[name] = r if r is not None else (C[min(k + 1439, n - 1)] - e) * side / risk
        return dict(entry_t=T[k], risk=risk, cost=SP[k] / risk, sess=session_of(T[k]), **res)
    return None

def flip_machine(h, l):
    """یک روند در هر لحظه: صعودی تا وقتی کف آخرین نقطه‌ی قرمز شکسته شود (نزولی آینه). خروجی (i, side)."""
    out, cmp_i, phase, ext_i, trend = [], 0, "main", None, 1
    red = l[0]; top = h[0]
    for i in range(1, len(h)):
        c = cmp_i
        if h[i] <= h[c] and l[i] >= l[c]: continue
        if trend > 0:
            top = max(top, h[i])
            if l[i] < red:                              # کف آخرین نقطه‌ی قرمز شکست → روند نزولی
                trend, phase, red = -1, "main", top; top = l[i]; cmp_i = i; continue
            if phase == "main":
                if l[i] < l[c]: phase, ext_i = "pb", i
            else:
                if l[i] < l[ext_i]: ext_i = i
                elif l[i] > l[c]: out.append((i, 1)); phase = "main"; red = l[ext_i]
        else:
            top = min(top, l[i])
            if h[i] > red:
                trend, phase, red = 1, "main", top; top = h[i]; cmp_i = i; continue
            if phase == "main":
                if h[i] > h[c]: phase, ext_i = "pb", i
            else:
                if h[i] > h[ext_i]: ext_i = i
                elif h[i] < h[c]: out.append((i, -1)); phase = "main"; red = h[ext_i]
        cmp_i = i
    return out

FLIP = "flip" in sys.argv
rows = []
for side in (1, -1):
    hh, ll = (dh, dl) if side > 0 else (-dl, -dh)
    evs = [(i, None) for i, s_ in flip_machine(dh, dl) if s_ == side] if FLIP else pb_ends(hh, ll)
    for i, ext in evs:
        t0 = dclose[i]                                  # پایان پولبک وقتی کندل کف بالاتر بسته شد معلوم است
        a = T.searchsorted(t0)
        for i3 in range(a + 2, min(a + 60, n)):         # اولین گپ هم‌جهت ظرف ۶۰ دقیقه
            if T[i3 - 2] < t0: continue
            sd, z = find_gap(O, H, L, C, i3)
            if sd == side:
                tr = trade(i3, side)
                if tr: rows.append(dict(T=T[i3], side=side, t15=trend_at(15, T[i3]) * side, t60=trend_at(60, T[i3]) * side, **tr))
                break
g = pd.DataFrame(rows); pickle.dump(g, open(f"pbgap_{TF}{'_hh' if HH else ''}{'_flip' if FLIP else ''}.pkl", "wb")); g = g[g.sess != "Off"]; g["mo"] = g["T"].dt.month
days = 228
for lab, k in (("no trend filter", g.side == g.side), ("M15 trend WITH", g.t15 > 0), ("M15 trend AGAINST", g.t15 < 0),
               ("H1 trend WITH", g.t60 > 0), ("H1 trend AGAINST", g.t60 < 0), ("M15 & H1 WITH", (g.t15 > 0) & (g.t60 > 0))):
    s = g[k]
    for tg in ("1R", "2R"):
        r = s[tg]; ra = r - s.cost; mon = [ra[s.mo == m].sum() for m in range(1, 12)]
        print(f"M{TF}{' FLIP' if FLIP else ''} {lab:18} {tg}: n={len(s):5} ({len(s)/days:.1f}/day) win {100*(r>0).mean():4.1f}% R {r.sum():+7.1f} after spread {ra.sum():+7.1f} avg {ra.mean():+.3f} months+ {sum(x>0 for x in mon)}/11")
