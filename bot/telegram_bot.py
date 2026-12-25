"""ربات تلگرام: فقط ساختار بازار.

جفت (طلا، ماژورها، داوجونز) ← تایم‌فریم ← دو عکس: آخرین ۵۰۰ کندل با ساختار، و بزرگ‌نمایی دو ساختار آخر.
"""
import io
import json
import os
import threading
import time

import telebot
from telebot import types

from .config import MIN_BARS, PERIODS, STRUCTURE_BARS, STRUCTURE_SYMBOLS, TEHRAN, TIMEFRAMES, label
from .data import get_closed_candles

VERSION = "🧭 gold + Dow Jones + Nasdaq 1-min gap signals with your 5-min structure engine · 📊 statement"
MENU_STRUCTURE = "📐 Structure"
MENU_BACKTEST = "🧪 Gap backtest"
MENU_ALL = "🌍 All pairs"
MENU_ALERTS = "🔔 Gold gap alerts"
MENU_RUNNER = "🔥 Runner alerts"
MENU_RANGES = "📦 Range boxes"
MENU_OTE = "🎯 OTE signals"
MENU_TODAY = "📊 OTE today"
MENU_BIAS = "🧭 M5 structure gap signals"
MENU_STATEMENT = "📊 Statement"
MENU_SETTINGS = "⚙️ Settings"
MENU_ACCOUNT = "💰 My account this week"
MENU_PDF = "📄 Trades PDF"
MENU_OTE_STAT = "📊 OTE statement"
MENU_OTE_PDF = "📄 OTE PDF"
OTE_SYMS = ("XAUUSD", "US30", "NAS100")


def pd_now():
    import pandas as pd
    return pd.Timestamp.now(tz="Asia/Tehran")
PREFS_FILE = "prefs.json"                # تنظیمات هر چت: نمادها، ساعت‌ها، ریسک به ریوارد (با دیپلوی پاک می‌شود → پیش‌فرض)
BIAS_SYMS = ("XAUUSD", "US30", "NAS100")     # طلا، داوجونز، نزدک (کاربر، ۱۶ دسامبر: «نزدک رو اضافه کن»)
DEFAULT_PREFS = {"syms": list(BIAS_SYMS), "hours": {}, "rr": {}}   # rr = {نماد: عدد}؛ نبود = ۱
SYM_ALIASES = {"gold": "XAUUSD", "xauusd": "XAUUSD", "xau": "XAUUSD", "طلا": "XAUUSD", "گلد": "XAUUSD",
               "dow": "US30", "us30": "US30", "dj": "US30", "dowjones": "US30", "داو": "US30", "داوجونز": "US30",
               "nasdaq": "NAS100", "nas100": "NAS100", "nas": "NAS100", "us100": "NAS100", "ndx": "NAS100",
               "نزدک": "NAS100", "نسدک": "NAS100"}
SYM_LABEL = {"XAUUSD": "🥇 Gold", "US30": "📊 Dow Jones", "NAS100": "💻 Nasdaq"}
CLOSE_FILE = "close_subs.json"           # چت‌هایی که «فقط کلوز» را انتخاب کرده‌اند (با دیپلوی پاک می‌شود)
TF_FILE = "tf.json"                      # تایم ساختار / تریگر هر چت (با دیپلوی پاک می‌شود → M5 / M1)
DEFAULT_TF = (5, 1)
SESSIONS_FILE = "sessions.json"          # ساعت سشن‌ها برای هر چت (با دیپلوی پاک می‌شود → پیش‌فرض)
BIAS_FILE = "bias_subs.json"            # چت‌هایی که سیگنال گپ با ساختار M5 را روشن کرده‌اند (env BIAS_CHAT_IDS می‌ماند)
OTE_FILE = "ote_subs.json"              # چت‌هایی که سیگنال OTE را روشن کرده‌اند (با دیپلوی پاک می‌شود؛ env OTE_CHAT_IDS می‌ماند)
# هشدارهای لبه‌ی رنج و تغییر ساختار ۵ دقیقه (۲ دسامبر) هنوز تأیید نشده‌اند → پیش‌فرض خاموش
M5_ZONE_ALERTS = os.environ.get("M5_ZONE_ALERTS", "0") == "1"
# کاربر، ۱۱ دسامبر: «OTE را دیگر نمی‌خواهم، فقط همین (🧭) باشد» → هشدار گپ 🔔، رنج 📦، OTE 🎯 و 📊 خاموش‌اند
# (کدشان مانده؛ env ONLY_BIAS=0 همه را برمی‌گرداند).
ONLY_BIAS = os.environ.get("ONLY_BIAS", "1") == "1"
STRUCT_CHANGE_PICS = True               # ⚠️ عکس «ساختار ۵ دقیقه دارد عوض می‌شود» (کاربر، ۱۶ دسامبر)
M5_EVENT_PICS = False                   # عکس BOS / CHoCH ساختار — کاربر، ۱۴ دسامبر: «خاموش کن»
WEEKEND_BTC = False                     # کاربر، ۱۴ دسامبر: «فقط طلا و داوجونز»
RANGE_OFF_FILE = "range_off.json"       # چت‌هایی که رنج‌ها را در هشدار خاموش کرده‌اند (پیش‌فرض روشن؛ با دیپلوی پاک می‌شود)
RUNNER_FILE = "runner_subs.json"        # چت‌هایی که هشدار رانر را روشن کرده‌اند (با دیپلوی تازه پاک می‌شود)
ALERT_FILE = "alert_subs.json"          # چت‌هایی که هشدار گپ طلا را روشن کرده‌اند (با دیپلوی تازه پاک می‌شود)
ALERT_POLL = 15                         # ثانیه بین هر بار گرفتن کندل‌ها
HELP = ("🔔 Gap alerts only.\n"
        "Tap 🔔 Gold gap alerts to turn them on or off.\n"
        "• Gold: every 1-min gap (with the 5-min structure) and every 5-min gap.\n"
        "• Saturday and Sunday (Tehran time): Bitcoin 1-min and 5-min gaps too.\n\n"
        "🎯 OTE signals (separate button): gold 15-min OTE setup (Bitcoin on Saturday and Sunday) — get ready (entry / SL / TP), "
        "level moves, entry reached, cancelled.\n"
        "📊 OTE today: gold setups, entries, TP and SL since 00:00 Tehran.\n"
        "🧭 M5 structure gap signals: gold 1-min gap entries only in the direction of the 5-min BOS CHoCH structure — "
        "picture with entry, SL, TP and the 5-min structure band.")


BIAS_HELP = ("🧭 Gold, Dow Jones and Nasdaq 1-min gap signals in the direction of the 5-min structure.\n"
             "Tap 🧭 M5 structure gap signals to turn them on or off.\n"
             "Each signal = a picture with entry, SL and TP (your risk : reward) and a short caption (GOLD SELL + time). "
             "When TP is touched → another picture.\n"
             "⚙️ Settings — choose Gold / Dow / Nasdaq, your signal hours (Tehran) for each, and risk : reward (e.g. 1.47).\n"
             "📊 Statement — TP and SL since 00:00 Tehran today and since Monday, with any risk : reward.\n"
             "📄 Trades PDF — every trade of this week for one pair: table + one picture per trade.\n"
             "💰 My account this week — what your amount (default $1000, send any number) on Monday would be now: each pair alone and all together.\n"
             "🎯 OTE signals — gold, Dow, Nasdaq 15-min OTE (limit at 70.5% of the leg, SL beyond the leg, TP 1:1 and 1:2): get ready / entry / cancelled, text only.\n"
             "📊 OTE statement — OTE setups, entries, TP and SL today and since Monday, at 1:1 and 1:2, for each pair.\n"
             "📄 OTE PDF — every OTE trade of this week for one pair: table + one picture per trade.\n"
             "🎯 OTE risk:reward for each pair: /oterr dow 3 · /oterr 1.5 (all) · /oterr reset.")


def trigger_candles(sym, tf, n_bars=300):
    """کندل‌های تایم تریگر همراه کندل در حال تشکیل (ردیف آخر)."""
    from .config import ALL_SYMBOLS
    from .data import fetch_candles
    for tv in ALL_SYMBOLS[sym]:
        df, err = fetch_candles(tv, str(tf), n_bars, timeout=15)
        if df is not None and len(df) > 30:
            return df
    return None


