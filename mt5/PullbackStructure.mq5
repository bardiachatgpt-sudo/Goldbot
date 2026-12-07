//+------------------------------------------------------------------+
//| PullbackStructure.mq5  ("Pullback Structure")                    |
//| The user's candle-by-candle market structure (Goldbot notes,     |
//| 3-6 Dec), drawn for SEVERAL timeframes at once on one chart:     |
//|  - MAIN phase: a candle whose low (wick counts) goes below the   |
//|    previous candle's low = pullback starts (dashed line).        |
//|    An inside bar does nothing; the next candle is compared with  |
//|    the inside bar (no mother bar).                               |
//|  - Pullback end = lowest low of the pullback, confirmed by a     |
//|    higher low = INDUCEMENT (orange dot, numbered 1, 2, 3 ... in  |
//|    each main phase).                                             |
//|  - The last inducement taken (a wick is enough) = "IDM" =        |
//|    CORRECTION. The highest high of the main phase becomes the    |
//|    VALID high (a wick above it moves it).                        |
//|  - BOS  = a candle BODY (close) above the valid high -> the trend|
//|    goes on; new main phase from the lowest low of the correction.|
//|  - CHoCH = a candle BODY (close) below the low where the trend   |
//|    started -> the trend has turned. Downtrend = mirror.          |
//| Every line / dot / text says its timeframe (e.g. "M15 IDM 3").   |
//| Buttons on the chart switch each timeframe on / off, so any      |
//| combination can be seen: M15 + M1, M15 + M5, M5 + M1 ...         |
//| Only timeframes >= the chart's are offered. Closed candles only; |
//| each timeframe is redrawn when one of its candles closes.        |
//+------------------------------------------------------------------+
#property copyright "Goldbot"
#property version   "1.10"
#property indicator_chart_window
#property indicator_buffers 0
#property indicator_plots   0

input bool   InpM1        = true;             // Show M1 structure
input bool   InpM5        = true;             // Show M5 structure
input bool   InpM15       = true;             // Show M15 structure
input bool   InpM30       = false;            // Show M30 structure
input bool   InpH1        = false;            // Show H1 structure
input bool   InpH4        = false;            // Show H4 structure
input int    InpBars      = 1500;             // Candles to read per timeframe
input bool   InpPullbacks = true;             // Draw the pullback starts (dashed) and inducements (orange, numbered)
input bool   InpAlert     = true;             // Alert when IDM / BOS / CHoCH happens on a new candle
input bool   InpPush      = false;            // Also a push notification to the phone
input color  InpColPull   = clrGray;          // Pullback start (dashed)
input color  InpColIdm    = clrDarkOrange;    // Inducement dot / IDM taken
input color  InpColValid  = clrSeaGreen;      // Valid high / low and the trend start
input color  InpColBos    = clrDodgerBlue;    // BOS (body beyond the valid high / low)
input color  InpColChoch  = clrMagenta;       // CHoCH (body beyond the trend start)
input int    InpFontSize  = 8;                // Label font size

#define NTF 6
ENUM_TIMEFRAMES gTfs[NTF] = {PERIOD_M1, PERIOD_M5, PERIOD_M15, PERIOD_M30, PERIOD_H1, PERIOD_H4};
bool     gOn[NTF];
datetime gLast[NTF];
datetime gAlerted[NTF];
int      gW[NTF] = {1, 2, 3, 3, 4, 4};        // line / dot width per timeframe (bigger TF = thicker)

// working data of the timeframe being built
ENUM_TIMEFRAMES gTF;
int      gK;                                  // index of that timeframe in gTfs
string   gPre, gTag;
int      gN = 0, gSide = 1;
double   gH[], gL[], gC[];
datetime gT[];

double Hs(int i) { return gSide > 0 ? gH[i] : -gL[i]; }
double Ls(int i) { return gSide > 0 ? gL[i] : -gH[i]; }
double Cs(int i) { return gSide > 0 ? gC[i] : -gC[i]; }
double Rp(double v) { return gSide > 0 ? v : -v; }
bool   LowBelow() { return gSide > 0; }

