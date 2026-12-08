//+------------------------------------------------------------------+
//| PullbackStructure.mq5  ("Pullback Structure")                    |
//| The user's candle-by-candle structure, drawn for the CHART'S OWN |
//| timeframe only (M1 chart -> M1 structure, M15 chart -> M15).     |
//|  - Pullback start: a candle whose low (wick counts) goes below   |
//|    the previous candle's low -> dashed line from that low to the |
//|    candle + orange dot on that candle's high. Inside bar: the    |
//|    next candle is compared with the inside bar (no mother bar).  |
//|  - Pullback end = inducement: the lowest low of the pullback,    |
//|    confirmed by a higher low -> pink dot under it.               |
//|  - The last inducement taken (a wick is enough) -> orange arrow  |
//|    on that candle = correction.                                  |
//|  - Structure low (where the trend started) and valid high (the   |
//|    highest high of the main phase, moved by wicks) = plain black |
//|    lines. BOS = close above the valid high, CHoCH = close below  |
//|    the structure low. Downtrend = mirror.                        |
//| Closed candles only; redrawn when a new candle opens.            |
//+------------------------------------------------------------------+
#property copyright "Goldbot"
#property version   "1.43"
#property indicator_chart_window
#property indicator_buffers 0
#property indicator_plots   0

input int   InpBars       = 1500;           // Candles to read
input color InpLineColor  = clrBlack;       // Structure low / high lines, BOS, CHoCH
input color InpPbColor    = clrDarkGray;    // Dashed pullback-start line
input color InpStartColor = clrOrange;      // Dot on the candle that starts the pullback
input color InpIdmColor   = clrLightCoral;  // Inducement dot (pullback end)
input color InpArrowColor = clrDarkOrange;  // Arrow where the inducement is taken
input bool  InpLabels     = true;           // Write "BOS" / "CHoCH"
input bool  InpStartDots   = false;         // Orange dot on the candle that starts a pullback
input bool  InpTakenOrange = false;         // Also a dashed line when an ORANGE dot is taken (= trend goes on, new high/low)
input bool  InpTakenPink   = true;          // Dashed line when a PINK dot (inducement) is taken = correction starts
input bool  InpAlert      = true;           // Alert on a new arrow / BOS / CHoCH
input bool  InpPush       = false;          // Also a push notification to the phone
input int   InpFontSize   = 8;              // Label font size

#define PRE "PBS_"

datetime gLast = 0, gAlerted = 0;
int      gN = 0, gSide = 1;
double   gH[], gL[], gC[];
datetime gT[];

double Hs(int i) { return gSide > 0 ? gH[i] : -gL[i]; }
double Ls(int i) { return gSide > 0 ? gL[i] : -gH[i]; }
double Cs(int i) { return gSide > 0 ? gC[i] : -gC[i]; }
double Rp(double v) { return gSide > 0 ? v : -v; }

