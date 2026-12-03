"""معامله در جهت کارکشن (کاربر ۳ دسامبر): ساختار کاربر روی طلا M15 (بدون کندل مادر)، past-only.
روند صعودی: آخرین نارنجی گرفته شد (شدو بس است) → کارکشن، سقف معتبر = بالاترین سقف فاز اصلی. داخل کارکشن ساختار نزولی کوچک:
اولین «سقف پایین‌تر» (پایان پولبکِ روی سقف‌ها، تأیید با سقف پایین‌تر بعدی) بعد از تشخیص کارکشن → فروش در بسته شدن همان کندل.
استاپ A = بالای همان سقف پایین‌تر، B = بالای سقف معتبر. تارگت 1R / 2R / کف مارکت استراکچر. یکی برای هر کارکشن.
کارکشن با BOS (بدنه بالای سقف معتبر؛ شدو سطح را جابه‌جا می‌کند) تمام می‌شود؛ بدنه زیر کف مارکت استراکچر = روند برعکس. نزولی قرینه."""
import sys, os
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.config import session_of
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"; PP = .01
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
TF = int(os.environ.get("TF", "15"))
df = df.resample(f"{TF}min", label="left", closed="left").agg(
    {"OPEN": "first", "HIGH": "max", "LOW": "min", "CLOSE": "last", "SPREAD": "last"}).dropna()
O, H, L, C, SP = (df[k].values.astype(float) for k in ("OPEN", "HIGH", "LOW", "CLOSE", "SPREAD")); SP *= PP
T = df.index; n = len(C)
off = np.array([session_of(x) == "Off" for x in T])
CAP = 4 * 24 * 60 // TF

def co(side):
    return (O, H, L, C) if side > 0 else (-O, -L, -H, -C)

def walk(d, k, E, S, tp):
    """معامله در جهت d (۱ خرید، ‎-۱ فروش) از کندل k+1؛ خروجی R یا None."""
    o, h, l, c = co(d); E, S, tp = d * E, d * S, d * tp
    rr = (tp - E) / (E - S)
    for m in range(k + 1, min(n, k + CAP)):
        hs, ht = l[m] <= S, h[m] >= tp
        if hs and ht: return -1.0 if c[m] >= o[m] else rr
        if hs: return -1.0
        if ht: return rr
    return None

sig = []
side, pos = 1, int(np.argmin(L[:20])); guard = 0   # هر شکست/برگشت باید بعد از guard باشد (پیشرفت تضمینی)
while pos < n - 5:
    o, h, l, c = co(side)
    # ---- فاز اصلی
    last, cmp, ph, ext, b, flip = None, pos, "main", None, None, None
    for i in range(pos + 1, n):
        if i > guard and last is None and c[i] < l[pos]: flip = i; break   # هنوز نارنجی نداشته و بدنه زیر شروع → برعکس
        if i > guard and last is not None and l[i] < l[last]: b = i; break
        if h[i] <= h[cmp] and l[i] >= l[cmp]: cmp = i; continue
        if ph == "main":
            if l[i] < l[cmp]: ph, ext = "pb", i
        else:
            if l[i] < l[ext]: ext = i
            elif l[i] > l[cmp]: last = ext; ph = "main"
        cmp = i
    if flip is not None:
        top = pos + int(np.argmax(h[pos:flip + 1])); side = -side; pos = top; guard = flip; continue
    if b is None: break
    v0 = pos + int(np.argmax(h[pos:b + 1])); lev = h[v0]
    # ---- کارکشن: ساختار نزولی داخلی از سقف معتبر
    cmp2, ph2, ext2, done, brk, rev = v0, "main", None, False, None, None
    for k in range(v0 + 1, n):
        if k >= b:
            if c[k] > lev: brk = k; break
            if c[k] < l[pos]: rev = k; break
            if h[k] > lev: lev = h[k]
        if h[k] <= h[cmp2] and l[k] >= l[cmp2]: cmp2 = k; continue
        if ph2 == "main":
            if h[k] > h[cmp2]: ph2, ext2 = "pb", k
        else:
            if h[k] > h[ext2]: ext2 = k
            elif h[k] < h[cmp2]:
                if k >= b and not done and not off[k]:
                    r = lambda x: x if side > 0 else -x          # مختصات → قیمت واقعی
                    sig.append(dict(k=k, d=-side, E=r(c[k]), LH=r(h[ext2]), VH=r(lev), MS=r(l[pos])))
                    done = True
                ph2 = "main"
        cmp2 = k
    if brk is not None:
        pos = v0 + int(np.argmin(l[v0:brk + 1])); guard = brk; continue
    if rev is not None:
        side = -side; pos = v0; guard = rev; continue
    break

rows = []
for s in sig:
    k, d, E = s["k"], s["d"], s["E"]
    for sname, S in (("A above lower high", s["LH"] + d * -PP), ("B above valid high", s["VH"] + d * -PP)):
        risk = (E - S) * d
        if risk <= 0: continue
        cost = SP[k] / risk
        for tname, tp in (("1R", E + d * risk), ("2R", E + d * 2 * risk), ("MS low", s["MS"])):
            if (tp - E) * d <= 0: continue
            r = walk(d, k, E, S, tp)
            if r is not None:
                rows.append(dict(t=T[k], mon=T[k].month, stop=sname, tgt=tname, R=r - cost, raw=r, risk=risk,
                                 rr=(tp - E) * d / risk))
R = pd.DataFrame(rows)
for lab, q in (("Jan–Feb", R[R.mon <= 2]), ("all 11 months", R)):
    print(f"\n===== {lab}")
    g = q.groupby(["stop", "tgt"]).agg(n=("R", "size"), win=("raw", lambda x: (x > 0).mean() * 100),
                                       R=("R", "sum"), avg=("R", "mean"), risk=("risk", "median"), rr=("rr", "median"))
    print(g.round(2).to_string())
    if lab == "all 11 months":
        print(q[(q.stop.str[0] == "A") & (q.tgt == "1R")].groupby("mon").R.sum().round(1).to_dict())
