"""کاربر ۶ دسامبر: «شکست کاذب رنج» — قیمت از رنج بیرون می‌زند و برمی‌گردد داخل → ورود در جهت برگشت.
رنج = جعبه‌ی ATR (مثل range detector که کاربر پسندید)، past-only روی کندل‌های بسته‌شده: از کندل قبلی به عقب تا وقتی
بالاترین سقف − پایین‌ترین کف ≤ ۳×ATR14؛ ≥ ۱۵ کندل؛ ارتفاع ≥ ۱ ATR؛ سقف ۲۰٪ و کف ۲۰٪ هر کدام ≥ ۲ بار لمس؛ ER بسته‌ها ≤ ۰.۳.
شکست کاذب بالا (فروش؛ پایین آینه): کندلی بالای سقف رنج می‌رود؛ تا ۱۰ کندل بعد کندلی داخل رنج بسته می‌شود →
فروش در بسته شدن همان کندل. «wick» = هر بیرون‌زدنی؛ «close» = اول باید یک کندل بیرون بسته شده باشد.
اگر کندلی بیش از ۵۰٪ ارتفاع بیرون بسته شود = شکست واقعی، رنج تمام. یک سیگنال برای هر رنج.
استاپ = دورترین نقطه‌ی بیرون‌زدن + ۱ پیپت؛ تارگت 1R / 2R / وسط رنج / لبه‌ی مقابل؛ خروج روی M1؛ بعد از اسپرد؛ بدون Off."""
import sys
o2 = open("ote2.py").read(); exec(o2[:o2.index("def signals")])

def ranges_signals(tf, mode):
    x = df.resample(f"{tf}min", label="left", closed="left").agg(agg).dropna() if tf > 1 else df
    o, h, l, c = (x[k].values for k in "ohlc"); n = len(c); T = x.index
    off = np.array([session_of(z) == "Off" for z in T])
    tr = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1]); atr = pd.Series(np.r_[h[0]-l[0], tr]).rolling(14).mean().values
    out = []; k = 20
    while k < n - 1:
        a = atr[k - 1]
        if not a > 0: k += 1; continue
        hh, ll, j = h[k - 1], l[k - 1], k - 1
        while j > max(0, k - 150):
            if max(hh, h[j - 1]) - min(ll, l[j - 1]) > 3 * a: break
            j -= 1; hh = max(hh, h[j]); ll = min(ll, l[j])
        L, H = k - j, hh - ll
        if L < 15 or H < a: k += 1; continue
        top, bot = hh, ll
        vt = (h[j:k] >= top - .2 * H).sum(); vb = (l[j:k] <= bot + .2 * H).sum()
        er = abs(c[k - 1] - c[j]) / (np.abs(np.diff(c[j:k])).sum() + 1e-9)
        if vt < 2 or vb < 2 or er > .3: k += 1; continue
        # رنج فعال؛ دنبال شکست کاذب
        st = {1: None, -1: None}; ext = {1: None, -1: None}; cl = {1: False, -1: False}; done = False; i = k
        while i < n and i < k + 300 and not done:
            for s in (1, -1):              # s=1: بیرون‌زدن بالا → فروش
                out_ = h[i] > top if s == 1 else l[i] < bot
                if st[s] is None and out_: st[s] = i; ext[s] = h[i] if s == 1 else l[i]; cl[s] = False
                if st[s] is None: continue
                ext[s] = max(ext[s], h[i]) if s == 1 else min(ext[s], l[i])
                if (c[i] > top + .5 * H) if s == 1 else (c[i] < bot - .5 * H): done = True; break
                inside = c[i] < top if s == 1 else c[i] > bot
                if not inside: cl[s] = True
                if inside and (mode == "wick" or cl[s]):
                    if not off[i]:
                        out.append(dict(t=T[i] + pd.Timedelta(minutes=tf), d=-s, E=c[i], S=ext[s] + s * PP,
                                        mid=(top + bot) / 2, far=bot if s == 1 else top, H=H, poke=abs(ext[s] - (top if s == 1 else bot)) / H))
                    done = True; break
                if i - st[s] >= 10: done = True; break
            i += 1
        k = i + 1
    return out

def run(sig, tgt):
    rows = []
    for g in sig:
        a = mi.searchsorted(g["t"])
        if a >= NM: continue
        d, E, S = g["d"], g["E"], g["S"]; risk = (E - S) * d
        if risk <= 0: continue
        tp = {"1R": E + d * risk, "2R": E + 2 * d * risk, "mid": g["mid"], "far": g["far"]}[tgt]
        rew = (tp - E) * d
        if rew <= 0: continue
        r = None
        for m in range(a, min(NM, a + 3 * 1440)):
            hit_s = ml[m] <= S if d > 0 else mh[m] >= S
            hit_t = mh[m] >= tp if d > 0 else ml[m] <= tp
            if hit_s: r = -1.0; break
            if hit_t: r = rew / risk; break
        if r is None: continue
        rows.append(dict(t=mi[a], d=d, R=r - msp[a] / risk, raw=r, risk=risk, poke=g["poke"]))
    return pd.DataFrame(rows)

def line(name, g):
    if not len(g): print(f"  {name:34s} n=0"); return
    m = g.groupby(g.t.dt.month).R.sum(); s = g.R.std()
    print(f"  {name:34s} n={len(g):5d} ({len(g)/46:5.1f}/wk) win={(g.raw>0).mean()*100:3.0f}% R={g.R.sum():+8.1f} "
          f"avg={g.R.mean():+.3f} t={g.R.mean()/s*np.sqrt(len(g)):5.1f} months+={int((m>0).sum())}/{len(m)} stop$={g.risk.median():.1f}")

for tf in (int(a) for a in sys.argv[1:] or (15, 5, 1)):
    for mode in ("wick", "close"):
        sig = ranges_signals(tf, mode)
        print(f"\n== M{tf} {mode}: {len(sig)} signals")
        for tgt in ("1R", "2R", "mid", "far"):
            R = run(sig, tgt); line(f"target {tgt}", R)
            if tgt == "1R":
                line("   buys", R[R.d > 0]); line("   sells", R[R.d < 0])
                line("   small poke (<25% H)", R[R.poke < .25]); line("   big poke (>=25% H)", R[R.poke >= .25])
