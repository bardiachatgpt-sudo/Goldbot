"""پایان پولبک ۱۵ دقیقه → اولین گپ ۱ دقیقه هم‌جهت → هدف = سطح آخرین خط‌چین (کف کندل مرجع که نقض شد).
استاپ: (الف) سوئینگ ۱ دقیقه (قانون ربات) (ب) نقطه‌ی قرمز ۱۵ دقیقه − ۱ پیپت. همچنین: چند درصد قیمت قبل از شکستن
نقطه‌ی قرمز به خط‌چین می‌رسد."""
exec(open("pbgap.py").read().split("def swing_sl")[0])
def pb_events(h, l, flip):
    """(i تأیید، کف پولبک، سطح خط‌چین، side) — در فضای آینه (side=+1 یعنی صعودی واقعی برای h,l داده‌شده)."""
    out, cmp_i, phase, ext_i, lvl = [], 0, "main", None, None
    for i in range(1, len(h)):
        c = cmp_i
        if h[i] <= h[c] and l[i] >= l[c]: continue
        if phase == "main":
            if l[i] < l[c]: phase, ext_i, lvl = "pb", i, l[c]
        else:
            if l[i] < l[ext_i]: ext_i = i
            elif l[i] > l[c]: out.append((i, l[ext_i], lvl)); phase = "main"
        cmp_i = i
    return out
def swing_sl(i, side, entry):
    for k in range(i - 2, max(i - 1000, 1), -1):
        if side > 0 and L[k] < L[k-1] and L[k] < L[k+1] and L[k] - PP < entry: return L[k] - PP
        if side < 0 and H[k] > H[k-1] and H[k] > H[k+1] and H[k] + PP > entry: return H[k] + PP
    return None
def run_trade(k, e, sl, tp, side):
    if (tp - e) * side <= 0 or (e - sl) * side <= 0: return None
    risk = abs(e - sl)
    for j in range(k, min(k + 1440, n)):
        if (L[j] <= sl) if side > 0 else (H[j] >= sl): return -1.0
        if j > k and ((H[j] >= tp) if side > 0 else (L[j] <= tp)): return abs(tp - e) / risk
    return (C[min(k + 1439, n - 1)] - e) * side / risk
rows = []; reach = []
for side in (1, -1):
    hh, ll = (dh, dl) if side > 0 else (-dl, -dh)
    for i, red, lvl in pb_events(hh, ll, False):
        red, lvl = red * side, lvl * side                # به قیمت واقعی برگردان
        t0 = dclose[i]; a = T.searchsorted(t0)
        # آیا قیمت (از تأیید به بعد) قبل از شکستن نقطه‌ی قرمز به خط‌چین رسید؟
        hit = None
        for j in range(a, min(a + 1440, n)):
            if (L[j] < red) if side > 0 else (H[j] > red): hit = 0; break
            if (H[j] >= lvl) if side > 0 else (L[j] <= lvl): hit = 1; break
        reach.append(dict(T=T[min(a, n-1)], side=side, hit=hit, t60=trend_at(60, T[min(a, n-1)]) * side))
        for i3 in range(a + 2, min(a + 60, n)):
            if T[i3 - 2] < t0: continue
            sd, z = find_gap(O, H, L, C, i3)
            if sd != side: continue
            for k in range(i3 + 1, min(i3 + 31, n)):
                e = L[k-1] - PP if side > 0 else H[k-1] + PP
                if not ((L[k] <= e) if side > 0 else (H[k] >= e)): continue
                s1 = swing_sl(k, side, e); s2 = red - PP * side
                rows.append(dict(T=T[k], side=side, sess=session_of(T[k]), t60=trend_at(60, T[k]) * side, cost_sw=SP[k] / abs(e - s1) if s1 else np.nan,
                                 cost_red=SP[k] / abs(e - s2) if (e - s2) * side > 0 else np.nan,
                                 r_sw=run_trade(k, e, s1, lvl, side) if s1 else None, r_red=run_trade(k, e, s2, lvl, side),
                                 rr_sw=abs(lvl - e) / abs(e - s1) if s1 else np.nan, rr_red=abs(lvl - e) / abs(e - s2) if (e - s2) * side > 0 else np.nan))
                break
            break
rc = pd.DataFrame(reach)
print("reach dashed before red broken:", f"{100*rc.hit.mean():.1f}% of {rc.hit.notna().sum()}", "| H1 WITH", f"{100*rc.hit[rc.t60>0].mean():.1f}%", "| H1 AGAINST", f"{100*rc.hit[rc.t60<0].mean():.1f}%")
g = pd.DataFrame(rows); g = g[g.sess != "Off"]; g["mo"] = g["T"].dt.month; pickle.dump(g, open("pbdash.pkl", "wb"))
for lab, k in (("all", g.side == g.side), ("H1 WITH", g.t60 > 0), ("H1 AGAINST", g.t60 < 0)):
    for sl in ("sw", "red"):
        s = g[k & g[f"r_{sl}"].notna()]; r = s[f"r_{sl}"].astype(float); ra = r - s[f"cost_{sl}"].fillna(0)
        mon = [ra[s.mo == m].sum() for m in range(1, 12)]
        print(f"{lab:10} SL={sl:3}: n={len(s):5} ({len(s)/228:.1f}/day) win {100*(r>0).mean():4.1f}% median RR {s[f'rr_{sl}'].median():.2f} R {r.sum():+7.1f} after spread {ra.sum():+7.1f} avg {ra.mean():+.3f} months+ {sum(x>0 for x in mon)}/11")
