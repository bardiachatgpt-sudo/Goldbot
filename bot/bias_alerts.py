"""🧭 سیگنال گپ ۱ دقیقه با جهت ساختار ۵ دقیقه (کاربر، ۱۱ دسامبر: «با شرط اینکه ساختار ۵ دقیقه روشن باشد، هر سیگنالی
در یک دقیقه می‌بینی عکس بگیر و بگذار توی ربات؛ استاپ و تارگت روی عکس؛ باند ساختار ۵ دقیقه هم از چه قیمتی تا چه قیمتی»).

همان منطق اکسپرت GoldbotGapEA v2.10 با ساختار M5 و تریگر M1:
- جهت = engine.engine_state (موتور ساختار کاربر، ۱۴ دسامبر) روی کندل‌های M5 بسته‌شده (BUY / SELL / WAIT). در WAIT هیچ گپی؛ گپ خلاف جهت هم نه.
- گپ = gap.find_gap روی M1 (گپ‌های زنجیره‌ای پشت گپ اول نه؛ گپ تازه جای گپ منتظر را می‌گیرد).
- ورود: از بعد از کندل ۳، اولین کندلی (ظرف ۳۰ کندل) که ۱ پیپت از سقف کندل قبلی بالاتر برود (فروش) / از کفش پایین‌تر
  (خرید) → ورود = آن سطح. کندل در حال تشکیل هم بررسی می‌شود (هر ۱۵ ثانیه).
- SL = نزدیک‌ترین سوینگ M1 پشت ورود ± ۱ پیپت (قانون اکسپرت SL_SWING)، TP = ۱:۱.
- جهت دوباره در لحظه‌ی ورود چک می‌شود. سشن Off: سیگنال نه.
بک‌تست (research/bias_gap.py): ساختار M5 + گپ M1 بعد از اسپرد منفی بود — کاربر می‌داند.
"""
import io

import numpy as np
import pandas as pd

from .engine import bias_name, engine_state
from . import engine2

ENGINE2 = True        # کاربر، ۲۳ دسامبر: شکست ۵ دقیقه → WAIT → تأیید ۱ دقیقه (سقف / کف وسط / کانال)
from .config import TEHRAN, session_of
from .gap import _r, find_gap, pip

# سشن‌ها به ساعت تهران (کاربر، ۱۱ دسامبر: «ساعت را دستی وارد کنم، به ساعت ایران»). پیش‌فرض = زمستان (تهران UTC+3:30).
DEFAULT_SESSIONS = {"London": "11:30-20:30", "New York": "16:30-01:30", "US stocks": "18:00-00:30"}
SESSION_COLORS = {"London": "#2563EB", "New York": "#EA580C", "US stocks": "#7C3AED"}


def parse_hours(txt):
    """'11:30-20:30' → ((11, 30), (20, 30)) یا None."""
    try:
        a, b = txt.replace(" ", "").split("-")
        f = lambda x: tuple(int(v) for v in x.split(":"))
        (h1, m1), (h2, m2) = f(a), f(b)
        if 0 <= h1 < 24 and 0 <= h2 < 24 and 0 <= m1 < 60 and 0 <= m2 < 60:
            return (h1, m1), (h2, m2)
    except Exception:
        pass
    return None


def session_marks(index, sessions):
    """زمان باز و بسته شدن هر سشن که داخل بازه‌ی index است: [(x, نام، "open"/"close")]."""
    if index is None or not len(index):
        return []
    t0, t1 = index[0], index[-1]
    step = (index[1] - index[0]) if len(index) > 1 else pd.Timedelta(minutes=1)
    out = []
    days = pd.date_range((t0 - pd.Timedelta(days=1)).tz_convert(TEHRAN).normalize(),
                         (t1 + pd.Timedelta(days=1)).tz_convert(TEHRAN).normalize(), freq="D")
    for name, hours in (sessions or DEFAULT_SESSIONS).items():
        hm = parse_hours(hours)
        if not hm:
            continue
        for d in days:
            for (hh, mm), what in zip(hm, ("open", "close")):
                ts = (d + pd.Timedelta(hours=hh, minutes=mm)).tz_convert("UTC")
                if t0 <= ts <= t1 + step:
                    out.append((index.searchsorted(ts) - 0.5, name, what))
    return out


def draw_sessions(ax, index, sessions, ytop):
    for x, name, what in session_marks(index, sessions):
        col = SESSION_COLORS.get(name, "#6B7280")
        ax.axvline(x, color=col, lw=1.3, ls=":" if what == "close" else "-", alpha=0.8, zorder=3)
        ax.text(x + 0.3, ytop, f"{name} {what}", color=col, fontsize=8.5, fontweight="bold", va="top", ha="left",
                rotation=90, zorder=9)

CHANGE_BG = "#FFF8DC"            # کرمی لیمویی شیری — عکس «ساختار دارد عوض می‌شود» (کاربر، ۱۶ دسامبر)
BG = "#E8F2FD"                   # آبی کم‌رنگ (کاربر، ۱۱ دسامبر: «جذاب‌تر»)
MAX_WAIT = 30                    # کندل‌های بعد از کندل ۳ برای ورود
PICTURE_BARS = 70
SKIP_CHAINS = False              # کاربر ۱۵ دسامبر: «هرچی توی مسیر هست بده» → گپ زنجیره‌ای هم گپ تازه است
SL_PICS = True                   # کاربر ۱۷ دسامبر: استاپ‌ها هم عکس می‌شوند (با ۵ دقیقه‌ی کوچک)


NAMES = {"XAUUSD": "GOLD", "US30": "DOW JONES", "NAS100": "NASDAQ", "BTCUSD": "BITCOIN"}   # کپشن (کاربر، ۱۴ دسامبر: «گلد سل یا بای»)


def with_rr(g, rr):
    """همان سیگنال با TP = rr × ریسک (کاربر، ۱۴ دسامبر: ریسک به ریوارد هر چت، اعشاری هم)."""
    s = g["side"]
    return dict(g, rr=rr, tp=_r(g["entry"] + rr * g["risk"] if s > 0 else g["entry"] - rr * g["risk"]))


def rr_txt(rr):
    return f"1:{rr:g}"


def in_windows(t, windows):
    """t داخل یکی از بازه‌های ساعت تهران؟ windows = ['15:30-17:30', …] (از نیمه‌شب هم می‌تواند رد شود)."""
    loc = t.tz_convert(TEHRAN)
    m = loc.hour * 60 + loc.minute
    for w in windows:
        hm = parse_hours(w)
        if not hm:
            continue
        a, b = hm[0][0] * 60 + hm[0][1], hm[1][0] * 60 + hm[1][1]
        if (a <= m < b) if a < b else (m >= a or m < b):
            return True
    return False


TFS = {"M1": 1, "M5": 5, "M15": 15, "M30": 30, "H1": 60, "H4": 240}


def tf_name(m):
    return next((k for k, v in TFS.items() if v == m), f"{m}m")


