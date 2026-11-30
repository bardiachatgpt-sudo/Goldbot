# Hypotheses (parked — use ONLY when the user says so)

Ideas drawn from backtest results, kept apart from the rules. Nothing here is coded. When the user asks for one,
first measure it (report lines, no rule change), then test as a rule against the current one.

## H1 · Win / loss sequence: "wait a little after a win" (17 Nov, from EURUSD M1)
Source: EURUSD M1 gap backtest, 16 Nov 16:30 → 17 Nov 13:33 Tehran (since NY open, M5 filter, legs 1–2,
numbering from the run that still had the setup 2 rule), 46 trades, 26 wins (57%).
Sequence by picture number (✅ win, ❌ loss):
```
 1 ❌  2 ✅  3 ❌  4 ❌  5 ✅  6 ✅  7 ❌  8 ✅  9 ❌ 10 ✅ 11 ✅ 12 ✅ 13 ✅ 14 ✅ 15 ❌ 16 ✅
17 ❌ 18 ✅ 19 ❌ 20 ✅ 21 ❌ 22 ✅ 23 ✅ 24 ❌ 25 ✅ 26 ✅ 27 ❌ 28 ✅ 29 ❌ 30 ❌ 31 ✅ 32 ❌
33 ❌ 34 ✅ 35 ✅ 36 ✅ 37 ❌ 38 ❌ 39 ✅ 40 ✅ 41 ❌ 42 ❌ 43 ✅ 44 ✅ 45 ❌ 46 ✅
```
| after … | cases | next trade won | win % |
|---|---|---|---|
| a win  | 25 | 11 | 44% |
| a loss | 20 | 15 | 75% |
| overall | 46 | 26 | 57% |

Three never came in a row as losses. 23 of 26 winners had M5 = TRADING RANGE.

