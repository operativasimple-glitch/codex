#!/usr/bin/env python3
"""Power of Three y Judas Swing en el Nasdaq desde el 20 de enero de 2025, por separado y juntos (la regla de ../nasdaq.md).
uso: judas.py [carpeta]   (precios de 1 hora de Yahoo, los dos últimos años; necesita numpy y pandas; tarda unos segundos)
Nada decide con un dato que aún no existía. Las columnas de la matriz son horas de Nueva York desde las 18:00 de la víspera."""
import os
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np, pandas as pd
import oro
from oro import AHORA, COSTE, DIR, INICIO, JU, P3, baja, corre, dias, hora, judas, po3, res
INDICES = ['NQ=F', 'ES=F', 'YM=F', 'RTY=F']; fin_ = lambda c: hora(c + 1) if c < 23 else hora(0)   # hora central -> columna que empieza a esa hora

def senal(A, a, asia=19, lejos=.1, tope=10):
    """Asia: desde las 'asia' hasta las 23:00 centrales. Después barre un lado, alejándose 'lejos' ATR de la apertura de las 23:00, y una vela de 1 h cierra de vuelta al otro lado"""
    H, L, C = A['h'][a], A['l'][a], A['c'][a]; i0, j0 = fin_(asia), fin_(23); o = A['o'][a, j0]; m = lejos * A['atr'][a]
    if o != o or m != m or not np.isfinite(H[i0:j0]).any(): return
    hi, lo = np.nanmax(H[i0:j0]), np.nanmin(L[i0:j0]); xh, xl = -9e9, 9e9
    for k in range(j0, fin_(tope)):
        if C[k] != C[k]: continue
        xh, xl = max(xh, H[k]), min(xl, L[k]); up, dn = xh > hi and xh - o >= m, xl < lo and o - xl >= m
        if up and dn: return
        if up and C[k] < o: return k, -1, xh, o
        if dn and C[k] > o: return k, 1, xl, o

def regla(A, coste, mira=6, cierre=15, obj=None, modo='mira', sube=None, **kw):
    """modo 'mira': solo entra a la hora de mirar, si la señal ya salió, el stop sigue intacto y el precio sigue al lado bueno. 'todas': entra en cada señal, a cualquier hora. 'nada': control, sin manipulación"""
    R = []; e0 = fin_(mira) - 1; F = fin_(cierre); O, H, L, C = (A[q] for q in 'ohlc')
    for a in range(max(21, int(np.searchsorted(A['d'].values, np.datetime64(INICIO)))), len(A['d'])):
        z = senal(A, a, **kw)
        if modo == 'nada':
            o = O[a, fin_(23)]
            if z and z[0] <= e0 or not o == o or not C[a, e0] == C[a, e0] or C[a, e0] == o: continue
            k = e0; s = 1 if C[a, k] > o else -1; sl = C[a, k] - s * .3 * A['atr'][a]
        else:
            if not z: continue
            k, s, sl, o = z
            if modo == 'mira':
                if k > e0 or any((L[a, q] <= sl) if s > 0 else (H[a, q] >= sl) for q in range(k + 1, e0 + 1)) or not s * (C[a, e0] - o) > 0: continue
                k = e0
        if k >= F - 1: continue
        e = y = C[a, k]; r = s * (e - sl)
        if not r > max(coste * e * 2, .03 * A['atr'][a]): continue
        for q in range(k + 1, F):
            if C[a, q] != C[a, q]: continue
            if s * ((L if s > 0 else H)[a, q] - sl) <= 0: y = sl if s * (O[a, q] - sl) > 0 else O[a, q]; break
            if obj and s * ((H if s > 0 else L)[a, q] - e) >= obj * r: y = e + s * obj * r; break
            y = C[a, q]
            if sube and s * (y - e) >= sube * r: sl = e
        R.append((A['d'][a], (s * (y - e) - coste * e) / r, s, r))
    return pd.DataFrame(R, columns=['t', 'r', 's', 'pts']).astype({'t': 'datetime64[ns]', 'r': float})

def cobro(x, D, riesgo, q, n=3000):
    """FTMO 1-Step: +10%, límite del 10% que sube con el saldo, mejor día 50%; luego cobro con +1% a las 2 semanas. Baraja trozos de 21 días; q = parte de la ventaja que queda"""
    g = np.random.default_rng(1); v = pd.Series(x.r.values - x.r.mean() * (1 - q), x.t).reindex(D).values; out = []
    for _ in range(n):
        s = np.concatenate([v[i:i + 21] for i in g.integers(0, len(v) - 21, 12)]); b = pico = mejor = 0.; fase = ini = 0; fin = 999
        for t, z in enumerate(s):
            if z == z: w = z * min(riesgo, (b - pico + 9.9) / 1.05); b += w; mejor = max(mejor, w); pico = max(pico, b)
            if b <= pico - 9.8: break
            if fase == 0 and b >= 10 and mejor <= b / 2: fase = 1; ini = t; b = pico = mejor = 0.
            elif fase and t - ini >= 10 and b >= 1 and mejor <= b / 2: fin = t; break
        out.append(fin)
    return [np.mean(np.array(out) < d) for d in (42, 126, 252)]
