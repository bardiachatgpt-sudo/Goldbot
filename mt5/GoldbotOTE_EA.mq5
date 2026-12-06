//+------------------------------------------------------------------+
//| GoldbotOTE_EA.mq5 — OTE 15 minutes, 1:1, fully automatic          |
//| Rules = the gold backtest (research/ote2.py, 4 Dec 2026):          |
//| * signal timeframe M15 (input), both sides                         |
//| * swing high = 3-candle fractal (middle high above both sides)     |
//| * bullish break (MSS) = a CLOSE above the last swing high           |
//| * leg low = lowest low from that swing high to the break candle    |
//| * leg high = highest high since the break (grows with new highs)   |
//| * BUY LIMIT at 70.5% retracement of the leg; moves up when the     |
//|   leg high grows (after each closed M15 candle)                     |
//| * cancelled if a closed M15 candle goes below the leg low or after |
//|   InpMaxBars M15 candles (10 since v1.10; was 48)                   |
//| * SL = leg low - 1 pipette, TP = 1:1 (InpRR)                        |
//| * sells: mirror                                                     |
//| Backtest on gold Jan-Nov 2026: ~18-20 trades/week, ~59% wins at    |
//| 1:1, +127..+161R after spread (strict / normal fill).              |
//+------------------------------------------------------------------+
#property copyright "Goldbot"
#property version   "1.10"
#include <Trade\Trade.mqh>

enum ENUM_HOURS { HOURS_ALL = 0,          // All hours
                  HOURS_SESSIONS = 1,     // Tokyo / London / New York (no Off) - as in the backtest
                  HOURS_CUSTOM = 3 };     // My own hours (Tehran time, see "Custom hours")
enum ENUM_SIDE  { SIDE_BOTH = 0,          // Buy and sell
                  SIDE_BUY = 1,           // Only BUY
                  SIDE_SELL = 2 };        // Only SELL

input ENUM_TIMEFRAMES InpTF       = PERIOD_M15;       // Signal timeframe (backtest: M15)
input double     InpRiskPct      = 1.0;               // Risk per trade (% of balance)
input double     InpRR           = 1.0;               // Reward : risk (1 = 1:1)
input double     InpOTE          = 0.705;             // Entry = this retracement of the leg (0.705 = 70.5%)
input int        InpMaxBars      = 10;                // Cancel the order after this many signal candles (v1.10: 10, was 48 — fast fills win more)
input ENUM_HOURS InpHours        = HOURS_SESSIONS;    // When orders may wait / fill
input string     InpCustomHours  = "10:30-12:30; 16:30-19:00"; // Custom hours, TEHRAN time
input ENUM_SIDE  InpSide         = SIDE_BOTH;         // Which side (also a chart button)
input bool       InpOneAtATime   = true;              // Only one open trade at a time (v1.10 default true, as in the best backtest)
input bool       InpShowHistory  = false;             // Show the account's old trades on the chart
input bool       InpDraw         = true;              // Draw legs, OTE levels and results
input int        InpServerMinusNY = 99;               // Server time minus New York (99 = auto-detect)
input double     InpPipette      = 0.0;               // Pipette (0 = auto: gold 0.01, else Point)
input long       InpMagic        = 20261204;          // Magic number
input int        InpDeviation    = 30;                // Max slippage (points) for a market entry
input color      InpColBuy       = clrDodgerBlue;     // Buy leg / level colour
input color      InpColSell      = clrCrimson;        // Sell leg / level colour
input color      InpColWin       = clrGreen;          // Result text: win
input color      InpColLoss      = clrRed;            // Result text: loss

CTrade trade;
int    gNY = 7; bool gUTC = false; int gUTCoff = 0;
double pp;
datetime lastBar = 0;
bool   gOn = true;
int    gSide = SIDE_BOTH;
long   gOldHistory = -1;
ENUM_HOURS Hours() { return InpHours; }

// state per side: 0 = buy, 1 = sell. All prices in "coordinates": buy = real price, sell = minus the price,
// so one piece of code handles both sides (a sell's "low" is the minus of the real high).
struct Side { bool armed; double L0, H; int bars; bool fhOk; double fhVal; datetime fhTime; ulong ticket; datetime armTime; };
Side st[2];
int    SgnOf(int s) { return s == 0 ? 1 : -1; }
//| Sessions (broker time zone found by DetectServerTime)              |
//+------------------------------------------------------------------+
int NthSunday(int year, int month, int nth)      // day of month of the nth Sunday (nth = -1: last)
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

