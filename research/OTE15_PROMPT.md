# OTE trading system: full specification (prompt for another AI or a programmer)
Version 25 Dec 2026. These are the only rules that stayed profitable in every test so far. Read every rule exactly. Do
not add filters or change parameters unless asked. All decisions use CLOSED candles only (no look-ahead).

## 0. Summary
| part | symbol | signal TF | entry | stop | target |
|---|---|---|---|---|---|
| A (core) | XAUUSD, US30 (Dow Jones), NAS100 (Nasdaq) | M15 | limit at 70.5% of the leg | beyond the leg extreme | gold 1:1, Dow / Nasdaq 1:2 |
| C (extra, optional) | same three | M5 | same | same | same |

Part C is taken only when the trade is in the direction of the M15 trend (section 4). Every signal is taken. Several
positions may be open at the same time (hedging account). Risk is 0.5% of the balance per trade. No trades in the
"Off" session.

## 1. Data and units
- Pipette (minimum step used in the rules): XAUUSD 0.01, US30 0.1, NAS100 0.1.
- Candles: signal TF (M15, or M5 for part C). Fills and exits are checked on M1 candles, or on M5 when M1 is not
  available.
- Time: candle index = candle open time (UTC). A candle is "known" when it has closed.
- The session (DST-aware, by the time of the candle) is one of:
  - Tokyo: 09:00–18:00 Tokyo time
  - London: 08:00–17:00 London time
  - New York: 08:00–17:00 New York time
  - Overlaps count as "in session".
  - Outside all three = "Off": no new entries.

## 2. The OTE setup on one timeframe (bullish; bearish is the exact mirror)
1. **Swing high** (3-candle fractal): candle j with high[j] > high[j−1] and high[j] > high[j+1]. It is known after
   candle j+1 closes. Keep only the most recent one.
2. **MSS (market structure shift):** the first candle k whose CLOSE is above that swing high's high, and only if no
   bullish setup is already waiting. At that moment:
   - leg low L0 = the lowest low from candle j to candle k inclusive;
   - leg high H = high[k];
   - the swing high is used up (a new swing high must form before the next bullish MSS).
3. **While waiting**, after every newly closed candle m:
   - if low[m] < L0, cancel;
   - else if m − k > MAX_BARS (= 10), cancel;
   - else if low[m] ≤ E (the current entry level) and candle m is not in the Off session, it is FILLED (step 5);
   - else H = max(H, high[m]).
4. **Entry level:** E = H − 0.705 × (H − L0), a 70.5% retracement of the leg. It is a BUY LIMIT that moves up when H
   grows.
5. **Fill:** price reaches E (live: any M1 price ≤ E after the last closed signal candle). Entry price = E. Only one
   waiting setup per side per symbol at a time.
6. **Stop:** SL = L0 − 1 pipette. Risk R = E − SL.
7. **Target:** TP = E + RR × R, with RR = 1 for gold and RR = 2 for Dow and Nasdaq.
8. **Exit:** the first of SL or TP, checked on M1 candles after the fill. A candle that touches both counts as SL. In
   the fill candle itself only SL counts.
9. **Bearish:** mirror everything. Use a swing low, a close below it, the leg high as the stop side, a SELL LIMIT at
   E = Lmin + 0.705 × (H0 − Lmin), SL = leg high + 1 pipette, and the TP below.

## 3. Part A: M15 signals
Apply section 2 to M15 candles for each symbol. This is the core, the same as the 🎯 OTE signals in the Telegram bot
(`bot/ote_alerts.py`, `scan`).

