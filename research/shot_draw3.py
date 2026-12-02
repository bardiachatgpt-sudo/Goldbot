import pickle, numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC = "/root/.claude/uploads/9bd4c94b-13f4-54e6-906b-b45fdac1f77f/67c42302-image.jpg"
cs = pickle.load(open("shot_candles.pkl", "rb"))                # آخری در حال تشکیل است (فقط برای نقض)
X = [c["x"] for c in cs]; hy = np.array([c["hi"] for c in cs]); ly = np.array([c["lo"] for c in cs])
h, l = -hy.astype(float), -ly.astype(float)                       # قیمت بالاتر = y کمتر
price = lambda y: 3686.04 + (y - 261) * (3626.64 - 3686.04) / (1218 - 261)
n = len(cs)
s0 = int(np.argmin(l[:n // 2]))                                    # کف مارکت استراکچر
p = int(np.argmax(h[:s0])) if s0 > 0 else 0                        # سقف قبلی
br = next(k for k in range(s0 + 1, n) if h[k] > h[p])              # BOS
viols, oranges, cmp_i, phase, ext_i, last, brk = [], [], s0, "main", None, None, None
for i in range(s0 + 1, n):
    c = cmp_i
    if last is not None and l[i] < l[last]: brk = i; break      # اولین نقض آخرین نقطه = شروع اصلاح
    if h[i] <= h[c] and l[i] >= l[c]: continue                     # inside bar
    if phase == "main":
        if l[i] < l[c]: phase, ext_i = "pb", i; viols.append((c, i))
    else:
        if l[i] < l[ext_i]: ext_i = i
        elif l[i] > l[c]: oranges.append(ext_i); last = ext_i; phase = "main"
    cmp_i = i
mh = s0 + int(np.argmax(h[s0:brk if brk else n]))
print("prev high", p, price(hy[p]), "MS low", s0, price(ly[s0]), "BOS at", br, "oranges", [(o, round(price(ly[o]), 2)) for o in oranges],
      "MS high", mh, price(hy[mh]), "break of last orange", brk, "viols", viols)
im = Image.open(SRC).convert("RGB"); dr = ImageDraw.Draw(im)
try: f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
except Exception: f = ImageFont.load_default()
def dot(x, y, col, r=9): dr.ellipse([x - r, y - r, x + r, y + r], fill=col, outline="white")
def dashed(x0, x1, y, col=(40, 40, 40)):
    x = x0
    while x < x1: dr.line([x, y, min(x + 6, x1), y], fill=col, width=3); x += 10
GREEN, ORANGE = (70, 180, 90), (245, 160, 40)
for c, v in viols:
    if brk is None or v < brk: dashed(X[c], X[v], ly[c])
for o in oranges: dot(X[o], ly[o] + 12, ORANGE)
dot(X[p], hy[p] - 12, GREEN); dot(X[s0], ly[s0] + 12, GREEN); dot(X[mh], hy[mh] - 12, GREEN)
dr.line([X[p], hy[p], X[br], hy[p]], fill=(30, 30, 30), width=2); dr.text(((X[p] + X[br]) / 2 - 15, hy[p] - 20), "BOS", fill=(30, 30, 30), font=f)
dr.line([X[mh], hy[mh], 596, hy[mh]], fill=(30, 30, 30), width=2); dr.text((520, hy[mh] - 20), "BOS", fill=(30, 30, 30), font=f)
if brk:
    lo_ = oranges[-1]; dr.line([X[lo_], ly[lo_], X[brk], ly[lo_]], fill=(30, 30, 30), width=2)
    dr.text((X[brk] - 125, ly[lo_] + 14), "correction starts", fill=(200, 60, 60), font=f)
dr.text((X[s0] - 50, ly[s0] + 24), "MS low", fill=GREEN, font=f); dr.text((X[mh] - 75, hy[mh] - 32), "MS high", fill=GREEN, font=f)
im.save("pb/shot_marked3.png"); print("saved")
