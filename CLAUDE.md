# Goldbot · notes for the next session

Read this first. It replaces the long conversation that built this bot. **Keep it up to date after every change**
(the user asked for this so a new chat can continue without losing anything).

## The user and how to work with them
- Writes in Persian (Farsi); answer in Persian, plainly, with small tables. Trades gold (XAUUSD) mainly, the Al Brooks
  price-action way. Judges ideas by eye from pictures; sends screenshots of the bot's pictures with notes.
- Often wants to **discuss before coding**. When they say "فعلاً کاری نکن" / "کد نزن" / "بحث کنیم" / "مطالعه کنم", do not code.
- **Never deploy without an explicit "دیپلوی" / "deploy".** Build, run the tests, commit and push to the work branch
  `ccr-e78c1662-kly1ee` (the session's branch; earlier `ccr-1ceb0688-gokag6`), then ask. Deploy = fast-forward `main` to the work branch
  (`git fetch --depth=50 origin main && git merge-base --is-ancestor origin/main HEAD && git push origin <branch>:main`);
  Render auto-deploys from `main` (3–5 min). A few Telegram 409 lines during a deploy are normal.
- Be honest about results (small samples, no spread, look-ahead). Ideas the user rejected stay rejected.
- **Data files the user sends (CSV etc.): just keep them. Do NOT run a backtest or analysis until the user asks**
  (17 Nov: "I don't want a backtest now, just keep these until I tell you").

## Gold findings — READ `research/GOLD_FINDINGS.md` first
One page with what works / what does not / gold behaviour facts / lessons (user 4 Dec: "learn from the
unmannered"). Update it after every new gold test.

## What the bot does now
**22 Nov: the bot is ONLY gap alerts** (user: "I want nothing else on the bot, only the gap alert; gold, and Bitcoin
on Saturday/Sunday"). Bottom bar = one button **🔔 Gold gap alerts** (`/alerts [on|off]`); `/start` shows a short help.
Structure, gap backtest, all pairs and runner alerts are NOT reachable any more (buttons, commands and old inline
buttons removed — old buttons answer "This feature was removed"); their code is still in the files (unused) and is
described below for history. The "📈 With / ↩️ Against the trend" label was REMOVED from the alerts (user 22 Nov);
the M5 structure boxes and state in the alert picture/caption STAY. Every gold 5-min gap (milky-white picture) now goes
to the 🔔 subscribers too. So 🔔 subscribers get: gold 1-min gaps + gold 5-min gaps, and on Saturday/Sunday (Tehran)
Bitcoin 1-min + 5-min gaps. No channel posts, no live trading.
**SL in the 1-min alerts (22 Nov, user: "when we see the gap only the stop is known, no entry yet, so no TP"):** red
line in the picture from the swing candle to the right edge + "SL price", and "🛑 SL price" in the caption
(`GapAlerter.swing_sl`): from candle 3 back, the nearest candle whose right neighbour is closed and whose low is lower
than both neighbours' lows (sell: high higher than both), 1 pipette beyond — same rule as the EA's `SL_SWING`. (If the
entry comes after candle 4, candle 3 itself may become the swing; the user moves the stop by hand.) No entry, no TP.
**Equal lows (22 Nov, user):** candles side by side with EQUAL lows (sell: highs) are ONE swing, compared with the
candle before and the candle after the group (bot `swing_sl` and EA `SwingSL` v1.60).
**M5 range numbers in the caption (28 Nov, user):** picture exactly as before (a flat whole-range box and the M1
structure inside were tried and REVERTED the same day: "no, keep the old picture, only say in the caption from what
price to what price the trading range is"). When the last M5 phase is a TRADING RANGE the caption reads
"M5: TRADING RANGE (<lowest low>–<highest high>)" of the M5 candles of that phase (`gap_pictures.range_bounds`).
**📦 Range boxes in the gap alerts (1 Dec, user: "put it in the bot, but so I can go back if it's not good"):**
second button **📦 Range boxes** toggles them PER CHAT (default ON; `Telegram.range_off` = chats that turned them off,
file `range_off.json` + env `RANGE_OFF_CHAT_IDS`, lost on redeploy → back to ON). `bot/ranges.py` = the ATR-box
detector (`nearest_range`: the range ending at the last closed candle, else the last one that ended within 45 candles).
M1 range from the event's `hist` (300 closed M1 candles), M5 range from the closed M5 candles. Picture (`picture(...,
ranges=True)`, `_draw_ranges`): M1 range = blue box + red/green dots on top/bottom visits + 50% line + "N min · $h ·
low–high"; M5 range = faint grey box with its prices; y-axis widened to show them. Caption lines (`range_caption`):
"📦 M1 range low–high (N min)[ (ended)] · gap closed in the UPPER/LOWER half / ABOVE it / BELOW it", same for M5.
Chats with ranges OFF get exactly the old picture and caption (two pictures are rendered when both kinds exist).
5-min gap pictures unchanged (no SL).
**"Likely TP" label (22 Nov, user, 2nd version: "for now I only want the TP ones"):** all 1-min gaps are still sent;
after every new 5-min gap (not a chained one; a new 5-min gap replaces the old one), once the 5-MIN ENTRY HAS TRIGGERED
(previous complete 5-min candle's high + 1 pipette for a sell, low − 1 for a buy, checked on each closed 1-min
candle), EVERY same-direction 1-min gap whose candle 3 is at/after the 1-min candle of that trigger gets
"✅ With the 5-min gap, after its entry → likely TP", until the 5-min gap is FILLED (buy: price down to the 5-min
candle 1 high; sell: up to its low — the 5-min SL is beyond that anyway). Opposite gaps get NO label (the first
version's "likely SL" label was removed). `gap_alerts.M5TradeWatch` per symbol in `Telegram.m5trade`, updated at the
start of every `alert_tick`; gold and BTC. User's claim, not backtested.
**5-min entry shown on EVERY same-direction 1-min gap (22 Nov first one only; 23 Nov every one, user: "it doesn't say
when the 5-min triggered and at what price"; later on 23 Nov ALL 1-min alerts, both directions, because the gaps
right after a 5-min gap are usually the opposite pullback ones):** after each 5-min gap (until it is filled), every 1-min alert shows whether the 5-min entry has triggered (`M5TradeWatch.entry_info`): triggered →
purple line at the entry price from the trigger candle, text "5-min BUY/SELL entry triggered here", caption "📍 5-min BUY/SELL
entry TRIGGERED at <price> (<time> Tehran)"; not yet → purple box on the chart "5-min BUY/SELL entry NOT triggered yet (level now
<price>)" and caption "⏳ …" (level = previous complete 5-min candle's low − 1 pipette for a buy / high + 1 for a sell).

**🎯 OTE signals (6 Dec, user: "deploy its signal in the bot, separately, say it is OTE, entry, stop, and get ready"):**
third button **🎯 OTE signals** / `/ote [on|off]`, own subscribers (`ote_subs.json` + env `OTE_CHAT_IDS`, lost on
redeploy → tap again). `bot/ote_alerts.py`: `scan(m15)` = exact port of research/ote2.py with MAX_BARS 10 (checked on the
broker CSV: same 965 fills, same entry levels); M15 candles fetched once per new bar (`Telegram.ote_tick`, same 15 s
loop), M1 for the fill. Text messages only: "⏳ OTE · GET READY" (entry limit, SL, TP 1:1, risk $, valid until),
"🔄 OTE · LEVEL MOVED" (only when the entry moves ≥ max($1, 25% of risk)), "✅ OTE · ENTRY" (M1 reached the live level),
"❌ OTE · CANCELLED" (candle beyond the leg / 10 candles). No messages in the Off session. Replay of 5 days of Aug:
~10 ready, ~6 entries a day. **Bitcoin too (6 Dec, user: "Bitcoin on the bot too, only the 15"):** same 🎯 button/subscribers
also get BTCUSD M15 OTE (`OteWatch("BTCUSD", sessions=False)`, ONLY Saturday + Sunday Tehran (`is_weekend_tehran`,
user), 24 h, no Off filter; own M15 cache, M1 via
`live_candles("BTCUSD")`). NOT backtested on Bitcoin (gold-only edge) — user asked for it anyway. **Pictures (6 Dec, user: "it must
send a picture"):** ready / moved / entry come as a PHOTO + the same caption (`ote_alerts.picture`: last ~40 M15
candles + the forming one built from M1, swing high/low line from the fractal to the MSS candle, "MSS" mark, purple
leg line leg low → leg high, solid Entry 70.5% (blue) / SL (red) / TP 1:1 (green) lines with prices, grey leg-high
line); cancel stays text. `scan` returns `swing_t/swing/low_t/leg_low/high_t/leg_high` for it. **Brake (7 Dec, user: "20 gold get-ready in 2
minutes", cause unknown — a 15 s replay on broker data gives max 1 per 2 min):** each setup (side + MSS time) is
announced once, kept in `ote_seen_<sym>.json` (survives a process restart, not a redeploy); at most `READY_CAP` = 2
ready per symbol per 15 min (extra ones logged "OTE ready suppressed"). Render logs: "Goldbot start pid", "OTE m15 fetch
<sym> <source> <last bar>", "OTE event <sym> <kind> <side> <mss> <entry> pid" — read them if it happens again. **📊 OTE today (7 Dec, user: "a button: since 00:00 how many
entries, TPs, SLs on gold, no picture"):** fourth button **📊 OTE today** / `/today` → `Telegram.ote_today` fetches 400
closed M15 + 1500 M1 gold candles and `ote_alerts.today_text` recomputes from the candles (not from sent messages):
setups (MSS since 00:00 Tehran, not Off), entries (M1 touch of the live level, as the ✅ message), TP / SL / open
(first M1 touch after entry; a bar hitting both = SL; in the entry minute only SL counts), +/−R and one line per trade.
All signals counted (no one-at-a-time). Gold only. After the text (user 7 Dec: "send the losers' pictures too"): one
PHOTO per SL trade (`ote_alerts.loser_pictures` → `picture(..., end=exit, marks=[entry, SL hit])`: setup, swing, MSS,
leg, entry / SL / TP lines, blue dot at the entry candle, red dot "SL hit"), caption "❌ SL #i/n · entry … · SL hit at
… · TP was …". Winners: text line only. **🧭 M5 structure gap signals (11 Dec, user: "with the 5-min structure on, every 1-min signal as a picture in the bot;
SL and TP on the picture; and the 5-min structure band, from what price to what price"):** fifth button
**🧭 M5 structure gap signals** / `/bias [on|off]`, own subscribers (`bias_subs.json` + env `BIAS_CHAT_IDS`, lost on
redeploy). `bot/bias.py` `bias_state` = exact port of research/bias_gap.py (checked: 0/300 mismatches on M5, also with
a 1000-bar window) → BUY / SELL / WAIT + band (trend start → extreme since then). `bot/bias_alerts.BiasGapWatch` = the
EA v2.10 logic with structure M5 / trigger M1: gap only if the M5 direction (closed M5 by candle 3) = its side; entry
when price goes 1 pipette beyond the previous M1 candle within 30 candles (forming candle checked every 15 s);
direction re-checked at the entry; SL = nearest M1 swing beyond the entry ± 1 pipette; TP 1:1; no Off. ONE photo at the
ENTRY: last 70 M1 candles, gap box, Entry (blue) / SL (red) / TP (green) lines with prices, grey M5 band with
"M5 structure high/low" (edge too far → arrow text); caption entry / SL / TP / risk / band / time. M5 fetched (1000)
once per new M5 bar (`Telegram.bias_tick`). Replay on broker data: ~70–80 signals a day (research: no edge after spread).
**OTE = text only since 11 Dec** (user: "no more pictures for OTE"): signals and 📊 today (no loser pictures).
**11 Dec later — THE BOT IS ONLY 🧭 NOW** (user: "I don't want OTE any more, only this; light-blue background is nicer"):
`ONLY_BIAS` (env, default 1): bottom bar = only 🧭, /start shows `BIAS_HELP`, /alerts /ote /today answer with the 🧭 help,
the loop runs only `bias_tick` (🔔 gap alerts, 📦, 🎯 OTE, 📊, BTC all off — code kept; env ONLY_BIAS=0 brings them
back). 🧭 picture background light blue #E8F2FD, M5 band #C7DBF2. **Deployed 11 Dec.**
**11 Dec (user's friend's notes, forwarded):** (1) RISK/REWARD box on the M1 signal (green entry→TP, red entry→SL, like
TradingView's position tool). (2) Session lines on the pictures, hours in TEHRAN time set by hand per chat:
`/sessions london 11:30-20:30` · `newyork 16:30-01:30` · `stocks 18:00-00:30` · `reset` (defaults = winter;
`sessions.json`, lost on redeploy; `bias_alerts.DEFAULT_SESSIONS`, `draw_sessions`: solid line = open, dotted = close).
(3) On every NEW M5 BOS / CHoCH (only those) a 5-min PICTURE (`m5_events`, `m5_picture`, `m5_caption`): last 120 M5
candles, band, the last 3 structure pairs (red H / green L dots with prices = trend start + valid point of each cycle,
`bias_state` now returns `pairs` and `events`), a line at the broken level with a circled "B" (BOS) / "C" (CHoCH).
Replay 28 Oct: 6 M5 events, 70 M1 signals. (4) Close-only BOS/CHoCH tested → no better (GOLD_FINDINGS), not coded.
(5) Structure TF + trigger TF PER CHAT on the same bot (user: "no new bot, put it on this one"): `/tf H1 M5`
(first = structure, second = trigger; M1 M5 M15 M30 H1 H4; structure must be higher), `/tf reset` = M5 M1 (default
`DEFAULT_TF`), `tf.json` (lost on redeploy). `Telegram.bias_ticks` keeps one `BiasGapWatch(htf, ltf)` + cache per
combo in use; trigger candles via `trigger_candles(sym, tf)` (with the forming bar), structure candles refetched after
each new structure bar. Texts / titles say the chosen TFs; the structure-event picture is on the structure TF.
(6) **Close-only structure PER CHAT (11 Dec, user: "let everyone choose"):** `/close on` = the inducement is taken
only by a candle CLOSE beyond it and a wick does not move the valid high/low; `/close off` = wicks count (default).
BOS / CHoCH always need a close. `bias_state(..., close_only=True)`, `BiasGapWatch(close_only=…)`, chats grouped by
(htf, ltf, close_only); `close_subs.json` + env `CLOSE_CHAT_IDS` (lost on redeploy). Backtest: no difference (GOLD_FINDINGS).
**Deployed 11 Dec (RR box, sessions, M5 B/C picture, /tf, /close).**
(7) **Valid + inducement on the M1 signal picture (12 Dec, user: "in M5 downtrend I have a valid low — the M1 picture
must show where it is; and the inducement (high) that was taken, telling me we entered the correction"):** `bias_state`
returns `valid` (idx, price, side) = last valid high/low (wick-moved) and `idm` (idx, price, taking idx, side) = last
inducement taken; `state_at` adds `valid_t` / `idm_t` (structure-candle times). `picture` → `_draw_struct_points`: black
line "M5 valid low/high <price>" + grey highlight of that M5 candle's M1 candles; pink dot + dashed line "M5 inducement
<price> taken → correction" to the M1 candle that took it (orange arrow) + pink highlight of the taking M5 candle.
Outside the 70 candles → only the price line + label (user); far outside the y-range → ▲/▼ text. Caption lines ⚫ / 🩷.
Always the LAST valid / taken inducement (user did not answer "always or only in WAIT"; signals only fire outside WAIT).
User 12 Dec: drop the "inducement taken" message idea ("forget these").
(8) **TP touched picture (12 Dec, user: "when TP is hit, a picture with the TradingView risk/reward on the chart"):**
`BiasGapWatch.open` keeps every entered signal; `exits(df)` (called in `bias_tick` before `poll`, every 15 s incl. the
forming candle) checks candles AFTER the entry candle: SL hit → dropped silently, TP hit → event (a candle hitting both =
SL); open > 12 h → dropped. Picture = the same `picture()` with `hit_t`: window from 10 candles before the entry to the
hit candle, RR box from the entry candle to the hit candle, green dot + "TP touched ✓", title "TP touched · …";
caption `tp_caption` (+1R $, entry → TP, SL was, minutes after the entry). Only TP is announced (not SL). Replay 28 Oct:
70 signals, 36 TP pictures.
RR box (user 12 Dec: "the box must start from the entry point onward"): box and Entry/SL/TP lines start AT the entry
candle (x = entry, no line back to the swing any more); entry picture → box reaches 7 candles into the future; TP
picture → box ends at the TP candle; price labels right of the box.
(9) **[Deployed 12 Dec with (7), (8), RR box from the entry] Current-phase inducement on the M1 signal picture (12 Dec, user: "bearish trend/correction → I look for inducement
HIGHS, bullish → inducement LOWS; draw only the last one"):** `bias_state` returns `cur_idm` (idx, price, side) = the last
confirmed, not-yet-taken pullback end of the phase running now (up move → low, down move → high); `state_at` → `cur_t`.
Picture: purple #7C3AED dot + dashed line "M5 inducement LOW/HIGH <price> (up/down move) · TAKEN/not taken" (to the
M1 candle whose wick took it, orange arrow, else to the right edge). Caption "🟣 M5 moving UP → inducement LOW …".
(10) **₿ Bitcoin on 🧭 on weekends (12 Dec, user: "Saturday and Sunday like today, Bitcoin too; deploy"):** `bias_ticks`
adds BTCUSD groups only when `is_weekend_tehran` (Sat + Sun Tehran), same 🧭 subscribers and per-chat /tf /close,
`BiasGapWatch("BTCUSD", sessions=False)` (24 h, no Off filter, session shows "Weekend"); key = (sym, htf, ltf, close).
Not backtested on Bitcoin. **Deployed 12 Dec.**
**The M5 edge / structure-change alerts of 2 Dec were never approved → switched OFF by
default (env `M5_ZONE_ALERTS=1` turns them on)** so this deploy did not add them.

Before 22 Nov (history): bottom bar 📐 Structure · 🧪 Gap backtest · 🌍 All pairs · 🔔 Gold gap alerts · 🔥 Runner alerts.
- **🔔 Gold gap alerts** (17 Nov, `bot/gap_alerts.py`, button or `/alerts [on|off]`): a thread polls TradingView every
  15 s (XAUUSD M1, 300 bars) only while at least one chat is subscribed. Every gold M1 gap (same `find_gap` rule, ALL
  legs, NO M5 filter, not in the Off session) → ONE picture when candle 3 closes: last 60 M1 candles + the M5 structure
  boxes of that moment (600 closed M5 candles fetched at alert time, `gap_pictures.draw_m5`) + the gap box; caption =
  side, leg, session, M5 state, Tehran time, gap range. **Only the gap — no entry, SL, TP or "entry hit" message**
  (user: "entry is not part of the setup, I only want the gap"). Chained gaps behind the first one get no alert.
  Every alert still goes out, labelled **"📈 With the trend" / "↩️ Against the trend"** (caption + picture title).
  Trend = sign of MT5-style MACD(48,104,36) main line on M5 (= EMA48 − EMA104 of M5 closes, the grey bars in MT5)
  = the value of the MT5 histogram bar AT THAT MOMENT: M5 candles closed by then PLUS the forming M5 candle with
  close = candle-3 close (fix 18 Nov; before, the forming M5 candle was left out = one bar late). Only the sign of the
  histogram counts, never the signal line. Negative → sells are with the trend, positive → buys
  (`GapAlerter.trend`, user 18 Nov). **Never mention MACD/EMA in anything users see** (user's request). Look:
  bullish candles white, bearish black, light-blue background #E8F2FD, M5 box #D2E4F8. Subscribers: env
  `ALERT_CHAT_IDS` (comma list, survives deploys) + `alert_subs.json` (lost on every redeploy → tap the button again).
  The user is fine tapping the button again after every deploy (18 Nov: "forget it, as if I never asked"). A version
  that keeps subscribers in Neon Postgres was written (3f0cb08, plus a SETUP.md guide in 9abd452) and then reverted —
  do not bring it back unless asked.
- **🔥 Runner alerts** (18 Nov, `bot/runner.py`, separate button / `/runner [on|off]`, own subscribers
  `runner_subs.json` + env `RUNNER_CHAT_IDS`, lost on redeploy like the gap alerts). User's "runner" idea (claimed
  fractal for any pair of timeframes; coded for gold 5-min + 1-min): a 5-min gap (same `find_gap` rule; 5-min candles
  built from the closed 1-min candles, only fully finished 5-min buckets) → after its candle 3 has CLOSED, the FIRST
  1-min gap in the same direction (all three 1-min candles after that close) → ONE picture. Caption short English,
  NOTHING about the 5-min ("🔥 Possible runner · 🔴 SELL · XAUUSD M1 · 14:20 Tehran" + second line
  "🎯 Possible TP: <price>" = the 5-min trade's 1:1; if the 5-min entry has not triggered yet, from the 5-min entry
  level of that moment — user 18 Nov; the picture also has a green SOLID horizontal line at that price labelled
  "Possible TP <price>"). Picture: 1-min candles, two SOLID (user: no dashed lines)
  vertical lines with NO text at the start and end of 5-min candle 1 (like the user's own drawing), and the
  1-min gap box; no 5-min box, no SL lines (user, 18 Nov). **Before AND after the 5-min entry** (user 18 Nov, later:
  "the 5-min trade is open but in loss / hasn't moved / tiny profit → first 1-min gap = possible runner"): 5-min entry
  = previous 5-min candle's high + 1 pipette (buy: low − 1) (`RunnerWatcher._entry5`); once it triggers the setup
  keeps going with TP5 = 1:1; after the entry an alert only if the 5-min trade's progress at the 1-min candle-3 close
  is < `MAX_PROGRESS` = 0.3R (or in loss); the setup ends at SL5 or TP5. (The user replied "۳" to my three questions —
  read as: alert before and after, 0.3R, wait until SL5/TP5; confirm if they object.) Window: 1-min candles from 20 min before 5-min candle 1. One alert per 5-min gap; a new 5-min gap (any side)
  replaces the setup; price beyond SL 5-min before the 1-min gap cancels it; Off session: no alert. The user manages
  the trade (after 1:1 on the 1-min trade they trail the SL behind each new 1-min setup; target = the 5-min setup's
  1:1; one position, no new ones). Runs in the same 15 s alert loop; the gap alerts are unchanged. Not backtested.
- **₿ Bitcoin weekend gaps** (21 Nov, `TelegramBot.btc_tick`, same 15 s loop): only Saturday 00:00 → Sunday 24:00
  Tehran (`config.is_weekend_tehran`), to the 🔔 gold-alert subscribers (no own button): every BTCUSD 1-min gap =
  the same picture/caption as the gold M1 alert (M5 structure, trend label, session shows "Weekend", no Off filter:
  `GapAlerter(sessions=False)`), and every 5-min gap = the milky-white 5-min picture, caption "🔴 Bearish gap ·
  BTCUSD". TradingView BITSTAMP:BTCUSD (→ COINBASE, BINANCE:BTCUSDT); BTCUSD is in `ALL_SYMBOLS` but not on buttons.
- **5-min gap pictures** (18 Nov, `gap_alerts.M5GapAlerter`, sent to the 🔥 Runner subscribers in the same loop): every
  gold 5-min gap, up or down (same `find_gap` rule, 5-min candles built from the 1-min feed by `m5_frame`, chained
  gaps not repeated, no Off session) → a separate picture of the last 60 5-min candles on a milky-white background
  #FBF8F1, white/black candles, gap box, NO structure, NO timeframe text; caption only "🔴 Bearish gap" /
  "🟢 Bullish gap" (user: "don't say 5-min, I know what it is").
- Pairs on the buttons: **only XAUUSD, USDJPY, EURUSD** (user, 17 Nov: "only three pairs, not
crowded"; `config.STRUCTURE_PAIRS` default). The others (GBPUSD, USDCHF, USDCAD, AUDUSD, NZDUSD, US30) stay in
`config.ALL_SYMBOLS` and can come back by adding them to that default or to `STRUCTURE_PAIRS` on Render (if that env
var is set on Render it overrides the default — it must then be changed there too).
- **📐 Structure** → pair → timeframe (M1, M5, M15, M30, H1, H4, D1) → two pictures: last 500 candles with the
  structure, and a zoom on the last two structures. Under the timeframes:
  - **🔬 M1 candles + M5 structure + gap setup** (`/structure XAUUSD mtf`, `bot/mtf.py`): white background, grey M1
    candles (last ≤ 480). Each M5 phase = ONE light-blue box (range flat, channel slanted along its lines) with its
    top/bottom price; the last box runs to now. On the M1 candles: gap boxes, entries (L1/L2 label), stop, 1:1
    target, exits; skipped gaps dotted. (M1 micro cycles with the v1 detection still exist: `layer="micro"`, hidden.)
  - **🧪 Backtest the gap setup** → M1 / M5 / M15.
- **Backtest period** (asked after the timeframe, and for 🌍): 🇯🇵 since the last Tokyo open · 🇬🇧 since the last
  London open · 🇺🇸 since the last New York open — nothing else (the user removed "last 72 hours") (`config.PERIODS`,
  `config.last_session_start`: local opens Tokyo 09:00, London 08:00, NY 08:00, weekdays, DST-aware, "now" = last
  candle). This replaced the old "3 days" (which wrongly counted a Sunday with a few candles as a day).
- **🧪 Gap backtest** (`/backtest XAUUSD 1 L`; codes T/L/N) → pair → M1, M5 or M15 → period (`bot/gap_backtest.py`):
  equity chart; report (trades, wins, R, sells vs buys, Leg 1 vs Leg 2+, by session, avg stop, skipped counts,
  comparisons "without the M5 filter" and "with all legs", $1,000 at 1% and 2%, latest trades); then a full list of
  stopped-out trades `#num · time · SELL/BUY · L<leg> · session · gap hh:mm–hh:mm · entry · SL · TP · exit · M5: state`
  (#num = picture number); on M1 the zoomed loser pictures (`bot/gap_pictures.py`), 5 at a time with "📷 Next 5"
  (kept in memory per chat; lost on restart). Every trade picture has a table under the chart: each candle from 3
  before candle 1 to the entry with exact H / L (Tehran time), the price needed for entry (orange tick on the chart)
  and why it was not an entry (pipettes short, gap candle 1/2/3, chained gap, another trade open, skipped M5/leg).
  Comes from `t["watch"]` filled in `gap.trades`. On M1 a "🏆 Winning trades: list + pictures" button sends the same
  list for the winners (same numbering as the report) and their pictures, 5 at a time (callbacks sxwl / sxw:n;
  losers sxl:n).
- **🌍 All pairs** (also in the backtest pair menu) → period → gap setup on M1 for every pair, with and
  without the M5 filter; one summary table per variant: trades, win %, R, and a separate $1,000 account per pair at
  2% risk (final $ and growth %), totals, best/worst pair.

## The gap setup (bot/gap.py) — rules agreed with the user
- Gap = exactly 3 candles. Sell: candle 1 low > candle 3 high and candle 2's body overlaps that space (buy: mirror).
  **Candle colours do NOT matter** (user, 22 Nov, with a screenshot of a buy gap whose candle 1 was red: "only the gap
  shape made by candle 2"; `gap.SAME_COLOR = False`; the old "all three same colour" rule from 17 Nov is still
  available with `same_color=True`). Applies to everything in the bot (alerts, runner, 5-min pictures, BTC, backtests).
  The EA follows it since v1.20; the Gap Detector indicator still uses the same-colour rule — not changed yet. Same-direction gaps that keep forming right behind it (2-3-4, 3-4-5 …)
  are ignored: candle 1, the box and the stop stay those of the FIRST gap. A separate or opposite gap replaces a
  waiting one. No invalidation (user's choice).
- From the close of candle 3, compare each candle's high with the previous candle's high (buy: lows). Entry when
  price trades strictly beyond it by ≥ 1 pipette: sell at previous high + 1 pipette (gold 0.01, FX 0.00001,
  JPY 0.001, US30 0.1). Touching is not an entry.
- Levels (entry, SL, TP) are rounded to 8 decimals (`gap._r`): before this, float error (1.09977 − 0.00001 =
  1.0997599999…) made ~30% of exactly-1-pipette entries/stops miss (EURUSD #10 late entry, 17 Nov fix).
- Stop: 1 pipette beyond candle 1. Target 1:1. One trade at a time. No spread in any backtest yet.
- **M5 filter:** no trade if the 1:1 target lies outside the M5 structure box of that moment (500 M5 candles closed
  then) — `gap.m5_target_filter`.
- **Leg filter: only Leg 1 and Leg 2** (`gap.MAX_LEG = 2`). For a sell, the move starts at the highest high since the
  last buy gap; Leg 1 = no earlier sell gap in this move, Leg 2 = one before (chained gaps count once).
- **Session** of each trade (`config.session_of`, local hours, DST-aware): Tokyo 9–18 Tokyo, London 8–17 London,
  NY 8–17 New York; overlaps joined ("London+NY"); outside all = "Off".
- **The user trades these setups only in the first 90 minutes of each session** (Tokyo 09:00–10:30 Tokyo time,
  London 08:00–09:30, NY 08:00–09:30 local; said 17 Nov). Not a bot rule yet (ask first). Broker-data check in
  HYPOTHESES.md: same ~47–48% win rate as all day.
- **No trades in the "Off" session** (outside Tokyo/London/NY: spread is high; the user does not trade it — 17 Nov).
  Bot rule: `gap.trades(session_ok=gap.in_session(times))` — an entry whose candle is Off is skipped (reason "off",
  pending gap dropped like the other skips); used in the backtest (all variants), the all-pairs table and the
  M1+M5 picture. Report line "🚫 Not taken (Off session …)". Also leave Off out of broker-data analyses.
- **Weekday** of each trade (Tehran time, e.g. "Mon 16 Nov 02:48") in every list, caption and picture title; the
  report has "📅 By weekday (Tehran)". The user wants session / weekday / leg per trade for later data analysis.

## Results so far (gold M1, no spread)
- 6 days: 393 trades, 52%, +13R (before same-colour/M5/leg rules). With ~0.3 spread (avg stop ~$3) ≈ −20R.
- 16–17 Nov (~30 h, same-colour + M5 filter): 39 trades, 46%, −3R; without M5 filter 47 trades, 51%, +1R; Leg 1 50% 0R,
  Leg 2+ 38% −3R (L3+ ≈ 3 losses, 0–2 wins). Losers: stops < $2 (7 of 21), stops just beyond the M5 edge (5),
  sells in the lower half / buys in the upper half of an M5 range (7), late legs (3).

- 16 Nov 16:30 → 17 Nov ~13:35 Tehran (since NY open, ~21 h, M5 filter, legs 1–2, with the setup 2 rule that was later removed), from the live bot:
  | pair | trades | win | R | old rule (fixed 1:1) | Leg 1 | Leg 2 | avg stop |
  | XAUUSD | 41 | 51% | +0.3 | 40, +0.0 | −3R | +3R | $3.38 |
  | USDJPY | 37 | 57% | +5.0 | 37, +5.0 | +9R | −4R | 4.3 pips |
  | EURUSD | 46 | 57% | +6.6 | 44, +8.0 | +7R | 0R | 2.4 pips |
  Setup 2 happened 1 / 1 / 3 times (+0.26R; −1R; +1.6R). Leg and session effects flip between pairs → no rule
  change from one day. Spread kills it on FX: EURUSD stop 2.4 pips (1 pip spread ≈ 0.4R per trade), USDJPY 4.3 pips;
  gold ≈ 0.07R per trade. Waiting for the 6-month broker CSVs.

- **EURUSD broker CSV (user's MT5 export, 17 Nov):** M1, 2026-01-01 → 06-17 plus 16–17 Nov (Jul–Oct missing in the
  file), server time = New York + 7 h (GMT+2/+3), tab-separated `<DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> <TICKVOL>
  <VOL> <SPREAD>` (spread in points; 0 in 75% of bars → raw/ECN account, commission not in the file). Current rules
  (M5 filter from resampled M1, legs 1–2, fixed 1:1): **4,269 trades, 46.3%, −313R before any cost**. Every month
  negative (Jan −90, Feb −92, Mar −60, Apr −21, May −11, Jun −43); Leg 1 −218 / Leg 2 −95; every session negative
  except Off (+7); sells −182 / buys −131; every stop-size bucket negative. Without M5 filter −258R (4,596), all legs
  −371R. Spread at entry ≈ −519R more (0.12R/trade); avg stop 3.1 pips (median 2.5). 16–17 Nov part matches the live
  bot (24 trades, +4R). → The one-day +6.6R was luck; the setup has no edge on EURUSD M1 as defined.
  Scripts were in the session scratchpad (load: tz_localize(server − 7 h, America/New_York) → UTC; M5 = resample).

## Ideas for later (do NOT code until the user asks)
- **`HYPOTHESES.md`** — parked hypotheses, kept apart at the user's request ("keep it separately until I say").
  H1: win/loss sequence on EURUSD (after a win next trade 44%, after a loss 75%) → "wait after a win?".
  H2 (USDJPY only, 15 Jan broker data): losses = tight M1 range, selling the low after a climax, against the M1 trend,
  selling before the range top; wins = sell at the M5 range top, big Tokyo swings, with the M5 channel.
  Use only when the user asks.
- **Day-by-day review of USDJPY broker data (user's request, 17 Nov):** started at Thu 15 Jan 2026 (2–14 Jan only
  warm up the M5 structure). Done: 15–23 Jan (7 days, 243 trades, −1R; H2:
  against-M1-trend losses on every day; climax rule mostly held; late-trend H2i new; tight range only bad when choppy;
  sessions unstable, London+NY overlap weakest). The user does not want the pictures sent (I look at them myself) and
  wants short answers. Week 2 (26–30 Jan) done: 184 trades, −6R; sessions
  flipped (Tokyo worst, London+NY best) → sessions not usable; H2c held every day; choppy range very bad (Fri Tokyo
  1/12). Two weeks: 427 trades, 210 wins, −7R. Week 3 (2–6 Feb): 198 trades,
  −6R. Then a numeric test (see HYPOTHESES.md "first NUMERIC test"): eye-reviewed "against the M1 trend" was hindsight;
  measured with past candles only, "trade in the direction of a big recent move (tr30 > 3 ATR)" is worse, but out of
  sample (9 Feb–17 Jun) skipping it still leaves −111R. Lesson: judge candidate rules with past-only numbers and an
  out-of-sample period, not by eye. Per day: summary, table of trades
  (day number / backtest number), two overview pictures (Tokyo; London+NY), reasons for losses and wins.
- Broker data (planned, user will send later): ~6 months of M1 CSV per pair exported from their broker
  (MT5 Symbols → Bars → Export preferred; keep the Spread column but do not use it yet). Needed from the user: broker
  server time zone (GMT+2/+3), broker symbol names, digits. Plan: gold first to settle the format; build M5/M15 from
  M1; run the gap backtest here in the cloud session (no TradingView needed); report month by month and first vs
  second 3 months; optionally keep compressed copies in `data/` (repo should then be private).
- **Setup 2 during an open trade — TRIED AND REMOVED (user, 17 Nov):** rule was: one position; a same-direction
  Leg 2 gap during a Leg 1 trade, once its entry triggered, moved the TP to setup 2's TP, and after half of setup 2's
  profit moved the SL to 1 pipette beyond entry2. Coded in 35b3a7f, deployed, one day on 3 pairs (table above), then
  the user said "go back to the previous state" → reverted in 244ee0d (fixed 1:1 TP, gaps during an open trade are
  ignored again). Do not bring it back unless the user asks; the code is in git history.
- **Regression and Ricci-flow / topology features: dropped by the user (17 Nov, "forget them").** Results kept in
  HYPOTHESES.md (both ≈ coin flip out of sample). Do not bring them back unless the user asks.
- **No trading at news time** (user's idea, 17 Nov, after the 23 Jan USDJPY spikes): not coded. Needs either a news
  calendar (times of high-impact USD/JPY news) or a proxy (pause after an abnormally large M1 candle / range).
- Spread: the user will handle it later — do NOT add it now. Minimum stop size (~$2 gold, or ATR-based); ATR(14) at entry in the report.
- In an M5 range: sell only in the upper half, buy only in the lower half; stop a little beyond the M5 edge.
- Entry on candle 4 tends to be best (report by entry candle 4/5/6+).
- The user does NOT want a sell-stop entry. Wanted later: a LIVE simulator following bid/ask ticks — after price trades
  beyond the previous candle, follow it and enter the moment it turns (forward paper trading; check TradingView
  bid/ask for gold; define the "turn"; Render must stay on). A "floating" entry offset (ATR / wick / step-down) was
  discussed but parked.

**⚠️ M5 range edge alerts (2 Dec, user: "when price reaches the edge of the 5-min range, an alert — not buy or sell;
the edge is a zone, not one number"; to the 🔔 subscribers, no own button), gold only, `bot/edge_alerts.py`:** M5
structure = `bot/phases.classify` (port of research/classify.py: spikes, channels, ranges; identical output) on the
last 250 CLOSED M5 candles (`m5_candles`, refetched once per new M5 bar) → live range = a range lasting until ≤ 5 M5
bars ago with the last close not > 50% of its height outside. Zones: top = top − 20% … top + 10% of the height,
bottom mirror. First closed M1 candle whose high (low) reaches the zone → one alert; the same edge again only after a
M1 close crosses the middle of the range AND ≥ 10 min later; a different range (boxes overlap < 50%) resets. No alert
in the Off session. Picture: last 120 M1 candles, grey M5 range box with prices, red top / green bottom zone band.
Caption: "⚠️ Price at the TOP/BOTTOM of the M5 range · XAUUSD / 📦 M5 range lo–hi ($h, N min) / 🎯 zone lo–hi ·
visit N / 🕒 time Tehran". Replay of 19 Aug on broker data: 6 alerts. `TelegramBot.edge_tick` in the alert loop.
**Since 2 Dec (later) both M5 alerts send the STRUCTURE PICTURE** (user: "alert me when the 5-min structure changes
or reaches the edge, and draw what happens on M1 inside that structure"): `bot/struct_picture.draw(m1, m5, title,
zone)` = the praised combo look, past-only: last 240 of 600 fetched M1 candles (`live_candles(n_bars=600)`), M5
phases grey behind (range with prices and $ height, channel band, spike), M1 phases in colour (R blue, C teal/orange,
MC purple frame, S green/red; `phases.classify(..., with_micro=True)`, `phases.micro`), edge zone band for edge
alerts; caption gets "🔍 M1 now: …" (last M1 phase). Old 120-candle edge picture only as fallback.
**🧭 M5 structure-change alerts (`edge_alerts.StructWatch`, `TelegramBot.struct_tick`, 🔔 subscribers, gold, no Off
session):** checked once per new closed M5 candle (shared `classify5` cache with the edge alerts): "⚡ M5 SPIKE
UP/DOWN (lo–hi)" (new spike ending ≤ 1 bar ago, once per spike start); "📦 New M5 RANGE lo–hi ($h) · price now at the
TOP/BOTTOM" (the edge alert for that side is then skipped); "🚀/🔻 M5 range … BROKEN UP/DOWN" only when an M5 close is
≥ 25% of the height outside (`BREAK`; a smaller poke keeps the range); "↩️ Back inside the M5 range … (breakout
failed)" if the same range returns within 60 min; "📈/📉 M5 CHANNEL UP/DOWN" (live channel ending ≤ 6 bars ago, no live
range; the same side is not repeated until a range or the other side). Replay 18 Feb 03:00–20:00 UTC: 11 alerts.
Not answered: a Telegram CHANNEL instead of the bot chat? BTC on weekends?

## M1 + M5 structure picture (research, 2 Dec) — user: "this structure is excellent" (picture #18)
Scripts in `research/` (copied from the scratchpad; run from a folder that has `label_pics.py`; they load the gold CSV).
`classify.py` labels every M1 (or M5) candle: **S spike** (≥ 2 strong same-direction candles: body ≥ avg body of 20,
close in the end 35%, small overlap, net ≥ 2 ATR, ER ≥ 0.8; or one huge candle), **MC micro channel** (≥ 5 candles,
no low below the previous low −0.03 ATR (bear: highs), net ≥ 2 ATR, ≥ 70% closes in the direction), **C channel**
(regression of closes, R² ≥ 0.75, move ≥ 2 ATR and ≥ 1.3 × band width, no pullback > 40% of the move, ≤ 50% of the
move in any 5 candles, width ≤ 5 ATR, never starts on a spike bar; trimmed from its extreme to extreme and around
ranges), **R range** (ATR box, slope ≤ 0.35 × height, extended forward until a breakout that does not come back within
10 candles; a breakout whose closes go > 50% of the height outside ends it, e.g. a spike). User feedback used:
pic 2 R1 was a micro bull channel, not a range; pic 18 range runs from after the spike-down to before the spike-up.
`combo.py` = the praised picture: M1 candles (4 h), M5 phases grey in the background (range with prices and $ height),
M1 phases in colour on top. User's view: an M5 range of ~$20 can hold M1 spikes inside it. **Uses future candles
(range extension, channel trimming) → for live signals it must be rewritten past-only.** Not in the bot.
Known issues: M5 channel too wide when it starts at a spike (pic 2), M5 range 18:10–20:10 in pic 2 missed.
**Gap context test, Jan–Feb 2026 gold (all legs, swing SL, 1:1, no spread, M5 context past-only, `research/` +
scratchpad `ctxbt.py`):** 1,467 gaps, 49.5%, −15R. By M5 context: no clear structure 730 / −20R; M5 range middle 154 /
+8R; range edge toward the middle (fading the edge) 80 / 45% / −8R; range edge toward outside 260 / 52% / +10R; just
broke a range, gap WITH the breakout 37 / 62% / +9R (Jan +2, Feb +7); M5 channel WITH 61 / 39% / −13R, AGAINST
47 / +3R; after an M5 spike WITH 59 / −3R. All within noise (±16R ≈ 1 sd for 260 trades) → no rule from it yet.
**Day review "hindsight vs live" (user's method, 2 Dec: pick a random day, look at every signal with the future
known, then at what was visible at that moment, compare, find signs of the next move):** `research/dayreview.py
<date>` (rows: every gap + edge alert, live M5 view past-only, hindsight M5 phase, next 30 min) + `daypics.py <date>`
(4-h hindsight pictures, numbered signals). Day 1 = Wed 18 Feb 2026 (random): 49 gaps, 30 W / 18 L, 4 edge alerts.
Hindsight: M5 channel WITH 13 W / 4 L, AGAINST 1 W / 6 L, range 5 W / 1 L. Live: most channel gaps were "nothing
clear" — the M5 channel needs ≥ 15 M5 bars (75 min) so it is seen too late. Losers: sells against the 15:10 rally
(23, 24, 28), buys at the top after a climax spike (27, 34), chop in an undetected tight M5 range 13:00–15:00 (20, 22).
Idea to test: an EARLY channel sign (breakout of the M5 range + M1 spike + higher lows) to label gaps with/against.
**9 random days (18 Feb, 9 Mar, 1 May, 29 May, 10 Jul, 22 Jul, 2 Sep, 18 Sep, 28 Oct; `NOEDGE=1 python
dayreview.py <date>`, no pictures — user: "no pictures, just test a few days"):** 363 gaps, 50%, +1R. HINDSIGHT M5:
channel WITH 75 / 71% / +31R (good on all 7 days that had one), channel AGAINST 32 / 28% / −14R, range bottom SELL
42 / 36% / −12R, range middle BUY 37 / 35% / −11R, range middle SELL 26 / 65%, range bottom BUY 12 / 75%, nothing
clear 105 / 49%. LIVE (past-only) labels: all ≈ 50% (channel seen live for only 26 gaps). Live signs tested: M1 spike
in the last 10 bars WITH the gap 154 / 53% / +10R, AGAINST 19 / 42%; "early trend" (regression of the last 30 M1
closes, R² ≥ 0.6, move ≥ 3 ATR) WITH 114 / 52%, AGAINST 40 / 55% → no use (it finds 34 of the 75 channel-WITH gaps
but also 79 others). Caution: the hindsight channel is partly circular (the future move that makes the channel also
makes the trade win). Next idea: a live detector that guesses "an M5 channel is forming" much earlier.
**Early-channel / M1-structure signs (2 Dec, user: "can't we find better signs, e.g. M1 higher highs, structure
broken"):** Jan–Feb gaps (1,467): HINDSIGHT M5 channel WITH 274 / 61% / +60R, AGAINST 108 / 19% / −68R (big, but
partly circular). Live M5 signs (`earlych.py`: M5 HH+HL, 1-h regression, range just broken, fresh M5 spike; 9 days)
catch ~80% of channels but fire everywhere → WITH 52% / AGAINST 45%. Live M1 signs (`m1feat.py`, fractal swings
2 bars each side over 180 bars): they agree with the hindsight channel 90–95% of the time, but gaps WITH an existing
M1 trend LOSE (HH/HL WITH 47%, BOS WITH 48%). Best on Jan–Feb: gap WITH an M1 CHoCH (first break against the
previous swing sequence, ≤ 30 bars ago) 57% both months (+36R on 260). **Out of sample over all 11 months
(`choch_oos.py`, 8,681 gaps, all 48.2%, −309R): CHoCH WITH 1,518 / 51.0% / +30R, Mar–Nov ≈ 50% (−4R) → Jan–Feb was
luck; no edge.** HH/HL AGAINST 2,482 / 50.6% / +32R (May +29 carries it). BOS WITH 7,074 / 48% / −290R ≈ all gaps.
Live M5 early signs on Jan–Feb (`earlych2.py`, 1,467 gaps): combined score WITH 583 / 49%, AGAINST 455 / 51%;
"gap against a fresh M5 spike" (19% on the 9 days) = 44 / 48% → no edge either.
**M5 range zone + M1 sign, 11 months (user 2 Dec: "we know we're at the bottom of an M5 range, now we want M1
higher highs, a trend"; POC dropped by the user; `rngctx.py` = live M5 range per gap via `edge_alerts.live_range`,
8,681 gaps, 2,775 inside a live M5 range):** BUY at the bottom third / SELL at the top third = 471 / 44.8% / −49R
(only 3 of 11 months positive); + M1 CHoCH in the trade direction 101 / 45.5% / −9R; + M1 HH/HL 60 / 40% / −12R →
the user's idea LOSES with the gap's M1 swing stop and 1:1. Middle 782 / 49%. Gap at the far edge (buy at the top,
sell at the bottom) 1,522 / 49.7%; + M1 CHoCH 234 / 55% / +24R (5/11 months positive). Outside any M5 range 5,906 /
48% / −238R. Possible reason: the bottom of an M5 range gets overshot (stop runs), so an M1 swing stop + 1:1 is the
wrong trade there. **Tested (`m5trade.py`, user: "yes, and the channel must be seen on M5 too"): same gap entries,
stop 10% of the height beyond the live M5 range edge (channel: beyond the channel line), target the middle or the far
edge, max 12 h:** range edge 483 gaps → gap rule −57R; M5 stop + target MID 42% −64R (3/11 months +); target FAR 22%
(avg win 2.8R) −83R; with M1 CHoCH / HH/HL still negative. Live M5 channel pullback WITH (gap near the lower line of a
live up channel, mirror) only 96 gaps: gap rule 52% +4R, MID 54% −2R, FAR 34% −4R. Channel AGAINST (live) 379 / 50%.
→ Buying the bottom / selling the top of a live M5 range with these gaps loses whichever stop/target; the live M5
channel is too rare/late to matter. No rule found.
**ICT setup test (user's screenshot 2 Dec: liquidity sweep → MSS → FVG retrace entry, stop below the swept low,
target opposite liquidity, London/NY; `research/ict.py <SW> [idm]`, gold M1 11 months, past-only, both sides):**
clear low = lowest low of ±SW bars, ≤ 4 h old, not yet taken; sweep = a bar ≥ 1 pipette below it and a close back
above within 3 bars; MSS = close above the last 2-bar fractal high before the sweep within 30 bars (a new low below the
sweep low cancels); FVG = the LAST bullish gap (`find_gap`) from the sweep to the MSS bar; limit entry when price comes
back to the gap's top edge (or its middle) within 30 bars; SL = sweep low − 1 pipette; targets 1R / 2R / "liq" =
nearest untaken ±SW swing high above; entry bar must be London or NY; exit cap 24 h; spread = broker SPREAD at entry.
Results (edge entry, target liq, after spread): SW 10 513 / 43% / +9R; SW 15 378 / 41% / +7R; **SW 20 295 / 41% /
+46R (avg +0.16R, 7/11 months +, Jan–May +11 / Jun–Nov +35, buys +29 sells +16, t ≈ 1.5)**; SW 30 202 / 39% / +24R;
SW 30 mid entry + 2R 186 / 38% / +23R (9/11 months +). Median stop ≈ $5.5, so spread costs little. First setup that
stays positive after spread, clearer swept lows better — but small sample, 12+ variants tried, not significant yet.
Sessions unstable (London +44, NY +26, London+NY overlap −22 for SW 20). **Inducement (user's idea): entries where a
2-bar fractal low formed above the FVG after the MSS (so it was taken on the way back) vs not, SW 20:** liq target
IDM yes 76 / +15R (avg +0.20) vs no 219 / +30R (avg +0.14); 2R target IDM yes 79 / −3R vs no 224 / +26R → no clear
effect (samples ~75).
**User's inducement = MSS reference (2 Dec: "in a down move the correction peaks are the inducements; the first one
taken by a full-body candle = structure broken"): `ict.py <SW> lh [body]`, `SYM=EURUSD|USDJPY` env for FX.** "lh" =
MSS reference is the last LOWER fractal high before the sweep (buy; mirror for sells); "body" = the breaking candle is
bullish, opens below the peak and its body is ≥ 60% of its range. Gold, edge entry, target liq, after spread: SW 20
lh 326 / 42% / **+74R** (avg +0.23R, 8/11 months +, Jan–May +17 / Jun–Nov +57, buys +40 sells +35, max DD 13R, t ≈
2.2, ~7 trades/week); SW 20 mid+liq 293 / +75R (9/11); SW 15 lh +33R; SW 30 lh +31R (mid+2R +34R, 9/11); body only
+6R; lh+body +37R → the lower-high reference helps, the full-body rule hurts. **Out-of-sample on FX with the same rules
(SW 20): EURUSD (Jan–Jun) lh 164 / 30% / −24R after spread (no lh −35R), every variant negative even before spread;
USDJPY (Jan–Jun) lh 151 / 35% / −10R (no lh −6R).** → The gold result does NOT carry over to FX; ~25 variants were
tried on gold → likely partly overfit or gold-specific. Not a rule yet.
**More ICT on GOLD only (user: "just gold"), on the SW 20 lh setup:** killzones / Silver Bullet by NY entry hour
(edge, liq, after spread): London KZ 02–05 57 / +1R, NY KZ 07–10 81 / +9R, the three SB hours 71 / +7R, OUTSIDE the
killzones 188 / +64R → no help. Premium/discount (`pd` = entry position in the leg sweep-low → highest high since the
sweep): with the liq target, discount (≤ 0.5) edge 108 / 31% / +47R (avg +0.43) and mid 131 / +64R (avg +0.49, 8/11
months +, t ≈ 2.0) vs premium edge 218 / +28R (avg +0.13); with a fixed 2R target discount is no better (+3R vs
+38R) → the gain comes from the larger reward to the liquidity target, not a higher win rate (31% vs 47%). Asian
range + Judas swing (`asia`: level = Asian low 19:00–24:00 NY, sweep 00:00–12:00 NY, reclaim within 30 min, target =
Asian high): 467 trades, 13% win, −132R (liq), 1R ≈ 0, 2R −67R → no edge.
**Trend-continuation FVG (user's 2nd post 2 Dec: HTF structure HH+HL with BOS, liquidity BSL above / SSL below,
FVG in the direction of the structure; user wants 2–3 gold setups a day; `research/trendfvg.py <HTF> <LTF> [K]
[first]`):** HTF fractal swings ±K (2) confirmed past-only; uptrend = last two swing highs and lows rising; LTF bullish
FVG formed after the last HL and above it; limit entry back at its edge/middle within 60 min; SL = HL − 1 pipette;
targets 1R / 2R / liq (highest high since the HL); no Off session. H1+M5: 11.4/day, all variants ≈ 0 (avg −0.03 …
+0.02R; 2R +62R on 2,599 = +0.024R); "first" = only the first FVG after each HL: 1.7/day, 2R +25R (avg +0.065, 7/11),
others negative. M15+M1: 70/day ≈ 0; first: 7.4/day, all negative after spread. Stops are wide (H1 median $22–38,
M15 $11–17). → No edge in trend continuation; the sweep-reversal setup (SW 20 lh, ~1.4/day) stays the best.
**Sweep-reversal setup on M5 candles (`TF=5 python ict.py <SW> [lh]`, LOOK 96 bars, cap 1 day):** SW 10 lh 98 / −8R,
SW 20 lh 56 / −4R, SW 10 / SW 20 without lh ≈ 0 (0.2–0.4 setups a day, median stop $11–16, t < 0) → no edge on M5;
the gold M1 SW 20 lh result stays alone (and with FX negative, partly-overfit is likely). 2–3 good setups a day not
reached: SW 10 on M1 gives ~2.3/day but ≈ 0R.
**Pullback on the lower TF (user 2 Dec: "the pullback must be seen on the lower timeframe") = the M1 sweep-reversal
setup only WITH the higher-TF trend (`research/htf.py <pkl…>`: M5 / M15 / H1 fractal ±2 swings, past-only; trend up =
last two swing highs and lows rising):** M15 WITH helps for SW 15 / 20 / 30 in both halves of the year, M15 AGAINST
≈ 0 or negative. Edge entry, after spread: SW 20 lh + M15 WITH → liq 86 / 49% / +45R (avg +0.52, t 2.2), **1R 89 /
64% / +23R (t 2.5, 9/11 months)**, 2R 89 / +23R; SW 30 → 1R 57 / 67% / +18R; SW 15 → liq 124 / +24R (9/11), 1R 55%.
SW 10 lh (2.5/day overall, +28R) + M15 WITH ≈ 0. Adding "M5 against" (pullback visible on M5) halves the count for a
small gain. M5 trend WITH is rare (0.1–0.4/day). H1 WITH/AGAINST mixed. Count only ~0.4–0.5 a day (SW 20 / 15).
**1:2 on that filtered setup (user 3 Dec: "does it give 1:2 too, 2–3 times a week?"), M15 WITH, after spread:** SW 20
edge 2R 89 (1.9/week) / 43% / +23R, max DD 7R, 7/11 months; **SW 20 MID-of-gap entry 2R 77 (1.6/week) / 49% / +35R
(avg +0.46, max DD 7R, 10/11 months)**; SW 30 mid 2R 51 (1.1/week) / 53% / +29R (9/11); SW 15 mid 2R 115 (2.4/week)
/ 41% / +23R (8/11); SW 15 edge 2R 130 (2.8/week) / 37% / +11R. Longest losing streaks 5–11 trades at 2R.
**End of 2 Dec (user: "enough for today"):** NOT deployed yet (branch only, tests pass): M5 range edge alerts, M5
structure-change alerts, structure picture. Open proposal: an alert for the M1 sweep-reversal setup (SW 15/20, lh,
FVG, entry zone / SL / 1R + liq target, label "with / against the M15 trend") for demo forward-testing; user has
not answered. Open questions: Telegram channel instead of bot chat? BTC weekends for the new alerts?


## User's candle-by-candle structure (3 Dec, being TAUGHT by the user — **user: "I'm not talking about setups and stops yet" → only learn and draw the structure, NO trade tests until the user asks**; keep exactly; `research/pullback2.py`,
`pullback_down.py` draw it on gold M15, 9 h windows)
- Uptrend = every candle's high AND low above the previous candle's; downtrend = mirror. Two phases: MAIN and
  CORRECTIVE (pullback). A pullback on M15 = a range on the lower timeframe.
- Uptrend: a candle whose low (wick counts, colour does not matter) goes below the previous candle's low = pullback
  starts → DASHED line from that low to the violating candle (the user wants dashed here). Downtrend: mirror on highs.
- Inside bar (high ≤ and low ≥ the comparison candle) is ignored: the next candle is compared with the MOTHER bar
  (user's special case: after bearish candles an inside bar, the next candle breaks the inside bar's high but stays
  inside the mother's range → nothing happens).
- **Red dot = END of the pullback (user: "remember this")**: uptrend = the lowest low of the pullback, confirmed when a
  higher low comes (dot under that candle); downtrend = the highest high, dot above. **Yellow dots = every candle of the
  corrective phase** (uptrend on its high, downtrend on its low), from the violating candle to the end. No boxes /
  no shading (user). The overall trend does NOT flip at every pullback (my first try flipped it — wrong); how the
  user decides the overall trend live is NOT yet taught (pictures use the 9-h window's net move = hindsight).
- **Test (user 3 Dec: "after the M15 pullback ends, take the first M1 gap in the direction — how much does it give?";
  `research/pbgap.py`):** M15 pullback-end (HL confirmed at the close of that candle; both directions run, since the
  user's live trend rule is not taught yet) → first same-side M1 gap within 60 min → bot gap rule (entry 1 pipette
  beyond the previous candle within 30 bars, swing SL, 1R / 2R), no Off session, after spread: no filter 6,169 (27/day)
  / 47.5% / −509R (1R), −466R (2R), 0–2/11 months +; with the M15 fractal trend WITH 1,764 / 45% / −234R; AGAINST
  −98R; H1 trend WITH 1,730 / 50% / −57R (1R), −6R (2R); M15 & H1 WITH 503 / −56R. → negative everywhere; the key
  missing piece is the user's own rule for the overall trend (the candle structure alone fires ~27 times a day).
- User 3 Dec: "with the last red dot, the candle after it on M15 making a higher low (uptrend) and also a higher high =
  confirmation, price is going to break the previous high". Note: with the inside-bar rule a non-inside candle with a
  higher low ALWAYS has a higher high, so the `hh` run was identical. Variant `flip` (one trend at a time: uptrend
  until a low breaks the LAST red dot, then downtrend from there, mirror): 2,368 (10/day) / 46% / −253R (1R);
  H1 trend WITH 694 (3/day) 2R +27R after spread (avg +0.04, 5/11) — noise; everything else negative.
- User 3 Dec: "after that it is entering where it will probably go and break the LAST DASHED LINE" → target = the
  last dashed-line level (`research/pbdash.py`): price reaches the dashed level before breaking the red dot in 80.5% of
  6,679 pullback ends (H1 WITH 81%, AGAINST 80% — no difference; the dashed level is usually close). First M1 gap →
  bot entry → TP = dashed level: SL M1 swing 2,543 (11/day) / 34% (median RR 2.2) / −203R after spread; SL = red dot
  − 1 pipette 2,136 / 50% (RR ≈ 0.95) / −48R; H1 WITH + red-dot SL 616 (2.7/day) / 53% / +66R after spread but t ≈ 0.8
  (August +50 carries it; buys −31, sells +98) → not robust.
- **Market structure (user's sketch 3 Dec, confirmed "yes, right"; `research/msfull.py` draws it on gold M15 as a line
  chart):** uptrend starts at the **market-structure low** = the farthest point from the previous high; breaking that
  previous high = **BOS** (line from the previous high to the break) confirms the uptrend. Pullback ends inside the
  main phase = ORANGE dots in the sketch (= the red dots above). The highest point of the main phase = **market-structure
  high**. The FIRST time the LAST pullback-end dot is broken (short line from it to the break) = main trend over →
  **corrective trend** (drawn dotted). The lowest point of the correction = next market-structure low (green); a BOS
  line from the market-structure high to the right = the level whose break confirms the next uptrend. Green dots =
  market-structure points (previous high, MS low, MS high, correction low). Downtrend = mirror. Not yet taught: what
  happens if the correction goes below the MS low.
  User 3 Dec: candle charts please; "the pullbacks with the dashed lines, still above the previous low, are what define
  the uptrend structure — if THEY are violated we are in the corrective phase" (= the pullback-end points; the last one
  broken → correction). `research/msfull_c.py` = candle version (dashed violations in the main phase, orange ends,
  green MS points, BOS lines, correction candles pale).
- **User's screenshot test (3 Dec, MT5 mobile XAUUSD M1 2 Dec 14:54–15:55; `research/shot.py` reads the candles from
  the image pixels, `shot_draw3.py` draws on it):** user: trend found correctly, inside-bar handling praised ("the
  dashed line moved to the mother bar's low — I enjoyed it, bravo"). **Correction rule (user):** the correction does
  NOT start at the MS high — the down move after the MS high is still a pullback of the MAIN phase (its lows get
  orange dots) until the FIRST time one of the uptrend points (the last one) is violated in the future; only from that
  candle is it the corrective phase, and inside the correction we track the HIGHS (mirror: dashed lines on highs,
  pullback-end dots on highs). My wrong version started the correction at the MS high.
- **Wick breaks (user 3 Dec):** if a structural low (in a down move; mirror for highs) is taken only by a WICK, it is
  NOT accepted as broken — the low is MOVED to that wick's low (it can keep moving lower and lower); the level is
  only really broken by the candle's BODY beyond it (user confirmed: "no, it must be broken with the body"). User 3 Dec
  confirmed: the LAST PULLBACK-END point (orange) may be taken by a WICK = the moment we know we are in the CORRECTION
  (this replaces the earlier "last point broken by a body"); only the VALID high/low (extreme of the main phase) needs a
  BODY break before the STRUCTURE IS BROKEN (wick → level moved). User's word: the structure "breaks"
  (ساختار می‌شکند), never "changes". Pullback starts: wick counts too.
  PURPOSE (user 3 Dec): all this is to tell the MAIN phase from the CORRECTION. The main phase is known only once the
  correction is known; the correction is known when an orange point is taken (wick enough) → the highest high = valid
  high, the move against it = correction.
  STRUCTURE INSIDE STRUCTURE (user 3 Dec): the correction has its own mirror structure (same rules). `research/msnest.py
  <seed>` = msfull_c + inside the correction purple dashed lines / purple pullback ends and the inner valid low/high
  (when an inner purple point is taken). Sent 10 Feb 2026 picture (seed 5, #2).
  END OF THE CORRECTION (user 3 Dec): the valid high is later broken (body) by a move that starts from a low → that
  low = end of the correction; from that low, the move that breaks the previous valid high is the MAIN leg again (main
  phase counted from the correction's lowest low, known at the body break). TREND FLIP (user 3 Dec): a body beyond the MS
  start (uptrend: below the MS low) during the correction = the trend has reversed (now a downtrend).
  ORANGE DOTS IN THE CORRECTION TOO (user 3 Dec): uptrend correction → orange pullback-end dots on the HIGHS (same
  colour as the main phase, purple dropped); when the first one is taken → probably a higher low follows = new main leg
  that goes to break the previous valid high. msnest.py draws that and labels "end of correction? new main leg likely".
  NO MOTHER BAR IN THE STRUCTURE (user 3 Dec, after 10 Feb 19:00 M15 swallowed 6 candles: "in the structure don't draw
  it because of the mother candle, otherwise you saw it right"): an inside bar itself does nothing, but the NEXT candle
  is compared with the inside bar (the previous candle), not with the mother. msnest.py does this (msfull_c etc. still
  use the mother rule). User's own reading of 10 Feb: 19:00 low 4998.88 → main up to 5040.20 (valid, 21:15) → correction
  to 5004.87 (22:00) → main again; matches the rules without the mother bar. msnest.py also marks "trend reversed"
  (close beyond the MS start during the correction) and "valid" at the correction's extreme.
  CORRECTION IS SHORT (user 3 Dec, 6 Apr markup: "you count even the new main leg as correction"): pale = ONLY valid
  → correction end; from the correction end the new MAIN leg starts (normal colour). `research/msnest2.py <seed>`: after
  the outer valid extreme, the opposite structure runs as sequential cycles main → valid → correction (pale) → body
  break of the valid (wick moves the level) → main from the correction end …; "main"/"valid" labels, trend reversed.
- **Swing high / swing low = FRACTAL (user 3 Dec, "just listen" mode — nothing drawn yet):** 3 candles; the middle
  candle's high higher than both neighbours' highs = swing high; middle low lower than both = swing low.
- **Liquidity (user 3 Dec, listen mode, schematic "Liquidity Grab = Liquidity Sweep"):** buyers below with stops under
  them, sellers above with stops over them; the market maker runs the stops above, then brings price down to run the
  stops below (one candle with long wicks both sides) = liquidity. It need not be ONE candle: it can take several
  candles to run the stops on both sides.
- **FVG (user 3 Dec, listen mode):** FVG = our own gap (`find_gap`, colours do not matter). Market-maker view: price
  must pass through every price TWICE; a gap = price passed once = INEFFICIENT; when price comes back into it (even
  only with a wick) the gap is filled = EFFICIENT.
- **Three gap types by candle-3 close (user's screenshots 3 Dec, Instagram "tradinghacked", bullish case; asked my
  opinion, not tested):** (1) FVG = C3 closes inside C2's upper WICK (not above C2 high) → wait for the retrace into the
  gap / its 50%, long, stop below the gap; (2) BREAKAWAY gap = C3 closes ABOVE C2's high → strong, may not come back;
  (3) IFVG = C3 closes inside C2's BODY → weak; if later a close goes below the WHOLE gap it becomes an inverse FVG →
  short on the retest, stop above it. **Tested 3 Dec (user asked; `research/fvg3.py`, TF env 1/5/15, gold 11 months,
  every gap, both sides, no Off, after spread, candle path for two-sided bars):** video trades lose everywhere, even
  before spread: retrace to the gap EDGE + stop beyond the gap, 1:1 win 28–35% (M1 −5.5k…−17k R per type, M15 −264…−596R),
  50% entry worse (20–25%), IFVG short on the retest 1:1 win 28–31% (all negative, 0/11 months). → once price comes back
  into a gap it usually goes THROUGH it; gap edges are not support/resistance here. Our old bot entry split by type:
  M1 all ≈ 47% / negative; M5 breakaway 5,190 / 51% / +46R (6/11), M15 breakaway 1,560 / 51.5% / +37R (7/11), ifvg-type
  M15 +19R — ≈ noise. No rule. **Re-checked 8 Dec (Instagram video, `research/fvgclaims.py`):** price returns into
  the gap 81–95% (breakaway too); after the return it closes through the whole gap first ~58–62% vs continues ~38–42%.
- **BOS / CHoCH (6 Dec, user confirmed CHoCH):** until the first orange is taken we are IN the trend; the first orange
  taken = correction. **CHoCH = a BODY close beyond the low of the main trend (the MS low / start of the uptrend; mirror)
  → the correction has itself become a trend (downtrend), its start = the valid high.** BOS (my proposal, not yet
  confirmed) = body beyond the valid high → the old trend goes on.
  **Inducement (6 Dec, user):** the orange points INSIDE the correction = inducements; an inducement may be taken by a
  WICK; the main trend's low (MS start) only counts as broken by a BODY (CHoCH). User wants a system: structure on a
  chosen higher TF (e.g. M15), trigger on a lower TF (M5 / M1).
  **Tested 6 Dec (`research/struct_mtf.py`):** HTF M15 user structure (284 corrections in 11 months, ended by BOS 63% /
  CHoCH 37%) + trigger = first inducement of the correction taken on the LTF (wick or body close), stop beyond the
  correction extreme, targets 1R / 2R / HTF valid high: ~5/week, all ≈ noise (best M1 wick 1R 260 / 55% / +23R, t 1.4).
  **User's real idea (6 Dec): M15 structure = bias only, then EVERY M1 gap in that direction (`research/struct_gap.py`):**
  1R WITH 25,403 gaps / 48% / −1,970R (main phase −230R, correction −1,740R) vs AGAINST −2,324R → bias barely helps,
  all negative after spread; 2R WITH main phase −74R (best). Same lesson as before: the M1 gap + M1 swing stop is the
  problem, not the direction.
  **OTE + user's M15 structure (`research/struct_ote.py`):** OTE M15 strict 1R split by the structure at entry: WITH
  414 / 57% / +50R vs AGAINST 473 / 61% / +94R (mostly during the structure's correction) → filtering OTE by the
  structure only removes good trades; plain OTE (888 / +145R) stays best.
  **Split (`research/struct_ote2.py`):** OTE in the direction of the M15 correction: SELLS (M15 uptrend in correction)
  240 / 65% / +68.5R (10/11 months), BUYS 218 / 56% / +22.6R (8/11). **User idea: M15 MAIN phase (first inducement not
  taken) → only trend-direction OTE on M1 signals:** 1,105 (24/week) / 53% / 1R 0R, 2R −1R → no edge.
  **OTE level 38/50/62/70.5% (`research/struct_ote_lvl.py`):** 70.5% stays best; in the M15 main phase 50% gives 3×
  the trades (138) but +0.11R/trade vs +0.25 and stop $20. Best "ride the main trend": M5 OTE 70.5% WITH the M15 trend
  while M15 is in correction: 1,149 / 55% / 1R +81R, 2R +139R (see GOLD_FINDINGS).
  **Structure M5 + OTE M1 (`research/struct5_ote1.py`):** M5 main phase WITH trend 70.5% 907 / 1R −18R; 50% 1,815 / −57R
  → M1 entries fail whatever the structure TF.
  **Later 6 Dec (all in GOLD_FINDINGS):** OTE M15 by session (NY best, Tokyo weakest), compounded equity (1% ≈ +2.7%/week
  in backtest, DD 12%; 3% DD 35%), prop simulation (0.5–0.75% passed 100%), RR 1.5 / 2 worse than 1:1, Gann Square of 9
  = random. Second book (user 6 Dec): "Pure Price Action and Market Structure with SMC" (King James, 63 pp., EURUSD
  M1) → notes in `research/SMC_BOOK_NOTES.md`. Order block tested (`research/ob.py`): loses on M15 and M5. Range fakeout (`research/fakeout.py`): ≈ noise. Third book (Chinese Pinbar "naked K-line", Xu Jiacong) → `research/PINBAR_BOOK_NOTES.md`, `research/pinbar.py`: no edge M5–H4. Fourth book (Rayner Teo, "Price Action Trading Secrets", image PDF) → `research/RAYNER_BOOK_NOTES.md`: mostly generic (MAEE/MBEE/journal); untested ideas = buildup breakout, gold trending-vs-mean-reverting (Unger), 50-MA distance filter on OTE. Open M1 scan (`research/m1scan.py`, 20 new features + boosted trees, train Jan–Jun / test Jul–Nov): no 1:1 edge on M1 at $2/$4/$8.
- **Trading WITH the correction (user 4 Dec: "logical? simple test on 1–2 months"; `research/corrtrade.py`, TF env,
  default M15, past-only, no mother bar):** correction known (last orange taken) → first LOWER HIGH inside the
  correction (inner pullback end on highs, confirmed by a lower high) → sell at that candle's close (downtrend mirror);
  stop A = beyond that lower high, B = beyond the valid high; target 1R / 2R / MS low; one per correction, no Off, after
  spread. Jan–Feb: 51 trades (~1/day), A 1R 37% −14R, 2R −19R, MS-low target −5R; B 1R 40% −10R, MS −3R → negative.
  All 11 months: 249, A 1R 52% +5R, A MS-low 23% / +23R (avg +0.09, median RR 5.6), B 1R −18R → ≈ noise. No rule.
- **ICT book (user sent 4 Dec: LumiTraders "Unlocking Success in ICT 2022 Mentorship", 407 pp., "read it all"):**
  read; my notes + what is already tested vs not in `research/ICT_BOOK_NOTES.md` (the PDF itself is not in the repo).
  **Tested 4 Dec (user: "test where the book is useful"; `research/ictbook.py` A–E, `research/ote_m1.py`):**
  A time (NY): weekly high Fri 26% / Mon 23% / Tue 19% / Wed 17%, weekly low Fri 30% / Mon 30% / Tue 9% → the book's
  "Tue/Wed" does NOT hold on gold; daily H/L hour: 17–24 40%, London 02–05 only 6%, 07–12 27%, 12–17 21%.
  B ch.32 daily bias (3-candle daily swings): 39 setups, next day takes the 3rd candle's level 54% vs base 46–50%;
  bias state → next day closes that way 43–46% → no use. D Asian range SD fade: ~1/week, negative. E midnight-open
  Judas (with bias): 2R 210 / 37% / +16R (≈ noise), PDH/PDL target −8R.
  **C OTE = the one that works:** M15, bullish MSS = close above the last 3-candle swing high; leg low = lowest low from
  that high to the break; running leg high; LIMIT at 70.5% of the leg (moves up with new highs), cancel if the leg low
  breaks or 48 bars pass; stop = leg low − 1 pipette; no Off session; both sides; after spread. Exits checked on M1
  candles (two-sided M1 bar = loss): **1R 915 trades (~20/week, ~4/day), ~59% win, +161R (avg +0.18R, t ≈ 4–5),
  10/11 months +, H1 +98 / H2 +63, sells +115 / buys +47, median stop ≈ $8.5**; 2R +113R, target = leg high +98R.
  The ch.32 daily-bias filter does not help. (A first version without the fill-candle fix showed 77% — a bug.)
  Caveats: exact touch = fill (slightly optimistic), trades can overlap, one gold-only sample; next check = out of
  sample on EURUSD / USDJPY CSVs before any live use.
  **Robustness on gold (user 4 Dec: "I only trade gold" → no FX check; `research/ote2.py`):** holds on M5, M15 AND
  H1 signals, with strict fill (10¢ past the level) and one trade at a time: 1R M5 2,391 / 54% / +134R (stop $4.8),
  M15 815 / 59% / +127R (stop $8.7), H1 208 / 62% / +49R (stop $17); 9–10/11 months each; every weekday +; almost every
  Tehran hour +. 2R also positive on all TFs. The book's "FVG inside the OTE zone" filter makes it WORSE.
  **OTE + M1 gaps (user 4 Dec, `research/ote_gap.py`):** gaps WITH the M15 OTE, bot entry + M1 swing stop, lose:
  inside the OTE zone 252 / 47% / −25R; during the open OTE trade 4,102 / 48% / −339R. Gap entry with the OTE stop
  (below the leg low) 252 / 55% / +21R (t 1.3) — weaker than the plain OTE limit → keep OTE as a limit order.
  OTE on M1 signals (`research/ote_m1tf.py`): ~250/week, 1R −150…−549R; 2R +641R with touch fill but ≈ 0 strict → M1 NOT usable;
  M15 is the sweet spot (M5 small edge, H1 fewer trades).
  OTE M15 half at 1R + rest at BE → 2R (`research/ote_partial.py`, strict): 887 / 59% / +129R (avg +0.145, 10/11, max DD
  14.8R) ≈ plain 1R (+145R, DD 12.6R); plain 2R DD 27.9R. Rest at 3R or the leg high ≈ the same.
- **Always separate MAIN and CORRECTION clearly (user 3 Dec).** `research/msphase.py`: a coloured strip above the
  chart (green "MAIN PHASE ↑/↓", orange "CORRECTION"), a vertical line at every phase change, correction candles pale;
  no box over the candles. Correction ends when a BODY passes the MS high (uptrend; mirror) → new main phase; a body
  below the MS low is shown as "?" (not taught yet).
- **Valid low / valid high (user 3 Dec):** the moment we know we are in the CORRECTION (body broke the last point), the
  extreme of the main phase becomes VALID — in a downtrend the lowest low of the main phase = a "valid low" (uptrend:
  the highest high = valid high). (= the MS point / BOS level whose body break ends the correction.)
  A wick-only pass of the valid low/high also MOVES it to the wick's extreme (user: "yes").
- `research/msall.py` = all rules together (gold M15 candles): MS points green, BOS by body (wick → level moved,
  hollow + arrow), main-phase violations dashed + orange pullback ends, last point broken by a body → CORRECTION
  (phase strip + vertical line, pale candles), valid high/low from that moment (green line, steps when a wick moves
  it), inside the correction the mirror structure (dashed on highs/lows, YELLOW pullback ends), correction ends when a
  body passes the valid level → new MAIN phase; a body beyond the MS start point → "?" (not taught).
- **Correction starts AT the valid high (user 3 Dec, re-sent sketch, "yes, right"):** breaking the last point is only
  when we KNOW we are in the correction; once known, the correction phase is counted from the valid high (the highest
  high of the main phase; downtrend mirror). So MAIN = MS low → valid high, CORRECTION = valid high → the body break of
  the valid level. `msall.py` draws the strips that way and runs the in-correction mirror structure from the valid high.
- `research/msengine.py <days>` = continuous multi-cycle engine (strictly sequential, no overlap): MAIN (scan → valid
  extreme) → CORRECTION (valid extreme → body break) → next MAIN scanned from the break (MS start = correction extreme),
  or "? trend flip" when a body passes the MS start (not taught; treated as a reversal). Drawn for the LAST 2 DAYS OF
  THE BROKER CSV (13–17 Nov 2026) — the real last two days are not in the cloud (data ends 17 Nov; TradingView not
  reachable here) → needs a fresh export from the user or a live bot command.
- **User 3 Dec: "you are making it too complicated"** → keep the structure pictures and explanations SIMPLE (few
  marks, short text); ask before adding anything the user did not teach.
- **The picture style the user wants = `msfull_c.py` (sent back 3 Dec: "I don't understand these circles at all, what we
  had before was good, exactly like this")**: candles, green MS points, BOS lines, dashed pullback starts, orange
  pullback ends, pale correction candles + "correction" text. NO yellow dots, hollow circles, arrows, strips or "?".
  `research/msplain.py <days>` = the continuous engine drawn in that same style.

## USER'S STRUCTURE ENGINE (14 Dec, user: "I want you to know this as MY structure engine") — M5 candles, CODED in `bot/engine.py` (deployed 14 Dec)
Taught with sketches (downtrend case; uptrend = mirror, not yet confirmed by the user). User: "don't do anything until I
say" → only remember it.
- Downtrend: HH (trend start) → lower highs … **A = the last lower high**, **B = the lower low (LL)** after it.
- **C** = an M5 candle that CLOSES above A's HIGH (upper wick of A). A wick above A is not enough.
- Then four scenarios (all need an M5 CLOSE, a wick never counts):
  | scenario | what happens | result |
  | 1 | a HIGHER LOW above B forms, then a close above **C's high** | **BOS up (buy)** |
  | 2 | a close above **HH** (start of the downtrend) | **CHoCH** (trend turns up) |
  | 3 | a close below **B** | **BOS down (sell)**, downtrend goes on |
  | 4 | price stays between B and C | **WAIT** → wait for a higher low (think buy) or a lower high (think sell) |
- **Fake-breakout exception:** C closed above A's high, and the VERY NEXT M5 candle after C (= the next 5 M1 candles,
  the detail can be seen on M1) CLOSES below **A's LOW** (lower wick of A) → C was a fake breakout → keep thinking SELL
  from there (no WAIT). If the next M5 candle does not do that → WAIT as in scenario 4.
- Uptrend = mirror (user confirmed 14 Dec).
- **Code (`bot/engine.py` `engine_state(h, l, c)`, 14 Dec):** swings = 3-candle fractals; A = last swing low (uptrend
  coords) after the trend start; a wick moves B; C = close beyond A → WAIT; level C = extreme since C until the first
  counter swing forms (then frozen) → close beyond it = BOS against (trend flips, start = extreme since the old start);
  close beyond B = BOS with the trend (A = extreme since C); next candle after C closes back beyond A's other side =
  fake breakout (back to trend); close beyond the start = CHoCH. WAIT bias = last swing (higher low → BUY, lower high →
  SELL, none → WAIT). Returns side, mode, bias, start, A, B, C, events, lo/hi (band = start ↔ B). 4 ms on 2000 bars.
  Broker M5 20–28 Oct: 76 events, sliding windows bias −1 131 / +1 131 / WAIT 46.
- **In the bot (14 Dec, user: "short caption: XAUUSD SELL / SL / TP / (time Tehran); TP+SL like TradingView; a
  statement button for today since 00:00 Tehran and the week since Monday; same 1-min gap and trigger rules; Dow Jones
  too"):** `BiasGapWatch.state_at` = `engine_state` (the old `bias_state` / `close_only` no longer used; `/close`
  only says "closes always"). Caption = 4 lines `XAUUSD BUY` / `SL: x` / `TP: y` / `(HH:MM Tehran)`; TP caption
  `XAUUSD BUY ✅ TP` / `TP: y` / `(time)`. M1 picture: RR box as before, band, black line "M5 A (last higher low / lower
  high)" and in WAIT a purple dashed "M5 C … close beyond = BOS" line (valid / idm / cur marks removed). Structure-event
  picture: start / B / A dots + "BOS"/"CHoCH" tags (no B/C circles any more — those letters belong to the engine).
  **Later 14 Dec (user: "no A B C lines; nothing on the chart except SL and TP"):** the M1 signal / TP picture = only
  candles + the RR box with Entry / SL / TP lines (no band, A/C lines, sessions, gap box; title "XAUUSD M1 · BUY · time").
  The separate M5 BOS/CHoCH pictures: SWITCHED OFF (user 14 Dec "turn it off"; `M5_EVENT_PICS = False`).
  **Only gold + Dow Jones** (user 14 Dec): Bitcoin weekend off (`WEEKEND_BTC = False`), /sessions removed from the
  command list (session lines are not drawn any more). **Deployed 14 Dec.**
  **⚙️ Per-chat settings (14 Dec, user: "settings with defaults each user can change and test: pair, signal hours in
  Tehran per pair (e.g. gold 15:30–17:30, Dow 18:00–19:00), statement at 1:1 / 1:2 / any decimal like 1:1.47; caption
  only GOLD SELL/BUY + Tehran time, no SL/TP; TP touched picture at the chosen RR"):** `Telegram.prefs`
  (`prefs.json`, lost on redeploy) = {syms, hours {sym: ['15:30-17:30', …]}, rr}; default `DEFAULT_PREFS` = gold + Dow,
  no hours (= every session except Off), RR 1. Button **⚙️ Settings** / `/settings` (inline: Gold ✅/❌, Dow ✅/❌, RR
  1/1.5/2/3, Reset; `/settings reset`), `/hours gold 15:30-17:30 [more]` / `/hours gold all`, `/rr 1.47`. Explicit hours
  OVERRIDE the Off-session filter (the watch no longer drops Off; `Telegram.wants(chat, sym, t, session)` decides).
  Signals: one watch per (sym, htf, ltf) for chats that chose the sym; at the entry `ev["to"]` = {chat: rr} of the chats
  that want it; picture per RR (`bias_alerts.with_rr`); `exits` checks every RR in `g["rrs"]` separately → "TP touched
  1:rr" picture to the chats with that RR. Caption `GOLD SELL` / `(HH:MM Tehran)` (`NAMES`: GOLD, DOW JONES); TP caption
  `GOLD SELL ✅ TP touched 1:1.47` / time; picture title starts "RR 1:x ·" / "TP touched 1:x ·". 📊 Statement uses the
  chat's RR (or `/statement 1.47`, inline 1:1 / 1.5 / 2 / 3 buttons), only the chat's syms and hours; R = TP × rr − SL.
  Simulated 28 Oct on broker data: chat gold 15:30–17:30 @1.47 → 8 signals, 6 TP pictures.
  **Same day, user: "risk:reward PER PAIR inside the settings, like the hours; then deploy directly":** prefs `rr` =
  {sym: number} (old single number still read; missing = 1), `Telegram.rr_of(chat, sym)`. ⚙️ Settings keyboard: Gold
  ✅/❌ · Dow ✅/❌ / 🕒 Gold hours · 🕒 Dow hours / 🎯 Gold risk:reward · 🎯 Dow risk:reward / Reset. The 🕒 / 🎯 buttons
  ask the user to TYPE the value (`Telegram.awaiting`, `take_typed`; Persian digits and "۱٫۴۷" accepted; "all" = every
  session). Commands still work: `/hours gold 15:30-17:30`, `/rr gold 1.47`, `/rr 2` (both). Statement uses each pair's
  RR (`/statement 1.47` = both). TP-touched only (no SL picture, as since 12 Dec). **Deployed 14 Dec.**
  **A = the swing BEFORE the lowest low (14 Dec, user: "the last swing high after which the lowest low exists"):** a
  swing high formed after the latest LL is NOT A until a new LL comes (`lastsw` → A when B moves; uptrend mirror).
  **No fake → every gap against the trend (14 Dec, user):** after C, the next structure candle (its M1 closes) decides:
  a 1-min close below A's low (uptrend: above A's high) → fake, back to the trend; no fake → bias = against the trend
  (BUY in a downtrend) until BOS (close beyond B) / BOS against / CHoCH; during those 5 min → WAIT. The old WAIT swing
  bias (higher low → BUY / lower high → SELL) removed; a counter swing still freezes level C. Both DEPLOYED 14 Dec. 28 Oct sim: 79 signals (43 sell / 36 buy), was 77.
  **No fake = the trend FLIPS (14 Dec later, user: "in this move you must wait every moment for its return too, the swing
  low"):** after the no-fake candle the side flips at once: new trend start = the old extreme (B), B = extreme since,
  A = last swing (new coords) before that extreme, and the SAME rule runs mirrored (close beyond the new A → 5-min fake
  check → flip back). The level-C / frozen / BOS-in-WAIT code removed (WAIT lasts only the 5 min after C). Broker
  20–28 Oct: bias changes ~11 a day; 28 Oct sim 80 signals. DEPLOYED 14 Dec.
  **Fake breakout on M1 (14 Dec, user: "within the next 5 minutes, if a 1-min candle CLOSES below the low (lower
  wick) of A → think sell"; deployed):** `engine_state(h, l, c, cmax, cmin, partial)`: the fake check for the structure
  candle right after C uses the highest / lowest M1 CLOSE inside that candle (not only its own close); `partial` = M1
  closes of the still-forming structure candle → the fake shows at once ("fake breakout (M1)"). `BiasGapWatch.m1` = closed
  M1 history (`Telegram.m1_history`: 5000 fetched once per symbol, then merged with each 15 s fetch, max 6000); the
  statement replay uses the trigger M1 candles. Without M1 data → old M5-close rule. Broker 20–28 Oct: fake states 22 → 25.
  **Chained gaps are signals too on 🧭 (15 Dec, user: "give me everything on the way"):** `bias_alerts.SKIP_CHAINS =
  False` → a same-direction gap right behind the previous one (e.g. 3-4-5 after 1-2-3) is a new gap (replaces the
  waiting one); True = old rule. 28 Oct sim 81 signals (was 80). Deployed 15 Dec.
  **US30 (Dow Jones)** always in `bias_ticks` (sessions like gold, no Off). **📊 Statement** button + `/statement`
  (`/today` too): `bias_alerts.replay_trades` replays the same rules (`BiasGapWatch.step(..., live=False)`) over closed
  candles (trigger TF up to 10,000, structure up to 5,000 bars, chat's /tf), outcome = first touch after the entry
  candle (both = SL); `statement_text` → per symbol "Today (since 00:00 Tehran)" and "This week (since Monday 00:00
  Tehran)": signals, TP, SL, open, ±R, and "data only from …" if TradingView gave less history. BTC added on weekends.
  Replay on broker data (week to 29 Oct 15:00 UTC): 301 signals, 147 TP / 154 SL, 2.2 s.
- **16 Dec (user): 💻 NASDAQ added + ⚠️ structure-change pictures. Deployed 16 Dec.** NAS100 (TradingView
  OANDA:NAS100USD → FOREXCOM:NSXUSD → CAPITALCOM:US100 → NASDAQ:NDX, pipette 0.1, caption name NASDAQ, aliases
  nasdaq/nas100/us100/نزدک) is in `BIAS_SYMS` (gold, Dow, Nasdaq) everywhere: signals, ⚙️ (one row per symbol:
  on/off · 🕒 hours · 🎯 risk:reward), statement, default prefs (all three on). ⚠️ **Structure change**
  (`STRUCT_CHANGE_PICS`, `BiasGapWatch.change_of / change_picture / change_caption`, checked once per new structure
  candle in `bias_tick`): when the LAST closed structure candle is C (close beyond A = "may turn") or a CHoCH (close
  beyond the trend start = "trend turned") → picture on a cream/lemon background #FFF8DC: last 120 structure candles,
  dashed line from that swing (dot) to the candle, price, one explanation line top-left, the symbol name
  BIG in red top-right (user 16 Dec: "so they do not get mixed up"); caption only
  "⚠️ GOLD" (symbol name). To 🧭 subscribers who chose the symbol, ONLY inside that chat's hours for the symbol (same `wants` as the signals; no hours set = every session except Off). User 16 Dec (later): no frame around
  the break candle; ALSO a picture for the confirm candle ("change confirmed", engine BOS = no fake) and for a FAKE
  breakout ("still SELL/BUY", line at A's other side; engine now adds ("FAKE", i, level, side) events, filtered out of
  m5_events / m5_picture). 28 Oct gold: 17 pictures (7 C, 5 confirm, 1 fake, 4 CHoCH).
- **SL-hit pictures (17 Dec, user: "send the stop-losses as pictures too, with a SMALL 5-min structure of the last
  10–15 candles in the same picture"; **Deployed 17 Dec**):** `bias_alerts.SL_PICS = True` →
  `exits` also returns SL hits (`kind="sl"`, `full` = M1 up to the hit); `picture()` draws a red dot "SL hit ✗", title
  "SL hit 1:x · …" and `_m5_inset` (top-left: last 15 structure-TF candles resampled from M1 up to the hit, entry / SL
  lines, yellow band = trade period); caption `GOLD BUY ❌ SL hit 1:1` / time. Sent to the chats with that RR.
- **SL review phase (17 Dec, user: "I only want to send you stop-losses for a while and we review them"):** no code,
  no tests; explain each SL picture the user sends and log it in `research/SL_REVIEW.md`. First finding (17 Dec
  16:42–17:04, 4 gold buys): M5 structure LATE — the real top came 40 min before the M5 close below A ($17 away).
  Discussed: an earlier WAIT, M5 + M1 structure agreement (M1 engine read from the picture: 2 of 4 buys removed).
  Known cosmetic bug: the SL picture's M5 inset covers the main y-axis labels (not fixed yet).
- **💰 $1000 this week (19 Dec, user: "a button: if I had put $1000 at the start of the week, how much now — gold
  alone, Dow alone, and both together, with my hours and risk:reward from the settings"; NOT deployed yet):** bottom
  button **💰 $1000 this week** / `/account [risk%]` (inline risk 0.5 / 1 / 2 / 3%, default 1%). `Telegram.week_trades`
  (shared with 📊 statement) replays since Monday 00:00 Tehran per chosen symbol, chat's hours + per-symbol RR;
  `bias_alerts.account_curve / account_text`: compounding, risk = % of the balance AT THE ENTRY, balance changes at
  each TP (+rr × risk) / SL (−risk) in time order (overlapping trades allowed), max drawdown; one line per symbol +
  "All together in one account"; open trades not counted; no spread. Broker sim week to 29 Oct gold 1:1 1%: 341
  trades → $741 (−26%).
  **Any amount (19 Dec, user: "I want other numbers too if I say"):** button renamed **💰 My account this week**;
  after the answer the chat can just TYPE another amount ("5000", or amount + risk % "5000 2", Persian digits ok;
  `awaiting = ("acct", None)`, `_acct_args`), also `/account 5000 2`; amount and risk % remembered per chat in memory
  (`Telegram.acct`, default $1000 / 1%, lost on restart). **Deployed 19 Dec.**
- **User's ICT_Model_EA.mq5 (sent 18 Dec, ICT 2022 / Silver Bullet on M5; NOT in the repo, copying it was blocked):**
  logic ported to `research/ict_ea.py`, tested on gold 19 Dec: default 5 trades in 10.5 months (−3.5R); all
  filters off 28 trades ≈ +2R → too rare to judge (GOLD_FINDINGS).
- **💱 EURUSD, GBPUSD, USDJPY on 🧭 (20 Dec, user: "put them on the bot, deploy now, remove them whenever I say"; Deployed 20 Dec):**
  added to `BIAS_SYMS` (ON by default like Nasdaq; ⚙️ rows, statement, 💰), aliases eur/یورو, gbp/پوند, jpy/ین,
  `_fmt` 5 decimals (EUR/GBP) / 3 (JPY). TradingView replay 17–18 Dec: ~100 signals a day per pair, stops ~1.2–1.6
  pips (spread will matter a lot). Not backtested; old broker test of the M1 gap on EURUSD = no edge. **REMOVED the same
  day (user: "ok, I understood, now remove them"; revert of 538ff5f, deployed 20 Dec) → bot = gold, Dow, Nasdaq again.**
- **📄 Trades PDF (20 Dec, user: "a PDF of all trades, wins and losses, for whichever one I want"; answers: THIS WEEK
  only, table + one picture per trade; Deployed 20 Dec):** bottom button **📄 Trades PDF** (next to 💰) / `/pdf [gold|dow|nasdaq]`
  → inline symbol buttons (chat's symbols, `pdf:<sym>`) → `Telegram.trades_pdf` (thread) → `week_trades(syms=[sym],
  frames={})` (replay with `keep=True` = full signal + entry / exit candle index) → `bias_alerts.trades_pdf`: A4 page 1 =
  summary (trades, TP, SL, open, ±R, RR, hours, TFs) + table (# · entry Tehran · side · entry · SL · TP · result · exit ·
  R, 34 rows a page), then one page per trade = the same `picture()` (title "#n · TP touched / SL hit …", SL pages with
  the small structure chart; open trades = entry picture), drawn straight into `PdfPages` (`picture(..., pdf=)`).
  Chat's hours + per-symbol RR, since Monday 00:00 Tehran. TradingView week 14–20 Dec gold, no hours: 489 trades,
  4 MB, ~130 s here; with 16:00–18:00 hours 40 trades, 0.4 MB.
- **Outside reports "best hours 18–20 Tehran" (20 Dec, user sent 2 PDFs, no text):** numbers reproduced exactly on
  TradingView (150 / 55% / +99R, RR 2, 14–18 Dec), but gold 11 months broker data at 18–20 = −92R (4/11 months +) →
  one-week luck on gold; Dow/Nasdaq not checkable (GOLD_FINDINGS, `research/hours_oos.py`).
- **NN research plan + range-breakout ML test (20 Dec, `research/breakout_nn.py`):** no edge (AUC ≈ 0.5; GOLD_FINDINGS).
  torch not installable here (download.pytorch.org not allowed); sklearn MLP used as the neural net.
- Old notes — differences to the bot's `bias_state` (before coding): the bot goes WAIT when the inducement is taken by
  a WICK (user's engine: C must CLOSE above A); the bot flips to BUY on a confirmed higher low alone (user: BUY only
  after the higher low AND a close above C's high); BOS-up level = C's high, not the old valid level; fake-breakout rule
  is new.

## 🎯 OTE back on the bot next to 🧭 (25 Dec, user: "put the profitable OTE on the bot, I want to backtest this week; deploy")
Bottom bar (ONLY_BIAS) gets a 4th row: **🎯 OTE signals** (`toggle_ote`, gold M15 live text signals as before, `ote_tick`
now also runs in the ONLY_BIAS loop when `ote_chats` is not empty; Bitcoin OTE not run) and **📊 OTE statement**
(`/otestat`, `Telegram.ote_week` → `ote_alerts.week_text`: today + since Monday 00:00 Tehran, setups / entries / TP / SL /
±R at 1:1 + one line per trade; M15 800 + M1 8000 bars from TradingView; `today_trades(..., start=)`). /ote works again.
TradingView week to Thu 24 Dec: 37 setups, 17 entries, 10 TP / 7 SL, +3R (no spread). **Deployed 25 Dec.**
**Same day (user: "Dow Jones and Nasdaq too, and I want 1:2"):** `OTE_SYMS` = gold, US30, NAS100 (one `OteWatch` each,
pipette per symbol via `gap.pip`, `scan(..., pip=)`); every signal shows TP 1:1 AND TP 1:2 (`tp2`); the statement
shows today / week at 1:1 and 1:2 per symbol and each trade "✅ / ❌" for both. Week to Thu 24 Dec (TradingView, no
spread): gold 17 entries 1:1 +3R / 1:2 −2R; Dow 15, +9R / +15R; Nasdaq 14, 0R / −5R. OTE was only ever backtested on
gold (11 months); Dow / Nasdaq not tested. **Deployed 25 Dec.**
**📄 OTE PDF (25 Dec, user: "a PDF of the OTE trades since the start of the week, any pair, wins and losses"):** 3rd
button on the OTE row / `/otepdf` → inline Gold / Dow / Nasdaq (`otepdf:<sym>`) → `Telegram.ote_pdf` →
`ote_alerts.week_pdf`: page 1 summary (setups, entries, TP/SL/open and ±R at 1:1 AND 1:2) + table (entry time,
side, entry, SL, TP 1:1, TP 1:2, result 1:1, result 1:2; green/red cells), then one page per trade = `picture()` with
TP at the symbol's default RR (`OTE_RR`: gold 1:1, Dow / Nasdaq 1:2), entry dot and TP/SL-hit dot. Dow week to 24 Dec:
15 trades, 4.5 MB. **Deployed 25 Dec.**
**Any risk:reward for OTE (25 Dec, user: "Dow gave 1:3 too; let me get any RR I want"):** `/oterr 3` (all three) ·
`/oterr dow 3` · `/oterr gold 1.5` · `/oterr reset` (defaults `OTE_RR`: gold 1, Dow / Nasdaq 2), kept in prefs
`ote_rr` (prefs.json, lost on redeploy). 📊 OTE statement shows 1:1, 1:2 and the chat's RR (👉), each trade ✅/❌ at
all three; 📄 OTE PDF table = TP at the chat's RR + results 1:1 / 1:2 / chosen, pictures at the chosen RR; live 🎯
captions add "🎯 YOUR TP 1:x" when x ≠ 1/2 (`today_trades(rrs=)`, keys `result_<rr>` via `ote_alerts.rkey`).
Dow week to 24 Dec at 1:3: 15 entries, TP 6 / SL 9, +9R (1:2 was +15R). NOT deployed yet.
Also 23–25 Dec (research only, NOT in the bot): `research/engine3.py` = engine2 + correction/range WAIT + guard + sweep;
11-month test in GOLD_FINDINGS (all negative; the M1 gap trigger is the problem).

## FLAG (22 Dec, being designed with the user — DISCUSSION ONLY, no code yet)
User wants a flag structure on the bot (channel AND triangle flags). User's sketch (both bearish): (1) strong down
pole → flag = a RISING parallel channel (lower line starts AT the pole's low, 2–3 swings) → break down through the
lower line; (2) strong down pole → TRIANGLE: upper line ~flat from the first bounce high, lower line rising from the
pole's low, converging → break down. Breakout = in the pole's direction. My proposed design (answer pending): pole =
fast move ≥ 3 ATR in ≤ ~12 M5 candles; flag = candles after the pole extreme, lines from the last 2 swing highs / 2
swing lows (3-candle fractals), retrace ≤ 50% of the pole, 4–30 candles; type from the slopes/width (parallel against
the pole = channel, ~flat both = rectangle, converging = triangle, widening = not a flag); break / fail only by a
candle CLOSE. User 22 Dec: NO retracement-% limit ("the percent does not matter, the flag matters"); lines anchored at the pole extreme (sketch). User: M5, sample pictures first. `research/flag.py` (detector, past-only;
pole = highest high of the last 12 M5 bars → lowest low, ≥ 3 ATR, ≥ 50% bearish candles; flag needs ≥ 2 swing highs +
≥ 1 swing low after the pole extreme, ≥ 4 bars, no close outside the lines; upper line = widest-span line over the
swing highs with none above it; lower line = from the pole low through the swing low with the smallest slope; type by
width ratio < 0.6 triangle, both slopes ≤ 0.05 ATR/bar rectangle, else channel; widening > 1.5 or both lines with the
pole = not a flag), `flag_run.py` + `flag_pics.py <seed>` (8 pictures: pole purple, upper red, lower green, blue dotted
"flag seen", end dot). Gold 11 months: ~8.5 flags/day (triangle 1216, channel 482, rectangle 138); 1044 break with the
pole, 677 fail on the other line, 114 beyond the pole start. Sent 8 pictures (seed 5) 22 Dec.
User's markup (22 Dec, 3 pictures, no text): 7 Jan = a falling PARALLEL channel (upper line from the pole high through
the highs, lower line parallel), the flag went on to ~21:50 and broke UP (my version said "failed" at 21:20); 24 Jul
and 14 Jul = the with-pole line from the pole extreme must be STEEPER, through the nearer swing high (mine was flat).
v2 rules (flag.py): with-pole line = from the pole extreme through the STEEPEST swing with no close beyond it (wicks may
poke); other line = hull line over its swings only if it converges AND is flat / opposite (triangle), else a PARALLEL
through its most extreme swing (channel / rectangle); break / fail need a close ≥ 0.25 ATR beyond the line (`BRK`);
lines use bars before the current one. Now 8.1/day (channel 851, triangle 714, rectangle 182). Sent the 3 redone
pictures + 8 new random ones (`flag_pics.py u "<Tehran time>" …` picks the flag nearest a time).

## USER'S NEW CONFIRMATION RULE after the M5 break (22–23 Dec) — IN THE BOT since 23 Dec (`bot/engine2.py`)
User's complaint (22 Dec CHoCH picture): the picture drew the downtrend START (14:45 3595.24) instead of the last swing
high before the lowest low (15:55 3592.01 — the engine HAD it as A; only the picture showed the start), and the engine
thought BUY late (wick took it 17:35, close 17:50, BUY 17:55). User does NOT want A/B/C talk. Rule (sketch 23 Dec, 5min |
1min): M5 downtrend, a candle breaks the last swing high before the lowest low (= C) → go to M1: the HIGH made at C =
horizontal line; price pulls back in a small falling M1 CHANNEL (= a flag) → WAIT; an M1 candle CLOSES above the C
high → BUY; price BREAKS THE CHANNEL DOWN (close below the channel's lower, slanted line — user: "when it breaks the
channel") → SELL (trend continues toward B). Uptrend = mirror. Replaces the fixed 5-min fake check. 22 Dec example:
C high 17:46 3596.18, M1 swing low 17:49 3590.36, first M1 close above 3596.18 at 17:57 → BUY.
User 23 Dec: "at the same time I watch that the M5 structure does not change again — we must keep updating": the M5
engine keeps running every closed M5 candle and has PRIORITY; an M5 change (close below B, a new break, CHoCH) cancels
the running M1 watch and starts again with the new levels.
User 23 Dec (angry): "I don't care about BOS / CHoCH at all, this nonsense keeps going wrong — name it whatever, these
are MY rules" → no extra rule (no "close beyond the trend start"), no letters in what the user sees.
**Coded as research only (`research/engine2.py` `run(m5, m1)`, `engine2_pic.py <from> <to> <out> <prefix> <name>`),
NOT in the bot (v2, 23 Dec, after the user's sketch with the "middle low" D and "channel broken with a close → SELL, at
least never BUY"):** downtrend → watched = last M5 swing high before the lowest low; M5 CLOSE above it → WAIT (think
nothing). top = highest M1 high since the lowest low (fixed if an M1 lower high already came, else it grows until the
first lower high). In WAIT, on every closed M1 candle: close above the top → BUY (trend flips); close below the MIDDLE
LOW (last M5 swing low after the lowest low, above it) → SELL; close below the line through the last two M1 swing lows
after the top, only if the second is LOWER (a falling channel) → SELL; close below the lowest low → SELL. After a SELL
a new WAIT needs an M5 close above max(swing, failed top). Uptrend = mirror (user: same both ways). TradingView 17–23 Dec
gold: 86 changes (43 WAIT; 30 top, 6 middle low, 5 channel, 2 lowest low). 22 Dec gold WAIT 17:55 → BUY 17:58 ✓; Dow
22 Dec WAIT 18:45 → SELL 19:05 channel broken (the bot's 19:36 BUY would not have come) ✓.
**IN THE BOT since 23 Dec (user: "build what I said so far and deploy, I want to backtest"; DEPLOYED 23 Dec):**
`bot/engine2.py` (`run(m5, m1, htf)` → events + first side; `bias_at`), `bias_alerts.ENGINE2 = True`:
`BiasGapWatch.state_at` → `timeline(m5)` (cached per data) → bias +1 / −1 / 0 (WAIT) at time t; old engine kept as
`state_old` (used when no M1 history, e.g. /tf with a trigger TF other than M1; ENGINE2 = False brings it back).
Signals, 📊 statement, 💰, 📄 PDF all use it (replay ≈ 0.3 s instead of 4 s). ⚠️ pictures now come from the engine2
events (`change2_picture`: last 90 M1 candles, cream background, WAIT = dashed last swing + top line, BUY/SELL = the
level and the reason; to the chats that want the symbol at that time; only events ≤ 10 min old; the old C / CHoCH
pictures are off while ENGINE2). TradingView week to 23 Dec: gold 344 signals (old 366), Dow 424 (old 432); Dow 22 Dec
19:17 / 19:36 BUYs gone (SELLs instead), gold 22 Dec BUY 17:59 added.
NOT done (user chose it earlier, then the new rules covered the Dow case): the "M1 structure against → no signal" filter.
Open (user 23 Dec, "later"): where the stop goes after a WAIT (the M1 swing before it?).

## ATR-box range detector (research, 30 Nov) — the user LIKED it ("this structure is excellent")
Not in the bot yet (details + numbers in HYPOTHESES.md, script scratchpad `range_m1_nice.py`). From each candle walk
back while highest high − lowest low ≤ 3 × ATR14; ≥ 15 candles; height ≥ 1 ATR; price visited the top 20% and the
bottom 20% of the box at least twice each; ER of the closes inside ≤ 0.30; neighbouring overlapping boxes merged.
Picture the user praised (16 Jun 09:08–09:27 M1): blue box + "N min · $h · low–high", red/green dots on the top/bottom
visits, 50% line, arrow on the breakout candle (held / failed → back inside), M5 range as a faint grey box.
Gold: M1 ranges median 19 min / $5.8, M5 ranges median 80 min / $12.5; ~70% of breakouts come back inside.

## Structure rules (v3, `bot/structure3.py`, from the user's own drawn charts)
- Closes only (line chart); a swing = a pullback ≥ 10% of the chart height.
- Every bar is a spike (fast straight leg), a channel (HH+HL or LH+LL) or a trading range (everything else; may be a
  triangle). A range lasts until a breakout that does not come back; a channel fully taken back by the next range was
  a range leg. If the last close breaks the last swing against a channel, the final leg gets its own provisional label.
- Chart start (17 Nov fix, GBPUSD M1 was one expanding range): if the first real leg (ignoring a tiny first wiggle)
  is ≥ 30% of the chart height, it is a channel/spike, not a range. A pullback taking back ≥ 60% of the channel
  move ends it. A leg that STARTS with a sharp spike and then ranges is split: SPIKE then RANGE (`_spike_head`).
- Price axis on every picture shows full prices (matplotlib offset off in `bot/__init__.py`).
- `bot/structure.py` = v1 fine detection (swings on highs/lows, 1.5 avg-bar reversal), only for the hidden M1 layer.

## Files
- `bot/telegram_bot.py` — buttons, commands, backtest flows, all-pairs scan; polling loop survives Telegram 409.
- `bot/phases.py` (spike/channel/range/micro-channel classifier), `bot/edge_alerts.py` (M5 range edge alerts +
  StructWatch structure-change alerts), `bot/struct_picture.py` (M5 grey + M1 colour picture),
  `bot/gap.py` (setup), `bot/gap_backtest.py` (backtest, reports, all-pairs table), `bot/gap_pictures.py` (loser
  pictures), `bot/mtf.py` (M1 + M5 picture), `bot/structure3.py`, `bot/structure.py`, `bot/data.py` (TradingView
  candles), `bot/config.py` (symbols, timeframes, sessions), `bot/main.py`.
- `mt5/GoldbotGapEA.mq5` — MT5 Expert Advisor for the user's own Strategy Tester review (18 Nov): the M1 gap setup
  exactly as the bot (same find_gap, chains, entry 1 pipette beyond the previous candle, SL beyond candle 1, one
  trade at a time); entry fires when the chart price (Bid) reaches the level — sell at Bid, buy at Ask (user accepts
  the spread); TP = risk × InpRR; lot from InpRiskPct of balance. **v1.20 (22 Nov): MACD/trend filter REMOVED entirely
  (user: "remove MACD from the expert"), gap colours do not matter (same as the bot), hours default = All.**
  Switchable filters: M5 structure (port of structure3.segment + mtf._edges:
  TP inside the M5 box of 500 closed M5 bars), max leg, hours (all / sessions / first 90 min). Broker time zone auto-detected (`DetectServerTime`: server hour
  of each weekly open vs Sunday 17:00 NY, metals 18:00 → server = NY + k, or UTC + g if that fits better; printed in
  the Experts log; `InpServerMinusNY` = 99 auto, else manual). Every colour is an input (gap boxes, entry/SL/TP
  lines, result text, arrows, M5 structure edges per type); the M5 box used by the structure filter is drawn.
  `InpSLMode` (backtest what-if, user 18 Nov: stop elsewhere, risk stays %, lot and 1:RR TP follow the new stop):
  beyond candle 1 (setup) / beyond candle 2 / beyond the gap edge / fraction of the candle-1 stop / fixed price
  distance (`InpSLValue`). `InpSLEdits` = hand-moved stops for single trades in the backtest (user 18 Nov): "2026.01.15 10:32=4012.50; …",
  key = time of gap candle 1 (shown in each trade's result text and order comment); only those trades get the new
  stop, lot re-sized to keep risk %, TP = 1:RR from the new stop; later trades may change because of one-at-a-time.
  **v1.30 (22 Nov) stop rule = last M1 swing, now the DEFAULT `InpSLMode = SL_SWING`** (user): at the entry
  moment go back over closed M1 candles to the NEAREST one whose low is lower than the lows of both neighbours (sell:
  high higher than both highs; highs/lows only, not closes; the right neighbour must be closed, so bar 2 is the newest
  possible); a swing not beyond the entry is skipped and the search goes further back; SL = 1 pipette beyond it; TP =
  1:RR from that stop; no swing in 1000 bars → gap skipped (`SwingSL`). The other SL modes still exist.
  **v1.40 (22 Nov): every trade or one at a time** (user): input `InpEveryTrade` (default true) + chart button
  "Trades: EVERY trade / ONE at a time" (live chart only). Every-trade mode: gaps and triggers are taken while other
  positions are open, each trade only ends at its own SL or TP (needs a HEDGING account; warning in the log
  otherwise); open trades tracked in `open_[]` so each result is drawn. `InpRiskPct` default now 1% (user: "we go on
  1% risk, I can change it by hand").
  **v1.50 (22 Nov): candle-3 colour switch** (user): input `InpC3LikeC2` (default false = colour does not matter) +
  chart button "Candle 3: SAME colour as 2 / any colour" → when on, a gap counts only if candle 3 has the same colour
  as candle 2 (both bullish or both bearish); candle 1 never matters. Applies to the gaps used for legs too.
  **v1.70 (30 Nov, user, for live demo trading this week):** (1) `InpHours = HOURS_CUSTOM` + `InpCustomHours`
  "10:30-12:30; 16:30-19:00" in TEHRAN time (UTC+3:30; windows may cross midnight; `CustomHoursOk`). (2) CONFIRM
  mode (`InpConfirm` + chart button "Entry: AUTO / CONFIRM each gap"; never in the tester): AS SOON AS a gap is seen
  (candle 3 closed, user: "must be confirmed the moment the gap is seen") the chart shows "BUY/SELL gap hh:mm · gap
  lo-hi · SL now … · take it?" with TAKE / SKIP buttons + Alert + push notification (`InpPush`, needs the MetaQuotes ID
  in MT5 options); nothing trades until TAKE (`pApproved`), then the normal trigger/entry; SKIP drops the gap; a new gap
  replaces the question; `InpConfirmSecs` > 0 = auto-skip after that many seconds (0 = wait); gaps outside the trading
  hours are not asked. AUTO = as before.
  **v1.80 (2 Dec, user):** `InpSLAddSpread` (default true): TP stays exactly as the setup (entry ± RR × the original
  stop distance), but the stop is moved further away by the current spread (Ask − Bid at entry) → in practice ≈ 1:0.9;
  the lot is sized on the wider stop so the money risk stays `InpRiskPct`.
  **v1.90 (3 Dec, user):** (1) the account's trade history (old deals as arrows/dotted lines) is no longer shown on
  the chart: `InpShowHistory` (default false) sets `CHART_SHOW_TRADE_HISTORY`, the old chart setting is restored when the
  EA is removed. (2) Side choice: `InpSide` (buy and sell / only BUY / only SELL) + chart button "Gaps: BUY and SELL /
  only BUY / only SELL" (cycles); gaps of the other side are ignored completely (not asked, not traded, do not replace a
  waiting gap); switching drops a waiting gap of the other side. The CONFIRM question now has 4 buttons: TAKE / SKIP /
  "Only BUY gaps" / "Only SELL gaps" (the last two set the side from now on and take this gap if it is on that side;
  confirm mode keeps asking for that side). Not compiled here.
  **v1.91 (7 Dec, user's photo: buttons overlapped the chart title and each other, text overflowing):** all buttons
  in ONE column on the left (Filters, Trades, Candle 3, Entry, Gaps) from y 40 below the chart title, font 9, sizes
  scaled by the screen DPI (`gUiScale` = TERMINAL_SCREEN_DPI / 96, `UiButton`, `Px`); the confirm question text and
  its 4 buttons (TAKE / SKIP / Only BUY / Only SELL) under that column. v1.90 compiled fine on the user's MT5.
  **v1.92 (7 Dec, user: "it showed the gap but did not enter"):** more Experts-log lines: "gap seen … (leg) · gap
  lo-hi · entry when Bid goes 1 pipette ABOVE/BELOW the previous candle" (or "waiting for my TAKE"), Algo Trading OFF
  warning, "replaced by a new gap (not triggered)", "price is beyond the stop, waiting", lot-calc failure, "ENTRY …",
  "order FAILED …". No trading-logic change.
  **v1.93 (7 Dec, user's photo with "#1 −1.05R LOSS … #4" texts: "I don't want my history on the chart"):** input
  `InpKeepClosed` (default false): when a trade closes its arrow is erased and no SL/TP/entry lines or result text are
  drawn (result only in the Experts log "trade #n closed ±R"); only the newest gap box stays; old GBT*/GBG2* objects
  are erased on start. true = old behaviour. Open trades keep MT5's own SL/TP lines.
  **v1.94 (7 Dec, user: "it must mark every gap it sees, whether I take it or not"):** `MarkGap` draws a box for EVERY
  M1 gap (other side, outside hours, during an open trade, unconfirmed — all), chained gaps = one box; on start the gaps
  of the last 1440 M1 bars are drawn (`MarkPastGaps`); gap boxes are no longer erased (only closed-trade drawings are).
  **v2.00 (9 Dec, user: "give me the EA anyway" after the no-edge test; "the 4 buttons on the screen do not apply, I
  have to change Properties"; "call the structure BOS CHoCH, I choose its timeframe in the settings"):** (1) BOS CHoCH
  direction filter (`InpBosChoch` default true, `InpBosChochTF` M15, `InpBosChochBars` 1500; `UpdateBias` = port of
  `research/bias_gap.py` on closed candles of that TF, once per new candle): SELL / WAIT / BUY; gaps of the other side
  and all gaps while WAIT are ignored, a waiting gap is dropped when the direction changes, re-checked at the entry;
  "Filters: ALL OFF" also turns it off. Button row 6 "BOS CHoCH M15: SELL/BUY/WAIT/OFF" (click = on/off); the confirm
  question moved one row down. Log line "BOS CHoCH M15: BUY (higher low at …)". (2) Buttons: a click is handled once
  from the event OR from the pressed state polled every tick + 1 s timer (`PollButtons`, `HandleClick`); button states
  saved per chart in terminal global variables `GBG_<chartid>_*` (survive TF change / reload; a Properties change
  resets them to the inputs). Not compiled here. Persian PDF guide not updated.
  **v2.01 (9 Dec, user picked from a numbered list):** removed from Properties, now fixed constants (`const`) at their
  old defaults: SL value 0.5, hand-moved stops (none), show account history (off), keep closed drawings (off), all
  filters off (off; the chart button stays), M5 structure filter (off), max leg (all), confirm seconds (0), push (on),
  M5 structure colours + draw M5 box. Left in Properties: risk %, every trade, RR, SL + spread, SL mode, candle-3
  colour, side, hours + custom hours, confirm, BOS CHoCH (on / TF / bars), server time, pipette, draw, leg lookback,
  magic, slippage, 9 colours.
  **v2.10 (9 Dec, user: "structure TF and trigger TF each chosen separately, e.g. structure H1 + trigger M5"):** input
  `InpTriggerTF` (group "Timeframes", default M1; `TrigTF()`): gaps are found, entered (prev-candle level) and the swing
  stop searched on that TF (all former PERIOD_M1 uses except `DetectServerTime`); structure TF = `InpBosChochTF`.
  Button text "BOS CHoCH H1 > gaps M5: BUY"; log prints both TFs and warns if the structure TF is not higher.
  Only the M1 trigger was ever backtested (bias_gap.py). Persian Telegram description written for the user's friend.
  **All filters off switch** (v1.10, user 22 Nov): input `InpNoFilters` (works in the Strategy Tester) and an on-chart
  button "Filters: ON / ALL OFF" (live chart only — buttons do not work in the tester) → trend, M5 structure, max leg
  and hours all off, every trigger taken (`UseStructure()/MaxLeg()/Hours()` wrap the inputs).
  Draws gap boxes, entry arrows, SL/TP/entry lines and "#n ±xR WIN/LOSS" on the chart. Never compiled here (no MT5
  in the cloud) — fix compile errors from the user's MetaEditor messages.
- `mt5/CompassGapEA.mq5` ("Compass Gap", renamed from GoldbotStructureEA 16 Dec; v1.10: SL + spread ON by default, user; any chart, each chart its own RR / hours inputs; v1.20 (user: "a clean chart, nothing left, only open and close"): no trade history on the chart (restored on removal), no arrows / Comment by default (`InpDraw` false), EMPTY order comment so the broker sees nothing about the strategy); v1.30 (user: "like the bot, several windows and RR per symbol in the settings"): inputs `InpSymHours` ("GOLD=11:00-12:30,16:30-18:30; DOW=18:00-23:59; EURUSD=all", Tehran) and `InpSymRR` ("GOLD=1; DOW=2"), empty by default (so the user's own hours are not inside the file if sold); keys GOLD/XAU and DOW/US30/DJ/WS30 match broker names, others match the symbol prefix; a per-symbol entry overrides InpRR / InpHours (own hours override the Off filter like the bot); "-23:59" = to midnight; v1.40 (user: "SKIP / TAKE, and when I press it I don't want to go into the settings again"): one small button "Confirm: ON/OFF" top-left (`CBTN`); ON → every gap in the structure's direction (inside the hours) shows "SYMBOL BUY gap hh:mm · take it?" + TAKE / SKIP buttons + Alert + push (`InpPush`), nothing trades until TAKE, the question disappears after the answer / when the gap ends / is replaced; button state kept per chart in terminal global variables `CGA_<chartid>_confirm` (only a CHANGED `InpConfirm` input overrides it); never in the tester; v1.41 (user: "on other screen settings the buttons must not climb up into the top or overlap"): Confirm / TAKE / SKIP / question in the BOTTOM-LEFT corner (CORNER_LEFT_LOWER), rows stacked upward, sizes × screen DPI, button widths measured from their text (TextGetSize); v1.50 (user's "fractal", 16 Dec: "for now only for the M5 fake"): input `InpFakeM1` (default true): when the structure state comes from a FAKE BREAKOUT (gWhy "fake breakout…"), a gap is taken only if the SAME engine run on the last 1000 closed trigger candles (1 min; fake check = the candle's own close) gives the same side (`TrigBias`, `FakeBlock`; checked at candle 3 and again at the entry; log says "M5 fake breakout, M1 structure still BUY"); other states unchanged; NOT backtested; never in the tester; v1.60 (22 Dec, user: "don't put SL/TP on the order, close the trade when price gets there; the broker must not know"): `InpHiddenSLTP` (default true) = orders WITHOUT SL/TP, levels kept in terminal global variables `CGH_<ticket>_sl/_tp` (survive a restart, removed when the position is gone), `CheckHidden` every tick + 1 s timer closes at market (buy at Bid ≤ SL / ≥ TP, sell at Ask), retries on failure; `InpSafetyStop` N × stop distance = optional real broker stop (0 = none); dotted SL/TP lines only with `InpDraw`; MT5 must stay on; v1.61 WS30 = Dow pipette; v2.00 (22 Dec, user: "choose the symbols in the expert itself, RR and hours like the bot, it takes them itself"): input `InpSymbols` (default "XAUUSD, US30", exact broker names, comma; empty / none found = the chart's symbol) → ONE chart trades all of them: per-symbol state arrays (`sSym`, `sPP`, `sLastBar`, `sPend` …, `Load(k)` / `Save()`), every `_Symbol` in data/trade code → `gSym`, `Run()` from OnTick AND a 1 s timer (also in the tester) loops the symbols, per-symbol RR / hours from `InpSymRR` / `InpSymHours` (keys GOLD / DOW …), pipette auto per symbol (one `InpPipette` > 0 = for all, warned), TAKE/SKIP question belongs to one symbol (`gAskK`, a newer one replaces it), hidden SL/TP for every position with the magic, log lines start with the symbol, Comment one line per symbol; every signal still taken at once (hedging) by default (16 Dec, user: "the strategy that is in the bot now, exactly, as an expert"): v1.00 =
  the 🧭 bot: `Engine()` = line-by-line port of `bot/engine.py` (checked: a literal Python copy of the MQL logic gives
  0/400 mismatches vs `engine_state` on Oct M5 windows, `research/ea_engine_portchk.py`), `BiasAt(t)` = `state_at`
  (last 1000 closed structure candles + 1-min closes inside each from 6000 M1 bars + the forming candle's 1-min closes).
  Every gap on the trigger TF (chains count, colours do not) whose side = the direction at candle-3 close → entry when
  Bid goes 1 pipette beyond the previous candle within 30 candles (market order, buy at Ask); direction re-checked at
  the entry; SL = bot `_swing` (strict neighbours, no equal-lows grouping); TP = level E ± RR × (E − SL). Inputs: risk %,
  RR, every signal (default, hedging) / one at a time, SL + spread (default OFF = bot levels), side, hours (every session
  except Off = default / all / my Tehran windows), structure TF (M5), trigger TF (M1), server time auto, pipette auto
  (gold 0.01, Dow 0.1), magic 20261216. Chart Comment shows the structure direction and the waiting gap; Experts log
  says why each gap was ignored / skipped. Not compiled here.
- `mt5/GoldbotOTE_EA.mq5` (4 Dec, user: "make an OTE 15-min 1:1 EA that does everything itself"): v1.00, fully
  automatic, the rules of `research/ote2.py`: signal TF input (M15), 3-candle fractal swing high, MSS = close above it,
  leg low = lowest low from the swing high to the break, leg high = running high, BUY LIMIT at 70.5% (`InpOTE`) moved
  after every closed M15 candle when the leg high grows; cancelled when a closed candle goes below the leg low or after
  48 candles (`InpMaxBars`); SL = leg low − 1 pipette, TP = `InpRR` (1:1); sells mirror; one waiting order per side;
  market entry if price is already past the level; lot from `InpRiskPct`. Hours: `HOURS_SESSIONS` default (no Off, as in
  the backtest) / all / custom Tehran; outside the hours the order is removed and put back later. `InpSide` + buttons
  "OTE: ON/OFF" and "Side"; `InpOneAtATime`; trade history hidden (`InpShowHistory`); draws the OTE level (dashed),
  entry arrows and WIN/LOSS text. On start it deletes its old pending orders and rebuilds the state from 600 closed
  candles. Difference to the backtest: a candle that touches the level AND breaks the leg low fills live (backtest
  skipped it). Not compiled here.
  **v1.10 (6 Dec):** `InpMaxBars` default 48 → 10 (ML / walk-forward study `research/ote_ml*.py`, `ote_wait.py`: OTE
  orders filled within 10 M15 candles of the MSS win 63% vs 59%, M15 one at a time +135R / DD 8.4R / 11/11 months vs
  +129R / DD 12.6R; logistic meta-filter similar, trees worse, vol sizing no gain; details in GOLD_FINDINGS).
  Also v1.10: `InpOneAtATime` default true. Persian install / tester guide `mt5/GoldbotOTE_EA-guide-fa.pdf` (6 Dec,
  HTML → Chromium PDF with Vazirmatn; source in the session scratchpad).
- `mt5/GapDetectorIndicator.mq5` ("Gap Detector Indicator", renamed at the user's request) — simple MT5 indicator, any symbol, (18 Nov): draws the gaps of whatever timeframe the chart shows
  (same find_gap rule), closed candles only, redrawn when a candle closes; inputs: how many of the latest gaps to
  show (default 5, 0 = all), bars to scan (3000), bear/bull fill + border colours, fill on/off,
  extend right N candles, show chained gaps, labels, popup alert / push on a new gap.
- `mt5/StructureIndicator.mq5` ("Market Structure", v1.10, 18 Nov — user's spec): ALWAYS the 5-minute structure only
  (bot algorithm; structure core copied from GoldbotGapEA: segment + structure3.lines port), visible on EVERY chart
  timeframe; optional tick "Also draw the 1-minute structure" (off by default) → 1-min structure visible ONLY on the
  M1 chart, inside the 5-min one. No other structure timeframes. Range = two flat/triangle edges, channel = trend +
  parallel, spike/fallback = flat top/bottom of closes; last phase runs to now. Every line (5-min and 1-min) is a normal
  MT5 trend line the user can move, recolour or delete; edited → tooltip "edited…" + terminal global variable, deleted
  → global variable → never redrawn. Lines stay across timeframe changes (only removing the indicator deletes all).
  Separate colours/width/style for 5-min and 1-min; labels; "Redraw structure" button clears edits.
- `mt5/PullbackStructure.mq5` ("Pullback Structure" v1.00, 7 Dec, user: "an indicator that marks the pullbacks, where
  the inducement is violated, and where the structure low/high is broken by a candle body; and on a 1-min chart let me
  pick 5 / 15 min to see where it happened there"): exact port of the HTF engine in `research/struct_mtf.py` (user's
  rules, no mother bar, past-only): dashed grey = pullback start (main phase), orange dot = inducement (pullback end
  confirmed by a higher low), orange line + "IDM" = last inducement taken by a wick → correction; green dot = trend
  start and valid high/low, dotted green "valid high/low" (moved by wicks); blue "BOS" = close beyond the valid level
  (new main phase from the correction extreme); magenta "CHoCH" = close beyond the trend start (trend flips, from the
  valid extreme; also before any inducement). Input `InpTF` (CURRENT or higher, e.g. M5/M15 on an M1 chart; object
  prefix `PBS_<TF>_` so several copies can sit on one chart), `InpBars` 1500, alerts/push on a new IDM/BOS/CHoCH (not
  for old events), colours, labels. Redrawn when a candle of that TF closes. Inner correction inducements NOT drawn
  (keep simple). Not compiled here.
  **v1.10 (7 Dec, user: "every line / inducement must say it is the 15-min one; I must pick which timeframes I see,
  15 with 1, 15 with 5, 5 with 1; and number the inducements"):** ONE indicator for several TFs: inputs `InpM1 … InpH4`
  (default M1, M5, M15 on) + buttons at the bottom-left (M1 M5 M15 M30 H1 H4, gold = on; only TFs ≥ the chart's; state
  kept per chart in terminal global variables `PBS_<chartid>_<TF>`); every text starts with the TF ("M15 IDM 3 taken",
  "M15 BOS", "M5 valid low", "M15 4"), tooltips on lines/dots; inducements numbered 1, 2, 3 … in each main phase and
  "IDM n taken" says which one; bigger TF = thicker lines and dots (M1 1, M5 2, M15 3, H1/H4 4). Object prefix
  `PBS_<TF>_`. Example picture (Python replica, 28 Oct M1 + M15) in the session scratchpad.
  **v1.20 (8 Dec, user: "no, I want something else: always TWO timeframes chosen in the settings, a BIG one and a
  SMALL one (15 with 1 or 15 with 5); big = all BLACK, small = all ORANGE, every line says its TF"):** replaces the
  v1.10 buttons. Inputs `InpBigTF` (M15) / `InpSmallTF` (M1), `InpShowBig` / `InpShowSmall`, `InpBigColor` black /
  `InpSmallColor` DarkOrange; every object of a layer has that layer's colour, the meaning is in the line style and
  text (dashed = pullback start, dot + "M15 IDM n" = inducement, solid "IDM n taken" / thicker "BOS" / "CHoCH",
  dotted "valid high/low", big dot + "structure low/high" = trend start); big layer thicker (width 2, small 1).
  Prefixes `PBS0_` (big) / `PBS1_` (small); same TF twice → only the big one. No buttons, no global variables.
  **v1.30 (8 Dec, user: "I only want each TF's structure: structure low, BOS, CHoCH; inducements only in orange; an
  ARROW on the candle where it is taken"):** pullback dashed lines OFF by default (`InpPullbacks`), the "IDM taken" line
  and the dotted valid line removed; inducement dots + "IDM n" and the arrow (`Arrow`, OBJ_ARROW_UP under the low in an
  uptrend / DOWN over the high) in `InpIdmColor` (DarkOrange) for both TFs; the valid extreme is now labelled
  "structure high/low" (dot moves with wicks); BOS / CHoCH lines + structure points in the layer colour.
  **v1.31 (8 Dec, user: "no numbers; just write valid high and put a dot"):** inducements = orange dot only, the
  taken candle = orange arrow only (no "IDM n" texts); the valid extreme = dot + "valid high/low".
  **v1.40 (8 Dec, user's photo: M1 layer drawn on an M15 chart = unreadable clutter; user: "M1 structure on the M1
  chart, M15 on the M15 chart; inducements like this (video screenshot); structure low/high as a plain black line"):**
  ONLY the chart's own TF (no big/small inputs). Pullback start = grey dashed line from the previous low to the
  violating candle + ORANGE dot on that candle's high (downtrend: under its low); pullback end = inducement = PINK
  (LightCoral) dot under the lowest low; last inducement taken = orange arrow; structure low (trend start) and valid
  high = plain black solid lines (to the BOS/CHoCH candle, or to now); small "BOS"/"CHoCH" texts (`InpLabels`).
  No TF texts. Prefix `PBS_`; OnInit deletes all old `PBS*` objects. Sample pictures (Python replica `pbs4.py`).
  **v1.41 (8 Dec, user marked the 20:15 orange dot → 21:00 candle: "where the inducement is violated, a dashed line from
  it to the candle that took it, body or even wick"):** `Taken`: every orange dot (level = that candle's high in an
  uptrend / low in a downtrend) and every pink dot (the pullback-end low / high) gets a dashed line in its own colour to
  the FIRST later candle whose wick passes that level; untaken dots get none. Inputs `InpTakenOrange` / `InpTakenPink`.
  **v1.42 (8 Dec, user: "taken is for knowing the CORRECTION, not a new low in a downtrend"):** only the PINK dot
  (inducement) taken against the trend gets the dashed line; orange-taken lines (= continuation) OFF by default
  (`InpTakenOrange=false`). Known gap: during a correction the engine draws NO inner structure (user's "structure
  inside structure" not in the indicator), and after a CHoCH the move is re-scanned as the new trend, so e.g. 28 Oct
  M15 10:00–22:45 shows its dots only after the 22:45 CHoCH, labelled as an uptrend. Proposed to the user: draw the
  correction's own mirror structure; not done yet.
  **v1.43 (8 Dec, user's markup of 28 Oct M15 12:15–13:00: orange dots crossed out, pink 12:30 circled "why? because
  of" the 13:00 candle that took it, "Valid High" written at the 12:15 wick):** orange pullback-start dots OFF
  (`InpStartDots=false`); whenever a pink dot is taken (`Taken` returns the bar) → `ValidMark`: the extreme from that
  pullback's start candle to the taking candle = short thick black line + "Valid High" / "Valid Low". This is drawn
  for every pink take, so it also shows inside the stretches the main engine skips (guard / correction).
  **v1.50 → v1.60 (8 Dec, user's markup 12:15–14:45: "correction start" at the valid high, lows 14:00 / 14:45 crossed
  out, a HIGH ticked; then: "the moment the first inducement is taken we learn the valid high is valid and that we
  entered the correction FROM the valid high, so from there on we look at the HIGHS"):** two parts. `Flow()` = dots:
  pullbacks / pink inducements on one side; when the last one is taken (wick) → pink dashed line to that candle,
  orange arrow, "Valid High" at the highest high since the start, then the SIDE FLIPS with the valid point as the
  new start and dots drawn only from the taking candle on (no hindsight redraw); a close beyond the start before any
  inducement also flips. `Outer()` = only the black structure lines + BOS / CHoCH texts (old engine, start = the
  BOS/CHoCH candle, no guard). Replica `pbs6.py`; on 28 Oct M15: Valid High 12:15, then high-dot 14:30 taken 15:00.
  **v1.70 → v1.71 (8 Dec): correction marks** (`InpCorrection`, `InpCorrColor` blue, `InpTrendColor` green; dotted
  vertical lines + texts). v1.70 used "body beyond the old trend's inducements" → REPLACED after the user's sketch
  (downtrend from the Highest High → first IDM taken → correction → body above the Highest High = "correction became
  bullish trend") and answer on 28 Oct: "A (03:00 high 4070.73); until A is broken by a candle BODY we are in the
  correction". v1.71 rule, drawn by `Outer()` (the black-line engine): "Correction" at the valid point (known when the
  trend's last inducement is taken) → "Correction finished" when a BODY passes the valid level (BOS, trend goes on) or
  "Correction -> Trend" when a BODY passes the trend's start (CHoCH). `Flow()` (dots, Valid High/Low of every leg) is
  back to v1.60 = the legs inside a correction (user's "Main 10:00–11:45 / correction 11:45–15:00" on 28 Oct are
  inner legs). 28 Oct M15: correction from the 10:00 Valid Low until 22:45 (close above 4070.73 → trend). Replica
  `pbs10.py` (scratchpad), picture v171_m15.png.
  **v1.72 (8 Dec, user: "the correction is finished when the previous valid high/low is broken; a SIGN of it can be that
  the correction's first inducement is taken"):** `CorrSign` in `Outer()`: the correction's own mirror pullbacks from
  the valid point (uptrend correction → pullbacks on the HIGHS); the first one taken (wick) at/after the moment the
  correction is known → italic blue "Correction may end" + alert. "Correction finished" stays the body break of the
  valid level. Last ~3 months of gold M15 (replica): corrections with the sign 70 → 47 finished (BOS), 23 became the
  trend (CHoCH); 28 Oct: sign 13:00, then the correction became the trend at 22:45 (sign wrong that day).
  **v1.73 (8 Dec, user after the numbered explanation picture: "no numbers, just tell me the inducement violations,
  that's all"):** input `InpOnlyIdm` (default TRUE): only pink inducement dots + pink dashed line to the candle that
  takes it + orange arrow (+ alert); no grey pullback lines, no Valid marks, no black structure lines / BOS / CHoCH /
  correction marks (`Outer()` skipped). false = the full v1.72 picture. Picture only_idm.png (scratchpad).
  **v1.74 (8 Dec, user: "no, the previous state; I just didn't understand, you wrote too crowded and put numbers"):**
  `InpOnlyIdm` default back to FALSE (full picture). Explain pictures to this user WITHOUT numbered badges, short.
  **v1.75 (8 Dec, user's sketch: downtrend → "Correction" at the low → a pullback low inside the rising correction,
  dotted line to the candle that breaks it, "May End"; user: "the correction is bullish, so we look for the pullback
  points on the LOWS and put them on the chart when we enter the correction"):** `CorrSign` now also DRAWS the
  correction's pullback ends from the valid point on (pink dots, on the lows for a bullish correction / highs for a
  bearish one) and, for the first one taken, the pink dashed line + orange arrow at the "Correction may end" candle
  (same object names as `Flow()` → no duplicates). 22 Oct M15: dot 20:30 low, taken 21:00 → may end; BOS 21:30.
  **v1.76 (8 Dec, user, emphatic — "why don't you understand": THE PHASE RULE):** uptrend MAIN → watch pullbacks on the
  LOWS; the FIRST one violated = phase change → CORRECTION (bearish, from the valid high) → watch pullbacks on the HIGHS;
  the FIRST one violated = phase change → MAIN again (probably) → lows again … (downtrend mirror). Pure alternation at
  every first inducement take. Code: `Flow()` keeps `corr`, toggles it at every take, draws a dotted vertical line at
  the new phase's start point (valid point) with "Correction" (blue) / "Main" (`InpMainColor` dim grey), and scans the
  new phase from that point so its pullback dots show from there (takes before the take candle are ignored). The trend
  direction only changes when the black-line structure flips (`Outer()` fills `gTr[]` per bar at CHoCH / flip) →
  green "Trend changed", phase re-synced (corr = Flow side ≠ trend). A close beyond the phase start before any
  inducement (fl) → side flips, phase from `gTr`. `CorrSign` and the v1.71–v1.75 Outer correction marks ("may end",
  "Correction finished", "Correction -> Trend") REMOVED. 28 Oct M15: down from 03:00, correction 10:00, main 11:45,
  correction 14:00, main 15:15, …, trend changed 22:45. Replica `pbs11.py` (scratchpad).
  User's trading idea (8 Dec, discussion only, not coded / tested): an M15 inducement violated in the main trend →
  correction → think SELL on M1 (uptrend); the correction's first inducement violated → trend likely back → think BUY.
  **9 Dec, user's bias rule for the gap EA (wanted AUTOMATIC, HTF selectable):** downtrend = SELL; first inducement
  (high) taken → WAIT; body below the valid low → SELL again; a confirmed higher low above the valid low → BUY (mirror
  in an uptrend); then take only the M1 gaps of that side. Tested first (`research/bias_gap.py`, M5/M15/H1): WITH bias
  47% / −1,623R ≈ AGAINST ≈ WAIT, 0/11 months → no edge (GOLD_FINDINGS). The user wanted it anyway → GoldbotGapEA v2.00/v2.10.
  Structure TF + trigger TF (`research/bias_gap2.py`): H1 > M5 WITH 69/wk / 50% / −17R (no edge); M15 > M5 −48R;
  H1 > M15 WITH 23/wk / 52% / +44.5R (9/11 months, stop $18, t ≈ 1.4 = noise level).
- `mt5/GoldbotGapEA-guide-fa.pdf` — Persian user guide of the expert (made from HTML with Chromium + Vazirmatn font).
- `HYPOTHESES.md` — parked hypotheses (not rules, not coded).
- `data/` — the user's broker CSVs (gzip; gold M1 Jan 2 → Nov 17 2026 complete, received 21 Nov), list in `data/README.md`. Keep every file the user sends there; do not
  analyse until asked. The repo should be private (user confirmed, 17 Nov).
- Tests: `python -m unittest discover -s tests` (all in `tests/test_structure.py`).
- Old features (alerts, pin-bar/range setups, MACD, range backtest) were removed on purpose; in git history before 678dacb.

## Environment notes
- **TradingView from the cloud (20 Dec):** personal cloud environment **"Goldbot"** (allowed host data.tradingview.com)
  → `bot.data.get_closed_candles` works here. Unauthorized history limit (request_more_data gives nothing more):
  M1 ≈ 1 week (~6,900 bars), M5 ≈ 4 weeks, M15 ≈ 11 weeks, H1 ≈ 1 year. No spread column. The Default environment
  still cannot reach it. Longer M1 tests need the user's broker CSV.
- Repo: bardiachatgpt-sudo/Goldbot. Env on Render: `BOT_TOKEN` (required), optional `STRUCTURE_PAIRS`, `ALERT_CHAT_IDS`.
- **Hosting (28 Nov):** the old Render account had 3 free services (Goldbot + BardiaqTradingbot + BardiaqTradingbot-1)
  sharing the 750 free instance-hours/month → "Free usage limit reached", all suspended on ~27 Nov. The user deleted
  all three and created Goldbot again in a NEW Render account (other Gmail; same GitHub repo, branch `main`, Docker,
  Free instance, env `BOT_TOKEN`). UptimeRobot (free, every 5 min) pings the new onrender.com URL so it never sleeps.
  Keep ONLY ONE free service in that account (one 24/7 service ≈ 720–744 h < 750). The user has no international card
  (paid plans / most other hosts are not possible); a foreign VPS bought in rial is the fallback.
- **Old user list in Postgres (Neon):** the bot before 678dacb (16 Nov) stored every chat that pressed /start in
  Postgres via `DATABASE_URL` (`bot/storage.py`): tables `goldbot_users (chat_id)` and `goldbot_follows (chat_id,
  pair)`. The current bot no longer reads or writes it, so those tables only hold users up to 16 Nov. To count:
  Neon console → SQL Editor → `SELECT count(*) FROM goldbot_users;`. Render/GitHub cannot tell Telegram users.
