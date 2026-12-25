# Gold (XAUUSD): what the data says

These are the gold results in one place. The user said on 4 Dec: "learn manners from the unmannered — mark what you
found for gold somewhere for yourself". **Read this before proposing or testing anything new on gold.**

Common setup for all tests:
- Data: the broker's M1 CSV, 2 Jan → 17 Nov 2026 (`data/`).
- Past-only, both sides.
- Off session excluded unless noted.
- R is after the broker spread unless noted.
- Details and scripts are in CLAUDE.md and `research/`.

## 1. How gold behaves (facts, not setups)
| Fact | Number | Source |
|---|---|---|
| Weekly HIGH day | Fri 26%, Mon 23%, Tue 19%, Wed 17%, Thu 15% | ictbook.py A |
| Weekly LOW day | Fri 30%, Mon 30%, Wed 21%, Thu 11%, Tue 9% | ictbook.py A |
| Hour (NY) of the daily high/low | 17–24: 40% · 00–02: 5% · London 02–05: 6% · 05–07: 2% · 07–10: 12% · 10–12: 15% · 12–17: 21% | ictbook.py A |
| Price comes back into a gap (FVG) | it usually goes THROUGH it; the gap edge is not support | fvg3.py |
| M1 / M5 ranges | M1 median 19 min / $5.8; M5 median 80 min / $12.5; ~70% of breakouts come back inside | range detector |
| M15 pullback end → the last dashed level is reached before the red dot breaks | 80.5% (the dashed level is usually close) | pbdash.py |
| Next day takes the previous day's high | 46% of days; previous day's low 50% | ictbook.py B |

Book claims that are **false on gold**:
- The weekly high/low forms on Tuesday or Wednesday.
- London makes the day's high or low.

## 2. What WORKS (positive, survived checks)
| Setup | Trades | Win | R after spread | Stability | Script |
|---|---|---|---|---|---|
| **OTE (book ch.16)**: M15 MSS (close above the last 3-candle swing high) → limit at 70.5% of the leg (moves with new highs), stop below the leg low, **1R**; exits checked on M1 | 915 (~4/day) | ~59% | **+161R** (avg +0.18, t≈4–5) | 10/11 months; both halves; both sides | ote_m1.py |
| **OTE robustness (ote2.py)**: strict fill (price 10¢ past the level) + one trade at a time, 1R | M5 2,391 / M15 815 / H1 208 | 54% / 59% / 62% | +134R / +127R / +49R (avg +0.06 / +0.16 / +0.23) | 9–10/11 on every TF; every weekday +; nearly every Tehran hour + | ote2.py |
| OTE M15 **half at 1R, rest at BE → 2R** (ote_partial.py), strict fill | 887 (all) / 706 (one at a time) | 59% (41% full loss · 31% half+BE · 28% full win) | +129R / +103R (avg +0.145) | 10/11; max DD 14.8R | vs plain 1R +145R (avg +0.163, DD 12.6R) and plain 2R (DD 27.9R) → ≈ the same as 1R, far smoother than 2R; rest at 3R / leg high ≈ the same |
| OTE on **M1** signals (ote_m1tf.py) | ~250–300/week | 51–53% (1R) | 1R −150…−549R; 2R +641R with touch fill but ≈ 0 with strict fill → NOT usable (stop ~$2, fill-sensitive, spread ≈ 0.05R) | 2–6/11 | ote_m1tf.py |
| OTE + "FVG inside the 62–79% zone" filter | — | — | WORSE than without (M15 1R: with FVG +56R / t 2.7 vs without +105R / t 4.9) → do not add | | ote2.py |
| Same OTE, target 2R / leg high | 914 | 37% / 33% | +113R / +98R | 8–9/11 | ote_m1.py |
| Sweep-reversal M1 (sweep of a SW20 low → MSS over the last LOWER high → FVG retrace), liq target | 326 (~7/week) | 42% | +74R (t≈2.2) | 8/11; **negative on EURUSD/USDJPY** → partly overfit | ict.py 20 lh |
| Same + M15 trend WITH, 1R / mid-gap 2R | 89 / 77 | 64% / 49% | +23R / +35R | 9–10/11; small sample | htf.py |

## 3. What does NOT work on gold (do not re-propose without a new reason)
| Idea | Result |
|---|---|
| The bot's M1 gap setup (any filter: M5 box, legs, sessions, first 90 min, colours) | ≈ 47–50% at 1:1, negative after spread |
| Gap + M5 context (range edge / middle, channel with/against, spike) — live, past-only | all ≈ 50%; the hindsight channel effect is circular |
| Gap WITH an M1 CHoCH / HH-HL / BOS | Jan–Feb looked good; 11 months ≈ 50% → luck |
| Buy at the bottom / sell at the top of a live M5 range (any stop/target) | negative |
| **M15 OTE + M1 gaps in the same direction** (user 4 Dec; ote_gap.py) | gaps whose candle 3 closes inside the OTE zone, bot gap rule + swing stop: 252 / 47% / −25R; every same-side gap while the OTE trade is open: 4,102 / 48% / −339R. With the OTE stop (below the leg low) instead: 252 / 55% / +21R (t 1.3), i.e. weaker than the plain OTE limit (+0.16R/trade) → the M1 gap adds nothing; the M1 swing stop (~$3.5) is the problem |
| **User's structure on M15 + first inducement taken on M5/M1** (struct_mtf.py, 6 Dec) | ~5/week; M5 wick 1R 46% −21R, body ≈ 0; M1 wick 1R 55% +23R (t 1.4, 7/11), body ≈ 0; target HTF valid high ≈ +6…+14R → ≈ noise. Fact: M15 corrections end with BOS 63% / CHoCH 37% |
| **M15 user-structure bias + EVERY M1 gap in that direction** (struct_gap.py, 6 Dec; user: "M15 tells me buy or sell, on M1 I take every gap that way") | 1R: WITH 25,403 / 48% / −1,970R (main phase 4,623 / 49% / −230R; correction 20,780 / 48% / −1,740R); AGAINST 25,310 / 47% / −2,324R → WITH ≈ AGAINST, all negative, 0–3/11 months. 2R WITH main phase −74R. Direction does not fix the M1 gap; M15 is in "correction" ~80% of the time by these rules |
| **OTE M15 filtered by the user's M15 structure** (struct_ote.py, 6 Dec) | strict 1R: WITH the structure 414 / 57% / +50R (t 2.5, 8/11) vs AGAINST 473 / 61% / +94R (t 4.4, 10/11; almost all during the structure's correction) vs all 888 / +145R → the structure filter does NOT help OTE; OTE against the structure (= with the correction move) is even better. Do not filter OTE by it |
| Video "3 gap types": retrace to the FVG edge or 50%, IFVG short, breakaway | retrace wins only 20–35% at 1:1 → big losses |
| User's M15 pullback end + first M1 gap | negative |
| Trading WITH the correction (first lower high in the correction) | Jan–Feb −14R; 11 months ≈ 0 |
| Trend-continuation FVG (HTF HH/HL + LTF FVG) | ≈ 0 |
| Killzones / Silver Bullet hours as a filter | no help (outside the killzones was better) |
| Asian range Judas sweep | −132R |
| Asian range 1–2 SD fade | negative |
| Midnight-open Judas with daily bias | ≈ 0 |
| Daily bias from 3-candle daily swings (book ch.32) | 43–46% → no predictive value; no help as a filter |
| Sweep-reversal on M5 candles | negative |
| Inducement / full-body break rules | no clear effect / hurts |

