// Pasa el indicador real de la apertura por unas velas de 5 minutos, precio a precio, y lista lo que dibuja, el panel y los avisos.
// uso: apertura velas.csv desfase_del_reloj spread_en_puntos [volumen_mínimo]
#include APERTURA_CPP
#include <fstream>
#include <sstream>
static MArr<datetime> T; static MArr<double> O, H, L, C; static MArr<long> V; static MArr<int> S;
static std::string num(std::initializer_list<double> x) { std::string s; char q[60]; for (double y : x) snprintf(q, 60, "%.4f ", y), s += q; return s; }
// las terminadas no pueden cambiar: se reconocen porque su nota dice «cerrada»
static std::map<std::string, std::string> cerradas() { std::map<std::string, std::string> m; for (auto &x : gGeo) if (x.first.back() == 'A' && x.first.compare(0, 5, "APE_N") == 0) { auto &g = x.second; std::string b = x.first.substr(0, x.first.size() - 1); bool abierta = gNota[x.first].find("abierta") != std::string::npos; m[x.first] = (abierta ? "ABIERTA " : "CERRADA ") + num({g[2], g[3], g[4], g[5], gGeo[b + "S"][3], gGeo[b + "T"][3]}); } return m; }
int main(int c, char **a) {
  std::ifstream f(a[1]); std::string l; std::vector<std::array<double, 6>> v; while (std::getline(f, l)) { for (char &x : l) if (x == ',') x = ' '; std::istringstream i(l); std::array<double, 6> b; for (double &x : b) i >> x; v.push_back(b); }
  W.desfase = atoi(a[2]); int sp = atoi(a[3]); InpPush = true; if (c > 4) InpVolumen = atof(a[4]); W.tester = false; W.spread = sp * _Point; W.balance = 10000; W.valor = 1; W.tf[5]; if (OnInit()) return 2;
  int prev = 0, cambios = 0, anio = 0; std::map<std::string, std::string> antes; size_t N = v.size(), rapido = N > 4200 ? N - 4200 : 0;   // al principio basta con acumular velas; las últimas se siguen precio a precio
  for (size_t j = 0; j < N; j++) { auto &b = v[j]; datetime t = (datetime)b[0]; double p[4] = {b[1], b[4] >= b[1] ? b[3] : b[2], b[4] >= b[1] ? b[2] : b[3], b[4]};
    T.v.push_back(t); for (auto x : {&O, &H, &L, &C}) x->v.push_back(b[1]);
    for (int k = 0; k < 4; k++) { W.precio(t + k * 99, p[k]); W.tf[5].back().spread = sp; W.tf[5].back().tick_volume = (long)(b[5] * (k + 1) / 4); if (j < rapido) continue; size_t av = W.log.size(); prev = OnCalculate(T.v.size(), prev, T, O, H, L, C, V, V, S); for (; av < W.log.size(); av++) printf("AVISO %ld %s\n", (long)t, W.log[av].c_str()); }
    if (j < rapido) continue;
    MqlDateTime q; TimeToStruct(W.now, q); auto m = cerradas(); if (q.year == anio) for (auto &x : antes) if (x.second[0] == 'C') cambios += !m.count(x.first) || m[x.first] != x.second; anio = q.year; antes = m; }
  for (auto &x : cerradas()) printf("OP %s\n", x.second.c_str()); for (auto &x : gGeo) if (x.first.compare(0, 5, "APE_D") == 0) printf("DIA %s\n", num({x.second[2], x.second[3], x.second[4], x.second[5]}).c_str());
  for (int i = 0; i < 8; i++) printf("P%d %s\n", i, gObj["APE_P" + std::to_string(i)].c_str()); printf("INICIO %.0f\nCAMBIOS %d DESFASE %d LARGO %d\n", v[rapido][0], cambios, gDesfase, gLargo); return 0; }