Hypotheses:
- **H1a (user's):** after a win, wait before the next setup — in an M5 range a 1:1 win has used the room to the
  range edge, so the next setup right after has little room.
- **H1b:** after a loss, the next setup is stronger — the stopped gap was a failed breakout of the range; the next
  (often opposite) setup catches the move back into the range (Brooks: most range breakouts fail).
- **H1c:** what matters is time since the previous exit, not win/loss (e.g. #41–#42 both lost 8 min apart;
  #34–#36 all won with gaps between them).

Caution: one day, one pair, 46 trades — 44% vs 75% can be chance (plain alternation gives the same picture).
Losers' side and M5 state were not in the data, so same-side vs opposite could not be checked.

How to use when asked: add report lines only (win % after a win / after a loss; same side vs opposite to the
previous trade; time since previous exit < 5 / 5–15 / > 15 min), check on gold, USDJPY, EURUSD over several days and
on the 6-month broker CSVs. Only if it repeats, test a rule ("skip / wait N minutes after a win") against the
current one.

## H2 · USDJPY behaviour: why gap trades lose / win (17 Nov, from the user's broker data) — **USDJPY only**
Applies to **USDJPY** (yen) behaviour; not checked on gold or EURUSD — do not assume it holds there.
Source: `data/USDJPY_M1_…csv.gz`, Thu 15 Jan 2026 (server day), current bot rules (M5 filter with full 500-bar M5
history from 2 Jan, legs 1–2, no Off session, fixed 1:1). 30 trades, 17 wins, +4R (day numbers 1–30 = backtest
#304–#333). Tokyo 12/18 +6R, London 0/2, London+NY 2/6, NY 3/4. Spread 0.1 pip almost all day.

Plain numbers did NOT separate winners from losers that day: stop 5.5 vs 5.0 pips, place in the M5 box 77 vs 80
(0 = bottom, 100 = top), entry candle 4/5/6+ and minutes since the previous trade about the same. The M5 box was
45–65 pips tall vs stops of 2–5 pips, so the M5 filter rejected almost nothing (the 1:1 target was always inside).
What differed was the **M1 context** (read from pictures):

Losses:
- **H2a · tight M1 range:** gaps inside a small M1 range between nearby highs/lows are small breakouts that fail;
  buys and sells alternate and all lose (#9–#12 07:00–07:40, #20–#23 15:40–16:50 Tehran).
- **H2b · selling the low right after a climax:** a sell gap at the bottom right after a sharp spike down → the
  market reverses (#6 05:11, #19 12:57 after the big 12:44 bar; the afternoon then turned into a bull channel).
- **H2c · against the M1 trend:** sells during the afternoon M1 bull channel 158.35 → 158.88 lost (#21, #22, #24).
- **H2d · selling before the range top is reached:** #13 sold under the range top (158.63); price tagged the top,
  stopped it, and #14 then sold the top and won.

Wins:
- **H2e · sell at the top of the M5 range** (price tagged the edge and turned): #8, #14, #15, #17.
- **H2f · big swings inside the Tokyo range** with room for 1:1 (20–30-pip swings): #2–#5, #7.
- **H2g · with the M5 channel:** in the late M5 bear channel, sells won 4 of 5 (#26, #28–#30).

One day only. To use when the user asks: check the same patterns day by day on USDJPY; candidates to measure
later are an "M1 range width / recent swing size" measure (H2a, H2f), "bars since a climactic spike" (H2b), M1 trend
direction (H2c), and distance to the M5 edge in pips rather than as % of a huge box (H2d, H2e).
Pictures were made in the session scratchpad (overview: M1 candles + M5 box edges at each moment + numbered trades).

### H2 · day 2 — Fri 16 Jan 2026 (backtest #334–#367): 34 trades, 16 wins, −2R
Tokyo 9/13 +5R · Tokyo+London 1/4 −2R · London 2/7 −3R · London+NY 3/6 0R · NY 1/4 −2R. Plain numbers again did not
separate wins and losses (stop 4.7 vs 4.4 pips; entry candle not consistent with day 1).
- **H2c against the M1 trend — repeated strongly:** #4 (buy in the 04:30–05:00 fall), #8 and #11 (sells in the
  07:30–10:15 M1 bull channel), #13 (buy in the 10:20–11:10 fall), #25 and #26 (buys in the 16:00–18:00 fall): all 6
  lost. With-trend gaps in the same legs won (#9, #10, #12 buys in the bull channel).
- **H2a tight M1 range — repeated:** 11:00–14:30 choppy range 158.00–158.25 → #14–#22: 2 wins, 7 losses.
- **H2b climax — repeated, and its mirror:** fading a climax won: #3 sell after the 04:25 spike up, #5 buy after the
  06:10 spike down to 157.96, #27 buy after the 18:30 low, #28 sell after the 19:10 spike up. Trading in the climax
  direction at the extreme lost: #30 sell at the 20:15 low, #32–#33 buys late in the 21:30–22:30 rally.
- **New · H2h Tokyo vs London:** Tokyo was best both days (12/18, then 9/13); the London open part was weak both
  days (day 1 London + London/NY 2/8; day 2 Tokyo+London + London 3/11).

### H2 · day 3 — Mon 19 Jan 2026 (backtest #368–#406): 39 trades, 17 wins, −5R
Tokyo 4/12 −4R · Tokyo+London 2/2 +2R · London 5/9 +1R · London+NY 4/12 −4R · NY 2/4 0R.
- **H2c against the M1 trend — repeated a third time, strongest pattern:** #2 (buy in the 04:00–05:00 fall),
  #3–#4 (sells in the 05:00–06:15 rally), #16–#17 (buys in the 13:20–14:20 fall), #30–#34 (five sells in the
  18:50–20:00 rally): 10 losses out of 10.
- **H2a tight M1 range — repeated:** 06:30–08:30 chop 157.80–157.92 (#6–#8 lost), 09:30–10:20 (#10–#11 lost),
  17:00–18:10 chop 157.87–157.95 (#26–#28 lost).
- **H2b fade the climax — repeated:** #1 sell after the 03:45 spike up won; #18 and #29 buys at the bottom after a
  fall won.
- **H2h Tokyo best — NOT repeated:** Tokyo 4/12 this day (choppy ranges + against-trend gaps). Treat as unproven.
- Stops ≤ 2 pips: 4 wins / 10 losses this day, 29% over the 3 days — but over all Jan 15 → Jun 17 trades the
  ≤ 2-pip bucket wins 47%, same as every other bucket, so stop size alone is NOT the reason.

Summary after 3 days: the two patterns that repeated every day are **H2c (gap against the M1 trend loses)** and
**H2a (gaps inside a tight M1 range lose)**, plus **H2b (fading a climax wins)**. Session effects did not hold.

### H2 · day 4 — Tue 20 Jan 2026 (backtest #407–#438): 32 trades, 17 wins, +2R
Tokyo 10/16 +4R · London 2/3 +1R · London+NY 4/8 0R · NY 1/5 −3R (late NY spread 0.7–0.9 pip).
- **H2c against the M1 trend — repeated (4th day):** #5 (buy as the 05:30 fall began), #15–#16 (buys in the
  10:50–11:30 fall), #24 (sell in the 17:50–18:40 rally), #29 (sell in the 22:20–23:30 rally): all lost. With-trend
  gaps in the 08:00–09:45 rally (#9, #11, #12) and the 15:10–15:50 fall (#18) won.
- **H2b climax — repeated:** fading won: #3–#4 buys after the 04:25–04:40 drop, #13–#14 sells after the 10:00–10:40
  spike up, #27 sell after the 20:05 spike. Trading in the climax direction at the extreme lost: #2 sell at the
  04:41 low, #25 buy at the 18:59 top, #30 buy at the 23:45 top. One counter-example: #17 buy at 13:25 after the
  12:00–13:10 fall lost (price made one more low first).
- **H2a tight range — repeated:** #7–#8 in the 07:00–08:00 chop; #22–#23 sells at the bottom of the 16:20–17:10
  range (157.75–157.92) lost.
- Tokyo good again (10/16): Tokyo best on 3 of 4 days. Late NY (after ~22:30 Tehran) weak: 0/4 this day.

Summary after 4 days: **H2c** held every day with almost no exception; **H2b** (fade the climax / don't trade in its
direction at the extreme) held every day with one exception; **H2a** held every day.

### H2 · days 5–7 — Wed 21, Thu 22, Fri 23 Jan 2026 (backtest #439–#543)
| day | trades | wins | R | Tokyo | London part | NY part |
|---|---|---|---|---|---|---|
| Wed 21 | 35 | 19 | +3 | 10/13 +7 | T+L 0/3, L 3/4 | L+NY 1/7 −5, NY 5/8 +2 |
| Thu 22 | 32 | 14 | −4 | 8/17 −1 | T+L 1/3, L 1/3 | L+NY 4/7 +1, NY 0/2 |
| Fri 23 | 38 | 18 | −2 | 7/13 +1 | T+L 1/2, L 7/8 +6 | L+NY 3/10 −4, NY 0/5 −5 |
- **H2c against the M1 trend — held again on all three days, the strongest pattern:** Wed: #8 (sell in the
  06:35–07:00 rally), #11–#12 and #14 (buys in the 09:40–11:40 fall), #17, #22, #24 (sells in rallies) lost.
  Thu: a clean M1/M5 bull channel 05:10–10:40 — every sell inside it lost (#5, #8, #10, #14, #15) while the buys
  with it won (#6, #9, #12, #13, #16). Fri: the 19:50 → 01:00 crash 158.2 → 155.7 (~250 pips) — all five buys inside
  it lost (#34–#38), the sells with it won (#31, #32).
- **H2b climax — mostly held:** selling the low right after a sharp fall lost (Wed #15 11:45, #21 16:36; Thu #30–#32
  20:17–20:42 after the 18:40–20:00 fall; #32 stayed open overnight); buying right after the spike top lost
  (Wed #23 17:56). Fading won (Wed #4 05:14, #19–#20 at the 16:20 low, #33–#34 after the 23:00 spike). Counter-example:
  Wed #32 sold right after the 23:00 spike and lost before #33–#34 won.
- **New · H2i late trend:** after a long M1 channel, gaps in its direction near the top/end lose — Thu #17, #18,
  #20 (buys 11:20–12:23 as the 05:10–10:40 bull channel topped and rolled over), Thu #11 (buy at a spike top inside
  the channel).
- **H2a tight range — mixed this time:** Fri 03:40–10:00 Tokyo range only 158.45–158.75: 7 wins / 6 losses (not
  all losses); Fri 13:00–19:30 quiet range 158.0–158.3: about even. So a tight range is not always a loss — it seems
  to cost most when the gaps alternate direction every few minutes (chop), as on days 1–4.
- **Sessions:** Tokyo best on Wed only; Thu −1, Fri +1. London alone was good on Wed and Fri. The London+NY overlap
  and late NY were weak on all three days (L+NY −5, +1, −4; NY after ~22:30 Tehran usually losing, spread 0.7–1.2).
- **News / big moves:** Fri 11:10 a spike 159.2 → 157.4 in minutes, and the 19:50–01:00 crash: gaps against these
  moves were the worst losses of the week.

Summary after 7 days (15–23 Jan, 243 trades, 121 wins, −1R): H2c (against the M1 trend loses) held on every day and
is the clearest; H2b (don't trade in the climax direction at the extreme; fading it tends to win) held most days;
H2i (late in a long channel) new; H2a only when the range is choppy; session effects are not stable (London+NY
overlap weakest overall).

### H2 · week summary (15–23 Jan, my count from the pictures — approximate, not automated)
Losses (~122): against the M1 trend ≈ 40 (biggest); choppy tight M1 range with gaps alternating ≈ 30; in the climax
direction at the extreme (sell the low right after a sharp fall / buy the top right after a spike) ≈ 15; late in a
long channel ≈ 5; news spikes (23 Jan) — the worst single losses, mostly counted under "against the trend".
Wins (~121): with the M1 trend / M5 channel ≈ 25+; fading a climax (after a sharp move, in the turn direction) ≈ 17;
from the edge of a range (sell its top, buy its bottom) ≈ 12; the rest in normal swings with room for 1:1.

### H2 · week 2 — 26–30 Jan 2026 (backtest #544–#727): 184 trades, 89 wins (48%), −6R
| day | trades | wins | R | Tokyo | T+London | London | London+NY | NY |
|---|---|---|---|---|---|---|---|---|
| Mon 26 | 44 | 24 | +4 | 6/16 −4 | 1/1 | 6/12 0 | 5/7 +3 | 6/8 +4 |
| Tue 27 | 38 | 14 | −10 | 6/16 −4 | 1/3 | 2/6 −2 | 4/7 +1 | 1/6 −4 |
| Wed 28 | 33 | 18 | +3 | 5/11 −1 | 1/2 | 4/5 +3 | 4/8 0 | 4/7 +1 |
| Thu 29 | 29 | 17 | +5 | 8/15 +1 | 1/1 | 2/4 0 | 4/5 +3 | 2/4 0 |
| Fri 30 | 40 | 16 | −8 | 1/12 −10 | 3/3 | 3/7 −1 | 5/5 +5 | 4/13 −5 |
| week | 184 | 89 | −6 | 26/70 −18 | 7/10 +4 | 17/34 0 | 22/32 +12 | 17/38 −4 |
- **Sessions flipped vs week 1:** Tokyo was the worst this week (37%, −18R) and London+NY the best (+12R) — the
  opposite of week 1. Session is NOT a usable filter.
- **H2c against the M1 trend — held again every day** (e.g. Tue sells in the 06:15–08:30 rally, Tue buys after the
  13:20 crash, Thu buys in the 03:50 and 06:00–07:00 falls, Fri sell against the 04:00 rally, Mon buys in the
  16:40–19:00 fall). With-trend gaps in the Mon morning fall and afternoon rallies, Tue afternoon fall, Fri
  15:40–18:50 rally mostly won.
- **H2a choppy tight range — strongly held this week:** Mon 06:00–09:30 and 10:20–11:30 (≈9 losses), Fri the whole
  Tokyo session inside 153.75–154.00 (1 win in 12 — the worst block of the two weeks).
- **H2b climax — held mostly:** selling the low / buying the top right after a sharp move lost (Thu #2 04:06,
  Fri #34 22:25, Wed #23 19:12, Tue #19 12:04); fading after it often won (Mon #30, Wed #22, #27–#28, Thu #25 19:20).
- **News spikes again:** Tue 13:20 (154.5 → 153.3 in a minute), Wed 18:40 (152.9 → 153.7), Thu 19:10 crash; gaps
  against them lost.

Two weeks together (15–30 Jan): 427 trades, 210 wins, −7R. Stable patterns: **H2c** (every day), **H2a** when choppy,
**H2b** mostly, news spikes. Unstable: sessions, stop size, entry candle.

### H2 · week 3 — 2–6 Feb 2026 (backtest #728–#925): 198 trades, 96 wins, −6R
Mon +8 (24/40), Tue −6 (20/46), Wed +3 (14/25), Thu 0 (19/38), Fri −11 (19/49). Sessions: Tokyo 29/70 −12R,
London 23/38 +8R, London+NY 17/37 −3R, NY 21/40 +2R. Three weeks: 625 trades, −13R.

### H2 · first NUMERIC test of the patterns (17 Nov) — important correction
Features measured at entry from candles closed BEFORE the entry candle (no look-ahead): `tr30` = move of the last 30
M1 closes in the trade's direction / ATR(14) (+ = the trade goes the same way as the recent move, − = against it);
`er30` = efficiency ratio of the last 30 closes (chop ≈ 0); `mv10` = last 10-bar move in the trade direction / ATR;
`bigbar` = biggest range of the last 15 bars / 60-bar median range (news proxy).
In-sample 15 Jan–6 Feb (622 trades, 48.7%, −16R):
- `tr30 > 3` (trade in the direction of a big recent move — the "climax" case): 130 trades, 41.5%, **−22R**.
  `tr30 < −3` (trade against a big recent move — fading it): 110 trades, 59%, **+20R**.
- So the **eye-review "H2c: against the M1 trend loses" is NOT confirmed by numbers** — looking at the whole picture
  shows the trend AFTER the entry too (hindsight). Measured only with past candles, trading against the recent move
  did better, and with it worse — i.e. it is the climax rule H2b, not H2c.
- `er30` (chop) and `bigbar` (news proxy) showed no clean, monotonic effect.
Out-of-sample check of the ONE rule fixed in-sample ("skip if tr30 > 3"), 9 Feb–17 Jun (3,163 trades, 47.2%, −179R):
the skipped trades were again worse (45%, −68R) but the kept ones still lose (47.8%, −111R); fading (`tr30 < −3`) was
only 49% there. → The climax effect is real but small; no single filter found so far makes USDJPY M1 gaps profitable.

### Same numeric test on EURUSD (17 Nov) — current bot rules incl. no Off session, 2 Jan–17 Jun
3,967 trades, 45.8%, −331R (no costs). In-sample 15 Jan–6 Feb: 570 trades, 43.3%, −76R; out-of-sample 9 Feb–17 Jun:
3,083 trades, 46.6%, −211R. `tr30 > 3` (with a big recent move) 43% / 44% (−18R / −83R) — the same climax effect as
USDJPY, small. Fading (`tr30 < −3`) only 50% / 48%. `er30`, `bigbar`, `mv10`: every bucket under 50%. → On EURUSD M1
no bucket of any of these filters reaches 50%; the setup is worse than on USDJPY.

### Does the M5 filter help? (17 Nov, broker data 2 Jan–17 Jun, current rules, no Off)
All broker-data backtests above DO use the M5 structure filter (M5 built by resampling the broker M1; 500 M5 bars
closed at each entry). Same data without it:
| pair | with M5 filter | without M5 filter |
|---|---|---|
| USDJPY | 4,088 trades, 47.4%, −214R (1,795 gaps rejected by M5) | 4,342 trades, 48.1%, −162R |
| EURUSD | 3,967 trades, 45.8%, −331R (2,042 rejected by M5) | 4,359 trades, 47.2%, −243R |
→ The M5 filter (1:1 target must be inside the M5 box) makes results WORSE on both pairs over 5½ months.

### Filter search: can the losing situations be filtered out in advance? (17 Nov)
Base: broker data, current rules WITHOUT the M5 filter (it was worse), no Off. 18 features measured only from candles
closed before the entry: tr15/30/60 (move in trade direction / ATR), er15/30/60 (straightness), mv10, bigbar,
stop/ATR, gap height/ATR, candle-1 range/ATR, pos60 (place in the 60-bar range, 1 = good edge), room60 (room to the
60-bar extreme in R), ATR vs its 60-bar median, entry candle, leg, side, hour. Learned on 15 Jan–31 Mar, checked on
1 Apr–17 Jun (never used for choosing).
- USDJPY: train 2,169 trades 47.2% −123R; test 1,865 trades 49.2% −31R. The worst train buckets mostly did NOT stay
  bad (e.g. small candle 1: 41% train → 52% test). Held in both: tiny gap (gap ≤ 0.2 ATR) 44.5%/44.5%; big 60-bar
  move in the trade direction (tr60 > 2) 45.5%/45.5%; very straight last 30 bars (er30 > 0.29) 46%/45%. Best kept set
  (skip gap ≤ 0.58 ATR): test 756 trades, 49.6%, −6R — about break-even BEFORE spread/commission.
- EURUSD: train 46.9% −124R; test 48.2% −70R. Fairly consistent: entry on candle 4 (first candle after the gap)
  44%/47%. Best train rule (skip tr30 ≤ 2.4) → test 47.4%, −42R. No profitable subset.
→ With these measurable features, losing trades cannot be filtered out well enough: the best honest result is about
  50% at 1:1 (break-even before costs). The patterns seen by eye do not survive as rules. Next idea must change the
  setup itself (exit / target, entry, higher-timeframe direction), or another market (gold).

### Bigger target: 1.5R and 2R (17 Nov) — broker data 15 Jan–17 Jun, no M5 filter, no Off, stop unchanged
"After spread" = minus the broker spread at the entry candle (SPREAD column) / stop, per trade; commission not known.
| pair | target | trades | win % (break-even) | R | after spread | Jan–Mar | Apr–Jun |
|---|---|---|---|---|---|---|---|
| USDJPY | 1R | 4,034 | 48.1% (50%) | −154 | −419 | −123 | −31 |
| USDJPY | 1.5R | 3,204 | 38.0% (40%) | −159 | −369 | −121 | −38 |
| USDJPY | 2R | 2,493 | 33.6% (33.3%) | **+21** | −145 | −17 | +38 |
| EURUSD | 1R | 3,972 | 47.6% (50%) | −194 | −329 | −124 | −70 |
| EURUSD | 1.5R | 2,791 | 37.5% (40%) | −171 | −254 | −71 | −100 |
| EURUSD | 2R | 2,473 | 31.5% (33.3%) | −136 | −217 | −71 | −65 |
USDJPY 2R by month: Jan +39, Feb −51, Mar −5, Apr +53, May +14, Jun −29 (big swings). → 2R on USDJPY is about
break-even before costs (+21R over 2,493 trades ≈ +0.01R/trade) and clearly negative after spread. EURUSD negative at
every target. Changing the target alone does not create an edge.

### Only the first 90 minutes of each session (user's practice, 17 Nov)
The user takes these setups ONLY from each session open to 90 min after: Tokyo 09:00–10:30 Tokyo time, London
08:00–09:30 London time, New York 08:00–09:30 NY time (weekdays). Broker data 15 Jan–17 Jun, entries only inside
those windows, fixed 1:1:
| pair | M5 filter | trades | win | R | after spread | Jan–Mar | Apr–Jun |
|---|---|---|---|---|---|---|---|
| USDJPY | no | 1,118 | 47.9% | −48 | −111 | −33 | −15 |
| USDJPY | yes | 928 | 47.8% | −40 | −98 | −22 | −18 |
| EURUSD | no | 1,088 | 47.3% | −58 | −97 | −45 | −13 |
| EURUSD | yes | 863 | 45.3% | −81 | −119 | −88 | +7 |
By window (USDJPY no M5): Tokyo 48.1% −14, London 48.4% −12, NY 46.9% −22. (USDJPY with M5, London alone 51.7% +11 —
one bucket, likely chance.) → Same ~47–48% win rate as all day: fewer trades, so smaller totals, but the same
−0.04R per trade. The session-open window alone does not create an edge.
Full report with the bot's rules (M5 filter, legs 1–2, 1:1) + first-90-min windows, 15 Jan–17 Jun:
- USDJPY: 928 trades, 47.8%, −40R (after spread −98R), avg stop 5.3 pips. Months: Jan +14, Feb −18, Mar −18, Apr −10,
  May 0, Jun −8. Tokyo −23, London +11 (52%), NY −28. Buys −29, sells −11. Leg 1 −21, Leg 2 −19. $1,000 at 1% → $640
  (max DD 49%); at 2% → $373 (max DD 76%). Longest losing streak 7.
- EURUSD: 863 trades, 45.3%, −81R (after spread −119R), avg stop 3.6 pips. Months: Jan −23, Feb −43, Mar −22, Apr +3,
  May +11, Jun −7. Tokyo −36, London −29, NY −16. $1,000 at 1% → $426 (DD 64%); at 2% → $166 (DD 88%). Streak 9.

### Logistic regression on all trades (17 Nov) — EURUSD and USDJPY, broker data, no M5 filter, no Off
Same 19 past-only features (tr/er 15/30/60, mv10, bigbar, stop/ATR, gap/ATR, candle-1/ATR, pos60, room60, ATR vs
median, entry on candle 4, leg 2, sell, hour). Fitted on Jan–Mar, tested on Apr–Jun (L2-regularised, numpy IRLS).
- EURUSD (4,359 trades): AUC train 0.55, **test 0.52** (0.5 = coin flip). Taking only the trades the model likes best
  (threshold fixed on train): top 50% → 50.0% win, 0R; top 30% → 50.4%, +4R; top 10% → 52.5%, +8R (162 trades).
  Largest weights: tr15 + (a short recent move in the trade direction helps), bigbar −, ATR-above-normal +, mv10 −.
- USDJPY (4,340): AUC train 0.55, test 0.52. Top 50% → 50.7%, +13R; top 30% → 51.4%, +15R; top 10% → 52.0%, +8R.
  Largest weights: gap/ATR + (bigger gaps better), tr15 +, ATR-above-normal +, bigbar −, tr30 −.
→ The regression finds only a very weak signal: best out-of-sample ≈ 50–52% at 1:1, i.e. about +0.02–0.05R per trade
  before costs, which the spread (≈0.03–0.12R per trade) and commission eat. Consistent with the earlier tests.

### Ricci curvature / Poincaré-style topology features on EURUSD (17 Nov, user's idea)
From the 60 M1 closes before each entry (past only), numpy only (no scipy/TDA libraries in the session):
Forman–Ricci curvature (augmented, F(e)=4−deg(u)−deg(v)+3·triangles) of the natural visibility graph of the price
path (`ricci_vg`) and of a 5-NN graph of the 3-D delay embedding of returns (`ricci_knn`); 0-dim persistent homology of
the path (sublevel + superlevel): total persistence / range (`tp0`) and number of features living > 20% of the range
(`n_holes`). Same train Jan–Mar / test Apr–Jun, no M5 filter, no Off, 4,359 trades.
- Quintile buckets: none consistent (e.g. n_holes 6–8: 53.9% train → 48.9% test; tp0 top fifth 49.6% → 43.4%).
- Logistic regression with ONLY these 4: AUC train 0.52, **test 0.50** (coin flip); top-scored trades 47–49% in test.
- Added to the 19 earlier features: test AUC 0.513 (vs 0.52 without) — no improvement.
→ The Ricci / topology view of the last hour of price does not predict which gap trades win on EURUSD M1. (Its known
  use in finance is market-wide fragility across many assets over days/weeks, not single M1 entries.)

## Trend filter only (user's question, 19 Nov) — broker data, Jan–Jun 2026, no spread
Trend = sign of the M5 MACD(48,104,36) histogram at candle-3 close (forming M5 candle included, as in the live bot):
sells only when negative, buys only when positive. Legs 1–2, no Off session, fixed 1:1, rerun with the filter (not
post-hoc). Script: scratchpad `trendbt.py`.
| pair | variant | trades | win % | R | R / trade |
| USDJPY | M5 filter (current) | 4088 | 47.4 | −214 | −0.052 |
| USDJPY | M5 + trend | 2592 | 47.1 | −148 | −0.057 |
| USDJPY | no filter | 4342 | 48.1 | −162 | −0.037 |
| USDJPY | trend only | 3049 | 47.7 | −139 | −0.046 |
| EURUSD | M5 filter (current) | 3967 | 45.8 | −331 | −0.083 |
| EURUSD | M5 + trend | 2524 | 46.2 | −190 | −0.075 |
| EURUSD | no filter | 4359 | 47.2 | −243 | −0.056 |
| EURUSD | trend only | 3154 | 46.8 | −200 | −0.063 |
→ The trend filter removes ~30–35% of trades but the win rate does not move; the smaller total loss is only because
there are fewer trades. No edge from the trend filter on these two pairs. Gold not tested (no gold CSV yet).

### M5 sign × M1 sign of the same histogram (user's question, 19 Nov) — current rules (M5 filter), broker data
User's claim: "most losses come when the M5 histogram is negative and the M1 one positive". Share of all losses / win %:
| M5 | M1 | USDJPY trades | share of losses | win % | EURUSD trades | share of losses | win % |
| + | + | 1593 | 38.8% | 47.6 | 1137 | 28.5% | 46.1 |
| + | − | 849 | 20.2% | 48.8 | 673 | 16.7% | 46.8 |
| − | + | 630 | 15.8% | 46.2 | 846 | 21.4% | 45.7 |
| − | − | 1016 | 25.2% | 46.6 | 1311 | 33.5% | 45.2 |
→ Not true: the share of losses follows the number of trades; win % is 45–49% in every cell. Sells only with
M5 − / M1 +: USDJPY 47.2%, EURUSD 46.0% (not worse). Worst single cell: USDJPY sells with both negative 41.2% (388).
Script: scratchpad `xtab.py`.

### Both histograms in the trade's direction (user, 19 Nov): sell only if M5 AND M1 histogram < 0, buy only if both > 0
Rerun with the filter (broker data Jan–Jun, legs 1–2, no Off, 1:1, no spread). Script: scratchpad `bothbt.py`.
| pair | variant | trades | win % | R | R / trade | (no filter at all: R / trade) |
| USDJPY | + M5 structure filter | 1470 | 45.8 | −124 | −0.084 | −0.037 |
| USDJPY | without M5 filter | 1895 | 46.2 | −143 | −0.075 | |
| EURUSD | + M5 structure filter | 1375 | 46.9 | −85 | −0.062 | −0.056 |
| EURUSD | without M5 filter | 1927 | 47.1 | −111 | −0.058 | |
Sells/buys without M5 filter: USDJPY sells 730 44.5% −80, buys 1165 47.3% −63; EURUSD sells 1046 48.6% −30,
buys 881 45.4% −81. → No improvement (USDJPY slightly worse than no filter). Gold not tested (no gold CSV).

### + skip when the M5 histogram bar is the tallest of its wave (user, 19 Nov)
Both histograms in the trade's direction, no M5 structure filter, and NO trade if the M5 histogram value at candle-3
close (forming bar) is ≥ every closed M5 bar since the last zero cross ("tallest bar of this wave"). Script
`tallbt.py <sym> <path> wave`. Alternative "tallest of the last 100 M5 bars" in brackets.
| pair | trades | win % | R | R / trade | (without this rule: R / trade) |
| USDJPY | 1040 (1207) | 45.7 (45.7) | −90 (−103) | −0.087 | −0.075 |
| EURUSD | 1016 (1166) | 46.2 (46.2) | −78 (−88) | −0.077 | −0.058 |
→ Slightly WORSE per trade: the trades taken on the tallest bar were not the bad ones. No edge.

## Machine learning on the gap trades (user asked, 20 Nov)
Data: every closed gap trade, no filters (legs 1–2, no Off, 1:1, no spread), USDJPY + EURUSD broker data, 8,274
trades with 28 features known at candle-3 close (MACD-histogram value/sign on 1/5/15/60 min "at that moment" in ATR
units, tallest-bar flags, slopes, stop/ATR, gap and candle sizes/ATR, wait to entry, leg, volatility regime,
position in the last 60/300-min range, momentum 30/120 min, hour, weekday, session, pair). sklearn (pip worked).
Train Jan–Mar (4,459, 47.1% wins), test Apr–Jun (3,815, 48.7%); thresholds for "top 10/20%" taken from the TRAIN
scores. Scripts: scratchpad `mlfeat.py`, `mltrain.py`.
| model | AUC train | AUC test | test top 20%: n, win %, R | test top 10%: n, win %, R |
| logistic | 0.54 | 0.52 | 747, 50.9%, +13 | 364, 50.5%, +4 |
| boosting | 0.72 | 0.51 | 776, 49.9%, −2 | 378, 44.4%, −42 |
| random forest | 0.70 | 0.52 | 788, 51.0%, +16 | 382, 54.2%, +32 (JPY 55.6%, EUR 53.1%) |
Forest top 20% by month: Apr 52.7%, May 49.8%, Jun 49.1% (fading). Test AUC 0.51–0.52 = barely better than a coin.
Forest top 10% (+0.08R/trade before costs) is ~2 standard errors above the base rate but 3 models × 2 thresholds were
tried, and EURUSD spread alone ≈ 0.12R/trade → negative after costs. Boosting overfits badly. → No usable edge.
Top forest features (all small, 0.055–0.07): 15-min histogram, candle 1/2 size, 15-min slope, 60-min histogram,
5-min histogram, gap size, hour, 120-min momentum, stop/ATR.
Most recent month in the data = June 2026 (1–17 Jun, 858 trades, base 46.4%). Random forest top 20% / top 10%:
trained Jan–Mar → 171 trades 49.1% −3R / 90 trades 45.6% −8R (AUC 0.500); retrained Jan–May → 169 trades 46.2%
−13R / 87 trades 50.6% +1R (AUC 0.503). → In the latest month the model is a pure coin flip. Script `mljune.py`.

## MACD "momentum zone" (user's screenshot, 21 Nov) — MT5 MACD(48,104,36): bars = main, orange line = signal (SMA 36)
Sell only if at candle-3 close the signal line is ABOVE the bars and that state started while the bars were > 0
(A = whole zone); B = A + bars now < 0. Buy mirrored. On the M1 MACD and on the M5 MACD (forming bar included).
No M5 structure filter, legs 1–2, no Off, 1:1, no spread. Script `zonebt.py <sym> <path> <1|5> <A|B>`.
| variant | USDJPY all: n, win, R | Jan–Mar | Apr–Jun | EURUSD all: n, win, R | Jan–Mar | Apr–Jun |
| M1 A | 2204, 47.4%, −114 | 47.5%, −64 | 47.3%, −50 | 2297, 46.5%, −163 | 46.4%, −94 | 46.5%, −69 |
| M1 B | 918, 46.8%, −58 | 47.9%, −22 | 45.5%, −36 | 986, 46.5%, −70 | 45.1%, −54 | 48.1%, −16 |
| M5 A | 2124, 45.5%, −190 | 44.7%, −125 | 46.5%, −65 | 2159, 47.8%, −93 | 46.5%, −81 | 49.4%, −12 |
| M5 B | 892, 44.2%, −104 | 43.9%, −62 | 44.5%, −42 | 928, 48.4%, −30 | 46.5%, −36 | 50.7%, +6 |
→ No variant is positive on both pairs or both halves. Only EURUSD M5 B in Apr–Jun is slightly positive (+6R, 414
trades) while the same rule on USDJPY is the worst (44.2%; sells 40.5%). Not an edge. Gold not tested.

## GOLD broker data (XAUUSD M1, 2 Jan → 17 Nov 2026, received 21 Nov) — current bot rule
M5 structure filter, legs 1–2, no Off, fixed 1:1, no spread: **8,614 trades, 47.6%, −416R**. Every month negative
(Jan −39, Feb −55, Mar −63, Apr −22, May −20, Jun −24, Jul −10, Aug −62, Sep −55, Oct −33, Nov 1–17 −33).
Sells 4,306 49.2% −66 (Apr–Jun +34); buys 4,308 45.9% −350 (gold fell 4330 → 3854 over the year). Leg 1 −293,
Leg 2 −123; every session negative. Avg stop $5.01 (median $3.79); with spread $0.20 → −976R, $0.30 → −1,256R.
→ Same as USDJPY/EURUSD: no edge on gold M1 as defined.
Gold, other variants (no M5 structure filter): no filter 9,524 48.3% −316R; MACD zone M1 A 4,863 49.1% −89
(Jan–Mar −12, Apr–Jun −9, Jul–Nov −68); M1 B 1,947 49.1% −35 (−34 / +23 / −24); M5 A 4,983 47.2% −283;
M5 B 2,115 48.1% −79 (−50 / −34 / +5). Best = M1 zone (~49%, ≈ −0.02R/trade) but still negative before spread.
Gold, ALL legs, no MACD, 1:1 (user 21 Nov: "every gap you see"): with M5 structure filter (no Off) 9,921 47.7% −453R
(sells 49.0% −98, buys 46.4% −355; Jan–Mar −159, Apr–Jun −54, Jul–Nov −240; only June positive +7; by leg: L1 6,210
47.9% −258, L2 1,938 47.0% −118, L3 1,008 49.1% −18, L4+ 765 46.1% −59). Without structure filter: no Off 10,724
48.4% −338R; with Off 11,317 48.4% −369R. → no edge.
Gold, only WITH the M5 structure trend (user 21 Nov): sells only in a bear channel / spike ↓, buys only in a bull
channel / spike ↑, no trades in ranges; M5 target filter, all legs, no MACD, no Off, 1:1 (`chanbt.py`):
3,125 trades 47.2% −175R. Sells 1,412 50.1% +4R (≈ break-even before spread; gold fell all year), buys 1,713 44.8%
−179R. Every month negative (−2 … −25). Legs 1–4+ all negative. → no edge; the sell side only breaks even.

## SPIKE first-candle entry on gold M1 (user asked, 21 Nov) — FIRST POSITIVE OUT-OF-SAMPLE RESULT (needs confirmation)
Candidate = a closed M1 candle (not Off) with body ≥ 1.5 × avg body of the 20 before and close in the top/bottom 40%
of its range; entry at its close in its direction. Stop "f" = 1 pipette beyond the candle (full), "m" = its middle;
target 1R or 2R; first touch within 200 candles, a candle touching both = loss. Features: body/avg body (bm), close
location (clv), breakout (close beyond the high/low of the last 10/20 candles), volatility regime ATR20/ATR200
(comp), tick volume / avg 20 (vol), range/ATR20 (ra). Grid of 2,320 variants chosen on Jan–Jun, tested on Jul–Nov.
Scripts: scratchpad `spike.py`, `spike_grid.py`, `spike_check.py`.
- All 64,464 candidates: ≈ 0R before spread, −0.05R after → a big candle alone is nothing.
- Train-vs-test correlation of variant results 0.43 (not noise); 59% of variants positive in the test half.
- Best family = **full-candle stop, 2R target, bm ≥ 2–3, clv ≥ 0.6, close beyond the last 10 candles,
  ATR20/ATR200 ≥ 1.2 (already volatile), tick volume ≥ 1.5 × average**:
| rule | n | Jan–Jun R/trade (win) | Jul–Nov R/trade (win) | avg stop | spread cost |
| bm ≥ 2 | 460 | +0.14 (38%) | +0.25 (42%) | $7.38 | 0.02R |
| bm ≥ 3 | 302 | +0.17 (40%) | +0.38 (47%) | $9.03 | 0.02R |
| bm ≥ 2, no volatility filter | 2,314 | +0.08 (36%) | +0.12 (38%) | $5.05 | 0.03R |
  Months (bm ≥ 2): +10 +25 −17 +6 +3 +9 +12 +16 +15 +2 +5; buys better than sells. Non-overlapping (≥ 20 candles
  apart) still +0.18R/trade. Caveats: one market, 11 months, many variants tried, commission unknown, holding up to
  200 min. Next checks: same rule unchanged on USDJPY/EURUSD; realistic one-at-a-time backtest.
Money test (`spike_money.py`): one trade at a time, real spread from the file (buy at Ask, sell closed at Ask), 2R,
compounding, 2 Jan → 17 Nov: bm ≥ 2: 362 trades 38.1% → $1,000 → $1,522 at 1% (max DD 25.6%), $2,151 at 2% (DD 45%);
bm ≥ 3: 254 trades 41.7% → $1,733 at 1% (DD 11.5%), $2,847 at 2% (DD 22%). Jul–Nov only at 1%: $1,377 / $1,439.
Commission not included.

## Gold, Jan–Feb 2026, EA v1.30 rules (colour-free gaps, all legs, no filters, all hours, 1:1, one at a time)
Stop at the last M1 swing (user 22 Nov) vs stop beyond candle 1. Script: scratchpad `swingbt.py`.
| stop | trades | win % | R | after spread | avg / median stop | $1,000 at 1% (spread) |
| last swing | 1,512 | 49.4 | −18 | −47 | $10.70 / $6.77 | $577 |
| candle 1 | 3,207 | 47.4 | −167 | −263 | $7.19 / $4.64 | $61 |
Swing stop = candle 1 in 35% of trades (otherwise a swing before candle 1, so a bigger stop and fewer trades because
each trade lasts longer). Swing: sells 716 46.4% −52, buys 796 52.1% +34; Jan −11, Feb −7. Much better than the
candle-1 stop but still slightly negative; only two months.
Same test on all 11 months (2 Jan → 17 Nov, `swing11.py`): swing stop 9,346 trades 48.2% −328R (−588 after spread;
avg stop $7.39, median $5.13); candle-1 stop 16,531 trades 47.6% −807R (−1,436). Swing by month: −11 −6 −90 −75 −6 −6
−36 +24 −62 −40 −20 (only Aug positive). Buys −231 (the +34 of Jan–Feb did not hold), sells −97. $1,000 at 1% with
spread → $2. → The swing stop loses less than the candle-1 stop but the setup is still negative.

## Gold, only the first 90 min of New York (08:00–09:30 NY, entry candle inside), EA v1.60 rules (22 Nov)
Colour-free gaps, all legs, swing stop (equal lows = one swing), 1:1, 2 Jan → 17 Nov; a trigger outside the window
drops the gap (like the EA). Script `ny90.py`.
- One trade at a time: 1,113 trades 48.3% −37R (−59 after spread); sells −7, buys −30; months −15 +2 +2 −13 −5 +6 +2
  +12 −18 −3 −7; $1,000 at 1% with spread → $526.
- Every trade (many open): 3,171 trades 47.0% −193R (−267); every month negative; $1,000 at 1% → $59.
→ No edge in the first NY 90 minutes either.
+ "stop for the day after 2 winners" (user 22 Nov; NY 90 min, one at a time; `ny90w.py`): after 2 wins that day
769 trades 47.9% −33R (−49 spread), $1,000 at 1% → $590; after 2 wins IN A ROW 838 trades 48.7% −22R (−39), → $648.
Without the rule −37R (−59), $526. Slightly less loss, still negative; sells ≈ +2…+6R, buys −28…−35R.

## Kaufman Efficiency Ratio (ER) vs gap results (user, 30 Nov) — gold 2 Jan → 17 Nov, EA v1.70 rules
(colour-free gaps, all legs, swing stop, 1:1, one at a time, all hours; 9,316 trades, 48.2%, −0.037R/trade).
ER at candle-3 close = |net move| / sum of |bar-to-bar moves|: 5-min (20 bars, forming bar = candle-3 close),
1-min 20 and 60 bars. Script scratchpad `erbt.py`.
- ER 5-min buckets 0–0.1 … 0.5–0.7: win 47.7–49.7% everywhere, same in Jan–Jun and Jul–Nov → **ER does not separate
  good from bad gaps.** Only the extreme: ER5 > 0.7 (very straight 5-min move) → 138 trades 39.9% (41.1% / 37.5%).
- ER 1-min (20): > 0.5 → 1,217 trades ≈ 45.7% (both halves 45–47%); 0.3–0.4 best 49.9% but flips between halves.
- With/against the 5-min ER direction: no difference (47.5–49.2%).
→ ER is not a filter for this setup; the only stable hint = gaps right after a very straight run (climax) are worse.

## Range detector test — "ATR box" (user, 30 Nov; setup ignored) — gold M5 from the broker M1, 2 Jan → 17 Nov
Rule (past candles only, scratchpad `rangebox.py`): from each M5 candle walk back while (highest high − lowest low)
≤ 3 × ATR14; ≥ 12 candles (1 h); price visited the top 20% AND the bottom 20% of the box at least twice each;
ER of the closes inside ≤ 0.30. Result: 2,342 ranges, price in a range 15% of the time, median length 80 min,
median height $12.50. First close outside within 2 h, then within the next hour: **back inside (failed breakout)
71%** (1,621) vs held 29% (653); up and down alike. 6 random pictures looked right (tight 1–2 h ranges) but the
detector finds only small boxes (≤ 3 ATR): wider, older ranges the eye sees are cut. Not used anywhere yet.
Same ATR-box detector on M1 directly (`rangebox_m1.py`): 11,258 ranges, 14% of the time, median 16 min, median height
$5.35; failed breakouts (back inside within 12 min) 70% (7,930) vs held 30% (3,123).
M1 detector v2 (`range_m1_nice.py`, user 30 Nov "show the 1-min ranges more nicely"): min 15 candles, height ≥ 1 ATR,
neighbouring overlapping ranges merged → 5,036 ranges, median 19 min, $5.81; failed breakouts 67% (3,310) vs held 33%.
Pictures: 40-candle zoom, red/green dots = visits to the top/bottom zone, 50% line, "N min · $height · low–high",
arrow on the breakout candle (held / failed → back inside), the M5 range of that time as a faint grey box.
