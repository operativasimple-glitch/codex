#!/usr/bin/env python3
"""La primera vela de 5 minutos de Nueva York, a favor de su color y con volumen, en VTI (toda la bolsa de EE. UU.) desde 2008.
uso: apertura.py [carpeta]   (velas de EODHD con su clave pública de demostración; necesita numpy; la primera vez baja 44 archivos)
Hasta sep 2020 cada operación se sigue con velas de 1 minuto; después, con velas de 5. Si una vela rompe por los dos lados, se da por primero el que estaba más cerca de su apertura."""
import datetime as dt, json, os, sys, time, urllib.request
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from zoneinfo import ZoneInfo
import numpy as np
DIR = sys.argv[1] if len(sys.argv) > 1 and __name__ == '__main__' else 'datos_apertura'; NY = ZoneInfo('America/New_York'); INICIO = dt.date(2025, 1, 20); ES = 7442.   # futuro del S&P 500 el 24/12/2026
def baja(a):
    s, i, t0, t1 = a; f = f'{DIR}/{s}_{i}_{t0}.json'
    if not os.path.exists(f):
        for k in range(4):
            try: b = urllib.request.urlopen(urllib.request.Request(f'https://eodhd.com/api/intraday/{s}?api_token=demo&interval={i}&fmt=json&from={t0}&to={t1}', headers={'User-Agent': 'Mozilla/5.0'}), timeout=90).read(); json.loads(b); break
            except Exception as e:
                if k == 3: raise SystemExit(f'{f}: {e}')
                time.sleep(3)
        open(f, 'wb').write(b)
    return json.load(open(f))
def sesiones():
    """{día: velas de 5 min}, {día: velas de 1 min}; cada vela es (minuto del día, apertura, máximo, mínimo, cierre, volumen)"""
    U = lambda *a: int(dt.datetime(*a, tzinfo=dt.timezone.utc).timestamp()); FIN = U(2026, 12, 26); os.makedirs(DIR, exist_ok=True)
    J = [('VTI.US', '1m', t, min(t + 119 * 86400, U(2020, 10, 1))) for t in range(U(2008, 1, 1), U(2020, 10, 1), 119 * 86400)] + [('VTI.US', '5m', t, min(t + 599 * 86400, FIN)) for t in range(U(2020, 10, 1), FIN, 599 * 86400)]
    with ThreadPoolExecutor(3) as ex: R = list(ex.map(baja, J))
    M, C = defaultdict(dict), defaultdict(dict)
    for a, L in zip(J, R):
        for x in L:
            if not all(x[q] and x[q] > 0 for q in ('open', 'high', 'low', 'close')): continue
            t = dt.datetime.fromtimestamp(x['timestamp'], NY); m = t.hour * 60 + t.minute
            if 570 <= m < 960: (M if a[1] == '1m' else C)[t.date()][m] = (m, x['open'], x['high'], x['low'], x['close'], x['volume'] or 0)
    M = {d: [v[k] for k in sorted(v)] for d, v in M.items()}
    for d, v in M.items():
        for x in v: k = x[0] // 5 * 5; y = C[d].get(k); C[d][k] = (k, y[1], max(y[2], x[2]), min(y[3], x[3]), x[4], y[5] + x[5]) if y else (k, *x[1:])
    return {d: [C[d][k] for k in sorted(C[d])] for d in sorted(C) if len(C[d]) >= 70 and 570 in C[d]}, M
