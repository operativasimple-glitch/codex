// Rotura de estructura (BOS) y vuelta al hueco (FVG) en la apertura de Nueva York, minuto a minuto. Lo compila y lo usa bos_fvg.py.
// Nada decide con un dato que aún no existía: la orden se pone con la vela cerrada y solo puede entrar desde la siguiente.
// uso: bos_fvg precios.bin coste malla | bos_fvg precios.bin coste lista velas lados zona borde stop filtro [minutos que tardas]
#include <bits/stdc++.h>
using namespace std;
struct Vela { double dia, min, o, h, l, c, v; };
struct Regla { int tf, lados, zona, borde, stop, filtro; };
// zona: 0 cualquier hueco, 1 hueco en la mitad cara del tramo, 2 poco volumen (LVN) entre el 50 y el 79 %, 3 hueco con LVN dentro
// borde: 0 entra al tocarlo, 1 a mitad | stop: 0 hueco + 0,3 ATR, 1 hueco + 1 ATR, 2 extremo del tramo | filtro: 0 nada, 1 a favor de la apertura
struct Op { int dia, min, lado, espera; double e, s, r[7], coste; bool cinco, diez; };
const double META[6] = {1, 2, 3, 5, 10, 1e9};   // r[0..5]; r[6]: mitad a 5, stop a la entrada y resto a 10