## 4. Lessons ("from the unmannered")
1. **Judge by eye = hindsight.** Patterns that look perfect in pictures (the hindsight M5 channel, against-trend
   losers) vanish when measured with past candles only.
2. **One or two months are luck.** Jan–Feb CHoCH +36R became ≈ 0 over 11 months. Always look at the whole 11
   months and month by month.
3. **Retracing INTO a gap usually goes through it.** Stops just beyond a gap get run.
4. **What worked uses wider structure + a deep retracement + a 1R target** (OTE, sweep-reversal). Tight M1 stops
   with 1:1 die from spread and noise.
5. **Check the fill candle.** A target touched on the candle that fills a limit order may have come BEFORE the entry
   (the OTE first showed a fake 77%). Check exits on M1.
6. **Gold-only results need an out-of-sample check** (FX CSVs) before any live use. The sweep-reversal failed it.

### 6 Dec — OTE + user's M15 structure, more splits (`research/struct_ote2.py`, strict fill, after spread)
- OTE M15 "in the direction of the M15 correction" (458, 1R +91R, 10/11 months): SELLS (M15 uptrend in correction)
  240 / 65% / +68.5R, t 4.6, 10/11 months; BUYS (downtrend in correction) 218 / 56% / +22.6R, t 1.5, 8/11. 2R: sells
  +44.5R, buys +15.6R. Only Jan negative. Sells carry it (found after the fact; gold rose all year → sells in
  uptrend corrections = short, quick pullback trades).
- User's idea "M15 in MAIN phase (first inducement not yet taken) → only OTE in the trend direction, OTE on M1 signals":
  1,105 trades (24/week), 53%, 1R **0R** (buys −3R, sells +3R, 6/11 months), 2R −1R. Better than all M1 OTE (−549R)
  but no edge. The M15 main phase is short (most of the time M15 is in correction), and M1 OTE stop ≈ $2.5 → noise.
- **OTE entry level 38.2 / 50 / 61.8 / 70.5% (user 6 Dec: "in the main trend OTE should be ~50%, price often doesn't
  give 70%"; `research/struct_ote_lvl.py`, stop = leg low, strict, after spread):** M15 signals, M15 MAIN phase WITH
  trend 1R: 38% 243 / 53% / +14R (avg +0.06, stop $26); 50% 138 / 56% / +15R (avg +0.11, stop $20); 62% 71 / −2R;
  70.5% 49 / 63% / +12R (avg +0.25, stop $9). Shallower = more trades, same total, weaker per trade, wide stops.
  All M15 OTE: 70.5% is clearly best (+145R, t 4.9) vs 50% +73R (t 1.8), 38% +57R.
  **Riding the main trend that works best: M5 OTE 70.5% in the M15 TREND direction while M15 is in correction** (= the
  end of the correction → next main leg): 1,149 (25/week) / 55% / 1R +81R (9/11, t 2.4), 2R +139R (t 2.8, stop $4.5);
  M5 70.5% in M15 MAIN phase WITH 196 / 1R +22R, 2R +31R. Found after many splits → still to be confirmed.
- **User's structure on M5 + OTE on M1 signals (`research/struct5_ote1.py`, HTF=5):** M5 MAIN phase WITH trend:
  70.5% 907 (20/week) / 51% / 1R −18R, 2R −3R; 50% 1,815 / 50% / 1R −57R, 2R +44R (t 0.7). Everything ≈ 0 or
  negative → M1 entries do not work, whatever the structure TF (stop ≈ $2–4 too small for gold noise + spread).
- **OTE M15 strict 1R by session (`research/ote_sess.py`):** Tokyo 326 / 55% / +29R (avg +0.09, weakest, most
  trades), Tokyo+London 61 / +8R, London 136 / 61% / +28R, London+NY 208 / 61% / +42R, NY 157 / 63% / +38R (avg +0.24).
  Tehran 05–07 and 10–11 slightly negative; 11–22 almost all positive. London+NY only ≈ 11/week, +108R.
- **OTE M15 compounded equity (`research/ote_equity.py`, 45.6 weeks, backtest = optimistic):** one at a time, 1% risk:
  ×3.43, +2.7%/week, max DD 12%; 0.5% ×1.87 (+1.4%/week, DD 6%); 2% ×10.8 (+5.4%/week, DD 24%). All trades 1%: ×4.07
  (+3.1%/week, DD 14%). London+NY only, one at a time, 1%: ×2.72 (+2.2%/week, DD 8%).
  3% risk: one at a time max DD 35% (all trades 36%, London+NY 24%); longest losing streak 7.
- **Prop challenge simulation (`research/ote_prop.py`, OTE M15 one at a time, start on every day, fail = −10% of the
  start, target 8% / 5%):** 0.5% risk: 100% passed, 8% target median 30 calendar days (75%: 44, worst 98), 5% target
  median 17 days, worst day −2.0%. 0.75%: 100%, 8% in median 19 days, worst day −3.1%. 1%: 95% passed (5% hit −10%),
  8% in median 14 days, worst day −4.1%. Backtest only (no commission/slippage); one year of gold.
- **RR 1 vs 1.5 vs 2 (`research/ote_rr.py`, OTE M15 strict, one at a time):** RR 1: 815 / 59% / +127R, 0.75% risk
  +2.1%/week, DD 9%, prop 8% median 19 d; **RR 1.5: 735 / 45% / +87R (avg +0.12, 9/11 months), 0.75% +1.4%/week, DD 11%,
  prop 100% median 26 d**; RR 2: 670 / 38% / +86R, losing streak 15, 0.75% DD 19%, prop pass only 86%. → 1:1 best.
- **Gann Square of 9 (user 6 Dec; `research/gann9.py`, gold M5, 11 months):** "reject" = after the first touch, price
  comes back $D before going $D through. A) static levels (k·0.25)² (45°) and (k·0.5)² (90°): Gann grid 68.5% (D $5,
  n 5,841) vs the same grid shifted to 19 other phases 68.5% (67.3–69.2) → Gann ranks 10/20, 12/20, 15/20, 6/20 = random.
  B) levels from swings (√P0 ± angle/180)²: 45°-multiples 78.8% vs other angles 79.2% (D $5), 63.7% vs 63.0% (D $10).
  → Square of 9 levels behave exactly like any level at the same spacing. (Any level shows > 50% "reject" with this
  measure; only the comparison matters.)
