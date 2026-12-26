// Ejecuta el indicador real vela a vela y de golpe, y lista sus flechas.
#include IND_CPP
#include <random>
struct Bar { datetime t; double o, h, l, c; };
static std::vector<Bar> azar(unsigned sem, int dias, double volDia, double colas) {  // igual que en bot_main.cpp
  std::mt19937 g(sem); std::student_t_distribution<double> st(colas); std::normal_distribution<double> n; std::vector<Bar> v; double p = 20000, vol = volDia; datetime d = 1704067200;
  for (int k = 0; k < dias; k++, d += 86400) { int w = (d / 86400 + 4) % 7; if (w == 0 || w == 6) continue; vol = std::clamp(vol * exp(0.15 * n(g)), volDia / 3, volDia * 3); p *= exp(0.2 * vol * n(g));
    for (int i = 12; i < 288; i++) { Bar b{d + i * 300, p, p, p, p}; for (int j = 0; j < 4; j++) { p *= exp(0.0 / 1100 + vol / sqrt(276 * 4 * 1.6) * st(g)); b.h = std::max(b.h, p); b.l = std::min(b.l, p); } b.c = p; v.push_back(b); } }
  return v; }
static MArr<datetime> T; static MArr<double> O, H, L, C; static MArr<long> V; static MArr<int> S;
static int calc(int prev) { for (auto b : gBufs) b->v.resize(T.v.size(), -7); return OnCalculate(T.v.size(), prev, T, O, H, L, C, V, V, S); }
static std::map<datetime, int> flechas() { std::map<datetime, int> m; for (size_t i = 0; i < T.v.size(); i++) { if (BufCompra[i] != EMPTY_VALUE) m[T[i]] = 1; if (BufVenta[i] != EMPTY_VALUE) m[T[i]] = -1; } return m; }
int main(int c, char **a) {
  if (c > 2) InpEstrategia = (ENUM_ESTRATEGIA)atoi(a[2]);
  auto v = azar(atoi(a[1]), 260, 0.012, 4); InpDiasDibujo = 150; for (int k : {5, 60, 1440}) W.tf[k]; W.spread = 0; size_t corte = 90 * 276 * 5 / 7; while (v[corte].t / 86400 == v[corte - 1].t / 86400) corte++; OnInit(); int prev = 0; std::map<datetime, int> vivo;
  for (size_t i = 0; i < v.size(); i++) { auto &b = v[i]; double p[4] = {b.o, b.c >= b.o ? b.l : b.h, b.c >= b.o ? b.h : b.l, b.c}; T.v.push_back(b.t); for (auto x : {&O, &H, &L, &C}) x->v.push_back(b.o);
    for (int k = 0; k < 4; k++) { W.precio(b.t + k * 299 / 3, p[k]); H.v.back() = std::max(H.v.back(), p[k]); L.v.back() = std::min(L.v.back(), p[k]); C.v.back() = p[k]; if (i >= corte) prev = calc(prev); } }
  vivo = flechas(); size_t obj = gObj.size(); prev = 0; calc(0); auto golpe = flechas(); int dif = 0; datetime ini = v[corte].t;
  for (auto &x : golpe) if (x.first >= ini && !vivo.count(x.first)) dif++; for (auto &x : vivo) if (x.first >= ini && !golpe.count(x.first)) dif++;
  fprintf(stderr, "%s  indicador %s semilla %s: %zu flechas, %d cambian al recalcular, %zu objetos\n", dif || vivo.empty() ? "FALLA" : "OK   ", InpEstrategia == ROTURA ? "rotura" : "rebote", a[1], vivo.size(), dif, obj);
  if (gLargo > 63) { fprintf(stderr, "FALLA  un texto de %d letras: MetaTrader lo corta a 63\n", gLargo); return 1; }
  for (auto &x : vivo) if (x.first >= ini) printf("%ld %d\n", (long)x.first, x.second); return dif || vivo.empty(); }