vector<Op> corre(const vector<vector<Vela>>& dias, const Regla& g, double coste, int tarda) {
    vector<Op> R;
    for (auto& d : dias) {
        int N = d.size(), lado = 0, caduca = 0, puesta = 0; vector<Vela> V; vector<int> fin;
        for (int i = 0; i < N; i++) {
            int k = ((int)d[i].min - 570) / g.tf;
            if (V.empty() || (int)V.back().min != k) { V.push_back(d[i]); V.back().min = k; fin.push_back(i); }
            else { auto& b = V.back(); b.h = max(b.h, d[i].h); b.l = min(b.l, d[i].l); b.c = d[i].c; b.v += d[i].v; fin.back() = i; }
        }
        double pivB = 0, pivA = 0, E = 0, S = 0, atr = 0; bool hayB = false, hayA = false, hecho = false;
        for (int i = 0; i < (int)V.size() && !hecho; i++) {
            double tr = V[i].h - V[i].l; atr = i ? atr + (tr - atr) / min(i + 1, 14) : tr;
            int ya = (int)d[fin[i]].min, p = i - g.lados, s = 0;
            if (p >= g.lados) {
                bool b = true, a = true;
                for (int j = p - g.lados; j <= p + g.lados; j++) if (j != p) { b &= V[j].l > V[p].l; a &= V[j].h < V[p].h; }
                if (b) { pivB = V[p].l; hayB = true; } if (a) { pivA = V[p].h; hayA = true; }
            }
            if (ya < 660) { if (hayB && V[i].c < pivB) { s = -1; hayB = false; } else if (hayA && V[i].c > pivA) { s = 1; hayA = false; } }
            if (s && (g.filtro == 0 || s * (V[i].c - d[0].o) > 0)) {
                int a = 0; for (int j = 0; j <= i; j++) if (s < 0 ? V[j].h >= V[a].h : V[j].l <= V[a].l) a = j;
                double origen = s < 0 ? V[a].h : V[a].l, punta = s < 0 ? 1e18 : -1e18;
                for (int j = a; j <= i; j++) punta = s < 0 ? min(punta, V[j].l) : max(punta, V[j].h);
                double suelo = min(origen, punta), L = fabs(origen - punta), mitad = (origen + punta) / 2, z1 = 0, z2 = 0; bool hay = false;
                const int K = 24; double P[K] = {0};
                if (L > 0 && g.zona >= 2) for (int q = a ? fin[a - 1] + 1 : 0; q <= fin[i]; q++) {
                    int x = clamp((int)floor((d[q].l - suelo) / L * K), 0, K - 1), y = clamp((int)floor((d[q].h - suelo) / L * K), 0, K - 1);
                    for (int z = x; z <= y; z++) P[z] += d[q].v / (y - x + 1);
                }
                auto lvn = [&](double lo, double hi, double& x, double& y) {
                    int q0 = max(0, (int)ceil((lo - suelo) / L * K - .5)), q1 = min(K - 1, (int)floor((hi - suelo) / L * K - .5)), w = -1;
                    for (int z = q0; z <= q1; z++) if (w < 0 || P[z] < P[w]) w = z;
                    if (w < 0 || P[w] > .8 * accumulate(P, P + K, 0.) / K) return false;
                    x = suelo + w * L / K; y = x + L / K; return true;
                };
                if (L > 0 && g.zona == 2) { double ote = punta + (origen - punta) * .79; hay = lvn(min(mitad, ote), max(mitad, ote), z1, z2); }
                else if (L > 0) for (int j = i; j >= max(a + 1, 2) && !hay; j--) {
                    double g1 = s < 0 ? V[j].h : V[j - 2].h, g2 = s < 0 ? V[j - 2].l : V[j].l, x, y;
                    if (g2 <= g1 || g2 - g1 < .1 * atr || (g.zona >= 1 && s * (mitad - (s < 0 ? g1 : g2)) < 0)) continue;
                    bool lleno = false; for (int q = j + 1; q <= i; q++) lleno |= s < 0 ? V[q].h >= g2 : V[q].l <= g1;
                    if (lleno || (g.zona == 3 && !lvn(g1, g2, x, y))) continue;
                    z1 = g1; z2 = g2; hay = true;
                }
                if (hay) {
                    double lejos = s < 0 ? z2 : z1; E = g.borde ? (z1 + z2) / 2 : s < 0 ? z1 : z2;
                    S = g.stop == 0 ? lejos - s * .3 * atr : g.stop == 1 ? lejos - s * atr : origen - s * .05 * atr;
                    if (s * (E - S) < .25 * atr) S = E - s * .25 * atr;
                    lado = s; puesta = ya; caduca = ya + 30 * g.tf;
                }
            }
            if (!lado) continue;
            int k1 = i + 1 < (int)V.size() ? fin[i + 1] : N - 1;
            for (int k = fin[i] + 1; k <= k1; k++) {
                if (d[k].min < puesta + 1 + tarda) continue;
                if (d[k].min > caduca || d[k].min >= 690) { lado = 0; break; }
                if (!(lado < 0 ? d[k].h > E + 1e-9 : d[k].l < E - 1e-9)) continue;
                int q = lado; lado = 0; double e = q < 0 ? max(E, d[k].o) : min(E, d[k].o), r = q * (e - S);
                if (r <= 0) break;
                Op t{}; t.dia = d[k].dia; t.min = d[k].min; t.lado = q; t.e = e; t.s = S; t.espera = d[k].min - puesta - 1; t.coste = coste * e / r;
                bool viva[6]; fill(viva, viva + 6, true); bool vm = true, media = false, fuera = false;
                auto cierra = [&](double x) { for (int z = 0; z < 6; z++) if (viva[z]) t.r[z] = x; fill(viva, viva + 6, false); if (vm) { t.r[6] = media ? 2.5 + .5 * x : x; vm = false; } fuera = true; };
                if (q < 0 ? d[k].h >= S : d[k].l <= S) cierra(-1);
                for (int j = k + 1; j < N && !fuera; j++) {
                    double mal = q < 0 ? d[j].h : d[j].l, bien = q * ((q < 0 ? d[j].l : d[j].h) - e) / r, abre = q * (d[j].o - e) / r;
                    if (vm && media && q * (mal - e) <= 0) { t.r[6] = 2.5 + .5 * min(0., abre); vm = false; }
                    if (q * (mal - S) <= 0) { cierra(min(-1., abre)); break; }
                    for (int z = 0; z < 6; z++) if (viva[z] && bien >= META[z]) { t.r[z] = META[z]; viva[z] = false; }
                    t.cinco |= bien >= 5; t.diez |= bien >= 10; media |= vm && bien >= 5;
                    if (vm && media && bien >= 10) { t.r[6] = 7.5; vm = false; }
                }
                if (!fuera) cierra(q * (d[N - 1].c - e) / r);
                for (double& x : t.r) x -= t.coste;
                R.push_back(t); hecho = true; break;
            }
        }
    }
    return R;
}
int main(int n, char** v) {
    if (n < 4) return 1;
    ifstream f(v[1], ios::binary); vector<vector<Vela>> D; Vela b;
    while (f.read((char*)&b, sizeof b)) { if (D.empty() || D.back()[0].dia != b.dia) D.emplace_back(); D.back().push_back(b); }
    double coste = atof(v[2]);
    if (string(v[3]) == "malla") {
        vector<Regla> C; for (int tf : {1, 2, 5}) for (int l : {2, 3, 5}) for (int z : {0, 1, 2, 3}) for (int q : {0, 1}) for (int s : {0, 1, 2}) for (int w : {0, 1}) C.push_back({tf, l, z, q, s, w});
        vector<string> O(C.size());
        #pragma omp parallel for schedule(dynamic)
        for (int i = 0; i < (int)C.size(); i++) {
            auto R = corre(D, C[i], coste, 0); ostringstream o; auto& c = C[i];
            for (int z = 0; z < 7; z++) { double s = 0; for (auto& t : R) s += t.r[z]; o << c.tf << ' ' << c.lados << ' ' << c.zona << ' ' << c.borde << ' ' << c.stop << ' ' << c.filtro << ' ' << z << ' ' << R.size() << ' ' << (R.empty() ? 0 : s / R.size()) << '\n'; }
            O[i] = o.str();
        }
        for (auto& x : O) cout << x;
    } else if (n >= 10) {
        Regla c{atoi(v[4]), atoi(v[5]), atoi(v[6]), atoi(v[7]), atoi(v[8]), atoi(v[9])};
        for (auto& t : corre(D, c, coste, n > 10 ? atoi(v[10]) : 0)) { printf("%d %d:%02d %d %.3f %.3f %d %d %d %.4f", t.dia, t.min / 60, t.min % 60, t.lado, t.e, t.s, t.espera, t.cinco, t.diez, t.coste); for (double x : t.r) printf(" %.4f", x); puts(""); }
    }
}