- **Order block (SMC book, user 6 Dec; `research/ob.py`, M15 / M5, both sides, strict fill, after spread):** OB = the
  candle before an FVG move (c1) or the last opposite candle (bear), BOS = close beyond the last fractal within 10
  bars, limit at the OB edge or its middle on the first return (≤ 48 bars), stop beyond the OB, 1R / 2R.
  M15 edge 1R: c1 2,174 / 49% / −79R, bear 1,388 / 50% / −16R (2R +16R, noise); M15 mid entry −119…−191R;
  M5 every variant −286…−1,198R (0/11 months). Liquidity-sweep label: no help. → Order blocks do NOT work on gold;
  price goes through them (same as gap edges). OTE (70.5% of the whole leg, stop beyond the leg) stays far better.
- **Failed range breakout / fakeout (user 6 Dec; `research/fakeout.py <TF…>`):** ATR-box range past-only, price pokes
  out and a candle closes back inside within 10 bars → enter at that close against the poke, stop beyond the poke
  extreme, targets 1R / 2R / range middle / far edge, after spread, no Off. M15 wick 525 (11/week) / 53% / 1R +18R
  (t 0.8, 6/11); M15 "close outside first" 270 / +11R; M5 wick −154R; M5 close 851 / 52% / +13R; mid / far targets ≈ 0.
  Only SELLS (fading an up-poke) look positive (M15 wick 244 / 58% / +34R, 9/11; M5 close +37R) — same "sells better
  in an up year" bias as OTE, buys negative. → No edge overall; fakeouts are not a setup on gold.
- **Chinese "naked K-line" Pinbar book (user 6 Dec; `research/pinbar.py`, notes `research/PINBAR_BOOK_NOTES.md`):**
  Pinbar / engulfing / morning-star at a horizontal turning-point level (±4-bar swings, both kinds, ±0.15 ATR), at a
  clear high/low, 5 stars (prominent, false break, inside left eye, with trend, RR ≥ 1.5 to the next level), book rule
  ≥ 2 stars; buy-stop at the signal high within 3 bars, stop beyond the wick, after spread, no Off.
  Book rule, 1.5R: M15 969 (21/week) / 40% / −11R; M5 2,943 / −114R; H1 198 / −22R; H4 51 / +6R (noise, 1/week).
  1R and "next key level" targets also negative (next level wins 73% but tiny reward). More stars ≠ better. Only
  M15 SELLS (≥ 2 stars) 462 / 47% / +81R (9/11) vs BUYS −92R — again the "sells better in an up year" pattern.
  → The book's system has no edge on gold M5/M15/H1.

## Open M1 scan (6 Dec, user: "find something on M1 we never talked about, fast 1:1 without the stop") — `research/m1scan.py <S$>`
Every M1 close (no Off) as BUY and SELL at market, spread included, stop = target = $S, first touch within 120 bars.
20 past-only features never used before (tick volume, round numbers $5/$10, compression ATR5/ATR60, colour runs,
position in 60/240-bar and day range, minute of the half hour, weekday, returns 3–120 bars …), deciles picked on
Jan–Jun, checked on Jul–Nov, plus a boosted-tree model. Base win: $2 BUY 45–46% / SELL 46–48%; $4 47% / 49–50%;
$8 47% / 51.5% (the 2026 sell bias again). No bucket ≥ 53% in both halves at $2 or $4; at $8 only three weak ones
(SELL when ATR60 $1.7–1.9, SELL 15–17 Tehran, BUY 00–04 Tehran, 54–55%). Model top 1%: contradictory (BUY 58% at $4 but
48% at $8, SELL 41% at $4 but 60% at $8) → noise. Smaller stop = worse (spread). **M1 has no hidden 1:1 pattern.**

## Check of a pasted "machine notebook" report (6 Dec, another AI's study) — `research/mtf_fade.py`
Its claims: volatility is predictable (not direction), volatility jumps at :00/:30, and "all TFs aligned → reversal
53–54%". Checked the last one as a trade: M1+M5+M15(+M30)(+H1) last-3-closed-candle direction all the same → fade at
market, spread included, stop = target $4 / $8 / 1.5×ATR60, 30 or 120 min, one per 30 min, train Jan–Jun / test
Jul–Nov: every variant 48–51% and negative in test (−17 … −110R). The 53–54% was gross movement before cost and one of
186 combinations → no edge. Volatility prediction is real but gives size, not direction.

## OTE + machine learning (6 Dec, user: "do whatever is needed to improve it") — `ote_ml.py` → `ote_ml2.py` → `ote_ml3.py`, `ote_wait.py`
3,732 filled OTE trades (M5 2,624 / M15 883 / H1 225, strict fill, after spread), 22 features known at the fill.
Walk-forward by month (train on earlier months, predict the next, Apr–Nov):
- Logistic regression meta-filter (skip the lowest-scored 35%): M15 avg +0.165 → +0.21 R/trade, DD 14 → 10R; M5
  +0.054 → +0.12. AUC only 0.55. Without the side feature (2026 sell bias) the gain is smaller (+0.195). Boosted trees
  WORSE than logistic (too few trades). Volatility sizing: no gain. Per-trade 1R/2R choice: small, not worth it.
- **The clearest, simplest finding = the order's age.** Bars from the MSS candle to the fill ("wait"), M15:
  ≤ 3 bars avg +0.30 in BOTH halves (66% win); ≤ 6 +0.27 / +0.23; ≤ 10 +0.24 / +0.23; ≤ 48 (old) +0.19 / +0.14.
  Monotonic in Jan–Jun and Jul–Nov, same on H1, weaker on M5. A quick return to 70.5% = fresh leg; a late fill = stale.
  **M15 one at a time, all months: max 10 bars 571 trades (12.5/week) / 63% / +135R / DD 8.4R / 11/11 months**
  vs max 48: 811 (17.8/week) / 59% / +129R / DD 12.6R / 10/11. M15+H1 together max 10: 671 (14.7/week) / 63% / +158R /
  DD 9.3R / 11/11. Buys improve too (M15 max 6: +0.18 vs +0.09). Also helpful in both halves: smaller leg (in ATR),
  faster pullback (few bars from the leg high).
- → `GoldbotOTE_EA` v1.10: `InpMaxBars` default 48 → 10. Caveat: chosen on the same 11 months (but monotonic in both
  halves); 2025 data would confirm.

## Why did an OTE M15 trade lose? (7 Dec, user's SL #1 BUY 04:29 Tehran)
Traits of that loss tested on all 965 broker-data fills (touch entry, SL first): late fill (7–10 bars) 63% / +0.27R,
entry beyond the broken swing 62.5% / +0.25R, strong momentum into the entry (> 1R of bodies in the last 2 M15
candles) 62% / +0.25R (> 1.5R: 75%), Tokyo 62% / +0.24R, all three together 61 trades / 70.5% / +0.41R.
Both halves of the year the same. → none of them predicts losses; it was a normal loser (~38% of OTE trades lose).
Only weak spot seen: Tokyo+London overlap 69 / 54% / +0.07R (small sample). No rule.