bool USDst(datetime ny)               // US daylight saving time at this New York local time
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
   datetime ny = utc - 5 * 3600;                 // EST first, then correct for DST
   return USDst(ny + 3600) ? utc - 4 * 3600 : ny;
}

//+------------------------------------------------------------------+
//| Broker time zone: from the weekly market open in the history.     |
//| The week opens Sunday 17:00 New York (metals 18:00). If the       |
//| server hour of every weekly open - that NY hour is the same       |
//| number, server = NY + that number (most MT5 brokers: 7). If       |
//| instead server - UTC is constant, server = UTC + that number.     |
//+------------------------------------------------------------------+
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
      if(t[i] - t[i-1] < 36 * 3600) continue;    // first candle after a weekend
      MqlDateTime d; TimeToStruct(t[i], d);
      int k = ((d.hour - openNY) % 24 + 24) % 24;
      cntNY[k]++;
      // the same open as UTC: NY 17/18 + 4 (summer) or + 5 (winter); summer judged from the date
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

datetime ToUTC(datetime server)
{
   if(gUTC) return server - gUTCoff * 3600;
   datetime ny = server - gNY * 3600;
   MqlDateTime d; TimeToStruct(ny, d);
   bool dst;
   if(d.mon < 3 || d.mon > 11) dst = false;
   else if(d.mon > 3 && d.mon < 11) dst = true;
   else if(d.mon == 3) { int s = NthSunday(d.year, 3, 2); dst = (d.day > s) || (d.day == s && d.hour >= 2); }
   else { int s = NthSunday(d.year, 11, 1); dst = (d.day < s) || (d.day == s && d.hour < 2); }
   return ny + (dst ? 4 : 5) * 3600;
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

// minutes since the session's open in local time, or -1 if outside [open, close) / weekend
int SessionMinutes(datetime local, int openH, int closeH)
{
   MqlDateTime d; TimeToStruct(local, d);
   if(d.day_of_week == 0 || d.day_of_week == 6) return -1;
   if(d.hour < openH || d.hour >= closeH) return -1;
   return (d.hour - openH) * 60 + d.min;
}

// custom hours in Tehran time (UTC+3:30, no DST): "10:30-12:30; 16:30-19:00"; a window may cross midnight
bool CustomHoursOk(datetime server)
{
   MqlDateTime d; TimeToStruct(ToUTC(server) + 3 * 3600 + 30 * 60, d);
   int now = d.hour * 60 + d.min;
   string parts[];
   int k = StringSplit(InpCustomHours, ';', parts);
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
      if(a <= b ? (now >= a && now < b) : (now >= a || now < b)) return true;
   }
   return false;
}


bool HoursOk(datetime server)
{
   if(InpHours == HOURS_ALL) return true;
   if(InpHours == HOURS_CUSTOM) return CustomHoursOk(server);
   datetime utc = ToUTC(server);
   if(SessionMinutes(utc + 9 * 3600, 9, 18) >= 0) return true;                         // Tokyo
   if(SessionMinutes(utc + (UKSummer(utc) ? 3600 : 0), 8, 17) >= 0) return true;       // London
   if(SessionMinutes(ToNY(server), 8, 17) >= 0) return true;                           // New York
   return false;
}

bool SideOk(int s) { return gSide == SIDE_BOTH || (gSide == SIDE_BUY && s == 0) || (gSide == SIDE_SELL && s == 1); }

//+------------------------------------------------------------------+
//| buttons                                                           |
//+------------------------------------------------------------------+
#define BON "OTE_on_btn"
#define BSD "OTE_side_btn"
void Btn(string name, int x, int w, string text, color bg)
{
   if(MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_VISUAL_MODE)) return;
   if(ObjectFind(0, name) < 0) ObjectCreate(0, name, OBJ_BUTTON, 0, 0, 0);
   ObjectSetInteger(0, name, OBJPROP_CORNER, CORNER_LEFT_UPPER);
   ObjectSetInteger(0, name, OBJPROP_XDISTANCE, x);
   ObjectSetInteger(0, name, OBJPROP_YDISTANCE, 30);
   ObjectSetInteger(0, name, OBJPROP_XSIZE, w);
   ObjectSetInteger(0, name, OBJPROP_YSIZE, 24);
   ObjectSetString(0, name, OBJPROP_TEXT, text);
   ObjectSetInteger(0, name, OBJPROP_BGCOLOR, bg);
   ObjectSetInteger(0, name, OBJPROP_COLOR, clrBlack);
   ObjectSetInteger(0, name, OBJPROP_STATE, false);
}
void DrawButtons()
{
   Btn(BON, 10, 170, gOn ? "OTE: ON" : "OTE: OFF (paused)", gOn ? clrLightGreen : clrSalmon);
   Btn(BSD, 190, 190, gSide == SIDE_BUY ? "Side: only BUY" : (gSide == SIDE_SELL ? "Side: only SELL" : "Side: BUY and SELL"),
       gSide == SIDE_BUY ? clrLightSkyBlue : (gSide == SIDE_SELL ? clrLightPink : clrLightGray));
   ChartRedraw();
}

