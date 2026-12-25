"""هشدار OTE ۱۵ دقیقه‌ی طلا (کاربر، ۶ دسامبر: «سیگنالش جدا در ربات بیاید، بگوید OTE است، ورود، استاپ و آماده‌باش»).

همان قانون research/ote2.py و GoldbotOTE_EA v1.10:
- سقف فرکتال ۳ کندلی؛ MSS = بسته شدن کندل ۱۵ دقیقه بالای آن (فروش: برعکس).
- کف لِگ L0 = پایین‌ترین low از کندل سقف تا کندل MSS؛ سقف لِگ H = high کندل MSS و بعد هر سقف تازه.
- ورود (لیمیت) E = H − 0.705 × (H − L0)؛ استاپ = L0 − 0.01؛ تارگت = 1:1.
- لغو: کندل بسته‌شده‌ای زیر L0، یا بیش از MAX_BARS = 10 کندل از MSS گذشته باشد.
- بدون ورود در سشن Off.
پیام‌ها: ⏳ آماده‌باش (سطح ورود/استاپ/تارگت)، 🔄 سطح جابه‌جا شد، ✅ قیمت به ورود رسید، ❌ لغو.
"""
import json
import os

import pandas as pd

from .config import TEHRAN, session_of

READY_CAP = 2          # حداکثر آماده‌باش هر نماد در ۱۵ دقیقه (در حالت عادی یک خرید + یک فروش کافی است)
SEEN_FILE = "ote_seen_{}.json"


def _load_seen(sym):
    try:
        with open(SEEN_FILE.format(sym)) as f:
            return dict(json.load(f))
    except Exception:
        return {}


def _save_seen(sym, seen, now):
    for k in [k for k, v in seen.items() if now - pd.Timestamp(v) > pd.Timedelta(days=2)]:
        del seen[k]
    try:
        with open(SEEN_FILE.format(sym), "w") as f:
            json.dump(seen, f)
    except Exception as e:
        print("ote seen save error:", e)


OTE = 0.705
MAX_BARS = 10
PIP = 0.01


def _geo(d, t, h, L0, H, li, fi, hk):
    """برای عکس: سقف فرکتال (سوئینگ)، کف و سقف لِگ با زمانشان (قیمت‌ها به جهت واقعی برگردانده می‌شوند)."""
    return dict(swing_t=t[fi], swing=round(d * h[fi], 6), low_t=t[li], leg_low=round(d * L0, 6),
                high_t=t[hk], leg_high=round(d * H, 6))