class BiasGapWatch:
    def __init__(self, sym="XAUUSD", sessions=True, htf=5, ltf=1, close_only=False):
        self.close_only = close_only             # کاربر، ۱۱ دسامبر: /close on = اینداسمنت و Valid فقط با کلوز
        self.htf, self.ltf = htf, ltf            # دقیقه: تایم ساختار / تایم تریگر (کاربر، ۱۱ دسامبر: /tf برای هر چت)
        self.H, self.L = tf_name(htf), tf_name(ltf)
        self.sym, self.sessions = sym, sessions
        self.pp = pip(sym)
        self.last_closed = None
        self.last = None             # آخرین گپ (زنجیره)
        self.pend = None             # گپ منتظر ورود
        self.m1 = None               # تاریخچه‌ی کندل‌های بسته‌ی ۱ دقیقه (برای شکست فیک ظرف ۵ دقیقه، کاربر ۱۴ دسامبر)
        self.open = []               # سیگنال‌های واردشده، منتظر TP یا SL (کاربر، ۱۲ دسامبر: «تیپی خورد → عکس»)

    def _fmt(self, x):
        return f"{x:.2f}"

    def timeline(self, m5):
        """قانون‌های تازه‌ی کاربر (۲۳ دسامبر، bot/engine2.py): تغییرهای جهت روی M5 + تأیید ۱ دقیقه. یک بار برای هر
        داده (کش)، بعد جهت هر لحظه با جستجو."""
        m1 = self.m1
        key = (len(m5), m5.index[-1], len(m1), m1.index[-1])
        if getattr(self, "_e2", None) is None or self._e2[0] != key:
            ev, first = engine2.run(m5, m1, self.htf)
            self._e2 = (key, ev, first)
        return self._e2[1], self._e2[2]

    def state_at(self, m5, t):
        if ENGINE2 and m5 is not None and len(m5) and self.m1 is not None and len(self.m1):
            ev, first = self.timeline(m5)
            b = engine2.bias_at(ev, first, t)
            return {"bias": b, "side": b, "engine2": True}
        return self.state_old(m5, t)

    def state_old(self, m5, t):
        """موتور ساختار کاربر (engine.py) روی کندل‌های ساختار که تا زمان t بسته شده بودند (۱۰۰۰ تای آخر)."""
        if m5 is None or not len(m5):
            return None
        w = m5[m5.index + pd.Timedelta(minutes=self.htf) <= t].tail(1000)
        if len(w) < 50:
            return None
        cmax = cmin = partial = None
        m1 = self.m1
        if m1 is not None and len(m1):
            mm = m1[(m1.index + pd.Timedelta(minutes=1) <= t) & (m1.index >= w.index[0])]
            if len(mm):
                k = w.index.searchsorted(mm.index, side="right") - 1
                cl = mm["Close"].values.astype(float)
                ins = mm.index < w.index[k] + pd.Timedelta(minutes=self.htf)
                cmax, cmin = np.full(len(w), np.nan), np.full(len(w), np.nan)
                if ins.any():
                    gs = pd.Series(cl[ins]).groupby(k[ins])
                    mx, mn = gs.max(), gs.min()
                    cmax[mx.index.values], cmin[mn.index.values] = mx.values, mn.values
                part = mm.index >= w.index[-1] + pd.Timedelta(minutes=self.htf)   # کندل ساختار در حال تشکیل
                if part.any():
                    partial = (float(cl[part].max()), float(cl[part].min()))
        st = engine_state(w["High"].values, w["Low"].values, w["Close"].values, cmax, cmin, partial)
        if st:                                           # اندیس‌ها → زمان کندل ساختار (برای کشیدن روی تایم پایین)
            for k in ("start", "B", "A", "C"):
                if st.get(k) and st[k][0] is not None:
                    st[k + "_t"] = w.index[st[k][0]]
            st["at_t"], st["last_t"] = w.index[st["at"]], w.index[-1]
            if st["events"] and st["events"][-1][1] == st["at"]:
                kind, i, lev, d = st["events"][-1]     # سطح شکسته‌شده → کندل سوینگ با همان قیمت (برای خط‌چین)
                col = w["High"].values if d > 0 else w["Low"].values
                k = [j for j in range(i) if abs(col[j] - lev) < 1e-9]
                st["ev"] = (kind, w.index[k[-1]] if k else None, lev, d)
        return st

    def _swing(self, h, l, k, side, E):
        """نزدیک‌ترین سوینگ پشت ورود؛ k = کندل ورود (همسایه‌ی راست سوینگ باید بسته باشد → از k−2)."""
        x = l if side > 0 else -h
        e = E if side > 0 else -E
        for j in range(k - 2, max(0, k - 1000), -1):
            if x[j] < x[j - 1] and x[j] < x[j + 1] and x[j] < e:
                return _r(l[j] - self.pp) if side > 0 else _r(h[j] + self.pp), j
        return None, None

    def poll(self, df, m5):
        """df: کندل‌های M1 با کندل در حال تشکیل در ردیف آخر. خروجی: فهرست سیگنال‌های ورود."""
        if df is None or len(df) < 40:
            return []
        o, h, l, c = (df[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
        t = df.index
        nc = len(df) - 1                                 # کندل‌های بسته = 0 … nc−1، nc = در حال تشکیل
        if self.last_closed is None:
            self.last_closed = t[nc - 1]
            return []
        out = []
        new = [i for i in range(nc) if t[i] > self.last_closed]
        for i in new:                                    # کندل‌های تازه بسته‌شده، به ترتیب
            ev = self.step(df, o, h, l, c, t, i, m5)
            if ev:
                out.append(ev)
        if new:
            self.last_closed = t[nc - 1]
        ev = self._trigger(df, o, h, l, c, t, nc, m5)    # کندل در حال تشکیل
        if ev:
            out.append(ev)
        return out

    def step(self, df, o, h, l, c, t, i, m5, live=True):
        """یک کندل بسته‌شده: اول ورود گپ منتظر، بعد گپ تازه (زنده و بازپخش استیتمنت هر دو همین را صدا می‌زنند)."""
        ev = self._trigger(df, o, h, l, c, t, i, m5, live)
        side, zone = find_gap(o, h, l, c, i)
        if not side:
            return ev
        p = self.last
        if SKIP_CHAINS and p is not None and p["side"] == side and t[i - 2] <= p["chain"]:
            p["chain"] = t[i]
            return ev
        self.last = {"side": side, "chain": t[i]}
        st = self.state_at(m5, t[i] + pd.Timedelta(minutes=self.ltf))
        if not st or st["bias"] != side:                 # WAIT یا خلاف جهت: نادیده (جای گپ منتظر را هم نمی‌گیرد، مثل اکسپرت)
            return ev
        self.pend = {"side": side, "t1": t[i - 2], "t3": t[i], "gap_hi": zone[0], "gap_lo": zone[1]}
        return ev

    def _trigger(self, df, o, h, l, c, t, k, m5, live=True):
        p = self.pend
        if p is None or t[k] <= p["t3"]:
            return None
        i3 = t.get_loc(p["t3"])
        if k - i3 > MAX_WAIT:
            self.pend = None
            return None
        s = p["side"]
        E = _r(l[k - 1] - self.pp) if s > 0 else _r(h[k - 1] + self.pp)
        hit = l[k] <= E if s > 0 else h[k] >= E
        if not hit:
            return None
        self.pend = None
        sess = session_of(t[k]) if self.sessions else "Weekend"   # Off را چت‌ها تصمیم می‌گیرند (ساعت دستی → Off هم مجاز)
        st = self.state_at(m5, pd.Timestamp.now(tz="UTC") if live and k == len(t) - 1 else t[k])
        if not st or st["bias"] != s:
            return None
        sl, j = self._swing(h, l, k, s, E)
        if sl is None:
            return None
        risk = abs(E - sl)
        tp = _r(E + risk if s > 0 else E - risk)
        w = df.iloc[max(0, k + 1 - PICTURE_BARS):k + 1] if live else None
        g = dict(p, entry=E, sl=sl, tp=tp, risk=risk, sl_t=t[j], t_entry=t[k], session=sess, st=st, window=w,
                 rrs=set(), done=set())
        if live:
            self.open.append(g)
        return g

    def exits(self, df):
        """معامله‌های باز، برای هر ریسک به ریوارد که چت‌ها گرفته‌اند (g["rrs"]): اولین کندل بعد از کندل ورود که به TP یا
        SL رسید. فقط TP خبر داده می‌شود (عکس «TP touched»)؛ کندلی که هر دو را زد = SL. کندل در حال تشکیل هم چک می‌شود."""
        if df is None or not len(df) or not self.open:
            return []
        h, l = df["High"].values.astype(float), df["Low"].values.astype(float)
        t = df.index
        out, keep = [], []
        for g in self.open:
            s = g["side"]
            after = np.where(t > g["t_entry"])[0]
            for rr in sorted(g["rrs"] - g["done"]):
                tp = with_rr(g, rr)["tp"]
                for j in after:
                    sl_hit = l[j] <= g["sl"] if s > 0 else h[j] >= g["sl"]
                    tp_hit = h[j] >= tp if s > 0 else l[j] <= tp
                    if sl_hit or tp_hit:
                        g["done"].add(rr)
                        if SL_PICS or not sl_hit:                # کاربر ۱۷ دسامبر: استاپ‌ها هم عکس (با ۵ دقیقه‌ی کوچک)
                            ie = int(np.searchsorted(t, g["t_entry"]))
                            a = max(0, min(ie - 10, j + 1 - PICTURE_BARS))
                            out.append(dict(with_rr(g, rr), hit_t=t[j], window=df.iloc[a:j + 1],
                                            kind="sl" if sl_hit else "tp", full=df.iloc[:j + 1]))
                        break
            if g["rrs"] - g["done"] and t[-1] - g["t_entry"] < pd.Timedelta(hours=12):
                keep.append(g)
        self.open = keep
        return out

    def tp_caption(self, g):
        """کاربر، ۱۴ دسامبر: فقط نماد، جهت، ساعت تهران (بدون قیمت)."""
        if g.get("kind") == "sl":
            return (f"{NAMES.get(self.sym, self.sym)} {'BUY' if g['side'] > 0 else 'SELL'} ❌ SL hit {rr_txt(g.get('rr', 1))}\n"
                    f"({g['hit_t'].tz_convert(TEHRAN):%H:%M} Tehran)")
        return (f"{NAMES.get(self.sym, self.sym)} {'BUY' if g['side'] > 0 else 'SELL'} ✅ TP touched {rr_txt(g.get('rr', 1))}\n"
                f"({g['hit_t'].tz_convert(TEHRAN):%H:%M} Tehran)")

    # ------------------------------------------------------------ پیام و عکس
    def caption(self, g):
        """کاربر، ۱۴ دسامبر: «کپشن فقط بنویسه گلد سل یا بای و تایم به وقت تهران»."""
        return (f"{NAMES.get(self.sym, self.sym)} {'BUY' if g['side'] > 0 else 'SELL'}\n"
                f"({g['t_entry'].tz_convert(TEHRAN):%H:%M} Tehran)")

    def picture(self, g, sessions=None, pdf=None):
        """PNG bytes; با pdf (PdfPages) همان شکل یک صفحه‌ی PDF می‌شود و None برمی‌گردد (📄 PDF معامله‌ها)."""
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.patches as patches
        import matplotlib.pyplot as plt
        w, s, st = g["window"], g["side"], g["st"]
        o, h, l, c = (w[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
        n = len(w)
        lo = min(l.min(), g["sl"], g["tp"])
        hi = max(h.max(), g["sl"], g["tp"])
        span = hi - lo or 1.0
        # کاربر، ۱۴ دسامبر: «هیچی جز اس‌ال و تی‌پی روی نمودار نباشد» → بدون باند، A/B/C، سشن و جعبه‌ی گپ
        pad = (hi - lo) * 0.06 or 1.0
        fig, ax = plt.subplots(figsize=(12, 7), dpi=100)
        fig.patch.set_facecolor(BG)
        ax.set_facecolor(BG)
        y0, y1 = lo - pad, hi + pad * 2.5
        if g.get("kind") == "sl":                        # جای ۵ دقیقه‌ی کوچک بالای نمودار
            y1 = hi + span * 0.75
        for i in range(n):
            up = c[i] >= o[i]
            ax.vlines(i, l[i], h[i], color="black", lw=1, zorder=5)
            ax.add_patch(patches.Rectangle((i - 0.33, min(o[i], c[i])), 0.66, max(abs(c[i] - o[i]), 1e-6),
                                           facecolor="white" if up else "black", edgecolor="black", lw=0.9, zorder=5))
        a = max(w.index.searchsorted(g["sl_t"]) - 0.4, -0.5)
        hit = g.get("hit_t")
        ke = int(w.index.get_indexer([g["t_entry"]])[0]) if hit is not None else n - 1
        ke = n - 1 if ke < 0 else ke
        # جعبه‌ی ریسک / ریوارد مثل ابزار Long/Short تریدینگ‌ویو (کاربر، ۱۱ دسامبر): سبز تا TP، قرمز تا SL
        # از خودِ نقطه‌ی ورود به جلو (کاربر، ۱۲ دسامبر)؛ عکس ورود: رو به آینده، عکس TP: تا کندلی که TP را زد
        xr = n - 0.5 if hit is not None else n + 7
        ax.add_patch(patches.Rectangle((ke, min(g["entry"], g["tp"])), xr - ke, abs(g["tp"] - g["entry"]),
                                       facecolor="#22C55E", alpha=0.28, edgecolor="#16A34A", lw=1, zorder=4))
        ax.add_patch(patches.Rectangle((ke, min(g["entry"], g["sl"])), xr - ke, abs(g["sl"] - g["entry"]),
                                       facecolor="#EF4444", alpha=0.28, edgecolor="#DC2626", lw=1, zorder=4))
        for v, col, txt in ((g["sl"], "#DC2626", "SL"), (g["entry"], "#2563EB", "Entry"), (g["tp"], "#16A34A", "TP")):
            ax.hlines(v, ke, xr, color=col, lw=2, zorder=7)
            ax.text(xr + 0.6, v, f"{txt} {self._fmt(v)}", color=col, fontsize=10.5, fontweight="bold", ha="left",
                    va="center", zorder=8, bbox=dict(facecolor=BG, edgecolor="none", pad=1.5))
        ax.plot(ke, g["entry"], "^" if s > 0 else "v", ms=8, color="#2563EB", zorder=9)
        slp = g.get("kind") == "sl"
        if hit is not None and slp:                      # استاپ خورد (کاربر، ۱۷ دسامبر)
            ax.plot(n - 1, g["sl"], "o", ms=11, color="#DC2626", markeredgecolor="white", zorder=10)
            ax.text(n - 1 - max(1.5, n * 0.015), g["sl"], "SL hit ✗", color="#B91C1C", fontsize=12, fontweight="bold",
                    ha="right", va="top" if s > 0 else "bottom", zorder=10,
                    bbox=dict(facecolor=BG, edgecolor="#DC2626", pad=2.5))
            self._m5_inset(ax, g)
        elif hit is not None:                            # TP خورد (کاربر، ۱۲ دسامبر)
            ax.plot(n - 1, g["tp"], "o", ms=11, color="#16A34A", markeredgecolor="white", zorder=10)
            ax.text(n - 1 - max(1.5, n * 0.015), g["tp"], "TP touched ✓", color="#15803D", fontsize=12, fontweight="bold",
                    ha="right", va="bottom" if s > 0 else "top", zorder=10,
                    bbox=dict(facecolor=BG, edgecolor="#16A34A", pad=2.5))
        step = max(1, n // 9)
        ax.set_xticks(range(0, n, step))
        ax.set_xticklabels([d.strftime("%H:%M") for d in w.index.tz_convert(TEHRAN)[::step]], fontsize=9)
        ax.set_xlim(-1, max(n + 11, xr + 10, n * 1.13))
        ax.set_ylim(y0, y1)
        ax.grid(color="#D6E3F2")
        for sp in ax.spines.values():
            sp.set_color("#A9CDF3")
        head = (f"SL hit {rr_txt(g.get('rr', 1))} · " if hit is not None and g.get("kind") == "sl" else
                f"TP touched {rr_txt(g.get('rr', 1))} · " if hit is not None else
                f"RR {rr_txt(g.get('rr', 1))} · ")
        if g.get("num"):
            head = f"{g['num']} · {head}"
        ax.set_title(f"{head}{self.sym} {self.L} · {'BUY' if s > 0 else 'SELL'} · "
                     f"{(hit if hit is not None else g['t_entry']).tz_convert(TEHRAN):%a %d %b %H:%M} Tehran",
                     loc="left", fontweight="bold")
        plt.tight_layout()
        if pdf is not None:
            pdf.savefig(fig, facecolor=BG)
            plt.close(fig)
            return None
        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor=BG)
        plt.close(fig)
        return buf.getvalue()

    def _m5_inset(self, ax, g, bars=15):
        """کاربر ۱۷ دسامبر: در عکس استاپ، ۵ دقیقه‌ی کوچک (۱۵ کندل آخر تا کندل استاپ) با ورود / استاپ و بازه‌ی معامله."""
        import matplotlib.patches as patches
        full = g.get("full")
        if full is None or not len(full):
            return
        agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
        m = full.resample(f"{self.htf}min").agg(agg).dropna().tail(bars)
        if len(m) < 3:
            return
        o, h, l, c = (m[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
        n = len(m)
        ia = ax.inset_axes([0.015, 0.64, 0.30, 0.34], zorder=20)
        ia.set_facecolor("white")
        P = pd.Timedelta(minutes=self.htf)
        x0 = m.index.searchsorted(g["t_entry"] - P + pd.Timedelta(seconds=1))
        ia.axvspan(x0 - 0.5, n - 0.5, color="#FDE68A", alpha=0.5, zorder=1)   # بازه‌ی معامله
        for i in range(n):
            up = c[i] >= o[i]
            ia.vlines(i, l[i], h[i], color="black", lw=0.8, zorder=5)
            ia.add_patch(patches.Rectangle((i - 0.33, min(o[i], c[i])), 0.66, max(abs(c[i] - o[i]), 1e-6),
                                           facecolor="white" if up else "black", edgecolor="black", lw=0.7, zorder=5))
        ia.axhline(g["entry"], color="#2563EB", lw=1, zorder=6)
        ia.axhline(g["sl"], color="#DC2626", lw=1, zorder=6)
        lo, hi = min(l.min(), g["sl"], g["entry"]), max(h.max(), g["sl"], g["entry"])
        pd_ = (hi - lo) * 0.08 or 0.5
        ia.set_ylim(lo - pd_, hi + pd_)
        ia.set_xlim(-0.8, n - 0.2)
        ia.set_xticks([0, n - 1])
        ia.set_xticklabels([t.strftime("%H:%M") for t in m.index[[0, -1]].tz_convert(TEHRAN)], fontsize=7)
        ia.tick_params(axis="y", labelsize=7)
        ia.set_title(f"{self.H} · last {n} candles", fontsize=8, loc="left", pad=2)
        for sp in ia.spines.values():
            sp.set_color("#6B7280")

    # ------------------------------------------------------------ عکس ۵ دقیقه در BOS / CHoCH (کاربر، ۱۱ دسامبر)
    def _bucket(self, w, t0):
        """اندیس کندل‌های تایم پایین که داخل کندل ساختارِ شروع‌شده در t0 هستند (خالی اگر بیرون از عکس)."""
        idx = w.index
        return np.where((idx >= t0) & (idx < t0 + pd.Timedelta(minutes=self.htf)))[0]

    def _draw_struct_points(self, ax, w, st, h, l, n, y0, y1, pad):
        """موتور ساختار کاربر (۱۴ دسامبر): نقطه‌ی A (خطی که کلوز ساختار باید از آن رد شود) و در WAIT سطح C
        (شکستش = BOS خلاف روند). بیرون از عکس فقط برچسب با فلش."""
        def label(v, txt, col, x=0.0):
            if min(abs(v - st["lo"]), abs(v - st["hi"])) < (y1 - y0) * 0.03:
                x = max(x, n * 0.4)
            if y0 <= v <= y1:
                ax.text(x, v, txt, fontsize=9.5, color=col, fontweight="bold", va="bottom", zorder=9,
                        bbox=dict(facecolor=BG, edgecolor="none", pad=1))
            else:
                up = v > y1
                ax.text(n * 0.35, y1 - pad * 0.3 if up else y0 + pad * 0.3, f"{'▲' if up else '▼'} {txt}", fontsize=9.5,
                        color=col, fontweight="bold", va="top" if up else "bottom", zorder=9)

        up = st["side"] > 0
        if st.get("A"):
            v = st["A"][1] if up else st["A"][2]          # صعودی: کف A ، نزولی: سقف A
            b = self._bucket(w, st["A_t"]) if st.get("A_t") is not None else []
            x0 = b[0] - 0.5 if len(b) else -1
            if len(b):
                ax.axvspan(b[0] - 0.5, b[-1] + 0.5, color="#111827", alpha=0.08, zorder=1)
            if y0 <= v <= y1:
                ax.hlines(v, x0, n + 19, color="#111827", lw=1.6, zorder=3)
            label(v, f"{self.H} A {'(last higher low)' if up else '(last lower high)'} {self._fmt(v)}", "#111827",
                  max(x0, 0))
        if st.get("C"):
            v = st["C"][1]
            col = "#7C3AED"
            if y0 <= v <= y1:
                ax.hlines(v, -1, n + 19, color=col, lw=1.5, ls="--", zorder=3)
            label(v, f"{self.H} C {self._fmt(v)} · close beyond = BOS {'down' if up else 'up'}", col, n * 0.05)

    def m5_events(self, m5):
        """BOS / CHoCH تازه روی M5 (فقط آن‌ها؛ هر بار عکس نمی‌خواهد). خروجی: [(event, state)]."""
        if m5 is None or len(m5) < 50:
            return []
        st = engine_state(m5["High"].values, m5["Low"].values, m5["Close"].values)
        if not st:
            return []
        evs = [(k, m5.index[i], lev, d) for k, i, lev, d in st["events"] if k != "FAKE"]
        last = getattr(self, "_m5_last", None)
        self._m5_last = evs[-1][1] if evs else m5.index[-1]
        if last is None:
            return []
        return [(e, st) for e in evs if e[1] > last and e[1] >= m5.index[-1] - pd.Timedelta(minutes=2 * self.htf)]

    def m5_caption(self, ev, st):
        kind, t, lev, d = ev
        when = (t + pd.Timedelta(minutes=self.htf)).tz_convert(TEHRAN).strftime("%a %d %b %H:%M")
        what = "BOS — trend goes on" if kind == "BOS" else "CHoCH — trend changed"
        return (f"{'🔷' if kind == 'BOS' else '🔶'} {self.H} {what} · {self.sym}\n"
                f"{'⬆️ up' if d > 0 else '⬇️ down'} · close beyond {self._fmt(lev)} · {when} Tehran\n"
                f"🧭 Direction now: {bias_name(st['bias'])}\n"
                f"📦 {self.H} structure band {self._fmt(st['lo'])} – {self._fmt(st['hi'])}")

    def m5_picture(self, m5, st, ev=None, sessions=None, bars=120):
        """کندل‌های ۵ دقیقه، ۲–۳ جفت سقف/کف آخر ساختار (H / L)، B و C روی کندل BOS / CHoCH، باند، سشن‌ها."""
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.patches as patches
        import matplotlib.pyplot as plt
        n0 = len(m5)
        off = max(0, n0 - bars)
        w = m5.iloc[off:]
        o, h, l, c = (w[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
        n = len(w)
        lo, hi = min(l.min(), st["lo"]), max(h.max(), st["hi"])
        pad = (hi - lo) * 0.06 or 1.0
        fig, ax = plt.subplots(figsize=(13, 7), dpi=100)
        fig.patch.set_facecolor(BG)
        ax.set_facecolor(BG)
        y0, y1 = lo - pad, hi + pad * 3
        ax.add_patch(patches.Rectangle((-1, st["lo"]), n + 8, st["hi"] - st["lo"], facecolor="#C7DBF2", alpha=0.5,
                                       edgecolor="none", zorder=1))
        for v, name in ((st["hi"], "high"), (st["lo"], "low")):
            ax.hlines(v, -1, n + 7, color="#6B7280", lw=1.2, ls="--", zorder=2)
            ax.text(n + 0.5, v, f"{self._fmt(v)}", fontsize=9, color="#374151", fontweight="bold",
                    va="bottom" if name == "high" else "top", zorder=9)
        for i in range(n):
            up = c[i] >= o[i]
            ax.vlines(i, l[i], h[i], color="black", lw=1, zorder=5)
            ax.add_patch(patches.Rectangle((i - 0.33, min(o[i], c[i])), 0.66, max(abs(c[i] - o[i]), 1e-6),
                                           facecolor="white" if up else "black", edgecolor="black", lw=0.9, zorder=5))
        H5, L5 = m5["High"].values, m5["Low"].values
        up = st["side"] > 0
        pts = [("start", st["start"][0], not up), ("B", st["B"][0], up)]   # شروع روند و B (اکستریم)
        if st.get("A"):
            pts.append(("A", st["A"][0], not up))
        for name, idx, is_high in pts:
            x = idx - off
            if x < 0:
                continue
            y = H5[idx] if is_high else L5[idx]
            col = "#DC2626" if is_high else "#16A34A"
            ax.plot(x, y, "o", ms=8, color=col, zorder=8)
            ax.text(x, y + (pad * 0.35 if is_high else -pad * 0.35), f"{name} {self._fmt(y)}",
                    ha="center", va="bottom" if is_high else "top", fontsize=8.5, fontweight="bold", color=col, zorder=9)
        for kind, i, lev, d in [e for e in st["events"] if e[0] != "FAKE"]:                # B و C روی کندل شکست، با خط سطح شکسته‌شده
            x = i - off
            if x < 0:
                continue
            col = "#1D4ED8" if kind == "BOS" else "#C026D3"
            src = max(0, x - 12)
            ax.hlines(lev, src, x, color=col, lw=1.6, zorder=6)
            ax.text(x + 1.3, lev, kind, ha="left", va="center",       # «BOS» / «CHoCH» (حرف B و C مال نقاط موتور است)
                    fontsize=10, fontweight="bold", color=col, zorder=10,
                    bbox=dict(facecolor="white", edgecolor=col, boxstyle="round,pad=0.25"))
        draw_sessions(ax, w.index, sessions, y1)
        step = max(1, n // 10)
        ax.set_xticks(range(0, n, step))
        ax.set_xticklabels([d.strftime("%H:%M") for d in w.index.tz_convert(TEHRAN)[::step]], fontsize=9)
        ax.set_xlim(-1, n + 7)
        ax.set_ylim(y0, y1)
        ax.grid(color="#D6E3F2")
        for sp in ax.spines.values():
            sp.set_color("#A9CDF3")
        title = f"{self.sym} {self.H} · BOS CHoCH · direction {bias_name(st['bias'])}"
        if ev:
            title += f" · {ev[0]} {(ev[1] + pd.Timedelta(minutes=self.htf)).tz_convert(TEHRAN):%a %d %b %H:%M} Tehran"
        ax.set_title(title, loc="left", fontweight="bold")
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor=BG)
        plt.close(fig)
        return buf.getvalue()

    # -------------------------------------------------------- ⚠️ ساختار ۵ دقیقه دارد عوض می‌شود (کاربر، ۱۶ دسامبر)
    @staticmethod
    def change_of(st):
        """اگر روی آخرین کندل بسته‌ی ساختار تغییری شروع شده: (کلید یکتا، توضیح). وگرنه None.
        C = بسته شدن پشت آخرین سوینگ معتبر (A) → «می‌خواهد برگردد»؛ CHoCH = بسته شدن پشت شروع روند → «برگشت»."""
        if not st or st.get("engine2") or st["at_t"] != st["last_t"]:
            return None
        if st["why"] == "C closed beyond A" and st.get("A"):
            return (("C", st["at_t"]), st["A_t"], st["A"][1], -st["side"], "C")
        ev = st.get("ev")
        if ev and ev[1] is not None and ev[0] in ("CHoCH", "BOS", "FAKE"):
            kind = {"BOS": "CONFIRM"}.get(ev[0], ev[0])           # BOS در موتور = کندل بعد از C فیک نشد
            return ((kind, st["at_t"]), ev[1], ev[2], ev[3], kind)
        return None

    def change_picture(self, m5, st, ch, bars=120):
        """کندل‌های تایم ساختار روی پس‌زمینه‌ی کرمی لیمویی؛ خط‌چین از آخرین سوینگ معتبر تا کندلی که پشتش بسته شد."""
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.patches as patches
        import matplotlib.pyplot as plt
        _, t0, lev, d, kind = ch
        w = m5[m5.index <= st["at_t"]].tail(bars)
        o, h, l, c = (w[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
        n = len(w)
        x1 = n - 1
        x0 = int(w.index.searchsorted(t0)) if t0 >= w.index[0] else None
        lo, hi = min(l.min(), lev), max(h.max(), lev)
        pad = (hi - lo) * 0.07 or 1.0
        hi += (hi - lo) * 0.25                              # جای متن توضیح و اسم نماد بالای نمودار
        fig, ax = plt.subplots(figsize=(13, 7), dpi=100)
        fig.patch.set_facecolor(CHANGE_BG)
        ax.set_facecolor(CHANGE_BG)
        for i in range(n):
            up = c[i] >= o[i]
            ax.vlines(i, l[i], h[i], color="#1F2937", lw=1, zorder=5)
            ax.add_patch(patches.Rectangle((i - 0.33, min(o[i], c[i])), 0.66, max(abs(c[i] - o[i]), 1e-6),
                                           facecolor="white" if up else "#1F2937", edgecolor="#1F2937", lw=0.9, zorder=5))
        col = "#16A34A" if d > 0 else "#DC2626"
        xs = x0 if x0 is not None else 0
        ax.hlines(lev, xs, x1, color=col, lw=2, ls=(0, (6, 4)), zorder=6)
        if x0 is not None:
            ax.plot(x0, lev, "o", ms=9, color=col, zorder=8)
        U, D = ("UP", "DOWN") if d > 0 else ("DOWN", "UP")
        if kind == "CHoCH":
            what = f"CHoCH: closed {'above' if d > 0 else 'below'} the start of the {D.lower()}trend {self._fmt(lev)} → trend turned {U}"
            head = "trend changed"
        elif kind == "CONFIRM":
            what = (f"CONFIRMED: the {self.H} candle after the break did not fake back → the {D.lower()}trend turned {U} "
                    f"(broken level {self._fmt(lev)})")
            head = "change confirmed"
        elif kind == "FAKE":
            what = (f"FAKE BREAKOUT: closed back {'above' if d > 0 else 'below'} {self._fmt(lev)} → the "
                    f"{U.lower()}trend goes on, still {'BUY' if d > 0 else 'SELL'}")
            head = "fake breakout"
        else:
            what = (f"closed {'above the last lower high' if d > 0 else 'below the last higher low'} {self._fmt(lev)} "
                    f"→ {D.lower()}trend may turn {U} (next {self.H} candle decides: fake or not)")
            head = "may change"
        ax.text(0.01, 0.97, what, transform=ax.transAxes, color=col, fontsize=11, fontweight="bold", va="top",
                ha="left", zorder=10, bbox=dict(facecolor="white", edgecolor=col, boxstyle="round,pad=0.4"))
        ax.text(0.985, 0.95, NAMES.get(self.sym, self.sym), transform=ax.transAxes, color="#C93636", fontsize=54,
                fontweight="bold", ha="right", va="top", zorder=11)   # اسم نماد درشت که قاطی نشود (کاربر، ۱۶ دسامبر)
        ax.text(x1 + 1.2, lev, self._fmt(lev), color=col, fontsize=9.5, fontweight="bold", va="center", zorder=10)
        step = max(1, n // 10)
        ax.set_xticks(range(0, n, step))
        ax.set_xticklabels([t.strftime("%H:%M") for t in w.index.tz_convert(TEHRAN)[::step]], fontsize=9)
        ax.set_xlim(-1, n + 8)
        ax.set_ylim(lo - pad, hi + pad)
        ax.grid(color="#EDE3B8")
        for sp in ax.spines.values():
            sp.set_color("#D9CB8C")
        when = (st["at_t"] + pd.Timedelta(minutes=self.htf)).tz_convert(TEHRAN)
        ax.set_title(f"⚠ {NAMES.get(self.sym, self.sym)} {self.H} structure · {head}"
                     f" · {when:%a %d %b %H:%M} Tehran", loc="left", fontweight="bold")
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor=CHANGE_BG)
        plt.close(fig)
        return buf.getvalue()

    def change2_picture(self, ev, bars=90):
        """قانون‌های تازه (۲۳ دسامبر): WAIT / BUY / SELL روی کندل‌های ۱ دقیقه، پس‌زمینه‌ی کرمی، اسم نماد درشت."""
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.patches as patches
        import matplotlib.pyplot as plt
        t, state, why, lev, sw = ev
        w = self.m1[self.m1.index + pd.Timedelta(minutes=1) <= t].tail(bars)
        o, h, l, c = (w[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
        n = len(w)
        vals = [lev] + ([sw] if sw is not None else [])
        lo, hi = min(l.min(), *vals), max(h.max(), *vals)
        pad = (hi - lo) * 0.07 or 1.0
        hi += (hi - lo) * 0.55
        fig, ax = plt.subplots(figsize=(13, 7), dpi=100)
        fig.patch.set_facecolor(CHANGE_BG)
        ax.set_facecolor(CHANGE_BG)
        for i in range(n):
            up = c[i] >= o[i]
            ax.vlines(i, l[i], h[i], color="#1F2937", lw=1, zorder=5)
            ax.add_patch(patches.Rectangle((i - 0.33, min(o[i], c[i])), 0.66, max(abs(c[i] - o[i]), 1e-6),
                                           facecolor="white" if up else "#1F2937", edgecolor="#1F2937", lw=0.9, zorder=5))
        col = {"BUY": "#16A34A", "SELL": "#DC2626", "WAIT": "#7C3AED"}[state]
        x1 = n - 1
        if state == "WAIT":
            ax.hlines(sw, max(0, x1 - 40), x1, color=col, lw=2, ls=(0, (6, 4)), zorder=6)
            ax.text(max(0, x1 - 40), sw, f"{self.H} last swing {self._fmt(sw)}", color=col, fontsize=9.5, va="bottom")
            ax.hlines(lev, x1 - 3, x1 + 6, color="#111827", lw=2, zorder=6)
            ax.text(x1 + 6.3, lev, f"top {self._fmt(lev)}", fontsize=9.5, va="center", fontweight="bold")
            what = (f"WAIT: a {self.H} candle closed beyond the last swing {self._fmt(sw)} → think nothing; "
                    f"watch the {self.L} candles")
        else:
            ax.hlines(lev, max(0, x1 - 8), x1 + 6, color=col, lw=2, zorder=6)
            ax.text(x1 + 6.3, lev, self._fmt(lev), color=col, fontsize=9.5, va="center", fontweight="bold")
            txt = {"M1 closed beyond the top": f"a {self.L} candle closed beyond the top",
                   "M1 closed beyond the middle low": f"a {self.L} candle closed beyond the {self.H} middle swing",
                   "M1 broke the channel": f"the {self.L} channel was broken (close)",
                   "M1 closed beyond the lowest low": f"a {self.L} candle closed beyond the extreme"}.get(why, why)
            what = f"{state}: {txt} {self._fmt(lev)}"
        ax.axvline(x1, color=col, ls=":", lw=1.3)
        ax.text(0.01, 0.97, what, transform=ax.transAxes, color=col, fontsize=11, fontweight="bold", va="top",
                ha="left", zorder=10, bbox=dict(facecolor="white", edgecolor=col, boxstyle="round,pad=0.4"))
        ax.text(0.985, 0.97, NAMES.get(self.sym, self.sym), transform=ax.transAxes, color="#C93636", fontsize=54,
                fontweight="bold", ha="right", va="top", zorder=11)
        step = max(1, n // 10)
        ax.set_xticks(range(0, n, step))
        ax.set_xticklabels([x.strftime("%H:%M") for x in w.index.tz_convert(TEHRAN)[::step]], fontsize=9)
        ax.set_xlim(-1, n + 14)
        ax.set_ylim(lo - pad, hi + pad)
        ax.grid(color="#EDE3B8")
        for spn in ax.spines.values():
            spn.set_color("#D9CB8C")
        ax.set_title(f"⚠ {NAMES.get(self.sym, self.sym)} · {state} · {t.tz_convert(TEHRAN):%a %d %b %H:%M} Tehran",
                     loc="left", fontweight="bold")
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor=CHANGE_BG)
        plt.close(fig)
        return buf.getvalue()

    def change_caption(self):
        return f"⚠️ {NAMES.get(self.sym, self.sym)}"


# ------------------------------------------------------------ 📊 استیتمنت (کاربر، ۱۴ دسامبر)
def period_starts(now):
    """۰۰:۰۰ امروز تهران و ۰۰:۰۰ دوشنبه‌ی این هفته‌ی تهران (به UTC)."""
    loc = now.tz_convert(TEHRAN)
    day = loc.normalize()
    week = day - pd.Timedelta(days=day.weekday())
    return day.tz_convert("UTC"), week.tz_convert("UTC")


def replay_trades(sym, trig, struct, htf=5, ltf=1, sessions=True, rr=1.0, keep=False):
    """همان قوانین سیگنال زنده، روی کندل‌های بسته‌شده از اول تا آخر: هر ورود و نتیجه‌اش
    (اولین کندل بعد از کندل ورود که به TP یا SL رسید؛ کندلی که هر دو را زد = SL؛ هنوز هیچ = باز)."""
    w = BiasGapWatch(sym, sessions=sessions, htf=htf, ltf=ltf)
    if ltf == 1:
        w.m1 = trig
    o, h, l, c = (trig[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
    t = trig.index
    out = []
    for i in range(3, len(trig)):
        g = w.step(trig, o, h, l, c, t, i, struct, live=False)
        if not g:
            continue
        g = with_rr(g, rr)
        res, at = "open", None
        for j in range(i + 1, len(trig)):
            s = g["side"]
            sl_hit = l[j] <= g["sl"] if s > 0 else h[j] >= g["sl"]
            tp_hit = h[j] >= g["tp"] if s > 0 else l[j] <= g["tp"]
            if sl_hit or tp_hit:
                res, at = ("SL" if sl_hit else "TP"), t[j]
                break
        x = dict(side=g["side"], t=g["t_entry"], entry=g["entry"], sl=g["sl"], tp=g["tp"], res=res, at=at,
                 session=g["session"])
        if keep:                                         # برای 📄 PDF: سیگنال کامل + اندیس کندل ورود / خروج
            x.update(g=g, i=i, j=j if at is not None else None)
        out.append(x)
    return out


def statement_text(sym, trades, first_t, now, rr=1.0, hours=None):
    day, week = period_starts(now)

    def block(name, t0):
        tr = [x for x in trades if x["t"] >= t0]
        tp = sum(x["res"] == "TP" for x in tr)
        sl = sum(x["res"] == "SL" for x in tr)
        op = len(tr) - tp - sl
        txt = f"{name}: {len(tr)} signals · ✅ TP {tp} · ❌ SL {sl}"
        if op:
            txt += f" · ⏳ open {op}"
        txt += f" · {tp * rr - sl:+.2f}R".replace(".00R", "R")
        if first_t is not None and first_t > t0 + pd.Timedelta(minutes=30):
            txt += f"\n   ⚠️ data only from {first_t.tz_convert(TEHRAN):%a %H:%M} Tehran"
        return txt

    head = f"📊 {NAMES.get(sym, sym)} · RR {rr_txt(rr)}" + (f" · hours {', '.join(hours)} Tehran" if hours else "")
    return (f"{head}\n"
            f"{block('Today (since 00:00 Tehran)', day)}\n"
            f"{block('This week (since Monday 00:00 Tehran)', week)}")


# ------------------------------------------------------------ 📄 PDF معامله‌های این هفته (کاربر، ۲۰ دسامبر)
def trades_pdf(sym, trades, trig, now, rr=1.0, hours=None, htf=5, ltf=1, first_t=None):
    """trades = replay_trades(..., keep=True) (فقط ساعت‌های چت) → bytes of a PDF: summary + table pages, then one
    page per trade (the same picture as the bot: RR box, TP touched / SL hit, small structure chart for SL).
    Built page by page (PdfPages) so memory stays small."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    _, week = period_starts(now)
    trades = [x for x in trades if x["t"] >= week]
    w = BiasGapWatch(sym, htf=htf, ltf=ltf)
    name = NAMES.get(sym, sym)
    tp = sum(x["res"] == "TP" for x in trades)
    sl = sum(x["res"] == "SL" for x in trades)
    op = len(trades) - tp - sl
    tot = tp * rr - sl
    hrs = f"hours {', '.join(hours)} Tehran" if hours else "every session except Off"
    t_idx = trig.index
    buf = io.BytesIO()
    rows = []
    for k, x in enumerate(trades, 1):
        r = "+%g" % rr if x["res"] == "TP" else "-1" if x["res"] == "SL" else "0"
        rows.append([str(k), x["t"].tz_convert(TEHRAN).strftime("%a %d %b %H:%M"), "BUY" if x["side"] > 0 else "SELL",
                     w._fmt(x["entry"]), w._fmt(x["sl"]), w._fmt(x["tp"]),
                     {"TP": "TP ✓", "SL": "SL ✗"}.get(x["res"], "open"),
                     (x["at"].tz_convert(TEHRAN).strftime("%H:%M" if x["at"].tz_convert(TEHRAN).date() ==
                                                          x["t"].tz_convert(TEHRAN).date() else "%a %H:%M")
                      if x["at"] is not None else "-"), r])
    per = 34
    with PdfPages(buf) as pdf:
        pages = max(1, -(-len(rows) // per))
        for pg in range(pages):
            fig = plt.figure(figsize=(8.27, 11.69), dpi=100)        # A4
            fig.patch.set_facecolor("white")
            y = 0.95
            if pg == 0:
                fig.text(0.06, y, f"{name} · all trades this week", fontsize=18, fontweight="bold")
                y -= 0.03
                fig.text(0.06, y, f"Since Monday {week.tz_convert(TEHRAN):%d %b} 00:00 Tehran → "
                                  f"{now.tz_convert(TEHRAN):%a %d %b %H:%M} Tehran", fontsize=10, color="#374151")
                y -= 0.022
                fig.text(0.06, y, f"Risk : reward {rr_txt(rr)} · {hrs} · {tf_name(htf)} structure · "
                                  f"{tf_name(ltf)} gaps", fontsize=10, color="#374151")
                y -= 0.035
                fig.text(0.06, y, f"{len(trades)} trades   TP ✓ {tp}   SL ✗ {sl}" + (f"   open {op}" if op else "") +
                         f"   →   {tot:+.2f}R".replace(".00R", "R"), fontsize=13, fontweight="bold",
                         color="#15803D" if tot >= 0 else "#B91C1C")
                y -= 0.022
                fig.text(0.06, y, "SL = −1R, TP = +risk:reward R · no spread, no commission · a candle hitting both = SL",
                         fontsize=8.5, color="#6B7280")
                if first_t is not None and first_t > week + pd.Timedelta(minutes=30):
                    y -= 0.018
                    fig.text(0.06, y, f"Note: data only from {first_t.tz_convert(TEHRAN):%a %H:%M} Tehran",
                             fontsize=8.5, color="#B45309")
                y -= 0.02
            else:
                fig.text(0.06, y, f"{name} · trades (page {pg + 1}/{pages})", fontsize=12, fontweight="bold")
                y -= 0.02
            part = rows[pg * per:(pg + 1) * per]
            if part:
                ax = fig.add_axes([0.04, 0.04, 0.92, y - 0.05])
                ax.axis("off")
                tb = ax.table(cellText=part, colLabels=["#", "Entry (Tehran)", "Side", "Entry", "SL", "TP", "Result",
                                                        "Exit", "R"], loc="upper center", cellLoc="center")
                tb.auto_set_font_size(False)
                tb.set_fontsize(8.5)
                tb.scale(1, 1.32)
                widths = [0.05, 0.19, 0.07, 0.115, 0.115, 0.115, 0.09, 0.12, 0.07]
                for (ri, ci), cell in tb.get_celld().items():
                    cell.set_edgecolor("#D1D5DB")
                    cell.set_width(widths[ci])
                    if ri == 0:
                        cell.set_facecolor("#E8F2FD")
                        cell.set_text_props(fontweight="bold")
                    else:
                        res = part[ri - 1][6]
                        if ci in (6, 8):
                            cell.set_facecolor("#DCFCE7" if res.startswith("TP") else "#FEE2E2" if res.startswith("SL")
                                               else "#F3F4F6")
            else:
                fig.text(0.06, y - 0.03, "No trades this week (with your hours).", fontsize=11)
            pdf.savefig(fig)
            plt.close(fig)
        for k, x in enumerate(trades, 1):                # یک صفحه برای هر معامله
            g = dict(x["g"], num=f"#{k}")
            ie = x["i"]
            if x["j"] is not None:
                j = x["j"]
                a = max(0, min(ie - 10, j + 1 - PICTURE_BARS))
                g.update(window=trig.iloc[a:j + 1], hit_t=t_idx[j], kind="sl" if x["res"] == "SL" else "tp",
                         full=trig.iloc[:j + 1])
            else:
                g["window"] = trig.iloc[max(0, ie + 1 - PICTURE_BARS):ie + 1]   # still open: like the entry picture
            try:
                w.picture(g, pdf=pdf)
            except Exception as e:
                print("pdf picture error:", sym, k, e)
    return buf.getvalue()


# ------------------------------------------------------------ 💰 حساب ۱۰۰۰ دلاری (کاربر، ۱۹ دسامبر)
def account_curve(trades, rr_of, start=1000.0, risk_pct=1.0):
    """balance with compounding: risk = risk_pct% of the balance AT THE ENTRY; at the exit +rr × risk or −risk,
    in time order (exits before entries at the same minute). trades = [(sym, trade)], rr_of = {sym: rr}.
    → (final balance, max drawdown %, n TP, n SL, n open)"""
    ev = []
    for k, (sym, x) in enumerate(trades):
        ev.append((x["t"], 1, k))
        if x["res"] in ("TP", "SL"):
            ev.append((x["at"], 0, k))
    ev.sort(key=lambda e: (e[0], e[1]))
    bal, peak, dd, risk = start, start, 0.0, {}
    tp = sl = 0
    for _, kind, k in ev:
        sym, x = trades[k]
        if kind == 1:
            risk[k] = bal * risk_pct / 100
            continue
        if x["res"] == "TP":
            bal += risk[k] * rr_of[sym]; tp += 1
        else:
            bal -= risk[k]; sl += 1
        peak = max(peak, bal)
        dd = max(dd, (peak - bal) / peak * 100)
    return bal, dd, tp, sl, len(trades) - tp - sl


def account_text(parts, now, start=1000.0, risk_pct=1.0):
    """parts = [(sym, trades, first_t, rr)] → text: each symbol alone + all together, since Monday 00:00 Tehran."""
    _, week = period_starts(now)
    rr_of = {s: rr for s, _, _, rr in parts}
    lines = [f"💰 ${start:,.0f} on Monday 00:00 Tehran · risk {risk_pct:g}% of the balance per trade (compounding)"]
    allt = []
    warn = []
    for sym, tr, first, rr in parts:
        wk = [(sym, x) for x in tr if x["t"] >= week]
        allt += wk
        bal, dd, tp, sl, op = account_curve(wk, rr_of, start, risk_pct)
        txt = (f"{NAMES.get(sym, sym)} ({rr_txt(rr)}): ${bal:,.2f} ({(bal / start - 1) * 100:+.1f}%) · "
               f"✅ {tp} ❌ {sl}" + (f" ⏳ {op}" if op else "") + f" · max drawdown {dd:.1f}%")
        lines.append(txt)
        if first is not None and first > week + pd.Timedelta(minutes=30):
            warn.append(f"⚠️ {NAMES.get(sym, sym)}: data only from {first.tz_convert(TEHRAN):%a %H:%M} Tehran")
    if len(parts) > 1:
        bal, dd, tp, sl, op = account_curve(allt, rr_of, start, risk_pct)
        lines.append(f"🔗 All together in one account: ${bal:,.2f} ({(bal / start - 1) * 100:+.1f}%) · ✅ {tp} ❌ {sl}"
                     + (f" ⏳ {op}" if op else "") + f" · max drawdown {dd:.1f}%")
    return "\n".join(lines + warn) + f"\n(until {now.tz_convert(TEHRAN):%a %H:%M} Tehran; open trades not counted)"
