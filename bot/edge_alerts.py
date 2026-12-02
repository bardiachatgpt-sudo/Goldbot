"""هشدار «قیمت به لبه‌ی رنج ۵ دقیقه رسید» (کاربر، ۲ دسامبر): نمی‌گوید بخر یا بفروش؛ فقط خبر می‌دهد.

رنج ۵ دقیقه از bot.phases.classify روی ۲۵۰ کندل ۵ دقیقه‌ی بسته‌شده (فقط گذشته). رنج «زنده» است اگر تا ۵ کندل ۵ دقیقه‌ی
اخیر ادامه داشته و آخرین کلوز بیش از نصف ارتفاع بیرونش نباشد. لبه یک ناحیه است، نه یک عدد:
بالا = از ۲۰٪ بالای رنج تا ۱۰٪ ارتفاع بیرون از سقف؛ پایین قرینه‌اش. اولین کندل ۱ دقیقه‌ی بسته‌شده‌ای که به ناحیه برسد
→ یک هشدار؛ دوباره فقط وقتی یک کلوز ۱ دقیقه از وسط رنج رد شده باشد (لبه‌ی بالا: کلوز زیر وسط) و حداقل ۱۰ دقیقه گذشته باشد. رنج تازه = از نو. سشن Off هشدار ندارد.
"""
import io

import numpy as np
import pandas as pd

from .config import TEHRAN, session_of

M5_BARS = 250
IN_ZONE, OUT_ZONE = 0.20, 0.10          # ناحیه‌ی لبه: ۲۰٪ داخل رنج + ۱۰٪ بیرون آن (نسبت به ارتفاع رنج)
COOLDOWN = pd.Timedelta(minutes=10)     # هر لبه حداقل ۱۰ دقیقه بین دو هشدار
LIVE_BARS = 5                            # رنج تا چند کندل ۵ دقیقه‌ی قبل هنوز زنده حساب شود
PICTURE_BARS = 120
BG = "#FBF8F1"
F5 = pd.Timedelta(minutes=5)
M1 = pd.Timedelta(minutes=1)


def zones(top, bot):
    hgt = top - bot
    return (top - IN_ZONE * hgt, top + OUT_ZONE * hgt), (bot - OUT_ZONE * hgt, bot + IN_ZONE * hgt)


def live_range(m5):
    """m5: کندل‌های ۵ دقیقه‌ی بسته‌شده. رنج زنده dict(start, end, top, bot, top_visits, bot_visits) یا None."""
    from .phases import classify
    if m5 is None or len(m5) < 60:
        return None
    seg = m5.tail(M5_BARS)
    k = classify(seg)
    n = len(seg)
    live = [r for r in k["R"] if r["e"] >= n - LIVE_BARS]
    if not live:
        return None
    r = live[-1]
    top, bot = r["top"], r["bot"]
    hgt = top - bot
    last = float(seg.Close.values[-1])
    if hgt <= 0 or last > top + .5 * hgt or last < bot - .5 * hgt:
        return None
    (tz_lo, _), (_, bz_hi) = zones(top, bot)
    hh, ll = seg.High.values[r["s"]:], seg.Low.values[r["s"]:]

    def visits(mask):
        return int((mask & ~np.r_[False, mask[:-1]]).sum())

    return dict(start=seg.index[r["s"]], end=seg.index[r["e"]], top=float(top), bot=float(bot),
                top_visits=visits(hh >= tz_lo), bot_visits=visits(ll <= bz_hi))


