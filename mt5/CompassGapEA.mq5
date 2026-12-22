//+------------------------------------------------------------------+
//| CompassGapEA.mq5  ("Compass Gap", was GoldbotStructureEA)        |
//| The Telegram bot's 🧭 strategy as an Expert Advisor (user, 16 Dec: |
//| "the strategy that is in the bot now, exactly, as an expert").    |
//|                                                                  |
//| Structure (default M5, closed candles) = the user's engine        |
//| (port of bot/engine.py engine_state):                             |
//|  - trend start, B = extreme since the start (a wick moves it),    |
//|    A = the last swing (3-candle fractal against the trend) BEFORE |
//|    the latest extreme;                                            |
//|  - C = a structure candle CLOSES beyond A → WAIT;                 |
//|  - during the next structure candle a 1-min CLOSE back beyond A's |
//|    other side = fake breakout → back to the trend;                |
//|  - no fake → the trend FLIPS (start = old B) and the same rule    |
//|    runs mirrored; a close beyond the start = CHoCH (flip).        |
//|  Direction = BUY / SELL, WAIT only in the candle after C.         |
//| Trigger (default M1): every gap (find_gap, colours do not matter, |
//| chained gaps count too) whose side = the direction when candle 3  |
//| closes → entry when price goes 1 pipette beyond the previous      |
//| candle (buy: below its low, sell: above its high) within 30       |
//| candles; direction checked again at the entry; SL = nearest swing |
//| beyond the entry ± 1 pipette; TP = RR × risk from the entry level.|
//| Any chart / symbol: each chart has its OWN inputs (RR, hours ...). |
//| Hours: like the bot's defaults (every session except Off) or your |
//| own Tehran windows. Every signal is taken (hedging account).      |
//| v1.60: HIDDEN SL/TP (default ON): the order goes to the broker    |
//| WITHOUT SL and TP; the EA keeps the levels in the terminal and    |
//| closes the trade itself at market when price reaches them (buy:   |
//| Bid, sell: Ask, like a broker stop). MT5 must stay ON.            |
//| v2.00: ONE chart trades SEVERAL symbols (InpSymbols, like the    |
//| bot's settings): each symbol has its own structure, gaps, hours   |
//| and risk:reward (InpSymHours / InpSymRR).                         |
//| Not compiled in the cloud: send MetaEditor errors to fix them.    |
//+------------------------------------------------------------------+
#property copyright "Goldbot"
#property version   "2.00"
#property description "Compass Gap: structure direction + gap entries. Put it on ANY chart; every chart has its own risk:reward and hours."
#property strict

#include <Trade/Trade.mqh>

enum ENUM_HRS  { HRS_SESSIONS = 0,   // Every session except Off (the bot's default)
                 HRS_ALL = 1,        // All hours
                 HRS_CUSTOM = 2 };   // My hours (Tehran time, below)
enum ENUM_SIDES { SIDES_BOTH = 0,    // Buy and sell
                  SIDES_BUY = 1,     // Only BUY
                  SIDES_SELL = 2 };  // Only SELL

input group      "Symbols"
input string     InpSymbols      = "XAUUSD, US30";   // Symbols to trade from THIS chart (broker names, comma); empty = only this chart's symbol
input group      "Trade"
input double     InpRiskPct      = 1.0;              // Risk per trade (% of balance)
input double     InpRR           = 1.0;              // Reward : risk (1 = 1:1, 1.47 = 1:1.47)
input bool       InpEveryTrade   = true;             // Take EVERY signal (many open at once, like the bot); false = one at a time
input bool       InpSLAddSpread  = true;             // Stop = swing + 1 pipette + the spread at entry (TP stays; lot follows the wider stop)
input bool       InpHiddenSLTP   = true;             // HIDE SL/TP from the broker: the EA closes the trade itself at SL / TP (MT5 must stay on!)
input double     InpSafetyStop   = 0;                // Hidden mode: real broker stop N x the stop distance as a safety net (0 = none, nothing at the broker)
input ENUM_SIDES InpSide         = SIDES_BOTH;       // Which signals
input bool       InpConfirm      = false;            // CONFIRM mode at start (then the chart button decides): ask TAKE / SKIP for each gap
input bool       InpPush         = true;             // Confirm: also a push notification to my phone (MetaQuotes ID in MT5 options)
input bool       InpFakeM1       = true;             // After a fake breakout on the structure TF: wait until the 1-min structure turns the same way
input group      "Hours"
input ENUM_HRS   InpHours        = HRS_SESSIONS;     // Trading hours
input string     InpCustomHours  = "15:30-17:30";    // My hours, TEHRAN time ("HH:MM-HH:MM, HH:MM-HH:MM")
input group      "Per symbol (like the bot's settings; empty = use the values above)"
input string     InpSymHours     = "";               // Hours per symbol, Tehran: GOLD=11:00-12:30,16:30-18:30; DOW=18:00-23:59; EURUSD=all
input string     InpSymRR        = "";               // Risk:reward per symbol: GOLD=1; DOW=2; EURUSD=1.47
input group      "Timeframes"
input ENUM_TIMEFRAMES InpStructTF = PERIOD_M5;       // STRUCTURE timeframe (bot default M5)
input ENUM_TIMEFRAMES InpTrigTF   = PERIOD_M1;       // TRIGGER timeframe: gaps + entry (bot default M1)
input group      "Other"
input int        InpServerMinusNY = 99;              // Server time minus New York time (hours; 99 = auto-detect)
input double     InpPipette      = 0.0;              // Pipette (0 = auto: gold 0.01, Dow 0.1, else Point)
input bool       InpDraw         = false;            // Show the direction text and entry arrows on the chart (false = clean chart)
input bool       InpShowHistory  = false;            // Show the account's trade history on the chart (false = clean chart)
input long       InpMagic        = 20261216;         // Magic number
input int        InpDeviation    = 30;               // Max slippage (points)

#define MAX_WAIT     30      // candles after candle 3 for the entry (bot MAX_WAIT)
#define STRUCT_BARS  1000    // structure candles given to the engine (bot state_at: tail(1000))
#define M1_BARS      6000    // 1-min history used for the fake check (bot m1_history: max 6000)

CTrade trade;
double pp;
string gSym = "";                      // the symbol being processed now
int    gK = 0, gN = 0, gAskK = -1;     // its slot, number of symbols, slot of the TAKE/SKIP question
string sSym[];
double sPP[];
datetime sLastBar[], sLastStruct[], sT1[], sT3[];
bool   sPend[], sAppr[];
int    sSide[];
string sLine[];                        // chart comment line per symbol
int    gNY = 7; bool gUTC = false; int gUTCoff = 0;
datetime lastBar = 0, lastStructBar = 0;
int    tradeNo = 0;
long   gOldHistory = -1;               // the chart's own history setting, given back when the EA is removed