//+------------------------------------------------------------------+
//| orders                                                            |
//+------------------------------------------------------------------+
bool OwnPosition()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
      if(PositionGetTicket(i) > 0 && PositionGetInteger(POSITION_MAGIC) == InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol)
         return true;
   return false;
}

void DeleteOrder(int s)
{
   if(st[s].ticket != 0 && OrderSelect(st[s].ticket)) trade.OrderDelete(st[s].ticket);
   st[s].ticket = 0;
}

double LotFor(int s, double entry, double sl)
{
   double loss1;
   ENUM_ORDER_TYPE ot = s == 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   if(!OrderCalcProfit(ot, _Symbol, 1.0, entry, sl, loss1) || loss1 >= 0) return 0;
   double money = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPct / 100.0;
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double lots = MathFloor(money / -loss1 / step) * step;
   if(lots < vmin) return 0;
   return MathMin(lots, vmax);
}

// the order for side s at the current leg: buy/sell LIMIT at the OTE level (market order if price is already past it)
void PlaceOrder(int s)
{
   DeleteOrder(s);
   if(!gOn || !SideOk(s) || !st[s].armed) return;
   if(!HoursOk(TimeCurrent())) return;
   if(InpOneAtATime && OwnPosition()) return;
   int sg = SgnOf(s), dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double lvl = st[s].H - InpOTE * (st[s].H - st[s].L0);          // coordinates
   double slc = st[s].L0 - pp;
   double entry = NormalizeDouble(sg * lvl, dg), sl = NormalizeDouble(sg * slc, dg);
   double tp = NormalizeDouble(sg * (lvl + InpRR * (lvl - slc)), dg);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   string cmt = StringFormat("OTE %s %s", s == 0 ? "BUY" : "SELL", TimeToString(st[s].armTime, TIME_DATE | TIME_MINUTES));
   bool past = s == 0 ? ask <= entry : bid >= entry;
   if(past)                                                      // already at / beyond the level: enter now
   {
      double e = s == 0 ? ask : bid;
      if((s == 0 && e <= sl) || (s == 1 && e >= sl)) return;
      double lots = LotFor(s, e, sl); if(lots <= 0) { Print("lot too small, skipped"); return; }
      double t2 = NormalizeDouble(e + sg * InpRR * MathAbs(e - sl), dg);
      if(s == 0 ? trade.Buy(lots, _Symbol, 0, sl, t2, cmt) : trade.Sell(lots, _Symbol, 0, sl, t2, cmt))
      { st[s].armed = false; ArrowIn(s, e); }
      return;
   }
   double lots = LotFor(s, entry, sl); if(lots <= 0) { Print("lot too small, skipped"); return; }
   bool ok = s == 0 ? trade.BuyLimit(lots, entry, _Symbol, sl, tp, ORDER_TIME_GTC, 0, cmt)
                    : trade.SellLimit(lots, entry, _Symbol, sl, tp, ORDER_TIME_GTC, 0, cmt);
   if(ok) st[s].ticket = trade.ResultOrder();
   else Print("order failed: ", trade.ResultRetcode(), " ", trade.ResultComment());
   DrawLevel(s);
}

