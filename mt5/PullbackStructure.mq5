//+------------------------------------------------------------------+
//| PullbackStructure.mq5  ("Pullback Structure")                    |
//| The user's candle-by-candle structure, drawn for the CHART'S OWN |
//| timeframe only (M1 chart -> M1 structure, M15 chart -> M15).     |
//|  - Pullback start: a candle whose low (wick counts) goes below   |
//|    the previous candle's low -> grey dashed line. Inside bar:    |
//|    the next candle is compared with the inside bar.              |
//|  - Pullback end = inducement (pink dot), confirmed by a higher   |
//|    low. When the last one is taken (wick): dashed pink line to   |
//|    that candle + orange arrow, the highest high since the start  |
//|    = "Valid High", and from the valid high on we watch the HIGHS |
//|    (correction). Then the same again on the other side.          |
//|  - Correction = from the valid point until a BODY closes beyond  |
//|    the valid level (finished, trend goes on) or beyond the       |
//|    trend's start (the correction becomes the trend).             |
//|  - Black lines: structure low / valid high; BOS = close above    |
//|    the valid high, CHoCH = close below the structure low.        |
//| Closed candles only; redrawn when a new candle opens.            |
//+------------------------------------------------------------------+
#property copyright "Goldbot"
#property version   "1.75"
#property indicator_chart_window
#property indicator_buffers 0
#property indicator_plots   0

input int   InpBars       = 1500;           // Candles to read
input color InpLineColor  = clrBlack;       // Structure low / high lines, BOS, CHoCH
input color InpPbColor    = clrDarkGray;    // Dashed pullback-start line
input color InpStartColor = clrOrange;      // Dot on the candle that starts the pullback
input color InpIdmColor   = clrLightCoral;  // Inducement dot (pullback end)
input color InpArrowColor = clrDarkOrange;  // Arrow where the inducement is taken
input bool  InpOnlyIdm    = false;          // ONLY the inducements and where they are taken (nothing else)
input bool  InpLabels     = true;           // Write "BOS" / "CHoCH"
input bool  InpCorrection = true;           // Mark each correction: dotted vertical lines at its start and end + "Correction"
input color InpCorrColor  = clrDodgerBlue;  // Colour of the correction marks
input color InpTrendColor = clrSeaGreen;    // Colour of "Correction -> Trend" (the correction became the trend)
input bool  InpStartDots   = false;         // Orange dot on the candle that starts a pullback
input bool  InpTakenPink   = true;          // Dashed line from the inducement to the candle that takes it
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
// short thick black line + "Valid High" / "Valid Low" at bar v, price p
void ValidAt(string nm, int v, double p, bool up)
{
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
// dotted vertical line at bar i (start / end of a correction)
void VLine(string nm, int i, color col)
{
   nm = PRE + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_VLINE, 0, gT[i], 0);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nm, OBJPROP_STYLE, STYLE_DOT);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, 1);
   ObjectSetInteger(0, nm, OBJPROP_BACK, true);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
}
void CorrText(string nm, int i, double p, bool below, string txt, color col)
{
   nm = PRE + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_TEXT, 0, gT[i], p);
   ObjectSetString(0, nm, OBJPROP_TEXT, " " + txt);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nm, OBJPROP_FONTSIZE, InpFontSize);
   ObjectSetInteger(0, nm, OBJPROP_ANCHOR, below ? ANCHOR_LEFT_UPPER : ANCHOR_LEFT_LOWER);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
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
// INDUCEMENTS (user 8 Dec): pullbacks on one side; the moment the last inducement is taken we learn the extreme
// since the start is VALID and that the correction started there -> from the valid point we look at the OTHER side
// (uptrend: lows -> after the take: highs). Dots are drawn only from the taking candle on (no redrawing of the past).
void CorrMark(string nm, int i, double p, bool below, string txt, color col)
{
   if(!InpCorrection) return;
   VLine(nm, i, col); CorrText(nm + "t", i, p, below, txt, col);
}
void Flow()
{
   int n = gN;
   gSide = 1;
   int s = 0;
   for(int i = 1; i < MathMin(20, n); i++) if(gL[i] < gL[s]) s = i;
   int st = s, loops = 0;
   while(st < n - 3 && loops++ < 100000)
   {
      bool up = gSide > 0;
      string sd = up ? "u" : "d";
      int cmp = st, ph = 0, ext = -1, il = -1, fl = -1, tk = -1;
      for(int i = st + 1; i < n; i++)
      {
         if(il < 0 && Cs(i) < Ls(s)) { fl = i; break; }            // body beyond the start before any inducement
         if(il >= 0 && Ls(i) < Ls(il)) { tk = i; break; }          // inducement taken (wick is enough)
         if(Hs(i) <= Hs(cmp) && Ls(i) >= Ls(cmp)) { cmp = i; continue; }   // inside bar: compare the next with it
         if(ph == 0)
         {
            if(Ls(i) < Ls(cmp))                                     // pullback starts
            {
               ph = 1; ext = i;
               if(!InpOnlyIdm) Line("pb" + sd + IntegerToString(cmp), cmp, i, Rp(Ls(cmp)), InpPbColor, STYLE_DASH, 1);
               if(InpStartDots) Dot("ps" + sd + IntegerToString(i), i, Rp(Hs(i)), !up, InpStartColor);
            }
         }
         else
         {
            if(Ls(i) < Ls(ext)) ext = i;
            else if(Ls(i) > Ls(cmp))                                // pullback ended = inducement
            {
               il = ext; ph = 0;
               Dot("in" + sd + IntegerToString(ext), ext, Rp(Ls(ext)), up, InpIdmColor);
            }
         }
         cmp = i;
      }
      if(tk >= 0)
      {
         int v = s;
         for(int k = s; k <= tk; k++) if(Hs(k) > Hs(v)) v = k;
         if(InpTakenPink) Line("it" + sd + IntegerToString(il), il, tk, Rp(Ls(il)), InpIdmColor, STYLE_DASH, 1);
         Arrow("idm" + sd + IntegerToString(tk), tk, up);
         if(!InpOnlyIdm) ValidAt("vh" + sd + IntegerToString(v), v, Rp(Hs(v)), up);
         Event(tk, up ? "inducement taken -> Valid High" : "inducement taken -> Valid Low");
         gSide = -gSide; s = v; st = tk; continue;
      }
      if(fl >= 0)
      {
         int top = s;
         for(int k = s; k <= fl; k++) if(Hs(k) > Hs(top)) top = k;
         gSide = -gSide; s = top; st = fl; continue;
      }
      break;
   }
}

