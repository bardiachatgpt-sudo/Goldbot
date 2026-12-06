"""کاربر ۶ دسامبر: «اوردر بلاک را روی ۱۵ و ۵ دقیقه تست کن» (کتاب SMC کینگ جیمز). طلا ۱۱ ماه، past-only، هر دو طرف.
خرید (فروش آینه): گپ صعودی (find_gap، کندل ۳ = g) → اوردر بلاک = OB
  «c1» = کندل ۱ گپ (آخرین کندل قبل از کندل حرکت)  یا  «bear» = آخرین کندل نزولی از کندل ۱ تا ۴ کندل قبلش.
شرط BOS: بسته شدن بالای آخرین سقف فراکتال ۳-کندلی (قبل از OB و بالاتر از سقف OB) تا ۱۰ کندل بعد از کندل ۳،
قبل از اینکه قیمت به ناحیه برگردد. نقدینگی (برچسب): کف‌های OB و ۳ کندل قبلش زیر آخرین کف فراکتال رفته باشند.
ورود: لیمیت روی سقف OB (edge) یا وسط OB (mid) در اولین برگشت، تا ۴۸ کندل بعد از BOS؛ استاپ = کف OB − ۱ پیپت؛
1R / 2R؛ پر شدن سخت (۱۰ سنت)، خروج روی M1، بعد از اسپرد، بدون Off (sim و line از ote2.py)."""
o2 = open("ote2.py").read(); exec(o2[:o2.index("for tf in (5, 15, 60):")])

def ob_signals(tf, kind, entry):
    x = df.resample(f"{tf}min", label="left", closed="left").agg(agg).dropna()
    off = np.array([session_of(z) == "Off" for z in x.index]); out = []
    for d in (1, -1):
        o, h, l, c = (x.o.values, x.h.values, x.l.values, x.c.values) if d > 0 else (-x.o.values, -x.l.values, -x.h.values, -x.c.values)
        n = len(c); used = set(); fh_last = None; fl_last = None; fhs = []; fls = []
        for g in range(3, n - 1):
            j = g - 1                                        # فراکتال‌هایی که تا کندل g تأیید شده‌اند
            if h[j] > h[j - 1] and h[j] > h[g]: fhs.append(j)
            if l[j] < l[j - 1] and l[j] < l[g]: fls.append(j)
            s, _ = find_gap(o, h, l, c, g)
            if s != 1: continue
            if kind == "c1": ob = g - 2
            else:
                ob = next((k for k in range(g - 2, max(0, g - 7), -1) if c[k] < o[k]), None)
                if ob is None: continue
            if ob in used: continue
            top, bot = h[ob], l[ob]
            if top - bot <= 0: continue
            fh = next((k for k in reversed(fhs) if k + 1 <= ob and h[k] > top), None)
            if fh is None: continue
            b = None
            for k in range(g - 1, min(n, g + 11)):
                if k > g and l[k] <= top: break               # برگشت قبل از BOS
                if c[k] > h[fh]: b = k; break
            if b is None: continue
            used.add(ob)
            fl = next((k for k in reversed(fls) if k + 1 <= ob - 3), None)
            liq = fl is not None and l[max(0, ob - 3):ob + 1].min() < l[fl]
            lvl = top if entry == "edge" else (top + bot) / 2
            for k in range(b + 1, min(n, b + 49)):
                if l[k] <= lvl:
                    if not off[k]: out.append((x.index[k], tf, d, lvl, bot, h[b], liq))
                    break
    return out

for tf in (15, 5):
    for kind in ("c1", "bear"):
        for entry in ("edge", "mid"):
            sig = ob_signals(tf, kind, entry)
            for rr in (1, 2):
                R = sim(sig, True, rr); tag = f"M{tf} OB={kind:4s} {entry:4s} {rr}R"
                line(tag, R); line("   one at a time", one_at_a_time(R))
                if rr == 1: line("   with liquidity sweep", R[R.fvg]); line("   no sweep", R[~R.fvg])
