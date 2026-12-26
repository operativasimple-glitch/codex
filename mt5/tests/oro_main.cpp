// Pasa el indicador real del oro por unas velas de 4 horas, precio a precio, y lista lo que dibuja, el panel y los avisos.
// uso: oro velas.csv desfase_del_reloj spread_en_puntos
#include ORO_CPP
#include <fstream>
#include <sstream>
static MArr<datetime> T; static MArr<double> O, H, L, C; static MArr<long> V; static MArr<int> S;
static std::map<std::string, std::string> cerradas(datetime ahora) { std::map<std::string, std::string> m; for (auto &x : gGeo) if (x.first.back() == 'A' && x.first.compare(0, 5, "ORO_N") == 0) { auto &g = x.second; std::string b = x.first.substr(0, x.first.size() - 1); if (g[4] > ahora) continue; auto &s = gGeo[b + "S"], &t = gGeo[b + "T"], &n = gGeo[b + "B"]; char q[300]; snprintf(q, 300, "%.0f %.4f %.0f %.4f %.4f %.4f %.0f %.4f", g[2], g[3], g[4], g[5], s[3], t[3], n[2], n[3]); m[x.first] = q; } return m; }
int main(int c, char **a) {
  std::ifstream f(a[1]); std::string l; std::vector<std::array<double, 5>> v; while (std::getline(f, l)) { for (char &x : l) if (x == ',') x = ' '; std::istringstream i(l); std::array<double, 5> b; for (double &x : b) i >> x; v.push_back(b); }
  W.desfase = atoi(a[2]); int sp = atoi(a[3]); InpPush = true; W.tester = false; W.spread = sp * _Point; W.balance = 10000; W.valor = 1; W.tf[240]; _Period = PERIOD_H4; if (OnInit()) return 2;
  int prev = 0, cambios = 0, anio = 0; std::map<std::string, std::string> antes;
  for (auto &b : v) { datetime t = (datetime)b[0]; double p[4] = {b[1], b[4] >= b[1] ? b[3] : b[2], b[4] >= b[1] ? b[2] : b[3], b[4]};
    T.v.push_back(t); for (auto x : {&O, &H, &L, &C}) x->v.push_back(b[1]); gMedia.v.resize(T.v.size());
    for (int k = 0; k < 4; k++) { W.precio(t + k * 4799, p[k]); W.tf[240].back().spread = sp; C.v.back() = p[k]; size_t av = W.log.size(); prev = OnCalculate(T.v.size(), prev, T, O, H, L, C, V, V, S); for (; av < W.log.size(); av++) printf("AVISO %ld %s\n", (long)t, W.log[av].c_str()); }
    // una operación cerrada no puede cambiar ni desaparecer dentro del mismo año
    MqlDateTime q; TimeToStruct(W.now, q); auto m = cerradas(t); if (q.year == anio) for (auto &x : antes) cambios += !m.count(x.first) || m[x.first] != x.second; anio = q.year; antes = m; }
  for (auto &x : cerradas((datetime)9e15)) printf("OP %s\n", x.second.c_str()); for (int i = 0; i < 8; i++) printf("P%d %s\n", i, gObj["ORO_P" + std::to_string(i)].c_str());
  double media = 0; for (int i = 1; i <= 200; i++) media += C.v[C.v.size() - i] / 200; printf("MEDIA %d\n", (int)(fabs(media - gMedia.v.back()) < 1e-6 && gMedia.v[100] == EMPTY_VALUE));
  printf("CAMBIOS %d DESFASE %d LARGO %d\n", cambios, gDesfase, gLargo); return 0; }
