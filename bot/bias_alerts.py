"""🧭 سیگنال گپ ۱ دقیقه با جهت ساختار ۵ دقیقه (کاربر، ۱۱ دسامبر: «با شرط اینکه ساختار ۵ دقیقه روشن باشد، هر سیگنالی
در یک دقیقه می‌بینی عکس بگیر و بگذار توی ربات؛ استاپ و تارگت روی عکس؛ باند ساختار ۵ دقیقه هم از چه قیمتی تا چه قیمتی»).

همان منطق اکسپرت GoldbotGapEA v2.10 با ساختار M5 و تریگر M1:
- جهت = bias.bias_state روی کندل‌های M5 بسته‌شده (BUY / SELL / WAIT). در WAIT هیچ گپی؛ گپ خلاف جهت هم نه.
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

from .bias import bias_name, bias_state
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

BG = "#E8F2FD"                   # آبی کم‌رنگ (کاربر، ۱۱ دسامبر: «جذاب‌تر»)
MAX_WAIT = 30                    # کندل‌های بعد از کندل ۳ برای ورود
PICTURE_BARS = 70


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
        self.open = []               # سیگنال‌های واردشده، منتظر TP یا SL (کاربر، ۱۲ دسامبر: «تیپی خورد → عکس»)

    def _fmt(self, x):
        return f"{x:.2f}"

    def state_at(self, m5, t):
        """جهت ساختار M5 با کندل‌هایی که تا زمان t بسته شده بودند."""
        if m5 is None or not len(m5):
            return None
        w = m5[m5.index + pd.Timedelta(minutes=self.htf) <= t]
        if len(w) < 50:
            return None
        st = bias_state(w["High"].values, w["Low"].values, w["Close"].values, close_only=self.close_only)
        if st:                                           # اندیس‌ها → زمان کندل ساختار (برای کشیدن روی تایم پایین)
            if st.get("valid"):
                i, v, sd = st["valid"]
                st["valid_t"] = (w.index[i], v, sd)
            if st.get("idm"):
                i, v, k, sd = st["idm"]
                st["idm_t"] = (w.index[i], v, w.index[k], sd)
            if st.get("cur_idm"):
                i, v, sd = st["cur_idm"]
                st["cur_t"] = (w.index[i], v, sd)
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
            ev = self._trigger(df, o, h, l, c, t, i, m5)
            if ev:
                out.append(ev)
            side, zone = find_gap(o, h, l, c, i)
            if not side:
                continue
            p = self.last
            if p is not None and p["side"] == side and t[i - 2] <= p["chain"]:
                p["chain"] = t[i]
                continue
            self.last = {"side": side, "chain": t[i]}
            st = self.state_at(m5, t[i] + pd.Timedelta(minutes=self.ltf))
            if not st or st["bias"] != side:             # WAIT یا خلاف جهت: نادیده (جای گپ منتظر را هم نمی‌گیرد، مثل اکسپرت)
                continue
            self.pend = {"side": side, "t1": t[i - 2], "t3": t[i], "gap_hi": zone[0], "gap_lo": zone[1]}
        if new:
            self.last_closed = t[nc - 1]
        ev = self._trigger(df, o, h, l, c, t, nc, m5)    # کندل در حال تشکیل
        if ev:
            out.append(ev)
        return out

    def _trigger(self, df, o, h, l, c, t, k, m5):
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
        sess = session_of(t[k]) if self.sessions else "Weekend"
        if sess == "Off":
            return None
        st = self.state_at(m5, pd.Timestamp.now(tz="UTC") if k == len(t) - 1 else t[k])
        if not st or st["bias"] != s:
            return None
        sl, j = self._swing(h, l, k, s, E)
        if sl is None:
            return None
        risk = abs(E - sl)
        tp = _r(E + risk if s > 0 else E - risk)
        w = df.iloc[max(0, k + 1 - PICTURE_BARS):k + 1]
        g = dict(p, entry=E, sl=sl, tp=tp, risk=risk, sl_t=t[j], t_entry=t[k], session=sess, st=st, window=w)
        self.open.append(g)
        return g

    def exits(self, df):
        """معامله‌های باز: اولین کندل بعد از کندل ورود که به TP یا SL رسید. فقط TP خبر داده می‌شود (عکس «TP touched»)؛
        کندلی که هر دو را زد = SL. کندل در حال تشکیل هم چک می‌شود، پس TP همان لحظه اعلام می‌شود."""
        if df is None or not len(df) or not self.open:
            return []
        h, l = df["High"].values.astype(float), df["Low"].values.astype(float)
        t = df.index
        out, keep = [], []
        for g in self.open:
            s = g["side"]
            done = None
            for j in np.where(t > g["t_entry"])[0]:
                sl_hit = l[j] <= g["sl"] if s > 0 else h[j] >= g["sl"]
                tp_hit = h[j] >= g["tp"] if s > 0 else l[j] <= g["tp"]
                if sl_hit or tp_hit:
                    done = ("SL" if sl_hit else "TP", j)
                    break
            if done is None:
                if t[-1] - g["t_entry"] < pd.Timedelta(hours=12):
                    keep.append(g)
                continue
            kind, j = done
            if kind == "TP":
                ie = int(np.searchsorted(t, g["t_entry"]))
                a = max(0, min(ie - 10, j + 1 - PICTURE_BARS))
                out.append(dict(g, hit_t=t[j], window=df.iloc[a:j + 1]))
        self.open = keep
        return out

    def tp_caption(self, g):
        s = g["side"]
        when = g["hit_t"].tz_convert(TEHRAN).strftime("%a %d %b %H:%M")
        mins = int((g["hit_t"] - g["t_entry"]).total_seconds() // 60)
        return (f"✅ TP touched · {'🟢 BUY' if s > 0 else '🔴 SELL'} · {self.sym} {self.L} · +1R (${g['risk']:.2f})\n"
                f"Entry {self._fmt(g['entry'])} → TP {self._fmt(g['tp'])} · SL was {self._fmt(g['sl'])}\n"
                f"🕒 {when} Tehran · {mins} min after the entry "
                f"({g['t_entry'].tz_convert(TEHRAN):%H:%M})")

    # ------------------------------------------------------------ پیام و عکس
    def caption(self, g):
        s, st = g["side"], g["st"]
        when = g["t_entry"].tz_convert(TEHRAN).strftime("%a %d %b %H:%M")
        return (f"🧭 {'🟢 BUY' if s > 0 else '🔴 SELL'} · {self.sym} {self.L} gap · {self.H} BOS CHoCH: {bias_name(st['bias'])} "
                f"({st['why']})\n"
                f"✅ Entry {self._fmt(g['entry'])}\n"
                f"🛑 SL {self._fmt(g['sl'])}\n"
                f"🎯 TP {self._fmt(g['tp'])} (1:1 · risk ${g['risk']:.2f})\n"
                f"📦 {self.H} structure band {self._fmt(st['lo'])} – {self._fmt(st['hi'])}\n"
                + self._points_caption(st) +
                f"🕒 {when} Tehran · {g['session']} · gap {self._fmt(g['gap_lo'])}–{self._fmt(g['gap_hi'])}")

    def _points_caption(self, st):
        out = ""
        if st.get("valid_t"):
            t0, v, sd = st["valid_t"]
            out += (f"⚫ {self.H} valid {'high' if sd > 0 else 'low'} {self._fmt(v)} "
                    f"({t0.tz_convert(TEHRAN):%H:%M} candle)\n")
        if st.get("idm_t"):
            t0, v, tk, sd = st["idm_t"]
            out += (f"🩷 {self.H} inducement {self._fmt(v)} ({t0.tz_convert(TEHRAN):%H:%M}) taken at "
                    f"{tk.tz_convert(TEHRAN):%H:%M} → correction\n")
        if st.get("cur_t"):
            t0, v, sd = st["cur_t"]
            out += (f"🟣 {self.H} moving {'UP → inducement LOW' if sd > 0 else 'DOWN → inducement HIGH'} "
                    f"{self._fmt(v)} ({t0.tz_convert(TEHRAN):%H:%M})\n")
        return out

    def picture(self, g, sessions=None):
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
        # باند M5: لبه‌ای که خیلی دور است (بیش از ۱٫۵ برابر ارتفاع عکس) فقط با فلش و قیمت نوشته می‌شود
        blo, bhi = st["lo"], st["hi"]
        show_lo, show_hi = blo >= lo - 1.5 * span, bhi <= hi + 1.5 * span
        if show_lo:
            lo = min(lo, blo)
        if show_hi:
            hi = max(hi, bhi)
        # کف/سقف Valid و اینداسمنتِ ردشده‌ی ساختار (کاربر، ۱۲ دسامبر): اگر قیمتش نزدیک است عکس آن را هم نشان بدهد
        marks = [m for m in (st.get("valid_t"), st.get("idm_t"), st.get("cur_t")) if m]
        for m in marks:
            if lo - 1.5 * span <= m[1] <= hi + 1.5 * span:
                lo, hi = min(lo, m[1]), max(hi, m[1])
        pad = (hi - lo) * 0.06 or 1.0
        fig, ax = plt.subplots(figsize=(12, 7), dpi=100)
        fig.patch.set_facecolor(BG)
        ax.set_facecolor(BG)
        y0, y1 = lo - pad, hi + pad * 2.5
        ax.add_patch(patches.Rectangle((-1, max(blo, y0)), n + 20, min(bhi, y1) - max(blo, y0), facecolor="#C7DBF2",
                                       alpha=0.6, edgecolor="none", zorder=1))
        for v, shown, name in ((bhi, show_hi, "high"), (blo, show_lo, "low")):
            if shown:
                ax.hlines(v, -1, n + 19, color="#6B7280", lw=1.4, ls="--", zorder=2)
                ax.text(0, v, f"{self.H} structure {name} {self._fmt(v)}", fontsize=9.5, color="#374151", fontweight="bold",
                        va="bottom" if name == "high" else "top", zorder=9)
            else:
                ax.text(0, y1 - pad * 0.3 if name == "high" else y0 + pad * 0.3,
                        f"{'▲' if name == 'high' else '▼'} {self.H} structure {name} {self._fmt(v)}", fontsize=9.5,
                        color="#374151", fontweight="bold", va="top" if name == "high" else "bottom", zorder=9)
        for i in range(n):
            up = c[i] >= o[i]
            ax.vlines(i, l[i], h[i], color="black", lw=1, zorder=5)
            ax.add_patch(patches.Rectangle((i - 0.33, min(o[i], c[i])), 0.66, max(abs(c[i] - o[i]), 1e-6),
                                           facecolor="white" if up else "black", edgecolor="black", lw=0.9, zorder=5))
        g1 = w.index.get_indexer([g["t1"]])[0]
        g3 = w.index.get_indexer([g["t3"]])[0]
        gc = "#14B8A6" if s > 0 else "#F97316"
        if g1 >= 0 and g3 >= 0:
            ax.add_patch(patches.Rectangle((g1 - 0.5, g["gap_lo"]), g3 - g1 + 1, g["gap_hi"] - g["gap_lo"],
                                           facecolor=gc, alpha=0.45, edgecolor=gc, zorder=6))
        self._draw_struct_points(ax, w, st, h, l, n, y0, y1, pad)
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
        draw_sessions(ax, w.index, sessions, y1)
        for v, col, txt in ((g["sl"], "#DC2626", "SL"), (g["entry"], "#2563EB", "Entry"), (g["tp"], "#16A34A", "TP")):
            ax.hlines(v, ke, xr, color=col, lw=2, zorder=7)
            ax.text(xr + 0.6, v, f"{txt} {self._fmt(v)}", color=col, fontsize=10.5, fontweight="bold", ha="left",
                    va="center", zorder=8, bbox=dict(facecolor=BG, edgecolor="none", pad=1.5))
        ax.plot(ke, g["entry"], "^" if s > 0 else "v", ms=8, color="#2563EB", zorder=9)
        if hit is not None:                              # TP خورد (کاربر، ۱۲ دسامبر)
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
        head = "TP touched · " if hit is not None else ""
        ax.set_title(f"{head}{self.sym} {self.L} · {'BUY' if s > 0 else 'SELL'} · {self.H} BOS CHoCH {bias_name(st['bias'])} · "
                     f"{(hit if hit is not None else g['t_entry']).tz_convert(TEHRAN):%a %d %b %H:%M} Tehran",
                     loc="left", fontweight="bold")
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor=BG)
        plt.close(fig)
        return buf.getvalue()


    # ------------------------------------------------------------ عکس ۵ دقیقه در BOS / CHoCH (کاربر، ۱۱ دسامبر)
    def _bucket(self, w, t0):
        """اندیس کندل‌های تایم پایین که داخل کندل ساختارِ شروع‌شده در t0 هستند (خالی اگر بیرون از عکس)."""
        idx = w.index
        return np.where((idx >= t0) & (idx < t0 + pd.Timedelta(minutes=self.htf)))[0]

    def _draw_struct_points(self, ax, w, st, h, l, n, y0, y1, pad):
        """کف/سقف Valid (خط مشکی + هایلایت همان کندل ساختار) و اینداسمنتِ ردشده (نقطه‌ی صورتی + خط‌چین تا کندل گیرنده).
        اگر بیرون از کندل‌های عکس باشد فقط خط قیمت با برچسب (کاربر)."""
        def label(v, txt, col, x=0.0):
            if min(abs(v - st["lo"]), abs(v - st["hi"])) < (y1 - y0) * 0.03:
                x = max(x, n * 0.4)                      # روی برچسب لبه‌ی باند نیفتد
            if y0 <= v <= y1:
                ax.text(x, v, txt, fontsize=9.5, color=col, fontweight="bold", va="bottom", zorder=9,
                        bbox=dict(facecolor=BG, edgecolor="none", pad=1))
            else:
                up = v > y1
                ax.text(n * 0.35, y1 - pad * 0.3 if up else y0 + pad * 0.3, f"{'▲' if up else '▼'} {txt}", fontsize=9.5,
                        color=col, fontweight="bold", va="top" if up else "bottom", zorder=9)

        vt = st.get("valid_t")
        if vt:
            t0, v, sd = vt
            name = f"{self.H} valid {'high' if sd > 0 else 'low'} {self._fmt(v)}"
            b = self._bucket(w, t0)
            if len(b):
                ax.axvspan(b[0] - 0.5, b[-1] + 0.5, color="#111827", alpha=0.08, zorder=1)
                x0 = b[0] - 0.5
            else:
                x0 = -1
            if y0 <= v <= y1:
                ax.hlines(v, x0, n + 19, color="#111827", lw=1.6, zorder=3)
            label(v, name, "#111827", max(x0, 0))
        it = st.get("idm_t")
        if it:
            t0, v, tk, sd = it
            col = "#E0607E"
            name = f"{self.H} inducement {self._fmt(v)} taken → correction"
            b = self._bucket(w, t0)
            bt = self._bucket(w, tk)
            xi = None
            if len(b):
                xi = b[int(np.argmin(np.abs((l if sd > 0 else h)[b] - v)))]
            xt = None
            if len(bt):                                   # کندل تایم پایین که سطح را گرفت
                hit = [j for j in bt if (l[j] < v if sd > 0 else h[j] > v)]
                xt = hit[0] if hit else bt[-1]
                ax.axvspan(bt[0] - 0.5, bt[-1] + 0.5, color=col, alpha=0.10, zorder=1)
            if y0 <= v <= y1:
                ax.hlines(v, -1 if xi is None else xi, n + 19 if xt is None else xt, color=col, lw=1.5, ls="--", zorder=3)
                if xi is not None:
                    ax.plot(xi, v, "o", ms=8, color=col, zorder=9)
                if xt is not None:
                    ax.plot(xt, v, "v" if sd < 0 else "^", ms=9, color="#F97316", zorder=9)
            label(v, name, col, 0 if xi is None else xi + 0.6)
        ct = st.get("cur_t")
        if ct:                                           # اینداسمنت فاز فعلی: صعودی = کف، نزولی = سقف (فقط آخری)
            t0, v, sd = ct
            col = "#7C3AED"
            b = self._bucket(w, t0)
            xi = b[int(np.argmin(np.abs((l if sd > 0 else h)[b] - v)))] if len(b) else None
            after = np.where(w.index >= t0 + pd.Timedelta(minutes=self.htf))[0]
            took = [j for j in after if (l[j] < v if sd > 0 else h[j] > v)]
            xt = took[0] if took else None
            name = (f"{self.H} inducement {'LOW' if sd > 0 else 'HIGH'} {self._fmt(v)} "
                    f"({'up' if sd > 0 else 'down'} move) · {'TAKEN' if xt is not None else 'not taken'}")
            if y0 <= v <= y1:
                ax.hlines(v, -1 if xi is None else xi, n + 19 if xt is None else xt, color=col, lw=1.5, ls="--", zorder=3)
                if xi is not None:
                    ax.plot(xi, v, "o", ms=8, color=col, zorder=9)
                if xt is not None:
                    ax.plot(xt, v, "v" if sd < 0 else "^", ms=9, color="#F97316", zorder=9)
            label(v, name, col, 0 if xi is None else xi + 0.6)

    def m5_events(self, m5):
        """BOS / CHoCH تازه روی M5 (فقط آن‌ها؛ هر بار عکس نمی‌خواهد). خروجی: [(event, state)]."""
        if m5 is None or len(m5) < 50:
            return []
        st = bias_state(m5["High"].values, m5["Low"].values, m5["Close"].values, close_only=self.close_only)
        if not st:
            return []
        evs = [(k, m5.index[i], lev, d) for k, i, lev, d in st["events"]]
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
        for sd, a, b in st["pairs"][-3:]:                  # ۲–۳ جفت سقف و کف آخر
            for idx in (a, b):
                x = idx - off
                if x < 0:
                    continue
                is_high = (idx == a and sd < 0) or (idx == b and sd > 0)
                y = H5[idx] if is_high else L5[idx]
                ax.plot(x, y, "o", ms=8, color="#DC2626" if is_high else "#16A34A", zorder=8)
                ax.text(x, y + (pad * 0.35 if is_high else -pad * 0.35), f"{'H' if is_high else 'L'} {self._fmt(y)}",
                        ha="center", va="bottom" if is_high else "top", fontsize=8.5, fontweight="bold",
                        color="#DC2626" if is_high else "#16A34A", zorder=9)
        for kind, i, lev, d in st["events"]:                # B و C روی کندل شکست، با خط سطح شکسته‌شده
            x = i - off
            if x < 0:
                continue
            col = "#1D4ED8" if kind == "BOS" else "#C026D3"
            src = max(0, x - 12)
            ax.hlines(lev, src, x, color=col, lw=1.6, zorder=6)
            ax.text(x + 1.3, lev, "B" if kind == "BOS" else "C", ha="left", va="center",
                    fontsize=13, fontweight="bold", color=col, zorder=10,
                    bbox=dict(facecolor="white", edgecolor=col, boxstyle="circle,pad=0.2"))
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
