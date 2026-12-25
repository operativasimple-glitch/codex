// Dos copias del bot real en la misma cuenta, una en el gráfico del Nasdaq y otra en el del oro:
//   dos pruebas  |  dos real nasdaq_1h.csv oro_1h.csv <inicio, segundos> <cobro %> <sistemas: R rotura, n y o noche del Nasdaq y del oro, N y O diario, 8 cuenta de 8%, 5 cuenta de 5.000 y d de 10.000 con los contratos de E8>
#include "mql5.h"
#include <fstream>
#include <random>
#include <iostream>
namespace N {
#include BOT_CPP
}
namespace O {
#include BOT_CPP
}
struct Bar { datetime t; double o, h, l, c; };
static const char *SN = "NAS100", *SO = "XAUUSD"; static bool hayO = true, roto = false, vivo = false; static int seguidos = 0, maxPos = 0, tarde = 0; static double peorDia = 0, holgura = 1e9, CAP = 100000; static bool contratos = false;
static void usar(const char *s) { W.usar(s); _Symbol = s; }
static void mira() {
  double e = W.equity(); if (e < N::SueloDiario(false) || e < N::SueloTotal(false)) roto = true; peorDia = std::min(peorDia, (e - N::gC.base) / N::gC.inicial * 100); maxPos = std::max(maxPos, (int)W.pos.size());
}
static void tick(const char *s, datetime t, double px) {
  usar(s); W.precio(t, px); W.servidor(); if (!vivo) return;
  size_t k = W.deals.size(); bool parado = N::gBloqueo == N::BLOQ_DIA && O::gBloqueo == O::BLOQ_DIA && N::InicioDiaFirma(t) == N::gC.inicioDia;
  if (s == SN) N::OnTick(); else if (hayO) O::OnTick(); mira();
  for (; k < W.deals.size(); k++) if (W.deals[k].type < 2 && !W.deals[k].entry) { tarde += parado; double e = W.equity(); for (auto &p : W.pos) e -= std::max(0.0, ((p.type ? W.q(p).ask : W.q(p).bid) - p.sl) * (p.type ? -1 : 1) * p.vol); holgura = std::min(holgura, e - N::SueloTotal(false)); }   // con el día parado no se abre; y al abrir, si saltan todos los stops, la cuenta sigue viva
}
// Una vela de cada símbolo a la vez, alternando precios. Con posiciones abiertas el precio recorre la vela; los huecos entre velas se mantienen
static void velas(const Bar *a, const Bar *b, int seg, bool siempreFino = false) {
  auto puntos = [](const Bar &x, bool baja) { return std::vector<double>{x.o, baja ? x.l : x.h, baja ? x.h : x.l, x.c}; }; bool fino = siempreFino || !W.pos.empty(); int n = fino ? 10 : 1;
  std::vector<double> pa, pb; bool corto = false; for (auto &p : W.pos) corto |= p.sym == SN && p.type; if (a) pa = puntos(*a, !W.pos.empty() ? !corto : a->c >= a->o); if (b) pb = puntos(*b, !W.pos.empty() ? true : b->c >= b->o); datetime t = a ? a->t : b->t;
  for (int j = 0; j <= 3 * n; j++) { W.continuo = fino && j > 0; int k = std::min(j / n, 2); double f = (double)(j - k * n) / n; datetime u = t + (long)j * (seg - 1) / (3 * n); if (a) tick(SN, u, pa[k] + (pa[k + 1] - pa[k]) * f); if (b) tick(SO, u, pb[k] + (pb[k + 1] - pb[k]) * f); }
}
static std::vector<Bar> azar(unsigned sem, int dias, double volDia, double colas, double p, double deriva) {
  std::mt19937 g(sem); std::student_t_distribution<double> st(colas); std::normal_distribution<double> n; std::vector<Bar> v; double vol = volDia; datetime d = 1704067200;
  for (int k = 0; k < dias; k++, d += 86400) { int w = (d / 86400 + 4) % 7; if (w == 0 || w == 6) continue; vol = std::clamp(vol * exp(0.15 * n(g)), volDia / 3, volDia * 3); p *= exp(0.2 * vol * n(g));
    for (int i = 12; i < 288; i++) { Bar b{d + i * 300, p, p, p, p}; for (int j = 0; j < 4; j++) { p *= exp(deriva / 1100 + vol / sqrt(276 * 4 * 1.6) * st(g)); b.h = std::max(b.h, p); b.l = std::min(b.l, p); } b.c = p; v.push_back(b); } }
  return v; }
