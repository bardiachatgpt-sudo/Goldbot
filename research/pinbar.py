"""کاربر ۶ دسامبر: قوانین کتاب چینی «کندل خالص» (Xu Jiacong) روی طلا M15 و M5 (و H1/H4 برای مقایسه). past-only، هر دو طرف.
سطح کلیدی = سقف/کف چرخش (بالاترین/پایین‌ترین ±۴ کندل، تأییدشده) در ۵۰۰ کندل اخیر؛ هر دو نوع (قطبیت عوض می‌شود)؛ ناحیه ±۰.۱۵ ATR.
سیگنال خرید (فروش آینه): پین‌بار = سایه‌ی پایین ≥ ۲/۳ کل کندل؛ یا ۲ کندل (انگالفینگ صعودی) / ۳ کندل (ستاره‌ی صبحگاهی) که
یکی‌شده‌شان پین‌بار است و آخرین کندل صعودی است.
شرط ۱: کف سیگنال به یک سطح حمایت می‌رسد (تا +ناحیه) و بسته شدن بالای سطح است. شرط ۲: کف سیگنال پایین‌ترین ۸ کندل و
۳ کندل قبلش نزولی (بسته‌ی ۴ کندل قبل > بسته‌ی کندل قبل از سیگنال).
ستاره‌ها: ۱ برجسته (اندازه ۱.۵–۴ برابر میانگین ۲۰ کندل) · ۲ شکست کاذب (کف زیر سطح) · ۳ بدنه داخل کندل قبلی و سیگنال بزرگ‌تر از آن ·
۴ هم‌جهت روند بزرگ (بسته > بسته‌ی ۱۰۰ کندل قبل) · ۵ RR تا سطح مقاومت بعدی ≥ ۱.۵. لازم: ≥ ۲ ستاره.
ورود: Buy Stop روی سقف سیگنال + ۱ پیپت، تا ۳ کندل بعد (اگر قبلش استاپ زده شود لغو)؛ استاپ = کف سیگنال − ۱ پیپت؛
تارگت 1R / 1.5R / سطح بعدی؛ خروج روی M1، بعد از اسپرد، بدون Off."""
import sys
o2 = open("ote2.py").read(); exec(o2[:o2.index("def signals")])

def sigs(tf):
    x = df.resample(f"{tf}min", label="left", closed="left").agg(agg).dropna()
    T = x.index; off = np.array([session_of(z) == "Off" for z in T]); out = []
    for d in (1, -1):
        o, h, l, c = (x.o.values, x.h.values, x.l.values, x.c.values) if d > 0 else (-x.o.values, -x.l.values, -x.h.values, -x.c.values)
        n = len(c); tr = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1]); atr = pd.Series(np.r_[h[0]-l[0], tr]).rolling(14).mean().values
        rng = h - l; avg = pd.Series(rng).rolling(20).mean().values
        lev = []                                    # (اندیس، قیمت)
        for k in range(110, n - 4):
            j = k - 4                                # چرخش تأییدشده تا بسته شدن k
            if h[j] == h[j-4:j+5].max(): lev.append((j, h[j]))
            if l[j] == l[j-4:j+5].min(): lev.append((j, l[j]))
            lev = [z for z in lev if z[0] > k - 500]
            for nb in (1, 2, 3):
                a = k - nb + 1
                O, H, L, C = o[a], h[a:k+1].max(), l[a:k+1].min(), c[k]
                R = H - L
                if R <= 0 or min(O, C) - L < 2 / 3 * R: continue
                if nb > 1 and not (c[k] > o[k]): continue
                if nb == 2 and not (c[k-1] < o[k-1] and c[k] >= o[k-1]): continue
                kind = ("pin", "engulf", "star")[nb - 1]
                tol = .15 * atr[k]
                sup = [p for _, p in lev if L <= p + tol and C > p]
                if not sup: continue
                p = max(sup)
                if L != l[k-7:k+1].min() or not (c[a-4] > c[a-1]): continue
                E, S = H + PP, L - PP; risk = E - S
                res = [q for _, q in lev if q > E + .1 * risk]
                nxt = min(res) if res else None
                st1 = 1.5 * avg[k] <= R <= 4 * avg[k]
                st2 = L < p
                st3 = max(o[a], c[k]) <= h[a-1] and min(o[a], c[k]) >= l[a-1] and R > h[a-1] - l[a-1]
                st4 = c[k] > c[k-100]
                st5 = nxt is not None and (nxt - E) / risk >= 1.5
                out.append(dict(t=T[k] + pd.Timedelta(minutes=tf), tend=T[k] + pd.Timedelta(minutes=4 * tf), d=d, E=E, S=S, nxt=nxt,
                                kind=kind, stars=int(st1) + int(st2) + int(st3) + int(st4) + int(st5), s1=bool(st1), s2=bool(st2), s3=bool(st3), s4=bool(st4), s5=bool(st5)))
                break
    return out

