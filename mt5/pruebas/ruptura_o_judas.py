#!/usr/bin/env python3
"""¿Ruptura buena o Judas swing? Lo que se sabe cuando cierra la vela que rompe la primera vela de Nueva York, en VTI desde 2008.
uso: ruptura_o_judas.py [carpeta]   (los mismos datos que apertura.py)
Ruptura: la vela que rompe cierra fuera del rango. Posible Judas: cierra otra vez dentro. Judas: antes de las 10:30 de Nueva York cruza también el otro lado."""
import sys, numpy as np, apertura as A
if len(sys.argv) > 1: A.DIR = sys.argv[1]
JUDAS = 630; C = 1e-4
def lee(V, hasta=JUDAS):
    """(lado que rompe primero: 1, -1, 0 ninguno o 2 los dos en la misma vela; vela que rompe; ¿cierra fuera?; vela en la que cruza al otro lado o None). Solo rupturas antes de las 10:00"""
    _, _, h, l, _, _ = V[0]
    for k, (t, O, H, L, Cl, _) in enumerate(V[1:], 1):
        if t >= 600: break
        if H > h and L < l: return 2, k, False, k
        if H > h or L < l:
            s = 1 if H > h else -1
            return s, k, Cl > h if s > 0 else Cl < l, next((j for j in range(k + 1, len(V)) if V[j][0] < hasta and (V[j][3] < l if s > 0 else V[j][2] > h)), None)
    return 0, None, False, None
def sigue(P, t0, s, e, st, tg, sale=900):
    """Una posición s abierta en e a la hora t0: su resultado en R"""
    r = s * (e - st); u = e
    if r <= 4e-4 * e: return None
    for t, O, H, L, Cl, _ in P:
        if t < t0: continue
        if t >= sale: break
        if s * ((L if s > 0 else H) - st) <= 0: return s * ((O if s * (O - st) < 0 else st) - e) / r - C * e / r
        if s * ((H if s > 0 else L) - tg) >= 0: return s * ((O if s * (O - tg) > 0 else tg) - e) / r - C * e / r
        u = Cl
    return s * (u - e) / r - C * e / r
def linea(n, X):
    y = np.array([x[1] for x in X]); p = [np.mean([v for d, v in X if a <= d < b] or [np.nan]) for a, b in zip(A.CORTES, A.CORTES[1:])]
    print(f'{n:58s}{len(y):5d} {y.mean():+.2f} t {y.mean() / y.std() * len(y) ** .5:+4.1f}  ' + ' '.join(f'{z:+.2f}' for z in p))
if __name__ == '__main__':
    G, M = A.sesiones(); R = {x[0]: x for x in A.regla(G, M)}; N = {}; T = {}; ant = []; cuenta = lambda n, x: N.setdefault(n, []).append(x); pon = lambda n, d, y: y is not None and T.setdefault(n, []).append((d, y))
    for d, V in G.items():
        _, o, h, l, c, v = V[0]; ok = len(ant) >= 14; alto = ok and v > 1.3 * sum(ant[-14:]) / 14; ant.append(v)
        if not ok or h - l <= 4e-4 * h: continue
        s, k, fuera, j = lee(V); P = M.get(d, V)
        if s in (1, -1):
            q = 'cierra fuera' if fuera else 'cierra dentro'; cuenta('todos los días, ' + q, j is not None)
            if d in R and k == R[d][4]: cuenta('días de señal, ' + q, j is not None)
            nv, ot = (h, l) if s > 0 else (l, h); t, _, H, L, Cl, _ = V[k]; ex = H if s > 0 else L
            if not fuera and abs(ex - Cl) > 2e-4 * Cl: pon('Posible Judas: ir en contra a su cierre, stop en la mecha', d, sigue(P, t + 5, -s, Cl, ex, Cl - s * 2 * abs(ex - Cl)))
            if j:
                w = max(x[2] for x in V[k:j]) if s > 0 else min(x[3] for x in V[k:j]); x = next((x for x in P if x[0] >= V[j][0] and (x[3] < ot if s > 0 else x[2] > ot)), None)
                if x: e = min(ot, x[1]) if s > 0 else max(ot, x[1]); pon('Judas: entrar al cruzar el otro lado, stop en el extremo', d, sigue(P, x[0] + (1 if d in M else 5), -s, e, w, e - s * 2 * abs(e - w)))
        else: cuenta('rompe los dos lados en la misma vela' if s else 'no rompe antes de las 10:00', 0)
        if d in R:
            _, s, y, r, k, e = R[d]; t, _, _, _, Cl, _ = V[k]; nv, ot = (h, l) if s > 0 else (l, h); st = e - s * r * e; fuera = s * (Cl - nv) > 0
            pon('Señal: la regla tal cual', d, y); pon(f'Señal: la vela que rompe cierra {"fuera" if fuera else "dentro"}', d, y)
            dentro = [x for x in P if x[0] >= t and x[0] < t + 5]; vivo = sigue(dentro, next((x[0] for x in dentro if (x[2] > nv if s > 0 else x[3] < nv)), t) + (1 if d in M else 0), s, e, st, e + 2 * s * r * e) if dentro else None
            acabada = any(s * ((x[3] if s > 0 else x[2]) - st) <= 0 or s * ((x[2] if s > 0 else x[3]) - e - 2 * s * r * e) >= 0 for x in dentro if x[0] > min((z[0] for z in dentro if (z[2] > nv if s > 0 else z[3] < nv)), default=t)) or vivo is None
            pon('Señal: salirse si la vela que rompe cierra dentro', d, y if fuera or acabada else s * (Cl - e) / (r * e) - C / r)
            if fuera: pon('Señal: esperar a que cierre fuera y entrar ahí', d, sigue(P, t + 5, s, Cl, ot, Cl + 2 * s * abs(Cl - ot)))
    print('Cuántas acaban en Judas antes de las 10:30 de Nueva York'); [print(f'{n:45s}{len(N[n]):5d}' + (f'  {100 * np.mean(N[n]):.0f}%' if ',' in n else '')) for n in sorted(N)]
    print('\nResultado en R: operaciones, media, t; y media en 2008-11, 2012-15, 2016-19, 2020-ene 2025, desde el 20/1/2025'); [linea(n, T[n]) for n in sorted(T)]