## 4. Part C: M5 signals, only with the M15 trend
Apply section 2 to M5 candles. Take a filled M5 trade only if its side equals the **M15 trend side**, read from the
last M15 candle closed at the fill time. The M15 trend side comes from the user's structure engine, run on M15
candles (port of `research/ote_4weeks.py` `m15_struct`):
```
coordinates: for side +1 use (high, low, close); for side −1 use (−low, −high, −close)
side = +1, pos = index of the lowest low of the first 20 candles, guard = 0
loop while pos < n − 5:
    h, l, c = coordinates(side)
    last = None, cmp = pos, phase = "main", ext = None, b = None, flip = None
    for i in pos+1 … n−1:
        if i > guard and last is None and c[i] < l[pos]: flip = i; break      # closed below the trend start
        if i > guard and last is not None and l[i] < l[last]: b = i; break    # last pullback low taken → correction
        if h[i] <= h[cmp] and l[i] >= l[cmp]: cmp = i; continue               # inside bar
        if phase == "main":
            if l[i] < l[cmp]: phase = "pb"; ext = i                           # pullback starts
        else:
            if l[i] < l[ext]: ext = i
            elif l[i] > l[cmp]: last = ext; phase = "main"                    # higher low = pullback end (inducement)
        cmp = i
    if flip: top = argmax h[pos..flip]; side = −side; pos = top; guard = flip; event(flip, side, "main"); continue
    if b is None: stop
    event(b, side, "corr")                                                    # correction of the same trend
    v0 = argmax h[pos..b]; lev = h[v0]
    for k in b … n−1:
        if c[k] > lev: event(k, side, "main"); pos = argmin l[v0..k]; guard = k; break    # trend goes on
        if c[k] < l[pos]: side = −side; event(k, side, "main"); pos = v0; guard = k; break # trend reversed
        if h[k] > lev: lev = h[k]                                             # valid high moved by a wick
    (if neither: stop)
trend side at candle k = the side of the last event at or before k (known at the close of k)
```

## 5. Money management
- Risk 0.5% of the current balance per trade (compounding). On a prop account use a fixed 0.5% of the initial
  balance.
- Every signal is taken, even when other trades are open (hedging account).

## 6. Results (backtests, before commission)
- **Gold, part A, 11 months broker M1 data (Jan–Nov 2026), with the broker's spread:**
  - All signals, 1:1: 965 trades, 62% win, +217R, 11 of 11 months positive. $1,000 at 0.5% → $2,925, max DD 4%.
  - Stricter version (fill only 10¢ past the level, one trade at a time): 571 trades, 63%, +135R, 11/11 months,
    max DD 8.4R.
- **Last 4 weeks (30 Nov – 24 Dec, TradingView, exits on M5, no spread):**

  | part | gold 1:1 | Dow 1:2 | Nasdaq 1:2 |
  |---|---|---|---|
  | A: M15 | 73 trades, +11R | 76 trades, +20R | 84 trades, +21R |
  | C: M5 with the M15 trend | 136 trades, +18R | 118 trades, +35R | 137 trades, +19R |

- **2 months (26 Oct – 24 Dec), part A only, one account** (gold 1:1 with 0.2 spread, Dow and Nasdaq 1:2):
  - 567 trades. $1,000 at 0.5% → $1,488, max DD ~6%; every week's closing balance was above the week before.
  - Dow + Nasdaq alone: 0.5% → $1,432, 1% → $2,009 (max DD 12%, 9 losses in a row, worst day −6R).

## 7. Tested and NOT better (do not re-propose without new evidence)
- **Stop:** fib 79% / 88.6% (tighter) or a wider stop beyond the leg low: worse.
- **Target:** on gold, 1R–3R, the leg high and the fib −27% / −62% extensions are all about the same total. 1:1 is
  the steadiest. 0.5R is worse.
- **Entry level:** 38.2 / 50 / 61.8% instead of 70.5%: worse.
- **Waiting longer (MAX_BARS 48 instead of 10):** worse.
- **Filters:** FVG inside the OTE zone, M15 structure filter on M15 OTE, daily bias, kill zones, ML filters: no help
  or worse.
- **Exits:** half at 1R + rest at break-even: about the same.
- **M5 signals without the trend filter:** weak on gold.
- **OTE on M1:** no edge.
- **Adding the sweep-reversal setup:** only +7% (too rare).

## 8. Caveats
- Parameters were chosen on 2026 data. Dow and Nasdaq have only 2 months of tests, and part C only 4 weeks.
- Limit fills and slippage are idealised. Commission is not included. Expect worse results live.
- Next step: 4–6 weeks of demo forward testing with exactly these rules.

## 9. Your task
[Write here what you want, e.g. "write this as an MT5 Expert Advisor", "check the logic for look-ahead", "test it on
2025 data".]