class EdgeWatch:
    def __init__(self, sym="XAUUSD", sessions=True):
        self.sym = sym
        self.sessions = sessions
        self.last_closed = None          # آخرین کندل ۱ دقیقه‌ی بررسی‌شده
        self.m5_key = None               # شروع آخرین کندل ۵ دقیقه‌ی بسته‌شده‌ای که رنج با آن حساب شد
        self.rng = None
        self.armed = {1: True, -1: True}
        self.last_alert = {}             # سمت → زمان آخرین هشدار

    def _refresh(self, last_m1, m5_source):
        """با بسته شدن هر کندل ۵ دقیقه، رنج را از نو حساب کن."""
        key = (last_m1 + M1).floor("5min") - F5          # شروع آخرین کندل ۵ دقیقه‌ی کامل‌شده
        if key == self.m5_key:
            return
        m5 = m5_source() if m5_source else None
        if m5 is None:
            return
        m5 = m5[m5.index <= key]
        if len(m5) == 0:
            return
        self.m5_key = key
        new, old = live_range(m5), self.rng
        if new is not None and old is not None and self._same(old, new):
            new["top_visits"], new["bot_visits"] = old["top_visits"], old["bot_visits"]   # همان رنج: شمارش و حالت می‌ماند
        elif new is not None or old is not None:
            self.armed = {1: True, -1: True}                                          # رنج تازه (یا رنج تمام شد)
        self.rng = new

    @staticmethod
    def _same(a, b):
        """همان رنج است اگر دو جعبه حداقل نصف ارتفاع کوچک‌تر روی هم باشند (شروع و سقف/کف رنج با هر کندل کمی جابه‌جا می‌شود)."""
        ov = min(a["top"], b["top"]) - max(a["bot"], b["bot"])
        return ov >= .5 * min(a["top"] - a["bot"], b["top"] - b["bot"])

    def poll(self, df, m5_source):
        """df: کندل‌های ۱ دقیقه (آخری = در حال تشکیل). خروجی: فهرست رویدادهای «رسیدن به لبه»."""
        if df is None or len(df) < 30:
            return []
        closed = df.iloc[:-1]
        t = closed.index
        if self.last_closed is None:
            self.last_closed = t[-1]
            self._refresh(t[-1], m5_source)
            return []
        new = np.where(t > self.last_closed)[0]
        self.last_closed = t[-1]
        if not len(new):
            return []
        self._refresh(t[-1], m5_source)
        r = self.rng
        if r is None:
            return []
        hgt = r["top"] - r["bot"]
        (tz_lo, tz_hi), (bz_lo, bz_hi) = zones(r["top"], r["bot"])
        h, l, c = (closed[k].values.astype(float) for k in ("High", "Low", "Close"))
        events = []
        mid = (r["top"] + r["bot"]) / 2
        for i in new:
            for side, hit in ((1, h[i] >= tz_lo), (-1, l[i] <= bz_hi)):
                if not hit or not self.armed[side] or (side in self.last_alert and t[i] - self.last_alert[side] < COOLDOWN):
                    continue
                self.armed[side] = False
                self.last_alert[side] = t[i]
                if self.sessions and session_of(t[i]) == "Off":
                    continue
                key = "top_visits" if side > 0 else "bot_visits"
                r[key] += 1
                events.append(dict(side=side, t=t[i], price=float(h[i] if side > 0 else l[i]), top=r["top"],
                                   bot=r["bot"], start=r["start"], zone=(tz_lo, tz_hi) if side > 0 else (bz_lo, bz_hi),
                                   visit=r[key], window=closed.iloc[max(0, i - PICTURE_BARS + 1):i + 1]))
            # لبه دوباره فعال: فقط وقتی کلوز از وسط رنج رد شد (بالا: زیر وسط، پایین: بالای وسط) — بعد از همین کندل
            if c[i] <= mid:
                self.armed[1] = True
            if c[i] >= mid:
                self.armed[-1] = True
        return events

    def _fmt(self, x):
        return f"{x:.2f}"

    def caption(self, ev):
        top, bot = ev["top"], ev["bot"]
        mins = int((ev["t"] + M1 - ev["start"]) / M1)
        where = "TOP" if ev["side"] > 0 else "BOTTOM"
        z = ev["zone"]
        return (f"⚠️ Price at the {where} of the M5 range · {self.sym}\n"
                f"📦 M5 range {self._fmt(bot)}–{self._fmt(top)} (${top - bot:.1f}, {mins} min)\n"
                f"🎯 {where.lower()} zone {self._fmt(z[0])}–{self._fmt(z[1])} · visit {ev['visit']}\n"
                f"🕒 {ev['t'].tz_convert(TEHRAN):%a %d %b %H:%M} Tehran")

    def picture(self, ev):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.patches as patches
        import matplotlib.pyplot as plt
        w = ev["window"]
        o, h, l, c = (w[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
        n = len(w)
        top, bot = ev["top"], ev["bot"]
        z = ev["zone"]
        lo, hi = min(l.min(), bot, z[0]), max(h.max(), top, z[1])
        pad = (hi - lo) * .06 or 1.0
        fig, ax = plt.subplots(figsize=(12, 7), dpi=100)
        fig.patch.set_facecolor(BG)
        ax.set_facecolor(BG)
        x0 = max(w.index.searchsorted(ev["start"]) - .5, -1)
        ax.add_patch(patches.Rectangle((x0, bot), n + .5 - x0, top - bot, facecolor="#9CA3AF", alpha=.15,
                                       edgecolor="#6B7280", lw=2.5, zorder=1))
        ax.text(x0 + .5, top, f" M5 range {self._fmt(bot)}–{self._fmt(top)} (${top - bot:.1f})", color="#4B5563",
                fontweight="bold", va="bottom", fontsize=11, zorder=6)
        zc = "#DC2626" if ev["side"] > 0 else "#16A34A"
        ax.add_patch(patches.Rectangle((x0, z[0]), n + .5 - x0, z[1] - z[0], facecolor=zc, alpha=.18,
                                       edgecolor=zc, lw=1.5, zorder=2))
        ax.text(n + .8, (z[0] + z[1]) / 2, f"{'top' if ev['side'] > 0 else 'bottom'} zone\n{self._fmt(z[0])}–{self._fmt(z[1])}",
                color=zc, fontsize=10, fontweight="bold", ha="left", va="center")
        for i in range(n):
            ax.vlines(i, l[i], h[i], color="black", lw=.8, zorder=5)
            ax.add_patch(patches.Rectangle((i - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), 1e-6),
                                           facecolor="white" if c[i] >= o[i] else "black", edgecolor="black",
                                           lw=.7, zorder=5))
        step = max(1, n // 10)
        ax.set_xticks(range(0, n, step))
        ax.set_xticklabels([d.strftime("%H:%M") for d in w.index.tz_convert(TEHRAN)[::step]], fontsize=9)
        ax.set_xlim(-1, n + 10)
        ax.set_ylim(lo - pad, hi + pad * 2)
        ax.grid(color="#ECE6D8")
        ax.set_title(f"{self.sym} M1 · price at the {'TOP' if ev['side'] > 0 else 'BOTTOM'} of the M5 range · visit "
                     f"{ev['visit']} · {ev['t'].tz_convert(TEHRAN):%a %d %b %H:%M} Tehran", loc="left", fontweight="bold")
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor=BG)
        plt.close(fig)
        return buf.getvalue()