// waiting gap
bool     pend = false;
int      pSide = 0;
datetime pT1 = 0, pT3 = 0;
bool     pApproved = true;               // CONFIRM mode: did I press TAKE for this gap?
bool     gConfirm = false;               // CONFIRM mode on (chart button; never in the Strategy Tester)
#define CBTN "CGA_confirm"
#define ASKT "CGA_ask_text"
#define ASKY "CGA_ask_take"
#define ASKN "CGA_ask_skip"

void Load(int k)
{
   gK = k; gSym = sSym[k]; pp = sPP[k]; lastBar = sLastBar[k]; lastStructBar = sLastStruct[k];
   pend = sPend[k]; pSide = sSide[k]; pT1 = sT1[k]; pT3 = sT3[k]; pApproved = sAppr[k];
}
void Save()
{
   int k = gK;
   sLastBar[k] = lastBar; sLastStruct[k] = lastStructBar;
   sPend[k] = pend; sSide[k] = pSide; sT1[k] = pT1; sT3[k] = pT3; sAppr[k] = pApproved;
}
int Dg() { return (int)SymbolInfoInteger(gSym, SYMBOL_DIGITS); }

// engine
double eH[], eL[], eC[], eMx[], eMn[];
int    eSide = 1;
string gWhy = "";

ENUM_TIMEFRAMES STF() { return InpStructTF == PERIOD_CURRENT ? (ENUM_TIMEFRAMES)_Period : InpStructTF; }
ENUM_TIMEFRAMES TTF() { return InpTrigTF == PERIOD_CURRENT ? (ENUM_TIMEFRAMES)_Period : InpTrigTF; }
string TfName(ENUM_TIMEFRAMES tf) { string s = EnumToString(tf); StringReplace(s, "PERIOD_", ""); return s; }
string SideName(int s) { return s > 0 ? "BUY" : (s < 0 ? "SELL" : "WAIT"); }
double R8(double x) { return NormalizeDouble(x, 8); }
bool   SideOk(int s) { return InpSide == SIDES_BOTH || (InpSide == SIDES_BUY && s > 0) || (InpSide == SIDES_SELL && s < 0); }

//+------------------------------------------------------------------+
//| Time zones (same as GoldbotGapEA)                                 |
//+------------------------------------------------------------------+
int NthSunday(int year, int month, int nth)
{
   MqlDateTime d; d.year = year; d.mon = month; d.day = 1; d.hour = 0; d.min = 0; d.sec = 0;
   datetime t = StructToTime(d);
   MqlDateTime x; TimeToStruct(t, x);
   int first = 1 + (7 - x.day_of_week) % 7;
   if(nth > 0) return first + 7 * (nth - 1);
   int days = (month == 3 || month == 10) ? 31 : 30;
   int last = first;
   while(last + 7 <= days) last += 7;
   return last;
}

bool USDst(datetime ny)
{
   MqlDateTime d; TimeToStruct(ny, d);
   if(d.mon < 3 || d.mon > 11) return false;
   if(d.mon > 3 && d.mon < 11) return true;
   if(d.mon == 3) { int s = NthSunday(d.year, 3, 2); return (d.day > s) || (d.day == s && d.hour >= 2); }
   int s = NthSunday(d.year, 11, 1); return (d.day < s) || (d.day == s && d.hour < 2);
}

datetime ToNY(datetime server)
{
   if(!gUTC) return server - gNY * 3600;
   datetime utc = server - gUTCoff * 3600;
   datetime ny = utc - 5 * 3600;
   return USDst(ny + 3600) ? utc - 4 * 3600 : ny;
}

datetime ToUTC(datetime server)
{
   if(gUTC) return server - gUTCoff * 3600;
   datetime ny = server - gNY * 3600;
   return ny + (USDst(ny) ? 4 : 5) * 3600;
}

void DetectServerTime()
{
   if(InpServerMinusNY != 99) { gNY = InpServerMinusNY; gUTC = false;
                                PrintFormat("server time: New York + %d h (manual)", gNY); return; }
   datetime t[];
   int n = CopyTime(_Symbol, PERIOD_M1, 0, 200000, t);
   if(n < 1000) n = CopyTime(_Symbol, PERIOD_M5, 0, 50000, t);
   bool metal = StringFind(_Symbol, "XAU") >= 0 || StringFind(_Symbol, "XAG") >= 0 || StringFind(_Symbol, "GOLD") >= 0;
   int openNY = metal ? 18 : 17;
   int cntNY[24], cntUTC[24], samples = 0;
   ArrayInitialize(cntNY, 0); ArrayInitialize(cntUTC, 0);
   for(int i = 1; i < n; i++)
   {
      if(t[i] - t[i-1] < 36 * 3600) continue;
      MqlDateTime d; TimeToStruct(t[i], d);
      int k = ((d.hour - openNY) % 24 + 24) % 24;
      cntNY[k]++;
      datetime approxNY = t[i] - k * 3600;
      int utcOpen = openNY + (USDst(approxNY) ? 4 : 5);
      cntUTC[((d.hour - utcOpen) % 24 + 24) % 24]++;
      samples++;
   }
   if(samples < 4) { gNY = 7; gUTC = false; Print("server time: not enough weekends in the history, using New York + 7 h"); return; }
   int bNY = ArrayMaximum(cntNY), bUTC = ArrayMaximum(cntUTC);
   if(cntUTC[bUTC] > cntNY[bNY])
   { gUTC = true; gUTCoff = bUTC > 12 ? bUTC - 24 : bUTC;
     PrintFormat("server time: UTC %+d h (auto, %d weekends)", gUTCoff, samples); }
   else
   { gNY = bNY; gUTC = false; PrintFormat("server time: New York + %d h (auto, %d weekends)", gNY, samples); }
}

bool UKSummer(datetime utc)
{
   MqlDateTime d; TimeToStruct(utc, d);
   if(d.mon < 3 || d.mon > 10) return false;
   if(d.mon > 3 && d.mon < 10) return true;
   int s = NthSunday(d.year, d.mon, -1);
   if(d.mon == 3) return (d.day > s) || (d.day == s && d.hour >= 1);
   return (d.day < s) || (d.day == s && d.hour < 1);
}

bool InSession(datetime local, int openH, int closeH)
{
   MqlDateTime d; TimeToStruct(local, d);
   if(d.day_of_week == 0 || d.day_of_week == 6) return false;
   return d.hour >= openH && d.hour < closeH;
}

