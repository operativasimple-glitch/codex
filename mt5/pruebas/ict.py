#!/usr/bin/env python3
"""Las reglas ICT de ../ict.md sobre precios reales, vela a vela: nada decide con un dato que aún no existía.
uso: ict.py [carpeta]   (guarda ahí los precios; necesita numpy y pandas; tarda alrededor de un minuto la primera vez)
Bitcoin: Coinbase, 1 h desde 2016. Oro: Yahoo, 1 h, unos dos años. Bolsa de EE. UU. (VTI): clave pública de demostración de EODHD, desde 2008."""
import json, os, sys, tempfile, time, urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np, pandas as pd
DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(tempfile.gettempdir(), 'ict'); AHORA = int(time.time()) // 86400 * 86400
HABITOS = {'La regla tal cual': {}, 'Mirar en cada vela, 6 veces al día': dict(horas=range(24)), 'Recoger a 2 veces el riesgo': dict(obj=2.), 'Recoger a 3 veces el riesgo': dict(obj=3.), 'Subir el stop a la entrada al ganar 1 riesgo': dict(cero=1.),
           'Stop que sigue más cerca (2 ATR)': dict(sigue=2.), 'Entrar en la ruptura, sin esperar al FVG': dict(entrada='ruptura'), 'Entrar al azar con el mismo sesgo': dict(entrada='azar')}

def pide(u, f):
    if not os.path.exists(f):
        for k in range(5):
            try: b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read(); json.loads(b); break
            except Exception as e: err = e; time.sleep(1 + 2 * k)
        else: raise SystemExit(f'No he podido bajar {u.split("?")[0]}: {err}')
        open(f, 'wb').write(b)
    return json.load(open(f))

def bajar():
    iso = lambda t: time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t)); J = []
    for t in range(1451606400, AHORA, 300 * 3600): J.append((f'https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=3600&start={iso(t)}&end={iso(min(t + 299 * 3600, AHORA))}', f'{DIR}/btc_{t}.json'))
    J.append((f'https://query1.finance.yahoo.com/v8/finance/chart/GC=F?interval=1h&period1={AHORA - 728 * 86400}&period2={AHORA}', f'{DIR}/oro_{AHORA}.json'))
    for i, a, z, n in (('1m', 1199145600, 1601510400, 119), ('5m', 1601510400, AHORA, 599)):
        for t in range(a, z, n * 86400): J.append((f'https://eodhd.com/api/intraday/VTI.US?api_token=demo&interval={i}&fmt=json&from={t}&to={min(t + n * 86400, z)}', f'{DIR}/vti{i}_{t}.json'))
    with ThreadPoolExecutor(6) as ex: list(ex.map(lambda x: pide(*x), J))
    b = pd.DataFrame([x for u, f in J if '/btc_' in f for x in json.load(open(f))], columns=list('tlhocv')).drop_duplicates('t').set_index('t').sort_index()[list('ohlc')]
    r = json.load(open(f'{DIR}/oro_{AHORA}.json'))['chart']['result'][0]; q = r['indicators']['quote'][0]; g = pd.DataFrame({k[0]: q[k] for k in ('open', 'high', 'low', 'close')}, index=r['timestamp']).dropna()
    v = pd.DataFrame([x for u, f in J if '/vti' in f for x in json.load(open(f))]).drop_duplicates('timestamp').set_index('timestamp').sort_index()[['open', 'high', 'low', 'close']].dropna(); v.columns = list('ohlc'); return b, g, v