//+------------------------------------------------------------------+
//| drawing                                                           |
//+------------------------------------------------------------------+
void DrawLevel(int s)
{
   if(!InpDraw) return;
   int sg = SgnOf(s);
   string nm = s == 0 ? "OTE_lvl_buy" : "OTE_lvl_sell";
   double lvl = sg * (st[s].H - InpOTE * (st[s].H - st[s].L0));
   if(ObjectFind(0, nm) < 0) ObjectCreate(0, nm, OBJ_TREND, 0, st[s].armTime, lvl, TimeCurrent() + PeriodSeconds(InpTF) * 4, lvl);
   ObjectSetInteger(0, nm, OBJPROP_TIME, 0, st[s].armTime); ObjectSetDouble(0, nm, OBJPROP_PRICE, 0, lvl);
   ObjectSetInteger(0, nm, OBJPROP_TIME, 1, TimeCurrent() + PeriodSeconds(InpTF) * 4); ObjectSetDouble(0, nm, OBJPROP_PRICE, 1, lvl);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, s == 0 ? InpColBuy : InpColSell);
   ObjectSetInteger(0, nm, OBJPROP_STYLE, STYLE_DASH);
   ObjectSetString(0, nm, OBJPROP_TEXT, s == 0 ? "OTE buy" : "OTE sell");
   ObjectSetInteger(0, nm, OBJPROP_RAY_RIGHT, false);
}
void ClearLevel(int s) { ObjectDelete(0, s == 0 ? "OTE_lvl_buy" : "OTE_lvl_sell"); }
void ArrowIn(int s, double price)
{
   if(!InpDraw) return;
   string nm = "OTE_in_" + IntegerToString((long)TimeCurrent()) + (s == 0 ? "b" : "s");
   ObjectCreate(0, nm, s == 0 ? OBJ_ARROW_BUY : OBJ_ARROW_SELL, 0, TimeCurrent(), price);
   ClearLevel(s);
}

//+------------------------------------------------------------------+
//| one closed signal candle (shift 1) for side s                     |
//| live = false: only rebuild the state (at start-up)                |
//+------------------------------------------------------------------+
void OnClosedBar(int s, const MqlRates &r[], int i, bool live)
{
   // r[] is a series array: r[i] = the candle that just closed, r[i+1] before it, r[i+2] before that
   int sg = SgnOf(s);
   #define HI(k) (sg > 0 ? r[k].high : -r[k].low)
   #define LO(k) (sg > 0 ? r[k].low : -r[k].high)
   #define CL(k) (sg * r[k].close)
   // 1) the waiting leg
   if(st[s].armed)
   {
      st[s].bars++;
      if(LO(i) < st[s].L0 || st[s].bars > InpMaxBars)
      { st[s].armed = false; if(live) { DeleteOrder(s); ClearLevel(s); } }
      else
      {
         double nh = MathMax(st[s].H, HI(i));
         bool moved = nh != st[s].H; st[s].H = nh;
         if(live && (moved || st[s].ticket == 0)) PlaceOrder(s);   // follow the new leg high (and re-check hours)
      }
   }
   // 2) swing high = candle i+1 (needs candle i closed)
   if(HI(i + 1) > HI(i + 2) && HI(i + 1) > HI(i)) { st[s].fhOk = true; st[s].fhVal = HI(i + 1); st[s].fhTime = r[i + 1].time; }
   // 3) break of structure: close above the last swing high
   if(!st[s].armed && st[s].fhOk && CL(i) > st[s].fhVal)
   {
      double L0 = LO(i);
      for(int k = i; k < ArraySize(r) && r[k].time >= st[s].fhTime; k++) L0 = MathMin(L0, LO(k));
      st[s].armed = true; st[s].L0 = L0; st[s].H = HI(i); st[s].bars = 0; st[s].armTime = r[i].time; st[s].fhOk = false;
      if(live) PlaceOrder(s);
   }
   #undef HI
   #undef LO
   #undef CL
}

//+------------------------------------------------------------------+
int OnInit()
{
   pp = InpPipette;
   if(pp <= 0) pp = (StringFind(_Symbol, "XAU") >= 0 || StringFind(_Symbol, "GOLD") >= 0) ? 0.01 : _Point;
   gSide = InpSide;
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpDeviation);
   DetectServerTime();
   gOldHistory = ChartGetInteger(0, CHART_SHOW_TRADE_HISTORY);
   ChartSetInteger(0, CHART_SHOW_TRADE_HISTORY, InpShowHistory);
   // remove my old pending orders, then rebuild the state from the last 600 closed signal candles
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong t = OrderGetTicket(i);
      if(t > 0 && OrderGetInteger(ORDER_MAGIC) == InpMagic && OrderGetString(ORDER_SYMBOL) == _Symbol) trade.OrderDelete(t);
   }
   ZeroMemory(st);
   MqlRates r[]; ArraySetAsSeries(r, true);
   int n = CopyRates(_Symbol, InpTF, 0, 603, r);
   if(n > 10)
      for(int i = n - 3; i >= 1; i--) for(int s = 0; s < 2; s++) OnClosedBar(s, r, i, false);
   for(int s = 0; s < 2; s++) if(st[s].armed) PlaceOrder(s);
   lastBar = iTime(_Symbol, InpTF, 0);
   DrawButtons();
   PrintFormat("GoldbotOTE: %s, OTE %.1f%%, 1:%.1f, risk %.2f%%, hours %s", EnumToString(InpTF), InpOTE * 100, InpRR,
               InpRiskPct, EnumToString(InpHours));
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   ObjectDelete(0, BON); ObjectDelete(0, BSD); ClearLevel(0); ClearLevel(1);
   if(reason == REASON_REMOVE) for(int s = 0; s < 2; s++) DeleteOrder(s);   // removing the EA removes its waiting orders
   if(gOldHistory >= 0) ChartSetInteger(0, CHART_SHOW_TRADE_HISTORY, gOldHistory != 0);
}

