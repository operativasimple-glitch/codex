#!/usr/bin/env python3
"""Probabilidad de cobrar en FTMO: el bot en una cuenta y la estrategia a mano (oro + Judas) en otra, con los días reales desde el 20 de enero de 2025 barajados en tramos de 10.
uso: cuentas.py [carpeta]   (precios de 1 hora de Yahoo; necesita numpy, pandas y g++; tarda medio minuto)
Cada regla se simula hora a hora con la ventaja que se le supone: a cada operación se le resta una deriva para que su media sea esa. El cálculo de la cuenta está en cuentas.cpp"""
import os, struct, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
import judas as J, oro
AQUI = os.path.dirname(os.path.abspath(__file__)); COSTE = dict(N=.00015, O=.0002, R=.0001, J=.0001)
# ventaja media por operación (R): N noche del Nasdaq, O noche del oro, R rotura, J Judas, G ruptura del oro
SUPUESTOS = {'nada': dict(N=0, O=0, R=0, J=0, G=0), 'Judas es suerte': dict(N=.039, O=.031, R=.062, J=0, G=.18), 'prudente': dict(N=.039, O=.031, R=.062, J=.2, G=.18), 'toda': dict(N=.078, O=.062, R=.124, J=.6, G=.47)}

def festivo(D):
    from pandas.tseries.holiday import AbstractHolidayCalendar, GoodFriday, Holiday, USLaborDay, USMartinLutherKingJr, USMemorialDay, USPresidentsDay, USThanksgivingDay, nearest_workday
    class C(AbstractHolidayCalendar): rules = [Holiday('a', month=1, day=1, observance=nearest_workday), USMartinLutherKingJr, USPresidentsDay, GoodFriday, USMemorialDay, Holiday('j', month=6, day=19, observance=nearest_workday), Holiday('i', month=7, day=4, observance=nearest_workday), USLaborDay, USThanksgivingDay, Holiday('n', month=12, day=25, observance=nearest_workday), Holiday('nb', month=12, day=24), Holiday('ib', month=7, day=3)]
    h = C().holidays(D[0], D[-1]); return D.isin(h.append([h[(h.month == 11)] + pd.Timedelta(days=1)]))

def senales():
    """Todas las señales en una rejilla de día (empieza a las 18:00 de Nueva York) y hora: (día, hora de entrada, sentido, precio, distancia al stop, hora de salida)"""
    NQ = J.dias('NQ=F'); D = NQ['d']; g = oro.contado(); I0 = int(np.searchsorted(D.values, np.datetime64(oro.INICIO))); ix = D.get_indexer((g.index + pd.Timedelta(hours=6)).normalize()); k = (g.index.hour - 18) % 24; GC = {}
    for q in 'ohlc': GC[q] = np.full((len(D), 24), np.nan); GC[q][ix[ix >= 0], k[ix >= 0]] = g[q].values[ix >= 0]
    fuera = festivo(D); E = {q: [] for q in 'NORJ'}; sd = lambda c: (c[1:] / c[:-1] - 1)[-20:].std(ddof=1)
    def sesion(A): o, c = A['o'][:, 15], A['c'][:, 21]; return o, np.nanmax(A['h'][:, 15:22], 1), np.nanmin(A['l'][:, 15:22], 1), c, np.isfinite(o) & np.isfinite(c) & ~fuera
    (o, h, l, c, ok), (_, _, _, cg, okg) = sesion(NQ), sesion(GC); B, BG = np.flatnonzero(ok), np.flatnonzero(okg)
    for d in range(I0, len(D)):
        P = B[B < d][-60:]; e = NQ['o'][d, 0]
        if len(P) >= 21 and e == e:
            cc = c[P]; u = b = 0.
            for x in np.diff(cc): u, b = .5 * u + .5 * max(x, 0), .5 * b + .5 * max(-x, 0)
            i = P[-1]
            if u < .3 * (u + b) or cc[-1] - l[i] < .3 * (h[i] - l[i]): E['N'].append((d, 0, 1, e, sd(cc) * e, 15))
        P = BG[BG < d][-60:]; e = GC['o'][d, 0]
        if len(P) >= 55 and e == e:
            cc = cg[P]
            if cc[-1] / cc[-6] - 1 > 1.5 * sd(cc) or cc[-1] > .99 * cc[-55:].max(): E['O'].append((d, 0, 1, e, 1.25 * sd(cc) * e, 15))
        P = B[B < d][-21:]
        if ok[d] and len(P) == 21:
            s, ap, ce = sd(c[P]), o[d], c[P[-1]]
            for j in range(4):
                x, r = NQ['c'][d, 16 + j], np.mean(np.abs(NQ['c'][P[-14:], 16 + j] / o[P[-14:]] - 1))
                if x != x: break
                g_ = 1 if x > max(ap, ce) * (1 + r) else -1 if x < min(ap, ce) * (1 - r) else 0
                if g_: E['R'].append((d, 17 + j, g_, x, max(.35 * s * ap, min(s * ap, abs(x - ap))), 22)); break
        z = J.senal(NQ, d)
        if z and z[0] <= 12:
            q0, s, sl, med = z; e = NQ['c'][d, 12]; toca = any((NQ['l'][d, q] <= sl) if s > 0 else (NQ['h'][d, q] >= sl) for q in range(q0 + 1, 13))
            if not toca and s * (e - med) > 0 and s * (e - sl) > max(.0002 * e, .03 * NQ['atr'][d]): E['J'].append((d, 13, s, e, s * (e - sl), 22))
    return D, I0, NQ, GC, g, E