def run(sig, tgt):
    rows = []
    for g in sig:
        d = g["d"]; E, S = d * g["E"], d * g["S"]; risk = abs(E - S)   # قیمت واقعی
        a = mi.searchsorted(g["t"]); b = mi.searchsorted(g["tend"])
        hi_, lo_ = (mh, ml) if d > 0 else (-ml, -mh)
        Ed, Sd = g["E"], g["S"]
        f = None
        for m in range(a, min(b, NM)):
            if lo_[m] <= Sd: break
            if hi_[m] >= Ed: f = m; break
        if f is None or session_of(mi[f]) == "Off": continue
        if tgt == "next":
            if g["nxt"] is None: continue
            tp = g["nxt"]
        else: tp = Ed + float(tgt) * (Ed - Sd)
        rew = (tp - Ed) / (Ed - Sd)
        if rew <= 0: continue
        r = None
        if lo_[f] <= Sd: r = -1.0
        else:
            for m in range(f + 1, min(NM, f + 5 * 1440)):
                if lo_[m] <= Sd: r = -1.0; break
                if hi_[m] >= tp: r = rew; break
        if r is None: continue
        rows.append(dict(t=mi[f], d=d, R=r - msp[f] / (Ed - Sd), raw=r, risk=Ed - Sd, kind=g["kind"], stars=g["stars"],
                         **{f"s{i}": g[f"s{i}"] for i in range(1, 6)}))
    return pd.DataFrame(rows)

def line(name, g):
    if not len(g): print(f"  {name:30s} n=0"); return
    m = g.groupby(g.t.dt.month).R.sum(); s = g.R.std()
    print(f"  {name:30s} n={len(g):5d} ({len(g)/46:5.1f}/wk) win={(g.raw>0).mean()*100:3.0f}% R={g.R.sum():+8.1f} "
          f"avg={g.R.mean():+.3f} t={g.R.mean()/s*np.sqrt(len(g)) if s>0 else 0:5.1f} months+={int((m>0).sum())}/{len(m)} stop$={g.risk.median():.1f}")

for tf in (int(a) for a in sys.argv[1:] or (15, 5, 60, 240)):
    sig = sigs(tf); print(f"\n===== M{tf}: {len(sig)} signals at a key level + clear high/low")
    for tgt in ("1", "1.5", "next"):
        R = run(sig, tgt); print(f"-- target {tgt}{'R' if tgt != 'next' else ' key level'}")
        line("all (basics only)", R); line("BOOK: >= 2 stars", R[R.stars >= 2])
        if tgt == "1.5":
            for k in range(0, 6): line(f"   {k} stars", R[R.stars == k])
            for i, nm in enumerate(("prominent", "false break", "inside left eye", "with trend", "RR>=1.5"), 1):
                line(f"   star {nm}", R[R[f"s{i}"]])
            for kd in ("pin", "engulf", "star"): line(f"   {kd} (>=2 stars)", R[(R.kind == kd) & (R.stars >= 2)])
            b = R[R.stars >= 2]; line("   buys (>=2)", b[b.d > 0]); line("   sells (>=2)", b[b.d < 0])