// First inducement of the CORRECTION taken (wick enough) = a SIGN that the correction may end (user 8 Dec).
// The correction runs against gSide from v0: in an uptrend it goes down, its pullbacks are on the HIGHS.
// Returns the first take at or after bar `from` and before bar `end`, else -1.
int CorrSign(int v0, int from, int end)
{
   // the correction's pullback ends are drawn as pink dots (from the valid point on), the first one taken gets the
   // dashed pink line + orange arrow (user's sketch 8 Dec: "Correction ... May End")
   bool cup = gSide < 0;                                    // the correction goes up (downtrend) -> dots on the lows
   string sd = cup ? "u" : "d";
   int cmp = v0, ph = 0, ext = -1, il = -1;
   for(int i = v0 + 1; i < end; i++)
   {
      double hi = -Ls(i), lo = -Hs(i), chi = -Ls(cmp), clo = -Hs(cmp);   // correction coordinates
      if(il >= 0 && lo < -Hs(il) && i >= from)
      {
         if(InpTakenPink) Line("it" + sd + IntegerToString(il), il, i, Rp(Hs(il)), InpIdmColor, STYLE_DASH, 1);
         Arrow("idm" + sd + IntegerToString(i), i, cup);
         return i;
      }
      if(hi <= chi && lo >= clo) { cmp = i; continue; }
      if(ph == 0) { if(lo < clo) { ph = 1; ext = i; } }
      else
      {
         if(lo < -Hs(ext)) ext = i;
         else if(lo > clo) { il = ext; ph = 0; Dot("in" + sd + IntegerToString(ext), ext, Rp(Hs(ext)), cup, InpIdmColor); }
      }
      cmp = i;
   }
   return -1;
}