void OnTick()
{
   datetime b = iTime(_Symbol, InpTF, 0);
   if(b == 0 || b == lastBar) return;
   lastBar = b;
   MqlRates r[]; ArraySetAsSeries(r, true);
   int n = CopyRates(_Symbol, InpTF, 0, 603, r);
   if(n < 10) return;
   for(int s = 0; s < 2; s++)
   {
      // a filled order: the leg is done
      if(st[s].ticket != 0 && !OrderSelect(st[s].ticket)) { st[s].ticket = 0; st[s].armed = false; ClearLevel(s); }
      OnClosedBar(s, r, 1, true);
      if(st[s].armed && st[s].ticket != 0 && !HoursOk(TimeCurrent())) DeleteOrder(s);   // outside my hours: no order
   }
}

// result text when a position closes
void OnTradeTransaction(const MqlTradeTransaction &tr, const MqlTradeRequest &rq, const MqlTradeResult &rs)
{
   if(tr.type != TRADE_TRANSACTION_DEAL_ADD || !InpDraw) return;
   if(!HistoryDealSelect(tr.deal)) return;
   if(HistoryDealGetInteger(tr.deal, DEAL_MAGIC) != InpMagic) return;
   if(HistoryDealGetInteger(tr.deal, DEAL_ENTRY) == DEAL_ENTRY_IN)
   { for(int s = 0; s < 2; s++) if(st[s].ticket == (ulong)HistoryDealGetInteger(tr.deal, DEAL_ORDER)) { st[s].ticket = 0; st[s].armed = false; ClearLevel(s); }
     ArrowIn(HistoryDealGetInteger(tr.deal, DEAL_TYPE) == DEAL_TYPE_BUY ? 0 : 1, HistoryDealGetDouble(tr.deal, DEAL_PRICE)); return; }
   if(HistoryDealGetInteger(tr.deal, DEAL_ENTRY) != DEAL_ENTRY_OUT) return;
   double p = HistoryDealGetDouble(tr.deal, DEAL_PROFIT) + HistoryDealGetDouble(tr.deal, DEAL_COMMISSION) + HistoryDealGetDouble(tr.deal, DEAL_SWAP);
   string nm = "OTE_res_" + IntegerToString((long)tr.deal);
   double price = HistoryDealGetDouble(tr.deal, DEAL_PRICE);
   ObjectCreate(0, nm, OBJ_TEXT, 0, (datetime)HistoryDealGetInteger(tr.deal, DEAL_TIME), price);
   ObjectSetString(0, nm, OBJPROP_TEXT, (p >= 0 ? "WIN " : "LOSS ") + DoubleToString(p, 2));
   ObjectSetInteger(0, nm, OBJPROP_COLOR, p >= 0 ? InpColWin : InpColLoss);
   ObjectSetInteger(0, nm, OBJPROP_FONTSIZE, 9);
}

void OnChartEvent(const int id, const long &lparam, const double &dparam, const string &sparam)
{
   if(id != CHARTEVENT_OBJECT_CLICK) return;
   if(sparam == BON)
   {
      gOn = !gOn;
      for(int s = 0; s < 2; s++) { if(!gOn) DeleteOrder(s); else if(st[s].armed) PlaceOrder(s); }
      PrintFormat("OTE trading %s", gOn ? "ON" : "OFF (waiting orders removed; open trades keep their SL/TP)");
   }
   if(sparam == BSD)
   {
      gSide = gSide == SIDE_BOTH ? SIDE_BUY : (gSide == SIDE_BUY ? SIDE_SELL : SIDE_BOTH);
      for(int s = 0; s < 2; s++) { if(!SideOk(s)) DeleteOrder(s); else if(st[s].armed && st[s].ticket == 0) PlaceOrder(s); }
   }
   DrawButtons();
}