## FVG "three types" video (8 Dec, @tradewithaliasadi; `research/fvgclaims.py`, TF 1/5/15, window 30 candles)
Claims checked directly, gold 11 months, both sides: price comes back into the gap 81–95% of the time (breakaway
~81% too, so "breakaway does not come back" is false). After coming back, only ~37–42% go on to a new high/low beyond
the gap candles first; ~57–62% close through the whole gap first ("inverted"). Same picture on M1, M5, M15 and for
every type. Trading it (fvg3.py, 3 Dec): retrace entry + stop beyond the gap 28–35% at 1:1, IFVG retest 28–31%, all
negative. → The gap is not support; no edge.

## User's bias structure + M1 gaps (9 Dec, `research/bias_gap.py`, HTF env 5/15/60)
Bias on the HTF: trend → first inducement taken → WAIT → body beyond the valid point = same bias again, or a
confirmed higher low (uptrend: lower high) above/below the valid point = bias flips (new trend from the valid point);
old CHoCH kept. Then every M1 gap (bot rule, swing SL, after spread, no Off). M15: waits end by HL 933 / BOS 257 /
CHoCH 251 → the bias flips at most corrections; 70% of the time a bias, 30% wait. Results (1R): WITH bias 17,650 /
47% / −1,623R, AGAINST 18,051 / 48% / −1,324R, WAIT 15,150 / 47% / −1,368R; 0/11 months positive. M5 and H1 the
same (H1 2R WITH −972R best). → the bias does not change the gap win rate at all; the M1 gap entry is the problem.