def regla(G, M, vol=1.3, obj=2., coste=1e-4, cancela=True, caduca=600, sale=900):
    """Lista de (día, sentido, ganancia en R, riesgo en % del precio, vela de 5 min en la que entra, precio)"""
    ant = []; R = []
    for d, V in G.items():
        _, o, h, l, c, v = V[0]; ok = len(ant) >= 14 and c != o and v > vol * sum(ant[-14:]) / 14; ant.append(v)
        if not ok: continue
        s = 1 if c > o else -1; nv, st = (h, l) if s > 0 else (l, h); e = y = ult = None
        for t, O, H, L, C, _ in ([x for x in M[d] if x[0] >= 575] if d in M else V[1:]):
            if t >= sale: break
            alla, aca = (H > h, L < l) if s > 0 else (L < l, H > h)
            if e is None:
                if t >= caduca or cancela and aca and (not alla or abs(O - st) < abs(O - nv)): break
                if not alla: continue
                e = max(nv, O) if s > 0 else min(nv, O); r = s * (e - st); tg = e + s * obj * r; te = t
                if r <= 4e-4 * e: e = None; break
                if aca: y = -1.; break
                if s * ((H if s > 0 else L) - tg) >= 0: y = obj; break
            elif s * ((L if s > 0 else H) - st) <= 0: y = s * ((O if s * (O - st) < 0 else st) - e) / r; break
            elif s * ((H if s > 0 else L) - tg) >= 0: y = s * ((O if s * (O - tg) > 0 else tg) - e) / r; break
            ult = C
        if e is not None: R.append((d, s, (s * (ult - e) / r if y is None else y) - coste * e / r, r / e, (te - 570) // 5, e))
    return R
CORTES = [dt.date(2008, 1, 1), dt.date(2012, 1, 1), dt.date(2016, 1, 1), dt.date(2020, 1, 1), INICIO, dt.date(2030, 1, 1)]
def resumen(R):
    y = np.array([x[2] for x in R]); d = [x[0] for x in R]; o = []
    for a, b in zip(CORTES, CORTES[1:]): z = y[[a <= x < b for x in d]]; o.append(f'{z.mean():+.2f}R en {len(z)}')
    return ' | '.join(o) + f' || {y.mean():+.2f}R en {len(y)}, t {y.mean() / y.std() * len(y) ** .5:.1f}, gana {100 * (y > 0).mean():.0f} %'
VARIANTES = [('LA REGLA', {})] + [(f'volumen > {v}', dict(vol=v)) for v in (0, .8, 1., 1.15, 1.5, 2.)] + [('objetivo 1', dict(obj=1.)), ('objetivo 3', dict(obj=3.)), ('sin objetivo', dict(obj=99.)), ('sin anular si rompe al revés', dict(cancela=False)), ('caduca 9:40', dict(caduca=580)), ('caduca 10:45', dict(caduca=645)), ('cierra 10:55', dict(sale=655)), ('cierra 12:00', dict(sale=720)), ('cierra 15:55', dict(sale=955)), ('coste doble', dict(coste=2e-4)), ('coste triple', dict(coste=3e-4))]

# ---- cobrar: días reales al azar; «mitad» y «nada» se consiguen haciendo al revés una de cada cuatro o la mitad de las operaciones
def caminos(G, R):
    X = np.full((len(R), 66, 4), np.nan)
    for n, (d, s, _, q, i, e) in enumerate(R):
        for t, O, H, L, C, _ in G[d]:
            k = (t - 570) // 5
            if i <= k < 66: X[n, k] = [s * (z / e - 1) / q for z in (O, H if s > 0 else L, L if s > 0 else H, C)]
    return X, np.array([x[4] for x in R]), np.array([x[3] for x in R])
def juega(P, j, sg, stop, obj):
    X, ini, _ = P; y = np.full(len(j), np.nan); u = np.zeros(len(j))
    for k in range(1, 66):
        m = np.isnan(y) & (ini[j] <= k) & np.isfinite(X[j, k, 3])
        if not m.any(): continue
        o, a, b, c = (X[j, k, q] * sg for q in range(4)); me, pe = np.where(sg > 0, a, b), np.where(sg > 0, b, a); en = ini[j] == k
        x = m & (pe <= -stop); y[x] = np.where(~en[x] & (o[x] < -stop[x]), o[x], -stop[x]); m &= ~x
        x = m & (np.where(en & (sg < 0), c, me) >= obj); y[x] = obj[x]; u = np.where(m & ~x, c, u)
    return np.where(np.isnan(y), u, y)
def cobro(a):
    P, pr, f, cuenta, N = a; g = np.random.default_rng(5); bal, pico, mejor, ini, dia = np.zeros((5, N)); fase = np.ones(N, int); vid = np.full(N, 2); cob = np.full(N, 1e9)
    while True:
        q = np.flatnonzero((fase > 0) & (dia < 366) & (cob > 1e8))
        if not len(q): break
        dia[q] += g.geometric(pr, len(q)) * 365 / 252; j = g.integers(0, len(P[1]), len(q)); sg = np.where(g.random(len(q)) < f, -1, 1)
        if cuenta == 'Starter':      # +100 $ antes de −100 $, dos veces; la primera con dos reinicios; 1 MES con 3,80 $ de comisión y deslizamiento
            u = 5 * ES * P[2][j]; y = juega(P, j, sg, np.minimum(1., (100 + bal[q]) / u), np.minimum(2., (104.3 - bal[q]) / u)) * u - 3.8; bal[q] += y; ok, ko = q[bal[q] >= 99], q[bal[q] <= -95]
            cob[ok[fase[ok] == 2]] = dia[ok[fase[ok] == 2]]; fase[ok] += 1; bal[ok] = 0; k = (fase[ko] == 1) & (vid[ko] > 0); fase[ko[~k]] = 0; vid[ko] -= 1; bal[ko] = 0
        else:                        # FTMO 1-Step: 10 %, pérdida máxima 10 % desde el mejor cierre, mejor día ≤ 50 %; cobro a los 14 días con ≥ 1 %
            ini[q] = np.where(ini[q] == 0, dia[q], ini[q]); y = (juega(P, j, sg, np.ones(len(q)), np.full(len(q), 2.)) - 1e-4 / P[2][j]) * cuenta; bal[q] += y; mejor[q] = np.maximum(mejor[q], y); pico[q] = np.maximum(pico[q], bal[q]); fase[q[bal[q] <= pico[q] - 10]] = 0
            z = q[(fase[q] == 2) & (bal[q] >= 1) & (mejor[q] <= .5 * bal[q]) & (dia[q] - ini[q] >= 14)]; cob[z] = dia[z]; z = q[(fase[q] == 1) & (bal[q] >= 10) & (mejor[q] <= .5 * bal[q])]; fase[z] = 2; dia[z] += 3; bal[z] = pico[z] = mejor[z] = ini[z] = 0
    return ' '.join(f'{100 * np.mean(cob <= x):3.0f}' for x in (30, 60, 90, 180, 365))
if __name__ == '__main__':
    G, M = sesiones(); print(f'{len(G)} sesiones de VTI, del {min(G)} al {max(G)}. Periodos: 2008-11 | 2012-15 | 2016-19 | 2020-24 | desde el 20/1/2025')
    for n, k in VARIANTES: print(f'{n:30s}', resumen(regla(G, M, **k)))
    R = regla(G, M); y = np.array([x[2] for x in R]); A = defaultdict(list); m = defaultdict(float); eq = np.cumsum(y)
    for x in R:
        A[x[0].year].append(x[2])
        if x[0] >= INICIO: m[x[0].strftime('%m/%y')] += x[2]
    print('por año:', ', '.join(f'{a} {np.mean(v):+.2f} ({len(v)})' for a, v in A.items())); print('por mes desde 2025, en R:', ', '.join(f'{a} {v:+.1f}' for a, v in m.items()), f'| {sum(v > 0 for v in m.values())} de {len(m)} en verde')
    T = np.array([x[2] for x in regla(G, M, vol=0)]); g = np.random.default_rng(1); print(f'peor caída {(np.maximum.accumulate(eq) - eq).max():.0f}R; stop mediano {100 * np.median([x[3] for x in R]):.2f} % del precio; elegir los días al azar llega a esa media {np.mean([g.choice(T, len(y), False).mean() >= y.mean() for _ in range(20000)]) * 100:.2f} de cada 100 veces')
    P = caminos(G, R); pr = len(R) / (len(G) - 14); ta = [(P, pr, f, c, 20000) for c in ('Starter', 1., 1.5, 2.) for f in (0, .25, .5)]; print('Cobra al menos una vez en 30, 60, 90, 180 y 365 días | con toda la ventaja | con la mitad | sin ninguna')
    with ProcessPoolExecutor(os.cpu_count()) as ex: Z = list(ex.map(cobro, ta))
    for i, c in enumerate(('Topstep Starter, 1 MES', 'FTMO 1-Step, riesgo 1 %', 'FTMO 1-Step, riesgo 1,5 %', 'FTMO 1-Step, riesgo 2 %')): print(f'{c:27s}', ' | '.join(Z[3 * i:3 * i + 3]))
