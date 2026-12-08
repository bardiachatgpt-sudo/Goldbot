"""ادعاهای ویدیوی «سه نوع FVG» (۸ دسامبر): بعد از هر گپ، ظرف W کندل:
برگشت به گپ؟ بعد از برگشت اول ادامه (سقف جدید بالای کندل ۲/۳) یا اول بسته شدن زیر کل گپ (اینورت)؟
نوع: breakaway = بسته شدن کندل ۳ بالای سقف کندل ۲؛ normal = پایین‌تر (fvg + ifvg در fvg3.py). طلا، صعودی و نزولی قرینه."""
import sys, os
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.gap import find_gap
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
TF = int(os.environ.get("TF", "1")); W = int(os.environ.get("W", "30"))
if TF > 1:
    df = df.resample(f"{TF}min", label="left", closed="left").agg(
        {"OPEN": "first", "HIGH": "max", "LOW": "min", "CLOSE": "last"}).dropna()
O, H, L, C = (df[k].values.astype(float) for k in ("OPEN", "HIGH", "LOW", "CLOSE")); n = len(C)
rows = []
for side in (1, -1):
    o, h, l, c = (O, H, L, C) if side > 0 else (-O, -L, -H, -C)
    prev = 0
    for i in range(3, n - W - 1):
        g, _ = find_gap(o, h, l, c, i)
        if g != 1: prev = 0; continue
        if prev: continue
        prev = 1
        bot, top = h[i - 2], l[i]; btop = max(o[i - 1], c[i - 1]); hi = max(h[i - 1], h[i])
        typ = "breakaway" if c[i] > h[i - 1] else ("fvg" if c[i] >= btop else "ifvg")
        ret = next((k for k in range(i + 1, i + 1 + W) if l[k] <= top), None)
        res = "no_return"
        if ret is not None:
            res = "open"
            for k in range(ret, i + 1 + W):
                if c[k] < bot: res = "inverted"; break       # بسته شدن زیر کل گپ
                if k > ret and h[k] > hi: res = "continued"; break
        full = ret is not None and min(l[ret:i + 1 + W]) <= bot
        rows.append(dict(typ=typ, res=res, full=full))
R = pd.DataFrame(rows)
print(f"TF={TF} W={W} gaps={len(R)}")
for typ in ("fvg", "ifvg", "breakaway"):
    z = R[R.typ == typ]; v = z.res.value_counts(normalize=True) * 100
    rz = z[z.res != "no_return"]; vv = rz.res.value_counts(normalize=True) * 100
    print(f"{typ:9s} n={len(z):6d} return={100-v.get('no_return',0):5.1f}% fullfill={z.full.mean()*100:5.1f}% | "
          f"after return: continue={vv.get('continued',0):5.1f}% inverted={vv.get('inverted',0):5.1f}% open={vv.get('open',0):5.1f}%")