// STRUCTURE (black lines): structure low / valid high, BOS = close beyond the valid level, CHoCH = close beyond
// the structure low. Same rules, outer level only.
void Outer()
{
   int n = gN;
   gSide = 1;
   int pos = 0;
   for(int i = 1; i < MathMin(20, n); i++) if(gL[i] < gL[pos]) pos = i;
   int start = pos, loops = 0;
   while(start < n - 3 && loops++ < 100000)
   {
      bool up = gSide > 0;
      int last = -1, cmp = start, ph = 0, ext = -1, b = -1, flip = -1;
      for(int i = start + 1; i < n; i++)
      {
         if(last < 0 && Cs(i) < Ls(pos)) { flip = i; break; }
         if(last >= 0 && Ls(i) < Ls(last)) { b = i; break; }
         if(Hs(i) <= Hs(cmp) && Ls(i) >= Ls(cmp)) { cmp = i; continue; }
         if(ph == 0) { if(Ls(i) < Ls(cmp)) { ph = 1; ext = i; } }
         else
         {
            if(Ls(i) < Ls(ext)) ext = i;
            else if(Ls(i) > Ls(cmp)) { last = ext; ph = 0; }
         }
         cmp = i;
      }
      if(flip >= 0)
      {
         int top = pos;
         for(int k = pos; k <= flip; k++) if(Hs(k) > Hs(top)) top = k;
         Line("st" + IntegerToString(pos), pos, flip, Rp(Ls(pos)), InpLineColor, STYLE_SOLID, 1);
         Text("cht" + IntegerToString(flip), flip, Rp(Ls(pos)), "CHoCH", up);
         Event(flip, up ? "CHoCH down" : "CHoCH up");
         gSide = -gSide; pos = top; start = flip; continue;
      }
      if(b < 0) { Line("st" + IntegerToString(pos), pos, n - 1, Rp(Ls(pos)), InpLineColor, STYLE_SOLID, 1); break; }
      int v0 = pos;
      for(int k = pos; k <= b; k++) if(Hs(k) > Hs(v0)) v0 = k;
      double lev = Hs(v0); int levBar = v0, brk = -1, rev = -1;
      for(int k = b; k < n; k++)
      {
         if(Cs(k) > lev) { brk = k; break; }
         if(Cs(k) < Ls(pos)) { rev = k; break; }
         if(Hs(k) > lev) { lev = Hs(k); levBar = k; }              // a wick moves the valid level
      }
      int end = brk >= 0 ? brk : (rev >= 0 ? rev : n - 1);
      Line("st" + IntegerToString(pos), pos, end, Rp(Ls(pos)), InpLineColor, STYLE_SOLID, 1);
      Line("va" + IntegerToString(levBar), levBar, end, Rp(lev), InpLineColor, STYLE_SOLID, 1);
      // CORRECTION (user 8 Dec): from the valid point (known when the inducement is taken) until a BODY passes the
      // valid level (BOS -> correction finished, the trend goes on) or the trend's start (-> the correction is the trend)
      CorrMark("cs" + IntegerToString(v0), v0, Rp(Hs(v0)), up, "Correction", InpCorrColor);
      int sg = CorrSign(v0, b, (brk >= 0 || rev >= 0) ? end : n);
      if(sg >= 0 && InpCorrection)
      {
         CorrText("cm" + IntegerToString(sg), sg, gC[sg], !up, "Correction may end", InpCorrColor);
         Event(sg, "first inducement of the correction taken -> correction may end");
      }
      if(brk >= 0)
      {
         CorrMark("ce" + IntegerToString(brk), brk, gC[brk], !up, "Correction finished", InpCorrColor);
         Text("bos" + IntegerToString(brk), brk, Rp(lev), "BOS", !up);
         Event(brk, up ? "BOS up" : "BOS down");
         int lo = v0;
         for(int k = v0; k <= brk; k++) if(Ls(k) < Ls(lo)) lo = k;
         pos = lo; start = brk; continue;
      }
      if(rev >= 0)
      {
         CorrMark("tr" + IntegerToString(rev), rev, gC[rev], up, "Correction -> Trend", InpTrendColor);
         Text("cht" + IntegerToString(rev), rev, Rp(Ls(pos)), "CHoCH", up);
         Event(rev, up ? "CHoCH down" : "CHoCH up");
         gSide = -gSide; pos = v0; start = rev; continue;
      }
      break;
   }
}

void Build()
{
   ObjectsDeleteAll(0, PRE);
   if(gN < 30) return;
   if(!InpOnlyIdm) Outer();
   Flow();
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
