//+------------------------------------------------------------------+
//| PullbackStructure.mq5  ("Pullback Structure")                    |
//| The user's candle-by-candle market structure (Goldbot notes,     |
//| 3-6 Dec) for TWO timeframes on one chart: a BIG one (e.g. M15,   |
//| drawn in black) and a SMALL one (e.g. M1 or M5, drawn in orange).|
//|  - MAIN phase: a candle whose low (wick counts) goes below the   |
//|    previous candle's low = pullback starts (dashed line).        |
//|    An inside bar does nothing; the next candle is compared with  |
//|    the inside bar (no mother bar).                               |
//|  - Pullback end = lowest low of the pullback, confirmed by a     |
//|    higher low = INDUCEMENT (dot, numbered 1, 2, 3 ... in each    |
//|    main phase).                                                  |
//|  - The last inducement taken (a wick is enough) = "IDM" =        |
//|    CORRECTION. The highest high of the main phase becomes the    |
//|    VALID high (a wick above it moves it).                        |
//|  - BOS  = a candle BODY (close) above the valid high -> the trend|
//|    goes on; new main phase from the lowest low of the correction.|
//|  - CHoCH = a candle BODY (close) below the low where the trend   |
//|    started (the structure low) -> the trend has turned.          |
//|    Downtrend = mirror.                                           |
//| Every line and text carries its timeframe ("M15 IDM 3 taken").   |
//| Closed candles only; each timeframe is redrawn when one of its   |
//| candles closes.                                                  |
//+------------------------------------------------------------------+
#property copyright "Goldbot"
#property version   "1.30"
#property indicator_chart_window
#property indicator_buffers 0
#property indicator_plots   0

input group "Timeframes"
input ENUM_TIMEFRAMES InpBigTF     = PERIOD_M15;      // BIG timeframe (drawn in the big colour)
input ENUM_TIMEFRAMES InpSmallTF   = PERIOD_M1;       // SMALL timeframe (drawn in the small colour)
input bool            InpShowBig   = true;            // Show the big timeframe
input bool            InpShowSmall = true;            // Show the small timeframe
input group "Colours"
input color           InpBigColor   = clrBlack;       // Big timeframe: structure low/high, BOS, CHoCH
input color           InpSmallColor = clrDarkOrange;  // Small timeframe: structure low/high, BOS, CHoCH
input color           InpIdmColor   = clrDarkOrange;  // Inducements and the arrow where one is taken (both timeframes)
input group "Other"
input int             InpBars      = 1500;            // Candles to read per timeframe
input bool            InpPullbacks = false;           // Also draw the pullback starts (dashed lines)
input bool            InpAlert     = true;            // Alert when IDM / BOS / CHoCH happens on a new candle
input bool            InpPush      = false;           // Also a push notification to the phone
input int             InpFontSize  = 8;               // Label font size

ENUM_TIMEFRAMES gTfs[2];
bool     gOn[2];
color    gCol[2];
int      gW[2] = {2, 1};                     // big = thicker
datetime gLast[2];
datetime gAlerted[2];

// working data of the timeframe being built
int      gK;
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

