//+------------------------------------------------------------------+
//| PullbackStructure.mq5  ("Pullback Structure")                    |
//| The user's candle-by-candle market structure (Goldbot notes,     |
//| 3-6 Dec), drawn on the chart:                                    |
//|  - MAIN phase: a candle whose low (wick counts) goes below the   |
//|    previous candle's low = pullback starts (dashed line).        |
//|    An inside bar does nothing; the next candle is compared with  |
//|    the inside bar (no mother bar).                               |
//|  - Pullback end = lowest low of the pullback, confirmed by a     |
//|    higher low = INDUCEMENT (orange dot).                         |
//|  - The last inducement taken (a wick is enough) = "IDM" =        |
//|    we are in the CORRECTION. The highest high of the main phase  |
//|    becomes the VALID high (a wick above it moves it).            |
//|  - BOS  = a candle BODY (close) above the valid high -> the trend|
//|    goes on; new main phase from the lowest low of the correction.|
//|  - CHoCH = a candle BODY (close) below the low where the trend   |
//|    started -> the trend has turned (downtrend from the valid     |
//|    high). Downtrend = mirror (highs <-> lows).                   |
//| "Structure timeframe" lets a 1-minute chart show where this      |
//| happened on M5 / M15 / ... Put the indicator on the chart twice  |
//| (e.g. M1 and M15) to see both; each draws with its own names.    |
//| Closed candles only; redrawn when a candle of that TF closes.    |
//+------------------------------------------------------------------+
#property copyright "Goldbot"
#property version   "1.00"
#property indicator_chart_window
#property indicator_buffers 0
#property indicator_plots   0

input ENUM_TIMEFRAMES InpTF        = PERIOD_CURRENT;  // Structure timeframe (CURRENT = the chart's; M5/M15 on an M1 chart)
input int             InpBars      = 1500;            // Candles of that timeframe to read
input bool            InpPullbacks = true;            // Draw the pullback starts (dashed) and inducements (orange)
input bool            InpLabels    = true;            // Text labels (IDM, valid, BOS, CHoCH)
input bool            InpAlert     = true;            // Alert when IDM / BOS / CHoCH happens on a new candle
input bool            InpPush      = false;           // Also a push notification to the phone
input color           InpColPull   = clrGray;         // Pullback start (dashed)
input color           InpColIdm    = clrDarkOrange;   // Inducement dot / IDM taken
input color           InpColValid  = clrSeaGreen;     // Valid high / low and the trend start
input color           InpColBos    = clrDodgerBlue;   // BOS (body beyond the valid high / low)
input color           InpColChoch  = clrMagenta;      // CHoCH (body beyond the trend start)
input int             InpFontSize  = 8;               // Label font size

ENUM_TIMEFRAMES gTF;
string   gPre;
datetime gLastBar = 0, gLastAlert = 0;
int      gN = 0, gSide = 1;
double   gH[], gL[], gC[];
datetime gT[];

// side coordinates: an uptrend is read as is, a downtrend upside down (high <-> -low)
double Hs(int i) { return gSide > 0 ? gH[i] : -gL[i]; }
double Ls(int i) { return gSide > 0 ? gL[i] : -gH[i]; }
double Cs(int i) { return gSide > 0 ? gC[i] : -gC[i]; }
double Rp(double v) { return gSide > 0 ? v : -v; }          // back to the real price

string TfName(ENUM_TIMEFRAMES tf) { return StringSubstr(EnumToString(tf), 7); }

//+------------------------------------------------------------------+
void Line(string nm, int i1, int i2, double p, color col, ENUM_LINE_STYLE st, int w = 1)
{
   nm = gPre + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_TREND, 0, gT[i1], p, gT[i2], p);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nm, OBJPROP_STYLE, st);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, w);
   ObjectSetInteger(0, nm, OBJPROP_RAY_RIGHT, false);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, nm, OBJPROP_BACK, false);
}
void Dot(string nm, int i, double p, color col, bool below)
{
   nm = gPre + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_ARROW, 0, gT[i], p);
   ObjectSetInteger(0, nm, OBJPROP_ARROWCODE, 159);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, 2);
   ObjectSetInteger(0, nm, OBJPROP_ANCHOR, below ? ANCHOR_TOP : ANCHOR_BOTTOM);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
}
void Text(string nm, int i, double p, string txt, color col, bool below)
{
   if(!InpLabels) return;
   nm = gPre + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_TEXT, 0, gT[i], p);
   ObjectSetString(0, nm, OBJPROP_TEXT, txt);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nm, OBJPROP_FONTSIZE, InpFontSize);
   ObjectSetInteger(0, nm, OBJPROP_ANCHOR, below ? ANCHOR_UPPER : ANCHOR_LOWER);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
}
// is a side-coordinate low drawn below the candle in real prices? (uptrend lows: yes; downtrend "lows" = highs: no)
bool LowBelow() { return gSide > 0; }

void Event(int i, string what)
{
   if(i != gN - 1 || !InpAlert) return;                       // only a new event on the last closed candle
   if(gT[i] <= gLastAlert) return;
   gLastAlert = gT[i];
   string msg = StringFormat("%s %s structure: %s", _Symbol, TfName(gTF), what);
   Alert(msg);
   if(InpPush) SendNotification(msg);
}

