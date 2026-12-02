from PIL import Image
import numpy as np, pickle
SRC = "/root/.claude/uploads/9bd4c94b-13f4-54e6-906b-b45fdac1f77f/67c42302-image.jpg"
im = np.asarray(Image.open(SRC).convert("RGB")).astype(int)
R, G, B = im[..., 0], im[..., 1], im[..., 2]
X1, Y0, Y1 = 598, 250, 1270
strict = ((G > 130) & (R < 80) & (B > 110) & (G - R > 80)) | ((R > 200) & (G < 130) & (B < 130))
soft = ((G - R > 30) & (B - R > 25)) | ((R - G > 40) & (R - B > 40))       # سایه‌های نازک (کم‌رنگ‌تر)
for m in (strict, soft):
    m[:, X1:] = False; m[:Y0] = False; m[Y1:] = False
rows = strict.sum(1); strict[rows > 300] = False; soft[soft.sum(1) > 300] = False
isg = (G > R)
xs = np.where(strict.any(0))[0]
groups, g = [], [xs[0]]
for x in xs[1:]:
    if x - g[-1] <= 1: g.append(x)
    else: groups.append(g); g = [x]
groups.append(g)
cs = []
for g in groups:
    a, b = g[0], g[-1]; ys = np.where(strict[:, a:b + 1].any(1))[0]
    hi, lo = ys.min(), ys.max()
    cols = range(max(a - 1, 0), b + 2)
    def any_soft(y): return soft[y, cols.start:cols.stop].any()
    while hi - 1 >= Y0 and any_soft(hi - 1): hi -= 1
    while lo + 1 < Y1 and any_soft(lo + 1): lo += 1
    up = isg[ys, a:b + 1].mean() > .5
    cs.append(dict(x=(a + b) / 2, hi=int(hi), lo=int(lo), up=bool(up)))
print(len(cs)); pickle.dump(cs, open("shot_candles.pkl", "wb"))