//+------------------------------------------------------------------+
void Line(string nm, int i1, int i2, double p, ENUM_LINE_STYLE st, int w)
{
   nm = gPre + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_TREND, 0, gT[i1], p, gT[i2], p);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, gCol[gK]);
   ObjectSetInteger(0, nm, OBJPROP_STYLE, st);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, st == STYLE_SOLID ? w : 1);   // MT5 draws dashes only at width 1
   ObjectSetInteger(0, nm, OBJPROP_RAY_RIGHT, false);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
   ObjectSetString(0, nm, OBJPROP_TOOLTIP, gTag);
}
void Dot(string nm, int i, double p, bool below, int extra = 0, color col = clrNONE)
{
   nm = gPre + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_ARROW, 0, gT[i], p);
   ObjectSetInteger(0, nm, OBJPROP_ARROWCODE, 159);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col == clrNONE ? gCol[gK] : col);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, gW[gK] + 1 + extra);
   ObjectSetInteger(0, nm, OBJPROP_ANCHOR, below ? ANCHOR_TOP : ANCHOR_BOTTOM);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
   ObjectSetString(0, nm, OBJPROP_TOOLTIP, gTag);
}
void Text(string nm, int i, double p, string txt, bool below, color col = clrNONE)
{
   nm = gPre + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, OBJ_TEXT, 0, gT[i], p);
   ObjectSetString(0, nm, OBJPROP_TEXT, " " + gTag + " " + txt);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col == clrNONE ? gCol[gK] : col);
   ObjectSetInteger(0, nm, OBJPROP_FONTSIZE, InpFontSize);
   ObjectSetInteger(0, nm, OBJPROP_ANCHOR, below ? ANCHOR_LEFT_UPPER : ANCHOR_LEFT_LOWER);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
}

// arrow at the candle that takes the inducement: under its low (uptrend), over its high (downtrend)
void Arrow(string nm, int i, bool up)
{
   nm = gPre + nm;
   if(ObjectFind(0, nm) >= 0) return;
   ObjectCreate(0, nm, up ? OBJ_ARROW_UP : OBJ_ARROW_DOWN, 0, gT[i], up ? gL[i] : gH[i]);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, InpIdmColor);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, gW[gK] + 1);
   ObjectSetInteger(0, nm, OBJPROP_ANCHOR, up ? ANCHOR_TOP : ANCHOR_BOTTOM);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
   ObjectSetString(0, nm, OBJPROP_TOOLTIP, gTag + " inducement taken");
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
      // structure low (uptrend) / structure high (downtrend) = where the trend started
      Dot("ms" + IntegerToString(pos), pos, Rp(Ls(pos)), LowBelow(), 1);
      Text("mst" + IntegerToString(pos), pos, Rp(Ls(pos)), gSide > 0 ? "structure low" : "structure high", LowBelow());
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
               if(InpPullbacks) Line("pb" + sd + IntegerToString(cmp), cmp, i, Rp(Ls(cmp)), STYLE_DASH, w);
            }
         }
         else
         {
            if(Ls(i) < Ls(ext)) ext = i;
            else if(Ls(i) > Ls(cmp))
            {
               last = ext; ph = 0; cnt++; lastNo = cnt;
               Dot("in" + sd + IntegerToString(ext), ext, Rp(Ls(ext)), LowBelow(), 0, InpIdmColor);
               Text("int" + sd + IntegerToString(ext), ext, Rp(Ls(ext)), "IDM " + IntegerToString(cnt), LowBelow(), InpIdmColor);
            }
         }
         cmp = i;
      }
      if(flip >= 0)                                               // body beyond the structure low before any inducement
      {
         int top = pos;
         for(int k = pos; k <= flip; k++) if(Hs(k) > Hs(top)) top = k;
         Line("ch" + IntegerToString(flip), pos, flip, Rp(Ls(pos)), STYLE_SOLID, w + 1);
         Text("cht" + IntegerToString(flip), flip, Rp(Ls(pos)), "CHoCH", LowBelow());
         Event(flip, gSide > 0 ? "CHoCH down (body below the structure low)" : "CHoCH up (body above the structure high)");
         gSide = -gSide; pos = top; guard = flip; continue;
      }
      if(b < 0) break;                                            // still in the main phase
      // ---------- the last inducement taken = CORRECTION
      Arrow("idm" + IntegerToString(b), b, LowBelow());
      Text("idmt" + IntegerToString(b), b, gSide > 0 ? gL[b] : gH[b], "IDM " + IntegerToString(lastNo) + " taken", LowBelow(), InpIdmColor);
      Event(b, StringFormat("IDM %d taken -> correction of the %s", lastNo, gSide > 0 ? "UPtrend" : "DOWNtrend"));
      int v0 = pos;
      for(int k = pos; k <= b; k++) if(Hs(k) > Hs(v0)) v0 = k;
      double lev = Hs(v0); int levBar = v0, brk = -1, rev = -1;
      for(int k = b; k < n; k++)
      {
         if(Cs(k) > lev) { brk = k; break; }
         if(Cs(k) < Ls(pos)) { rev = k; break; }
         if(Hs(k) > lev) { lev = Hs(k); levBar = k; }             // a wick moves the valid level
      }
      Dot("v" + IntegerToString(levBar), levBar, Rp(lev), !LowBelow(), 1);
      Text("vt" + IntegerToString(levBar), levBar, Rp(lev), gSide > 0 ? "structure high" : "structure low", !LowBelow());
      if(brk >= 0)
      {
         Line("bos" + IntegerToString(brk), levBar, brk, Rp(lev), STYLE_SOLID, w + 1);
         Text("bost" + IntegerToString(brk), brk, Rp(lev), "BOS", !LowBelow());
         Event(brk, gSide > 0 ? "BOS up (body above the valid high)" : "BOS down (body below the valid low)");
         int lo = v0;
         for(int k = v0; k <= brk; k++) if(Ls(k) < Ls(lo)) lo = k;
         pos = lo; guard = brk; continue;
      }
      if(rev >= 0)
      {
         Line("ch" + IntegerToString(rev), pos, rev, Rp(Ls(pos)), STYLE_SOLID, w + 1);
         Text("cht" + IntegerToString(rev), rev, Rp(Ls(pos)), "CHoCH", LowBelow());
         Event(rev, gSide > 0 ? "CHoCH down (body below the structure low)" : "CHoCH up (body above the structure high)");
         gSide = -gSide; pos = v0; guard = rev; continue;
      }
      break;                                                      // correction still open
   }
}

