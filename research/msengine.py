"""موتور پیوسته‌ی ساختار کاربر (چند چرخه پشت سر هم) — طلا ۱۵ دقیقه، آخرین N روز دیتای بروکر.
فاز اصلی (کندل‌به‌کندل، inside bar نادیده، نقض پولبک با سایه، پایان پولبک = نارنجی) → بدنه آخرین نارنجی را بشکند
(سایه = جابه‌جایی) → اصلاح از سقف معتبر (ساختار آینه داخل آن، زرد؛ سقف معتبر با سایه جابه‌جا می‌شود) → بدنه بالای سقف
معتبر = فاز اصلی بعدی از کف اصلاح؛ بدنه زیر کف شروع فاز اصلی = «?» (آموزش داده نشده) → روند برعکس فرض شده."""
import sys, numpy as np, pandas as pd
exec(open("label_pics.py").read().split("def ranges")[0])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.patches as P

def engine(O, H, L, C, side, s):
    """s = نقطه‌ی شروع روند (کف مارکت استراکچر)، scan = از کجا فاز اصلی خوانده می‌شود (لحظه‌ی تأیید) — پشت سر هم، بدون هم‌پوشانی."""
    n = len(C); ev = dict(phases=[], viols=[], ends=[], moves=[], cviols=[], cends=[], valid=[], brk=[], ms=[], flips=[])
    scan = s
    while scan < n - 2:
        o, h, l, c = (O, H, L, C) if side > 0 else (-O, -L, -H, -C)
        bt, tp = np.minimum(o, c), np.maximum(o, c)
        R = lambda v: v * side                                     # به قیمت واقعی
        ev["ms"].append((s, R(l[s]), "start"))
        # ---------- فاز اصلی
        cmp_i, phase, ext_i, last, lastv, brk = scan, "main", None, None, None, None
        for i in range(scan + 1, n):
            if last is not None and l[i] < lastv:
                if bt[i] < lastv: brk = i; break
                ev["moves"].append((i, R(lastv), R(l[i]))); lastv = l[i]; last = i; cmp_i = i; continue
            cc = cmp_i
            if h[i] <= h[cc] and l[i] >= l[cc]: continue
            if phase == "main":
                if l[i] < l[cc]: phase, ext_i = "pb", i; ev["viols"].append((cc, i, R(l[cc])))
            else:
                if l[i] < l[ext_i]: ext_i = i
                elif l[i] > l[cc]: ev["ends"].append((ext_i, R(l[ext_i]), side)); last, lastv = ext_i, l[ext_i]; phase = "main"
            cmp_i = i
        if brk is None:
            ev["phases"].append((scan, n - 1, "MAIN", side)); break
        mh = scan + int(np.argmax(h[scan:brk + 1]))
        ev["phases"].append((scan, mh, "MAIN", side)); ev["ms"].append((mh, R(h[mh]), "valid"))
        ev["brk"].append((last, brk, R(lastv)))
        # ---------- اصلاح (از سقف معتبر)
        vlev, vstart = h[mh], brk; cend = None; nxt = None
        ccmp, cph, cext = mh, "main", None
        for k in range(mh + 1, n):
            if k > brk:
                if tp[k] > vlev: cend, nxt = k, "main"; break
                if h[k] > vlev: ev["valid"].append((vstart, k, R(vlev))); vstart = k; vlev = h[k]
                if bt[k] < l[s]: cend, nxt = k, "flip"; break
            cc = ccmp
            if h[k] <= h[cc] and l[k] >= l[cc]: continue
            if cph == "main":
                if h[k] > h[cc]: cph, cext = "pb", k; ev["cviols"].append((cc, k, R(h[cc])))
            else:
                if h[k] > h[cext]: cext = k
                elif h[k] < h[cc]: ev["cends"].append((cext, R(h[cext]), side)); cph = "main"
            ccmp = k
        ev["valid"].append((vstart, cend if cend else n - 1, R(vlev)))
        ev["phases"].append((mh + 1, cend if cend else n - 1, "CORRECTION", side))
        if cend is None: break
        if nxt == "main":
            s = mh + int(np.argmin(l[mh:cend + 1]))               # کف اصلاح = کف مارکت استراکچر جدید
        else:
            ev["flips"].append((cend, side)); side = -side; s = mh
        scan = cend
    return ev

