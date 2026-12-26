// Emulador mínimo de MQL5 para compilar y ejecutar los .mq5 REALES en Linux.
// No sustituye a MetaEditor ni al Probador de MT5: comprueba la lógica.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <functional>
#include <map>
#include <string>
#include <vector>
typedef long long datetime_t;
typedef int64_t datetime; typedef uint32_t color; typedef uint64_t ulong; typedef uint32_t uint; typedef uint16_t ushort;
#define EMPTY_VALUE 1.7976931348623157e308
struct string : std::string {
  string() {} string(const char *s) : std::string(s ? s : "") {} string(const std::string &s) : std::string(s) {}
};
inline string operator+(const string &a, const string &b) { return string((const std::string &)a + (const std::string &)b); }
inline string operator+(const string &a, const char *b) { return a + string(b); }
inline string operator+(const char *a, const string &b) { return string(a) + b; }
template <class T> struct MArr { std::vector<T> v; T &operator[](long i) { return v.at(i); } const T &operator[](long i) const { return v.at(i); } };
template <class T> int ArraySize(const MArr<T> &a) { return (int)a.v.size(); } template <class T, size_t N> int ArraySize(const T (&)[N]) { return (int)N; }
template <class T> int ArrayResize(MArr<T> &a, long n) { a.v.resize(n); return (int)n; }
template <class T, size_t N, class U> void ArrayInitialize(T (&a)[N], U x) { std::fill(a, a + N, (T)x); }
template <class T, class U> void ArrayInitialize(MArr<T> &a, U x) { std::fill(a.v.begin(), a.v.end(), (T)x); }
template <class T> void ArraySetAsSeries(const MArr<T> &, bool) {}
template <class T> void ZeroMemory(T &x) { memset((void *)&x, 0, sizeof x); }
template <class A, class B> double MathMax(A a, B b) { return std::max((double)a, (double)b); }
template <class A, class B> double MathMin(A a, B b) { return std::min((double)a, (double)b); }
inline double MathAbs(double x) { return fabs(x); } inline double MathLog(double x) { return log(x); }
inline double MathSqrt(double x) { return sqrt(x); } inline double MathFloor(double x) { return floor(x); } inline double MathRound(double x) { return round(x); }
inline double NormalizeDouble(double x, int d) { double p = pow(10, d); return round(x * p) / p; }
inline const char *fa(const string &s) { return s.c_str(); } template <class T> T fa(T x) { return x; }
template <class... A> string StringFormat(const char *f, const A &...a) { char b[2048]; snprintf(b, sizeof b, f, fa(a)...); return b; }
inline string DoubleToString(double x, int d = 8) { char b[64]; snprintf(b, 64, "%.*f", d, x); return b; }
inline string IntegerToString(long x) { return std::to_string(x); }
inline int StringLen(const string &s) { return s.size(); } inline int StringFind(const string &s, const string &x) { auto i = s.find(x); return i == std::string::npos ? -1 : (int)i; } inline bool StringToUpper(string &s) { for (auto &c : s) c = toupper(c); return true; }
inline int StringSplit(const string &s, ushort c, MArr<string> &o) { o.v.clear(); size_t i = 0; while (true) { size_t j = s.find((char)c, i); o.v.push_back(s.substr(i, j - i)); if (j == std::string::npos) break; i = j + 1; } return o.v.size(); }
struct MqlDateTime { int year, mon, day, hour, min, sec, day_of_week, day_of_year; };
inline void TimeToStruct(datetime t, MqlDateTime &o) { time_t x = t; tm g; gmtime_r(&x, &g); o = {g.tm_year + 1900, g.tm_mon + 1, g.tm_mday, g.tm_hour, g.tm_min, g.tm_sec, g.tm_wday, g.tm_yday}; }
enum { TIME_DATE = 1 }; inline string TimeToString(datetime t, int) { MqlDateTime f; TimeToStruct(t, f); return StringFormat("%04d.%02d.%02d", f.year, f.mon, f.day); }
struct MqlRates { datetime time; double open, high, low, close; long tick_volume; int spread; long real_volume; };
struct MqlTick { datetime time; double bid, ask; };
enum ENUM_TIMEFRAMES { PERIOD_CURRENT = 0, PERIOD_M1 = 1, PERIOD_M5 = 5, PERIOD_M15 = 15, PERIOD_M30 = 30, PERIOD_H1 = 60, PERIOD_H4 = 240, PERIOD_D1 = 1440 };
inline int PeriodSeconds(int tf) { return tf * 60; }
enum ENUM_DAY_OF_WEEK { SUNDAY };
enum { INIT_SUCCEEDED = 0, INIT_PARAMETERS_INCORRECT = 1 };
enum { ACCOUNT_LOGIN, ACCOUNT_TRADE_EXPERT, ACCOUNT_BALANCE, ACCOUNT_EQUITY, ACCOUNT_MARGIN_FREE, TERMINAL_TRADE_ALLOWED, TERMINAL_NOTIFICATIONS_ENABLED, TERMINAL_SCREEN_DPI, MQL_TRADE_ALLOWED, MQL_TESTER, MQL_VISUAL_MODE, ACCOUNT_MARGIN_MODE };
enum { ACCOUNT_MARGIN_MODE_RETAIL_NETTING = 0, ACCOUNT_MARGIN_MODE_RETAIL_HEDGING = 2 };
enum { DEAL_TIME, DEAL_TYPE, DEAL_ENTRY, DEAL_MAGIC, DEAL_PROFIT, DEAL_COMMISSION, DEAL_SWAP, DEAL_FEE, DEAL_SYMBOL };
enum { DEAL_TYPE_BUY, DEAL_TYPE_SELL, DEAL_TYPE_BALANCE, DEAL_TYPE_CREDIT }; enum { DEAL_ENTRY_IN, DEAL_ENTRY_OUT };
enum { POSITION_MAGIC, POSITION_SYMBOL, POSITION_TIME, POSITION_PRICE_OPEN, POSITION_SL, POSITION_TP, POSITION_PRICE_CURRENT, POSITION_TYPE, POSITION_VOLUME, POSITION_PROFIT, POSITION_SWAP };
enum { POSITION_TYPE_BUY, POSITION_TYPE_SELL }; enum ENUM_ORDER_TYPE { ORDER_TYPE_BUY, ORDER_TYPE_SELL };
enum { SYMBOL_TRADE_STOPS_LEVEL, SYMBOL_VOLUME_MIN, SYMBOL_VOLUME_MAX, SYMBOL_VOLUME_STEP, SYMBOL_TRADE_TICK_SIZE, SYMBOL_CURRENCY_BASE, SYMBOL_CURRENCY_PROFIT, SYMBOL_TIME };
enum { TRADE_RETCODE_PLACED = 10008, TRADE_RETCODE_DONE = 10009, TRADE_RETCODE_DONE_PARTIAL = 10010 };
enum ENUM_CALENDAR_EVENT_IMPORTANCE { CALENDAR_IMPORTANCE_NONE, CALENDAR_IMPORTANCE_LOW, CALENDAR_IMPORTANCE_MODERATE, CALENDAR_IMPORTANCE_HIGH };
struct MqlCalendarValue { ulong id, event_id; datetime time; }; struct MqlCalendarEvent { ulong id; int importance; };

