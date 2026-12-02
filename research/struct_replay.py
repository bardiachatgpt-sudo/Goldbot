import sys; sys.path.insert(0, "/home/user/Goldbot")
exec(open("label_pics.py").read().split("def ranges")[0])
from bot.edge_alerts import EdgeWatch, StructWatch
from bot.struct_picture import draw
import time, os
day0, day1 = pd.Timestamp(sys.argv[1], tz="UTC"), pd.Timestamp(sys.argv[2], tz="UTC")
d5all = df.resample("5min", label="left", closed="left").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
sw, ew = StructWatch(), EdgeWatch(); os.makedirs("struct", exist_ok=True); t0 = time.time(); k = 0
for i in np.where((df.index >= day0) & (df.index < day1))[0]:
    win = df.iloc[i - 299:i + 2]; src = lambda: d5all[d5all.index < win.index[-1]]
    for ev in sw.poll(win, src):
        k += 1
        png, m1now = draw(df.iloc[i - 599:i + 1], d5all[d5all.index < win.index[-1]], f"#{k} XAUUSD M1 · M5 structure changed · {ev['t'].tz_convert('Asia/Tehran'):%H:%M}")
        open(f"struct/{k:02d}.png", "wb").write(png); print(k, sw.caption(ev, m1now).replace("\n", " | "))
    for ev in ew.poll(win, src):
        k += 1
        png, m1now = draw(df.iloc[i - 599:i + 1], d5all[d5all.index < win.index[-1]], f"#{k} XAUUSD M1 · edge", zone=(ev["zone"][0], ev["zone"][1], ev["side"]))
        open(f"struct/{k:02d}.png", "wb").write(png); print(k, ew.caption(ev).replace("\n", " | "), "|", m1now)
print(k, "alerts", f"{time.time()-t0:.0f}s")
