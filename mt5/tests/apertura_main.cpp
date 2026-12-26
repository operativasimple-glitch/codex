// Pasa el indicador real de la apertura por unas velas de 5 minutos, precio a precio, y lista lo que dibuja, el panel y los avisos.
// uso: apertura velas.csv desfase_del_reloj spread_en_puntos volumen_mínimo vti.csv [decisiones de la práctica: C, S, N...]
#include APERTURA_CPP
#include <fstream>
#include <sstream>
static MArr<datetime> T; static MArr<double> O, H, L, C; static MArr<long> V; static MArr<int> S; static int mal = 0;
static std::string num(std::initializer_list<double> x) { std::string s; char q[60]; for (double y : x) snprintf(q, 60, "%.4f ", y), s += q; return s; }
static void falla(const std::string &x) { if (mal++ < 5) printf("MAL %s\n", x.c_str()); }
static bool es(const std::string &n, const char *p) { return n.compare(0, strlen(p), p) == 0; }
// las terminadas no pueden cambiar: se reconocen porque su nota dice «cerrada»
static std::map<std::string, std::string> cerradas() { std::map<std::string, std::string> m; for (auto &x : gGeo) if (x.first.back() == 'A' && es(x.first, "APE_N")) { auto &g = x.second; std::string b = x.first.substr(0, x.first.size() - 1), &nota = gNota[x.first]; m[x.first] = (nota.find("abierta") != std::string::npos ? "ABIERTA " : "CERRADA ") + num({nota.find("no cuenta") == std::string::npos ? 1. : 0., g[2], g[3], g[4], g[5], gGeo[b + "S"][3], gGeo[b + "T"][3]}); } return m; }
static void clic(const char *b) { if (!gObj.count(std::string("APE_B") + b)) falla(std::string("no está el botón ") + b); OnChartEvent(CHARTEVENT_OBJECT_CLICK, 0, 0, std::string("APE_B") + b); }
static void escribe(const char *t) { gObj["APE_BV"] = t; OnChartEvent(CHARTEVENT_OBJECT_ENDEDIT, 0, 0, "APE_BV"); }
static void panel(const char *k) { for (int i = 0; i < 9; i++) printf("%s%d %s\n", k, i, gObj["APE_P" + std::to_string(i)].c_str()); }
// en la práctica no se puede ver nada que aún no haya pasado: la tapa empieza en la primera vela sin ver y ninguna línea la cruza
static double tapa() { if (!gObj.count("APE_C")) falla("falta la tapa"); int px = 1 << ChartGetInteger(0, CHART_SCALE); double x = gProp["APE_C"][OBJPROP_XDISTANCE]; long b = ChartGetInteger(0, CHART_FIRST_VISIBLE_BAR) - lround((x + px / 2) / px), n = W.tf[5].size(); double t = b < 0 ? 1e18 : (double)W.tf[5].at(n - 1 - b).time;
  for (auto &x : gGeo) if (x.second.size() == 6 && x.second[4] > t) falla(x.first + " cruza la tapa"); for (auto &x : gGeo) if (es(x.first, "APE_N") || es(x.first, "APE_D")) falla("se ve " + x.first); return t; }