// bot config.session_of: Tokyo 9–18 Tokyo, London 8–17 London, NY 8–17 New York; outside all three = Off
bool NotOff(datetime server)
{
   datetime utc = ToUTC(server);
   return InSession(utc + 9 * 3600, 9, 18) || InSession(utc + (UKSummer(utc) ? 3600 : 0), 8, 17) ||
          InSession(ToNY(server), 8, 17);
}

// Tehran windows (UTC+3:30) "HH:MM-HH:MM, HH:MM-HH:MM" (',' or ';' between windows); a window may cross midnight
bool InWindows(datetime server, string list)
{
   MqlDateTime d; TimeToStruct(ToUTC(server) + 3 * 3600 + 30 * 60, d);
   int now = d.hour * 60 + d.min;
   StringReplace(list, ";", ",");
   string parts[];
   int k = StringSplit(list, ',', parts);
   for(int i = 0; i < k; i++)
   {
      string w = parts[i]; StringTrimLeft(w); StringTrimRight(w);
      string ab[];
      if(StringSplit(w, '-', ab) != 2) continue;
      StringTrimLeft(ab[0]); StringTrimRight(ab[0]); StringTrimLeft(ab[1]); StringTrimRight(ab[1]);
      string a1[], b1[];
      if(StringSplit(ab[0], ':', a1) != 2 || StringSplit(ab[1], ':', b1) != 2) continue;
      int a = (int)StringToInteger(a1[0]) * 60 + (int)StringToInteger(a1[1]);
      int b = (int)StringToInteger(b1[0]) * 60 + (int)StringToInteger(b1[1]);
      if(b == 23 * 60 + 59) b = 24 * 60;                          // "-23:59" = until midnight
      if(a <= b ? (now >= a && now < b) : (now >= a || now < b)) return true;
   }
   return false;
}

// does a per-symbol key ("GOLD", "DOW", "XAUUSD", "US30", "EURUSD" ...) mean this chart's symbol?
// Broker names differ (XAUUSDm, GOLD.r, US30.cash, DJ30 ...), so GOLD/XAU and DOW/US30/DJ/WS30 are the same.
bool KeyIsThisSymbol(string key)
{
   string s = gSym; StringToUpper(s);
   StringTrimLeft(key); StringTrimRight(key); StringToUpper(key);
   if(key == "") return false;
   bool gold = StringFind(s, "XAU") >= 0 || StringFind(s, "GOLD") >= 0;
   bool dow = StringFind(s, "US30") >= 0 || StringFind(s, "DJ") >= 0 || StringFind(s, "DOW") >= 0 || StringFind(s, "WS30") >= 0;
   if(key == "GOLD" || key == "XAU" || key == "XAUUSD") return gold;
   if(key == "DOW" || key == "US30" || key == "DJ30" || key == "DJI" || key == "WS30" || key == "DOWJONES") return dow;
   return StringFind(s, key) == 0;                               // e.g. EURUSD matches EURUSD, EURUSDm, EURUSD.r
}

// value for this symbol in "KEY=value; KEY=value" (empty if none)
string SymValue(string list)
{
   string items[];
   int k = StringSplit(list, ';', items);
   for(int i = 0; i < k; i++)
   {
      int eq = StringFind(items[i], "=");
      if(eq < 0) continue;
      if(!KeyIsThisSymbol(StringSubstr(items[i], 0, eq))) continue;
      string v = StringSubstr(items[i], eq + 1);
      StringTrimLeft(v); StringTrimRight(v);
      return v;
   }
   return "";
}

// risk:reward of this chart: the per-symbol list first, else the general input
double RR()
{
   string v = SymValue(InpSymRR);
   if(v != "") { StringReplace(v, "1:", ""); double x = StringToDouble(v); if(x > 0) return x; }
   return InpRR;
}

// hours text of this chart: per-symbol list first ("all" = every hour), else the general setting
string HoursText()
{
   string v = SymValue(InpSymHours);
   if(v != "") return v;
   return InpHours == HRS_ALL ? "all" : (InpHours == HRS_CUSTOM ? InpCustomHours : "sessions");
}

// bot Telegram.wants: own hours if given (they override the Off filter), else every session except Off;
// checked at the entry candle
bool HoursOk(datetime bar)
{
   string v = HoursText();
   string u = v; StringToUpper(u);
   if(u == "ALL") return true;
   if(u == "SESSIONS") return NotOff(bar);
   return InWindows(bar, v);
}

//+------------------------------------------------------------------+
//| The user's structure engine (exact port of bot/engine.py)         |
//| Everything in "uptrend coordinates": for a downtrend prices are   |
//| negated and highs / lows swap.                                    |
//+------------------------------------------------------------------+
double Hs(int i) { return eSide > 0 ? eH[i] : -eL[i]; }
double Ls(int i) { return eSide > 0 ? eL[i] : -eH[i]; }
double Cs(int i) { return eSide > 0 ? eC[i] : -eC[i]; }
double CFs(int i) { return eSide > 0 ? eMx[i] : -eMn[i]; }     // 1-min closes toward the "return" side

int ArgMaxH(int a, int b) { int k = a; for(int x = a + 1; x <= b; x++) if(Hs(x) > Hs(k)) k = x; return k; }
int ArgMinL(int a, int b) { int k = a; for(int x = a + 1; x <= b; x++) if(Ls(x) < Ls(k)) k = x; return k; }

