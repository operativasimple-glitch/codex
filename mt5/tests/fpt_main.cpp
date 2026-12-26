// Ejecuta FPT_Bot.mq5 real sobre velas de 1 minuto:  fpt velas.csv spread [Input=valor ...]
// velas.csv: hora del servidor (Nueva York + 7 h),apertura,máximo,mínimo,cierre. Imprime cada operación y el resumen.
#include BOT_CPP
#include <fstream>
// A un paso de la meta tiene que seguir operando, y al llegar, pararse
static int limites() {
  W.tester = true; W.now = 1795800000; W.deposito(10000); int mal = 0; struct { double saldo; bool opera; const char *que; } C[] = {{10000, true, "cuenta nueva"}, {10992, true, "a 0,08% de la meta"}, {11000, false, "meta conseguida"}, {9080, true, "al 9,2% de pérdida"}, {9060, false, "al 9,4% de pérdida"}};
  for (auto &c : C) { W.balance = c.saldo; Cuenta(); gInicial = 10000; double r = Riesgo(); bool ok = (r > 0) == c.opera && r <= InpRiesgo + 1e-9 && c.saldo - r * 100 >= 9000; mal += !ok; printf("%s %s: riesgo %.2f%%, %s\n", ok ? "OK   " : "FALLA", c.que, r, gEstado.c_str()); }
  W.balance = 9800; gHoy = -200; gPerdHoy = 1; { double b = Riesgo(); bool ok = b > 0 && b + 2 <= InpDiaria; mal += !ok; printf("%s tras perder un 2%% hoy: riesgo %.2f%%\n", ok ? "OK   " : "FALLA", b); } gPerdHoy = 2; { bool ok = Riesgo() == 0; mal += !ok; printf("%s dos pérdidas hoy: %s\n", ok ? "OK   " : "FALLA", gEstado.c_str()); }
  return mal; }
int main(int n, char **a) {
  if (n == 2 && !strcmp(a[1], "limites")) return limites();
  std::ifstream f(a[1]); std::string s; W.tf[1]; W.spread = atof(a[2]); W.tester = true; W.continuo = true;
  for (int i = 3; i < n; i++) { std::string x = a[i]; auto j = x.find('='); PonInput(x.substr(0, j), atof(x.c_str() + j + 1)); }
  bool ini = false; double peorDia = 0, minimo = 1e18, pico = 0, caida = 0, baseDia = 0; long dia = -1;
  while (std::getline(f, s)) {
    long t; double o, h, l, c; if (sscanf(s.c_str(), "%ld,%lf,%lf,%lf,%lf", &t, &o, &h, &l, &c) != 5) continue;
    if (!ini) { W.now = t; W.deposito(10000); OnInit(); ini = true; }
    if (t / 86400 != dia) { dia = t / 86400; baseDia = W.balance; }
    // El tick de apertura decide; después, primero el lado malo para la posición abierta
    auto paso = [&](long q, double p) { W.precio(q, p); W.servidor(); OnTick(); double e = W.equity(); minimo = std::min(minimo, e); pico = std::max(pico, e); caida = std::max(caida, pico - e); peorDia = std::min(peorDia, e - baseDia); };
    paso(t, o); bool corta = !W.pos.empty() && W.pos[0].type; paso(t + 15, corta ? h : l); paso(t + 30, corta ? l : h); paso(t + 59, c); OnTimer(); }
  std::map<ulong, Deal> in; for (auto &d : W.deals) if (d.type < 2) { if (d.entry == DEAL_ENTRY_IN) in[d.pos] = d; else { Deal &e = in[d.pos]; printf("%ld,%s,%s,%.2f,%ld,%.2f,%.2f\n", (long)e.t, e.type ? "venta" : "compra", d.nota.c_str() + 4, e.px, (long)d.t, d.px, d.profit); } }
  fprintf(stderr, "%s\npeor día %.2f%%, mayor caída %.2f%%\n", W.panel.c_str(), peorDia / 100, caida / 100); for (size_t i = 0; i < W.log.size() && getenv("VER"); i++) fprintf(stderr, "%s\n", W.log[i].c_str());
}