int main(int c, char **a) {
  std::ifstream f(a[1]); std::string l; std::vector<std::array<double, 6>> v; while (std::getline(f, l)) { for (char &x : l) if (x == ',') x = ' '; std::istringstream i(l); std::array<double, 6> b; for (double &x : b) i >> x; v.push_back(b); }
  std::stringstream vti; vti << std::ifstream(a[5]).rdbuf(); gDisco[F_VTI] = vti.str(); W.desfase = atoi(a[2]); int sp = atoi(a[3]); InpPush = true; InpVolumen = atof(a[4]); W.tester = false; W.spread = sp * _Point; W.balance = 10000; W.valor = 1; W.tf[5]; if (OnInit()) return 2;
  bool practica = c > 6; int prev = 0, cambios = 0, anio = 0; std::map<std::string, std::string> antes; size_t N = v.size(), cola = practica ? 1 : 4200, rapido = N > cola ? N - cola : 0;   // al principio basta con acumular velas; las últimas se siguen precio a precio
  for (size_t j = 0; j < N; j++) { auto &b = v[j]; datetime t = (datetime)b[0]; double p[4] = {b[1], b[4] >= b[1] ? b[3] : b[2], b[4] >= b[1] ? b[2] : b[3], b[4]};
    T.v.push_back(t); for (auto x : {&O, &H, &L, &C}) x->v.push_back(b[1]);
    for (int k = 0; k < 4; k++) { W.precio(t + k * 99, p[k]); W.tf[5].back().spread = sp; if (j < rapido) continue; size_t av = W.log.size(); prev = OnCalculate(T.v.size(), prev, T, O, H, L, C, V, V, S); bool hubo = av < W.log.size(); for (; av < W.log.size(); av++) printf("AVISO %ld %s\n", (long)t, W.log[av].c_str());
      if (hubo) { auto g = W.tf[5].back(); for (int z = 0; z < 2; z++) { W.tf[5].pop_back(); OnCalculate(T.v.size(), 0, T, O, H, L, C, V, V, S); W.tf[5].push_back(g); OnCalculate(T.v.size(), 0, T, O, H, L, C, V, V, S); } if (W.log.size() != av) falla("repite el aviso al recargar el historial"), W.log.resize(av); } }
    if (j < rapido) continue;
    MqlDateTime q; TimeToStruct(W.now, q); auto m = cerradas(); if (q.year == anio) for (auto &x : antes) if (x.second[0] == 'C') cambios += !m.count(x.first) || m[x.first] != x.second; anio = q.year; antes = m; }
  for (auto &x : cerradas()) printf("OP %s\n", x.second.c_str()); for (auto &x : gGeo) if (es(x.first, "APE_D")) printf("DIA %s\n", num({x.second[2], x.second[3], x.second[4], x.second[5]}).c_str());
  panel("P"); std::istringstream di(gDisco[F_DIARIO]); while (std::getline(di, l)) printf("DIARIO %s\n", l.c_str());
  if (practica) { auto dibujo = gGeo; auto texto = gObj; for (int k : {CHART_SCALE, CHART_AUTOSCROLL, CHART_FOREGROUND, CHART_SHIFT}) gGraf[k] = k == CHART_SCALE ? 4 : 1; auto graf = gGraf; clic("P");
    for (char *q = a[6]; *q; q++) { if (gProp["APE_C"][OBJPROP_XDISTANCE]) falla("se ve algo antes de mover el gráfico"); OnChartEvent(CHARTEVENT_CHART_CHANGE, 0, 0, ""); double t = tapa(); if (gModo != 1) falla("no pregunta"); if (gR[gP + 1].time != (datetime)t) falla("la tapa no empieza tras la primera vela"); printf("DIAP %ld\n", (long)gR[gP].time); panel("A"); clic(std::string(1, *q).c_str());
      int vistas = 1; if (*q != 'N' && q[1] != 'S') for (int k = 0; k < 400 && gModo == 2; k++) { OnTimer(); vistas++; if (gR[gP + vistas].time != (datetime)tapa() && gP + vistas < gR.v.size()) falla("no destapa de una en una"); if (gGraf[CHART_FIXED_MAX] < gR[gP + vistas - 1].high || gGraf[CHART_FIXED_MIN] > gR[gP + vistas - 1].low) falla("la vela se sale"); if (gModo == 2 && gObj["APE_P0"].find("ERA") != std::string::npos) falla("cuenta el final"); } else clic("T");
      tapa(); if (gModo != 3) falla("no termina"); printf("VISTAS %d\n", gVisto - gP); panel("R"); if (q[1]) clic("D"); }
    clic("X"); for (auto &x : dibujo) if (!gGeo.count(x.first)) falla("al salir falta " + x.first); for (auto &x : gGeo) if (!dibujo.count(x.first)) falla("al salir sobra " + x.first); for (auto &x : graf) if (gGraf[x.first] != x.second) falla("el gráfico no vuelve a estar igual"); for (int i = 0; i < 9; i++) { auto k = "APE_P" + std::to_string(i); if (texto[k] != gObj[k]) falla("al salir cambia el panel"); }
    std::istringstream pr(gDisco[F_PRACTICA]); while (std::getline(pr, l)) printf("PRACTICA %s\n", l.c_str()); }
  else { // lo que se escribe en el panel manda, se guarda y se vuelve a leer
    escribe("VTI: escribe1,52"); clic("G"); panel("G"); clic("R"); panel("R"); if (gDisco[F_VTI].find(";1.52;roja") == std::string::npos) falla("no se guarda VTI"); escribe("0.8"); panel("B"); escribe("hola"); panel("M"); if (gObj["APE_BV"] != "VTI: escribe") falla("la casilla no queda vacía"); escribe("2.4"); panel("X"); auto x = gObj; OnDeinit(0); if (!gGeo.empty()) falla("deja dibujos"); OnInit(); OnTimer(); for (int i = 0; i < 9; i++) { auto k = "APE_P" + std::to_string(i); if (x[k] != gObj[k]) falla("al volver a abrir cambia el panel: " + gObj[k]); } if (gObj["APE_BV"] != "2.40") falla("al volver a abrir no está el volumen"); }
  if (!gAbiertos.empty()) falla("deja archivos abiertos"); printf("INICIO %.0f\nCAMBIOS %d DESFASE %d LARGO %d MAL %d\n", v[rapido][0], cambios, gDesfase, gLargo, mal); return 0; }