DAYS = float(sys.argv[1]) if len(sys.argv) > 1 else 2
d = df.resample("15min", label="left", closed="left").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
N = int(DAYS * 92); WARM = 60
seg = d.iloc[-(N + WARM):]; O, H, L, C = (seg[k].values for k in ("Open", "High", "Low", "Close"))
side = 1 if C[WARM // 2] > C[0] else -1
s0 = int(np.argmin(L[:WARM // 2])) if side > 0 else int(np.argmax(H[:WARM // 2]))
ev = engine(O, H, L, C, side, s0)
A = WARM; W = len(seg) - A
fig, ax = plt.subplots(figsize=(18, 8.5), dpi=100); BGc = "#D9DCE3"; fig.patch.set_facecolor(BGc); ax.set_facecolor(BGc)
# هر کندل یک فاز: اولین فازی که آن را می‌گیرد (اصلاح تا شکست بدنه می‌ماند؛ فاز اصلی بعدی از همان‌جا)
lab = np.array([None] * len(seg), dtype=object); sdv = np.zeros(len(seg), int)
for a_, b_, name, sd in ev["phases"]:
    for x in range(a_, b_ + 1):
        if lab[x] is None: lab[x] = name; sdv[x] = sd
corr = lab == "CORRECTION"
for x in range(A, len(seg)):
    up = C[x] >= O[x]; X = x - A
    col = ("#9FD3A2" if up else "#8A8F98") if corr[x] else ("#4CAF50" if up else "#2B2F36")
    ax.vlines(X, L[x], H[x], color=col, lw=1, zorder=3)
    ax.add_patch(P.Rectangle((X - .32, min(O[x], C[x])), .64, max(abs(C[x] - O[x]), 1e-3), facecolor=col, edgecolor="none", zorder=3))
vis = lambda *xs: all(x >= A for x in xs)
span = H[A:].max() - L[A:].min(); off = .012 * span
up_side = lambda sd: 1 if sd > 0 else -1
for cc, v, y in ev["viols"]:
    if vis(cc): ax.plot([cc - A, v - A], [y, y], ls=(0, (3, 3)), color="#374151", lw=1.1, zorder=4)
for e, y, sd in ev["ends"]:
    if vis(e): ax.plot(e - A, y - sd * off, "o", color="#F59E0B", ms=8, zorder=5)
for cc, v, y in ev["cviols"]:
    if vis(cc): ax.plot([cc - A, v - A], [y, y], ls=(0, (3, 3)), color="#6B7280", lw=1, zorder=4)
for e, y, sd in ev["cends"]:
    if vis(e): ax.plot(e - A, y + sd * off, "o", color="#FACC15", mec="#A16207", ms=7, zorder=5)
for k, oldy, newy in ev["moves"]:
    if vis(k): ax.plot(k - A, newy, "o", mfc="none", mec="#B45309", mew=1.8, ms=9, zorder=6)
for a_, b_, y in ev["valid"]:
    if b_ >= A: ax.plot([max(a_, A) - A, b_ - A], [y, y], color="#15803D", lw=1.8, zorder=4)
for last, b_, y in ev["brk"]:
    if b_ >= A: ax.plot([max(last, A) - A, b_ - A], [y, y], color="#DC2626", lw=2, zorder=4)
for i, y, kind in ev["ms"]:
    if vis(i): ax.plot(i - A, y, "o", color="#16A34A", mec="white", ms=11, zorder=6)
ytop = H[A:].max() + .07 * span; yb = H[A:].max() + .035 * span
runs, x = [], A
while x < len(seg):
    y = x
    while y + 1 < len(seg) and lab[y + 1] == lab[x] and sdv[y + 1] == sdv[x]: y += 1
    runs.append((x, y, lab[x], sdv[x])); x = y + 1
for a2, b_, name, sd in runs:
    if name is None: continue
    colr = "#16A34A" if name == "MAIN" else "#F59E0B"
    ax.fill_between([a2 - A - .5, b_ - A + .5], yb, ytop, color=colr, alpha=.85, lw=0, zorder=2)
    if b_ - a2 >= 6: ax.text((a2 + b_) / 2 - A, (yb + ytop) / 2, f"MAIN {'↑' if sd > 0 else '↓'}" if name == "MAIN" else "CORRECTION",
                             ha="center", va="center", color="white", fontsize=9, fontweight="bold", zorder=3)
    ax.axvline(a2 - A - .5, color=colr, lw=1.2, zorder=1)
for k, sd in ev["flips"]:
    if k >= A: ax.text(k - A, ytop, " ? trend flip", color="#7C3AED", fontsize=9, fontweight="bold", va="bottom")
ax.set_ylim(L[A:].min() - .04 * span, ytop + .04 * span); ax.set_xlim(-1, W + 1)
tt = seg.index[A:].tz_convert("Asia/Tehran")
ax.set_xticks(range(0, W, 8)); ax.set_xticklabels([x.strftime("%a %d %H:%M") for x in tt[::8]], fontsize=7, rotation=0)
ax.grid(color="#C9CDD6")
ax.set_title(f"XAUUSD M15 · {tt[0]:%d %b} → {tt[-1]:%d %b %Y %H:%M} Tehran (last {DAYS:g} days of the broker data) · green strip MAIN · orange CORRECTION · "
             "orange dots = pullback ends · yellow = inside correction · green line = valid level · red = body break · hollow = moved by wick",
             loc="left", fontsize=9, fontweight="bold")
plt.tight_layout(); plt.savefig("pb/last2days.png", facecolor=BGc); plt.close(fig)
print("phases", [(seg.index[a].tz_convert('Asia/Tehran').strftime('%d %H:%M'), n_, s_) for a, b, n_, s_ in ev["phases"]], "flips", len(ev["flips"]))