def velas(d, seg, reloj=0):
    """Agrupa en velas de 'seg' segundos con el reloj de Nueva York + 'reloj' horas (7: el del servidor de FTMO)"""
    i = pd.to_datetime(d.index, unit='s', utc=True).tz_convert('America/New_York').tz_localize(None).values.astype('datetime64[s]').astype('int64') + reloj * 3600
    return d.groupby(i // seg * seg).agg(dict(o='first', h='max', l='min', c='last'))

def swing(d, coste, swap, horas=(8, 16, 20), sigue=3., obj=None, cero=None, entrada='fvg', sem=0):
    """d: velas de 4 h en hora del servidor. Devuelve cada operación: fecha, resultado en R, días, tamaño del stop"""
    o, h, l, c = (d[k].values for k in 'ohlc'); T = d.index.values; pc = d.c.shift(1); a = (np.maximum(d.h, pc) - np.minimum(d.l, pc)).rolling(20).mean().values; techo = d.h.rolling(20).max().shift(1).values; media = d.c.rolling(200).mean().values
    mira = [any((x - ((t + 14400) // 3600 - 8)) % 24 < 4 for x in horas) for t in T]; g = np.random.default_rng(sem); R = []; pos = orden = plan = None
    for i in range(202, len(d)):
        nueva = False
        if orden and not pos and l[i] <= orden[0]: e = min(orden[0], o[i]); s = min(orden[1], e - .5 * orden[2]); pos = [e, s, e - s, e, orden[2], T[i]]; orden = None; nueva = True
        if pos:
            e, s, r, mx, A, t0 = pos; x = None
            if not nueva and o[i] <= s: x = o[i]
            elif l[i] <= s: x = s
            elif obj and not nueva and h[i] >= e + obj * r: x = e + obj * r
            if x is not None: dias = (T[i] + 14400 - t0) / 86400; R.append((t0, (x - e - coste * e - swap * e * dias) / r, dias, r / e)); pos = None
            else:
                pos[3] = max(mx, c[i])
                if mira[i]: pos[1] = max(s, pos[3] - sigue * A, e if cero and pos[3] >= e + cero * r else 0)
                plan = None; continue
        if orden and mira[i] and i - orden[3] >= 12: orden = None
        if plan and l[i] <= plan[0]: plan = None
        alza = c[i] > media[i]
        if entrada == 'fvg':
            if alza and l[i] > h[i - 2] and (c[i] > techo[i] or c[i - 1] > techo[i - 1]): plan = (l[i], l[i - 2] - .1 * a[i], a[i], i)
            if plan and mira[i]: orden, plan = plan, None
        elif mira[i] and alza and (c[i] > techo[i] if entrada == 'ruptura' else g.random() < .15): pos = [c[i], c[i] - 2 * a[i], 2 * a[i], c[i], a[i], T[i] + 14400]
    return pd.DataFrame(R, columns=['t', 'r', 'dias', 'stop'])

def dia(d, minutos=5, trampa=False, coste=.00008, objetivo=2.):
    """Primer FVG entre las 9:00 y las 11:00 centrales a favor de la media de 200, stop tras la primera vela, objetivo 2R, cierre a las 15:00.
    trampa=True repite un fallo muy común: con varios huecos, elegir sabiendo ya cuál no se va a llenar"""
    d = d[(d.index % 86400 >= 34200) & (d.index % 86400 < 57600)]; D = d.groupby(d.index // (60 * minutos) * 60 * minutos).agg(dict(o='first', h='max', l='min', c='last')); a = (np.maximum(D.h, D.c.shift(1)) - np.minimum(D.l, D.c.shift(1))).rolling(20).mean().values; ma = D.c.rolling(200).mean().values; H, L, C, T = D.h.values, D.l.values, D.c.values, D.index.values; P = {}; paso = 60 * minutos
    for i in range(200, len(D)):
        m = T[i] % 86400 // 60
        if not 610 <= m < 720 or T[i - 2] // 86400 != T[i] // 86400: continue
        s = 1 if L[i] > H[i - 2] else -1 if H[i] < L[i - 2] else 0
        if s and s * (C[i] - ma[i]) > 0: e = L[i] if s > 0 else H[i]; P.setdefault(T[i] // 86400, []).append((T[i] + paso, T[i] + 13 * paso, s, e, max(s * (e - (L[i - 2] if s > 0 else H[i - 2])), .5 * a[i])))
    o, h, l, c, t = d.o.values, d.h.values, d.l.values, d.c.values, d.index.values; R = []
    for q, Z in P.items():
        i0, i1 = np.searchsorted(t, (q * 86400, (q + 1) * 86400)); hit = None; toca = lambda z, k: z[2] * ((l if z[2] > 0 else h)[k] - z[3]) <= 1e-9
        if trampa: hit = next(((k, z) for z in Z for k in range(i0, i1) if z[0] <= t[k] < z[1] and toca(z, k)), None)
        else: hit = next(((k, z) for k in range(i0, i1) for z in Z if z[0] <= t[k] < z[1] and toca(z, k)), None)
        if not hit: continue
        k, (_, _, s, _, r) = hit; e = y = c[k]; x = None
        for j in range(k + 1, i1):
            if s * ((l if s > 0 else h)[j] - (e - s * r)) <= 0: x = e - s * r; x = x if s * (o[j] - x) > 0 else o[j]; break
            if s * ((h if s > 0 else l)[j] - (e + s * objetivo * r)) >= .01: x = e + s * objetivo * r; break
            y = c[j]
        R.append((q * 86400, (s * ((y if x is None else x) - e) - coste * e) / r))
    return pd.DataFrame(R, columns=['t', 'r'])

def ano(x): return pd.to_datetime(x.t, unit='s').dt.year
def res(x): return f'{x.r.mean():+.2f}R en {len(x)} (t {x.r.mean() / x.r.std() * len(x) ** .5:+.1f})' if len(x) > 3 else f'{len(x)} operaciones'
def ficha(n, x):
    e = x.r.cumsum().values; y = x.r.groupby(ano(x)).sum(); an = (x.t.max() - x.t.min()) / 31557600; mes = x.r.groupby(pd.to_datetime(x.t, unit='s').dt.strftime('%Y%m')).sum(); m = p = 0
    for v in x.r: m = m + 1 if v <= 0 else 0; p = max(p, m)
    return f'{n}: {res(x)}, {len(x) / an:.0f} al año, gana {np.mean(x.r > 0):.0%}, {x.r.sum() / an:+.1f}R al año, peor caída {(np.maximum.accumulate(np.maximum(e, 0)) - e).max():.0f}R, racha {p}, dura {x.dias.median():.1f} días, stop {100 * x.stop.median():.1f}%, sin las 3 mejores {x.r.sort_values()[:-3].mean():+.2f}R\n     por año: ' + ' '.join(f'{k % 100}:{v:+.0f}' for k, v in y.items())
def fila(a):
    n, kw, B, G = a; s = range(12) if kw.get('entrada') == 'azar' else (0,); b = pd.concat([swing(B, .0015, .0007, sem=k, **kw) for k in s]); g = pd.concat([swing(G, .0002, .00018, sem=k, **kw) for k in s]); return f'{n:46s} Bitcoin {b.r.mean():+.2f}  desde 2021 {b.r[ano(b) >= 2021].mean():+.2f}   oro {g.r.mean():+.2f}'
def fdia(a): V, m, tr = a; x = dia(V, m, tr); y = ano(x); return f'velas de {m:2d} min, {"con trampa" if tr else "como en directo"}: {res(x)} | 2008-2017 {res(x[y < 2018])} | 2018-2026 {res(x[y >= 2018])}'
if __name__ == '__main__':
    os.makedirs(DIR, exist_ok=True); b, g, v = bajar(); B, G, V = velas(b, 14400, 7), velas(g, 14400, 7), velas(v, 300)
    print('SWING en 4 h, solo compras, con costes y swap'); print(ficha('Bitcoin', swing(B, .0015, .0007))); print(ficha('Oro', swing(G, .0002, .00018)))
    with ProcessPoolExecutor(4) as ex:
        f1 = ex.map(fila, [(n, k, B, G) for n, k in HABITOS.items()]); f2 = ex.map(fdia, [(V, m, t) for m in (5, 15) for t in (True, False)]); print('\nMedia por operación si cambias algo'); print(*f1, sep='\n'); print('\nDAY TRADING: primer FVG de la mañana en la bolsa de EE. UU. (VTI), con costes'); print(*f2, sep='\n')
