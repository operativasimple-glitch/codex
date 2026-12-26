// Pasa el indicador real de la noche por unas velas de 30 minutos, precio a precio, y lista lo que dibuja, el panel y los avisos.
// uso: noche velas.csv desfase_del_reloj
#include NOCHE_CPP
#include <fstream>
#include <sstream>
#include <set>
static MArr<datetime> T; static MArr<double> O, H, L, C; static MArr<long> V; static MArr<int> S;
static std::map<std::string, std::string> cerradas() { std::map<std::string, std::string> m; for (auto &x : gGeo) if (x.first.back() == 'A' && x.first.compare(0, 7, "NOCHE_N") == 0) { auto &g = x.second; auto &s = gGeo[x.first.substr(0, x.first.size() - 1) + "S"]; char b[200]; snprintf(b, 200, "%.0f %.2f %.0f %.2f %.4f", g[2], g[3], g[4], g[5], s[3]); m[x.first] = b; } return m; }
int main(int c, char **a) {
  std::ifstream f(a[1]); std::string l; std::vector<std::array<double, 5>> v; while (std::getline(f, l)) { for (char &x : l) if (x == ',') x = ' '; std::istringstream i(l); std::array<double, 5> b; for (double &x : b) i >> x; v.push_back(b); }
  W.desfase = atoi(a[2]); InpNoches = 60; InpPush = true; W.spread = 1.5; W.balance = 10000; W.valor = 1; W.tf[30]; _Period = PERIOD_M30; if (OnInit()) return 2;
  int prev = 0, cambios = 0; std::string titulo; std::map<std::string, std::string> antes; std::set<std::string> vistas;
  for (size_t i = 0; i < v.size(); i++) { auto &b = v[i]; datetime t = (datetime)b[0]; double p[4] = {b[1], b[4] >= b[1] ? b[3] : b[2], b[4] >= b[1] ? b[2] : b[3], b[4]};
    T.v.push_back(t); for (auto x : {&O, &H, &L, &C}) x->v.push_back(b[1]);
    for (int k = 0; k < 4; k++) { W.precio(t + k * 599, p[k]); W.tf[30].back().spread = 150; size_t av = W.log.size(); prev = OnCalculate(T.v.size(), prev, T, O, H, L, C, V, V, S);
      for (; av < W.log.size(); av++) printf("AVISO %ld %s\n", (long)W.now, W.log[av].c_str());
      if (gObj["NOCHE_P0"] + "|" + gObj["NOCHE_P3"] + "|" + gObj["NOCHE_P6"] != titulo) { titulo = gObj["NOCHE_P0"] + "|" + gObj["NOCHE_P3"] + "|" + gObj["NOCHE_P6"]; printf("PANEL %ld %s\n", (long)W.now, titulo.c_str()); } }
    // una noche ya cerrada no puede cambiar ni desaparecer mientras siga entre las que se dibujan
    auto m = cerradas(); for (auto &x : antes) if (m.count(x.first) && m[x.first] != x.second && vistas.count(x.first)) cambios++; for (auto &x : m) if (T.v.back() > (datetime)gGeo[x.first][4] + 1800) vistas.insert(x.first); antes = m; }
  for (auto &x : antes) printf("NOCHE %s\n", x.second.c_str()); printf("CAMBIOS %d DESFASE %d LARGO %d RESUMEN %s\n", cambios, gDesfase, gLargo, gObj["NOCHE_P7"].c_str()); return 0; }