//+------------------------------------------------------------------+
void Line(string nm, int i1, int i2, double p, color col, ENUM_LINE_STYLE st, int w)
{
   nm = PRE + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_TREND, 0, gT[i1], p, gT[i2], p);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nm, OBJPROP_STYLE, st);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, w);
   ObjectSetInteger(0, nm, OBJPROP_RAY_RIGHT, false);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, nm, OBJPROP_BACK, true);
}
void Dot(string nm, int i, double p, bool below, color col)
{
   nm = PRE + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_ARROW, 0, gT[i], p);
   ObjectSetInteger(0, nm, OBJPROP_ARROWCODE, 159);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, 3);
   ObjectSetInteger(0, nm, OBJPROP_ANCHOR, below ? ANCHOR_TOP : ANCHOR_BOTTOM);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
}
// dashed line from a dot at bar i / price p to the first later candle that trades beyond p (wick counts)
int Taken(string nm, int i, double p, bool above, color col)
{
   for(int k = i + 1; k < gN; k++)
      if((above && gH[k] > p) || (!above && gL[k] < p)) { Line(nm, i, k, p, col, STYLE_DASH, 1); return k; }
   return -1;
}
// inducement taken at bar k -> the extreme from the pullback start to k = "Valid High" (uptrend) / "Valid Low"
void ValidMark(string nm, int from, int k, bool up)
{
   int v = from;
   for(int j = from; j <= k; j++)
      if((up && gH[j] > gH[v]) || (!up && gL[j] < gL[v])) v = j;
   double p = up ? gH[v] : gL[v];
   Line(nm, v, MathMin(v + 3, gN - 1), p, InpLineColor, STYLE_SOLID, 2);
   string t = PRE + nm + "t";
   if(ObjectFind(0, t) >= 0) return;
   ObjectCreate(0, t, OBJ_TEXT, 0, gT[v], p);
   ObjectSetString(0, t, OBJPROP_TEXT, up ? "Valid High" : "Valid Low");
   ObjectSetInteger(0, t, OBJPROP_COLOR, InpLineColor);
   ObjectSetInteger(0, t, OBJPROP_FONTSIZE, InpFontSize);
   ObjectSetInteger(0, t, OBJPROP_ANCHOR, up ? ANCHOR_LEFT_LOWER : ANCHOR_LEFT_UPPER);
   ObjectSetInteger(0, t, OBJPROP_SELECTABLE, false);
}
void Arrow(string nm, int i, bool up)
{
   nm = PRE + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, up ? OBJ_ARROW_UP : OBJ_ARROW_DOWN, 0, gT[i], up ? gL[i] : gH[i]);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, InpArrowColor);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, 2);
   ObjectSetInteger(0, nm, OBJPROP_ANCHOR, up ? ANCHOR_TOP : ANCHOR_BOTTOM);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
}
void Text(string nm, int i, double p, string txt, bool below)
{
   if(!InpLabels) return;
   nm = PRE + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_TEXT, 0, gT[i], p);
   ObjectSetString(0, nm, OBJPROP_TEXT, txt);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, InpLineColor);
   ObjectSetInteger(0, nm, OBJPROP_FONTSIZE, InpFontSize);
   ObjectSetInteger(0, nm, OBJPROP_ANCHOR, below ? ANCHOR_LEFT_UPPER : ANCHOR_LEFT_LOWER);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
}
void Event(int i, string what)
{
   if(i != gN - 1 || !InpAlert || gT[i] <= gAlerted) return;   // only a new event on the last closed candle
   gAlerted = gT[i];
   string msg = StringFormat("%s %s: %s", _Symbol, StringSubstr(EnumToString((ENUM_TIMEFRAMES)_Period), 7), what);
   Alert(msg);
   if(InpPush) SendNotification(msg);
}

