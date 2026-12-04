"""OTE ۱۵ دقیقه: نصف حجم در 1R بسته می‌شود، استاپ بقیه به نقطه‌ی ورود (BE)، تارگت بقیه 2R (یا 3R / سقف لگ). خروج روی M1.
اگر کندل M1 هم 1R و هم استاپ را بزند → ضرر کامل (محافظه‌کارانه). کاربر ۴ دسامبر."""
exec(open("ote2.py").read().split("for tf in (5, 15, 60):")[0])
def sim_partial(sig, strict, rest):
    rows = []
    for t0, tf, d, lvl, L0, H, fvg in sig:
        a = mi.searchsorted(t0); e = a + tf
        o_, h_, l_ = (mo, mh, ml) if d > 0 else (-mo, -ml, -mh)
        f = next((m for m in range(a, min(e, NM)) if l_[m] <= lvl - (0.10 if strict else 0)), None)
        if f is None: continue
        E, S = lvl, L0 - PP; risk = E - S
        if risk <= 0: continue
        tp1 = E + risk; tp2 = (E + rest * risk) if rest != "leg" else max(H, E + 1.0001 * risk)
        r, x_, stage = None, None, 0
        if l_[f] <= S: r, x_ = -1.0, f
        else:
            for m in range(f + 1, min(NM, f + 4 * 1440)):
                if stage == 0:
                    if l_[m] <= S: r, x_ = -1.0, m; break
                    if h_[m] >= tp1:
                        stage = 1
                        if h_[m] >= tp2: r, x_ = .5 + .5 * (tp2 - E) / risk, m; break
                        continue
                else:
                    if l_[m] <= E: r, x_ = .5, m; break                       # بقیه در BE
                    if h_[m] >= tp2: r, x_ = .5 + .5 * (tp2 - E) / risk, m; break
        if r is None: continue
        rows.append(dict(t=mi[f], tx=mi[x_], d=d, fvg=fvg, R=r - msp[f] / risk, raw=r, risk=risk))
    return pd.DataFrame(rows).sort_values("t")
sig = signals(15); print(f"M15 signals {len(sig)}")
for rest in (2, 3, "leg"):
    for strict in (False, True):
        R = sim_partial(sig, strict, rest); tag = f"half@1R + rest@{rest}{'R' if rest!='leg' else ' high'} {'strict' if strict else 'touch'}"
        line(tag + " · all", R); line(tag + " · one at a time", one_at_a_time(R))
        if rest == 2 and strict:
            print("   outcomes: full loss {:.0f}% · half + BE {:.0f}% · full win {:.0f}%".format(
                (R.raw < 0).mean() * 100, (R.raw == .5).mean() * 100, (R.raw > .5).mean() * 100))
            eq = one_at_a_time(R).R.cumsum(); print("   max drawdown (one at a time):", round(float((eq.cummax() - eq).max()), 1), "R")
for rr in (1, 2):
    R = one_at_a_time(sim(sig, True, rr)); eq = R.R.cumsum()
    print(f"   compare {rr}R strict one-at-a-time: max drawdown {float((eq.cummax()-eq).max()):.1f}R")