def scan(m15, max_bars=MAX_BARS, sessions=True, pip=PIP):
    """کندل‌های بسته‌شده‌ی M15 (ستون‌های Open/High/Low/Close، اندیس = شروع کندل، UTC) → برای هر سمت، ستاپ در انتظار
    یا None، و لیست ستاپ‌های لغوشده با دلیل. فقط گذشته: تصمیم هر کندل فقط با کندل‌های بسته‌شده تا خودش."""
    out, cancelled, filled = {}, [], []
    t = m15.index
    off = [sessions and session_of(x) == "Off" for x in t]   # بیت‌کوین: sessions=False (۲۴ ساعته)
    for d in (1, -1):
        if d > 0:
            o, h, l, c = (m15[k].values for k in ("Open", "High", "Low", "Close"))
        else:
            o, h, l, c = (-m15[k].values for k in ("Open", "Low", "High", "Close"))
        n = len(c)
        fh = None
        pend = None                      # (L0, H, k0, li, fi, hk): کف لِگ، سقف لِگ، کندل MSS، اندیس کف، سقف فرکتال، اندیس سقف
        for k in range(2, n):
            if pend is not None:
                L0, H, k0, li, fi, hk = pend
                if l[k] < L0:
                    cancelled.append(dict(side=d, mss=t[k0], why="price closed a candle beyond the leg"))
                    pend = None
                elif k - k0 > max_bars:
                    cancelled.append(dict(side=d, mss=t[k0], why=f"not filled within {max_bars} candles"))
                    pend = None
                elif l[k] <= H - OTE * (H - L0) and not off[k]:      # پر شد (مثل بک‌تست)؛ این سمت آزاد می‌شود
                    E = H - OTE * (H - L0); R = E - (L0 - pip)
                    filled.append(dict(side=d, mss=t[k0], bars=k - k0, last=t[k - 1], entry=round(d * E, 6),
                                       sl=round(d * (L0 - pip), 6), tp=round(d * (E + R), 6), tp2=round(d * (E + 2 * R), 6), risk=round(R, 6),
                                       **_geo(d, t, h, L0, H, li, fi, hk)))
                    pend = None
                else:
                    pend = (L0, H, k0, li, fi, hk) if h[k] <= H else (L0, h[k], k0, li, fi, k)
            j = k - 1
            if h[j] > h[j - 1] and h[j] > h[k]:
                fh = j
            if fh is not None and c[k] > h[fh] and pend is None:
                li = fh + int(pd.Series(l[fh:k + 1]).values.argmin())
                pend = (l[li], h[k], k, li, fh, k)
                fh = None
        if pend is not None:
            L0, H, k0, li, fi, hk = pend
            E = H - OTE * (H - L0)
            S = L0 - pip
            R = E - S
            out[d] = dict(side=d, mss=t[k0], bars=n - 1 - k0, last=t[-1],
                          entry=round(d * E, 6), sl=round(d * S, 6), tp=round(d * (E + R), 6), tp2=round(d * (E + 2 * R), 6), risk=round(R, 6),
                          expires=t[k0] + pd.Timedelta(minutes=15 * (max_bars + 1)),
                          **_geo(d, t, h, L0, H, li, fi, hk))
    return out, cancelled, filled