//+------------------------------------------------------------------+
void Build()
{
   ObjectsDeleteAll(0, PRE);
   int n = gN;
   if(n < 30) return;
   gSide = 1;
   int pos = 0;
   for(int i = 1; i < MathMin(20, n); i++) if(gL[i] < gL[pos]) pos = i;
   int guard = 0, loops = 0;
   while(pos < n - 3 && loops++ < 100000)
   {
      bool up = gSide > 0;
      string sd = up ? "u" : "d";
      // ---------- MAIN phase
      int last = -1, cmp = pos, ph = 0, ext = -1, b = -1, flip = -1, pbs = pos;
      for(int i = pos + 1; i < n; i++)
      {
         if(i > guard && last < 0 && Cs(i) < Ls(pos)) { flip = i; break; }
         if(i > guard && last >= 0 && Ls(i) < Ls(last)) { b = i; break; }
         if(Hs(i) <= Hs(cmp) && Ls(i) >= Ls(cmp)) { cmp = i; continue; }        // inside bar: compare the next with it
         if(ph == 0)
         {
            if(Ls(i) < Ls(cmp))                                    // pullback starts
            {
               ph = 1; ext = i; pbs = cmp;
               Line("pb" + sd + IntegerToString(cmp), cmp, i, Rp(Ls(cmp)), InpPbColor, STYLE_DASH, 1);
               if(InpStartDots) Dot("ps" + sd + IntegerToString(i), i, Rp(Hs(i)), !up, InpStartColor);
               if(InpTakenOrange) Taken("pt" + sd + IntegerToString(i), i, Rp(Hs(i)), up, InpStartColor);
            }
         }
         else
         {
            if(Ls(i) < Ls(ext)) ext = i;
            else if(Ls(i) > Ls(cmp))                               // higher low -> pullback ended = inducement
            {
               last = ext; ph = 0;
               Dot("in" + sd + IntegerToString(ext), ext, Rp(Ls(ext)), up, InpIdmColor);
               if(InpTakenPink)
               {
                  int tk = Taken("it" + sd + IntegerToString(ext), ext, Rp(Ls(ext)), !up, InpIdmColor);
                  if(tk >= 0) ValidMark("vm" + sd + IntegerToString(ext), pbs, tk, up);
               }
            }
         }
         cmp = i;
      }
      if(flip >= 0)                                               // body beyond the structure low before any inducement
      {
         int top = pos;
         for(int k = pos; k <= flip; k++) if(Hs(k) > Hs(top)) top = k;
         Line("st" + IntegerToString(pos), pos, flip, Rp(Ls(pos)), InpLineColor, STYLE_SOLID, 1);
         Text("cht" + IntegerToString(flip), flip, Rp(Ls(pos)), "CHoCH", up);
         Event(flip, up ? "CHoCH down" : "CHoCH up");
         gSide = -gSide; pos = top; guard = flip; continue;
      }
      if(b < 0)                                                   // still in the main phase
      {
         Line("st" + IntegerToString(pos), pos, n - 1, Rp(Ls(pos)), InpLineColor, STYLE_SOLID, 1);
         break;
      }
      // ---------- last inducement taken = CORRECTION
      Arrow("idm" + IntegerToString(b), b, up);
      Event(b, up ? "inducement taken -> correction of the uptrend" : "inducement taken -> correction of the downtrend");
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
      Line("st" + IntegerToString(pos), pos, end, Rp(Ls(pos)), InpLineColor, STYLE_SOLID, 1);   // structure low
      Line("va" + IntegerToString(levBar), levBar, end, Rp(lev), InpLineColor, STYLE_SOLID, 1); // valid high
      if(brk >= 0)
      {
         Text("bos" + IntegerToString(brk), brk, Rp(lev), "BOS", !up);
         Event(brk, up ? "BOS up" : "BOS down");
         int lo = v0;
         for(int k = v0; k <= brk; k++) if(Ls(k) < Ls(lo)) lo = k;
         pos = lo; guard = brk; continue;
      }
      if(rev >= 0)
      {
         Text("cht" + IntegerToString(rev), rev, Rp(Ls(pos)), "CHoCH", up);
         Event(rev, up ? "CHoCH down" : "CHoCH up");
         gSide = -gSide; pos = v0; guard = rev; continue;
      }
      break;                                                      // correction still open
   }
}

bool Load()
{
   MqlRates r[];
   int got = CopyRates(_Symbol, _Period, 1, InpBars, r);          // closed candles only, oldest first
   if(got < 30) return false;
   gN = got;
   ArrayResize(gH, got); ArrayResize(gL, got); ArrayResize(gC, got); ArrayResize(gT, got);
   for(int i = 0; i < got; i++) { gH[i] = r[i].high; gL[i] = r[i].low; gC[i] = r[i].close; gT[i] = r[i].time; }
   if(gAlerted == 0) gAlerted = gT[got - 1];                     // no alerts for old events
   return true;
}

//+------------------------------------------------------------------+
int OnInit()
{
   ObjectsDeleteAll(0, "PBS");                                    // also old versions' objects (PBS0_, PBS1_, PBS_<TF>_)
   IndicatorSetString(INDICATOR_SHORTNAME, "Pullback Structure");
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   ObjectsDeleteAll(0, "PBS");
   ChartRedraw();
}

int OnCalculate(const int rates_total, const int prev_calculated, const datetime &time[], const double &open[],
                const double &high[], const double &low[], const double &close[], const long &tick_volume[],
                const long &volume[], const int &spread[])
{
   datetime bar = iTime(_Symbol, _Period, 0);
   if(bar == 0 || bar == gLast) return(rates_total);
   if(!Load()) return(rates_total);                               // not ready: tried again on the next tick
   gLast = bar;
   Build();
   ChartRedraw();
   return(rates_total);
}
//+------------------------------------------------------------------+