// returns +1 BUY, -1 SELL, 0 WAIT, -99 = no state (too few candles)
int Engine(int n, bool hasPartial, double pMax, double pMin)
{
   if(n < 30) return -99;
   eSide = 1;
   int s = 0;
   for(int x = 1; x < 20; x++) if(eL[x] < eL[s]) s = x;          // argmin(l[:20])
   string mode = "trend";
   int A = -1, ic = -1, lastsw = -1;
   int b = s;
   for(int x = s + 1; x <= 20; x++) if(eH[x] > eH[b]) b = x;     // s + argmax(h[s:21])
   gWhy = "start";
   int i = s + 1;
   while(i < n)
   {
      if(Cs(i) < Ls(s))                                            // CHoCH: close beyond the trend start
      {
         int ns = ArgMaxH(s, i);
         eSide = -eSide;
         s = ns; mode = "trend"; A = -1; lastsw = -1;
         b = ArgMaxH(s, i);
         gWhy = "CHoCH";
         i++; continue;
      }
      int j = i - 1;
      bool swLo = j > 0 && Ls(j) < Ls(j - 1) && Ls(j) < Ls(i);
      if(mode == "trend")
      {
         if(A >= 0 && Cs(i) < Ls(A))                               // C: close beyond A → WAIT
         { mode = "wait"; ic = i; gWhy = "C closed beyond A"; i++; continue; }
         if(swLo && j > s) lastsw = j;
      }
      else
      {
         if(i == ic + 1 && CFs(i) > Hs(A))                         // fake breakout: a 1-min close back beyond A
         {
            A = ic; for(int x = ic + 1; x <= i; x++) if(Ls(x) < Ls(A)) A = x;
            mode = "trend"; gWhy = "fake breakout";
            i++; continue;
         }
         int ns = b;                                               // no fake → the trend flips
         eSide = -eSide;
         s = ns; mode = "trend";
         b = ArgMaxH(s, i);
         A = -1; lastsw = -1;
         for(int k = s + 1; k < i; k++)
            if(Ls(k) < Ls(k - 1) && Ls(k) < Ls(k + 1)) { if(k < b) A = k; lastsw = k; }
         gWhy = "no fake breakout";
         i++; continue;
      }
      if(Hs(i) > Hs(b))
      {
         b = i;                                                    // B = the extreme (a wick moves it)
         if(mode == "trend" && lastsw >= 0 && (A < 0 || lastsw > A)) A = lastsw;
      }
      i++;
   }
   if(mode == "wait" && ic == n - 1 && hasPartial)                  // candle after C still forming: its 1-min closes so far
   {
      double pc = eSide > 0 ? pMax : -pMin;
      if(pc > Hs(A)) { mode = "trend"; gWhy = "fake breakout (M1)"; }
   }
   return mode == "trend" ? eSide : 0;
}

// bot BiasGapWatch.state_at(m5, t): structure candles closed by t (last 1000) + the 1-min closes inside each of them
int BiasAt(datetime t)
{
   ENUM_TIMEFRAMES stf = STF();
   int P = PeriodSeconds(stf);
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int got = CopyRates(gSym, stf, 0, STRUCT_BARS + 5, r);
   if(got <= 0) return -99;
   int last = got - 1;
   while(last >= 0 && r[last].time + P > t) last--;               // only candles closed by t
   if(last < 0) return -99;
   int first = MathMax(0, last - STRUCT_BARS + 1);
   int n = last - first + 1;
   if(n < 50) return -99;
   ArrayResize(eH, n); ArrayResize(eL, n); ArrayResize(eC, n); ArrayResize(eMx, n); ArrayResize(eMn, n);
   for(int k = 0; k < n; k++)
   {
      eH[k] = r[first + k].high; eL[k] = r[first + k].low; eC[k] = r[first + k].close;
      eMx[k] = eC[k]; eMn[k] = eC[k];
   }
   bool seen[]; ArrayResize(seen, n); ArrayInitialize(seen, false);
   bool hasP = false; double pMax = 0, pMin = 0;
   MqlRates m[];
   ArraySetAsSeries(m, false);
   int gm = CopyRates(gSym, PERIOD_M1, 0, M1_BARS, m);
   datetime w0 = r[first].time, wEnd = r[last].time + P;
   int k = 0;
   for(int x = 0; x < gm; x++)
   {
      if(m[x].time + 60 > t || m[x].time < w0) continue;           // closed by t, inside the window
      if(m[x].time >= wEnd)                                         // the structure candle still forming
      {
         if(!hasP) { pMax = m[x].close; pMin = m[x].close; hasP = true; }
         else { pMax = MathMax(pMax, m[x].close); pMin = MathMin(pMin, m[x].close); }
         continue;
      }
      while(k + 1 < n && r[first + k + 1].time <= m[x].time) k++;
      if(m[x].time >= r[first + k].time + P) continue;              // gap in the structure data
      if(!seen[k]) { eMx[k] = m[x].close; eMn[k] = m[x].close; seen[k] = true; }
      else { eMx[k] = MathMax(eMx[k], m[x].close); eMn[k] = MathMin(eMn[k], m[x].close); }
   }
   return Engine(n, hasP, pMax, pMin);
}

// user, 16 Dec ("fractal"): after a FAKE BREAKOUT on the structure TF we still think that way, but the trades are
// taken only once the SAME engine run on the trigger candles (1 min) also points that way (e.g. M5 SELL after a fake
// breakout → wait for the 1-min downtrend: 1-min C without fake, or 1-min CHoCH). Last 1000 closed trigger candles;
// the fake check there uses the candle's own close (no smaller candles).
bool AfterFake(string why) { return StringFind(why, "fake breakout") == 0; }
int TrigBias(datetime t)
{
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int P = PeriodSeconds(TTF());
   int got = CopyRates(gSym, TTF(), 0, STRUCT_BARS + 5, r);
   if(got <= 0) return -99;
   int last = got - 1;
   while(last >= 0 && r[last].time + P > t) last--;               // closed by t
   if(last < 0) return -99;
   int first = MathMax(0, last - STRUCT_BARS + 1);
   int n = last - first + 1;
   if(n < 50) return -99;
   ArrayResize(eH, n); ArrayResize(eL, n); ArrayResize(eC, n); ArrayResize(eMx, n); ArrayResize(eMn, n);
   for(int k = 0; k < n; k++)
   {
      eH[k] = r[first + k].high; eL[k] = r[first + k].low; eC[k] = r[first + k].close;
      eMx[k] = eC[k]; eMn[k] = eC[k];
   }
   return Engine(n, false, 0, 0);
}
// 0 = ok; otherwise the 1-min side that blocks it. Keeps gWhy = the structure's reason.
int FakeBlock(int side, datetime t)
{
   if(!InpFakeM1 || !AfterFake(gWhy)) return 0;
   string keep = gWhy;
   int m = TrigBias(t);
   gWhy = keep;
   return m == side ? 0 : (m == 0 ? 2 : (m == -99 ? 3 : m));
}
string BlockText(int k) { return k == 2 ? "WAIT" : (k == 3 ? "unknown" : SideName(k)); }

//+------------------------------------------------------------------+
//| Gap (bot gap.find_gap, colours do not matter)                     |
//+------------------------------------------------------------------+
int FindGap(const double &o[], const double &h[], const double &l[], const double &c[], int i)
{
   if(i < 2) return 0;
   double bLo = MathMin(o[i-1], c[i-1]), bHi = MathMax(o[i-1], c[i-1]);
   if(l[i-2] > h[i] && MathMax(h[i], bLo) < MathMin(l[i-2], bHi)) return -1;
   if(h[i-2] < l[i] && MathMax(h[i-2], bLo) < MathMin(l[i], bHi)) return 1;
   return 0;
}