// ---------- mundo simulado ----------
struct Deal { ulong tk; datetime t; long type, entry, magic; double profit, com, px, vol; ulong pos; string nota, sym = ""; };
struct Pos { ulong tk; long magic; string sym; datetime t; int type; double open, sl, tp, vol; string nota; };
struct News { datetime t; int imp; string cur; };
struct Mundo { int desfase = 0; bool cobertura = true;
  std::map<int, std::vector<MqlRates>> tf; datetime now = 0; double bid = 0, ask = 0, spread = 0, tick = 0.01, valor = 1, comision = 0, desliz = 0; int digits = 2;
  std::map<std::string, double> valores; double val(const std::string &s) const { auto i = valores.find(s); return i == valores.end() ? valor : i->second; }   // dinero por punto y lote de cada símbolo
  double balance = 0; std::vector<Pos> pos; std::vector<Deal> deals; std::vector<News> news; bool continuo = false, calFalla = false, tester = true, mercado = true, algo = true; long finSesion = 0;
  std::map<std::string, double> gv; ulong tk = 1; int requests = 0; std::vector<std::string> log; int alertas = 0; std::string panel; size_t sel = 0; int err = 0;
  // Varios gráficos en la misma cuenta: usar(símbolo) cambia el activo; sin usarla solo existe uno
  struct Cot { double bid = 0, ask = 0, spread = 0; }; std::map<std::string, Cot> cot; std::map<std::string, std::map<int, std::vector<MqlRates>>> series; std::string sym;
  void usar(const std::string &s) { if (s == sym) return; if (!sym.empty()) { cot[sym] = {bid, ask, spread}; series[sym].swap(tf); } tf.swap(series[s]); Cot &q = cot[s]; bid = q.bid; ask = q.ask; spread = q.spread; sym = s; }
  Cot q(const Pos &p) const { auto i = cot.find(p.sym); return p.sym == sym || i == cot.end() ? Cot{bid, ask, spread} : i->second; }
  double flot(const Pos &p) const { double px = p.type ? q(p).ask : q(p).bid; return (px - p.open) * (p.type ? -1 : 1) * p.vol * val(p.sym); }
  double equity() const { double e = balance; for (auto &p : pos) e += flot(p); return e; }
  void add(std::vector<MqlRates> &v, datetime t, double px) { if (v.empty() || v.back().time != t) v.push_back({t, px, px, px, px, 1, 0, 0}); else { auto &b = v.back(); b.high = std::max(b.high, px); b.low = std::min(b.low, px); b.close = px; b.tick_volume++; } }
  void precio(datetime t, double px) { now = t; bid = px; ask = px + spread; for (auto &k : tf) add(k.second, t / (k.first * 60) * (k.first * 60), px); }
  void deposito(double x) { balance += x; deals.push_back({tk++, now, DEAL_TYPE_BALANCE, 0, 0, x, 0, 0, 0, 0, ""}); }
  void cerrar(size_t i, double px) { Pos p = pos[i]; double g = (px - p.open) * (p.type ? -1 : 1) * p.vol * val(p.sym), c = -comision / 2 * p.vol; balance += g + c; deals.push_back({tk++, now, p.type ? DEAL_TYPE_BUY : DEAL_TYPE_SELL, DEAL_ENTRY_OUT, p.magic, g, c, px, p.vol, p.tk, p.nota, p.sym}); pos.erase(pos.begin() + i); }
  // SL/TP del servidor. Con hueco (continuo=false) el stop se ejecuta al precio disponible, que es peor
  void servidor() { if (!mercado) return; for (int i = (int)pos.size() - 1; i >= 0; i--) { Pos &p = pos[i]; if (p.sym != sym && cot.count(p.sym)) continue; if (p.type == 0) { if (p.sl > 0 && bid <= p.sl) cerrar(i, (continuo ? p.sl : std::min(bid, p.sl)) - desliz); else if (p.tp > 0 && bid >= p.tp) cerrar(i, p.tp); } else { if (p.sl > 0 && ask >= p.sl) cerrar(i, (continuo ? p.sl : std::max(ask, p.sl)) + desliz); else if (p.tp > 0 && ask <= p.tp) cerrar(i, p.tp); } } }
};
inline Mundo W; inline string _Symbol = "NAS100"; inline int _Digits = 2; inline double _Point = 0.01; inline ENUM_TIMEFRAMES _Period = PERIOD_M5;
inline std::vector<MqlRates> &TF(int tf) { return W.tf[tf]; }
inline int iBarShift(const string &, int tf, datetime t, bool = false) { auto &v = TF(tf); auto it = std::upper_bound(v.begin(), v.end(), t, [](datetime a, const MqlRates &b) { return a < b.time; }); if (v.empty()) return -1; if (it == v.begin()) return (int)v.size() - 1; return (int)(v.end() - it); }
inline datetime iTime(const string &, int tf, int s) { auto &v = TF(tf); return s < 0 || s >= (int)v.size() ? 0 : v[v.size() - 1 - s].time; }
inline double iOpen(const string &, int tf, int s) { auto &v = TF(tf); return s < 0 || s >= (int)v.size() ? 0 : v[v.size() - 1 - s].open; }
inline int CopyRates(const string &, int tf, int s, int n, MArr<MqlRates> &o) { auto &v = TF(tf); int e = (int)v.size() - s; int b = std::max(0, e - n); if (e <= 0) return -1; o.v.assign(v.begin() + b, v.begin() + e); return e - b; }
inline int CopyRates(const string &, int tf, datetime a, datetime z, MArr<MqlRates> &o) { auto &v = TF(tf); auto c = [](const MqlRates &x, datetime t) { return x.time < t; }; auto b = std::lower_bound(v.begin(), v.end(), a, c), e = std::lower_bound(v.begin(), v.end(), z + 1, c); o.v.assign(b, e); return e - b; }
inline int CopyClose(const string &y, int tf, int s, int n, MArr<double> &o) { MArr<MqlRates> r; int k = CopyRates(y, tf, s, n, r); o.v.clear(); for (auto &x : r.v) o.v.push_back(x.close); return k; }
inline datetime TimeCurrent() { return W.now; } inline datetime TimeTradeServer() { return W.now; }
// El servidor va 7 h por delante de Nueva York (como FTMO) mas W.desfase; el horario de verano lo pone la libreria de C
inline datetime TimeGMT() { static bool z = (setenv("TZ", "EST5EDT,M3.2.0,M11.1.0", 1), tzset(), true); (void)z; time_t ny = W.now - (7 + W.desfase) * 3600; std::tm f{}; gmtime_r(&ny, &f); f.tm_isdst = -1; return (datetime)mktime(&f); }
inline void Bitacora(const string &s) { W.log.push_back(s); }
inline string ps(const string &s) { return s; } inline string ps(const char *s) { return s; } inline string ps(double x) { return DoubleToString(x, 2); } inline string ps(int x) { return IntegerToString(x); }
template <class... A> void Print(const A &...a) { string s; ((s = s + ps(a)), ...); Bitacora(s); } template <class... A> void Alert(const A &...a) { W.alertas++; Print(a...); }
inline bool SendNotification(const string &) { return true; } inline void Comment(const string &s) { W.panel = s; }
inline bool EventSetTimer(int) { return true; } inline void EventKillTimer() {}
inline long AccountInfoInteger(int k) { return k == ACCOUNT_LOGIN ? 777 : k == ACCOUNT_MARGIN_MODE ? (W.cobertura ? 2 : 0) : 1; } inline double AccountInfoDouble(int k) { return k == ACCOUNT_BALANCE ? W.balance : W.equity(); }
inline long TerminalInfoInteger(int) { return W.algo; } inline long MQLInfoInteger(int k) { return k == MQL_TESTER ? W.tester : k == MQL_VISUAL_MODE ? 0 : 1; }
inline bool GlobalVariableCheck(const string &k) { return W.gv.count(k); } inline double GlobalVariableGet(const string &k) { return W.gv.count(k) ? W.gv[k] : 0; } inline datetime GlobalVariableSet(const string &k, double x) { W.gv[k] = x; return 1; } inline bool GlobalVariableDel(const string &k) { return W.gv.erase(k); } inline void GlobalVariablesFlush() {}
inline bool HistorySelect(datetime, datetime) { return true; } inline int HistoryDealsTotal() { return W.deals.size(); } inline ulong HistoryDealGetTicket(int i) { return W.deals[i].tk; }
inline Deal &dl(ulong t) { auto it = std::lower_bound(W.deals.begin(), W.deals.end(), t, [](const Deal &d, ulong x) { return d.tk < x; }); return *it; }
inline long HistoryDealGetInteger(ulong t, int k) { Deal &d = dl(t); return k == DEAL_TIME ? d.t : k == DEAL_TYPE ? d.type : k == DEAL_ENTRY ? d.entry : d.magic; } inline string HistoryDealGetString(ulong t, int) { return dl(t).sym; } inline double HistoryDealGetDouble(ulong t, int k) { Deal &d = dl(t); return k == DEAL_PROFIT ? d.profit : k == DEAL_COMMISSION ? d.com : 0; }
inline int PositionsTotal() { return W.pos.size(); } inline ulong PositionGetTicket(int i) { W.sel = i; return W.pos[i].tk; }
inline long PositionGetInteger(int k) { Pos &p = W.pos[W.sel]; return k == POSITION_MAGIC ? p.magic : k == POSITION_TIME ? p.t : p.type; } inline string PositionGetString(int) { return W.pos[W.sel].sym; }
inline double PositionGetDouble(int k) { Pos &p = W.pos[W.sel]; switch (k) { case POSITION_PRICE_OPEN: return p.open; case POSITION_SL: return p.sl; case POSITION_TP: return p.tp; case POSITION_PRICE_CURRENT: return p.type ? W.q(p).ask : W.q(p).bid; case POSITION_VOLUME: return p.vol; case POSITION_PROFIT: return W.flot(p); } return 0; }
inline int OrdersTotal() { return 0; } inline ulong OrderGetTicket(int) { return 0; }
inline long SymbolInfoInteger(const string &, int k) { return k == SYMBOL_TIME ? W.now : 0; } inline double SymbolInfoDouble(const string &, int k) { return k == SYMBOL_VOLUME_MAX ? 500 : k == SYMBOL_TRADE_TICK_SIZE ? W.tick : 0.01; } inline string SymbolInfoString(const string &, int) { return "USD"; }
inline bool SymbolInfoTick(const string &, MqlTick &q) { q = {W.now, W.bid, W.ask}; return true; } inline bool SymbolInfoSessionTrade(const string &, int, uint s, datetime &a, datetime &b) { if (s || !W.finSesion) return false; a = 3600; b = W.finSesion; return true; }
inline bool OrderCalcProfit(int t, const string &s, double v, double a, double b, double &g) { g = (b - a) * (t ? -1 : 1) * v * W.val(s); return true; } inline bool OrderCalcMargin(int, const string &s, double v, double p, double &m) { m = v * p * W.val(s) / 15; return true; }
inline void ResetLastError() { W.err = 0; } inline int GetLastError() { return W.err; }
inline bool CalendarValueHistory(MArr<MqlCalendarValue> &o, datetime a, datetime b, const void *, const string &c) { o.v.clear(); if (W.calFalla) { W.err = 5401; return false; } for (size_t i = 0; i < W.news.size(); i++) if (W.news[i].t >= a && W.news[i].t <= b && W.news[i].cur == c) o.v.push_back({i, i, W.news[i].t}); if (o.v.empty()) W.err = 5402; return !o.v.empty(); }
inline bool CalendarEventById(ulong i, MqlCalendarEvent &e) { e = {i, W.news[i].imp}; return true; }
struct CTrade { uint rc = 0; long mg = 0; void SetExpertMagicNumber(ulong m) { mg = m; } void SetDeviationInPoints(ulong) {} void SetTypeFillingBySymbol(const string &) {} uint ResultRetcode() { return rc; } string ResultRetcodeDescription() { return IntegerToString(rc); }
  bool abrir(int ty, double v, const string &s, double sl, double tp, const string &n) { W.requests++; if (!W.mercado) { rc = 10018; return false; } double px = ty ? W.bid - W.desliz : W.ask + W.desliz; ulong t = W.tk++; W.pos.push_back({t, mg, s, W.now, ty, px, sl, tp, v, n}); double c = -W.comision / 2 * v; W.balance += c; W.deals.push_back({W.tk++, W.now, ty ? DEAL_TYPE_SELL : DEAL_TYPE_BUY, DEAL_ENTRY_IN, mg, 0, c, px, v, t, n, s}); rc = 10009; return true; }
  bool Buy(double v, const string &s, double, double sl, double tp, const string &n) { return abrir(0, v, s, sl, tp, n); } bool Sell(double v, const string &s, double, double sl, double tp, const string &n) { return abrir(1, v, s, sl, tp, n); }
  bool PositionClose(ulong t) { W.requests++; if (!W.mercado) { rc = 10018; return false; } for (size_t i = 0; i < W.pos.size(); i++) if (W.pos[i].tk == t) { W.cerrar(i, W.pos[i].type ? W.q(W.pos[i]).ask + W.desliz : W.q(W.pos[i]).bid - W.desliz); rc = 10009; return true; } return false; }
  bool PositionModify(ulong t, double sl, double tp) { W.requests++; for (auto &p : W.pos) if (p.tk == t) { p.sl = sl; p.tp = tp; return true; } return false; } bool OrderDelete(ulong) { return true; } };
