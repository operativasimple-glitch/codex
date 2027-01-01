#!/usr/bin/env python3
"""BOS y vuelta al FVG/LVN en la apertura de Nueva York (../bos-fvg.md), minuto a minuto desde 2015.
uso: bos_fvg.py [carpeta]   (guarda ahí los precios; necesita numpy, pandas y g++; la primera vez tarda unos minutos en bajarlos, luego menos de uno)
VTI, AAPL, AMZN y TSLA: clave pública de demostración de EODHD, velas de 1 minuto. QQQ: Yahoo, diario y los últimos 30 días en 1 minuto.
No hay velas gratis de 1 minuto del Nasdaq desde 2015: se reconstruye con esas cuatro, con los pesos que mejor copian a QQQ cada año."""
import json, os, subprocess, sys, tempfile, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(tempfile.gettempdir(), 'bos_fvg'); AHORA = int(time.time()); COSTE = .00006; CUATRO = ('VTI', 'AAPL', 'AMZN', 'TSLA'); SAL = ('1R', '2R', '3R', '5R', '10R', 'cierre', 'mitad')

def pide(u, f):
    if not os.path.exists(f):
        for k in range(5):
            try: b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=100).read(); json.loads(b); break
            except Exception as e: err = e; time.sleep(2 + 2 * k)
        else: raise SystemExit(f'No he podido bajar {u.split("?")[0]}: {err}')
        open(f, 'wb').write(b)
    return json.load(open(f))

def sesion(d, minimo):
    """De la hora UTC a la sesión de Nueva York, sin velas imposibles"""
    d = d.dropna().drop_duplicates('t').sort_values('t'); n = pd.to_datetime(d.t, unit='s', utc=True).dt.tz_convert('America/New_York')
    d = d.assign(m=(n.dt.hour * 60 + n.dt.minute).values, d=(n.dt.year * 10000 + n.dt.month * 100 + n.dt.day).values); d = d[(d.m >= 570) & (d.m < 960)]; d = d[d.groupby('d').m.transform('size') >= minimo].copy()
    r = (d.h - d.l) / d.c; raro = (r > .01) & (r > 12 * r.groupby(d.d).transform('median')); mx, mn = np.maximum(d.o, d.c), np.minimum(d.o, d.c); d.loc[raro, 'h'] = mx[raro]; d.loc[raro, 'l'] = mn[raro]
    return d.set_index(['d', 'm'])[list('ohlcv')]

def yahoo(x):
    x = x['chart']['result'][0]; q = x['indicators']['quote'][0]; return pd.DataFrame(dict(t=x['timestamp'], **{k[0]: q[k] for k in ('open', 'high', 'low', 'close', 'volume')}))

def bajar():
    hoy = AHORA // 86400 * 86400; J = [(s, t, f'https://eodhd.com/api/intraday/{s}.US?api_token=demo&interval=1m&fmt=json&from={t}&to={min(t + 119 * 86400, hoy)}', f'{DIR}/{s}_{t}.json') for s in CUATRO for t in range(1420070400, hoy, 119 * 86400)]
    with ThreadPoolExecutor(6) as ex: list(ex.map(lambda j: pide(*j[2:]), J))
    X = {s: sesion(pd.DataFrame([(x['timestamp'], x['open'], x['high'], x['low'], x['close'], x['volume'] or 0) for j in J if j[0] == s for x in json.load(open(j[3]))], columns=list('tohlcv')), 300) for s in CUATRO}
    y = yahoo(pide(f'https://query1.finance.yahoo.com/v8/finance/chart/QQQ?interval=1d&period1=1388534400&period2={AHORA}', f'{DIR}/qqq_d_{hoy}.json')).dropna(); y.index = pd.to_datetime(y.t, unit='s', utc=True).dt.tz_convert('America/New_York').dt.strftime('%Y%m%d').astype(int)
    Q = sesion(pd.concat([yahoo(pide(f'https://query1.finance.yahoo.com/v8/finance/chart/QQQ?interval=1m&period1={hoy - k * 604800 - 601200}&period2={hoy - k * 604800}', f'{DIR}/qqq_m_{hoy}_{k}.json')) for k in range(4)]), 300); return X, y, Q