class Telegram:
    LOSER_BATCH = 5                     # عکس باخت‌ها ۵تا ۵تا

    def __init__(self, token):
        self.losers = {}                # چت → آخرین بک‌تست M1: نماد، کندل‌ها، M5، باخت‌ها، بردها، رقم اعشار
        self.bot = telebot.TeleBot(token, parse_mode=None) if token else None
        self.alert_chats = self._load_alert_chats()
        self.range_off = self._load_alert_chats(RANGE_OFF_FILE, "RANGE_OFF_CHAT_IDS")
        self.runner_chats = self._load_alert_chats(RUNNER_FILE, "RUNNER_CHAT_IDS")
        self.ote_chats = self._load_alert_chats(OTE_FILE, "OTE_CHAT_IDS")
        self.bias_chats = self._load_alert_chats(BIAS_FILE, "BIAS_CHAT_IDS")
        self.sessions = self._load_sessions()
        self.tfs = self._load_json(TF_FILE)
        self.close_chats = self._load_alert_chats(CLOSE_FILE, "CLOSE_CHAT_IDS")
        self.prefs = self._load_json(PREFS_FILE)
        self.awaiting = {}              # چت → ("hours" | "rr", نماد): منتظر تایپ کاربر بعد از دکمه‌ی تنظیمات
        self.acct = {}                  # چت → [مبلغ شروع، ریسک ٪] برای 💰 (در حافظه)
        self.m5trade = {}               # نماد → M5TradeWatch (برچسب «اولین هم‌جهت / اولین خلاف جهت» در هشدار ۱ دقیقه)
        if self.bot:
            self._register_handlers()

    # ------------------------------------------------------------ دکمه‌ها
    def menu(self):
        """دکمه‌ی ثابت پایین چت."""
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
        if ONLY_BIAS:
            kb.add(types.KeyboardButton(MENU_BIAS))
            kb.row(types.KeyboardButton(MENU_STATEMENT), types.KeyboardButton(MENU_SETTINGS))
            kb.row(types.KeyboardButton(MENU_ACCOUNT), types.KeyboardButton(MENU_PDF))
            kb.row(types.KeyboardButton(MENU_OTE), types.KeyboardButton(MENU_OTE_STAT),   # OTE (کاربر، ۲۵ دسامبر)
                   types.KeyboardButton(MENU_OTE_PDF))
            return kb
        kb.add(types.KeyboardButton(MENU_ALERTS))          # فقط هشدار گپ (کاربر، ۲۲ نوامبر: «هیچ چیز دیگری نباشد»)
        kb.add(types.KeyboardButton(MENU_RANGES))          # رنج‌ها در هشدار: روشن/خاموش (کاربر، ۱ دسامبر)
        kb.add(types.KeyboardButton(MENU_OTE))             # سیگنال OTE ۱۵ دقیقه، جدا (کاربر، ۶ دسامبر)
        kb.add(types.KeyboardButton(MENU_TODAY))           # آمار OTE طلا از ۰۰:۰۰ تهران (کاربر، ۷ دسامبر)
        kb.add(types.KeyboardButton(MENU_BIAS))            # گپ ۱ دقیقه با جهت ساختار ۵ دقیقه (کاربر، ۱۱ دسامبر)
        return kb

    # ------------------------------------------------------------ هشدار گپ طلا
    @staticmethod
    def _load_alert_chats(path=None, env="ALERT_CHAT_IDS"):
        chats = {int(x) for x in os.environ.get(env, "").replace(" ", "").split(",") if x}
        try:
            with open(path or ALERT_FILE) as f:
                chats |= {int(x) for x in json.load(f)}
        except Exception:
            pass
        return chats

    def _save_alert_chats(self, path=None, chats=None):
        try:
            with open(path or ALERT_FILE, "w") as f:
                json.dump(sorted(self.alert_chats if chats is None else chats), f)
        except Exception as e:
            print("alert file error:", e)

    def toggle_alerts(self, chat_id, on=None):
        on = (chat_id not in self.alert_chats) if on is None else on
        (self.alert_chats.add if on else self.alert_chats.discard)(chat_id)
        self._save_alert_chats()
        self.bot.send_message(chat_id, "🔔 Gold M1 gap alerts are ON: a picture with the M5 structure each time a gap "
                                       "forms (candle 3 closed; not in the Off session). Tap again to turn off." if on else
                              "🔕 Gold gap alerts are OFF.")

    def toggle_ranges(self, chat_id):
        """کاربر، ۱ دسامبر: رنج‌ها در هشدار گپ، با امکان برگشت به حالت قبل با یک دکمه."""
        on = chat_id in self.range_off                    # الان خاموش است → روشن کن
        (self.range_off.discard if on else self.range_off.add)(chat_id)
        self._save_alert_chats(RANGE_OFF_FILE, self.range_off)
        self.bot.send_message(chat_id, "📦 Range boxes ON: gap pictures show the 1-min range (blue) and the 5-min range "
                                       "(grey) with their prices. Tap again to go back to the old picture." if on else
                              "📦 Range boxes OFF: gap pictures are back to the old style.")

    def toggle_ote(self, chat_id, on=None):
        on = (chat_id not in self.ote_chats) if on is None else on
        (self.ote_chats.add if on else self.ote_chats.discard)(chat_id)
        self._save_alert_chats(OTE_FILE, self.ote_chats)
        self.bot.send_message(chat_id, "🎯 OTE signals are ON (gold, Dow Jones, Nasdaq · 15-min): ⏳ get ready with entry / SL / TP 1:1 and 1:2, "
                                       "🔄 when the level moves, ✅ when price reaches the entry, ❌ when cancelled. "
                                       "Not in the Off session. Tap again to turn off." if on else "🔕 OTE signals are OFF.")

    def toggle_bias(self, chat_id, on=None):
        on = (chat_id not in self.bias_chats) if on is None else on
        (self.bias_chats.add if on else self.bias_chats.discard)(chat_id)
        self._save_alert_chats(BIAS_FILE, self.bias_chats)
        self.bot.send_message(chat_id, "🧭 M5 structure gap signals are ON (gold + Dow Jones + Nasdaq): every 1-min gap entry in the direction of "
                                       "the 5-min structure (none while it says WAIT), as a picture with entry, "
                                       "SL and TP 1:1. Not in the Off session. Tap again to turn off."
                              if on else "🔕 M5 structure gap signals are OFF.")

    def bias_tick(self, watch, cache, df=None, chats=None):
        """🧭 یک جفت تایم (ساختار / تریگر). کندل‌های ساختار (۱۰۰۰ تا) فقط بعد از بسته شدن کندل تازه گرفته می‌شوند،
        کندل‌های تریگر (با کندل در حال تشکیل) هر ۱۵ ثانیه. chats = چت‌هایی که این جفت تایم را انتخاب کرده‌اند."""
        import pandas as pd
        from .data import get_closed_candles
        chats = list(self.bias_chats) if chats is None else chats
        now = pd.Timestamp.now(tz="UTC")
        m5 = cache.get("m5")
        due = m5 is None or now >= m5.index[-1] + pd.Timedelta(minutes=2 * watch.htf)
        if due and now - cache.get("tried", now - pd.Timedelta(hours=1)) >= pd.Timedelta(seconds=20):
            cache["tried"] = now
            new = get_closed_candles(watch.sym, 1000, 100, interval=str(watch.htf), timeout=15)
            if new is not None and len(new):
                cache["m5"] = m5 = new
        if m5 is None:
            return
        if df is None or watch.ltf != 1:
            df = trigger_candles(watch.sym, watch.ltf)
        watch.m1 = self.m1_history(watch.sym, df if watch.ltf == 1 else None)
        for ev in watch.exits(df):                           # TP (با ریسک به ریوارد هر چت) خورد → عکس
            print("bias", ev.get("kind", "tp").upper(), watch.sym, watch.H, watch.L, ev["side"], ev["t_entry"], ev["hit_t"], ev["rr"], flush=True)
            to = [c for c, r in ev.get("to", {}).items() if r == ev["rr"]]
            self._send_pic(lambda ev=ev: watch.picture(ev), watch.tp_caption(ev), "bias " + ev.get("kind", "tp"), to)
        from .bias_alerts import with_rr
        for ev in watch.poll(df, m5):
            to = {c: self.rr_of(c, watch.sym) for c in chats if self.wants(c, watch.sym, ev["t_entry"], ev["session"])}
            print("bias signal", watch.sym, watch.H, watch.L, ev["side"], ev["t_entry"], ev["entry"], len(to), flush=True)
            ev["to"] = to
            ev["rrs"] = set(to.values())
            for rr in ev["rrs"]:
                g = with_rr(ev, rr)
                self._send_pic(lambda g=g: watch.picture(g), watch.caption(g), "bias",
                               [c for c, r in to.items() if r == rr])
        from .bias_alerts import ENGINE2
        if STRUCT_CHANGE_PICS and ENGINE2 and watch.m1 is not None and len(watch.m1):   # قانون‌های تازه (۲۳ دسامبر)
            evs, _ = watch.timeline(m5)
            last = cache.get("e2_last")
            if last is None:
                cache["e2_last"] = evs[-1][0] if evs else now
            else:
                from .config import session_of
                for ev in [e for e in evs if e[0] > last]:
                    cache["e2_last"] = ev[0]
                    if now - ev[0] > pd.Timedelta(minutes=10):
                        continue
                    print("bias engine2", watch.sym, ev[0], ev[1], ev[2], ev[3], flush=True)
                    sess = session_of(ev[0]) if watch.sessions else "Weekend"
                    to = [c for c in chats if self.wants(c, watch.sym, ev[0], sess)]
                    self._send_pic(lambda ev=ev: watch.change2_picture(ev), watch.change_caption(), "bias change", to)
        elif STRUCT_CHANGE_PICS and cache.get("chg_m5") is not m5:   # ⚠️ ساختار عوض می‌شود → عکس (کاربر، ۱۶ دسامبر)
            cache["chg_m5"] = m5
            st = watch.state_at(m5, now)
            ch = watch.change_of(st)
            first = "chg_key" not in cache
            if ch and ch[0] != cache.get("chg_key"):
                cache["chg_key"] = ch[0]
                if not first:
                    print("bias structure change", watch.sym, watch.H, ch[0], ch[2], flush=True)
                    from .config import session_of
                    tc = st["at_t"] + pd.Timedelta(minutes=watch.htf)       # بسته شدن کندل: فقط در ساعت‌های هر چت (کاربر، ۱۶ دسامبر)
                    sess = session_of(tc) if watch.sessions else "Weekend"
                    to = [c for c in chats if self.wants(c, watch.sym, tc, sess)]
                    self._send_pic(lambda: watch.change_picture(m5, st, ch), watch.change_caption(), "bias change", to)
            elif first:
                cache["chg_key"] = None
        if M5_EVENT_PICS and cache.get("m5_seen") is not m5:   # کاربر، ۱۴ دسامبر: خاموش                  # BOS / CHoCH تازه روی تایم ساختار → عکس آن تایم (کاربر، ۱۱ دسامبر)
            cache["m5_seen"] = m5
            for ev, st in watch.m5_events(m5):
                print("bias structure event", watch.H, ev[0], ev[1], flush=True)
                self._send_bias(lambda ss: watch.m5_picture(m5, st, ev, ss), watch.m5_caption(ev, st), "bias m5", chats)

    def m1_history(self, sym, df=None):
        """کندل‌های بسته‌ی ۱ دقیقه (تا ۶۰۰۰) برای قانون شکست فیک: بار اول ۵۰۰۰ تا، بعد هر بار با آخرین‌ها ادغام."""
        import pandas as pd
        from .data import get_closed_candles
        hist = getattr(self, "_m1h", {})
        self._m1h = hist
        old = hist.get(sym)
        if old is None:
            old = get_closed_candles(sym, 5000, 100, interval="1", timeout=20)
        if df is None:
            df = trigger_candles(sym, 1)
        if df is not None and len(df) > 1:
            new = df.iloc[:-1]                                  # بدون کندل در حال تشکیل
            old = new if old is None else pd.concat([old[old.index < new.index[0]], new]).tail(6000)
        hist[sym] = old
        return old

    def bias_ticks(self, state):
        """برای هر جفت تایم که دست‌کم یک چت انتخابش کرده یک BiasGapWatch (کاربر، ۱۱ دسامبر: «روی همین ربات بگذار»)."""
        from .bias_alerts import BiasGapWatch
        import pandas as pd
        from .config import is_weekend_tehran
        syms = list(BIAS_SYMS)                             # داوجونز (۱۴ دسامبر) و نزدک (۱۶ دسامبر) هم
        if WEEKEND_BTC and is_weekend_tehran(pd.Timestamp.now(tz="UTC")):   # بیت‌کوین فقط شنبه و یکشنبه تهران، ۲۴ ساعته (کاربر، ۱۲ دسامبر)
            syms.append("BTCUSD")
        groups = {}
        for sym in syms:
            for chat in list(self.bias_chats):
                if sym not in self.pref(chat)["syms"] and sym != "BTCUSD":
                    continue
                groups.setdefault((sym,) + tuple(self.tfs.get(chat, DEFAULT_TF)), []).append(chat)
        for key in list(state):
            if key not in groups:
                del state[key]                              # کسی این جفت را نمی‌خواهد: از نو شروع شود
        for key, chats in groups.items():
            if key not in state:
                state[key] = (BiasGapWatch(key[0], sessions=key[0] != "BTCUSD", htf=key[1], ltf=key[2]), {})
            try:
                self.bias_tick(*state[key], chats=chats)
            except Exception as e:
                print("bias alert error:", key, e)

    def set_close(self, chat_id, text):
        """از ۱۴ دسامبر موتور ساختار کاربر همیشه فقط با کلوز است؛ /close دیگر انتخابی ندارد."""
        self.bot.send_message(chat_id, "🕯 The structure engine now always works with candle CLOSES (a wick never "
                                       "breaks a level). /close has no setting any more.")

    # ------------------------------------------------------------ ⚙️ تنظیمات هر چت (کاربر، ۱۴ دسامبر)
    def pref(self, chat):
        p = dict(DEFAULT_PREFS)
        p.update(self.prefs.get(chat) or {})
        if not isinstance(p["rr"], dict):                # نسخه‌ی قبلی: یک عدد برای همه
            p["rr"] = {s: float(p["rr"]) for s in BIAS_SYMS}
        return p

    def rr_of(self, chat, sym):
        return float(self.pref(chat)["rr"].get(sym, 1.0))

    def wants(self, chat, sym, t, session):
        """این چت این سیگنال را می‌خواهد؟ نماد انتخاب شده + داخل ساعت‌هایش (اگر ساعت نداده: هر ساعتی جز سشن Off)."""
        from .bias_alerts import in_windows
        p = self.pref(chat)
        if sym not in p["syms"] and sym != "BTCUSD":
            return False
        hrs = p["hours"].get(sym)
        return in_windows(t, hrs) if hrs else session != "Off"

    def _set_pref(self, chat, **kw):
        p = self.pref(chat)
        p.update(kw)
        self.prefs[chat] = p
        self._save_json(PREFS_FILE, self.prefs)

    def _send_pic(self, render, cap, label, chats):
        if not chats:
            return
        try:
            pic = render()
        except Exception as e:
            print(f"{label} picture error:", e)
            pic = None
        for chat in chats:
            try:
                if pic:
                    self.bot.send_photo(chat, pic, caption=cap)
                else:
                    self.bot.send_message(chat, cap)
            except Exception as e:
                print(f"{label} send error:", chat, e)

    def settings_text(self, chat):
        from .bias_alerts import rr_txt, tf_name
        p = self.pref(chat)
        lines = []
        for sym in BIAS_SYMS:
            if sym not in p["syms"]:
                lines.append(f"{SYM_LABEL[sym]}: OFF")
                continue
            hrs = p["hours"].get(sym)
            lines.append(f"{SYM_LABEL[sym]}: ON\n   🕒 hours: {', '.join(hrs) + ' Tehran' if hrs else 'all sessions (not Off)'}"
                         f"\n   🎯 risk : reward {rr_txt(self.rr_of(chat, sym))}")
        a, b = self.tfs.get(chat, DEFAULT_TF)
        return ("⚙️ Your settings\n\n" + "\n".join(lines) +
                f"\n\n⏱ Structure {tf_name(a)} · gaps {tf_name(b)}\n"
                "Signals come only in your hours; TP on the picture, the \"TP touched\" picture and the statement use "
                "that pair's risk : reward. Tap a button below to change.")

    def settings_kb(self, chat):
        p = self.pref(chat)
        kb = types.InlineKeyboardMarkup()
        for s in BIAS_SYMS:                                # یک ردیف برای هر نماد: روشن/خاموش · ساعت · ریسک به ریوارد
            kb.row(types.InlineKeyboardButton(f"{SYM_LABEL[s]} {'✅' if s in p['syms'] else '❌'}", callback_data=f"set:sym:{s}"),
                   types.InlineKeyboardButton("🕒 hours", callback_data=f"set:askh:{s}"),
                   types.InlineKeyboardButton("🎯 risk:reward", callback_data=f"set:askr:{s}"))
        kb.row(types.InlineKeyboardButton("↩️ Reset all", callback_data="set:reset"))
        return kb

    def show_settings(self, chat, text=""):
        parts = text.split()[1:]
        if parts and parts[0].lower() == "reset":
            self.prefs.pop(chat, None)
            self.tfs.pop(chat, None)
            self._save_json(PREFS_FILE, self.prefs)
            self._save_json(TF_FILE, self.tfs)
        self.bot.send_message(chat, self.settings_text(chat), reply_markup=self.settings_kb(chat))

    @staticmethod
    def _num(x):
        rr = round(float(x.replace("1:", "").replace(",", ".").replace("٫", ".").translate(
            str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))), 2)
        assert 0.1 <= rr <= 20
        return rr

    def _apply_rr(self, chat, sym, txt):
        from .bias_alerts import rr_txt
        try:
            rr = self._num(txt)
        except Exception:
            self.bot.send_message(chat, "⚠️ Send a number like 1.47 (risk : reward 1:1.47).")
            return False
        d = dict(self.pref(chat)["rr"])
        for s_ in ([sym] if sym else list(BIAS_SYMS)):
            d[s_] = rr
        self._set_pref(chat, rr=d)
        self.bot.send_message(chat, f"✅ {SYM_LABEL[sym] if sym else 'All'} risk : reward = {rr_txt(rr)}\n\n"
                              + self.settings_text(chat), reply_markup=self.settings_kb(chat))
        return True

    def _apply_hours(self, chat, sym, rest):
        from .bias_alerts import parse_hours
        fa = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
        rest = [x.translate(fa).replace(".", ":").replace("تا", "-") for x in rest]
        rest = [x for x in " ".join(rest).replace(" - ", "-").replace(",", " ").split() if x]
        hours = dict(self.pref(chat)["hours"])
        if not rest or rest[0].lower() in ("all", "reset", "off", "همه"):
            hours.pop(sym, None)
        else:
            bad = [x for x in rest if not parse_hours(x)]
            if bad:
                self.bot.send_message(chat, f"⚠️ Not a time range: {' '.join(bad)} · send like 15:30-17:30 "
                                            "(two ranges: 10:30-12:30 15:30-17:30 · all hours: all)")
                return False
            hours[sym] = rest
        syms = list(self.pref(chat)["syms"])
        if sym not in syms:
            syms.append(sym)
        self._set_pref(chat, hours=hours, syms=syms)
        self.bot.send_message(chat, "✅ Saved.\n\n" + self.settings_text(chat), reply_markup=self.settings_kb(chat))
        return True

    def set_rr(self, chat, text):
        """/rr 1.47 (هر دو) · /rr gold 1.47 · /rr dow 2"""
        parts = text.split()[1:]
        sym = SYM_ALIASES.get(parts[0].lower()) if parts else None
        if sym:
            parts = parts[1:]
        if not parts:
            self.bot.send_message(chat, "⚠️ Write it like: /rr gold 1.47 · /rr dow 2")
            return
        self._apply_rr(chat, sym, parts[0])

    def set_hours(self, chat, text):
        parts = text.split()[1:]
        sym = SYM_ALIASES.get(parts[0].lower()) if parts else None
        if not sym:
            self.bot.send_message(chat, "⚠️ Write it like: /hours gold 15:30-17:30 · /hours dow 18:00-19:00 · /hours gold all")
            return
        self._apply_hours(chat, sym, parts[1:])

    def take_typed(self, chat, text):
        """جواب تایپ‌شده بعد از دکمه‌ی 🕒 / 🎯 تنظیمات. True = مصرف شد."""
        w = self.awaiting.get(chat)
        if not w:
            return False
        kind, sym = w
        if kind == "acct":                                       # another amount for 💰 (kept waiting until another button)
            try:
                amt, r = self._acct_args(text)
            except Exception:
                return False                                     # not a number → normal handling
            self.account(chat, r, amt)
            return True
        ok = self._apply_hours(chat, sym, text.split()) if kind == "hours" else self._apply_rr(chat, sym, text.strip())
        if ok:
            self.awaiting.pop(chat, None)
        return True

    def on_settings_button(self, c):
        chat = c.message.chat.id
        _, kind, *val = c.data.split(":")
        p = self.pref(chat)
        if kind == "askh":
            self.awaiting[chat] = ("hours", val[0])
            self.bot.answer_callback_query(c.id)
            self.bot.send_message(chat, f"🕒 {SYM_LABEL[val[0]]} — send the signal hours in Tehran time, like:\n"
                                        "15:30-17:30\n(two ranges: 10:30-12:30 15:30-17:30 · every session: all)")
            return
        if kind == "askr":
            self.awaiting[chat] = ("rr", val[0])
            self.bot.answer_callback_query(c.id)
            self.bot.send_message(chat, f"🎯 {SYM_LABEL[val[0]]} — send the risk : reward number, like 1.47 "
                                        "(1 = 1:1, 2 = 1:2)")
            return
        if kind == "sym":
            syms = list(p["syms"])
            if val[0] in syms:
                if len(syms) == 1:
                    self.bot.answer_callback_query(c.id, "At least one must stay on.")
                    return
                syms.remove(val[0])
            else:
                syms.append(val[0])
            self._set_pref(chat, syms=syms)
        elif kind == "reset":
            self.prefs.pop(chat, None)
            self.tfs.pop(chat, None)
            self.awaiting.pop(chat, None)
            self._save_json(PREFS_FILE, self.prefs)
            self._save_json(TF_FILE, self.tfs)
        self.bot.answer_callback_query(c.id, "Saved ✅")
        try:
            self.bot.edit_message_text(self.settings_text(chat), chat, c.message.message_id,
                                       reply_markup=self.settings_kb(chat))
        except Exception:
            pass

    def week_trades(self, chat_id, rr=None, syms=None, frames=None):
        """replay since Monday 00:00 Tehran for the chat's symbols, hours and risk:reward
        → (parts [(sym, trades, first, rr)], errors [text], htf, ltf, now).
        frames = {} → also keeps each symbol's trigger candles there and the full signals in the trades (📄 PDF)."""
        import pandas as pd
        from .bias_alerts import period_starts, replay_trades
        from .config import is_weekend_tehran
        htf, ltf = self.tfs.get(chat_id, DEFAULT_TF)
        now = pd.Timestamp.now(tz="UTC")
        _, week = period_starts(now)
        mins = (now - week).total_seconds() / 60
        n_t = int(min(10000, mins / ltf + 400))
        n_s = int(min(5000, mins / htf + 1100))
        p = self.pref(chat_id)
        if syms is None:
            syms = [x for x in BIAS_SYMS if x in p["syms"]] + (
                ["BTCUSD"] if WEEKEND_BTC and is_weekend_tehran(now) else [])
        parts, errs = [], []
        for sym in syms:
            try:
                trig = get_closed_candles(sym, n_t, 100, interval=str(ltf))
                struct = get_closed_candles(sym, n_s, 100, interval=str(htf))
                if trig is None or struct is None:
                    errs.append(f"📊 {sym}: no data now, try again.")
                    continue
                rr_ = self.rr_of(chat_id, sym) if rr is None else rr
                tr = replay_trades(sym, trig, struct, htf, ltf, sessions=sym != "BTCUSD", rr=rr_,
                                   keep=frames is not None)
                if frames is not None:
                    frames[sym] = trig
                tr = [x for x in tr if self.wants(chat_id, sym, x["t"], x["session"])]   # فقط ساعت‌های این چت
                first = max(trig.index[0], struct.index[min(50, len(struct) - 1)] + pd.Timedelta(minutes=htf))
                parts.append((sym, tr, first, rr_))
            except Exception as e:
                print("statement error:", sym, e)
                errs.append(f"📊 {sym}: error, try again.")
        return parts, errs, htf, ltf, now

    def statement(self, chat_id, rr=None):
        """📊 TP / SL از ۰۰:۰۰ تهران امروز و از ۰۰:۰۰ دوشنبه — از نو با همان قوانین روی کندل‌ها حساب می‌شود."""
        def run():
            from .bias_alerts import statement_text, rr_txt, tf_name
            try:
                self.bot.send_message(chat_id, "⏳ Statement…")
            except Exception:
                pass
            parts, errs, htf, ltf, now = self.week_trades(chat_id, rr)
            p = self.pref(chat_id)
            txt = [statement_text(sym, tr, first, now, rr_, p["hours"].get(sym)) for sym, tr, first, rr_ in parts] + errs
            kb = types.InlineKeyboardMarkup()
            kb.row(*[types.InlineKeyboardButton(f"1:{r:g}", callback_data=f"st:{r:g}") for r in (1.0, 1.5, 2.0, 3.0)])
            self.bot.send_message(chat_id, "\n\n".join(txt) + f"\n\n🧭 {tf_name(htf)} structure · {tf_name(ltf)} gaps · "
                                  "SL = −1R, TP = +risk:reward R (no spread). "
                                  "Recomputed from the candles with the same rules.\n"
                                  "Another risk : reward for both: tap below or write /statement 1.47", reply_markup=kb)
        threading.Thread(target=run, daemon=True).start()

    def pdf_menu(self, chat_id):
        """📄 choose a symbol → PDF of every trade this week."""
        p = self.pref(chat_id)
        syms = [x for x in BIAS_SYMS if x in p["syms"]] or list(BIAS_SYMS)
        kb = types.InlineKeyboardMarkup()
        kb.row(*[types.InlineKeyboardButton(SYM_LABEL.get(x, x), callback_data=f"pdf:{x}") for x in syms])
        self.bot.send_message(chat_id, "📄 Which one? A PDF of every trade this week (since Monday 00:00 Tehran): "
                              "summary, table, and one picture per trade — with your hours and risk : reward.",
                              reply_markup=kb)

    def trades_pdf(self, chat_id, sym):
        def run():
            from .bias_alerts import trades_pdf, NAMES
            try:
                self.bot.send_message(chat_id, f"⏳ {NAMES.get(sym, sym)} PDF… (1–3 minutes)")
            except Exception:
                pass
            frames = {}
            try:
                parts, errs, htf, ltf, now = self.week_trades(chat_id, syms=[sym], frames=frames)
                if not parts:
                    self.bot.send_message(chat_id, "\n".join(errs) or "No data now, try again.")
                    return
                _, tr, first, rr_ = parts[0]
                data = trades_pdf(sym, tr, frames[sym], now, rr_, self.pref(chat_id)["hours"].get(sym), htf, ltf, first)
                bio = io.BytesIO(data)
                bio.name = f"{NAMES.get(sym, sym).replace(' ', '_')}_week_{now.tz_convert('Asia/Tehran'):%Y-%m-%d}.pdf"
                self.bot.send_document(chat_id, bio, caption=f"📄 {NAMES.get(sym, sym)} · all trades this week")
            except Exception as e:
                print("pdf error:", sym, e)
                try:
                    self.bot.send_message(chat_id, "⚠️ PDF error, try again.")
                except Exception:
                    pass
        threading.Thread(target=run, daemon=True).start()

    @staticmethod
    def _acct_args(text):
        """'5000' / '5000 2' / '$5,000 2%' / Persian digits → (amount or None, risk or None); bad → ValueError"""
        fa = str.maketrans("۰۱۲۳۴۵۶۷۸۹٫", "0123456789.")
        xs = [x for x in text.translate(fa).replace("$", " ").replace("%", " ").replace("دلار", " ").split() if x]
        if not xs or len(xs) > 2:
            raise ValueError
        amt = float(xs[0].replace(",", ""))
        risk = float(xs[1].replace(",", ".")) if len(xs) > 1 else None
        if not 1 <= amt <= 1e9 or (risk is not None and not 0.05 <= risk <= 50):
            raise ValueError
        return amt, risk

    def account(self, chat_id, risk_pct=None, amount=None):
        """💰 amount on Monday 00:00 Tehran → now: each symbol alone and all together (chat's hours and risk:reward).
        Amount and risk % are remembered per chat (in memory); after the answer the chat may type another amount."""
        cur = self.acct.setdefault(chat_id, [1000.0, 1.0])
        if amount is not None:
            cur[0] = amount
        if risk_pct is not None:
            cur[1] = risk_pct
        amount, risk_pct = cur

        def run():
            from .bias_alerts import account_text
            try:
                self.bot.send_message(chat_id, f"⏳ ${amount:,.0f} account…")
            except Exception:
                pass
            parts, errs, _, _, now = self.week_trades(chat_id)
            txt = account_text(parts, now, amount, risk_pct) if parts else "No data now, try again."
            kb = types.InlineKeyboardMarkup()
            kb.row(*[types.InlineKeyboardButton(f"risk {r:g}%", callback_data=f"ac:{r:g}") for r in (0.5, 1.0, 2.0, 3.0)])
            self.awaiting[chat_id] = ("acct", None)
            self.bot.send_message(chat_id, "\n".join([txt] + errs) + "\n\nYour pairs, hours and risk : reward from ⚙️ "
                                  "Settings · SL = full risk, TP = risk × risk:reward (no spread, no commission).\n"
                                  "✍️ Another amount: just send it, e.g. 5000 — or amount and risk %, e.g. 5000 2\n"
                                  "Other risk per trade: tap below", reply_markup=kb)
        threading.Thread(target=run, daemon=True).start()

    def set_tf(self, chat_id, text):
        """/tf M15 M5 = ساختار M15، تریگر M5. /tf = نمایش. /tf reset = M5 / M1."""
        from .bias_alerts import TFS, tf_name
        parts = [x.upper() for x in text.split()[1:]]
        msg = ""
        if parts and parts[0] == "RESET":
            self.tfs.pop(chat_id, None)
            msg = "↩️ Back to the default.\n"
        elif len(parts) >= 2:
            a, b = TFS.get(parts[0]), TFS.get(parts[1])
            if not a or not b:
                msg = "⚠️ Timeframes: M1 M5 M15 M30 H1 H4. Example: /tf M15 M5\n"
            elif a <= b:
                msg = "⚠️ The structure timeframe must be higher than the trigger timeframe. Example: /tf H1 M5\n"
            else:
                self.tfs[chat_id] = [a, b]
                msg = "✅ Saved.\n"
        elif parts:
            msg = "⚠️ Write two timeframes: structure then trigger. Example: /tf M15 M5\n"
        self._save_json(TF_FILE, self.tfs)
        a, b = self.tfs.get(chat_id, DEFAULT_TF)
        self.bot.send_message(chat_id, f"{msg}🧭 Structure (BOS CHoCH): {tf_name(a)} · Trigger (gaps): {tf_name(b)}\n\n"
                                       "Change: /tf H1 M5 (first = structure, second = trigger) · /tf reset (M5 M1)\n"
                                       "Timeframes: M1 M5 M15 M30 H1 H4. Backtested: M5>M1, M15>M5, H1>M5, H1>M15 (only H1>M15 was positive, small).")

    def _save_json(self, path, d):
        try:
            with open(path, "w") as f:
                json.dump({str(k): v for k, v in d.items()}, f)
        except Exception as e:
            print(path, "file error:", e)

    @staticmethod
    def _load_json(path):
        try:
            with open(path) as f:
                return {int(k): v for k, v in json.load(f).items()}
        except Exception:
            return {}

    def _send_bias(self, render, cap, label, chats=None):
        """یک عکس برای هر تنظیم سشن متفاوت (هر چت ساعت سشن خودش را دارد)."""
        pics = {}
        for chat in list(self.bias_chats) if chats is None else chats:
            ss = self.sessions.get(chat)
            key = json.dumps(ss, sort_keys=True)
            if key not in pics:
                try:
                    pics[key] = render(ss)
                except Exception as e:
                    print(f"{label} picture error:", e)
                    pics[key] = None
            try:
                if pics[key]:
                    self.bot.send_photo(chat, pics[key], caption=cap)
                else:
                    self.bot.send_message(chat, cap)
            except Exception as e:
                print(f"{label} send error:", chat, e)

    def set_sessions(self, chat_id, text):
        """/sessions london 11:30-20:30 · /sessions newyork 16:30-01:30 · /sessions stocks 18:00-00:30 ·
        /sessions reset — ساعت تهران (کاربر، ۱۱ دسامبر)."""
        from .bias_alerts import DEFAULT_SESSIONS, parse_hours
        names = {"london": "London", "newyork": "New York", "ny": "New York", "stocks": "US stocks",
                 "stock": "US stocks", "nyse": "US stocks"}
        parts = text.split()[1:]
        cur = dict(self.sessions.get(chat_id) or DEFAULT_SESSIONS)
        msg = ""
        if parts and parts[0].lower() == "reset":
            self.sessions.pop(chat_id, None)
            cur = dict(DEFAULT_SESSIONS)
            msg = "↩️ Back to the default hours.\n"
        elif len(parts) >= 2:
            name = names.get(parts[0].lower().replace("-", "").replace("_", ""))
            hm = parse_hours("".join(parts[1:]))
            if not name or not hm:
                msg = "⚠️ Write it like: /sessions london 11:30-20:30 (names: london, newyork, stocks)\n"
            else:
                cur[name] = "".join(parts[1:])
                self.sessions[chat_id] = cur
                msg = f"✅ {name} set to {cur[name]} Tehran.\n"
        self._save_sessions()
        lines = "\n".join(f"• {k}: {v}" for k, v in cur.items())
        self.bot.send_message(chat_id, f"{msg}🕒 Session hours (Tehran time) on the pictures:\n{lines}\n\n"
                                       "Change: /sessions london 11:30-20:30 · /sessions newyork 16:30-01:30 · "
                                       "/sessions stocks 18:00-00:30 · /sessions reset")

    def _save_sessions(self):
        try:
            with open(SESSIONS_FILE, "w") as f:
                json.dump({str(k): v for k, v in self.sessions.items()}, f)
        except Exception as e:
            print("sessions file error:", e)

    @staticmethod
    def _load_sessions():
        try:
            with open(SESSIONS_FILE) as f:
                return {int(k): v for k, v in json.load(f).items()}
        except Exception:
            return {}

    def ote_today(self, chat_id):
        """📊 OTE طلا امروز (از ۰۰:۰۰ تهران): چند ستاپ، چند ورود، چند TP / SL؛ بعد عکس هر معامله‌ی SL خورده."""
        from .data import get_closed_candles
        from .gap_alerts import live_candles
        from .ote_alerts import today_text
        try:
            m15 = get_closed_candles("XAUUSD", 400, 50, interval="15", timeout=20)
            m1 = live_candles(n_bars=1500, timeout=20)
            if m15 is None or m1 is None:
                raise RuntimeError("no data")
            self.bot.send_message(chat_id, today_text(m15, m1))
        except Exception as e:
            print("ote today error:", e)
            self.bot.send_message(chat_id, "⚠️ Could not get gold candles right now, try again in a minute.")
            return
        # عکس معامله‌های SL خورده دیگر فرستاده نمی‌شود (کاربر، ۱۱ دسامبر: «OTE دیگر عکس نفرست»)

    def ote_week(self, chat_id):
        """📊 OTE statement: today + this week, gold / Dow / Nasdaq, 1:1 and 1:2 (کاربر، ۲۵ دسامبر)."""
        def run():
            from .data import get_closed_candles
            from .ote_alerts import week_text
            try:
                self.bot.send_message(chat_id, "⏳ OTE statement…")
            except Exception:
                pass
            for sym in OTE_SYMS:
                try:
                    m15 = get_closed_candles(sym, 800, 50, interval="15", timeout=30)
                    m1 = get_closed_candles(sym, 8000, 100, interval="1", timeout=60)
                    if m15 is None or m1 is None:
                        raise RuntimeError("no data")
                    txt = week_text(m15, m1, sym, rr=self.ote_rr(chat_id, sym))
                except Exception as e:
                    print("ote week error:", sym, e)
                    self.bot.send_message(chat_id, f"⚠️ {sym}: could not get candles right now, try again in a minute.")
                    continue
                while txt:
                    cut = txt[:3900].rfind("\n") if len(txt) > 3900 else len(txt)
                    self.bot.send_message(chat_id, txt[:cut])
                    txt = txt[cut:].lstrip("\n")
        threading.Thread(target=run, daemon=True).start()

    def ote_rr(self, chat, sym):
        from .ote_alerts import OTE_RR
        return float((self.prefs.get(chat) or {}).get("ote_rr", {}).get(sym, OTE_RR.get(sym, 1)))

    def set_ote_rr(self, chat, text):
        """/oterr 3 (all) · /oterr dow 3 · /oterr reset"""
        from .ote_alerts import OTE_RR
        xs = text.split()[1:]
        p = self.prefs.setdefault(chat, {})
        cur = dict(p.get("ote_rr", {}))
        try:
            if xs and xs[0].lower() == "reset":
                cur = {}
            elif len(xs) == 1:
                v = self._num(xs[0]); cur = {s: v for s in OTE_SYMS}
            elif len(xs) == 2 and SYM_ALIASES.get(xs[0].lower()) in OTE_SYMS:
                cur[SYM_ALIASES[xs[0].lower()]] = self._num(xs[1])
            elif xs:
                raise ValueError
        except Exception:
            self.bot.send_message(chat, "⚠️ Like this: /oterr 3  (all)  ·  /oterr dow 3  ·  /oterr gold 1.5  ·  /oterr reset")
            return
        p["ote_rr"] = cur
        self._save_json(PREFS_FILE, self.prefs)
        self.bot.send_message(chat, "🎯 OTE risk:reward (signals, 📊 OTE statement, 📄 OTE PDF):\n" + "\n".join(
            f"{SYM_LABEL.get(s, s)}: 1:{self.ote_rr(chat, s):g}" for s in OTE_SYMS) +
            "\nChange: /oterr dow 3 · /oterr 3 (all) · /oterr reset")

    def ote_pdf_menu(self, chat_id):
        kb = types.InlineKeyboardMarkup()
        kb.row(*[types.InlineKeyboardButton(SYM_LABEL.get(x, x), callback_data=f"otepdf:{x}") for x in OTE_SYMS])
        self.bot.send_message(chat_id, "📄 OTE PDF — which one? Every OTE trade since Monday 00:00 Tehran (wins and "
                              "losses): table with 1:1, 1:2 and your risk:reward + one picture per trade.\n"
                              "Your risk:reward: " + " · ".join(f"{SYM_LABEL.get(s, s)} 1:{self.ote_rr(chat_id, s):g}"
                                                               for s in OTE_SYMS) + "\nChange: /oterr dow 3", reply_markup=kb)

    def ote_pdf(self, chat_id, sym):
        def run():
            from .data import get_closed_candles
            from .ote_alerts import week_pdf
            name = {"XAUUSD": "GOLD", "US30": "DOW JONES", "NAS100": "NASDAQ"}.get(sym, sym)
            try:
                self.bot.send_message(chat_id, f"⏳ {name} OTE PDF… (about a minute)")
                m15 = get_closed_candles(sym, 800, 50, interval="15", timeout=30)
                m1 = get_closed_candles(sym, 8000, 100, interval="1", timeout=60)
                if m15 is None or m1 is None:
                    raise RuntimeError("no data")
                data, n = week_pdf(m15, m1, sym, rr=self.ote_rr(chat_id, sym))
                bio = io.BytesIO(data)
                bio.name = f"OTE_{name.replace(' ', '_')}_week_{pd_now():%Y-%m-%d}.pdf"
                self.bot.send_document(chat_id, bio, caption=f"📄 OTE · {name} · {n} trades this week")
            except Exception as e:
                print("ote pdf error:", sym, e)
                try:
                    self.bot.send_message(chat_id, "⚠️ OTE PDF error, try again in a minute.")
                except Exception:
                    pass
        threading.Thread(target=run, daemon=True).start()

    def ote_tick(self, watch, cache, m1=None):
        """sym = watch.sym (طلا یا بیت‌کوین، کاربر ۶ دسامبر: «بیت‌کوین هم فقط همان ۱۵»)."""
        """OTE ۱۵ دقیقه: کندل‌های M15 فقط وقتی کندل تازه‌ای بسته شده (یا هر ۲ دقیقه تا برسد) گرفته می‌شوند."""
        import pandas as pd
        from .data import get_closed_candles
        from .gap_alerts import live_candles
        now = pd.Timestamp.now(tz="UTC")
        m15 = cache.get("m15")
        due = m15 is None or now >= m15.index[-1] + pd.Timedelta(minutes=30)
        if due and now - cache.get("tried", now - pd.Timedelta(hours=1)) >= pd.Timedelta(seconds=60):
            cache["tried"] = now
            new = get_closed_candles(watch.sym, 400, 50, interval="15", timeout=15)
            from .data import LAST_SOURCE
            print("OTE m15 fetch", watch.sym, LAST_SOURCE.get(watch.sym), None if new is None else new.index[-1],
                  flush=True)
            if new is not None and len(new):
                cache["m15"] = m15 = new
        if m15 is None:
            return
        if m1 is None:
            m1 = live_candles(watch.sym, n_bars=60)
        for kind, ev in watch.poll(m15, m1, now):
            for chat in list(self.ote_chats):
                try:
                    self.bot.send_message(chat, watch.caption(kind, ev, now, rr=self.ote_rr(chat, watch.sym)))
                except Exception as e:
                    print("ote send error:", chat, e)

    def toggle_runner(self, chat_id, on=None):
        on = (chat_id not in self.runner_chats) if on is None else on
        (self.runner_chats.add if on else self.runner_chats.discard)(chat_id)
        self._save_alert_chats(RUNNER_FILE, self.runner_chats)
        self.bot.send_message(chat_id, "🔥 Runner alerts are ON: after a gold 5-min gap, the first 1-min gap the same "
                                       "way (before the 5-min entry triggers) sends a picture labelled 'Possible "
                                       "runner'. Tap again to turn off." if on else "🔕 Runner alerts are OFF.")

    def runner_tick(self, watcher, df):
        for _, ev in watcher.poll(df):
            try:
                png = watcher.picture(ev)
            except Exception as e:
                print("runner picture error:", e)
                png = None
            for chat in list(self.runner_chats):
                try:
                    if png:
                        self.bot.send_photo(chat, png, caption=watcher.caption(ev))
                    else:
                        self.bot.send_message(chat, watcher.caption(ev))
                except Exception as e:
                    print("runner send error:", chat, e)

    def m5gap_tick(self, alerter, df, chats=None):
        """گپ‌های ۵ دقیقه: عکس جدا (کندل‌های ۵ دقیقه، زمینه‌ی سفید شیری) به همان کسانی که رانر را روشن کرده‌اند
        (یا به chats اگر داده شود — بیت‌کوین آخر هفته به مشترکان 🔔)."""
        from .gap_alerts import m5_frame
        import pandas as pd
        for _, ev in alerter.poll(m5_frame(df)):
            # گپ ۵ دقیقه‌ی تازه (نه زنجیره): از حالا اولین گپ ۱ دقیقه‌ی هم‌جهت و اولین خلاف جهت برچسب می‌گیرند
            self._watch(alerter.sym).new_gap(ev, m5_frame(df))
            try:
                png = alerter.picture(ev)
            except Exception as e:
                print("5-min gap picture error:", e)
                continue
            for chat in list(self.runner_chats if chats is None else chats):
                try:
                    self.bot.send_photo(chat, png, caption=alerter.gap_caption(ev))
                except Exception as e:
                    print("5-min gap send error:", chat, e)

    def _watch(self, sym):
        from .gap_alerts import M5TradeWatch
        if sym not in self.m5trade:
            self.m5trade[sym] = M5TradeWatch(sym)
        return self.m5trade[sym]

    def _m5_hint(self, sym, ev):
        """برچسب اولین گپ خلاف جهت / هم‌جهت بعد از گپ ۵ دقیقه (قانون در gap_alerts.M5TradeWatch)."""
        w = self._watch(sym)
        info = w.entry_info(ev)                          # اولین گپ هم‌جهت: ورود ۵ دقیقه خورده یا نه (روی عکس)
        if info:
            ev["m5_entry"] = info
        h = w.hint(ev)
        if h:
            ev["m5_hint"] = h

    def alert_tick(self, alerter, df, m5_source=None):
        """یک بار: رویدادهای تازه را به همه‌ی چت‌های مشترک بفرست. عکس گپ همراه ساختار M5 همان لحظه."""
        try:
            self._watch(alerter.sym).update(df)          # ورود / پایان معامله‌ی ۵ دقیقه تا همین کندل
        except Exception as e:
            print("5-min trade watch error:", e)
        for kind, ev in alerter.poll(df):
            self._m5_hint(alerter.sym, ev)
            m5 = None
            try:
                m5 = m5_source() if m5_source else None
            except Exception as e:
                print("alert M5 error:", e)
            # برچسب «با روند / خلاف روند» حذف شد (کاربر، ۲۲ نوامبر)
            chats = list(self.alert_chats)
            pics = {}
            for rng in sorted({c not in self.range_off for c in chats}):
                try:
                    e2 = dict(ev)
                    png = alerter.picture(e2, m5, ranges=rng)
                except Exception as e:
                    print("alert picture error:", e)
                    e2 = dict(ev)
                    png = alerter.picture(e2)
                cap = alerter.gap_caption(e2) + (alerter.range_caption(e2) if rng else "")
                pics[rng] = (png, cap)
            for chat in chats:
                png, cap = pics[chat not in self.range_off]
                try:
                    self.bot.send_photo(chat, png, caption=cap)
                except Exception as e:
                    print("alert send error:", chat, e)

    def _struct_png(self, title, zone=None):
        """عکس ساختار: کندل‌های ۱ دقیقه (۶۰۰ تا، ۴ ساعت آخر در عکس) + ساختار ۵ دقیقه خاکستری + اتفاقات ۱ دقیقه رنگی."""
        from .gap_alerts import live_candles, m5_candles
        from .struct_picture import draw
        m1 = live_candles(n_bars=600)
        m5 = m5_candles()
        if m1 is None or m5 is None:
            return None, ""
        return draw(m1.iloc[:-1], m5, title, zone=zone)

    def _send_all(self, png, cap, label):
        for chat in list(self.alert_chats):
            try:
                if png:
                    self.bot.send_photo(chat, png, caption=cap)
                else:
                    self.bot.send_message(chat, cap)
            except Exception as e:
                print(f"{label} send error:", chat, e)

    def edge_tick(self, edge, df, m5_source):
        """قیمت به ناحیه‌ی بالا / پایین رنج ۵ دقیقه رسید (کاربر، ۲ دسامبر) → عکس ساختار + متن به مشترکان 🔔. بدون خرید / فروش."""
        for ev in edge.poll(df, m5_source):
            png, m1_now = None, ""
            try:
                where = "TOP" if ev["side"] > 0 else "BOTTOM"
                png, m1_now = self._struct_png(f"{edge.sym} M1 · price at the {where} of the M5 range · "
                                               f"{ev['t'].tz_convert(TEHRAN):%a %d %b %H:%M} Tehran",
                                               zone=(ev["zone"][0], ev["zone"][1], ev["side"]))
            except Exception as e:
                print("edge structure picture error:", e)
            if png is None:
                try:
                    png = edge.picture(ev)
                except Exception as e:
                    print("edge picture error:", e)
            cap = edge.caption(ev) + (f"\n🔍 {m1_now}" if m1_now else "")
            self._send_all(png, cap, "edge")

    def struct_tick(self, watch, df, m5_source):
        """ساختار ۵ دقیقه عوض شد (کاربر، ۲ دسامبر) → عکس ساختار (۵ دقیقه خاکستری + ۱ دقیقه رنگی) + متن به مشترکان 🔔."""
        for ev in watch.poll(df, m5_source):
            png, m1_now = None, ""
            try:
                png, m1_now = self._struct_png(f"{watch.sym} M1 · M5 structure changed · "
                                               f"{ev['t'].tz_convert(TEHRAN):%a %d %b %H:%M} Tehran")
            except Exception as e:
                print("structure picture error:", e)
            self._send_all(png, watch.caption(ev, m1_now), "structure")

    def btc_tick(self, btc1, btc5, now=None):
        """آخر هفته (شنبه و یکشنبه به وقت تهران): گپ‌های ۱ و ۵ دقیقه‌ی بیت‌کوین به مشترکان 🔔 (خواست کاربر، ۲۱ نوامبر)."""
        import pandas as pd

        from .config import is_weekend_tehran
        from .gap_alerts import live_candles, m5_candles
        now = now or pd.Timestamp.now(tz="UTC")
        if not self.alert_chats or not is_weekend_tehran(now):
            btc1.last_closed = btc5.last_closed = None    # بیرون آخر هفته: از نو شروع کن
            return
        df = live_candles("BTCUSD")
        self.alert_tick(btc1, df, lambda: m5_candles("BTCUSD"))
        self.m5gap_tick(btc5, df, chats=self.alert_chats)

    def alert_loop(self):
        """فقط هشدار گپ (کاربر، ۲۲ نوامبر): گپ‌های ۱ و ۵ دقیقه‌ی طلا، و شنبه/یکشنبه بیت‌کوین، به مشترکان 🔔."""
        from .edge_alerts import EdgeWatch, StructWatch
        from .gap_alerts import GapAlerter, M5GapAlerter, live_candles, m5_candles
        from .ote_alerts import OteWatch
        import pandas as pd
        alerter, m5gaps, edge, struct = GapAlerter(), M5GapAlerter(), EdgeWatch(), StructWatch()
        ote, ote_cache = OteWatch(), {}
        ote_all = [(ote, ote_cache), (OteWatch("US30"), {}), (OteWatch("NAS100"), {})]
        ote_btc, ote_btc_cache = OteWatch("BTCUSD", sessions=False), {}     # بیت‌کوین فقط شنبه و یکشنبه (تهران)، ۲۴ ساعته
        btc1, btc5 = GapAlerter("BTCUSD", sessions=False), M5GapAlerter("BTCUSD", sessions=False)
        from .bias_alerts import BiasGapWatch
        bias, bias_cache = BiasGapWatch(), {}
        bias_state_ = {}                                    # (ساختار، تریگر) → (BiasGapWatch, cache)
        while True:
            if ONLY_BIAS:                                  # فقط 🧭 (کاربر، ۱۱ دسامبر)
                try:
                    self.bias_ticks(bias_state_)
                except Exception as e:
                    print("bias alert error:", e)
                if self.ote_chats:                           # 🎯 OTE طلا + داو + نزدک (کاربر، ۲۵ دسامبر)
                    for w_, c_ in ote_all:
                        try:
                            self.ote_tick(w_, c_)
                        except Exception as e:
                            print("ote alert error:", w_.sym, e)
                time.sleep(ALERT_POLL)
                continue
            try:
                self.btc_tick(btc1, btc5)
            except Exception as e:
                print("btc alert error:", e)
            df = None
            try:
                if self.alert_chats:
                    df = live_candles()
                    self.alert_tick(alerter, df, m5_candles)
                    self.m5gap_tick(m5gaps, df, chats=self.alert_chats)
                    if M5_ZONE_ALERTS:
                        try:
                            self.struct_tick(struct, df, m5_candles)
                        except Exception as e:
                            print("structure alert error:", e)
                        try:
                            self.edge_tick(edge, df, m5_candles)
                        except Exception as e:
                            print("edge alert error:", e)
                else:
                    alerter.last_closed = m5gaps.last_closed = edge.last_closed = None
                    struct.m5_key = None   # کسی گوش نمی‌دهد: از همان لحظه‌ی روشن شدن
            except Exception as e:
                print("alert loop error:", e)
            try:
                if self.ote_chats:
                    self.ote_tick(ote, ote_cache, df)
                else:
                    ote.started = False
            except Exception as e:
                print("ote alert error:", e)
            try:
                self.bias_ticks(bias_state_)
            except Exception as e:
                print("bias alert error:", e)
            try:
                from .config import is_weekend_tehran
                if self.ote_chats and is_weekend_tehran(pd.Timestamp.now(tz="UTC")):   # فقط شنبه/یکشنبه (کاربر)
                    self.ote_tick(ote_btc, ote_btc_cache)
                else:
                    ote_btc.started = False
            except Exception as e:
                print("ote btc alert error:", e)
            time.sleep(ALERT_POLL)

    def structure_pairs(self):
        kb = types.InlineKeyboardMarkup(row_width=3)
        kb.add(*[types.InlineKeyboardButton(label(n), callback_data="sxp:" + n) for n in STRUCTURE_SYMBOLS])
        return kb

    def structure_tf_keyboard(self, sym):
        kb = types.InlineKeyboardMarkup(row_width=4)
        kb.add(*[types.InlineKeyboardButton(f"⏱ {name}", callback_data=f"sxt:{sym}:{tf}")
                 for tf, name in TIMEFRAMES.items()])
        kb.row(types.InlineKeyboardButton("🔬 M1 candles + M5 structure + gap setup", callback_data=f"sxm:{sym}"))
        kb.row(types.InlineKeyboardButton("🧪 Backtest the gap setup (M1 / M5 / M15)", callback_data=f"sxbp:{sym}"))
        return kb

    def ask_structure(self, chat_id):
        if len(STRUCTURE_SYMBOLS) == 1:
            self.ask_structure_tf(chat_id, STRUCTURE_SYMBOLS[0])
        else:
            self.bot.send_message(chat_id, "📐 Structure · which pair?", reply_markup=self.structure_pairs())

    def ask_structure_tf(self, chat_id, sym):
        self.bot.send_message(chat_id, f"📐 {label(sym)} · last {STRUCTURE_BARS} candles on which timeframe?",
                              reply_markup=self.structure_tf_keyboard(sym))

    # ------------------------------------------------------------ ساختار
    def send_structure(self, chat_id, sym, tf="5"):
        """دو عکس: آخرین STRUCTURE_BARS کندل با ساختار نسخه‌ی ۳، و بزرگ‌نمایی دو ساختار آخر."""
        from .structure3 import NAMES, render
        tf = tf if tf in TIMEFRAMES else "5"
        tf_name = TIMEFRAMES[tf]
        try:
            self.bot.send_chat_action(chat_id, "upload_photo")
        except Exception:
            pass
        df = get_closed_candles(sym, STRUCTURE_BARS + 1, MIN_BARS, tf)
        if df is None:
            self.bot.send_message(chat_id, f"⚠️ {sym} {tf_name}: could not fetch candles, try again in a minute.")
            return
        df = df.tail(STRUCTURE_BARS)
        png, phases, now = render(sym, df, tf=tf_name)
        icons = {"SPIKE": "🚀", "RANGE": "📦", ("CHANNEL", 1): "📈", ("CHANNEL", -1): "📉"}
        recent = " → ".join(f"{icons.get(p['type']) or icons[('CHANNEL', p['side'])]} "
                            f"{NAMES[(p['type'], p['side'])].title()}" for p in phases[-6:]) or "-"
        cap = (f"📐 <b>{label(sym)} · {tf_name} structure</b> · last {len(df)} candles\n"
               f"Now: <b>{now}</b>\n"
               f"Phases: {recent}\n"
               f"<i>Closes only (like a line chart). A range lasts until a breakout that doesn't come back; "
               f"anything that isn't a spike or a channel is a range.</i>")
        kb = types.InlineKeyboardMarkup(row_width=3)
        kb.add(types.InlineKeyboardButton("🔄 Refresh", callback_data=f"sxt:{sym}:{tf}"),
               types.InlineKeyboardButton("⏱ Timeframe", callback_data=f"sxp:{sym}"),
               types.InlineKeyboardButton("📐 Other pair", callback_data="sx"))
        self.bot.send_photo(chat_id, png, caption=cap, parse_mode="HTML")
        try:                                     # بزرگ‌نمایی دو ساختار آخر
            png2, _, _ = render(sym, df, tf=tf_name, zoom=2)
            self.bot.send_photo(chat_id, png2, caption=f"🔍 {label(sym)} · {tf_name} · zoom on the last two structures",
                                reply_markup=kb)
        except Exception as e:
            print("structure zoom error:", e)
            self.bot.send_message(chat_id, "📐", reply_markup=kb)

    def send_mtf(self, chat_id, sym):
        """یک عکس: کندل‌های M1 با ساختار M5 (جعبه‌های آبی) و ستاپ گپ M1 (گپ، ورود، حد ضرر، حد سود ۱:۱)."""
        from .mtf import MAX_M1, render
        from .structure3 import NAMES
        try:
            self.bot.send_chat_action(chat_id, "upload_photo")
        except Exception:
            pass
        m5 = get_closed_candles(sym, 2 * STRUCTURE_BARS + 1, MIN_BARS, "5")      # ۵۰۰ برای جعبه‌ها + قبلش برای فیلتر
        m1 = get_closed_candles(sym, MAX_M1 + 1, MIN_BARS, "1") if m5 is not None else None
        if m5 is None or m1 is None:
            self.bot.send_message(chat_id, f"⚠️ {sym}: could not fetch M1/M5 candles, try again in a minute.")
            return
        png, ph5, trades, now5, now1 = render(sym, m5.tail(STRUCTURE_BARS), m1, m5_full=m5)
        chain5 = " → ".join(NAMES[(p["type"], p["side"])].title() for p in ph5[-4:]) or "-"
        waiting = [t for t in trades if t.get("entry_i") is None]
        live = [t for t in trades if t.get("entry_i") is not None and t.get("exit_i") is None]
        state = ("🟢 trade open: " + ("SELL" if live[0]["side"] < 0 else "BUY") if live else
                 "⏳ gap found, waiting for entry: " + ("SELL" if waiting[0]["side"] < 0 else "BUY") if waiting else
                 "no gap waiting")
        cap = (f"🔬 <b>{label(sym)} · M1 candles · M5 structure · gap setup</b>\n"
               f"M5: <b>{now5}</b>\n"
               f"M5 phases: {chain5}\n"
               f"Gap setup on these M1 candles: <b>{now1}</b>\n"
               f"Now: {state}\n"
               f"<i>Gap = 3 same-colour candles, candle 1 and candle 3 do not overlap and candle 2's body covers part "
               f"of the space; no trade when the 1:1 target is outside the M5 box. "
               f"Sell: enter 1 pipette above the previous candle's high; stop just beyond candle 1; target 1:1 "
               f"(buy: the mirror).</i>")
        kb = types.InlineKeyboardMarkup(row_width=3)
        kb.add(types.InlineKeyboardButton("🔄 Refresh", callback_data=f"sxm:{sym}"),
               types.InlineKeyboardButton("⏱ Timeframe", callback_data=f"sxp:{sym}"),
               types.InlineKeyboardButton("📐 Other pair", callback_data="sx"))
        kb.row(types.InlineKeyboardButton("🧪 Backtest the gap setup (M1 / M5 / M15)", callback_data=f"sxbp:{sym}"))
        self.bot.send_photo(chat_id, png, caption=cap, parse_mode="HTML", reply_markup=kb)

    # ------------------------------------------------------------ بک‌تست گپ
    def backtest_pairs(self):
        kb = types.InlineKeyboardMarkup(row_width=3)
        kb.add(*[types.InlineKeyboardButton(label(n), callback_data="sxbp:" + n) for n in STRUCTURE_SYMBOLS])
        kb.row(types.InlineKeyboardButton("🌍 All pairs · M1 (with / without M5)", callback_data="sxa"))
        return kb

    @staticmethod
    def period_keyboard(prefix):
        """از آخرین شروع توکیو / لندن / نیویورک تا الان. callback: prefix + کد بازه."""
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(*[types.InlineKeyboardButton(name, callback_data=f"{prefix}{code}") for code, (name, *_) in PERIODS.items()])
        return kb

    def ask_all_pairs(self, chat_id):
        self.bot.send_message(chat_id, "🌍 All pairs · M1 gap setup · from when?", reply_markup=self.period_keyboard("sxap:"))

    def send_all_pairs(self, chat_id, code="T"):
        """ستاپ گپ روی M1 برای همه‌ی جفت‌ها، از آخرین شروع سشن (T/L/N) تا الان؛ با و بدون فیلتر M5."""
        import threading

        import pandas as pd
        code = code if code in PERIODS else "T"
        period = PERIODS[code][1]

        def work():
            from .config import last_session_start
            from .gap_backtest import all_pairs_text, period_fetch, run
            msg = self.bot.send_message(chat_id, f"⏳ Gap setup on all {len(STRUCTURE_SYMBOLS)} pairs · M1 · {period}…")
            n, last = period_fetch(code, "1", pd.Timestamp.now(tz="UTC"))
            rows = []
            for k, sym in enumerate(STRUCTURE_SYMBOLS, 1):
                try:
                    self.bot.edit_message_text(f"⏳ Gap setup on all pairs · M1 · {period}… {k}/{len(STRUCTURE_SYMBOLS)} "
                                               f"({sym})", chat_id, msg.message_id)
                except Exception:
                    pass
                try:
                    m1 = get_closed_candles(sym, min(n + 60, 5000) + 1, MIN_BARS, "1", timeout=60)
                    m5 = get_closed_candles(sym, min(n // 5 + 560, 5000), MIN_BARS, "5", timeout=60) \
                        if m1 is not None else None
                    if m1 is None:
                        rows.append((sym, None, None, "no data"))
                        continue
                    since = last_session_start(code, m1.index[-1])
                    kw = dict(days=None, compare=False, last_bars=last, since=since, period=period)
                    rf = run(sym, m1, "1", m5=m5, **kw)
                    rn = run(sym, m1, "1", m5=None, **kw)
                    rows.append((sym, rf, rn, None))
                except Exception as e:
                    print("all pairs error:", sym, e)
                    rows.append((sym, None, None, str(e)[:50]))
            try:
                self.bot.delete_message(chat_id, msg.message_id)
            except Exception:
                pass
            kb = types.InlineKeyboardMarkup()
            kb.add(types.InlineKeyboardButton("🔄 Run again", callback_data=f"sxap:{code}"),
                   types.InlineKeyboardButton("🕐 Other period", callback_data="sxa"),
                   types.InlineKeyboardButton("🧪 One pair in detail", callback_data="sxbp"))
            self.bot.send_message(chat_id, all_pairs_text(rows, period=period), parse_mode="HTML", reply_markup=kb)

        threading.Thread(target=work, daemon=True).start()

    def backtest_tf_keyboard(self, sym):
        from .gap_backtest import BT_TIMEFRAMES
        kb = types.InlineKeyboardMarkup(row_width=3)
        kb.add(*[types.InlineKeyboardButton(f"⏱ {name}", callback_data=f"sxb:{sym}:{tf}")
                 for tf, name in BT_TIMEFRAMES.items()])
        return kb

    def ask_backtest(self, chat_id, sym=None):
        """بک‌تست گپ: اول جفت (اگر داده نشده)، بعد تایم‌فریم."""
        if sym is None and len(STRUCTURE_SYMBOLS) > 1:
            self.bot.send_message(chat_id, "🧪 Gap backtest · which pair?", reply_markup=self.backtest_pairs())
            return
        sym = sym or STRUCTURE_SYMBOLS[0]
        self.bot.send_message(chat_id, f"🧪 Gap backtest · {label(sym)} · which timeframe?",
                              reply_markup=self.backtest_tf_keyboard(sym))

    def ask_period(self, chat_id, sym, tf):
        from .gap_backtest import BT_TIMEFRAMES
        self.bot.send_message(chat_id, f"🧪 Gap backtest · {label(sym)} · {BT_TIMEFRAMES.get(tf, tf)} · from when?",
                              reply_markup=self.period_keyboard(f"sxr:{sym}:{tf}:"))

    def send_gap_backtest(self, chat_id, sym, tf="1", code="T"):
        """ستاپ گپ روی M1، M5 یا M15، از آخرین شروع سشن (T/L/N) تا الان؛ گزارش + نمودار."""
        import pandas as pd

        from .config import last_session_start
        from .gap_backtest import BT_TIMEFRAMES, equity_chart, period_fetch, report_text, run
        from .mtf import fmt_price
        tf = tf if tf in BT_TIMEFRAMES else "1"
        code = code if code in PERIODS else "T"
        tfn, period = BT_TIMEFRAMES[tf], PERIODS[code][1]
        wait = self.bot.send_message(chat_id, f"⏳ Backtesting the gap setup on {label(sym)} {tfn} · {period}…")
        try:
            self.bot.send_chat_action(chat_id, "upload_photo")
        except Exception:
            pass
        n, last = period_fetch(code, tf, pd.Timestamp.now(tz="UTC"))
        extra = 560 if tf == "5" else 60                            # M5: ۵۰۰ کندل قبل برای ساختار
        df = get_closed_candles(sym, min(n + extra, 5000) + 1, MIN_BARS, tf, timeout=90)
        if df is None:
            self.bot.send_message(chat_id, f"⚠️ {sym} {tfn}: could not fetch candles, try again in a minute.")
            return
        m5 = df if tf == "5" else (get_closed_candles(sym, min(n // 5 + 560, 5000), MIN_BARS, "5", timeout=60)
                                   if tf == "1" else None)
        since = last_session_start(code, df.index[-1])
        res = run(sym, df, tf, days=None, m5=m5, last_bars=last, since=since, period=period)   # فیلتر M5 برای M1 و M5
        dec = len(fmt_price(sym, 1.0).split(".")[1])
        text = report_text(res, dec)
        kb = types.InlineKeyboardMarkup(row_width=3)
        kb.add(types.InlineKeyboardButton("🔄 Run again", callback_data=f"sxr:{sym}:{tf}:{code}"),
               types.InlineKeyboardButton("🕐 Other period", callback_data=f"sxb:{sym}:{tf}"),
               types.InlineKeyboardButton("⏱ Other timeframe", callback_data=f"sxbp:{sym}"),
               types.InlineKeyboardButton("🧪 Other pair", callback_data="sxbp"))
        try:
            self.bot.delete_message(chat_id, wait.message_id)
        except Exception:
            pass
        try:
            self.bot.send_photo(chat_id, equity_chart(res))
        except Exception as e:
            print("gap backtest chart error:", e)
        self.bot.send_message(chat_id, text, parse_mode="HTML")
        from .gap_backtest import losers_text
        for part in losers_text(res, dec):              # فهرست کامل باخت‌ها با شماره‌ی عکس
            self.bot.send_message(chat_id, part, parse_mode="HTML")
        if tf == "1":
            self.send_losing_trades(chat_id, sym, res, m5, dec)
            if any(t["r"] > 0 for t in res["closed"]):
                kb.row(types.InlineKeyboardButton("🏆 Winning trades: list + pictures", callback_data="sxwl"))
        self.bot.send_message(chat_id, "🧪 More?", reply_markup=kb)

    def send_losing_trades(self, chat_id, sym, res, m5, dec=2):
        """معامله‌هایی که حد ضرر خوردند: اول ۵ عکس، بقیه با دکمه‌ی «۵تای بعدی». بردها هم برای دکمه‌ی 🏆 نگه داشته می‌شوند."""
        losers = [t for t in res["closed"] if t["r"] < 0]
        self.losers[chat_id] = {"sym": sym, "candles": res["candles"], "m5": m5, "loss": losers,
                                "win": [t for t in res["closed"] if t["r"] > 0], "res": res, "dec": dec}
        if not losers:
            return
        self.bot.send_message(chat_id, f"🛑 {len(losers)} stopped-out trades. Zoomed pictures with the M5 structure at "
                                       f"the moment of entry, {self.LOSER_BATCH} at a time:")
        self.send_loser_batch(chat_id, 0)

    def send_winners(self, chat_id):
        """فهرست کامل بردها (با شماره و تاریخ) و ۵ عکس اول."""
        from .gap_backtest import trades_text
        saved = self.losers.get(chat_id)
        if saved is None:
            self.bot.send_message(chat_id, "⚠️ This backtest is no longer in memory (the bot restarted). "
                                           "Run the backtest again.")
            return
        if not saved["win"]:
            self.bot.send_message(chat_id, "No winning trades in this backtest.")
            return
        for part in trades_text(saved["res"], "win", saved["dec"]):
            self.bot.send_message(chat_id, part, parse_mode="HTML")
        self.send_loser_batch(chat_id, 0, kind="win")

    def send_loser_batch(self, chat_id, start, kind="loss"):
        """عکس معامله‌های start تا start+5 (kind: "loss" بازنده‌ها، "win" برنده‌ها) و دکمه‌ی ۵تای بعدی."""
        from .gap_pictures import caption, trade_picture
        saved = self.losers.get(chat_id)
        if saved is None:
            self.bot.send_message(chat_id, "⚠️ This backtest is no longer in memory (the bot restarted). "
                                           "Run the backtest again.")
            return
        sym, candles, m5, losers = saved["sym"], saved["candles"], saved["m5"], saved[kind]
        batch = losers[start:start + self.LOSER_BATCH]
        media = []
        for t in batch:
            try:
                png = trade_picture(sym, candles, m5, t, t["num"])
                media.append(types.InputMediaPhoto(png, caption=caption(sym, t, t["num"])))
            except Exception as e:
                print("trade picture error:", t.get("num"), e)
        for attempt in range(3):
            try:
                if media:
                    self.bot.send_media_group(chat_id, media)
                break
            except Exception as e:                     # محدودیت تعداد پیام تلگرام (429): صبر و دوباره
                info = getattr(e, "result_json", None)
                params = info.get("parameters", {}) if isinstance(info, dict) else {}
                print("trade pictures album error:", e)
                time.sleep(min(int(params.get("retry_after", 5)) + 1, 60))
        nxt = start + len(batch)
        what, icon, cb = (("stopped-out", "🛑", "sxl") if kind == "loss" else ("winning", "🏆", "sxw"))
        if nxt < len(losers):
            kb = types.InlineKeyboardMarkup()
            kb.add(types.InlineKeyboardButton(f"📷 Next {min(self.LOSER_BATCH, len(losers) - nxt)} {what} "
                                              f"trades ({nxt} of {len(losers)} shown)", callback_data=f"{cb}:{nxt}"))
            self.bot.send_message(chat_id, f"{icon} {nxt} of {len(losers)} {what} trades shown.", reply_markup=kb)
        else:
            self.bot.send_message(chat_id, f"✅ All {len(losers)} {what} trades shown.")


    # ------------------------------------------------------------ دستورها
    def _register_handlers(self):
        """فقط هشدار گپ؛ ساختار، بک‌تست، همه‌ی جفت‌ها و رانر از ربات برداشته شدند (کاربر، ۲۲ نوامبر).
        کدشان در فایل‌ها مانده ولی هیچ دکمه یا دستوری به آن‌ها نمی‌رسد."""
        bot = self.bot

        @bot.message_handler(commands=["start", "help"])
        def on_start(m):
            bot.send_message(m.chat.id, f"{BIAS_HELP if ONLY_BIAS else HELP}\n\n🆕 Version: {VERSION}",
                             reply_markup=self.menu())

        @bot.message_handler(commands=["alerts"])
        def on_alerts(m):                                        # /alerts · /alerts on · /alerts off
            if ONLY_BIAS:
                bot.send_message(m.chat.id, BIAS_HELP, reply_markup=self.menu())
                return
            parts = m.text.split()
            self.toggle_alerts(m.chat.id, None if len(parts) < 2 else parts[1].lower() == "on")

        @bot.message_handler(commands=["statement"])
        def on_statement(m):                                     # /statement · /statement 1.47
            parts = (m.text or "").replace("1:", "").split()[1:]
            try:
                rr = round(float(parts[0].replace(",", ".")), 2) if parts else None
                rr = rr if rr is None or 0.1 <= rr <= 20 else None
            except Exception:
                rr = None
            self.statement(m.chat.id, rr)

        @bot.message_handler(commands=["account"])
        def on_account(m):                                       # /account · /account 2 (risk % per trade)
            rest = " ".join((m.text or "").split()[1:])             # /account · /account 5000 · /account 5000 2
            if not rest:
                self.account(m.chat.id)
                return
            try:
                amt, r = self._acct_args(rest)
            except Exception:
                bot.send_message(m.chat.id, "⚠️ Like this: /account 5000  or  /account 5000 2  (amount $, risk % per trade)")
                return
            self.account(m.chat.id, r, amt)

        @bot.message_handler(commands=["pdf"])
        def on_pdf(m):                                           # /pdf · /pdf gold
            xs = (m.text or "").split()[1:]
            sym = SYM_ALIASES.get(xs[0].lower()) if xs else None
            if sym:
                self.trades_pdf(m.chat.id, sym)
            else:
                self.pdf_menu(m.chat.id)

        @bot.message_handler(commands=["settings"])
        def on_settings(m):
            self.show_settings(m.chat.id, m.text or "")

        @bot.message_handler(commands=["rr"])
        def on_rr(m):
            self.set_rr(m.chat.id, m.text or "")

        @bot.message_handler(commands=["hours"])
        def on_hours(m):
            self.set_hours(m.chat.id, m.text or "")

        @bot.message_handler(commands=["today"])
        def on_today(m):                                         # /today = همان دکمه‌ی 📊
            if ONLY_BIAS:
                self.statement(m.chat.id)
                return
            self.ote_today(m.chat.id)

        @bot.message_handler(commands=["ote"])
        def on_ote(m):                                           # /ote · /ote on · /ote off
            parts = m.text.split()
            self.toggle_ote(m.chat.id, None if len(parts) < 2 else parts[1].lower() == "on")

        @bot.message_handler(commands=["oterr"])
        def on_oterr(m):
            self.set_ote_rr(m.chat.id, m.text or "")

        @bot.message_handler(commands=["otepdf"])
        def on_otepdf(m):
            self.ote_pdf_menu(m.chat.id)

        @bot.message_handler(commands=["otestat"])
        def on_otestat(m):
            self.ote_week(m.chat.id)

        @bot.message_handler(commands=["close"])
        def on_close(m):
            self.set_close(m.chat.id, m.text or "")

        @bot.message_handler(commands=["tf"])
        def on_tf(m):
            self.set_tf(m.chat.id, m.text or "")

        @bot.message_handler(commands=["sessions"])
        def on_sessions(m):
            self.set_sessions(m.chat.id, m.text or "")

        @bot.message_handler(commands=["bias"])
        def on_bias(m):                                          # /bias · /bias on · /bias off
            parts = m.text.split()
            self.toggle_bias(m.chat.id, None if len(parts) < 2 else parts[1].lower() == "on")

        @bot.message_handler(func=lambda m: True)
        def on_text(m):                                          # دکمه‌ی پایین چت یا هر پیام دیگر
            if ONLY_BIAS:
                txt = (m.text or "").strip()
                if txt not in (MENU_STATEMENT, MENU_SETTINGS, MENU_BIAS, MENU_ACCOUNT, MENU_PDF, MENU_OTE,
                               MENU_OTE_STAT, MENU_OTE_PDF) and self.take_typed(m.chat.id, txt):
                    return
                if txt == MENU_OTE_PDF:
                    self.awaiting.pop(m.chat.id, None)
                    self.ote_pdf_menu(m.chat.id)
                    return
                self.awaiting.pop(m.chat.id, None)
                if txt == MENU_OTE:
                    self.toggle_ote(m.chat.id)
                    return
                if txt == MENU_OTE_STAT:
                    self.ote_week(m.chat.id)
                    return
                if (m.text or "").strip() == MENU_STATEMENT:
                    self.statement(m.chat.id)
                    return
                if (m.text or "").strip() == MENU_ACCOUNT:
                    self.account(m.chat.id)
                    return
                if (m.text or "").strip() == MENU_PDF:
                    self.pdf_menu(m.chat.id)
                    return
                if (m.text or "").strip() == MENU_SETTINGS:
                    self.show_settings(m.chat.id)
                    return
                if (m.text or "").strip() == MENU_BIAS:
                    self.toggle_bias(m.chat.id)
                else:
                    bot.send_message(m.chat.id, BIAS_HELP, reply_markup=self.menu())
                return
            if (m.text or "").strip() == MENU_ALERTS:
                self.toggle_alerts(m.chat.id)
                return
            if (m.text or "").strip() == MENU_RANGES:
                self.toggle_ranges(m.chat.id)
                return
            if (m.text or "").strip() == MENU_TODAY:
                self.ote_today(m.chat.id)
                return
            if (m.text or "").strip() == MENU_BIAS:
                self.toggle_bias(m.chat.id)
                return
            if (m.text or "").strip() == MENU_OTE:
                self.toggle_ote(m.chat.id)
                return
            bot.send_message(m.chat.id, HELP, reply_markup=self.menu())

        @bot.callback_query_handler(func=lambda c: bool(c.data))
        def on_button(c):                                        # دکمه‌های پیام‌های قدیمی: دیگر کاری نمی‌کنند
            if c.data.startswith("set:"):
                self.on_settings_button(c)
                return
            if c.data.startswith("otepdf:"):
                bot.answer_callback_query(c.id, "⏳")
                if c.data[7:] in OTE_SYMS:
                    self.ote_pdf(c.message.chat.id, c.data[7:])
                return
            if c.data.startswith("pdf:"):
                bot.answer_callback_query(c.id, "⏳")
                if c.data[4:] in BIAS_SYMS:
                    self.trades_pdf(c.message.chat.id, c.data[4:])
                return
            if c.data.startswith("ac:"):
                bot.answer_callback_query(c.id, "⏳")
                self.account(c.message.chat.id, float(c.data[3:]))
                return
            if c.data.startswith("st:"):
                bot.answer_callback_query(c.id, "⏳")
                self.statement(c.message.chat.id, float(c.data[3:]))
                return
            bot.answer_callback_query(c.id, "This feature was removed. Only gap alerts now.")

    def run(self):
        """حلقه‌ی اصلی (مسدودکننده)."""
        print("Goldbot start pid", os.getpid(), flush=True)          # برای دیدن ری‌استارت‌ها در لاگ Render
        if not self.bot:
            while True:
                time.sleep(60)
        try:
            self.bot.remove_webhook()
        except Exception as e:
            print("remove_webhook error:", e)
        try:                                     # منوی دستورها در تلگرام
            self.bot.set_my_commands([types.BotCommand("start", "Menu"),
                                      types.BotCommand("bias", "🧭 M5 structure gap signals on/off"),
                                      types.BotCommand("tf", "⏱ Structure and trigger timeframes"),
                                      types.BotCommand("statement", "📊 TP / SL today and this week"),
                                      types.BotCommand("account", "💰 Your amount since Monday, e.g. /account 5000 2"),
                                      types.BotCommand("pdf", "📄 PDF of every trade this week, e.g. /pdf gold"),
                                      types.BotCommand("settings", "⚙️ Pairs, hours, risk : reward"),
                                      types.BotCommand("hours", "🕒 Signal hours (Tehran), e.g. gold 15:30-17:30"),
                                      types.BotCommand("rr", "🎯 Risk : reward, e.g. gold 1.47"),
                                      types.BotCommand("ote", "🎯 OTE signals on/off (gold, Dow, Nasdaq)"),
                                      types.BotCommand("otestat", "📊 OTE statement: today + this week"),
                                      types.BotCommand("otepdf", "📄 OTE PDF of this week"),
                                      types.BotCommand("oterr", "🎯 OTE risk:reward, e.g. dow 3")
                                      ] if ONLY_BIAS else
                                     [types.BotCommand("start", "Menu"),
                                      types.BotCommand("alerts", "🔔 Gap alerts on/off"),
                                      types.BotCommand("ote", "🎯 OTE signals on/off"),
                                      types.BotCommand("today", "📊 OTE today: entries, TP, SL"),
                                      types.BotCommand("bias", "🧭 M5 structure gap signals on/off")])
        except Exception as e:
            print("set_my_commands error:", e)
        threading.Thread(target=self.alert_loop, daemon=True).start()     # هشدار زنده‌ی گپ طلا
        # هر خطایی (مثلاً 409 وقتی نسخه‌ی قبلی هنگام دیپلوی هنوز در حال polling است) نباید برنامه را ببندد،
        # وگرنه Render دیپلوی را Failed می‌کند. صبر کن و دوباره وصل شو.
        skip = True
        while True:
            try:
                self.bot.infinity_polling(skip_pending=skip, timeout=20, long_polling_timeout=20)
            except Exception as e:
                print("telegram polling error, retrying in 10s:", e)
                time.sleep(10)
                skip = False