// ---------- dibujo ----------
enum { INDICATOR_DATA, PLOT_EMPTY_VALUE, PLOT_ARROW, PLOT_ARROW_SHIFT, INDICATOR_SHORTNAME, INDICATOR_DIGITS, OBJ_RECTANGLE, OBJ_TREND, OBJ_LABEL, OBJPROP_COLOR, OBJPROP_FILL, OBJPROP_BACK, OBJPROP_SELECTABLE, OBJPROP_HIDDEN, OBJPROP_WIDTH, OBJPROP_RAY_RIGHT, OBJPROP_TOOLTIP, OBJPROP_CORNER, OBJPROP_ANCHOR, OBJPROP_XDISTANCE, OBJPROP_YDISTANCE, OBJPROP_FONTSIZE, OBJPROP_TEXT, OBJ_RECTANGLE_LABEL, OBJPROP_XSIZE, OBJPROP_YSIZE, OBJPROP_BGCOLOR, OBJPROP_BORDER_TYPE, BORDER_FLAT, OBJPROP_STYLE, STYLE_SOLID, STYLE_DOT, CORNER_RIGHT_UPPER, ANCHOR_RIGHT_UPPER, CORNER_LEFT_UPPER, ANCHOR_LEFT_UPPER, CHART_MODE, CHART_CANDLES, CHART_SHOW_GRID, CHART_SHOW_VOLUMES, CHART_VOLUME_HIDE, CHART_COLOR_CHART_LINE, CHART_COLOR_BACKGROUND, CHART_COLOR_FOREGROUND, CHART_COLOR_CHART_UP, CHART_COLOR_CHART_DOWN, CHART_COLOR_CANDLE_BULL, CHART_COLOR_CANDLE_BEAR, OBJ_BUTTON, OBJ_EDIT, OBJPROP_STATE, CHART_SCALE, CHART_AUTOSCROLL, CHART_SCALEFIX, CHART_FOREGROUND, CHART_SHIFT, CHART_FIXED_MAX, CHART_FIXED_MIN, CHART_END, CHART_FIRST_VISIBLE_BAR }; typedef int ENUM_OBJECT; enum { CHARTEVENT_OBJECT_CLICK = 1, CHARTEVENT_OBJECT_ENDEDIT = 3, CHARTEVENT_CHART_CHANGE = 9 };
enum { clrDimGray, clrSilver, clrGray, clrWhite, clrLimeGreen, clrTomato, clrSteelBlue, clrGoldenrod, clrBlack, clrSeaGreen, clrFireBrick, clrNONE }; inline std::vector<MArr<double> *> gBufs; inline std::map<std::string, std::string> gObj, gNota; inline std::map<std::string, std::vector<double>> gGeo;   // texto y coordenadas de cada objeto
// MetaTrader corta el texto de cada etiqueta a 63 letras
inline int gLargo = 0; inline string corta(const string &v) { int n = 0; size_t i = 0; for (; i < v.size(); i++) if ((v[i] & 0xC0) != 0x80 && ++n == 64) break; string r = v.substr(0, i); for (; i < v.size(); i++) if ((v[i] & 0xC0) != 0x80) n++; gLargo = std::max(gLargo, n); return r; }
inline void SetIndexBuffer(int, MArr<double> &b, int) { gBufs.push_back(&b); } inline void PlotIndexSetDouble(int, int, double) {} inline void PlotIndexSetInteger(int, int, long) {} inline void IndicatorSetString(int, const string &) {} inline void IndicatorSetInteger(int, long) {}
inline void ObjectsDeleteAll(long, const string &p) { auto f = [&](auto &m) { for (auto i = m.begin(); i != m.end();) i = i->first.compare(0, p.size(), p) == 0 ? m.erase(i) : std::next(i); }; f(gObj); f(gGeo); } inline int ObjectFind(long, const string &n) { return gObj.count(n) ? 0 : -1; } template <class... A> void ObjectCreate(long, const string &n, A... a) { gObj[n] = ""; gGeo[n] = {(double)a...}; } inline std::map<std::string, std::map<int, double>> gProp; template <class T> void ObjectSetInteger(long, const string &n, int k, T x) { gProp[n][k] = (double)x; } inline void ObjectSetString(long, const string &n, int k, const string &v) { if (k == OBJPROP_TEXT) gObj[n] = corta(v); else if (k == OBJPROP_TOOLTIP) gNota[n] = v; } inline std::map<int, double> gGraf; template <class T> void ChartSetInteger(long, int k, T x) { gGraf[k] = (double)x; } inline long ChartGetInteger(long, int k) { return gGraf.count(k) ? (long)gGraf[k] : 0; } inline void ChartRedraw() {}
inline void ChartSetDouble(long, int k, double x) { gGraf[k] = x; } inline bool ChartNavigate(long, int, int n) { gGraf[CHART_FIRST_VISIBLE_BAR] = 149 - n; return true; } /* caben 150 velas */ inline string ObjectGetString(long, const string &n, int) { return gObj[n]; }
inline bool ObjectMove(long, const string &n, int i, datetime t, double x) { auto &g = gGeo[n]; g.at(2 + 2 * i) = (double)t; g.at(3 + 2 * i) = x; return true; }
// archivos en memoria, números al azar y textos
enum { FILE_READ = 1, FILE_WRITE = 2, FILE_TXT = 16, FILE_ANSI = 32, INVALID_HANDLE = -1 }; struct Abierto { std::string n; size_t i = 0; }; inline std::map<std::string, std::string> gDisco; inline std::map<int, Abierto> gAbiertos; inline int gAsa = 0;
inline int FileOpen(const string &n, int m) { if (!(m & FILE_WRITE) && !gDisco.count(n)) return -1; if (!(m & FILE_READ)) gDisco[n] = ""; gDisco[n]; gAbiertos[++gAsa] = {n}; return gAsa; } inline void FileClose(int f) { gAbiertos.erase(f); }
inline bool FileIsEnding(int f) { Abierto &a = gAbiertos.at(f); return a.i >= gDisco[a.n].size(); } inline bool FileSeek(int f, long, int) { Abierto &a = gAbiertos.at(f); a.i = gDisco[a.n].size(); return true; }
inline string FileReadString(int f) { Abierto &a = gAbiertos.at(f); std::string &d = gDisco[a.n]; size_t j = d.find('\n', a.i); string r = d.substr(a.i, j == std::string::npos ? j : j - a.i); a.i = j == std::string::npos ? d.size() : j + 1; if (!r.empty() && r.back() == '\r') r.pop_back(); return r; }
inline uint FileWriteString(int f, const string &x) { Abierto &a = gAbiertos.at(f); std::string &d = gDisco[a.n]; d.replace(a.i, std::min(x.size(), d.size() - a.i), x); a.i += x.size(); return x.size(); }
inline void MathSrand(int s) { srand(s); } inline int MathRand() { return rand() % 32768; } inline uint GetTickCount() { return 7; } inline bool EventSetMillisecondTimer(int) { return true; }
inline ushort StringGetCharacter(const string &s, int i) { return (unsigned char)s.at(i); } inline string StringSubstr(const string &s, int i, int n = -1) { return s.substr(i, n < 0 ? std::string::npos : n); } inline double StringToDouble(const string &s) { return atof(s.c_str()); }
inline int StringReplace(string &s, const string &a, const string &b) { int n = 0; for (size_t i = 0; (i = s.find(a, i)) != std::string::npos; i += b.size(), n++) s.replace(i, a.size(), b); return n; } inline datetime StringToTime(const string &s) { std::tm f{}; if (sscanf(s.c_str(), "%d.%d.%d", &f.tm_year, &f.tm_mon, &f.tm_mday) != 3) return 0; f.tm_year -= 1900; f.tm_mon--; return timegm(&f); }