// bot _swing: from the candle 2 before the entry candle back, the nearest candle whose low is lower than both
// neighbours' lows (sell: high higher than both) and beyond the entry; SL = 1 pipette beyond it
double SwingSL(int side, double E)
{
   int n = 1000;
   double h[], l[];
   ArraySetAsSeries(h, true); ArraySetAsSeries(l, true);
   int gh = CopyHigh(gSym, TTF(), 0, n, h), gl = CopyLow(gSym, TTF(), 0, n, l);
   n = MathMin(gh, gl);
   for(int j = 2; j < n - 1; j++)
   {
      if(side > 0 && l[j] < l[j+1] && l[j] < l[j-1] && l[j] < E) return R8(l[j] - pp);
      if(side < 0 && h[j] > h[j+1] && h[j] > h[j-1] && h[j] > E) return R8(h[j] + pp);
   }
   return 0;
}

//--- hidden SL/TP (v1.60): levels kept in terminal global variables (never sent to the broker, survive a restart)
string HName(ulong tk, string k) { return "CGH_" + IntegerToString((long)tk) + "_" + k; }

void HideLines(ulong tk)
{
   ObjectDelete(0, "CGA_H" + IntegerToString((long)tk) + "_sl");
   ObjectDelete(0, "CGA_H" + IntegerToString((long)tk) + "_tp");
}

void DrawHidden(ulong tk, double sl, double tp)
{
   if(!InpDraw || !PositionSelectByTicket(tk) || PositionGetString(POSITION_SYMBOL) != _Symbol) return;
   string b = "CGA_H" + IntegerToString((long)tk) + "_";
   ObjectCreate(0, b + "sl", OBJ_HLINE, 0, 0, sl); ObjectSetInteger(0, b + "sl", OBJPROP_COLOR, clrRed);
   ObjectSetInteger(0, b + "sl", OBJPROP_STYLE, STYLE_DOT);
   ObjectCreate(0, b + "tp", OBJ_HLINE, 0, 0, tp); ObjectSetInteger(0, b + "tp", OBJPROP_COLOR, clrGreen);
   ObjectSetInteger(0, b + "tp", OBJPROP_STYLE, STYLE_DOT);
}

// every tick (and every second): close our positions whose hidden SL or TP is reached
void CheckHidden()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0 || PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      string ps = PositionGetString(POSITION_SYMBOL);
      int pd = (int)SymbolInfoInteger(ps, SYMBOL_DIGITS);
      if(!GlobalVariableCheck(HName(tk, "sl")) || !GlobalVariableCheck(HName(tk, "tp"))) continue;
      double sl = GlobalVariableGet(HName(tk, "sl")), tp = GlobalVariableGet(HName(tk, "tp"));
      bool buy = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
      double px = buy ? SymbolInfoDouble(ps, SYMBOL_BID) : SymbolInfoDouble(ps, SYMBOL_ASK);
      if(px <= 0) continue;
      string what = "";
      if(buy)  { if(px <= sl) what = "SL"; else if(px >= tp) what = "TP"; }
      else     { if(px >= sl) what = "SL"; else if(px <= tp) what = "TP"; }
      if(what == "") continue;
      if(trade.PositionClose(tk, InpDeviation))
      {
         PrintFormat("hidden %s reached: %s position #%I64u closed at %s (level %s)", what, ps, tk, DoubleToString(px, pd),
                     DoubleToString(what == "SL" ? sl : tp, pd));
         GlobalVariableDel(HName(tk, "sl")); GlobalVariableDel(HName(tk, "tp")); HideLines(tk);
      }
      else
         PrintFormat("hidden %s reached but closing #%I64u FAILED: %d %s (will retry)", what, tk, trade.ResultRetcode(), trade.ResultComment());
   }
}

// levels of positions that are no longer open are removed
void CleanHidden()
{
   for(int g = GlobalVariablesTotal() - 1; g >= 0; g--)
   {
      string nm = GlobalVariableName(g);
      if(StringFind(nm, "CGH_") != 0) continue;
      string rest = StringSubstr(nm, 4);
      int u = StringFind(rest, "_");
      if(u <= 0) continue;
      ulong tk = (ulong)StringToInteger(StringSubstr(rest, 0, u));
      if(!PositionSelectByTicket(tk)) GlobalVariableDel(nm);
      else if(PositionGetString(POSITION_SYMBOL) == _Symbol && StringFind(nm, "_sl") > 0)
         DrawHidden(tk, GlobalVariableGet(nm), GlobalVariableGet(HName(tk, "tp")));
   }
}

bool HasPosition()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t > 0 && PositionGetString(POSITION_SYMBOL) == gSym && PositionGetInteger(POSITION_MAGIC) == InpMagic)
         return true;
   }
   return false;
}

void ShowBias()
{
   if(!InpDraw) return;
   int b = BiasAt(TimeCurrent());
   string hrs = HoursText();
   sLine[gK] = StringFormat("%s · RR 1:%s · %s · structure %s: %s (%s) · gaps %s · %s", gSym,
                        DoubleToString(RR(), 2), hrs,
                        TfName(STF()), b == -99 ? "not enough candles" : SideName(b), gWhy, TfName(TTF()),
                        pend ? StringFormat("waiting %s gap %s", SideName(pSide), TimeToString(pT1, TIME_MINUTES)) : "no waiting gap");
   string all = "Compass Gap";
   for(int k = 0; k < gN; k++) all += "\n" + sLine[k];
   Comment(all);
}