### Bias structure on a higher TF + gaps on another TF (9 Dec, `research/bias_gap2.py`, env HTF / LTF)
Same bias engine as `bias_gap.py`, gaps + entry + swing stop on the trigger TF (fill minute found on M1), after spread, no Off.
| structure > trigger | WITH 1R | AGAINST 1R | WAIT 1R | WITH 2R |
| H1 > M15 | 1,060 (23/wk) / 52% / +44.5R, 9/11, stop $18 | 959 / −10R | 965 / −10R | 1,042 / +48.5R, 7/11 |
| H1 > M5  | 3,194 (69/wk) / 50% / −17R, 4/11, stop $9.5 | 3,143 / +17R | 2,861 / −45R | 3,185 / −120R |
| M15 > M5 | 3,418 (74/wk) / 50% / −48R, 3/11 | 3,074 / +60R | 2,744 / −62R | 3,402 / −89R |
→ H1 > M5 (the user's example) = no edge; AGAINST even slightly better. H1 > M15 WITH looks positive but t ≈ 1.4 (noise level).

### BOS CHoCH "close only" vs wick (11 Dec, `research/bias_gap3.py`, CLOSE=1; user's friend: "BOS/CHoCH and the
inducement only on an M5 CLOSE, a wick that comes back does not count")
M5 structure + every M1 gap, 1R after spread: wick rule WITH 17,903 / 47% / −1,490R; close-only WITH 19,770 / 47% /
−1,697R (0/11 months either way; WAIT share 30% → 23%). → no difference in win rate; both negative.

## User's M5 engine (bot/engine.py) + M1 gaps, 14 Dec — `research/cmp_eng.py`, `research/open2h.py` (need replay2.py from the scratchpad)
Bot rules exactly (step(), live=False), gold Jan–Nov, no spread, outcome = first touch after the entry candle.
- Old `bias_state` vs new engine (Aug–Oct): new ≈ 20% more signals, same win rate (47.5% vs 47.8%), 1:1 −263R vs −190R → no improvement.
- All 11 months, new engine, no Off: 18,844 signals, 47.9%, 1:1 −786R, 1:2 −519R.
- Only the first 2 hours after each session open (Tokyo 09–11 Tokyo, London 08–10 London, NY 08–10 NY): 5,347 / 48.0% /
  1:1 −219R, 1:1.5 −143R, 1:2 −88R (rest of the day 1:1 −567R). Tokyo 2 h 1,797 / 1:2 +40R (5/11 months +, +0.02R per
  trade, spread ≈ 0.1R per trade eats it), London 2 h 1:2 +3R, NY 2 h −131R (worst). → no edge in the opening hours either.
- Structure M15 (engine) + trigger M5 / M1 (`research/engine_tf.py <htf> <ltf> <month>`, outcome on M1, no Off):
  M15 > M5 3,629 (~80/month) / median stop $9 / 1:1 50.0% −2R, 1:2 +28R (5/11 months +, Aug +64 Sep +60 carry it);
  spread ≈ $0.3 per trade ≈ −145R → negative. M15 > M1 18,617 / stop $3.7 / 47.6% / 1:1 −897R (1/11 months +),
  1:2 −663R, spread ≈ −1,900R more. → M15 > M5 is "zero before spread", M15 > M1 clearly loses.
  Only the first 2 h of each session: M15 > M5 1,069 (~100/month) / 1:1 50.3% +6R, 1:2 −10R, spread ≈ −36R (4/11
  months +); Tokyo 2 h 371 / 1:2 +22R (6/11, spread −12R → ≈ +10R, noise). M15 > M1 5,208 / 47.1% / 1:1 −305R (0/11).
- Two-sided engine (no fake = trend flips, the new move's swing watched the same way; commit 77db4ad), Jan–Nov, no
  spread (≈ $0.3 per trade shown apart): M5 > M1 21,400 / stop $3.7 / 47.8% / 1:1 −958R, 1:2 −728R (0–1/11 months +);
  first 2 h of sessions 5,992 / 1:1 −339R; Tehran 15:30–17:30 1,986 / 1:1 −139R. M15 > M5 3,981 / stop $8.8 / 50.0% /
  1:1 +3R, 1:2 −38R (5–6/11), spread ≈ −163R. → no better than the one-sided version; M1 trigger loses, M5 trigger ≈ 0.

## Better price after the trigger? (15 Dec, user: "after the entry trigger, can I get the same trade at a better price?")
`research/sig.py` (bot signals, M5 engine two-sided + M1 gaps, Jan–Nov) + `research/better.py`: after the bot entry,
a LIMIT at entry − f × risk (buy; sell mirror), same SL, valid 5 / 15 / 60 min / until resolved; cancelled if the
original TP is reached first (= missed winner) or SL first; TP = the original TP price (bigger R) or 1:1 from the new
entry; fill candle counts only SL; spread $0.3. Base (market entry): 23,169 / 47.7% / −1,067R before spread.
f 0.1: 19,502 fills / 37.5% (same TP, reward 1.22R) / −3,258R; 3,667 winners missed. f 0.2: 18,475 / 34% / −2,735R;
f 0.3: 17,431 / 30% / −2,408R; f 0.5: 15,630 / 22% (reward 3R) / −1,730R; 1:1 from the new entry: 41–43%, −2,500 …
−3,300R. Every window similar. → Waiting for a pullback after the trigger is WORSE: the winners mostly go straight to
TP without coming back (missed), the trades that come back are mostly the losers (adverse selection). No rule.

## M1 fractal filter on the bot signals (16 Dec, user: "bring the fractal into it": M5 gives the side, M1 the moment)
`research/fractal_m1.py` / `fractal_m1b.py` (need replay2.py + sig_5_1_*.pkl from the scratchpad): bot signals (M5 engine
two-sided + M1 gaps, Jan–Nov, no Off), 21,395. Filter: at the entry, the last confirmed M1 3-candle swing LOW (sell;
buy = swing HIGH) has already been taken (wick or close) = M1 correction over, M1 moving with M5.
All 47.7% / 1R −965 / 2R −731 (spread −2,146 more). Wick-taken 12,205 / 47.9% / 1R −513 / 2R −313 (3/11 months);
not taken 9,190 / 47.5% / −452 / −418. Close-taken 10,225 / 47.8%; taken in the last 5 or 15 M1 bars ≈ the same.
→ win rate identical (47.5–47.9%) → the M1 fractal does not separate winners from losers. No rule.

## EA v1.50 rule "after an M5 fake breakout, wait for the 1-min engine" (16 Dec, `research/sig2.py` + `fakem1.py`, Sep–Oct)
Bot signals Sep + Oct (no Off) 4,157 / 47.5% / 1R −205 / 2R −173 (spread −495 more). Signals whose M5 state came from a
fake breakout: only 119 (3%); the engine on the last 1000 M1 candles agreed at candle 3 AND at the entry for 77
(42.9% / 1R −11 / 2R +4), not for 42 (45.2% / −4 / 0). With the rule: 4,115 / 47.6% / −201 / −173 → practically the
same as without (states: no fake breakout 2,174, CHoCH 1,864, fake 119). → too rare to matter; no edge either way.

## User-sent CompassGapEA_Range.mq5 (16 Dec; v1.41 + a range / failed-break gate, not written here) — `research/rangegate.py`
Port of its gate (12 closed M5 bars, ER ≤ 0.30, width ≤ 4 mean-TR → box LOCKED = no new trades; unlocked by 2 closes
beyond box ± 0.15 TR; 3-bar return watch → re-lock as failed break; a breakout of the previous 12-bar box also starts
a watch). Checked at candle 3 and at the entry on closed M5 (tick-level drop and the 3-bar fake pause left out).
Sep–Oct: the gate is LOCKED 84.5% of all M5 bars. Bot signals 4,157 / 47.5% / 1R −205 / 2R −173; kept 573 (14%) /
44.9% / 1R −59 / 2R −24 (−0.10R per trade, worse than blocked 3,584 / 48.0% / −146 / −149 = −0.04R). → it blocks
almost everything and what is left is not better. Not adopted.

## Wave speed / retracement / progress filter (user 17 Dec) — NO EDGE
`research/waves.py <minwave ATR> <confirm ATR>` + `waves_rep.py`. Bot 🧭 signals Jan–Nov regenerated (22,003, no Off).
Direction = M5 engine (signal side); waves = M1 zigzag (wave ≥ 1 ATR14, end confirmed by a 0.5 ATR reversal, smaller
waves merged), past-only (bars closed before the entry candle); last 4 waves + the current one. Features: speed ratio
(trend-wave speed / counter-wave speed, last 2 each), average retracement (each wave / the one before), progress of
the last 2 trend waves beyond the previous extreme (ATR), exhaustion (trend waves slowing + counter waves speeding up).
Parameters chosen on Jan–Aug, Sep–Nov untouched. 1:1:
| | Jan–Aug n / win / R | Sep–Nov n / win / R |
| no filter | 16,692 / 47.6% / −794 | 5,311 / 47.5% / −263 |
| range out (retr ≥ 0.6, progress < 1 ATR) | 8,078 / 48.3% / −282 | 2,674 / 48.1% / −102 |
| range + exhaustion out | 6,285 / 48.0% / −247 | 2,094 / 47.9% / −90 |
Removed signals win 47.0% (Jan–Aug) / 46.9% (Sep–Nov) vs kept 48.1–48.3% → only ~1 point; R and drawdown fall mostly
because fewer trades are taken. Every month still negative, all deeply negative after spread. Speed-ratio buckets
(< 0.5 … > 2) all 46–48%; exhaustion 47.8% vs 47.6%. Losing streaks of 3+: 39% tagged range vs 33% elsewhere (weak).
Bigger waves (2 ATR / 1 ATR, 3 ATR / 1 ATR): same, Sep–Nov removed signals win 47.4% / 48.0% → no edge.

## Flag filter (user 17 Dec: "most stops are inside a flag") — NO EDGE, hypothesis not confirmed
`research/flag.py <IMP>` (needs replay2.py + waves_1.0_0.5.pkl in the folder), 22,003 non-Off 🧭 signals Jan–Nov, 1:1,
spread $0.3. Flag (past-only, closed M5): extreme 3–15 bars ago within the last 18, impulse ≥ IMP × ATR14 in the 6 bars
up to it, pullback > 0 and < 50% of the impulse. Flags = ~7% of M5 time whatever IMP (1/2/3).
IMP 2: in flag WITH impulse 1,080 / 48.2% / −38R (−158 after spread); in flag AGAINST 218 / 56% / +28R (≈ 0 after
spread); flag breakout WITH 175 / 45%; no flag 20,523 / 47.5%. Only ~5% of all stops were inside a flag → the stops
are everywhere, not concentrated in flags (with this definition). Sep–Nov same picture.

## User's ICT_Model_EA (ICT 2022 / Silver Bullet, M5) on gold — 19 Dec (`research/ict_ea.py`)
Python port of the EA's logic (kill zones London 2–5 / NY AM 7–10 / SB 10–11 NY, sweep of an intact liquidity level,
MSS close, displacement ≥ 1.2 ATR, FVG ≥ 0.15 ATR, limit at the FVG middle in discount, H4 BOS bias, H4 premium/discount,
SL sweep ∓ 0.2 ATR, TP = nearest intact liquidity ≥ 2R, 50% at 1R + BE, flat 16 NY, max 2/day, one per kill zone), gold M1
Jan 2 → Nov 17 2026, spread from the CSV, fills/exits on M1 (two-sided bar = SL).
| variant | trades | per week | R (partial+BE) | R plain (no BE) | months + |
| default (all filters) | 5 | 0.1 | −3.5 | −5.0 | 1/3 |
| no H4 bias | 18 | 0.4 | +0.6 | −1.3 | 7/10 |
| no H4 premium/discount | 15 | 0.3 | −4.7 | −7.3 | 3/8 |
| no bias + no PD | 28 | 0.6 | +2.3 | +3.1 | 6/10 |
| SB PM on | same as default | | | | |
→ The EA almost never trades on gold (5 trades in 10.5 months with its own settings); most scans fail at "no intact
liquidity swept" and "no close beyond the MSS swing". Even with filters off (≈ 0.6 a week) the result ≈ 0 on a tiny
sample. Nothing can be concluded except "too rare to judge"; matches the earlier ICT tests (only the M1 SW20 sweep setup
was positive, likely overfit).

## Sweep into an FVG, trend continuation (user's X post, 19 Dec) — `research/sweepfvg.py`, NO EDGE
Sell (buy mirror): bearish FVG on the drop → swing highs (liquidity) form below it → (BOS = close below a swing low
formed after the FVG) → the FIRST candle that reaches the FVG also takes the liquidity and closes back below it
(strict; loose = below the FVG top) → sell next open, SL = its high + 1 pipette, TP 1R / 2R / 3R. No Off, after spread,
exits on M1, both sides, gold Jan–Nov 2026.
| TF | variant | trades/week | 1R | 2R | 3R (win %) |
| M15 | BOS strict | 1.5 | −6R | −7R | +2R (26%) |
| M15 | no BOS strict | 2.4 | +3R | +2R | +7R (27%, H2 −6) |
| M5 | BOS strict | 4.8 | −34R | −52R | −36R |
| M1 | BOS strict | 19.9 | −88R | −17R | +46R (26%, t ≈ 0.9) |
| H1 | BOS strict | 0.5 | −3R | −1R | −11R |
Loose (any close below the FVG top) is worse everywhere. Win rate at 3R = 20–27% ≈ what a random 1:3 entry gives →
the sweep + FVG + BOS checklist adds nothing on gold. The BOS requirement makes it WORSE on M15.

## Pairs trading DOW vs NASDAQ (not gold; user 20 Dec, Peng Liu book ch. 8) — `research/pairs.py`, NO EDGE
TradingView OANDA US30 / NAS100 (H1 ≈ 1 year, M15 11 weeks, M5 4 weeks), rolling beta + z-score of the log spread,
entry |z| > E, exit z = 0 / |z| > 4 / W bars, cost 2.5 + 1.5 points. Not cointegrated (ADF p 0.18 H1, 0.52 M15,
0.94 M5; return correlation 0.66–0.74). Default W100 E2 (chosen before looking): H1 86 trades (1.7/wk) NET +2.4% of
notional in a year (t 0.3; first half +3.7, second −1.3); M15 79 trades −15.4% (0/3 months); M5 85 trades ≈ 0. Best
of 27 variants H1 W200 E1.5 +11% (t 1.2) = what a grid search finds by chance. → no usable edge.

## Range breakouts with ML / neural net (20 Dec, `research/breakout_nn.py`)
User: "I want its breakout patterns" (after the NN research plan). Event = first M1 close beyond a live ATR-box
range (bot/ranges.py rules, box ends at the previous candle), no Off session: 3,531 breakouts (15.6/day), 69% close
back inside within 10 min. Trade from the breakout close, SL = box middle (median $3.6), TP 1:1, spread from the CSV:
breakout trade 47.7% / −163R, fade (mirror) 49.5% / −35R. 22 past-only features (box height/length/touches,
breakout candle body/close/volume, returns 5–240, vol ratio, day position, hour…): by tercile most flip between
Jan–May and Jun–Nov; the stable ones are small (big box $, expanded volatility, close near the bar's extreme → hold
42–44% vs 48–51%, within ~2 SE with 22 tried). Models (logistic, LightGBM, MLP neural net with a 30-bar window),
walk-forward Apr–Sep: AUC 0.494–0.508, top-20% breakout + bottom-20% fade −6 / −15 / −37R; holdout Oct–Nov AUC
0.49–0.51, −15 / +9 / −2R (t < 1). → No breakout pattern the models can find; a bigger net (CNN/GRU) has nothing to
learn when AUC ≈ 0.5.

## "Best hours 18–20 Tehran" check (20 Dec, user sent two outside reports "Trade_Study_FA" / "SL_Audit_18-20_FA")
The reports (built from the bot's trade PDFs, 14–18 Dec, gold + Nasdaq + Dow, RR 2) say 18:00–20:00 Tehran was the
best window: 150 trades, 55% win, +99R (one at a time per symbol 53 / +34R). My TradingView replay gives the SAME
numbers (150 / 55.3% / +99R; gold +17, Nasdaq +28, Dow +54) → their arithmetic is right. But the window was picked
after looking at 22 windows in ONE week, and their extra filters (ATR drop, structure, 3-of-4 confirmations) were
found inside that window and fail outside it (their own page 6–7). **Out of sample on gold (`research/hours_oos.py`,
broker M1 Jan–Nov 2026, the bot's exact 🧭 rules via `replay_trades`, RR 2, all signals):** all day 23,694 / 32.1% /
−906R before spread; Tehran 18–20 1,982 / 31.8% / −92R (−138R after spread), positive in 4/11 months; NY 09:30–11:30
(DST-aware) −109R. Best hours over 11 months are different (21–23 Tehran +121R, 07–09 +71R) and change month to month
→ the 18–20 week was luck on gold. Dow / Nasdaq could not be checked (no long M1 data; TradingView gives ~1 week).

## Outside "SL / TP patterns" report (21 Dec) — checked on 11 months of gold
An outside report (SL_TP_Patterns_FA.pdf + CSV, 398 trades of 14–18 Dec, 18:00–24:00 Tehran, RR 2, gold + Nasdaq + Dow,
~11,000 combinations searched) claimed 3 SL patterns (S1 re-entry against price ≤ 15 min after a same-side signal + last
M5 range ≥ 1.5× the previous one: 15/15 SL; S2 ≥ 2 same-side trades open + buy below / sell above SMA15 M1: 22 SL / 2 TP;
S3 after 22:00 + last same-side M1 FVG ≥ 0.5 ATR: 31 / 6) and 3 TP patterns (T1 18:30–19:30 + aligned M1 body ≥ 1.5 ATR
in 15 min: 14 / 1; T2 15-min efficiency ≥ 0.5 + stop ≥ 3 ATR: 22 / 10; T3 18:30–19:30 + ATR up ≥ 10% in 15 min: 5 / 0).
Re-built on the gold broker CSV (Jan–Nov, bot replay RR 2, weekdays, `research/sltp/pat.py`, `ev.py`), 18–24 Tehran
(6,109 trades, 32.9% win): S1 192 / 32.8% / −3R, S2 575 / 34.3% / +16R, S3 710 / 31.7% / −35R, T1 294 / 28.6% / −42R,
T2 360 / 34.7% / +15R, T3 230 / 30.4% / −20R → every pattern ≈ the base rate (the "SL" ones do not lose more, the "TP"
ones do not win more). Removing all S trades: 4,751 / −47R vs −82R before spread, −198R vs −283R after → still negative.
Classic data-mining on 5 days; no rule.
**2nd outside report (21 Dec): "expanding M5 range" (HH + LL among the 3-candle fractals of the last 15 M5 candles) +
buy below / sell above the 50% of the last 5 M5 candles = 17 SL / 2 TP on the 5 days (after 20:00 13 / 0).** Gold
11 months (`research/sltp/exp.py`), 18–24 Tehran: expanding 916 / 33.3% (base 32.9%); expanding + bad side of the
50% line 309 / 32.4% / −9R; after 20:00 225 / 32.9%. M5 structure WITH 34.0%, AGAINST 33.4%, contracting 32.5% → all
≈ the base rate. No rule.
**3rd/4th outside reports (21 Dec): 18–20 Tehran + "ATR (Wilder 14) down > 10% vs 15 min earlier" + one position per
symbol (claimed 25 trades / 68% / +23.5R, every day +), "≥ 3 of 4 confirmations" (M5 structure WITH, M5 close beyond the
previous M5 candle, ATR drop, stop ≥ 3 ATR; claimed 19 TP / 4 SL).** Gold 11 months, 18–20 weekdays, RR 2
(`research/sltp/atr.py`): all 1,982 / 31.8% / −92R; one position 776 / 30.9% / −56R; ATR drop 761 / 30.5% / −65R; ATR
drop + one position 510 / 29.6% / −57R (2/11 months +); ≥ 3 of 4 207 / 30.9% / −15R; all 4 21 / 38% / +3R; ≥ 3 of 4 +
one position 158 / 32.9% / −2R. → nothing beats the base rate; the ATR filter is slightly WORSE on gold.
**Compass Gap EA / 🧭 rules, gold 18–20 Tehran by month (22 Dec, user asked; broker CSV Jan 2 – Nov 17, weekdays,
`research/sltp/month_18_20.py`, no v1.50 M1 fake filter):** RR 1: 1,982 / 48.5% / −60R, −106R after spread, 3/11
months + (Mar +16, Jul +7, Nov +1; Apr −38, Sep −28). RR 2: 31.8% / −92R, −138R after spread, 4/11 months +.

## "Reverse the loser" check (22 Dec, user: "anywhere with ~1:1 and > 60% SL? then reverse it")
Only candidate in all tests: the FVG-retrace trade (fvg3.py, limit at the gap edge / 50%, stop beyond the gap, 1:1)
= 23–33% win. Reversed (sell stop at the same level as price falls into the gap, TP = beyond the whole gap, SL = 1R
above), `research/fvg_reverse.py` with the TF-candle path guess: M15 edge 2,570 / 67% / +472R after spread, 11/11
months — FALSE: re-checked on real M1 paths (`research/fvg_reverse_m1.py`, both-in-one-minute = loss): M15 edge 56% /
+324R before spread / −72R after, mid 62% / −128R; M5 edge 59% / −442R, mid 67% / −811R (0–3/11 months +). The high
win rate exists only for tiny stops (median $0.7–2.3, spread eats it): risk ≥ $2 → 49–53% (≈ coin flip), e.g. M15 mid
risk ≥ $3 388 / 53% / +13R (noise). Lesson: the coarse-candle path guess inflates results; a reversed loser pays the
spread too. Nothing else in all tests had < 40% win at 1:1 (most 47–52%).

## 23–25 Dec: user's structure engine (engine2) + correction/range + liquidity sweep, gold M1 11 months (`research/engine3.py`, `engine3_bt.py`)
Every M1 gap with the engine's direction, M1 swing stop, no Off session; spread = broker SPREAD at entry.
| variant | trades | win | R 1:1 | after spread | R 1:2 | after spread | months + |
| bot now (engine2) | 23,217 | 47.7% | −1,083 | −2,013 | −760 | −1,690 | 0/11 |
| + correction/range → WAIT | 15,429 | 47.4% | −799 | −1,370 | −622 | −1,193 | 0/11 |
| + range + sweep (wick beyond the extreme, close back → WAIT) | 15,654 | 47.5% | −782 | −1,354 | −583 | −1,155 | 0–1/11 |
Lesson: the direction filters only remove trades (fewer losses), the win rate never moves from ~47%; the sweep rule adds nothing.
The problem is the trigger (M1 gap + M1 swing stop), as in every earlier test.

## 25 Dec: OTE M15 (bot rules, MAX_BARS 10) on the last 4 weeks, TradingView, no spread (fills/exits on M5 for older weeks — M1 only 1 week; this week M1 vs M5 almost equal)
| week | gold 1:1 | gold 1:2 | Dow 1:1 | Dow 1:2 | Nasdaq 1:1 | Nasdaq 1:2 |
| 30 Nov (from Mon 19:30) | 18 entries +6R | +6R | 18, −2R | −3R | 20, +4R | +10R |
| 7 Dec | 19, +2R | +9R | 22, +6R | +8R | 22, +10R | +11R |
| 14 Dec | 19, +3R | −1R | 21, +7R | +1R | 28, +2R | +5R |
| 21 Dec (to Thu, M1) | 17, +3R | −2R | 15, +9R | +15R | 14, 0R | −5R |
| total | +14R | +12R | +20R | +21R | +16R | +21R |
Dow / Nasdaq: first look only (4 weeks); spread not included (index stops ~15 points).

## 25 Dec: OTE variants, last 4 weeks week by week (`research/ote_4weeks.py`, TradingView, exits on M5 bars, a bar touching both = SL, no Off, NO spread)
Totals of 4 weeks (trades · 1:1 · 1:2 · half at 1R + rest BE→2R):
| variant | gold | Dow | Nasdaq |
| A OTE M15 (bot) | 73 · +11 · +11 · +13 | 76 · +18 · +20 · +18.5 | 84 · +16 · +21 · +15 |
| B OTE M5 all | 264 · +2 · −9 · +7.5 | 241 · +19 · +23 · +22 | 251 · +37 · +31 · +37 |
| C OTE M5 WITH M15 trend (user's structure) | 136 · +18 · +2 · +14.5 | 118 · +24 · +35 · +25.5 | 137 · +17 · +19 · +18.5 |
| D = C and M15 in correction | 108 · +20 · +3 · +14 | 92 · +26 · +34 · +28.5 | 95 · +13 · +19 · +15 |
Weeks: gold B −6/−8/+21/−5 (one good week), C +5/−3/+14/+2, A +6/+1/+3/+1. All positive except plain M5 on gold.
Spread not included: M5 stops are ~1/2 of M15 → spread costs ~2× more per trade.
**Account sim (user 25 Dec: Dow/Nasdaq have no spread; gold spread 0.2–0.3$; $1000, 0.5% risk, compounding, 30 Nov → 24 Dec):**
best mix on this month (in-sample choice!) = gold A+C at 1:1, Dow A+C at 1:2, Nasdaq A+C at 1:2: 630 trades → $1,735
(gold spread 0.2) / $1,680 (0.3), max DD ~8%, weeks $1,225 → 1,335 → 1,447 → 1,735. Gold A only (+ Dow/Nasdaq A+C 1:2):
493 trades → $1,661 / $1,649. Gold C at 1:2 loses after spread; gold all M5 (A+B+C) loses after spread.
**Dow / Nasdaq OTE M15 only, 2 months (26 Oct → 24 Dec, TradingView M15 back to 1 Oct, M5 only from 30 Nov → exits on
M15 bars = pessimistic: since 30 Nov M15-exit gives Dow 1:2 +12R vs +18R with M5 exits):** $1000, 0.5%, no spread:
Dow 1:1 $1,119 / 1:2 $1,122 (weeks −9…+13R, 4 of 9 weeks negative at 1:2, low $955); Nasdaq 1:1 $1,130 / 1:2 $1,277
(only 1 negative week at 1:2). The M5 part (C) cannot be tested before 30 Nov on TradingView.

## 25 Dec: OTE M15 + sweep-reversal together, gold 11 months broker data (`research/ote_sweep_combo.py`, needs `ict.py 20 lh` pkl)
OTE = bot rules (MAX_BARS 10, touch fill on M1, every signal, overlaps allowed), sweep = SW 20 lh, mid-of-FVG entry,
only WITH the M15 fractal trend; spread from the broker file; $1000, 0.5% risk, compounding:
| | trades | 1:1 | 1:2 |
| OTE | 965 | +217R → $2,925, DD 4.3%, 11/11 months | +199R → $2,635, DD 9.1%, 10/11 |
| sweep | 77 | +13R → $1,067 | +35R → $1,190, 10/11 |
| both | 1,042 | +230R → $3,123, DD 4.1%, 11/11 | +234R → $3,135, DD 8.5% |
Monthly correlation 0.1 (independent) but the sweep is rare (~1.7/week) → adds only ~+7% to the account.
**One account, OTE M15 only, gold 1:1 + Dow 1:2 + Nasdaq 1:2, 26 Oct → 24 Dec (TradingView, exits on M15 bars =
pessimistic), $1000, 0.5%:** 567 trades → $1,488 with gold spread 0.2 ($1,462 at 0.3, $1,541 at 0), max DD ~6%, every
week up except none below the start (weeks 1,060 → 1,087 → 1,125 → 1,171 → 1,231 → 1,301 → 1,418 → 1,459 → 1,488).
Dow + Nasdaq alone (1:2): $1,432; gold alone added 179 trades, +15R before spread.

## 25 Dec: OTE M15 — where to put SL and TP (`research/ote_sltp.py gold|US30|NAS100`; gold 11 months broker M1 with spread, 965 trades; Dow/Nasdaq 4 weeks TradingView M5 exits, no spread)
SL tried: leg low − 1 pipette (now), fib 79%, fib 88.6%, leg low + 10% / 25% of the leg. TP: 0.5–3R, leg high, fib −27%,
fib −62%, each also with SL → entry after 1R. Gold, $1000 at 0.5%:
- SL: the current leg-low stop is best; 79% / 88.6% (tighter) and wider stops are all worse (88.6% 1R $2,286 vs $2,925).
- TP with the current stop is almost flat: 1R +217R 62% win 11/11 months $2,925; 1.5R +212R; 2R +199R; 3R+BE@1R +220R;
  fib −62% (≈4.5R) +235R 23% win $3,042 (10/11); 0.75R +205R; 0.5R +159R. → keep 1:1 on gold (same money, steadiest).
Dow (81 trades): best fib 88.6% stop + leg-high target + BE ($1,154) vs now 1R $1,110 — too few trades to choose.
Nasdaq (88): leg high / 2R / 1.5R ≈ $1,100–1,110 vs 1R $1,082. No clear winner on the indices.

## 25 Dec: M1 gap inside an M5 SPIKE (`research/spike_gap.py`, `bot/phases.spikes` on M5 from M1, TradingView 21–24 Dec, bot gap entry + M1 swing stop, no Off, no spread)
| | gold 1:1 / 1:2 | Dow | Nasdaq |
| hindsight: gap inside the spike bars, same side | 30 · 63% · +8R / +21R | 50 · 66% · +16R / +12R | 28 · 75% · +14R / +18R |
| live: gaps after the spike is known (next M5 bar) | 16 · 38% · −4R / +2R | 31 · 32% · −11R / −9R | 19 · 47% · −1R / −1R |
The spike is only known after 2+ strong M5 bars closed; the gaps that make money are inside those bars → look-ahead.
Once the spike is visible, the next gaps lose (the move is mostly done). No edge live.
**What comes before an M5 spike (`research/spike_pre.py`, gold 11 months broker, 1,551 spikes = 7.2/day, base 2.5% of M5 bars start one):**
time (Tehran) 03:30 / 04:30 / 09:00 ≈ 2.5× base, 15:30–16:00 (US data) 1.6–1.8×; previous hour's range / ATR in the
tightest fifth 1.44× (widest 0.8×); low ATR vs the day 1.17×; the start bar breaks the 2-hour range in 37% of spikes
(vs 21% of all bars). After the spike ends, the next 30 min go AGAINST it 59% (median −0.4 ATR). Even the best signs
give only ~3.6% vs 2.5% → a spike cannot be predicted well; tightness + session open is the only clear hint.

## OTE M15 on FX (25 Dec, user: "does it work on yen / euro / pound, e.g. this week?") — TradingView, no broker data
Same bot rules (`ote_alerts.today_trades`), exits on M5 for 4 weeks (30 Nov → 25 Dec), on M1 for this week. Spread
assumed EUR 0.5 / GBP 1.0 / JPY 0.8 pip (median stops 2.9 / 5 / 4 pips → spread ≈ 0.17 / 0.2 / 0.2 R a trade).
| pair | entries | 1:1 | 1:2 | 1:3 | 1:1 after spread |
| EURUSD | 102 | +28R | +7R | +11R | +11R |
| GBPUSD | 82 | +18R | +14R | +6R | −3R |
| USDJPY | 85 | +17R | +20R | +11R | +2R (1:2 +5R) |
This week alone (M1): EUR 21 / +11R, GBP 20 / +4R, JPY 16 / +6R at 1:1. Positive before costs on all three, but the
stops are tiny so the spread eats most of it → ≈ 0 after spread except EURUSD 1:1. Only 4 weeks. Fix found: scan
rounded prices to 2 decimals (all FX trades had stop 0) → now 6 decimals (gold / indices unchanged).
User 25 Dec: real spread on these is 4–5 pipettes (0.4–0.5 pip). Recomputed (same 4 weeks, 4p / 5p): EURUSD 1:1 +15 / +11R,
1:2 −6 / −10R, 1:3 −2 / −6R; GBPUSD 1:1 +9 / +7R, 1:2 +5 / +3R, 1:3 −3 / −5R; USDJPY 1:1 +9 / +7R, 1:2 +12 / +10R,
1:3 +3 / +1R. → 1:1 stays positive on all three (JPY best at 1:2); 1:3 ≈ 0. Still only 4 weeks.

## OTE on M5 signals vs M15 (25 Dec, user: "what if we run the same signal system on 5 minutes?")
`today_trades(..., tf=5)`, this week only (21–25 Dec, TradingView, M1 exits, every signal, spread gold 0.2, FX 5p,
indices 0). 1:1 / 1:2 / 1:3 after spread:
| sym | M15 entries · R | M5 entries · R |
| gold | 17 · +2 / −3 / +2 | 51 · −5 / −10 / −11 |
| Dow | 13 · +9 / +14 / +7 | 52 · +8 / +20 / +20 |
| Nasdaq | 12 · 0 / −6 / −4 | 32 · −2 / +4 / +13 |
| EURUSD | 20 · +6 / +1 / +5 | 63 · −12 / −13 / −15 |
| GBPUSD | 19 · +1 / +6 / +3 | 47 · −1 / +6 / +3 |
| USDJPY | 16 · +4 / +9 / +2 | 64 · −11 / −9 / −9 |
M5 = ~3× the signals, half the stop, lower win rate; worse on gold / EUR / JPY this week, better on Dow (and Nasdaq at
1:3). Gold 11 months (broker, earlier): M5 +134R on 2,391 vs M15 +127R on 815 → M5 per trade about half of M15.