string TfName(ENUM_TIMEFRAMES tf) { return StringSubstr(EnumToString(tf), 7); }
string BtnName(int k) { return "PBS_btn_" + TfName(gTfs[k]); }
string GvName(int k)  { return "PBS_" + IntegerToString(ChartID()) + "_" + TfName(gTfs[k]); }
bool   Allowed(int k) { return PeriodSeconds(gTfs[k]) >= PeriodSeconds((ENUM_TIMEFRAMES)_Period); }

//+------------------------------------------------------------------+
void Line(string nm, int i1, int i2, double p, color col, ENUM_LINE_STYLE st, int w)
{
   nm = gPre + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_TREND, 0, gT[i1], p, gT[i2], p);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nm, OBJPROP_STYLE, st);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, st == STYLE_SOLID ? w : 1);   // MT5 draws dashes only at width 1
   ObjectSetInteger(0, nm, OBJPROP_RAY_RIGHT, false);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
   ObjectSetString(0, nm, OBJPROP_TOOLTIP, gTag);
}
void Dot(string nm, int i, double p, color col, bool below)
{
   nm = gPre + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_ARROW, 0, gT[i], p);
   ObjectSetInteger(0, nm, OBJPROP_ARROWCODE, 159);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, gW[gK] + 1);
   ObjectSetInteger(0, nm, OBJPROP_ANCHOR, below ? ANCHOR_TOP : ANCHOR_BOTTOM);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
   ObjectSetString(0, nm, OBJPROP_TOOLTIP, gTag);
}
void Text(string nm, int i, double p, string txt, color col, bool below)
{
   nm = gPre + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_TEXT, 0, gT[i], p);
   ObjectSetString(0, nm, OBJPROP_TEXT, " " + gTag + " " + txt);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nm, OBJPROP_FONTSIZE, InpFontSize);
   ObjectSetInteger(0, nm, OBJPROP_ANCHOR, below ? ANCHOR_LEFT_UPPER : ANCHOR_LEFT_LOWER);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
}

void Event(int i, string what)
{
   if(i != gN - 1 || !InpAlert || gT[i] <= gAlerted[gK]) return;   // only a new event on the last closed candle
   gAlerted[gK] = gT[i];
   string msg = StringFormat("%s %s structure: %s", _Symbol, gTag, what);
   Alert(msg);
   if(InpPush) SendNotification(msg);
}