static void nueva(datetime t) {   // cuenta nueva de 100.000 que conserva el historial de precios
  auto cot = W.cot; auto ser = W.series; usar(SN); auto tf = W.tf; double b = W.bid, a = W.ask; usar(SO); auto tfo = W.tf; double bo = W.bid, ao = W.ask; W = Mundo(); W.usar(SN); _Symbol = SN; W.spread = 1.5; W.tf = tf; W.bid = b; W.ask = a; W.usar(SO); W.spread = 0.4; W.tf = tfo; W.bid = bo; W.ask = ao; usar(SN); for (auto s : {SN, SO}) { usar(s); for (int k : {5, 60, 1440}) W.tf[k]; }
  W.now = t; W.desliz = 0.3; if (contratos) W.valores = {{SN, 5}, {SO, 100}}; W.deposito(CAP); vivo = roto = false; peorDia = 0; holgura = 1e9; maxPos = 0; tarde = 0; usar(SN); }
static void encender() { usar(SN); N::OnInit(); usar(SO); if (hayO) O::OnInit(); vivo = true; }
static int total = 0, malas = 0; static void ok(bool c, const char *n, const std::string &x = "") { total++; malas += !c; printf("%s  %s %s\n", c ? "OK   " : "FALLA", n, x.c_str()); }
static std::string lista() { std::string s; for (auto &d : W.deals) if (d.type < 2) s += StringFormat("%ld %ld %.2f %.2f|", (long)d.t, d.entry, d.px, d.vol); return s; }
struct Suma { int cobros = 0, reanuda = 0, roto = 0, nas = 0, oro = 0, rot = 0, pos = 0, tarde = 0, frenos = 0, metas = 0, mal = 0; double peor = 0, holg = 1e9; std::string l; };
static Suma pareja(int s, bool reinicia, bool fondeada = false, bool diario = false) {
  N::InpDiario = O::InpDiario = diario; N::InpNoche = O::InpNoche = !diario;
  Suma r; N::InpCuenta = fondeada ? N::E8_PRO_6_FONDEADA : N::E8_PRO_6; O::InpCuenta = fondeada ? O::E8_PRO_6_FONDEADA : O::E8_PRO_6; int espera = 0; size_t nd = 0; auto a = azar(900 + s, 600, 0.009 + 0.0005 * s, 3.5 + s % 3, 20000, 0.0004), b = azar(1900 + s, 600, 0.008 + 0.0003 * s, 3.5 + s % 2, 2500, 0.0008); W = Mundo(); nueva(a[0].t); size_t i = 0, h = 262 * 276; for (; i < h; i++) velas(&a[i], &b[i], 300); encender(); int bl = 0;
  for (; i < a.size(); i++) { if (reinicia && i % 53 == 0) { usar(SN); N::OnDeinit(0); N::OnInit(); usar(SO); O::OnDeinit(0); O::OnInit(); } velas(&a[i], &b[i], 300);
    if (N::gBloqueo != N::LIBRE || O::gBloqueo != O::LIBRE) { if ((int)N::gBloqueo != (int)O::gBloqueo || !W.pos.empty()) r.mal++; if (!bl) { r.frenos += N::gBloqueo == N::BLOQ_DIA; r.metas += N::gBloqueo == N::BLOQ_OBJETIVO; } bl = 1; } else bl = 0;
    if (N::gBloqueo == N::BLOQ_COBRO) { if (!espera++) nd = W.deals.size(); if (W.deals.size() != nd) r.mal++; if (espera == 400) { double x = (W.balance - 100000) / 2; W.balance -= x; W.deals.push_back({W.tk++, W.now, DEAL_TYPE_BALANCE, 0, 0, -x, 0, 0, 0, 0, ""}); r.cobros++; espera = 0; nd = W.deals.size(); } } else if (r.cobros && nd && W.deals.size() > nd) { r.reanuda++; nd = 0; } }
  for (auto &d : W.deals) if (d.type < 2 && !d.entry) { if (d.nota == "3N Rotura") r.rot++; else if (d.px > 9000) r.nas++; else r.oro++; }
  r.roto = roto; r.peor = peorDia; r.holg = holgura; r.pos = maxPos; r.tarde = tarde; r.l = lista(); return r; }