def suerte(N, c, D, n=1500):
    """Todas las versiones de la familia (hora de mirar, inicio de Asia, distancia, con y sin objetivo de 2R): qué hacen las mejores de 2025 en 2026, y cuántas veces el azar daría una tan buena"""
    F = {(h, l, s, o): regla(N, c, mira=h, lejos=l, asia=s, obj=o or None).groupby('t').r.mean().reindex(D) for h in range(3, 11) for l in (0, .05, .1, .15, .2) for s in (17, 18, 19, 20) for o in (0, 2)}
    F = {k: x for k, x in F.items() if x.count() >= 30}; V = np.array([x.values for x in F.values()]).T; y = D.values < np.datetime64('2026-01-01'); a, b = np.nanmean(V[y], 0), np.nanmean(V[~y], 0); m = np.argsort(-a)[:10]
    t = lambda X: np.nanmean(X, 0) / np.nanstd(X, 0, ddof=1) * np.sqrt((~np.isnan(X)).sum(0)); Z = V - np.nanmean(V, 0); g = np.random.default_rng(1); T = t(V)[list(F).index((6, .1, 19, 0))]
    print(f'\nSuerte: {len(F)} versiones, ganan {np.mean(np.nanmean(V, 0) > 0):.0%}; todas: 2025 {a.mean():+.2f}R, 2026 {b.mean():+.2f}R; las 10 mejores de 2025: {a[m].mean():+.2f}R y en 2026 {b[m].mean():+.2f}R; el azar da una igual de buena el {np.mean([np.nanmax(t(Z[g.integers(0, len(Z), len(Z))])) >= T for _ in range(n)]):.0%} de las veces')
def carga(m): return m, dias(m)
def suelta(A): return [corre(A, po3 if n == 'PO3' else judas, arg, s, o, COSTE['NQ=F']) for n, arg, s, o in P3 + JU]
if __name__ == '__main__':
    os.makedirs(DIR, exist_ok=True)
    with ThreadPoolExecutor(4) as ex: list(ex.map(baja, INDICES))
    with ProcessPoolExecutor(4) as ex: A = dict(ex.map(carga, INDICES)); X = list(ex.map(suelta, [A['NQ=F']]))[0]
    N = A['NQ=F']; c = COSTE['NQ=F']; otros = lambda **k: pd.concat([regla(A[m], COSTE[m], **k) for m in INDICES[1:]]); par = lambda n, **k: print(f'{n:44s} Nasdaq {res(regla(N, c, **k))} | otros 3 {res(otros(**k))}')
    print('POR SEPARADO, solo Nasdaq')
    for nom, L in (('Power of Three', X[:len(P3)]), ('Judas Swing', X[len(P3):])):
        L = [x for x in L if len(x) >= 30]; print(f'  {nom}: {len(L)} versiones, media {np.mean([x.r.mean() for x in L]):+.2f}R, ganan los dos años {np.mean([x.r[x.t < "2026"].mean() > 0 and x.r[x.t >= "2026"].mean() > 0 for x in L]):.0%}')
    x = regla(N, c); e = x.r.cumsum().values; m = p = 0
    for v in x.r: m = m + 1 if v <= 0 else 0; p = max(p, m)
    print('\nJUNTAS, una mirada a las 6:00 centrales'); par('La regla'); print(f'  suma {e[-1]:+.0f}R, peor caída {(np.maximum.accumulate(np.maximum(e, 0)) - e).max():.0f}R, racha {p}, sin las 3 mejores {x.r.sort_values()[:-3].mean():+.2f}R, stop {x.pts.median():.0f} puntos, compras {res(x[x.s > 0])}, ventas {res(x[x.s < 0])}')
    M = x.r.groupby(x.t.dt.to_period('M')).agg(['sum', 'size']); print('  por mes:', ' '.join(f'{k.strftime("%m/%y")}:{v:+.1f}({q})' for k, v, q in zip(M.index, M['sum'], M['size']))); print('  cada uno:', ' | '.join(f'{m[:-2]} {res(regla(A[m], COSTE[m]))}' for m in INDICES[1:])); print('  desde el 6/12/2026:', x[x.t >= '2026-12-06'][['t', 'r']].round(2).values.tolist())
    print('\nMirando a otra hora')
    for h in range(3, 11): par(f'  {h}:00', mira=h)
    print('\nSi cambias algo'); par('  Entrar en cada señal, a cualquier hora', modo='todas'); par('  Seguir la medianoche sin manipulación', modo='nada')
    for n, k in {'Objetivo 1R': dict(obj=1.), 'Objetivo 2R': dict(obj=2.), 'Objetivo 3R': dict(obj=3.), 'Stop a la entrada al ganar 1R': dict(sube=1.), 'Cerrar a las 11:00': dict(cierre=11), 'Cerrar a las 13:00': dict(cierre=13)}.items(): par('  ' + n, **k)
    print(f'  Costes dobles y triples                      {res(regla(N, 2 * c))} | {res(regla(N, 3 * c))}')
    V = [(l, s, regla(N, c, lejos=l, asia=s), otros(lejos=l, asia=s)) for l in (0, .05, .1, .15) for s in (17, 18, 19, 20)]; print(f'\nVecinas ({len(V)}: Asia desde 17 a 20 h, alejarse 0 a 0,15 ATR): ganan los dos años en el Nasdaq {sum(a.r[a.t < "2026"].mean() > 0 and a.r[a.t >= "2026"].mean() > 0 for _, _, a, _ in V)}, y de media en los otros tres {sum(b.r.mean() > 0 for _, _, _, b in V)}'); print('  ' + ' '.join(f'{l}/{s}h:{a.r.mean():+.2f}/{b.r.mean():+.2f}' for l, s, a, b in V))
    D = N['d'][N['d'] >= INICIO]; suerte(N, c, D); print('\nCobrar en FTMO 1-Step en 2, 6 y 12 meses (toda la ventaja | un tercio | nada)')
    for r in (1., 1.5, 2.): print(f'  riesgo {r}%: ' + ' | '.join(' '.join(f'{y:.0%}' for y in cobro(x, D, r, q)) for q in (1, 1 / 3, 0)))