//+------------------------------------------------------------------+
void Build()
{
   ObjectsDeleteAll(0, gPre);
   int n = gN;
   if(n < 30) return;
   int w = gW[gK];
   gSide = 1;
   int pos = 0;
   for(int i = 1; i < MathMin(20, n); i++) if(gL[i] < gL[pos]) pos = i;
   int guard = 0, loops = 0;
   while(pos < n - 3 && loops++ < 100000)
   {
      string sd = gSide > 0 ? "u" : "d";
      Dot("ms" + IntegerToString(pos), pos, Rp(Ls(pos)), InpColValid, LowBelow());     // trend start
      // ---------- MAIN phase
      int last = -1, lastNo = 0, cnt = 0, cmp = pos, ph = 0, ext = -1, b = -1, flip = -1;
      for(int i = pos + 1; i < n; i++)
      {
         if(i > guard && last < 0 && Cs(i) < Ls(pos)) { flip = i; break; }
         if(i > guard && last >= 0 && Ls(i) < Ls(last)) { b = i; break; }
         if(Hs(i) <= Hs(cmp) && Ls(i) >= Ls(cmp)) { cmp = i; continue; }        // inside bar: compare the next with it
         if(ph == 0)
         {
            if(Ls(i) < Ls(cmp))
            {
               ph = 1; ext = i;
               if(InpPullbacks) Line("pb" + sd + IntegerToString(cmp), cmp, i, Rp(Ls(cmp)), InpColPull, STYLE_DASH, w);
            }
         }
         else
         {
            if(Ls(i) < Ls(ext)) ext = i;
            else if(Ls(i) > Ls(cmp))
            {
               last = ext; ph = 0; cnt++; lastNo = cnt;
               if(InpPullbacks)
               {
                  Dot("in" + sd + IntegerToString(ext), ext, Rp(Ls(ext)), InpColIdm, LowBelow());
                  Text("int" + sd + IntegerToString(ext), ext, Rp(Ls(ext)), IntegerToString(cnt), InpColIdm, LowBelow());
               }
            }
         }
         cmp = i;
      }
      if(flip >= 0)                                               // body beyond the trend start before any inducement
      {
         int top = pos;
         for(int k = pos; k <= flip; k++) if(Hs(k) > Hs(top)) top = k;
         Line("ch" + IntegerToString(flip), pos, flip, Rp(Ls(pos)), InpColChoch, STYLE_SOLID, w);
         Text("cht" + IntegerToString(flip), flip, Rp(Ls(pos)), "CHoCH", InpColChoch, LowBelow());
         Event(flip, gSide > 0 ? "CHoCH down (body below the trend low)" : "CHoCH up (body above the trend high)");
         gSide = -gSide; pos = top; guard = flip; continue;
      }
      if(b < 0) break;                                            // still in the main phase
      // ---------- the last inducement taken = CORRECTION
      Line("idm" + IntegerToString(b), last, b, Rp(Ls(last)), InpColIdm, STYLE_SOLID, w);
      Text("idmt" + IntegerToString(b), b, Rp(Ls(last)), "IDM " + IntegerToString(lastNo) + " taken", InpColIdm, LowBelow());
      Event(b, StringFormat("inducement %d taken -> correction of the %s", lastNo, gSide > 0 ? "UPtrend" : "DOWNtrend"));
      int v0 = pos;
      for(int k = pos; k <= b; k++) if(Hs(k) > Hs(v0)) v0 = k;
      double lev = Hs(v0); int levBar = v0, brk = -1, rev = -1;
      for(int k = b; k < n; k++)
      {
         if(Cs(k) > lev) { brk = k; break; }
         if(Cs(k) < Ls(pos)) { rev = k; break; }
         if(Hs(k) > lev) { lev = Hs(k); levBar = k; }             // a wick moves the valid level
      }
      int end = brk >= 0 ? brk : (rev >= 0 ? rev : n - 1);
      Dot("v" + IntegerToString(v0), v0, Rp(Hs(v0)), InpColValid, !LowBelow());
      if(brk >= 0)
      {
         Line("bos" + IntegerToString(brk), levBar, brk, Rp(lev), InpColBos, STYLE_SOLID, w);
         Text("bost" + IntegerToString(brk), brk, Rp(lev), "BOS", InpColBos, !LowBelow());
         Event(brk, gSide > 0 ? "BOS up (body above the valid high)" : "BOS down (body below the valid low)");
         int lo = v0;
         for(int k = v0; k <= brk; k++) if(Ls(k) < Ls(lo)) lo = k;
         pos = lo; guard = brk; continue;
      }
      Line("val" + IntegerToString(levBar), levBar, end, Rp(lev), InpColValid, STYLE_DOT, w);
      Text("valt" + IntegerToString(levBar), levBar, Rp(lev), gSide > 0 ? "valid high" : "valid low", InpColValid, !LowBelow());
      if(rev >= 0)
      {
         Line("ch" + IntegerToString(rev), pos, rev, Rp(Ls(pos)), InpColChoch, STYLE_SOLID, w);
         Text("cht" + IntegerToString(rev), rev, Rp(Ls(pos)), "CHoCH", InpColChoch, LowBelow());
         Event(rev, gSide > 0 ? "CHoCH down (body below the trend low)" : "CHoCH up (body above the trend high)");
         gSide = -gSide; pos = v0; guard = rev; continue;
      }
      break;                                                      // correction still open
   }
}

// read and draw one timeframe; returns false when its data is not ready yet
bool BuildTf(int k)
{
   gK = k; gTF = gTfs[k]; gTag = TfName(gTF); gPre = "PBS_" + gTag + "_";
   MqlRates r[];
   int got = CopyRates(_Symbol, gTF, 1, InpBars, r);             // closed candles only, oldest first
   if(got < 30) return false;
   gN = got;
   ArrayResize(gH, got); ArrayResize(gL, got); ArrayResize(gC, got); ArrayResize(gT, got);
   for(int i = 0; i < got; i++) { gH[i] = r[i].high; gL[i] = r[i].low; gC[i] = r[i].close; gT[i] = r[i].time; }
   if(gAlerted[k] == 0) gAlerted[k] = gT[got - 1];              // no alerts for old events
   Build();
   return true;
}