//+------------------------------------------------------------------+
void Build()
{
   ObjectsDeleteAll(0, gPre);
   int n = gN;
   if(n < 30) return;
   gSide = 1;
   int pos = 0;
   for(int i = 1; i < MathMin(20, n); i++) if(gL[i] < gL[pos]) pos = i;
   int guard = 0, loops = 0;
   while(pos < n - 3 && loops++ < 100000)
   {
      string sd = gSide > 0 ? "u" : "d";
      Dot("ms" + IntegerToString(pos), pos, Rp(Ls(pos)), InpColValid, LowBelow());     // trend start
      // ---------- MAIN phase
      int last = -1, cmp = pos, ph = 0, ext = -1, b = -1, flip = -1;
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
               if(InpPullbacks) Line("pb" + sd + IntegerToString(cmp), cmp, i, Rp(Ls(cmp)), InpColPull, STYLE_DASH);
            }
         }
         else
         {
            if(Ls(i) < Ls(ext)) ext = i;
            else if(Ls(i) > Ls(cmp))
            {
               last = ext; ph = 0;
               if(InpPullbacks) Dot("in" + sd + IntegerToString(ext), ext, Rp(Ls(ext)), InpColIdm, LowBelow());
            }
         }
         cmp = i;
      }
      if(flip >= 0)                                               // body beyond the trend start before any inducement
      {
         int top = pos;
         for(int k = pos; k <= flip; k++) if(Hs(k) > Hs(top)) top = k;
         Line("ch" + IntegerToString(flip), pos, flip, Rp(Ls(pos)), InpColChoch, STYLE_SOLID, 2);
         Text("cht" + IntegerToString(flip), flip, Rp(Ls(pos)), "CHoCH", InpColChoch, LowBelow());
         Event(flip, gSide > 0 ? "CHoCH down (body below the trend low)" : "CHoCH up (body above the trend high)");
         gSide = -gSide; pos = top; guard = flip; continue;
      }
      if(b < 0) break;                                            // still in the main phase
      // ---------- the last inducement taken = CORRECTION
      Line("idm" + IntegerToString(b), last, b, Rp(Ls(last)), InpColIdm, STYLE_SOLID, 2);
      Text("idmt" + IntegerToString(b), b, Rp(Ls(last)), "IDM", InpColIdm, LowBelow());
      Event(b, gSide > 0 ? "IDM taken -> correction of the UPtrend" : "IDM taken -> correction of the DOWNtrend");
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
         Line("bos" + IntegerToString(brk), levBar, brk, Rp(lev), InpColBos, STYLE_SOLID, 2);
         Text("bost" + IntegerToString(brk), brk, Rp(lev), "BOS", InpColBos, !LowBelow());
         Event(brk, gSide > 0 ? "BOS up (body above the valid high)" : "BOS down (body below the valid low)");
         int lo = v0;
         for(int k = v0; k <= brk; k++) if(Ls(k) < Ls(lo)) lo = k;
         pos = lo; guard = brk; continue;
      }
      Line("val" + IntegerToString(levBar), levBar, end, Rp(lev), InpColValid, STYLE_DOT);
      Text("valt" + IntegerToString(levBar), levBar, Rp(lev), gSide > 0 ? "valid high" : "valid low", InpColValid, !LowBelow());
      if(rev >= 0)
      {
         Line("ch" + IntegerToString(rev), pos, rev, Rp(Ls(pos)), InpColChoch, STYLE_SOLID, 2);
         Text("cht" + IntegerToString(rev), rev, Rp(Ls(pos)), "CHoCH", InpColChoch, LowBelow());
         Event(rev, gSide > 0 ? "CHoCH down (body below the trend low)" : "CHoCH up (body above the trend high)");
         gSide = -gSide; pos = v0; guard = rev; continue;
      }
      break;                                                      // correction still open
   }
   ChartRedraw();
}

//+------------------------------------------------------------------+
int OnInit()
{
   gTF = InpTF == PERIOD_CURRENT ? (ENUM_TIMEFRAMES)_Period : InpTF;
   if(PeriodSeconds(gTF) < PeriodSeconds((ENUM_TIMEFRAMES)_Period))
   {
      Print("Pullback Structure: the structure timeframe is lower than the chart's; using the chart's timeframe");
      gTF = (ENUM_TIMEFRAMES)_Period;
   }
   gPre = "PBS_" + TfName(gTF) + "_";
   IndicatorSetString(INDICATOR_SHORTNAME, "Pullback Structure " + TfName(gTF));
   gLastBar = 0;
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   ObjectsDeleteAll(0, gPre);
   ChartRedraw();
}

int OnCalculate(const int rates_total, const int prev_calculated, const datetime &time[], const double &open[],
                const double &high[], const double &low[], const double &close[], const long &tick_volume[],
                const long &volume[], const int &spread[])
{
   datetime bar = iTime(_Symbol, gTF, 0);
   if(bar == 0 || bar == gLastBar) return(rates_total);
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int got = CopyRates(_Symbol, gTF, 1, InpBars, r);             // closed candles only, oldest first
   if(got < 30) return(0);                                       // data not ready yet: try again on the next tick
   bool first = (gLastBar == 0);
   gLastBar = bar;
   gN = got;
   ArrayResize(gH, got); ArrayResize(gL, got); ArrayResize(gC, got); ArrayResize(gT, got);
   for(int i = 0; i < got; i++) { gH[i] = r[i].high; gL[i] = r[i].low; gC[i] = r[i].close; gT[i] = r[i].time; }
   if(first) gLastAlert = gT[got - 1];                          // no alerts for old events when the indicator starts
   Build();
   return(rates_total);
}
//+------------------------------------------------------------------+