//+------------------------------------------------------------------+
//| CONFIRM mode (user, 16 Dec): one small button switches it; while  |
//| it is on, every gap in the structure's direction asks TAKE / SKIP |
//| on the chart (+ alert / push), bottom-left; it disappears after   |
//| answer. The button's state is kept for this chart, so the        |
//| settings window is not needed again.                             |
//+------------------------------------------------------------------+
// user, 16 Dec: on every screen setting the buttons must not climb into the chart title / one-click panel or overlap
// each other → they sit in the BOTTOM-LEFT corner, sizes follow the screen DPI and every button is made wide enough
// for its own text (measured, not guessed).
double gUi = 1.0;
int Px(int v) { return (int)MathRound(v * gUi); }
#define UI_FONT  "Arial"
#define UI_SIZE  9
#define UI_GAP   6
int TextW(string text)
{
   TextSetFont(UI_FONT, -UI_SIZE * 10);              // tenths of a point → follows the Windows scaling like the chart text
   uint w = 0, h = 0;
   TextGetSize(text, w, h);
   return (int)w;
}
int BtnH()
{
   TextSetFont(UI_FONT, -UI_SIZE * 10);
   uint w = 0, h = 0;
   TextGetSize("Ag", w, h);
   return MathMax(Px(22), (int)h + Px(8));              // tall enough for the text on any scaling
}
int BtnW(string text, int minw) { return MathMax(Px(minw), TextW(text) + Px(20)); }
// x, y in PIXELS from the bottom-left corner of the chart (y = distance of the button's BOTTOM edge from the chart's bottom)
void UiButton(string name, int x, int yBottom, int w, int h, string text, color bg)
{
   if(ObjectFind(0, name) < 0) ObjectCreate(0, name, OBJ_BUTTON, 0, 0, 0);
   ObjectSetInteger(0, name, OBJPROP_CORNER, CORNER_LEFT_LOWER);
   ObjectSetInteger(0, name, OBJPROP_XDISTANCE, x);
   ObjectSetInteger(0, name, OBJPROP_YDISTANCE, yBottom + h);      // a button hangs down from this point
   ObjectSetInteger(0, name, OBJPROP_XSIZE, w);
   ObjectSetInteger(0, name, OBJPROP_YSIZE, h);
   ObjectSetString(0, name, OBJPROP_TEXT, text);
   ObjectSetString(0, name, OBJPROP_FONT, UI_FONT);
   ObjectSetInteger(0, name, OBJPROP_FONTSIZE, UI_SIZE);
   ObjectSetInteger(0, name, OBJPROP_BGCOLOR, bg);
   ObjectSetInteger(0, name, OBJPROP_COLOR, clrBlack);
   ObjectSetInteger(0, name, OBJPROP_BORDER_COLOR, clrDimGray);
   ObjectSetInteger(0, name, OBJPROP_STATE, false);
   ObjectSetInteger(0, name, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, name, OBJPROP_ZORDER, 10);
}
bool Live() { return !MQLInfoInteger(MQL_TESTER); }
string GvName(string k) { return "CGA_" + IntegerToString(ChartID()) + "_" + k; }
int Row(int r) { return Px(12) + r * (BtnH() + Px(UI_GAP)); }  // r = 0 bottom row, 1 the row above, ...
void DrawConfirmButton()
{
   if(!Live()) return;
   string t = gConfirm ? "Confirm: ON (ask me)" : "Confirm: OFF (auto)";
   UiButton(CBTN, Px(8), Row(0), BtnW("Confirm: OFF (auto)", 140), BtnH(), t, gConfirm ? clrGold : clrLightGray);
   ChartRedraw();
}
void HideAsk()
{
   if(ObjectFind(0, ASKT) < 0) return;
   ObjectDelete(0, ASKT); ObjectDelete(0, ASKY); ObjectDelete(0, ASKN);
   ChartRedraw();
}
void HideMine() { if(gAskK == gK) { HideAsk(); gAskK = -1; } }
void AskGap()
{
   if(gAskK >= 0 && gAskK != gK) PrintFormat("%s: the TAKE/SKIP question now shows %s (the earlier one was not answered)", sSym[gAskK], gSym);
   gAskK = gK;
   string msg = StringFormat("%s %s gap %s · take it?", gSym, SideName(pSide),
                             TimeToString(pT3 + PeriodSeconds(TTF()), TIME_MINUTES));
   int wb = BtnW("TAKE", 80);
   UiButton(ASKY, Px(8), Row(1), wb, BtnH(), "TAKE", clrLimeGreen);                 // row above the Confirm button
   UiButton(ASKN, Px(8) + wb + Px(UI_GAP), Row(1), wb, BtnH(), "SKIP", clrSalmon);
   if(ObjectFind(0, ASKT) < 0) ObjectCreate(0, ASKT, OBJ_LABEL, 0, 0, 0);
   ObjectSetInteger(0, ASKT, OBJPROP_CORNER, CORNER_LEFT_LOWER);
   ObjectSetInteger(0, ASKT, OBJPROP_ANCHOR, ANCHOR_LEFT_LOWER);                    // text sits ON this line
   ObjectSetInteger(0, ASKT, OBJPROP_XDISTANCE, Px(8));
   ObjectSetInteger(0, ASKT, OBJPROP_YDISTANCE, Row(2));
   ObjectSetString(0, ASKT, OBJPROP_TEXT, msg);
   ObjectSetString(0, ASKT, OBJPROP_FONT, UI_FONT);
   ObjectSetInteger(0, ASKT, OBJPROP_FONTSIZE, UI_SIZE + 1);
   ObjectSetInteger(0, ASKT, OBJPROP_COLOR, pSide < 0 ? clrCrimson : clrSeaGreen);
   ObjectSetInteger(0, ASKT, OBJPROP_SELECTABLE, false);
   ChartRedraw();
   Alert(msg);
   if(InpPush) SendNotification(msg);
}
bool Pressed(string name) { return ObjectFind(0, name) >= 0 && ObjectGetInteger(0, name, OBJPROP_STATE) != 0; }
void HandleClick(string name)
{
   if((name == ASKY || name == ASKN) && gAskK >= 0)
   {
      Load(gAskK);
      if(name == ASKY && pend) { pApproved = true; PrintFormat("%s gap accepted: waiting for the entry", gSym); }
      if(name == ASKN && pend) { pend = false; PrintFormat("%s gap skipped by me", gSym); }
      Save(); HideAsk(); gAskK = -1;
   }
   else if(name == ASKY || name == ASKN) HideAsk();
   if(name == CBTN)
   {
      gConfirm = !gConfirm;
      if(!gConfirm) { for(int k = 0; k < gN; k++) sAppr[k] = true; HideAsk(); gAskK = -1; }
      else for(int k = 0; k < gN; k++) if(sPend[k]) { Load(k); pApproved = false; Save(); AskGap(); }
      GlobalVariableSet(GvName("confirm"), gConfirm);
      PrintFormat("entry: %s", gConfirm ? "CONFIRM each gap (TAKE / SKIP)" : "AUTO");
      DrawConfirmButton();
   }
}
// a click is handled once: from the click event, or from the pressed state if MT5 did not send the event
void PollButtons()
{
   string names[] = { CBTN, ASKY, ASKN };
   for(int i = 0; i < ArraySize(names); i++)
      if(Pressed(names[i])) { ObjectSetInteger(0, names[i], OBJPROP_STATE, false); HandleClick(names[i]); }
}
void OnChartEvent(const int id, const long &lparam, const double &dparam, const string &sparam)
{
   if(id != CHARTEVENT_OBJECT_CLICK || !Pressed(sparam)) return;
   ObjectSetInteger(0, sparam, OBJPROP_STATE, false);
   HandleClick(sparam);
}
void OnTimer() { Run(); }