static int pruebas(int ini, int fin) { for (bool diario : {false, true}) { const char *q = diario ? "[con el diario]" : "[noches]"; Suma t; for (int s = ini; s < fin; s++) { Suma r = pareja(s, false, false, diario); t.roto += r.roto; t.nas += r.nas; t.oro += r.oro; t.rot += r.rot; t.tarde += r.tarde; t.frenos += r.frenos; t.metas += r.metas; t.mal += r.mal; t.pos = std::max(t.pos, r.pos); t.peor = std::min(t.peor, r.peor); t.holg = std::min(t.holg, r.holg); }
  ok(t.nas > 10 && t.oro > 10 && t.rot > 30 && !t.roto, "dos graficos: sin cruzar los limites de E8 Pro de 6%", StringFormat("%s (%d mercados: %d Nasdaq, %d oro, %d roturas, peor dia %.2f%%)", q, fin - ini, t.nas, t.oro, t.rot, t.peor));
  ok(t.frenos + t.metas > 0 && !t.mal && !t.tarde, "dos graficos: el freno o el objetivo de uno para a los dos y cierra todo", StringFormat("%s (%d frenos, %d objetivos)", q, t.frenos, t.metas));
  Suma c; for (int s = ini; s < fin; s++) { Suma r = pareja(s, false, true, diario); c.roto += r.roto; c.cobros += r.cobros; c.reanuda += r.reanuda; c.mal += r.mal; c.peor = std::min(c.peor, r.peor); c.pos = std::max(c.pos, r.pos); c.holg = std::min(c.holg, r.holg); }
  t.pos = std::max(t.pos, c.pos); t.holg = std::min(t.holg, c.holg); ok(t.pos == (diario ? 3 : 2) && t.holg > 0, "dos graficos: con varias posiciones a la vez, si saltan todos los stops la cuenta sigue viva", StringFormat("%s (%d a la vez; sobran al menos %.0f de 100000)", q, t.pos, t.holg));
  ok(c.cobros > 5 && c.reanuda > 2 && !c.mal && !c.roto, "dos graficos, fondeada: paran a la vez para cobrar, no operan mientras esperan y siguen al descontarlo", StringFormat("%s (%d cobros, %d reanudan, %d desajustes, %d rotas, peor dia %.2f%%)", q, c.cobros, c.reanuda, c.mal, c.roto, c.peor));
  Suma x = pareja(ini, false, false, diario), y = pareja(ini, true, false, diario); ok(!x.l.empty() && x.l == y.l, "dos graficos: reiniciar MT5 no cambia ninguna operacion", q); } printf("%d de %d pruebas de dos graficos correctas\n", total - malas, total); return malas > 0; }
