// Ejecuta el bot real:  bot escenarios | bot backtest calentamiento.csv base.csv TF [Input=valor ...]
#include BOT_CPP
#include <fstream>
#include <random>
#include <sstream>
#include <iostream>
struct Bar { datetime t; double o, h, l, c; };
static std::vector<Bar> leer(const std::string &f) { std::vector<Bar> v; std::ifstream i(f); std::string s; while (std::getline(i, s)) { Bar b; if (sscanf(s.c_str(), "%ld,%lf,%lf,%lf,%lf", (long *)&b.t, &b.o, &b.h, &b.l, &b.c) == 5) v.push_back(b); } return v; }
static void series() { for (int k : {5, 60, 1440}) W.tf[k]; W.tf[(int)InpMarco]; }
static double minEq = 1e18, peorDia = 0; static bool rotoFirma = false, abiertaTarde = false; static int maxOps = 0; static std::vector<std::pair<datetime, double>> eqDia;
static void tick(datetime t, double px, bool ea) {
  W.precio(t, px); W.servidor(); if (!ea) return; OnTick();
  double e = W.equity(); minEq = std::min(minEq, e); if (e < SueloDiario(false) || e < SueloTotal(false)) rotoFirma = true;
  peorDia = std::min(peorDia, (e - gC.base) / gC.inicial * 100);
  if (!W.pos.empty() && (t % 86400 >= 22 * 3600 + 45 * 60 || t / 86400 != W.pos[0].t / 86400)) abiertaTarde = true;
  maxOps = std::max(maxOps, gC.opsHoy);
}
static void barra(const Bar &b, int seg, bool ea) {
  bool bajaPrimero = W.pos.empty() ? b.c >= b.o : W.pos[0].type == 0;   // con posición, primero lo adverso
  double p[4] = {b.o, bajaPrimero ? b.l : b.h, bajaPrimero ? b.h : b.l, b.c};
  for (int k = 0; k < 4; k++) tick(b.t + (k * (seg - 1)) / 3, p[k], ea);
}
// Backtest: el precio recorre la vela sin saltos; solo hay hueco entre velas
static void barraContinua(const Bar &b, int seg) {
  W.continuo = false; tick(b.t, b.o, true); W.continuo = true;
  bool bajaPrimero = W.pos.empty() ? b.c >= b.o : W.pos[0].type == 0; double p[4] = {b.o, bajaPrimero ? b.l : b.h, bajaPrimero ? b.h : b.l, b.c};
  for (int k = 0; k < 3; k++) for (int j = 1; j <= 10; j++) tick(b.t + (k * 10 + j) * (seg - 1) / 30, p[k] + (p[k + 1] - p[k]) * j / 10, true);
}
static std::vector<Bar> azar(unsigned sem, int dias, double volDia, double colas, double deriva = 0) {   // paseo aleatorio M5 con colas y volatilidad cambiante
  std::mt19937 g(sem); std::student_t_distribution<double> st(colas); std::normal_distribution<double> n; std::vector<Bar> v; double p = 20000, vol = volDia; datetime d = 1704067200;
  for (int k = 0; k < dias; k++, d += 86400) { int w = (d / 86400 + 4) % 7; if (w == 0 || w == 6) continue; vol = std::clamp(vol * exp(0.15 * n(g)), volDia / 3, volDia * 3); p *= exp(0.2 * vol * n(g));
    for (int i = 12; i < 288; i++) { Bar b{d + i * 300, p, p, p, p}; for (int j = 0; j < 4; j++) { p *= exp(deriva / 1100 + vol / sqrt(276 * 4 * 1.6) * st(g)); b.h = std::max(b.h, p); b.l = std::min(b.l, p); } b.c = p; v.push_back(b); } }
  return v; }