def camino(A, ev, coste):
    """Apertura, peor, mejor y cierre de cada hora, en veces el stop"""
    d, k0, s, e, r, k1 = ev; X = np.full((24, 4), np.nan)
    for k in range(k0, k1):
        o, h, l, c = (A[q][d, k] for q in 'ohlc')
        if c == c: X[k] = [s * (o - e) / r, s * ((l if s > 0 else h) - e) / r, s * ((h if s > 0 else l) - e) / r, s * (c - e) / r]
    return X - coste * e / r
def acaba(X):
    y = 0.
    for o, lo, _, c in X[np.isfinite(X[:, 3])]:
        if lo <= -1: return min(-1., o)
        y = c
    return y
def deriva(X, b, k0, k1):
    Y = X.copy(); n = k1 - k0
    for k in range(k0, k1): Y[k] -= b * np.array([(k - k0) / n] + [(k - k0 + 1) / n] * 3)
    return Y

if __name__ == '__main__':
    os.makedirs(oro.DIR, exist_ok=True)
    with ThreadPoolExecutor(3) as ex: list(ex.map(oro.baja, ['NQ=F', 'GC=F', 'GLD']))
    D, I0, NQ, GC, g, E = senales(); ND = len(D) - I0; P = {k: [camino(GC if k == 'O' else NQ, e, COSTE[k]) for e in E[k]] for k in E}; R = oro.ruptura(g); dia, hor = D.get_indexer((g.index + pd.Timedelta(hours=6)).normalize()), (g.index.hour - 18) % 24; GO = []
    for t, gana, ds, st in zip(R.t, R.r, R.dias, R.stop):   # la ruptura del oro dura varios días
        t -= pd.Timedelta(hours=7); i = i0 = g.index.searchsorted(t); e = g.o.iloc[i]; j = g.index.searchsorted(t + pd.Timedelta(days=ds))
        while i0 < len(g) - 1 and dia[i0] < 0: i0 += 1
        while j < len(g) - 1 and dia[j] < 0: j += 1
        if dia[j] < 0: j = np.flatnonzero(dia >= 0)[-1]
        j = max(i0, j); X = np.full(((dia[j] - dia[i0]) * 24 + hor[j] - hor[i0] + 1, 4), np.nan)
        for q in range(i0, j + 1):
            if dia[q] >= 0: X[(dia[q] - dia[i0]) * 24 + hor[q] - hor[i0]] = [(g[w].iloc[q] - e) / (st * e) for w in 'olhc']
        X[-1] = gana; X[:, 1] = np.maximum(X[:, 1], -1.1); GO.append((dia[i0] - I0, hor[i0], X, gana))
    print(f'{ND} días, del {D[I0].date()} al {D[-1].date()}. Operaciones y media real: ' + ', '.join(f'{k} {len(v)} {np.mean([acaba(x) for x in v]):+.2f}R' for k, v in P.items()) + f', G {len(GO)} {R.r.mean():+.2f}R')
    with tempfile.TemporaryDirectory() as T:
        with open(f'{T}/datos', 'wb') as f:
            f.write(struct.pack('ii', ND, len(SUPUESTOS)))
            for m in SUPUESTOS.values():
                for k in 'NORJ':
                    a, b = -1., 1.5
                    for _ in range(30): c = (a + b) / 2; a, b = (c, b) if np.mean([acaba(deriva(x, c, e[1], e[5])) for x, e in zip(P[k], E[k])]) > m[k] else (a, c)
                    A = np.full((ND, 24, 4), np.nan, np.float32); k0 = np.full(ND, -1, np.int32); k1 = np.zeros(ND, np.int32)
                    for x, e in zip(P[k], E[k]): A[e[0] - I0] = deriva(x, a, e[1], e[5]); k0[e[0] - I0], k1[e[0] - I0] = e[1], e[5]
                    f.write(k0.tobytes() + k1.tobytes() + A.tobytes())
                b = R.r.mean() - m['G']; f.write(struct.pack('i', len(GO)))
                for d0, h0, X, _ in GO: n = len(X); f.write(struct.pack('iii', d0, h0, n) + (X - b * (np.arange(n)[:, None] + 1) / n).astype(np.float32).tobytes())
        subprocess.run(['g++', '-std=c++20', '-O3', '-march=native', '-pthread', f'{AQUI}/cuentas.cpp', '-o', f'{T}/cuentas'], check=True)
        print('Cobra al menos una vez en 2, 3, 6 y 12 meses. Columnas: ' + ' | '.join(SUPUESTOS), flush=True); subprocess.run([f'{T}/cuentas', f'{T}/datos'], check=True)