def nasdaq(X, y, Q):
    """Nasdaq reconstruido: en cada año, la mezcla de los cuatro que mejor copia a QQQ de la apertura al cierre. Las mechas, ajustadas al QQQ de 1 minuto"""
    C = pd.DataFrame({s: X[s].c for s in CUATRO}); C = C.groupby(level=0).ffill().groupby(level=0).bfill(); ap = pd.DataFrame({s: X[s].o for s in CUATRO}).groupby(level=0).first(); R = np.log(C).sub(np.log(ap), axis=0, level=0).dropna()
    fin = R.groupby(level=0).last(); z = np.log(y.c / y.o).reindex(fin.index); W = {}; cor = []
    for a in sorted(set(fin.index // 10000)): k = (fin.index // 10000 == a) & z.notna(); W[a] = np.linalg.lstsq(fin[k].values, z[k].values, rcond=None)[0]; cor.append(np.corrcoef(fin[k].values @ W[a], z[k])[0, 1])
    w = np.array([W[a // 10000] for a in R.index.get_level_values(0)]); op = y.o.reindex(R.index.get_level_values(0)).values; c = pd.Series(op * np.exp((R.values * w).sum(1)), index=R.index); ok = c.notna().values; c, w, op = c[ok], np.abs(w[ok]), op[ok]
    D = pd.DataFrame(dict(o=c.groupby(level=0).shift(1).fillna(pd.Series(op, index=c.index)), c=c)); mx, mn = D.max(axis=1), D.min(axis=1)
    mecha = lambda g: (pd.DataFrame({s: g(X[s]) for s in CUATRO}).reindex(c.index).fillna(0).clip(0, .01).values * w).sum(1); up, dn = mecha(lambda x: (x.h - np.maximum(x.o, x.c)) / x.c), mecha(lambda x: (np.minimum(x.o, x.c) - x.l) / x.c)
    rq = ((Q.h - Q.l) / Q.c); comun = rq.index.intersection(c.index); mide = lambda f: abs((((mx * (1 + f * up) - mn * (1 - f * dn)) / c).reindex(comun)).median() / rq.reindex(comun).median() - 1); f = min(np.arange(0, 1.5, .05), key=mide)
    D['h'] = mx * (1 + f * up); D['l'] = mn * (1 - f * dn); D['v'] = sum((X[s].c * X[s].v).reindex(D.index).fillna(0) for s in CUATRO); print(f'Nasdaq reconstruido: se parece a QQQ entre {min(cor):.2f} y {max(cor):.2f} según el año (1 es idéntico)'); return D[list('ohlcv')]

def prueba(s, regla=(1, 2, 1, 0, 0, 0), tarda=0, coste=COSTE):
    t = subprocess.run([f'{DIR}/bos', f'{DIR}/{s}.bin', str(coste), 'lista', *map(str, regla), str(tarda)], capture_output=True, text=True, check=True).stdout
    return pd.DataFrame([x.split() for x in t.splitlines()], columns=['dia', 'hora', 'lado', 'entra', 'stop', 'espera', 'cinco', 'diez', 'coste', *SAL]).astype({'dia': int, **{k: float for k in ('entra', 'stop', 'espera', 'cinco', 'diez', 'coste', *SAL)}})

if __name__ == '__main__':
    os.makedirs(DIR, exist_ok=True); subprocess.run(['g++', '-O3', '-march=native', '-fopenmp', '-o', f'{DIR}/bos', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bos_fvg.cpp')], check=True)
    X, y, Q = bajar(); X['Nasdaq'] = nasdaq(X, y, Q); X['QQQ'] = Q
    for s, d in X.items(): d.reset_index().astype('float64').values.tofile(f'{DIR}/{s}.bin')
    print('\nLa versión de la captura: velas de 1 minuto, hueco en la mitad cara, mitad a 5 veces el riesgo y resto a 10')
    for s in ('Nasdaq', 'VTI', 'AAPL', 'AMZN', 'TSLA'):
        x = prueba(s); r = x.mitad; racha = peor = 0
        for v in r: racha = racha + 1 if v <= 0 else 0; peor = max(peor, racha)
        print(f'{s:7}{len(x):5} operaciones, media {r.mean():+.2f}R, gana {(r > 0).mean():.0%}, llega a 5R {x.cinco.mean():.0%}, a 10R {x.diez.mean():.0%}, peor racha {peor}, sin costes {prueba(s, coste=0).mitad.mean():+.2f}R |', ', '.join(f'{n} {q.mitad.mean():+.2f}R' for n, q in (('2015-17', x[x.dia < 20180101]), ('2018-ene 25', x[(x.dia >= 20180101) & (x.dia < 20250120)]), ('desde 20/1/25', x[x.dia >= 20250120]))))
    print('\nNasdaq, si tardas en poner la orden:', ', '.join(f'{t} min {prueba("Nasdaq", tarda=t).mitad.mean():+.2f}R' for t in (0, 1, 2, 3, 5)), '| solo con LVN', f'{prueba("Nasdaq", (1, 2, 3, 0, 0, 0)).mitad.mean():+.2f}R')
    print('\nTodas las versiones (velas de 1, 2 y 5 minutos, zonas, stops y salidas)')
    for s in ('Nasdaq', 'VTI', 'AAPL', 'AMZN', 'TSLA'):
        m = pd.DataFrame([x.split() for x in subprocess.run([f'{DIR}/bos', f'{DIR}/{s}.bin', str(COSTE), 'malla'], capture_output=True, text=True, check=True).stdout.splitlines()]).astype(float); m = m[m[7] >= 60]; print(f'{s:7}{len(m):5} versiones, ganan {(m[8] > 0).mean():.0%}, la del medio {m[8].median():+.2f}R')
    print('\nQQQ de verdad, últimos días'); print(prueba('QQQ')[['dia', 'hora', 'lado', 'entra', 'stop', 'mitad']].round(2).to_string(index=False))