static std::vector<Bar> leer(const char *f) { std::vector<Bar> v; std::ifstream i(f); std::string s; while (std::getline(i, s)) { Bar b; double t; if (sscanf(s.c_str(), "%lf,%lf,%lf,%lf,%lf", &t, &b.o, &b.h, &b.l, &b.c) == 5) { b.t = (datetime)t; v.push_back(b); } } return v; }
static int real(char **a) {   // examen y, al aprobar, cuenta fondeada hasta poder pedir el primer cobro
  auto n = leer(a[2]), o = leer(a[3]); datetime ini = atol(a[4]); double u = atof(a[5]); std::string sis = a[6]; auto hay = [&](char x) { return sis.find(x) != std::string::npos; }; hayO = hay('O') || hay('o');
  N::InpMarco = O::InpMarco = PERIOD_H1; N::InpMinutoCierre = O::InpMinutoCierre = 59; N::InpMinutoNoche = O::InpMinutoNoche = 0; N::InpCuenta = N::E8_PRO_6; O::InpCuenta = O::E8_PRO_6; if (sis.find('8') != std::string::npos) { N::InpCuenta = N::E8_PRO; O::InpCuenta = O::E8_PRO; } N::InpCobrar = O::InpCobrar = u; N::InpDiario = hay('N'); O::InpDiario = hay('O'); N::InpNoche = hay('n'); O::InpNoche = hay('o'); if (!hay('R')) N::InpMaxOpsDia = 0;
  auto lista = [] { if (getenv("OPS")) for (auto &x : W.deals) if (x.type < 2) fprintf(stderr, "%ld,%s,%d,%.2f,%.4f,%.2f\n", (long)x.t, x.nota.c_str(), (int)x.entry, x.px, x.vol, x.profit); };   // OPS=1: lista de operaciones, examen incluido
  if (hay('5') || hay('d')) { CAP = hay('5') ? 5000 : 10000; contratos = true; }
  size_t i = 0, j = 0; W = Mundo(); nueva(n[0].t); datetime arranca = ini, dia = 0, aprobada = 0, pedible = 0; std::string fin = "sigue"; double g = 0; int ops = 0;
  while (i < n.size() || j < o.size()) { datetime t = std::min(i < n.size() ? n[i].t : INT64_MAX, j < o.size() ? o[j].t : INT64_MAX); const Bar *x = i < n.size() && n[i].t == t ? &n[i++] : nullptr, *y = j < o.size() && o[j].t == t ? &o[j++] : nullptr;
    if (t / 86400 != dia) { if (vivo) for (auto &p : W.pos) p.open *= p.type ? 1 : 1 + 0.0002 * (t / 86400 - dia); dia = t / 86400; }   // financiación nocturna
    if (!vivo && t >= arranca) { nueva(t); encender(); } bool antes = roto; velas(x, y, 3600, vivo); if (!vivo) continue; if (roto && !antes && getenv("DET")) fprintf(stderr, "ROTA %s hora %ld equity %.0f base %.0f\n", TimeToString(t, 1).c_str(), (long)(t % 86400 / 3600), W.equity(), N::gC.base);
    if (roto) { fin = "ROTA"; break; }
    if (N::gBloqueo == N::BLOQ_PERDIDA || W.balance < N::SueloTotal(true) + 0.0033 * CAP) { if (W.pos.empty()) { fin = "parada"; break; } }
    if (!aprobada && N::gBloqueo == N::BLOQ_OBJETIVO) { aprobada = t; ops = 0; lista(); N::InpCuenta = (N::ENUM_CUENTA)(N::InpCuenta + 1); O::InpCuenta = (O::ENUM_CUENTA)(O::InpCuenta + 1); arranca = (t / 86400 + 4) * 86400; vivo = false; W.gv.clear(); N::gBloqueo = N::LIBRE; O::gBloqueo = O::LIBRE; continue; }
    if (aprobada && t % 86400 == 23 * 3600) { if (!pedible && W.equity() >= CAP * (1.001 + u / 100)) pedible = t; if (W.balance >= CAP * (1 + u / 100)) { fin = "cobra"; g = (W.balance / CAP - 1) * 100; break; } } }
  lista();
  auto d = [&](datetime t) { return t ? (long)((t - ini) / 86400) : -1; }; printf("%s %s aprueba %ld cobra %ld cerrandoAMano %ld g %.1f peorDia %.2f\n", TimeToString(ini, 1).c_str(), fin.c_str(), d(aprobada), fin == "cobra" ? d(W.now) : -1, d(pedible), g, peorDia); return 0; }
int main(int c, char **a) { std::string m = c > 1 ? a[1] : ""; if (m == "pruebas") return pruebas(c > 2 ? atoi(a[2]) : 0, c > 3 ? atoi(a[3]) : 6); if (m == "real" && c > 6) return real(a); return 2; }