// read and draw one timeframe; returns false when its data is not ready yet
bool BuildTf(int k)
{
   gK = k; gTag = TfName(gTfs[k]); gPre = "PBS" + IntegerToString(k) + "_";
   MqlRates r[];
   int got = CopyRates(_Symbol, gTfs[k], 1, InpBars, r);         // closed candles only, oldest first
   if(got < 30) return false;
   gN = got;
   ArrayResize(gH, got); ArrayResize(gL, got); ArrayResize(gC, got); ArrayResize(gT, got);
   for(int i = 0; i < got; i++) { gH[i] = r[i].high; gL[i] = r[i].low; gC[i] = r[i].close; gT[i] = r[i].time; }
   if(gAlerted[k] == 0) gAlerted[k] = gT[got - 1];              // no alerts for old events
   Build();
   return true;
}

//+------------------------------------------------------------------+
int OnInit()
{
   gTfs[0] = InpBigTF   == PERIOD_CURRENT ? (ENUM_TIMEFRAMES)_Period : InpBigTF;
   gTfs[1] = InpSmallTF == PERIOD_CURRENT ? (ENUM_TIMEFRAMES)_Period : InpSmallTF;
   gOn[0] = InpShowBig; gOn[1] = InpShowSmall;
   gCol[0] = InpBigColor; gCol[1] = InpSmallColor;
   if(gTfs[0] == gTfs[1]) { gOn[1] = false; Print("Pullback Structure: big and small timeframe are the same; only the big one is drawn"); }
   for(int k = 0; k < 2; k++) { gLast[k] = 0; gAlerted[k] = 0; }
   IndicatorSetString(INDICATOR_SHORTNAME, "Pullback Structure " + TfName(gTfs[0]) + " + " + TfName(gTfs[1]));
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   ObjectsDeleteAll(0, "PBS0_");
   ObjectsDeleteAll(0, "PBS1_");
   ChartRedraw();
}

int OnCalculate(const int rates_total, const int prev_calculated, const datetime &time[], const double &open[],
                const double &high[], const double &low[], const double &close[], const long &tick_volume[],
                const long &volume[], const int &spread[])
{
   bool drawn = false;
   for(int k = 0; k < 2; k++)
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
