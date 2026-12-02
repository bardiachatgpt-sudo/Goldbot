"""ساختار کاربر روی طلا ۱۵ دقیقه (کندلی) با قانون «شکست با بدنه»: نقاط ساختاری (سقف قبلی برای BOS، آخرین پایان پولبک
برای شروع اصلاح) فقط وقتی شکسته‌اند که بدنه‌ی کندل از آن‌ها رد شود؛ اگر فقط سایه رد شود، نقطه به نوک سایه منتقل می‌شود
(دایره‌ی توخالی + خط نازک از جای قبلی). شروع پولبک (نقض کف کندل قبلی) مثل قبل با سایه."""
import sys, numpy as np, pandas as pd
exec(open("label_pics.py").read().split("def ranges")[0])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.patches as P
d = df.resample("15min", label="left", closed="left").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
OO, HH, LL, CC = (d[k].values for k in ("Open", "High", "Low", "Close"))
def analyse(o, h, l, c):
    """فضای صعودی (برای نزولی آرایه‌ها قرینه داده می‌شوند). خروجی رویدادها یا None."""
    W = len(h); bt = np.minimum(o, c); tp = np.maximum(o, c)
    p = int(np.argmax(h[:35])); lvl = h[p]; moves = []
    br = None
    for k in range(p + 1, W):                                  # BOS با بدنه؛ سایه → سقف منتقل می‌شود
        if tp[k] > lvl: br = k; break
        if h[k] > lvl: moves.append(("hi", k, lvl, p)); lvl = h[k]; p_ = k
    if br is None: return None
    s0 = p + int(np.argmin(l[p:br]))
    if (h[p] - l[s0]) < 3 * np.mean(h[p:br] - l[p:br]): return None
    viols, ends, cmp_i, phase, ext_i, last, lastv, brk = [], [], s0, "main", None, None, None, None
    for i in range(s0 + 1, W):
        cc = cmp_i
        if last is not None and l[i] < lastv:
            if bt[i] < lastv: brk = i; break                     # بدنه زیر آخرین نقطه → اصلاح
            moves.append(("lo", i, lastv, last)); lastv = l[i]; last = i; cmp_i = i; continue   # فقط سایه → نقطه منتقل
        if h[i] <= h[cc] and l[i] >= l[cc]: continue
        if phase == "main":
            if l[i] < l[cc]: phase, ext_i = "pb", i; viols.append((cc, i))
        else:
            if l[i] < l[ext_i]: ext_i = i
            elif l[i] > l[cc]: ends.append(ext_i); last, lastv = ext_i, l[ext_i]; phase = "main"
        cmp_i = i
    if brk is None or len(ends) < 2 or brk > W - 25 or br > brk: return None   # BOS باید قبل از اصلاح باشد
    if not any(m[0] == "lo" for m in moves) and not any(m[0] == "hi" for m in moves): return None
    mh = s0 + int(np.argmax(h[s0:brk]))
    cend, ckind = None, None
    vlev, vmoves = h[mh], []                                  # سطح معتبر = سقف فاز اصلی؛ سایه → منتقل
    # ساختار داخل اصلاح: آینه (سقف‌ها)
    cv, ce, ccmp, cph, cext = [], [], mh, "main", None
    for k in range(mh + 1, W):
        if k > brk:                                            # پایان اصلاح فقط بعد از تأیید آن
            if tp[k] > vlev: cend, ckind = k, "new main"; break
            if h[k] > vlev: vmoves.append((k, vlev)); vlev = h[k]
            if bt[k] < l[s0]: cend, ckind = k, "below MS low ?"; break
        c2 = ccmp
        if h[k] <= h[c2] and l[k] >= l[c2]: continue          # inside bar
        if cph == "main":
            if h[k] > h[c2]: cph, cext = "pb", k; cv.append((c2, k))
        else:
            if h[k] > h[cext]: cext = k
            elif h[k] < h[c2]: ce.append(cext); cph = "main"
        ccmp = k
    if cend is None or ckind != "new main" or cend - brk < 6 or brk - mh < 2: return None
    return dict(cend=cend, ckind=ckind, vmoves=vmoves, vlev=vlev, cv=cv, ce=ce, p=p, br=br, s0=s0, viols=viols, ends=ends, brk=brk, last=last, lastv=lastv, mh=mh, moves=moves)
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
W, made = 90, 0
for _ in range(40000):
    if made >= 3: break
    st = int(rng.integers(300, len(d) - W)); side = int(rng.choice([1, -1]))
    if (d.index[st + W - 1] - d.index[st]) > pd.Timedelta(minutes=15 * (W + 4)): continue
    sl = slice(st, st + W)
    o, h, l, c = (OO[sl], HH[sl], LL[sl], CC[sl]) if side > 0 else (-OO[sl], -LL[sl], -HH[sl], -CC[sl])
    r = analyse(o, h, l, c)
    if r is None: continue
    made += 1
    hi, lo, op, cl = HH[sl], LL[sl], OO[sl], CC[sl]
    LOW = (lambda i: lo[i]) if side > 0 else (lambda i: hi[i]); HIGH = (lambda i: hi[i]) if side > 0 else (lambda i: lo[i])
    real = lambda v: v * side
    fig, ax = plt.subplots(figsize=(14, 7.5), dpi=100); BGc = "#D9DCE3"; fig.patch.set_facecolor(BGc); ax.set_facecolor(BGc)
    for x in range(W):
        up = cl[x] >= op[x]; corr = r["mh"] < x < (r["cend"] or W)
        col = ("#9FD3A2" if up else "#8A8F98") if corr else ("#4CAF50" if up else "#2B2F36")
        ax.vlines(x, lo[x], hi[x], color=col, lw=1, zorder=3)
        ax.add_patch(P.Rectangle((x - .32, min(op[x], cl[x])), .64, max(abs(cl[x] - op[x]), 1e-3), facecolor=col, edgecolor="none", zorder=3))
    span = hi.max() - lo.min(); off = .02 * span; G, O_ = "#3FA34D", "#F59E0B"
    sgn = 1 if side > 0 else -1
    for cc_, v in r["viols"]:
        if v < r["brk"]: ax.plot([cc_, v], [LOW(cc_)] * 2, ls=(0, (3, 3)), color="#374151", lw=1.3, zorder=4)
    for e in r["ends"]: ax.plot(e, LOW(e) - sgn * off, "o", color=O_, ms=11, zorder=5)
    for kind, k, oldv, oldi in r["moves"]:
        y_old, y_new = real(oldv), (HIGH(k) if kind == "hi" else LOW(k))
        ax.plot([oldi, k], [y_old, y_old], color="#B45309", lw=1, zorder=4)
        ax.plot(k, y_new - (sgn * off if kind == "lo" else -sgn * off), "o", mfc="none", mec="#B45309", mew=2.2, ms=12, zorder=6)
        ax.annotate("", xy=(k, y_new), xytext=(k, y_old), arrowprops=dict(arrowstyle="->", color="#B45309", lw=1.5), zorder=6)
    # سقف/کف معتبر: از لحظه‌ی تأیید اصلاح؛ جابه‌جایی با سایه = دایره‌ی توخالی
    vname = "valid high" if side > 0 else "valid low"
    end_ = r["cend"] if r["cend"] else W - 1
    pts = [(r["brk"], HIGH(r["mh"]))] + [(k, HIGH(k)) for k, _ in r["vmoves"]] + [(end_, None)]
    for (a_, y_), (b_, _) in zip(pts[:-1], pts[1:]):           # سطح معتبر پله‌ای (هر بار با سایه منتقل شده)
        ax.plot([a_, b_], [y_, y_], color="#15803D", lw=2, zorder=4)
    ax.text(r["brk"] + .5, HIGH(r["mh"]), f" {vname} (from here)", color="#15803D", fontsize=10, fontweight="bold",
            va="bottom" if side > 0 else "top")
    for k, oldv in r["vmoves"]:
        ax.plot(k, HIGH(k) + sgn * off, "o", mfc="none", mec="#15803D", mew=2.2, ms=12, zorder=6)
    # ساختار داخل اصلاح (آینه): خط‌چین روی سقف‌ها، نقطه‌ی زرد = پایان پولبک‌های اصلاح
    for c2, v in r["cv"]:
        ax.plot([c2, v], [HIGH(c2)] * 2, ls=(0, (3, 3)), color="#6B7280", lw=1.2, zorder=4)
    for e in r["ce"]: ax.plot(e, HIGH(e) + sgn * off, "o", color="#FACC15", mec="#A16207", ms=10, zorder=5)
    for i in (r["p"], r["mh"]): ax.plot(i, HIGH(i) + sgn * off, "o", color=G, ms=13, zorder=5)
    ax.plot(r["s0"], LOW(r["s0"]) - sgn * off, "o", color=G, ms=13, zorder=5)
    ax.plot([r["p"], r["br"]], [HIGH(r["p"])] * 2, color="#111827", lw=1.1, zorder=4)
    ax.text((r["p"] + r["br"]) / 2, HIGH(r["p"]), "BOS (body)", ha="center", va="bottom" if side > 0 else "top", fontsize=9)
    ax.plot([r["last"], r["brk"]], [real(r["lastv"])] * 2, color="#DC2626", lw=2, zorder=4)
    ax.text(r["brk"] + .6, real(r["lastv"]), " body breaks → correction confirmed", color="#DC2626", fontsize=10, fontweight="bold", va="center")
    # نوار فازها بالای نمودار (بدون باکس روی کندل‌ها) + خط عمودی در هر تغییر فاز
    ytop = hi.max() + .06 * span; yb = hi.max() + .035 * span
    segs = [(r["s0"], r["mh"], "MAIN PHASE " + ("↑" if side > 0 else "↓"), "#16A34A"),
            (r["mh"] + 1, r["cend"] if r["cend"] else W - 1, "CORRECTION", "#F59E0B")]
    if r["cend"]: segs.append((r["cend"], W - 1, "MAIN PHASE " + ("↑" if side > 0 else "↓") if r["ckind"] == "new main" else "?", "#16A34A" if r["ckind"] == "new main" else "#9CA3AF"))
    for a_, b_, name, colr in segs:
        ax.fill_between([a_ - .5, b_ + .5], yb, ytop, color=colr, alpha=.85, lw=0, zorder=2)
        ax.text((a_ + b_) / 2, (yb + ytop) / 2, name, ha="center", va="center", color="white", fontsize=10, fontweight="bold", zorder=3)
        ax.axvline(a_ - .5, color=colr, lw=1.5, zorder=1)
    ax.set_ylim(lo.min() - .05 * span, ytop + .01 * span)
    tt = d.index[sl].tz_convert("Asia/Tehran")
    ax.set_xticks(range(0, W, 8)); ax.set_xticklabels([x.strftime("%a %H:%M") for x in tt[::8]], fontsize=8)
    ax.set_xlim(-1, W + 1); ax.grid(color="#C9CDD6")
    ax.set_title(f"XAUUSD M15 · {tt[0]:%d %b %Y} Tehran · {'uptrend' if side > 0 else 'downtrend'} · orange = end of pullback · "
                 "yellow = pullback ends inside the correction · hollow = moved by a wick · breaks only with the body", loc="left", fontsize=10, fontweight="bold")
    plt.tight_layout(); plt.savefig(f"pb/all2_{made}.png", facecolor=BGc); plt.close(fig)
print("made", made)