//+------------------------------------------------------------------+
int OnInit()
{
   // symbols of this chart (user, 22 Dec: "choose the symbols in the expert, give RR and hours like the bot, it takes them itself")
   string list = InpSymbols; StringReplace(list, ";", ",");
   string parts[]; int np = StringSplit(list, ',', parts);
   gN = 0;
   ArrayResize(sSym, 0);
   for(int i = 0; i < np; i++)
   {
      string x = parts[i]; StringTrimLeft(x); StringTrimRight(x);
      if(x == "") continue;
      if(!SymbolSelect(x, true)) { PrintFormat("WARNING: symbol %s not found at this broker (check the exact name in Market Watch) - skipped", x); continue; }
      bool dup = false; for(int k = 0; k < gN; k++) if(sSym[k] == x) dup = true;
      if(dup) continue;
      ArrayResize(sSym, gN + 1); sSym[gN] = x; gN++;
   }
   if(gN == 0) { ArrayResize(sSym, 1); sSym[0] = _Symbol; gN = 1; }
   ArrayResize(sPP, gN); ArrayResize(sLastBar, gN); ArrayResize(sLastStruct, gN); ArrayResize(sT1, gN); ArrayResize(sT3, gN);
   ArrayResize(sPend, gN); ArrayResize(sAppr, gN); ArrayResize(sSide, gN); ArrayResize(sLine, gN);
   for(int k = 0; k < gN; k++)
   {
      string s = sSym[k]; StringToUpper(s);
      double q = InpPipette;
      if(q <= 0)
      {
         if(StringFind(s, "XAU") >= 0 || StringFind(s, "GOLD") >= 0) q = 0.01;
         else if(StringFind(s, "US30") >= 0 || StringFind(s, "WS30") >= 0 || StringFind(s, "DJ") >= 0 || StringFind(s, "DOW") >= 0) q = 0.1;
         else q = SymbolInfoDouble(sSym[k], SYMBOL_POINT);
      }
      sPP[k] = q; sLastBar[k] = 0; sLastStruct[k] = 0; sT1[k] = 0; sT3[k] = 0;
      sPend[k] = false; sAppr[k] = true; sSide[k] = 0; sLine[k] = sSym[k];
   }
   if(gN > 1 && InpPipette > 0) Print("WARNING: one Pipette value is used for ALL symbols; set it to 0 (auto) when trading several symbols.");
   if(PeriodSeconds(STF()) <= PeriodSeconds(TTF()))
      Print("WARNING: the structure timeframe should be HIGHER than the trigger timeframe.");
   if(InpEveryTrade && AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
      Print("WARNING: 'every signal' needs a HEDGING account; on a netting account a new trade changes the open one.");
   DetectServerTime();
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpDeviation);
   // user, 16 Dec: a clean chart - no old trades, arrows or texts; only the open trade while it is open
   gOldHistory = ChartGetInteger(0, CHART_SHOW_TRADE_HISTORY);
   ChartSetInteger(0, CHART_SHOW_TRADE_HISTORY, InpShowHistory);
   ObjectsDeleteAll(0, "CGA_");
   ObjectsDeleteAll(0, "GBS_");
   gUi = MathMax(1.0, MathMin(3.0, TerminalInfoInteger(TERMINAL_SCREEN_DPI) / 96.0));
   // the button's state is kept for this chart; only a CHANGED "CONFIRM mode" input in the settings overrides it
   gConfirm = InpConfirm;
   if(Live() && GlobalVariableCheck(GvName("confirm")) && GlobalVariableCheck(GvName("confirm_in")) &&
      (GlobalVariableGet(GvName("confirm_in")) != 0) == InpConfirm)
      gConfirm = GlobalVariableGet(GvName("confirm")) != 0;
   if(!Live()) gConfirm = false;                       // nobody to ask in the Strategy Tester
   if(Live()) { GlobalVariableSet(GvName("confirm"), gConfirm); GlobalVariableSet(GvName("confirm_in"), InpConfirm); }
   DrawConfirmButton();
   EventSetTimer(1);                                     // the other symbols are checked every second (ticks only come from this chart)
   CleanHidden();
   if(InpHiddenSLTP) Print("HIDDEN SL/TP is ON: orders go to the broker without SL/TP; keep MT5 running, otherwise the trades have no stop.");
   PrintFormat("CompassGapEA: structure %s · gaps %s · %d symbol(s) from this chart", TfName(STF()), TfName(TTF()), gN);
   for(int k = 0; k < gN; k++)
   {
      Load(k);
      lastBar = iTime(gSym, TTF(), 0);                  // like the bot: start with the next closed candle
      PrintFormat("CompassGapEA %s: pipette %s · risk:reward 1:%s · hours (Tehran) %s", gSym, DoubleToString(pp, 5),
                  DoubleToString(RR(), 2), HoursText());
      ShowBias();
      Save();
   }
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   EventKillTimer();
   Comment("");
   ObjectsDeleteAll(0, "CGA_");
   if(gOldHistory >= 0) ChartSetInteger(0, CHART_SHOW_TRADE_HISTORY, gOldHistory != 0);
}

// a trigger candle has just closed: is it candle 3 of a gap in the structure's direction?
void OnNewBar()
{
   int n = 10;
   double o[], h[], l[], c[]; datetime t[];
   if(CopyOpen(gSym, TTF(), 1, n, o) != n || CopyHigh(gSym, TTF(), 1, n, h) != n ||
      CopyLow(gSym, TTF(), 1, n, l) != n || CopyClose(gSym, TTF(), 1, n, c) != n ||
      CopyTime(gSym, TTF(), 1, n, t) != n)
      return;
   int i = n - 1;
   int side = FindGap(o, h, l, c, i);
   if(side == 0) return;
   // chained gaps (3-4-5 right behind 1-2-3) count too (bot SKIP_CHAINS = False, user 15 Dec)
   int b = BiasAt(t[i] + PeriodSeconds(TTF()));
   if(b == -99 || b != side)                         // WAIT or the other side: ignored (the waiting gap stays)
   {
      PrintFormat("%s gap %s %s ignored: structure %s is %s", gSym, TimeToString(t[i-2], TIME_DATE | TIME_MINUTES), SideName(side),
                  TfName(STF()), b == -99 ? "unknown" : SideName(b));
      return;
   }
   int fb = FakeBlock(side, t[i] + PeriodSeconds(TTF()));
   if(fb != 0)
   {
      PrintFormat("%s gap %s %s ignored: %s fake breakout, %s structure still %s (waiting for it to turn %s)", gSym,
                  TimeToString(t[i-2], TIME_DATE | TIME_MINUTES), SideName(side), TfName(STF()), TfName(TTF()),
                  BlockText(fb), SideName(side));
      return;
   }
   pend = true; pSide = side; pT1 = t[i-2]; pT3 = t[i];
   pApproved = !gConfirm;
   if(gConfirm)
   {
      if(HoursOk(t[i] + PeriodSeconds(TTF())) && SideOk(side)) AskGap();   // outside my hours: not asked, never traded
      else HideMine();
   }
   PrintFormat("%s gap %s %s · waiting for the entry: price 1 pipette %s the previous candle (max %d candles)", gSym,
               TimeToString(pT1, TIME_DATE | TIME_MINUTES), SideName(side), side > 0 ? "BELOW the low of" : "ABOVE the high of", MAX_WAIT);
}