class OteWatch:
    """یک نماد (طلا، یا بیت‌کوین با sessions=False). poll(m15, m1) → رویدادها: ready / moved / entry / cancel. هر ستاپ با زمان کندل MSS شناخته می‌شود."""

    def __init__(self, sym="XAUUSD", sessions=True, persist=True):
        self.sym = sym
        from .gap import pip as _pip
        self.pip = _pip(sym)
        self.sessions = sessions         # False = بدون فیلتر سشن (بیت‌کوین، کاربر ۶ دسامبر)
        self.state = {}                  # (side, mss) → {"entry": سطح اعلام‌شده، "done": پر شد/لغو}
        self.started = False
        self.ready_times = []            # زمان آماده‌باش‌های اخیر (ترمز: حداکثر READY_CAP در ۱۵ دقیقه)
        self.persist = persist
        self.seen = _load_seen(sym) if persist else {}   # ستاپ‌های اعلام‌شده، روی دیسک (بعد از ری‌استارت دوباره اعلام نشوند)

    def poll(self, m15, m1=None, now=None):
        now = now or pd.Timestamp.now(tz="UTC")
        events = []
        if m15 is None or len(m15) < 10:
            return events
        armed, cancelled, filled = scan(m15, sessions=self.sessions, pip=self.pip)
        for fx in filled:                # پر شدن روی کندل ۱۵ دقیقه‌ی بسته که با M1 دیده نشده بود
            st = self.state.get((fx["side"], fx["mss"]))
            if st and not st["done"]:
                st["done"] = True
                events.append(("entry", fx))
        recent = m15.index[-1] - pd.Timedelta(minutes=15 * (MAX_BARS + 2))
        for cx in cancelled:             # لغو فقط برای ستاپی که اعلام شده و هنوز پر نشده
            key = (cx["side"], cx["mss"])
            st = self.state.get(key)
            if st and not st["done"]:
                st["done"] = True
                events.append(("cancel", dict(cx, entry=st["entry"])))
        in_session = not self.sessions or session_of(now) != "Off"
        for d, s in armed.items():
            key = (d, s["mss"])
            st = self.state.get(key)
            if st and st["done"]:
                continue
            if m1 is not None and st is not None:
                after = m1[m1.index >= s["last"] + pd.Timedelta(minutes=15)]   # بعد از آخرین کندل ۱۵ دقیقه‌ی بسته
                hit = (after.Low <= s["entry"]).any() if d > 0 else (after.High >= s["entry"]).any()   # سطح واقعی همین لحظه
                if hit and in_session:
                    st["done"] = True
                    events.append(("entry", s))
                    continue
            if not in_session:
                continue
            if st is None:
                if not self.started and s["mss"] < recent:
                    self.state[key] = dict(s, done=True)          # ستاپ قدیمی هنگام شروع ربات: اعلام نکن
                    continue
                self.state[key] = dict(s, done=False)
                tag = f"{d}|{s['mss'].isoformat()}"
                self.ready_times = [x for x in self.ready_times if now - x < pd.Timedelta(minutes=15)]
                if tag in self.seen or len(self.ready_times) >= READY_CAP:
                    print("OTE ready suppressed", self.sym, tag, "seen" if tag in self.seen else "cap",
                          s["entry"], flush=True)
                    continue
                self.ready_times.append(now)
                self.seen[tag] = now.isoformat()
                if self.persist:
                    _save_seen(self.sym, self.seen, now)
                events.append(("ready", s))
            elif abs(s["entry"] - st["entry"]) >= max(1.0, 0.25 * st["risk"]):   # فقط جابه‌جایی محسوس (کم‌حرفی)
                self.state[key].update(entry=s["entry"], sl=s["sl"], tp=s["tp"], tp2=s["tp2"], risk=s["risk"])
                events.append(("moved", s))
        self.started = True
        for kind, ev in events:                                   # لاگ Render برای عیب‌یابی (کاربر ۷ دسامبر: ۲۰ آماده‌باش در ۲ دقیقه)
            print("OTE event", self.sym, kind, ev["side"], ev["mss"], ev.get("entry"), "pid", os.getpid(), flush=True)
        for key in [k for k in self.state if k[1] < m15.index[-1] - pd.Timedelta(days=2)]:
            del self.state[key]
        return events

    def caption(self, kind, ev, now=None, rr=None):
        now = now or pd.Timestamp.now(tz="UTC")
        side = "🟢 BUY" if ev["side"] > 0 else "🔴 SELL"
        sym = {"XAUUSD": "GOLD", "US30": "DOW JONES", "NAS100": "NASDAQ"}.get(self.sym, self.sym)
        tm = f"{now.tz_convert(TEHRAN):%a %d %b %H:%M} Tehran"
        if kind == "cancel":
            return (f"❌ OTE · CANCELLED · {side} · {sym} M15 (entry was {ev['entry']:.2f})\n"
                    f"Reason: {ev['why']}.\n🕒 {tm}")
        lvl = f"📍 Entry ({'buy' if ev['side'] > 0 else 'sell'} limit): {ev['entry']:.2f}\n" \
              f"🛑 SL: {ev['sl']:.2f}\n🎯 TP 1:1: {ev['tp']:.2f}   ·   TP 1:2: {ev['tp2']:.2f}   (risk {ev['risk']:.2f})" + \
              (f"\n🎯 YOUR TP 1:{rr:g}: {ev['entry'] + ev['side'] * rr * ev['risk']:.2f}" if rr and rr not in (1, 2) else "")
        if kind == "ready":
            return (f"⏳ OTE · GET READY · {side} · {sym} M15\n{lvl}\n"
                    f"⌛ Valid until {ev['expires'].tz_convert(TEHRAN):%H:%M} Tehran; the entry moves "
                    f"{'up' if ev['side'] > 0 else 'down'} if price makes a new {'high' if ev['side'] > 0 else 'low'}.\n"
                    f"🕒 {tm}")
        if kind == "moved":
            return f"🔄 OTE · LEVEL MOVED · {side} · {sym} M15\n{lvl}\n🕒 {tm}"
        if kind == "entry":
            return f"✅ OTE · ENTRY · {side} · {sym} M15\nPrice reached the entry.\n{lvl}\n🕒 {tm}"
        return f"OTE · {side}\n{lvl}"


BG, UP_FACE, DOWN_FACE, EDGE = "#F4F6F9", "#FFFFFF", "#111111", "#111111"


