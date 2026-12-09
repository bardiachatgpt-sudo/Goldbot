"""کاربر ۹ دسامبر: ساختار روی تایم انتخابی (HTF) فقط جهت می‌دهد، ورود = گپ ۱ دقیقه‌ی ربات.
روند (مثلاً نزولی = «سل») → اولین اینداسمنت روند گرفته شد (شدو) → «صبر» (Valid = اکستریم فاز اصلی، با شدو جابه‌جا) →
  (الف) بدنه پشت Valid → همان جهت ادامه («سل»)، (ب) کف بالاتر از Valid ساخته شد (پایان پولبک اصلاح، تأیید با کف
  بالاتر) → جهت عوض («بای»، شروع روند جدید = Valid). CHoCH قدیمی (بدنه پشت شروع روند) هم جهت را عوض می‌کند.
گپ‌های M1 (قانون ربات: ورود ۱ پیپت فراتر از کندل قبلی ظرف ۳۰ کندل، استاپ سوینگ M1، 1R/2R، بعد از اسپرد، بدون Off)."""
import os
exec(open("struct_mtf.py").read().split("# ---------------- HTF: پنجره‌های اصلاح")[0])
from bot.gap import find_gap
X = bars(HTF); XT = X.index; n = len(X)
ev = []; side, pos = 1, int(np.argmin(X.l.values[:20])); guard = 0
ev.append((pos, side, "trend")); stats = {"BOS": 0, "HL": 0, "CHoCH": 0, "CHoCH_wait": 0}
while pos < n - 5:
    o, h, l, c = co(X, side)
    last, cmp, ph, ext, b, flip = None, pos, "main", None, None, None
    for i in range(pos + 1, n):
        if i > guard and last is None and c[i] < l[pos]: flip = i; break
        if i > guard and last is not None and l[i] < l[last]: b = i; break
        if h[i] <= h[cmp] and l[i] >= l[cmp]: cmp = i; continue
        if ph == "main":
            if l[i] < l[cmp]: ph, ext = "pb", i
        else:
            if l[i] < l[ext]: ext = i
            elif l[i] > l[cmp]: last = ext; ph = "main"
        cmp = i
    if flip is not None:
        top = pos + int(np.argmax(h[pos:flip + 1])); side = -side; pos = top; guard = flip
        ev.append((flip, side, "trend")); stats["CHoCH"] += 1; continue
    if b is None: break
    ev.append((b, side, "wait"))
    vb = pos + int(np.argmax(h[pos:b + 1])); lev = h[vb]
    cmp, ph, ext = vb, "main", None; res = None
    for k in range(vb + 1, n):
        if k > b:
            if c[k] > lev: res = ("BOS", k); break
            if c[k] < l[pos]: res = ("CHoCH_wait", k); break
            if h[k] > lev: lev = h[k]; vb = k; cmp, ph = k, "main"; continue
        if h[k] <= h[cmp] and l[k] >= l[cmp]: cmp = k; continue
        if ph == "main":
            if h[k] > h[cmp]: ph, ext = "pb", k
        else:
            if h[k] > h[ext]: ext = k
            elif h[k] < h[cmp]:
                ph = "main"
                if k > b: res = ("HL", k); cmp = k; break
        cmp = k
    if res is None: break
    how, k = res; stats[how] += 1
    if how == "BOS":
        pos = vb + int(np.argmin(l[vb:k + 1])); guard = k; ev.append((k, side, "trend"))
    else:
        side = -side; pos = vb; guard = k; ev.append((k, side, "trend"))
print(f"HTF M{HTF}: {stats}")
bias = np.zeros(n, int); st = np.array([""] * n, dtype=object); evd = {k: (s_, p_) for k, s_, p_ in ev}; cur = (0, "")
for k in range(n):
    if k in evd: cur = evd[k]
    bias[k], st[k] = cur
known_t = XT + pd.Timedelta(minutes=HTF)
idx = known_t.searchsorted(mi, side="right") - 1
m_b = np.where(idx >= 0, bias[np.clip(idx, 0, n - 1)], 0); m_s = np.where(idx >= 0, st[np.clip(idx, 0, n - 1)], "")
sh = pd.Series(m_s); print("time share:", (sh.value_counts(normalize=True) * 100).round(0).to_dict())

def gap_trade(d, i):
    h_, l_ = (mh, ml) if d > 0 else (-ml, -mh)
    for k in range(i + 1, min(NM, i + 31)):
        if l_[k] <= l_[k - 1] - PP:
            E = l_[k - 1] - PP
            jj = next((j for j in range(k - 2, max(2, k - 1000), -1) if l_[j] < l_[j - 1] and l_[j] < l_[j + 1] and l_[j] < E), None)
            if jj is None or offm[k]: return None
            return k, E, l_[jj] - PP
    return None
def run(k, d, E, S, tp):
    h_, l_ = (mh, ml) if d > 0 else (-ml, -mh)
    if l_[k] <= S: return -1.0
    for m in range(k + 1, min(NM, k + 1440)):
        if l_[m] <= S: return -1.0
        if h_[m] >= tp: return (tp - E) / (E - S)
    return None
rows = []
for d in (1, -1):
    o_, h_, l_, c_ = (mo, mh, ml, mc) if d > 0 else (-mo, -ml, -mh, -mc); prev = 0
    for i in range(3, NM - 2):
        s, _ = find_gap(o_, h_, l_, c_, i)
        if s != 1: prev = 0; continue
        if prev: continue
        prev = 1
        if m_b[i] == 0: continue
        cat = "WAIT (no trade)" if m_s[i] == "wait" else ("WITH bias" if m_b[i] == d else "AGAINST bias")
        tr = gap_trade(d, i)
        if tr is None: continue
        k, E, S = tr; risk = E - S
        if risk <= 0: continue
        for rr in (1, 2):
            r = run(k, d, E, S, E + rr * risk)
            if r is not None: rows.append(dict(cat=cat, rr=rr, R=r - msp[k] / risk, raw=r, mon=mi[k].month, risk=risk, d=d))
R = pd.DataFrame(rows)
for rr in (1, 2):
    print(f"== {rr}R")
    q = R[R.rr == rr]
    for name, g in list(q.groupby("cat")) + [("ALL gaps", q)]:
        m = g.groupby("mon").R.sum(); s = g.R.std()
        print(f"  {name:16s} n={len(g):6d} ({len(g)/46:5.0f}/wk) win={(g.raw>0).mean()*100:3.0f}% R={g.R.sum():+8.1f} "
              f"avg={g.R.mean():+.3f} raw={g.raw.sum():+7.0f} months+={int((m>0).sum())}/{len(m)}")