void OnTick() { Run(); }
bool gBusy = false;
void Run()
{
   if(gBusy) return;
   gBusy = true;
   PollButtons();
   CheckHidden();
   for(int k = 0; k < gN; k++) { Load(k); Process(); Save(); }
   gBusy = false;
}

void Process()
{
   datetime bar = iTime(gSym, TTF(), 0);
   if(bar == 0) return;                                 // no data for this symbol yet
   if(bar != lastBar) { lastBar = bar; OnNewBar(); }
   datetime sb = iTime(gSym, STF(), 0);
   if(sb != lastStructBar) { lastStructBar = sb; ShowBias(); }
   if(!pend) { HideMine(); return; }
   if(bar <= pT3) return;
   int since = iBarShift(gSym, TTF(), pT3, false);          // candles after candle 3 (the forming one = since)
   if(since > MAX_WAIT) { pend = false; HideMine(); PrintFormat("%s gap %s: no entry in %d candles, dropped", gSym, TimeToString(pT1, TIME_MINUTES), MAX_WAIT); return; }
   if(!pApproved) return;                                       // CONFIRM mode: waiting for my TAKE
   if(!InpEveryTrade && HasPosition()) return;

   double bid = SymbolInfoDouble(gSym, SYMBOL_BID), ask = SymbolInfoDouble(gSym, SYMBOL_ASK);
   double E = R8(pSide > 0 ? iLow(gSym, TTF(), 1) - pp : iHigh(gSym, TTF(), 1) + pp);
   bool hit = pSide > 0 ? (bid <= E) : (bid >= E);
   if(!hit) return;
   pend = false;                                                // the gap is used, whatever happens next (bot)
   int side = pSide;
   string why = "";
   int b = BiasAt(TimeCurrent());
   double sl = 0;
   int fb = b == side ? FakeBlock(side, TimeCurrent()) : 0;
   if(b != side) why = "structure is now " + (b == -99 ? "unknown" : SideName(b));
   else if(fb != 0) why = "after the fake breakout the " + TfName(TTF()) + " structure is " + BlockText(fb);
   else if(!HoursOk(bar)) why = "outside the hours";
   else if(!SideOk(side)) why = "side not wanted";
   else
   {
      sl = SwingSL(side, E);
      if(sl == 0) why = "no swing for the stop";
   }
   if(why != "") { PrintFormat("%s gap %s %s triggered but skipped: %s", gSym, TimeToString(pT1, TIME_MINUTES), SideName(side), why); return; }

   double risk = MathAbs(E - sl);
   double tp = R8(E + side * RR() * risk);                     // bot: TP from the entry level
   if(InpSLAddSpread) sl = R8(sl - side * (ask - bid));
   double entry = side > 0 ? ask : bid;
   if((side > 0 && (entry <= sl || entry >= tp)) || (side < 0 && (entry >= sl || entry <= tp)))
   { PrintFormat("%s gap %s: price %s already beyond SL/TP, skipped", gSym, TimeToString(pT1, TIME_MINUTES), DoubleToString(entry, Dg())); return; }

   double loss1;
   if(!OrderCalcProfit(side < 0 ? ORDER_TYPE_SELL : ORDER_TYPE_BUY, gSym, 1.0, entry, sl, loss1) || loss1 >= 0)
   { Print(gSym, " skipped: could not compute the lot (OrderCalcProfit failed)"); return; }
   double money = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPct / 100.0;
   double step = SymbolInfoDouble(gSym, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(gSym, SYMBOL_VOLUME_MIN), vmax = SymbolInfoDouble(gSym, SYMBOL_VOLUME_MAX);
   double lots = MathFloor(money / -loss1 / step) * step;
   if(lots < vmin) { Print(gSym, " lot below the minimum, skipped"); return; }
   lots = MathMin(lots, vmax);
   int digits = (int)SymbolInfoInteger(gSym, SYMBOL_DIGITS);
   sl = NormalizeDouble(sl, digits); tp = NormalizeDouble(tp, digits);
   string cmt = "";                                            // user, 16 Dec: nothing about the strategy on the order
   double bsl = sl, btp = tp;                                  // what the broker sees
   if(InpHiddenSLTP)
   {
      btp = 0;
      bsl = InpSafetyStop > 0 ? NormalizeDouble(entry - side * InpSafetyStop * MathAbs(entry - sl), digits) : 0;
   }
   bool ok = side < 0 ? trade.Sell(lots, gSym, 0, bsl, btp, cmt) : trade.Buy(lots, gSym, 0, bsl, btp, cmt);
   if(!ok) { Print(gSym, " order FAILED: ", trade.ResultRetcode(), " ", trade.ResultComment(), " (Algo Trading on? market open? lot ", DoubleToString(lots, 2), ")"); return; }
   if(InpHiddenSLTP)
   {
      ulong tk = 0;
      ulong deal = trade.ResultDeal();
      if(deal > 0 && HistoryDealSelect(deal)) tk = (ulong)HistoryDealGetInteger(deal, DEAL_POSITION_ID);
      if(tk == 0) tk = trade.ResultOrder();                    // MT5: position ticket = the order that opened it
      GlobalVariableSet(HName(tk, "sl"), sl);
      GlobalVariableSet(HName(tk, "tp"), tp);
      DrawHidden(tk, sl, tp);
   }
   PrintFormat("%s ENTRY %s %.2f lot · level %s · SL %s · TP %s%s (structure %s: %s)", gSym, SideName(side), lots,
               DoubleToString(E, Dg()), DoubleToString(sl, Dg()), DoubleToString(tp, Dg()),
               InpHiddenSLTP ? " HIDDEN (not sent to the broker)" : "", TfName(STF()), gWhy);
   tradeNo++;
   if(InpDraw && gSym == _Symbol)
   {
      string nm = "CGA_" + IntegerToString(tradeNo);
      ObjectCreate(0, nm, side < 0 ? OBJ_ARROW_SELL : OBJ_ARROW_BUY, 0, TimeCurrent(), entry);
      ObjectSetInteger(0, nm, OBJPROP_COLOR, side < 0 ? clrRed : clrBlue);
   }
   ShowBias();
}
//+------------------------------------------------------------------+
