// Cuenta de FTMO hora a hora, con varias reglas a la vez. La llama cuentas.py, que explica los datos
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <random>
#include <string>
#include <thread>
#include <vector>
using namespace std;
typedef array<float, 4> Vela;   // apertura, peor, mejor y cierre de una hora, en veces el stop
typedef array<double, 5> Riesgo;   // % por operación: noche del Nasdaq, noche del oro, rotura, Judas, ruptura del oro
struct Larga { int d, k, n; vector<Vela> x; };   // operación de varios días
struct Mundo { vector<int> k0[4], k1[4]; vector<array<Vela, 24>> A[4]; vector<Larga> g; vector<vector<int>> gd; };
static int ND; static vector<Mundo> M;
static void lee(const char *f) {
  ifstream i(f, ios::binary); auto n4 = [&] { int x; i.read((char *)&x, 4); return x; }; ND = n4(); M.resize(n4());
  for (auto &e : M) { for (int s = 0; s < 4; s++) { e.k0[s].resize(ND); e.k1[s].resize(ND); e.A[s].resize(ND); i.read((char *)e.k0[s].data(), 4 * ND); i.read((char *)e.k1[s].data(), 4 * ND); i.read((char *)e.A[s].data(), ND * 24 * 16); }
    int m = n4(); e.gd.resize(ND); for (int j = 0; j < m; j++) { Larga t; t.d = n4(); t.k = n4(); t.n = n4(); t.x.resize(t.n); i.read((char *)t.x.data(), t.n * 16); e.gd[t.d].push_back(j); e.g.push_back(t); } }
}
// objetivo %, pérdida total % (la propia, si para antes que la firma), diaria %, si la total sube con el saldo, parte máxima de la ganancia en un día, días mínimos,
// parar el día al ganar %, lo que puede perder a la vez, y si cierra todo en cuanto se puede pedir el cobro
struct Fase { double obj, total, diaria; bool movil; double mejor; int dias; double tope, sitio; Riesgo r; bool para; };
struct Pos { int s; double r; int d, g, p, k1; double m; };
// Días hasta poder pedir el primer cobro (1% de ganancia y 14 días naturales desde la primera operación); -1 = no cobra
static int cuenta(const Mundo &E, const vector<int> &dias, const vector<Fase> &fs) {
  size_t fa = 0; double bal = 0, pico = 0, mejor = 0; vector<Pos> P; int ini = -1, ent = 0, libre = 0;
  for (int t = 0; t < (int)dias.size(); t++) {
    if (t < libre) continue;
    const Fase &F = fs[fa]; bool fondeada = F.obj <= 0, entro = false, cerrado = false; int h = dias[t]; auto vale = [&] { double e = bal; for (auto &p : P) e += p.m * p.r; return e; };
    double base = bal, hoy = vale(); if (F.movil) pico = max(pico, bal); auto cobrable = [&](double e) { return fondeada && ini >= 0 && t - ini >= 10 && e >= 1 && max(mejor, e - hoy) <= F.mejor * e + 1e-9; };
    double suelo = max(pico - F.total, base - F.diaria);
    for (int k = 0; k < 24; k++) {
      if (!cerrado) { double pide[5] = {}, suma = 0, abierto = 0, e = vale(); int gi = -1; bool ya = false; for (auto &p : P) { abierto += p.r * (p.m + 1.05); ya |= p.s == 4; }
        for (int s = 0; s < 4; s++) if (E.k0[s][h] == k) pide[s] = F.r[s];
        if (!ya) for (int j : E.gd[h]) if (E.g[j].k == k) { gi = j; pide[4] = F.r[4]; }
        for (double x : pide) suma += x;
        if (suma > 0) { double z = min(1., min(e - abierto - suelo - .15, F.sitio - abierto) / 1.05 / suma);
          if (z * suma > .05) for (int s = 0; s < 5; s++) if (pide[s] > 0) { P.push_back({s, pide[s] * z, h, s == 4 ? gi : -1, 0, s == 4 ? 0 : E.k1[s][h], 0.}); entro = true; if (ini < 0) ini = t; } } }
      double peor = bal, falta = 1e9; if (F.tope > 0) falta = F.tope - (bal - hoy); if (!fondeada) { double y = max(F.obj, mejor / F.mejor) + .04; if (y > bal && y - hoy <= F.mejor * y) falta = min(falta, y - bal); }   // el objetivo solo se recoge si cumple la regla del mejor día
      if (!P.empty()) falta = max(falta / P.size(), .02);
      for (size_t i = 0; i < P.size();) { auto &p = P[i]; bool fin; const Vela *x;
        if (p.s == 4) { auto &g = E.g[p.g]; x = &g.x[p.p++]; fin = p.p >= g.n; } else { x = &E.A[p.s][p.d][k]; fin = k + 1 >= p.k1; }
        const Vela &v = *x;
        if (v[3] != v[3]) peor += p.m * p.r;
        else if (p.s < 4 && v[1] <= -1) { p.m = k == E.k0[p.s][p.d] ? -1 : min(-1., (double)v[0]); fin = true; peor += p.m * p.r; }
        else if (peor += max(p.s == 4 ? -1.1 : -9., (double)v[1]) * p.r, v[2] * p.r >= falta) { p.m = falta / p.r; fin = true; }
        else p.m = v[3];
        if (fin) { bal += p.m * p.r; P.erase(P.begin() + i); } else i++; }
      if (peor <= suelo) return -1;
      double e = vale(); auto cierra = [&] { bal = e; P.clear(); cerrado = true; };
      if (F.para && !P.empty() && cobrable(e)) cierra();
      if (F.tope > 0 && e - hoy >= F.tope) cierra();
      if (!fondeada && e >= F.obj + .03 && max(mejor, e - hoy) <= F.mejor * e + 1e-9 && ent + entro >= F.dias) { cierra(); break; }
    }
    if (P.empty() && bal <= max(pico, F.movil ? bal : 0.) - F.total + .7) return -1;   // tan cerca del suelo que ya no cabe ninguna operación
    double e = vale(); if (cobrable(e)) return t + 1;
    mejor = max(mejor, e - hoy); ent += entro;
    if (!fondeada && P.empty() && bal >= F.obj && mejor <= F.mejor * bal + 1e-9 && ent >= F.dias) { fa++; bal = pico = mejor = 0; ini = -1; ent = 0; libre = t + 4; }
  }
  return -1; }