//+------------------------------------------------------------------+
void DrawButtons()
{
   int x = 8;
   for(int k = 0; k < NTF; k++)
   {
      string nm = BtnName(k);
      if(!Allowed(k)) { ObjectDelete(0, nm); continue; }
      if(ObjectFind(0, nm) < 0) ObjectCreate(0, nm, OBJ_BUTTON, 0, 0, 0);
      ObjectSetInteger(0, nm, OBJPROP_CORNER, CORNER_LEFT_LOWER);
      ObjectSetInteger(0, nm, OBJPROP_XDISTANCE, x);
      ObjectSetInteger(0, nm, OBJPROP_YDISTANCE, 30);
      ObjectSetInteger(0, nm, OBJPROP_XSIZE, 52);
      ObjectSetInteger(0, nm, OBJPROP_YSIZE, 22);
      ObjectSetString(0, nm, OBJPROP_TEXT, TfName(gTfs[k]));
      ObjectSetString(0, nm, OBJPROP_FONT, "Arial");
      ObjectSetInteger(0, nm, OBJPROP_FONTSIZE, 9);
      ObjectSetInteger(0, nm, OBJPROP_BGCOLOR, gOn[k] ? clrGold : clrGainsboro);
      ObjectSetInteger(0, nm, OBJPROP_COLOR, clrBlack);
      ObjectSetInteger(0, nm, OBJPROP_STATE, false);
      ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
      ObjectSetString(0, nm, OBJPROP_TOOLTIP, "Show / hide the " + TfName(gTfs[k]) + " structure");
      x += 56;
   }
   ChartRedraw();
}

int OnInit()
{
   bool en[NTF];
   en[0] = InpM1; en[1] = InpM5; en[2] = InpM15; en[3] = InpM30; en[4] = InpH1; en[5] = InpH4;
   for(int k = 0; k < NTF; k++)
   {
      gOn[k] = en[k];
      if(GlobalVariableCheck(GvName(k))) gOn[k] = GlobalVariableGet(GvName(k)) != 0;   // last button state on this chart
      if(!Allowed(k)) gOn[k] = false;
      gLast[k] = 0; gAlerted[k] = 0;
   }
   IndicatorSetString(INDICATOR_SHORTNAME, "Pullback Structure");
   DrawButtons();
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   ObjectsDeleteAll(0, "PBS_");
   ChartRedraw();
}

void OnChartEvent(const int id, const long &lparam, const double &dparam, const string &sparam)
{
   if(id != CHARTEVENT_OBJECT_CLICK) return;
   for(int k = 0; k < NTF; k++)
   {
      if(sparam != BtnName(k)) continue;
      gOn[k] = !gOn[k];
      GlobalVariableSet(GvName(k), gOn[k] ? 1 : 0);
      if(gOn[k]) { gLast[k] = 0; if(BuildTf(k)) gLast[k] = iTime(_Symbol, gTfs[k], 0); }
      else ObjectsDeleteAll(0, "PBS_" + TfName(gTfs[k]) + "_");
      DrawButtons();
      return;
   }
}

int OnCalculate(const int rates_total, const int prev_calculated, const datetime &time[], const double &open[],
                const double &high[], const double &low[], const double &close[], const long &tick_volume[],
                const long &volume[], const int &spread[])
{
   bool drawn = false;
   for(int k = 0; k < NTF; k++)
   {
      if(!gOn[k]) continue;
      datetime bar = iTime(_Symbol, gTfs[k], 0);
      if(bar == 0 || bar == gLast[k]) continue;
      if(BuildTf(k)) { gLast[k] = bar; drawn = true; }            // not ready: tried again on the next tick
   }
   if(drawn) ChartRedraw();
   return(rates_total);
}
//+------------------------------------------------------------------+
