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

BG = "#E8F2FD"                   # آبی کم‌رنگ (کاربر، ۱۱ دسامبر: «جذاب‌تر»)
MAX_WAIT = 30                    # کندل‌های بعد از کندل ۳ برای ورود
PICTURE_BARS = 70


class BiasGapWatch:
    def __init__(self, sym="XAUUSD", sessions=True):
        self.sym, self.sessions = sym, sessions
        self.pp = pip(sym)
        self.last_closed = None
        self.last = None             # آخرین گپ (زنجیره)
        self.pend = None             # گپ منتظر ورود

    def _fmt(self, x):
        return f"{x:.2f}"

    def state_at(self, m5, t):
        """جهت ساختار M5 با کندل‌هایی که تا زمان t بسته شده بودند."""
        if m5 is None or not len(m5):
            return None
        w = m5[m5.index + pd.Timedelta(minutes=5) <= t]
        if len(w) < 50:
            return None
        return bias_state(w["High"].values, w["Low"].values, w["Close"].values)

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
            st = self.state_at(m5, t[i] + pd.Timedelta(minutes=1))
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
        return dict(p, entry=E, sl=sl, tp=tp, risk=risk, sl_t=t[j], t_entry=t[k], session=sess, st=st, window=w)

    # ------------------------------------------------------------ پیام و عکس
    def caption(self, g):
        s, st = g["side"], g["st"]
        when = g["t_entry"].tz_convert(TEHRAN).strftime("%a %d %b %H:%M")
        return (f"🧭 {'🟢 BUY' if s > 0 else '🔴 SELL'} · {self.sym} M1 gap · M5 BOS CHoCH: {bias_name(st['bias'])} "
                f"({st['why']})\n"
                f"✅ Entry {self._fmt(g['entry'])}\n"
                f"🛑 SL {self._fmt(g['sl'])}\n"
                f"🎯 TP {self._fmt(g['tp'])} (1:1 · risk ${g['risk']:.2f})\n"
                f"📦 M5 structure band {self._fmt(st['lo'])} – {self._fmt(st['hi'])}\n"
                f"🕒 {when} Tehran · {g['session']} · gap {self._fmt(g['gap_lo'])}–{self._fmt(g['gap_hi'])}")

    def picture(self, g):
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
        pad = (hi - lo) * 0.06 or 1.0
        fig, ax = plt.subplots(figsize=(12, 7), dpi=100)
        fig.patch.set_facecolor(BG)
        ax.set_facecolor(BG)
        y0, y1 = lo - pad, hi + pad * 2.5
        ax.add_patch(patches.Rectangle((-1, max(blo, y0)), n + 12, min(bhi, y1) - max(blo, y0), facecolor="#C7DBF2",
                                       alpha=0.6, edgecolor="none", zorder=1))
        for v, shown, name in ((bhi, show_hi, "high"), (blo, show_lo, "low")):
            if shown:
                ax.hlines(v, -1, n + 11, color="#6B7280", lw=1.4, ls="--", zorder=2)
                ax.text(0, v, f"M5 structure {name} {self._fmt(v)}", fontsize=9.5, color="#374151", fontweight="bold",
                        va="bottom" if name == "high" else "top", zorder=9)
            else:
                ax.text(0, y1 - pad * 0.3 if name == "high" else y0 + pad * 0.3,
                        f"{'▲' if name == 'high' else '▼'} M5 structure {name} {self._fmt(v)}", fontsize=9.5,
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
        a = max(w.index.searchsorted(g["sl_t"]) - 0.4, -0.5)
        ke = n - 1
        for v, col, txt, x0 in ((g["sl"], "#DC2626", "SL", a), (g["entry"], "#2563EB", "Entry", ke - 0.5),
                                (g["tp"], "#16A34A", "TP", ke - 0.5)):
            ax.hlines(v, x0, n + 0.5, color=col, lw=2, zorder=7)
            ax.text(n + 1.6, v, f"{txt} {self._fmt(v)}", color=col, fontsize=10.5, fontweight="bold", ha="left",
                    va="center", zorder=8, bbox=dict(facecolor=BG, edgecolor="none", pad=1.5))
        ax.plot(ke, g["entry"], "^" if s > 0 else "v", ms=8, color="#2563EB", zorder=9)
        step = max(1, n // 9)
        ax.set_xticks(range(0, n, step))
        ax.set_xticklabels([d.strftime("%H:%M") for d in w.index.tz_convert(TEHRAN)[::step]], fontsize=9)
        ax.set_xlim(-1, n + 11)
        ax.set_ylim(y0, y1)
        ax.grid(color="#D6E3F2")
        for sp in ax.spines.values():
            sp.set_color("#A9CDF3")
        ax.set_title(f"{self.sym} M1 · {'BUY' if s > 0 else 'SELL'} · M5 BOS CHoCH {bias_name(st['bias'])} · "
                     f"{g['t_entry'].tz_convert(TEHRAN):%a %d %b %H:%M} Tehran", loc="left", fontweight="bold")
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor=BG)
        plt.close(fig)
        return buf.getvalue()