static int finSesion = 0; // para las pruebas en que el mercado cierra antes
static void mundo(double dep = 100000) { W = Mundo(); if (finSesion) W.finSesion = finSesion; W.tick = 0.01; W.spread = 1.5; series(); minEq = 1e18; peorDia = 0; rotoFirma = abiertaTarde = false; maxOps = 0; W.now = 1704067200 + 3600; W.deposito(dep); }
static int malas = 0, total = 0;
static void ok(bool c, const char *n, const std::string &x = "") { total++; if (!c) malas++; printf("%s  %s %s\n", c ? "OK   " : "FALLA", n, x.c_str()); }
static bool enLog(const char *s) { for (auto &l : W.log) if (l.find(s) != std::string::npos) return true; return false; }
static int entradas() { int n = 0; for (auto &d : W.deals) n += d.type < 2 && d.entry == 0; return n; }
static const int CAL = 90 * 276 * 5 / 7;                                                // velas de calentamiento
static size_t arrancar(const std::vector<Bar> &v, size_t hasta = CAL) { size_t i = 0; for (; i < v.size() && (i < hasta || v[i].t / 86400 == v[i - 1].t / 86400); i++) barra(v[i], 300, false); OnInit(); return i; }
static void posicion(int tipo, double vol, double sl, double tp, long magic) { double px = tipo ? W.bid : W.ask; ulong t = W.tk++; W.pos.push_back({t, magic, _Symbol, W.now, tipo, px, sl, tp, vol, "x"}); W.deals.push_back({W.tk++, W.now, tipo ? 1 : 0, 0, magic, 0, 0, px, vol, t, "x"}); }
static std::map<std::string, double> porDefecto;
static const double porDefectoRiesgo = InpRiesgo;
static int escenarios() {
  InpDiario = false; InpCobrar = 0; InpEstrategia = REBOTE; InpRiesgo = 0.5; InpCuenta = FTMO_2STEP_FASE1;
  auto base = azar(1, 130, 0.012, 4);
  { // 1. Estrés: muchos mercados inventados; nunca se cruza un límite de la firma
    int rotos = 0, tarde = 0, ops = 0, mo = 0, paradas = 0; double peor = 0;
    for (int s = 0; s < 40; s++) { mundo(); W.desliz = 1; auto v = azar(100 + s, 400, 0.008 + 0.0006 * (s % 20), 3.0 + s % 3); size_t i = arrancar(v); for (; i < v.size(); i++) barra(v[i], 300, true); rotos += rotoFirma; tarde += abiertaTarde; ops += entradas(); mo = std::max(mo, maxOps); peor = std::min(peor, peorDia); paradas += gBloqueo >= BLOQ_PERDIDA; }
    ok(ops > 2000 && !rotos, "estres: 40 mercados sin cruzar limites de la firma", StringFormat("(%d operaciones, peor dia %.2f%%, %d paradas definitivas)", ops, peor, paradas));
    ok(!tarde, "nunca queda posicion abierta tras la hora de cierre"); ok(mo <= InpMaxOpsDia, "respeta el maximo de operaciones al dia"); }
  { // 2. Freno diario con una posición sin control de tamaño y reanudación al día siguiente
    mundo(); size_t i = arrancar(base); tick(W.now + 60, W.bid, true); double p0 = W.bid; posicion(0, 10, p0 * 0.9, 0, 5); datetime d0 = gC.inicioDia; for (int k = 1; k < 600; k++) tick(W.now + 1, p0 - k, true);
    ok(W.pos.empty() && gBloqueo == BLOQ_DIA, "freno diario: cierra y bloquea el dia"); ok(!rotoFirma && peorDia > -2.1, "freno diario salta antes que la firma", StringFormat("(peor %.2f%%)", peorDia));
    OnDeinit(0); OnInit(); ok(gBloqueo == BLOQ_DIA, "el bloqueo diario sobrevive a un reinicio"); tick(d0 + 86400 + 60, p0, true); ok(gBloqueo == LIBRE, "al dia siguiente se reanuda"); ok(fabs(gC.base - W.balance) < 1e-6, "la referencia diaria se actualiza"); (void)i; }
  { // 3. Freno total permanente
    mundo(); arrancar(base); for (int d = 0; d < 6 && gBloqueo < BLOQ_PERDIDA; d++) { datetime t = gC.inicioDia + 86400 + 7200; tick(t, 20000, true); posicion(0, 10, 15000, 0, 5); for (int k = 1; k < 400 && !W.pos.empty(); k++) tick(t + k, 20000 - k, true); }
    ok(gBloqueo == BLOQ_PERDIDA && W.equity() > 90000 && W.equity() < 92500, "freno total antes del 10%", StringFormat("(equity %.0f)", W.equity())); OnDeinit(0); OnInit(); tick(W.now + 5 * 86400, 20000, true); ok(gBloqueo == BLOQ_PERDIDA, "el freno total es permanente");
    W.balance = 99000; OnDeinit(0); OnInit(); ok(gBloqueo == BLOQ_PERDIDA, "y sigue guardado aunque la equity se recupere"); InpBorrarBloqueo = true; OnInit(); InpBorrarBloqueo = false; tick(W.now + 1, 20000, true); ok(gBloqueo == LIBRE, "solo se quita con InpBorrarBloqueo"); }
  { // 4. Objetivo
    mundo(); arrancar(base); tick(W.now + 60, 20000, true); posicion(0, 30, 19950, 0, 5); for (int k = 1; k < 500 && !W.pos.empty(); k++) tick(W.now + 1, 20000 + k, true); tick(W.now + 1, 20400, true);
    ok(gBloqueo == BLOQ_OBJETIVO && W.balance >= 110000, "objetivo: cierra con el balance por encima", StringFormat("(balance %.0f)", W.balance)); }
  auto correr = [&](std::function<void(size_t)> f, size_t fin = 0) { size_t i = arrancar(base); size_t n = fin ? std::min(base.size(), i + fin) : base.size(); for (; i < n; i++) { if (f) f(i); barra(base[i], 300, true); } };
  auto lista = [&] { std::string s; for (auto &d : W.deals) if (d.type < 2) s += StringFormat("%ld %ld %.2f %.2f|", (long)d.t, d.entry, d.px, d.vol); return s; };
  mundo(); correr(nullptr); std::string ref = lista(); int nref = entradas(); datetime primera = 0; for (auto &d : W.deals) if (d.type < 2 && !primera) primera = d.t;
  ok(nref > 10, "la serie de referencia genera operaciones", StringFormat("(%d)", nref));
  { mundo(); correr([&](size_t i) { if (i % 37 == 0) { tick(base[i].t - 1, W.bid, true); OnDeinit(0); OnInit(); } }); ok(lista() == ref, "reiniciar MT5 cada 3 horas no cambia ninguna operacion"); }
  { // Arrancar justo cuando acaba de cerrar una vela con señal: esa señal ya es pasado
    mundo(); size_t i = arrancar(base); OnDeinit(0); int n0 = 0; for (; i < base.size() && base[i].t + 300 <= primera; i++) barra(base[i], 300, false); W.precio(primera, base[i].o); OnInit(); tick(primera, base[i].o, true); n0 = entradas(); ok(n0 == 0, "al arrancar no entra en una senal anterior al arranque"); }
  { InpOperarL1 = InpOperarL2 = false; mundo(); correr(nullptr); bool solo3 = entradas() > 0; for (auto &d : W.deals) if (d.type < 2 && d.nota != "3N L3") solo3 = false; InpOperarL1 = InpOperarL2 = true; ok(solo3, "los interruptores por nivel funcionan"); }
  { InpMaxSenales = 5; InpMaxOpsDia = 1; mundo(); W.valor = 0.0001; correr(nullptr); std::map<long, int> pd; int mx = 0; for (auto &d : W.deals) if (d.type < 2 && d.entry == 0) mx = std::max(mx, ++pd[d.t / 86400]); bool lim = enLog("ximo de operaciones"); InpMaxSenales = 1; InpMaxOpsDia = 3; ok(mx == 1 && lim, "corta al llegar al maximo de operaciones del dia"); }
  { // 5. Riesgo por operación
    mundo(); double peor = 0; size_t k0 = 0; correr([&](size_t) { for (; k0 < W.deals.size(); k0++) { auto &d = W.deals[k0]; if (d.type < 2 && d.entry == 0) for (auto &p : W.pos) if (p.tk == d.pos) peor = std::max(peor, fabs(p.open - p.sl) * p.vol); } }); ok(peor > 300 && peor <= 501, "riesgo por operacion <= 0,5% del balance inicial", StringFormat("(max %.0f de 100000)", peor)); }
  { mundo(); correr([&](size_t i) { if (W.pos.empty()) { posicion(0, 0.01, 0, 0, 5); } (void)i; }, 276 * 15); ok(entradas() > 0 && enLog("ya hay una posici"), "no se mezcla con una posicion manual del mismo simbolo"); }
  { // 6. Noticias
    mundo(); W.tester = false; W.news = {{primera + 180, 3, "USD"}}; correr(nullptr); ok(enLog("noticia") && lista().find(std::to_string(primera)) == std::string::npos, "no entra con noticia de alto impacto cerca");
    mundo(); W.tester = false; W.news = {{primera + 180, 2, "USD"}, {primera + 180, 3, "EUR"}}; correr(nullptr); ok(lista() == ref, "ignora noticias de otro impacto o moneda");
    mundo(); W.tester = false; W.calFalla = true; correr(nullptr); ok(entradas() == 0 && enLog("calendario no disponible"), "si falla el calendario no entra");
    InpCuenta = FTMO_2STEP_FONDEADA; mundo(); W.tester = false; W.news = {{primera + 900, 3, "USD"}}; correr(nullptr); datetime sal = 0; for (auto &d : W.deals) if (d.type < 2 && d.entry == 1 && !sal) sal = d.t; ok(sal > 0 && sal <= primera + 900 - 120, "cuenta fondeada: cierra antes de la noticia", StringFormat("(%ld s antes)", (long)(primera + 900 - sal)));
    mundo(); W.tester = false; correr([&](size_t) { if (!W.pos.empty()) W.calFalla = true; }, 0); bool cerro = false; for (auto &d : W.deals) if (d.type < 2 && d.entry == 1 && d.t < primera + 300) cerro = true; ok(entradas() == 1 && !cerro, "un fallo del calendario no cierra la posicion abierta"); InpCuenta = FTMO_2STEP_FASE1; }
  { // 7. Mercado cerrado: no bombardea el servidor (límite FTMO: 2.000 peticiones/día)
    mundo(); arrancar(base); tick(W.now + 60, 20000, true); posicion(0, 10, 15000, 0, 5); W.mercado = false; int r0 = W.requests; for (int k = 0; k < 80000; k++) tick(W.now + 1, 19700, true); ok(W.requests - r0 < 500 && W.requests > r0, "reintentos de cierre espaciados", StringFormat("(%d peticiones en 22 h)", W.requests - r0)); W.mercado = true; for (int k = 0; k < 400; k++) tick(W.now + 1, 19700, true); ok(W.pos.empty(), "y cierra en cuanto abre el mercado"); }
  { // 8. Sesión que cierra antes
    mundo(); W.finSesion = 20 * 3600; bool tarde = false; correr([&](size_t) { if (!W.pos.empty() && W.now % 86400 > 20 * 3600 - 300) tarde = true; }); ok(!tarde && entradas() > 5, "cierra 10 min antes si el simbolo cierra antes"); bool dos = false; for (auto &d : W.deals) if (d.type < 2 && d.entry == 0 && d.t % 86400 > 18 * 3600) dos = true; ok(!dos && enLog("menos de 2 horas"), "no abre en las 2 horas previas al cierre del mercado"); }
  { // 9. Cuentas: balance inicial, trailing, retiros
    InpCuenta = FTMO_1STEP; mundo(); arrancar(base); tick(W.now + 60, 20000, true); posicion(0, 10, 19000, 20200, 5); for (int k = 1; k < 210; k++) tick(W.now + 1, 20000 + k, true); double b = W.balance; ok(fabs(SueloTotal(false) - 90000) < 1, "1-Step: el suelo no sube durante el dia"); tick(gC.inicioDia + 86400 + 60, 20000, true); ok(b > 101500 && fabs(SueloTotal(false) - (b - 10000)) < 1, "1-Step: el suelo sube con el balance a cierre", StringFormat("(%.0f)", SueloTotal(false))); InpCuenta = FTMO_2STEP_FASE1;
    CargarReglas(); ok(gC.inicial == 100000, "detecta el balance inicial"); W.balance -= 1000; W.deals.push_back({W.tk++, W.now, DEAL_TYPE_BALANCE, 0, 0, -1000, 0, 0, 0, 0, ""}); W.gv.clear(); gC.inicioDia = 0; ReconstruirCuenta(); ok(gC.inicial == 100000 && fabs(gC.base - W.balance) < 1e-6, "un retiro no cuenta como perdida del dia"); }
  { mundo(); W.algo = false; correr(nullptr); ok(entradas() == 0, "con el trading automatico apagado no opera"); }
  InpEstrategia = ROTURA; InpRiesgo = porDefectoRiesgo;
  { // 10. Rotura: dirección, stop, una al día, horas y cierre
    mundo(); correr(nullptr); int n = 0, mal = 0; std::map<long, int> pd; for (auto &d : W.deals) if (d.type < 2) { long s = d.t % 86400; if (d.entry == 0) { n++; pd[d.t / 86400]++; if (d.nota != "3N Rotura" || s < 18 * 3600 || s >= 21 * 3600 + 300 || s % 3600 >= 300) mal++; } else if (s >= 22 * 3600 + 45 * 60 + 300) mal++; } int mx = 0; for (auto &x : pd) mx = std::max(mx, x.second);
    ok(n > 5 && !mal && mx == 1, "rotura: una al dia, entre 18:00 y 21:00 y cerrada el mismo dia", StringFormat("(%d operaciones)", n)); }
  { // Día plano y salto conocido: el resultado se puede calcular a mano
    double dist = 0; auto llano = [&](double salto, int hora, int dias = 60) { mundo(); dist = 0; std::vector<Bar> v; datetime d = 1704067200; for (int k = 0; k < dias; k++, d += 86400) { int w = (d / 86400 + 4) % 7; if (w == 0 || w == 6) continue; double alt = (k % 2 ? 1.004 : 0.996); for (int i = 12; i < 288; i++) { double p = 20000 * (i >= 204 ? alt : 1.0); v.push_back({d + i * 300, p, p + 1, p - 1, p}); } }
      size_t i = arrancar(v, v.size()); (void)i; while (((d / 86400 + 4) % 7) % 6 == 0) d += 86400; for (int j = 12; j < 288; j++) { double p = j * 300 >= hora * 3600 ? 20000 * (1 + salto) : 20000; barra({d + j * 300, p, p + 1, p - 1, p}, 300, true); if (!dist && !W.pos.empty()) dist = fabs(W.pos[0].open - W.pos[0].sl); } };
    auto prim = [&]() -> Deal * { for (auto &d : W.deals) if (d.type < 2 && d.entry == 0) return &d; return nullptr; };
    llano(0.003, 18); bool a = prim(); llano(-0.003, 18); ok(!a && !prim(), "rotura: dentro de la banda (0,3% con ruido de 0,4%) no entra");
    llano(0.006, 18); a = prim(); llano(-0.006, 18); ok(a != (prim() != nullptr), "rotura: el cierre anterior de Nueva York ensancha la banda solo por su lado");
    llano(0.02, 18, 49); ok(!prim(), "rotura: en festivo de EE. UU. (19/2/2024) no entra");
    llano(0.02, 18); Deal *e = prim(); ok(e && e->type == 0 && e->t % 86400 >= 19 * 3600 && e->t % 86400 < 19 * 3600 + 300, "rotura al alza: compra al cerrar la hora", e ? StringFormat("(%ld:%02ld)", (long)(e->t % 86400 / 3600), (long)(e->t % 3600 / 60)) : ""); ok(dist > 155 && dist < 175, "rotura: el stop queda a 1 sigma como maximo", StringFormat("(%.0f puntos)", dist)); ok(!enLog("descartada"), "rotura: una sola senal al dia");
    finSesion = 23 * 3600; llano(0.02, 20); bool f = prim() || !enLog("menos de 2 horas"); InpCuenta = E8_PRO; llano(0.02, 20); bool g = prim(); InpCuenta = FTMO_2STEP_FASE1; finSesion = 0; ok(!f && g, "si el mercado cierra a las 23:00, a las 21:00 entra en E8 y no en FTMO (regla de las 2 horas)");
    llano(-0.02, 19); e = prim(); ok(e && e->type == 1, "rotura a la baja: vende"); llano(0.02, 21); ok(!prim(), "rotura despues de las 21:00: no entra"); }
  { mundo(); double peor = 0; size_t k0 = 0; correr([&](size_t) { for (; k0 < W.deals.size(); k0++) { auto &d = W.deals[k0]; if (d.type < 2 && d.entry == 0) for (auto &p : W.pos) if (p.tk == d.pos) peor = std::max(peor, fabs(p.open - p.sl) * p.vol); } }); ok(peor > 600 && peor <= gR.riesgo * 1000 + 1, "rotura: riesgo dentro del configurado", StringFormat("(max %.0f de 100000)", peor)); }
  { mundo(); correr(nullptr); std::string r = lista(); mundo(); correr([&](size_t i) { if (i % 37 == 0) { tick(base[i].t - 1, W.bid, true); OnDeinit(0); OnInit(); } }); ok(lista() == r && !r.empty(), "rotura: reiniciar MT5 cada 3 horas no cambia ninguna operacion"); }
  { int rotos = 0, tarde = 0, ops = 0; double peor = 0; for (int k = 0; k < 5; k++) { InpCuenta = std::vector<ENUM_CUENTA>{FTMO_1STEP, FTMO_INSTANT, FTMO_2STEP_FASE1, E8_PRO_FONDEADA, THE5ERS_FASE1}[k]; for (int s = 0; s < 14; s++) { mundo(); W.desliz = 1; auto v = azar(300 + s, 400, 0.008 + 0.001 * s, 3.0 + s % 3); size_t i = arrancar(v); for (; i < v.size(); i++) barra(v[i], 300, true); rotos += rotoFirma; tarde += abiertaTarde; ops += entradas(); peor = std::min(peor, peorDia); } } InpCuenta = FTMO_2STEP_FASE1;
    ok(ops > 1000 && !rotos && !tarde, "rotura: 70 mercados sin cruzar limites (1-Step, Instant, 2-Step, E8 Pro y The5ers)", StringFormat("(%d operaciones, peor dia %.2f%%)", ops, peor)); }
  InpEstrategia = REBOTE; InpRiesgo = 0.5;
  { // 11. Festivos y medias sesiones de EE. UU.
    auto f = [](const char *s) { int y, m, d; sscanf(s, "%d.%d.%d", &y, &m, &d); std::tm t{}; t.tm_year = y - 1900; t.tm_mon = m - 1; t.tm_mday = d; return (datetime)timegm(&t) + 15 * 3600; }; int mal = 0;
    for (auto s : {"2025.1.20", "2025.2.17", "2025.5.26", "2025.6.19", "2025.7.3", "2025.7.4", "2025.9.1", "2025.11.27", "2025.11.28", "2025.12.24", "2025.12.25", "2026.1.1", "2026.1.19", "2026.2.16", "2026.5.25", "2026.6.19", "2026.7.3", "2026.9.7", "2026.11.26", "2026.11.27", "2026.12.24", "2027.7.5", "2027.12.24", "2028.1.17"}) if (!FestivoUSA(f(s))) { mal++; printf("   falta %s\n", s); }
    for (auto s : {"2025.1.21", "2025.7.2", "2025.7.7", "2025.10.13", "2025.11.11", "2025.12.26", "2026.1.2", "2026.7.2", "2026.7.6", "2026.12.23", "2026.12.31"}) if (FestivoUSA(f(s))) { mal++; printf("   sobra %s\n", s); }
    ok(!mal, "festivos y medias sesiones de EE. UU.");
    // Reinicio diario de FTMO: medianoche de Praga = 01:00 del servidor, 02:00 si solo EE. UU. está en verano
    CargarReglas(); mal = 0; for (auto &x : std::vector<std::pair<const char *, int>>{{"2026.3.6", 1}, {"2026.3.9", 2}, {"2026.3.27", 2}, {"2026.3.30", 1}, {"2026.7.15", 1}, {"2026.10.23", 1}, {"2026.10.26", 2}, {"2026.10.30", 2}, {"2026.11.2", 1}, {"2026.12.10", 1}}) if ((InicioDiaFirma(f(x.first)) % 86400) / 3600 != x.second) { mal++; printf("   mal %s\n", x.first); } ok(!mal, "FTMO: el dia se reinicia a medianoche de Praga tambien en las semanas de cambio de hora"); }
  { // 12. Instant: el suelo total sube en cuanto se cierra en maximos
    InpCuenta = FTMO_INSTANT; mundo(); arrancar(base); tick(W.now + 60, 20000, true); posicion(0, 10, 19000, 20100, 5); for (int k = 1; k < 110; k++) tick(W.now + 1, 20000 + k, true); double b = W.balance; ok(b > 100500 && fabs(SueloTotal(false) - (b - 10000)) < 1 && fabs((gC.base - SueloDiario(false)) - 3000) < 1, "Instant: suelo total movil al momento y diaria del 3%", StringFormat("(%.0f)", SueloTotal(false))); InpCuenta = FTMO_1STEP_FONDEADA; OnInit(); ok(gR.objetivo == 0 && gR.diaria == 3 && gR.movil && gR.cerrarNoticias, "1-Step fondeada: sin objetivo, diaria 3% y cierra antes de noticias"); InpCuenta = FTMO_2STEP_FASE1; }
  { // 13. Cerca del freno total ya no abre, y lo dice
    mundo(); W.balance = 92100; arrancar(base); gC.inicial = 100000; W.tester = false; gUltimoPanel = 0; tick(W.now + 60, 20000, true); ok(gBloqueo == LIBRE && W.panel.find("SIN MARGEN") != std::string::npos, "avisa cuando ya no queda margen para operar"); mundo(); arrancar(base); W.tester = false; gUltimoPanel = 0; tick(W.now + 60, 20000, true); ok(W.panel.find("activo") != std::string::npos, "y dice activo cuando si lo hay"); }
  InpEstrategia = ROTURA; InpRiesgo = 0;
  { // 14. E8 Pro: riesgo recomendado, tope del 2% al dia, y el suelo pasa al balance inicial tras el primer cobro
    auto maximo = [&] { mundo(); double peor = 0; size_t k0 = 0; correr([&](size_t) { for (; k0 < W.deals.size(); k0++) { auto &d = W.deals[k0]; if (d.type < 2 && d.entry == 0) for (auto &p : W.pos) if (p.tk == d.pos) peor = std::max(peor, fabs(p.open - p.sl) * p.vol); } }); return peor; }; InpCuenta = E8_PRO; double ex = maximo(); InpCuenta = E8_PRO_FONDEADA; double fo = maximo(); ok(ex > 1700 && ex <= 2002 && fo > 1000 && fo <= 1502, "E8 Pro: arriesga como mucho el 2% en el examen y el 1,5% en la fondeada", StringFormat("(max %.0f y %.0f de 100000)", ex, fo));
    InpCuenta = E8_PRO; mundo(); arrancar(base); tick(W.now + 60, 20000, true); posicion(0, 10, 19900, 0, 5); for (int k = 1; k < 1200 && !W.pos.empty(); k++) tick(W.now + 1, 20000 + k, true); ok(gBloqueo == BLOQ_OBJETIVO && W.balance > 108000, "E8 Pro, examen: sin tope diario, puede aprobar en un dia", StringFormat("(balance %.0f)", W.balance)); InpTopeDia = 2; CargarReglas(); ok(gR.topeDia == 2, "E8 Pro, examen: el tope diario se puede poner a mano"); InpTopeDia = 0; InpCuenta = E8_PRO_FONDEADA;
    mundo(); arrancar(base); tick(W.now + 60, 20000, true); posicion(0, 10, 19900, 0, 5); for (int k = 1; k < 400 && !W.pos.empty(); k++) tick(W.now + 1, 20000 + k, true); ok(gBloqueo == BLOQ_DIA && W.balance > 101900 && W.balance < 102100, "E8 Pro fondeada: para el dia al ganar el 2%", StringFormat("(balance %.0f)", W.balance));
    ok(fabs(SueloTotal(false) - 92000) < 1 && fabs(gC.base - SueloDiario(false) - 2500) < 1, "E8 Pro: limites del 8% fijo y del 2,5% diario");
    InpCuenta = E8_PRO_FONDEADA; auto retiro = [&](double x) { W.balance -= x; W.deals.push_back({W.tk++, W.now, DEAL_TYPE_BALANCE, 0, 0, -x, 0, 0, 0, 0, ""}); W.gv.clear(); gC.inicioDia = 0; ReconstruirCuenta(); };
    mundo(); arrancar(base); CargarReglas(); tick(W.now + 60, 20000, true); posicion(0, 10, 19900, 20150, 5); for (int k = 1; k < 200 && !W.pos.empty(); k++) tick(W.now + 1, 20000 + k, true); retiro(30); bool a = fabs(SueloTotal(false) - 92000) < 1; retiro(735); ok(a && fabs(SueloTotal(false) - 100000) < 1 && gC.inicial == 100000 && gBloqueo == LIBRE, "E8 Pro fondeada: tras cobrar, el suelo es el balance inicial; un ajuste pequeno no cuenta", StringFormat("(suelo %.0f)", SueloTotal(false)));
    tick(W.now + 60, 20000, true); posicion(0, 10, 19000, 0, 5); for (int k = 1; k < 400 && !W.pos.empty(); k++) tick(W.now + 1, 20000 - k, true); ok(gBloqueo == BLOQ_PERDIDA && W.balance > 100000, "E8 Pro fondeada: el freno salta antes de volver al balance inicial", StringFormat("(balance %.0f)", W.balance)); }
  { // 15. The5ers: cierra antes de las noticias tambien en el examen
    InpCuenta = THE5ERS_FASE1; mundo(); correr(nullptr); datetime p1 = 0; for (auto &d : W.deals) if (d.type < 2 && !p1) p1 = d.t; ok(gR.riesgo == 1.0 && gR.objetivo == 10 && gR.diaria == 3 && !gR.movil, "The5ers: reglas de la fase 1");
    mundo(); W.tester = false; W.news = {{p1 + 1800, 3, "USD"}}; correr(nullptr); datetime sal = 0; for (auto &d : W.deals) if (d.type < 2 && d.entry == 1 && !sal) sal = d.t; ok(p1 > 0 && sal > 0 && sal <= p1 + 1800 - 120, "The5ers: cierra antes de la noticia", StringFormat("(%ld s antes)", (long)(p1 + 1800 - sal))); }
  { // 16. Hora de Nueva York: en un servidor como el de FTMO siempre son las 16; en otro avisa y no opera
    int mal = 0; mundo(); W.tester = false; for (datetime t = 1735689600; t < 1735689600 + 730L * 86400; t += 43200 + 3600) { if ((t / 86400 + 4) % 7 % 6 == 0) continue; W.now = t; W.desfase = 0; mal += HoraRealNY() != 16; W.desfase = -2; mal += HoraRealNY() != 14; W.desfase = 1; mal += HoraRealNY() != 17; } ok(!mal, "hora de apertura de Nueva York correcta en 2025 y 2026, verano e invierno (lunes a viernes)", StringFormat("(%d fallos)", mal));
    InpCuenta = E8_PRO; mundo(); W.tester = false; correr(nullptr); int n = entradas(); mundo(); W.tester = false; W.desfase = -1; correr(nullptr); gUltimoPanel = 0; tick(W.now + 1, W.bid, true); ok(n > 0 && entradas() == 0 && W.panel.find("InpHoraNY en 15") != std::string::npos && enLog("la hora no cuadra"), "si la hora del servidor no cuadra avisa y no opera"); }
  InpDiario = true; InpEstrategia = ROTURA; InpRiesgo = 0; InpCuenta = E8_PRO_6_FONDEADA;
  const size_t LARGO = 135 * 276; auto base2 = azar(5, 400, 0.012, 4);   // el diario pide 120 días de historial
  auto correr2 = [&](std::function<void(size_t)> f) { size_t i = arrancar(base2, LARGO); for (; i < base2.size(); i++) { if (f) f(i); barra(base2[i], 300, true); } };
  { // 17. Sistema diario: horas, dirección, tamaño, convivencia con la rotura y límites de la firma
    int rotos = 0, nd = 0, nr = 0, mal = 0, contra = 0, juntas = 0, noches = 0; double peor = 0, rmax = 0, rmin = 1e9, suma = 0;
    for (int s = 0; s < 32; s++) { mundo(); W.desliz = 1; auto v = azar(700 + s, 520, 0.008 + 0.0004 * s, 3.0 + s % 3); size_t i = arrancar(v, LARGO), k0 = W.deals.size();
      for (; i < v.size(); i++) { if (W.pos.empty()) { W.continuo = false; barra(v[i], 300, true); } else barraContinua(v[i], 300); int di = 0, ro = 0;   // con posición, el precio recorre la vela; los huecos entre velas y días se mantienen
        if (W.pos.size() == 2) { double q = 0; for (auto &p : W.pos) q += (p.open - p.sl) * p.vol; suma = std::max(suma, q); } for (auto &p : W.pos) { bool d = p.magic == InpMagico + 1; (d ? di : ro)++; if (d && p.type) mal++; if (d && p.t / 86400 != W.now / 86400) noches++; } if (di > 1 || ro > 1) mal++; if (di && ro) { juntas++; for (auto &p : W.pos) contra += p.type; }
        for (; k0 < W.deals.size(); k0++) { auto &d = W.deals[k0]; if (d.type > 1 || d.entry) continue; if (d.nota == "3N Diario") { nd++; long h = d.t % 86400; mal += h < 23 * 3600 || h >= 23 * 3600 + 3000; for (auto &p : W.pos) if (p.tk == d.pos) { double r = (p.open - p.sl) * p.vol; rmax = std::max(rmax, r); rmin = std::min(rmin, r); } } else nr++; } }
      rotos += rotoFirma; peor = std::min(peor, peorDia); }
    ok(nd > 150 && nr > 150 && !rotos, "diario + rotura: 32 mercados sin cruzar limites en E8 Pro de 6%", StringFormat("(%d diarias, %d roturas, peor dia %.2f%%)", nd, nr, peor));
    ok(!mal && noches > 0, "diario: solo compra, una posicion, entra entre 23:00 y 23:50 y la mantiene varios dias"); ok(juntas > 0 && !contra, "rotura y diario coinciden, pero nunca en direcciones opuestas", StringFormat("(%d velas a la vez)", juntas)); ok(rmax <= 1515 && rmin >= 290, "diario: riesgo como mucho del 1,5%", StringFormat("(%.0f a %.0f de 100000)", rmin, rmax)); ok(suma > 1500 && suma <= 2300, "los dos stops juntos en el Nasdaq no llegan al 2,5% diario", StringFormat("(max %.0f)", suma)); }
  auto diarias = [&] { std::string s; for (auto &d : W.deals) if (d.type < 2 && (d.nota == "3N Diario" || d.entry)) s += StringFormat("%ld %ld %.2f|", (long)d.t, d.entry, d.px); return s; };
  auto nDia = [&] { int n = 0; for (auto &d : W.deals) n += d.type < 2 && !d.entry && d.nota == "3N Diario"; return n; };
  { mundo(); correr2(nullptr); std::string r = diarias(); int n = nDia(); mundo(); correr2([&](size_t i) { if (i % 41 == 0) { tick(base2[i].t - 1, W.bid, true); OnDeinit(0); OnInit(); } }); ok(n > 0 && diarias() == r, "diario: reiniciar MT5 no cambia ninguna operacion", StringFormat("(%d)", n)); }
  { // Las reglas del diario, con cierres hechos a mano y a mitad de mes
    auto regla = [](std::vector<double> fin, bool oro, double deriva) { MArr<double> c; MArr<datetime> t; datetime d = 1747260000; int n = 0; std::reverse(fin.begin(), fin.end());   // 14/5/2025 a las 22:00
      while (n < 250) { if ((d / 86400 + 4) % 7 % 6 && !FestivoUSA(d)) { c.v.push_back(n < (int)fin.size() ? fin[n] : 100 * (1 - deriva * n) + (n % 2 ? 0.1 : -0.1)); t.v.push_back(d); n++; } d -= 86400; } bool q; double sd; return CalcularDiario(c, t, 250, oro, q, sd) && sd > 0 && q; };
    ok(regla({100, 99, 98}, false, 0) && regla({100, 99, 98, 98.2}, false, 0) && !regla({100, 101, 102}, false, 0) && !regla({100, 99, 98, 101}, false, 0) && !regla({}, false, 0), "diario en el Nasdaq: compra tras la caida, aguanta y vende sobre la media de 5 dias");
    std::vector<double> baja; for (int i = 0; i < 22; i++) baja.push_back(103 - i * 0.5);
    ok(regla({101, 102, 103}, true, 0.001) && regla({103, 102, 101.5}, true, 0.001) && !regla(baja, true, 0.001) && !regla({}, true, -0.001), "diario en el oro: compra en maximo de 55 dias y vende en minimo de 20"); }
  { // Mercado plano: solo entra por cambio de mes, el último día hábil, y sale al cierre del tercero
    std::string guia; mundo(); std::vector<Bar> v; datetime d = 1704067200; std::mt19937 g(3); std::normal_distribution<double> n; double x = 0; for (int k = 0; k < 560; k++, d += 86400) { int w = (d / 86400 + 4) % 7; if (w == 0 || w == 6) continue; x = k % 2 ? 0.002 : -0.002; for (int i = 12; i < 288; i++) { double p = 20000 * (1 - 0.0004 * k + x * (i - 12) / 276.0); v.push_back({d + i * 300, p, p + 1, p - 1, p}); } }
    _Symbol = "XAUUSD"; W = Mundo(); mundo(); size_t i = arrancar(v, 260 * 276); for (; i < v.size(); i++) barra(v[i], 300, true); int mal = 0, e = 0; for (auto &q : W.deals) if (q.type < 2) { MqlDateTime f; TimeToStruct(q.t, f); if (!q.entry) { e++; if (!UltimoDelMes(q.t)) mal++; } else if (f.day < 3 || f.day > 7) mal++; guia += StringFormat("%d/%d%s ", f.day, f.mon, q.entry ? ")" : "("); }
    ok(e >= 4 && !mal, "cambio de mes: compra el ultimo dia habil y vende en el tercero del siguiente", guia); }
  { // Oro: solo el sistema diario; en otro símbolo o con otra cuenta, apagado y avisado
    _Symbol = "GOLD"; mundo(); auto v = azar(12, 700, 0.01, 4, 0.004); size_t i = arrancar(v, 300 * 276); for (; i < v.size(); i++) barra(v[i], 300, true); W.tester = false; gUltimoPanel = 0; tick(W.now + 1, W.bid, true); ok(nDia() > 0 && nDia() == entradas() && W.panel.find("en el oro no se usa") != std::string::npos, "en el oro solo opera el sistema diario", StringFormat("(%d)", entradas()));
    _Symbol = "NAS100"; InpCuenta = FTMO_1STEP; mundo(); correr2(nullptr); W.tester = false; gUltimoPanel = 0; tick(W.now + 1, W.bid, true); ok(!nDia() && entradas() > 0 && W.panel.find("no se usa con esta cuenta") != std::string::npos, "en FTMO y The5ers el diario queda apagado y lo dice");
    InpCuenta = E8_PRO_6_FONDEADA; _Symbol = "GER40"; mundo(); correr2(nullptr); ok(!nDia(), "en otros simbolos el diario no opera"); _Symbol = "NAS100"; W.cobertura = false; }
  { mundo(); W.cobertura = false; bool doble = false; correr2([&](size_t) { doble |= W.pos.size() > 1; }); ok(!doble && nDia() > 0, "en una cuenta netting nunca hay dos posiciones en el simbolo"); }
  { InpCuenta = E8_PRO_6; mundo(); arrancar(base); ok(fabs(SueloTotal(false) - 94000) < 1 && gR.objetivo == 6 && gR.riesgo == 2.0 && fabs(gC.base - SueloDiario(true) - 2200) < 1 && SueloTotal(true) > 94500, "E8 Pro de 6%: objetivo y limite del 6%"); tick(W.now + 60, 20000, true); W.balance = 106050; tick(W.now + 1, 20000, true); ok(gBloqueo == BLOQ_OBJETIVO, "E8 Pro de 6%: se para al llegar al objetivo"); InpCuenta = E8_PRO_6_FONDEADA; CargarReglas(); ok(gR.retiroFija && gR.objetivo == 0 && gR.riesgo == 1.5 && gR.topeDia == 2.0 && gR.freno == 2.0, "E8 Pro de 6% fondeada: sin objetivo y suelo fijo tras cobrar"); InpCuenta = E8_PRO_6; }
  { // Parar a cobrar: cierra al llegar, no opera mientras espera, sobrevive a un reinicio y sigue solo cuando la firma descuenta el cobro
    InpCuenta = E8_PRO_6_FONDEADA; InpCobrar = 1.1; mundo(); arrancar(base); tick(W.now + 60, 20000, true); posicion(0, 10, 19900, 0, 5); for (int k = 1; k < 400 && !W.pos.empty(); k++) tick(W.now + 1, 20000 + k, true); double b1 = W.balance;
    ok(gBloqueo == BLOQ_COBRO && b1 >= 101100 && b1 < 101400, "E8 fondeada: al llegar al +1,1% cierra todo y espera el cobro", StringFormat("(balance %.0f)", b1));
    OnDeinit(0); gBloqueo = LIBRE; OnInit(); size_t n0 = W.deals.size(); auto v = azar(77, 12, 0.012, 4); datetime mas = (W.now / 86400 / 7 + 1) * 7 * 86400 - v[0].t / 86400 / 7 * 7 * 86400; int velas = 0; for (auto &x : v) { x.t += mas; if (x.t > W.now) { barra(x, 300, true); velas++; } } bool quieto = velas > 1000 && gBloqueo == BLOQ_COBRO && W.deals.size() == n0;
    double x = (W.balance - 100000) / 2; W.balance -= x; W.deals.push_back({W.tk++, W.now, DEAL_TYPE_BALANCE, 0, 0, -x, 0, 0, 0, 0, ""}); tick(W.now + 1, W.bid, true); double b2 = W.balance;
    ok(quieto && gBloqueo == LIBRE && fabs(MetaCobro() - b2 - 1100) < 1 && fabs(SueloTotal(false) - 100000) < 1, "E8 fondeada: no opera mientras espera, ni al reiniciar; tras el cobro sigue y cuenta desde ahi", StringFormat("(siguiente cobro en %.0f)", MetaCobro()));
    gC.inicial = gC.refCobro = 10000; ok(fabs(MetaCobro() - 10255) < 0.01, "E8 fondeada: en cuentas pequenas espera a llegar al cobro minimo de 100"); InpCobrar = 0; mundo(); arrancar(base); tick(W.now + 60, 20000, true); posicion(0, 10, 19900, 0, 5); for (int k = 1; k < 170; k++) tick(W.now + 1, 20000 + k, true); bool sinParar = gBloqueo == LIBRE && !W.pos.empty(); InpCobrar = 1.1; InpCuenta = E8_PRO_6; CargarReglas(); ok(sinParar && gR.cobro == 0, "parar a cobrar se apaga con 0 y no existe en el examen"); InpCobrar = 0; InpCuenta = E8_PRO_6_FONDEADA; }
  { // Examen con el 2%: 40 cuentas; con posición abierta el precio recorre la vela y los huecos entre velas se mantienen
    int rotos = 0, metas = 0, ops = 0; double peor = 0, suma = 0, diar = 0; for (int s = 0; s < 40; s++) { InpCuenta = s % 2 ? E8_PRO : E8_PRO_6; mundo(); W.desliz = 1; auto v = azar(3000 + s, 330, 0.009 + 0.0002 * s, 3.0 + s % 3); size_t i = arrancar(v, LARGO); for (; i < v.size() && gBloqueo != BLOQ_OBJETIVO && gBloqueo != BLOQ_PERDIDA; i++) { if (W.pos.empty()) { W.continuo = false; barra(v[i], 300, true); } else barraContinua(v[i], 300); for (auto &p : W.pos) if (p.magic == InpMagico + 1) diar = std::max(diar, (p.open - p.sl) * p.vol); if (W.pos.size() == 2) { double q = 0; for (auto &p : W.pos) q += (p.open - p.sl) * p.vol; suma = std::max(suma, q); } } rotos += rotoFirma; metas += gBloqueo == BLOQ_OBJETIVO; ops += entradas(); peor = std::min(peor, peorDia); }
    ok(!rotos && metas > 5 && ops > 300 && suma > 0 && suma <= 2300 && diar > 1000 && diar <= 1520, "examen de E8 Pro con el 2%: 40 cuentas sin cruzar limites; el diario del Nasdaq se queda en el 1,5%", StringFormat("(%d operaciones, %d aprueban, peor dia %.2f%%, stops juntos %.0f)", ops, metas, peor, suma)); InpCuenta = E8_PRO_6_FONDEADA; }
  { // Freno con InpCerrarTodo apagado: cierra las dos posiciones propias y respeta la ajena
    InpCerrarTodo = false; mundo(); arrancar(base); tick(W.now + 60, 20000, true); posicion(0, 5, 15000, 0, InpMagico); posicion(0, 5, 15000, 0, InpMagico + 1); posicion(0, 0.01, 15000, 0, 5); for (int k = 1; k < 400; k++) tick(W.now + 1, 20000 - k, true); ok(W.pos.size() == 1 && W.pos[0].magic == 5 && gBloqueo == BLOQ_DIA, "el freno cierra rotura y diario, y respeta la manual si se pide"); InpCerrarTodo = true; }
  printf("\n%d de %d pruebas correctas\n", total - malas, total); return malas ? 1 : 0;
}
int main(int c, char **a) {
  if (c < 2) return 2; std::string m = a[1]; if (m == "escenarios") return escenarios();
  if (m == "senales") { // lista de señales del bot sobre una serie aleatoria
    InpDiario = false; InpMaxOpsDia = InpMaxPerdidasDia = 1000; InpRiesgo = 0.01; InpFrenoTotal = 90; InpFrenoDiario = 90; InpCuenta = PERSONALIZADA; InpObjetivo = 0; InpPerdidaDiaria = InpPerdidaTotal = 99; if (c > 3) InpEstrategia = (ENUM_ESTRATEGIA)atoi(a[3]); auto v = azar(atoi(a[2]), 260, 0.012, 4); mundo(); size_t i = arrancar(v); std::map<datetime, int> s; size_t l = W.log.size(), q = W.deals.size();
    for (; i < v.size(); i++) { barra(v[i], 300, true); for (; l < W.log.size(); l++) if (W.log[l].find("descartada") != std::string::npos) s[v[i].t - 300] = W.log[l].find("compra") != std::string::npos ? 1 : -1; for (; q < W.deals.size(); q++) if (W.deals[q].entry == 0) s[v[i].t - 300] = W.deals[q].type == 0 ? 1 : -1; }
    for (auto &x : s) printf("%ld %d\n", (long)x.first, x.second); return 0; }
  auto cal = leer(a[2]), base = leer(a[3]); InpMarco = (ENUM_TIMEFRAMES)atoi(a[4]); double sp = 1.5, ds = 0.5; double dep = 100000;
  for (int i = 5; i < c; i++) { std::string s = a[i]; size_t e = s.find('='); std::string k = s.substr(0, e); double x = atof(s.substr(e + 1).c_str()); if (k == "oro") _Symbol = "XAUUSD"; else if (k == "spread") sp = x; else if (k == "desliz") ds = x; else PonInput(k, x); }
  mundo(dep); W.deals.clear(); W.balance = 0; W.spread = sp; W.desliz = ds; if (!base.empty()) W.now = (cal.empty() ? base : cal)[0].t - 86400; W.deposito(dep);
  for (auto &b : cal) if (b.t < base[0].t) barra(b, 3600, false);
  size_t i = 0; if (cal.empty()) for (; i < base.size() && base[i].t < base[0].t + 45 * 86400; i++) barra(base[i], InpMarco * 60, false);
  OnInit(); for (; i < base.size(); i++) barraContinua(base[i], InpMarco * 60);
  std::map<ulong, Deal> ab; for (auto &d : W.deals) if (d.type < 2) { if (d.entry == 0) ab[d.pos] = d; else { auto &o = ab[d.pos]; printf("%ld,%ld,%s,%d,%.2f,%.2f,%.2f\n", (long)o.t, (long)d.t, o.nota.c_str(), o.type == 0 ? 1 : -1, o.px, d.px, d.profit + d.com + o.com); } }
  fprintf(stderr, "balance=%.0f roto=%d peorDia=%.2f%% bloqueo=%d\n", W.balance, rotoFirma, peorDia, gBloqueo); return 0;
}