static vector<Fase> uno(Riesgo r, double total, double tope, double sitio, bool para) { Fase f{10, total, 3, true, .5, 1, tope, sitio, r, para}, g = f; g.obj = 0; return {f, g}; }
static vector<Fase> dos(Riesgo r, double total, double sitio, bool para) { Fase f{10, total, 5, false, 1, 4, 0, sitio, r, para}, v = f, g = f; v.obj = 5; g.obj = 0; return {f, v, g}; }
int main(int, char **a) {
  lee(a[1]); struct Fila { string n; vector<vector<Fase>> c; string sale; }; vector<Fila> V; char s[120]; auto pon = [&](vector<vector<Fase>> c) { V.push_back({s, c, ""}); };
  auto bot = [](double r) { return Riesgo{r, min(r, 1.5), r, 0, 0}; }; auto mano = [](double j, double g) { return Riesgo{0, 0, 0, j, g}; };
  auto fijo = [&](double r1, double r2) { auto c = uno(bot(r1), 8, 3, 1.9, false); c[1].r = bot(r2); return c; };
  for (auto r : {pair{1., 1.}, {2., 1.5}}) snprintf(s, 120, "BOT 1-Step, frenos de serie, riesgo %.2f/%.2f", r.first, r.second), pon({fijo(r.first, r.second)});
  for (double r : {1., 1.25, 1.5}) snprintf(s, 120, "BOT 1-Step, frenos 2,6 y 9, riesgo %.2f", r), pon({uno(bot(r), 9, 3, 2.5, false)});
  for (double r : {1., 1.25, 1.5}) snprintf(s, 120, "BOT 2-Step, frenos 4 y 9, riesgo %.2f", r), pon({dos(bot(r), 9, 3.9, false)});
  for (double g : {1., 1.25, 1.5}) for (double j : {0., .5}) snprintf(s, 120, "A MANO 1-Step, oro %.2f, Judas %.2f", g, j), pon({uno(mano(j, g), 10, 0, 2.8, true)});
  for (double g : {1.5, 2.}) for (double j : {0., .5, .75}) snprintf(s, 120, "A MANO 2-Step, oro %.2f, Judas %.2f", g, j), pon({dos(mano(j, g), 10, 4.8, true)});
  snprintf(s, 120, "A MANO 1-Step solo Judas 1.00"), pon({uno(mano(1, 0), 10, 0, 2.8, true)});
  snprintf(s, 120, "LAS DOS CUENTAS: bot 1,25 y a mano 1,25/0,5"), pon({uno(bot(1.25), 9, 3, 2.5, false), uno(mano(.5, 1.25), 10, 0, 2.8, true)});
  atomic<int> k{0}; vector<thread> H; const int N = 5000, L[4] = {42, 63, 126, 252};
  for (int w = 0; w < 4; w++) H.emplace_back([&] { for (int i; (i = k++) < (int)V.size();) { char b[80]; for (auto &e : M) { mt19937_64 g(3); double p[4] = {}; for (int q = 0; q < N; q++) { vector<int> d; while (d.size() < 252) { int x = g() % (ND - 9); for (int j = 0; j < 10; j++) d.push_back(x + j); } d.resize(252); int t = -1; for (auto &c : V[i].c) { int u = cuenta(e, d, c); if (u >= 0 && (t < 0 || u < t)) t = u; } for (int j = 0; j < 4; j++) p[j] += t >= 0 && t <= L[j]; } snprintf(b, 80, " %3.0f %2.0f %2.0f %2.0f |", 100 * p[0] / N, 100 * p[1] / N, 100 * p[2] / N, 100 * p[3] / N); V[i].sale += b; } } });
  for (auto &t : H) t.join();
  for (auto &v : V) printf("%-46s%s\n", v.n.c_str(), v.sale.c_str());
}