def picture(m15, ev, title, m1=None, end=None, marks=(), tp_label="TP 1:1"):
    """عکس OTE روی کندل‌های ۱۵ دقیقه (کاربر، ۶ دسامبر: «توی ربات باید عکس بده»): سوئینگ (سقف فرکتال) و کندل MSS،
    خط لِگ از کف تا سقف، و سطح‌های ورود ۷۰.۵٪ / استاپ / تارگت. کندل در حال تشکیل از M1 ساخته می‌شود (اگر باشد)."""
    import io

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.patches as patches
    import matplotlib.pyplot as plt
    w = m15[m15.index >= ev["swing_t"] - pd.Timedelta(minutes=15 * 14)]
    if end is not None:                                  # معامله‌ی گذشته: تا کمی بعد از خروج (📊 امروز، کاربر ۷ دسامبر)
        w = w[w.index <= end + pd.Timedelta(minutes=15 * 4)]
    w = w.iloc[-40:]
    if m1 is not None and len(m1) and (end is None or end >= w.index[-1] + pd.Timedelta(minutes=15)):
        start = w.index[-1] + pd.Timedelta(minutes=15)
        f = m1[m1.index >= start]
        if len(f):
            row = pd.DataFrame({"Open": [f.Open.iloc[0]], "High": [f.High.max()], "Low": [f.Low.min()],
                                "Close": [f.Close.iloc[-1]]}, index=[start])
            w = pd.concat([w[["Open", "High", "Low", "Close"]], row])
    o, h, l, c = (w[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
    n = len(w)
    x = lambda ts: int(w.index.searchsorted(ts))
    lvls = [ev["entry"], ev["sl"], ev["tp"], ev["leg_low"], ev["leg_high"]]
    lo, hi = min(l.min(), *lvls), max(h.max(), *lvls)
    pad = (hi - lo) * 0.06 or 1.0
    fig, ax = plt.subplots(figsize=(12, 7), dpi=100)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    for i in range(n):
        up = c[i] >= o[i]
        ax.vlines(i, l[i], h[i], color=EDGE, lw=1, zorder=5)
        ax.add_patch(patches.Rectangle((i - 0.33, min(o[i], c[i])), 0.66, max(abs(c[i] - o[i]), 1e-6),
                                       facecolor=UP_FACE if up else DOWN_FACE, edgecolor=EDGE, lw=0.9, zorder=5))
    buy = ev["side"] > 0
    xs, xm, xl, xh = x(ev["swing_t"]), x(ev["mss"]), x(ev["low_t"]), x(ev["high_t"])
    ax.plot([xs, xm], [ev["swing"]] * 2, color="#6B7280", lw=1.4, zorder=4)              # سوئینگ تا شکست
    ax.text(xs - 0.4, ev["swing"], ("swing high " if buy else "swing low ") + f"{ev['swing']:.2f}", fontsize=9,
            color="#374151", va="center", ha="right", zorder=7,
            bbox=dict(facecolor=BG, edgecolor="none", pad=1))
    ax.annotate("MSS", (xm, h[xm] if buy else l[xm]), xytext=(0, 22 if buy else -22), textcoords="offset points",
                ha="center", fontsize=9, fontweight="bold", color="#1D4ED8", zorder=8,
                arrowprops=dict(arrowstyle="-", color="#1D4ED8"))
    ax.plot([xl, xh], [ev["leg_low"], ev["leg_high"]], color="#9333EA", lw=1.3, zorder=4)   # لِگ (مثل ابزار فیبو)
    right = n - 0.5
    ax.annotate(f"leg {'low' if buy else 'high'}", (xl, ev["leg_low"]), xytext=(0, -14 if buy else 10),
                textcoords="offset points", ha="center", fontsize=8.5, color="#9333EA", zorder=8)
    ax.annotate(f"leg {'high' if buy else 'low'}", (xh, ev["leg_high"]), xytext=(0, 10 if buy else -14),
                textcoords="offset points", ha="center", fontsize=8.5, color="#9333EA", zorder=8)
    for y, col, lab in ((ev["leg_high"], "#C4C9D2", ""), (ev["entry"], "#2563EB", f"Entry 70.5%  {ev['entry']:.2f}"),
                        (ev["sl"], "#DC2626", f"SL  {ev['sl']:.2f}"), (ev["tp"], "#16A34A", f"{tp_label}  {ev['tp']:.2f}")):
        strong = bool(lab)
        ax.plot([min(xl, xh), right], [y, y], color=col, lw=1.8 if strong else 0.9, zorder=4)
        if strong:
            ax.text(right + 0.3, y, lab, fontsize=9.5, color=col, va="center", ha="left", fontweight="bold")
    for mt, mp, mc, ml in marks:                         # نقطه‌ی ورود / خروج
        mi = x(mt.floor("15min"))
        ax.scatter([mi], [mp], s=90, color=mc, edgecolor="black", zorder=9, marker="o")
        ax.annotate(ml, (mi, mp), xytext=(8, 0), textcoords="offset points", fontsize=9, fontweight="bold",
                    color=mc, va="center", zorder=9, bbox=dict(facecolor=BG, edgecolor="none", pad=1))
    ax.set_xlim(-1, n + 9)
    ax.set_ylim(lo - pad, hi + pad)
    step = max(1, n // 8)
    ax.set_xticks(range(0, n, step))
    ax.set_xticklabels([f"{t.tz_convert(TEHRAN):%H:%M}" for t in w.index[::step]], fontsize=8)
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(alpha=0.25)
    title = " ".join("".join(ch for ch in title if ord(ch) < 0x2000).split())      # بدون ایموجی (فونت ندارد)
    ax.set_title(title, fontsize=12, loc="left")
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=BG)
    plt.close(fig)
    return buf.getvalue()


def today_trades(m15, m1, now=None, start=None, pip=PIP, rrs=(1, 2), tf=15):
    """OTE طلا از ساعت ۰۰:۰۰ تهران امروز تا الان (کاربر، ۷ دسامبر: «یک دکمه که بگوید امروز چند ورود، چند TP، چند SL»).
    از روی کندل‌ها دوباره حساب می‌شود (نه از پیام‌های فرستاده‌شده)، پس با ری‌استارت ربات هم درست است.
    ورود = لمس سطح روی M1 (مثل پیام ✅)؛ بعد از ورود اولین برخورد به TP یا SL روی M1؛ کندلی که هر دو را بزند = SL؛
    در دقیقه‌ی ورود فقط SL حساب می‌شود. همه‌ی ستاپ‌ها (مثل پیام‌های ربات)، نه «یک معامله در هر زمان»."""
    now = now or pd.Timestamp.now(tz="UTC")
    day0 = start if start is not None else now.tz_convert(TEHRAN).normalize().tz_convert("UTC")
    armed, cancelled, filled = scan(m15, pip=pip)
    setups = {(x["side"], x["mss"]) for x in list(filled) + list(cancelled) + list(armed.values()) if x["mss"] >= day0
              and session_of(x["mss"] + pd.Timedelta(minutes=tf)) != "Off"}   # مثل ربات: در Off اعلام نمی‌شود
    trades = []
    cands = [(fx, fx["last"] + pd.Timedelta(minutes=tf), fx["last"] + pd.Timedelta(minutes=2 * tf)) for fx in filled]
    cands += [(s, s["last"] + pd.Timedelta(minutes=tf), now) for s in armed.values()]
    for s, a, b in cands:
        d = s["side"]
        w = m1[(m1.index >= a) & (m1.index < b)]
        hit = w[w.Low <= s["entry"]] if d > 0 else w[w.High >= s["entry"]]
        if not len(hit):
            continue
        t0 = hit.index[0]
        if t0 < day0:
            continue
        out = {}
        R = abs(s["entry"] - s["sl"])
        pairs = [("", s["tp"]), ("2", s["tp2"])] + [(f"_{rr:g}", round(s["entry"] + d * rr * R, 6)) for rr in rrs
                                                     if rr not in (1, 2)]
        for key, tpv in pairs:
            out["tp" + key] = tpv
            res, t1 = "open", None
            for t, r in m1[m1.index >= t0].iterrows():
                sl = r.Low <= s["sl"] if d > 0 else r.High >= s["sl"]
                tp = r.High >= tpv if d > 0 else r.Low <= tpv
                if sl:
                    res, t1 = "SL", t
                    break
                if tp and t > t0:
                    res, t1 = "TP", t
                    break
            out["result" + key], out["exit_t" + key] = res, t1
        trades.append(dict(s, entry_t=t0, **out))
    trades.sort(key=lambda x: x["entry_t"])
    return setups, trades


def today_text(m15, m1, sym="XAUUSD", now=None):
    now = now or pd.Timestamp.now(tz="UTC")
    setups, trades = today_trades(m15, m1, now)
    n_tp = sum(t["result"] == "TP" for t in trades)
    n_sl = sum(t["result"] == "SL" for t in trades)
    n_open = sum(t["result"] == "open" for t in trades)
    tm = lambda x: f"{x.tz_convert(TEHRAN):%H:%M}"
    lines = [f"📊 OTE today · {sym} M15 (00:00 → {tm(now)} Tehran)",
             f"⏳ Setups: {len(setups)}",
             f"📍 Entries: {len(trades)}",
             f"✅ TP: {n_tp}   ❌ SL: {n_sl}   ⏸ Open: {n_open}",
             f"💰 Result: {n_tp - n_sl:+d}R"]
    for t in trades:
        mark = {"TP": "✅ TP", "SL": "❌ SL", "open": "⏸ open"}[t["result"]]
        lines.append(f"{tm(t['entry_t'])} {'BUY ' if t['side'] > 0 else 'SELL'} {t['entry']:.2f} → {mark}"
                     + (f" {tm(t['exit_t'])}" if t["exit_t"] is not None else ""))
    lines.append("(all signals counted, also ones that overlapped; TP/SL from 1-min candles)")
    return "\n".join(lines)


def week_text(m15, m1, sym="XAUUSD", now=None, rr=None):
    """📊 OTE statement (user 25 Dec): today since 00:00 Tehran and this week since Monday 00:00 Tehran, at 1:1, 1:2 and
    the chat's own risk:reward, recomputed from the candles with the same rules as the live OTE signals."""
    from .gap import pip as _pip
    now = now or pd.Timestamp.now(tz="UTC")
    rr = float(rr or OTE_RR.get(sym, 1))
    rrs = sorted({1.0, 2.0, rr})
    loc = now.tz_convert(TEHRAN).normalize()
    day0 = loc.tz_convert("UTC")
    week0 = (loc - pd.Timedelta(days=loc.weekday())).tz_convert("UTC")
    first = max(m1.index[0], m15.index[min(30, len(m15) - 1)])
    name = {"XAUUSD": "GOLD", "US30": "DOW JONES", "NAS100": "NASDAQ"}.get(sym, sym)
    out = [f"📊 OTE statement · {name} M15 · no spread · your risk:reward {rr_txt(rr)}"]
    trades_w = []
    for lab, t0 in (("Today (since 00:00 Tehran)", day0), ("This week (since Monday 00:00 Tehran)", week0)):
        setups, trades = today_trades(m15, m1, now, start=t0, pip=_pip(sym), rrs=rrs)
        trades_w = trades
        out += ["", f"🗓 {lab}", f"⏳ Setups: {len(setups)}   📍 Entries: {len(trades)}"]
        for x in rrs:
            k = rkey(x)
            tp = sum(t["result" + k] == "TP" for t in trades)
            sl = sum(t["result" + k] == "SL" for t in trades)
            op = sum(t["result" + k] == "open" for t in trades)
            out.append(f"{'👉 ' if x == rr else ''}{rr_txt(x)} → ✅ TP {tp}   ❌ SL {sl}   ⏸ open {op}   "
                       f"💰 {x * tp - sl:+g}R")
        if t0 < first:
            out.append(f"(data only from {first.tz_convert(TEHRAN):%a %d %b %H:%M} Tehran)")
    mk = {"TP": "✅", "SL": "❌", "open": "⏸"}
    if trades_w:
        out += ["", "Trades this week (Tehran) · result at " + " / ".join(rr_txt(x) for x in rrs) + ":"]
        for t in trades_w:
            out.append(f"{t['entry_t'].tz_convert(TEHRAN):%a %d %H:%M} {'BUY ' if t['side'] > 0 else 'SELL'} "
                       f"{t['entry']:.2f} SL {t['sl']:.2f} → " + " / ".join(mk[t["result" + rkey(x)]] for x in rrs))
    out.append("(all signals counted, also overlapping ones; not in the Off session; TP/SL from 1-min candles, "
               "a candle touching both = SL)\nChange your risk:reward: /oterr dow 3  (or /oterr 3 for all)")
    return "\n".join(out)


OTE_RR = {"XAUUSD": 1, "US30": 2, "NAS100": 2}


def rkey(rr):
    """suffix of the result / exit / tp fields for a risk:reward (1 → '', 2 → '2', other → '_1.5')."""
    return "" if rr == 1 else "2" if rr == 2 else f"_{rr:g}"


def rr_txt(rr):
    return f"1:{rr:g}"       # gold 1:1, Dow / Nasdaq 1:2 (best in the tests, 25 Dec)


def week_pdf(m15, m1, sym="XAUUSD", now=None, rr=None):
    """📄 OTE PDF (user 25 Dec): every OTE trade since Monday 00:00 Tehran, wins and losses: page 1 = summary + table
    (1:1 and 1:2 results), then one page per trade (M15 picture with entry / SL / TP at the symbol's RR and the exit)."""
    import io
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from .gap import pip as _pip
    now = now or pd.Timestamp.now(tz="UTC")
    loc = now.tz_convert(TEHRAN).normalize()
    week0 = (loc - pd.Timedelta(days=loc.weekday())).tz_convert("UTC")
    rr = float(rr or OTE_RR.get(sym, 1))
    setups, trades = today_trades(m15, m1, now, start=week0, pip=_pip(sym), rrs=sorted({1.0, 2.0, rr}))
    name = {"XAUUSD": "GOLD", "US30": "DOW JONES", "NAS100": "NASDAQ"}.get(sym, sym)
    key = rkey(rr)
    nd = 2
    def stats(k, r):
        tp = sum(t["result" + k] == "TP" for t in trades); sl = sum(t["result" + k] == "SL" for t in trades)
        return tp, sl, sum(t["result" + k] == "open" for t in trades), r * tp - sl
    buf = io.BytesIO()
    with PdfPages(buf) as pdf:
        rows = [[str(i), f"{t['entry_t'].tz_convert(TEHRAN):%a %d %H:%M}", "BUY" if t["side"] > 0 else "SELL",
                 f"{t['entry']:.{nd}f}", f"{t['sl']:.{nd}f}", f"{t['tp' + key]:.{nd}f}",
                 t["result"], t["result2"], t["result" + key]] for i, t in enumerate(trades, 1)]
        per = 34
        for p0 in range(0, max(1, len(rows)), per):
            fig = plt.figure(figsize=(8.27, 11.69))
            if p0 == 0:
                a1, a2, a3 = stats("", 1), stats("2", 2), stats(key, rr)
                txt = (f"OTE M15 · {name} · since Monday {week0.tz_convert(TEHRAN):%d %b} 00:00 Tehran → "
                       f"{now.tz_convert(TEHRAN):%a %d %b %H:%M}\n"
                       f"Setups {len(setups)} · entries {len(trades)} · no spread\n"
                       f"1:1 → TP {a1[0]} · SL {a1[1]} · open {a1[2]} · {a1[3]:+d}R\n"
                       f"1:2 → TP {a2[0]} · SL {a2[1]} · open {a2[2]} · {a2[3]:+d}R\n"
                       f"YOUR {rr_txt(rr)} → TP {a3[0]} · SL {a3[1]} · open {a3[2]} · {a3[3]:+g}R\n"
                       f"Pictures below use {rr_txt(rr)}")
                fig.text(0.06, 0.95, txt, va="top", fontsize=10, family="monospace")
                top = 0.80
            else:
                top = 0.95
            chunk = rows[p0:p0 + per]
            if chunk:
                ax = fig.add_axes([0.04, 0.03, 0.92, top - 0.03]); ax.axis("off")
                tb = ax.table(cellText=chunk, colLabels=["#", "entry (Tehran)", "side", "entry", "SL", f"TP {rr_txt(rr)}",
                                                         "1:1", "1:2", rr_txt(rr)], loc="upper center", cellLoc="center")
                tb.auto_set_font_size(False); tb.set_fontsize(7.5); tb.scale(1, 1.25)
                for (r_, c_), cell in tb.get_celld().items():
                    if r_ > 0 and c_ >= 6:
                        v = cell.get_text().get_text()
                        cell.set_facecolor({"TP": "#DCFCE7", "SL": "#FEE2E2"}.get(v, "#F3F4F6"))
            elif p0 == 0:
                fig.text(0.06, 0.7, "No OTE trades this week yet.", fontsize=12)
            pdf.savefig(fig); plt.close(fig)
        for i, t in enumerate(trades, 1):
            res, xt = t["result" + key], t["exit_t" + key]
            ev = dict(t, tp=t["tp" + key])
            side = "BUY" if t["side"] > 0 else "SELL"
            lab = {"TP": "TP hit ✓", "SL": "SL hit ✗", "open": "open"}[res]
            marks = [(t["entry_t"], t["entry"], "#2563EB", "entry")]
            if xt is not None:
                marks.append((xt, ev["tp"] if res == "TP" else t["sl"], "#16A34A" if res == "TP" else "#DC2626", lab))
            try:
                png = picture(m15, ev, f"#{i} · {name} M15 · {side} · {t['entry_t'].tz_convert(TEHRAN):%a %d %H:%M} "
                              f"Tehran · {rr_txt(rr)} {res}", m1, end=xt if xt is not None else now, marks=marks,
                              tp_label=f"TP {rr_txt(rr)}")
                from PIL import Image
                im = Image.open(io.BytesIO(png)).convert("RGB")
                im = im.resize((im.width * 2 // 3, im.height * 2 // 3), Image.LANCZOS)
                import numpy as _np
                img = _np.asarray(im)
                fig = plt.figure(figsize=(11.69, 8.27))
                ax = fig.add_axes([0, 0.06, 1, 0.94]); ax.imshow(img); ax.axis("off")
                fig.text(0.03, 0.02, f"#{i} {side} · entry {t['entry']:.{nd}f} · SL {t['sl']:.{nd}f} · TP {rr_txt(rr)} "
                         f"{ev['tp']:.{nd}f} · result {rr_txt(rr)} {res} (1:1 {t['result']} / 1:2 {t['result2']})",
                         fontsize=10)
                pdf.savefig(fig); plt.close(fig)
            except Exception as e:
                print("ote pdf picture error:", e)
    return buf.getvalue(), len(trades)


def loser_pictures(m15, m1, trades):
    """عکس هر معامله‌ی امروز که به SL خورد (کاربر، ۷ دسامبر): ستاپ، ورود، SL، TP و نقطه‌ی خروج. [(png, caption)]."""
    out = []
    losers = [t for t in trades if t["result"] == "SL"]
    for i, t in enumerate(losers, 1):
        side = "BUY" if t["side"] > 0 else "SELL"
        et, xt = t["entry_t"].tz_convert(TEHRAN), t["exit_t"].tz_convert(TEHRAN)
        cap = (f"❌ SL #{i}/{len(losers)} · {side} · XAUUSD M15\n"
               f"📍 Entry {t['entry']:.2f} at {et:%H:%M} · 🛑 SL {t['sl']:.2f} hit at {xt:%H:%M}\n"
               f"🎯 TP was {t['tp']:.2f}   (risk ${t['risk']:.2f})")
        try:
            png = picture(m15, t, f"SL #{i} {side} XAUUSD M15  entry {et:%H:%M}  SL {xt:%H:%M} Tehran", m1,
                          end=t["exit_t"], marks=[(t["entry_t"], t["entry"], "#2563EB", "entry"),
                                                  (t["exit_t"], t["sl"], "#DC2626", "SL hit")])
            out.append((png, cap))
        except Exception as e:
            print("ote loser picture error:", e)
    return out
