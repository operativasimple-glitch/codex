#!/usr/bin/env python3
"""La ruptura del oro de ../oro.md, y Power of Three y Judas Swing, desde el 20 de enero de 2025. Nada decide con un dato que aún no existía.
uso: oro.py [carpeta]   (guarda ahí los precios; necesita numpy y pandas; tarda alrededor de un minuto)
Precios de 1 hora de Yahoo, que solo da los dos últimos años: con el tiempo, el principio del periodo deja de estar disponible."""
import json, os, sys, tempfile, time, urllib.parse, urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np, pandas as pd
DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(tempfile.gettempdir(), 'oro'); AHORA = int(time.time()) // 86400 * 86400; INICIO = pd.Timestamp('2025-01-20')
COSTE = {'NQ=F': .0001, 'ES=F': .0001, 'YM=F': .0001, 'RTY=F': .0002, 'GC=F': .0002, 'SI=F': .0006, 'CL=F': .0007, 'BTC-USD': .001, 'ETH-USD': .0015, 'EURUSD=X': .0001, 'GBPUSD=X': .0001, 'JPY=X': .0001, 'AUDUSD=X': .00015, 'CAD=X': .00012, 'CHF=X': .00015, 'EURGBP=X': .00013}
PARES = 'JPY=X AUDUSD=X NZDUSD=X CAD=X CHF=X EURJPY=X GBPJPY=X EURGBP=X AUDJPY=X EURAUD=X GBPAUD=X EURCAD=X EURCHF=X GBPCAD=X'.split(); GRUPOS = {'Nasdaq, S&P, Dow y Russell': ['NQ=F', 'ES=F', 'YM=F', 'RTY=F'], 'Oro y plata': ['GC=F', 'SI=F'], 'Petróleo': ['CL=F'], 'Euro y libra': ['EURUSD=X', 'GBPUSD=X'], 'Otros 14 pares': PARES, 'Bitcoin y Ether': ['BTC-USD', 'ETH-USD']}

def baja(m, i='1h', dias=728):
    f = f'{DIR}/{m}_{i}_{AHORA}.json'
    if not os.path.exists(f):
        for k in range(5):
            try: b = urllib.request.urlopen(urllib.request.Request(f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(m)}?interval={i}&period1={AHORA - dias * 86400}&period2={AHORA}', headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read(); json.loads(b); break
            except Exception as e: err = e; time.sleep(1 + 2 * k)
        else: raise SystemExit(f'No he podido bajar {m}: {err}')
        open(f, 'wb').write(b)

def lee(m, i='1h'):
    """Velas con el reloj de Nueva York"""
    r = json.load(open(f'{DIR}/{m}_{i}_{AHORA}.json'))['chart']['result'][0]; q = r['indicators']['quote'][0]; d = pd.DataFrame({k[0]: q[k] for k in ('open', 'high', 'low', 'close')}, index=pd.to_datetime(r['timestamp'], unit='s', utc=True).tz_convert('America/New_York').tz_localize(None)).dropna(); return d[~d.index.duplicated()]

def contado():
    """El futuro del oro salta al cambiar de contrato: se corrige con GLD, que es oro físico"""
    d, g = lee('GC=F'), lee('GLD'); r = pd.Series(d.c.reindex(g.index.floor('h')).values / g.c.values, g.index).dropna(); r = r.groupby(r.index.normalize()).median(); dia = (d.index + pd.Timedelta(hours=6)).normalize(); return d.div(r.reindex(dia.unique()).ffill().bfill().reindex(dia).values / r.iloc[-1], axis=0)

def ruptura(d, horas=(8, 12, 20), n=20, media=200, stop=1.5, obj=2., coste=.0002, swap=.00018, tarde=0, cero=None, lado=1, azar=None):
    """d: velas de 1 h. Decide con velas de 4 h cerradas (reloj del servidor, Nueva York + 7), entra a la apertura siguiente y sigue la operación hora a hora"""
    H = d.set_axis(d.index + pd.Timedelta(hours=7)); D = H.groupby(H.index.floor('4h')).agg(dict(o='first', h='max', l='min', c='last')); pc = D.c.shift(1); a = (np.maximum(D.h, pc) - np.minimum(D.l, pc)).rolling(20).mean().values; hh, ll = D.h.rolling(n).max().shift(1).values, D.l.rolling(n).min().shift(1).values; ma = D.c.rolling(media).mean().values
    c = D.c.values; T = D.index + pd.Timedelta(hours=4); o1, h1, l1, c1 = (H[k].values for k in 'ohlc'); I = H.index; R = []; roto = None; libre = pd.Timestamp('1900'); g = np.random.default_rng(azar)
    for i in range(max(media, n) + 1, len(D)):
        s = 1 if c[i] > hh[i] and c[i] > ma[i] else -1 if c[i] < ll[i] and c[i] < ma[i] else 0
        if s and lado in (0, s): roto = (s, hh[i] if s > 0 else ll[i])
        if (T[i].hour - 8) % 24 not in horas or T[i] < INICIO: continue
        r0, roto = roto, None
        if azar is not None: r0 = (1, 0.) if c[i] > ma[i] and g.random() < .2 else None
        if T[i] < libre or not r0 or r0[0] * (c[i] - r0[1]) <= 0 or r0[0] * (c[i] - ma[i]) <= 0: continue
        j = I.searchsorted(T[i] + pd.Timedelta(hours=tarde)); s = r0[0]
        if j >= len(I) - 1: break
        e = o1[j]; r = stop * a[i]; sl = e - s * r; x = None
        for k in range(j, len(I)):
            if k > j and s * (o1[k] - sl) <= 0: x = o1[k]
            elif s * ((l1 if s > 0 else h1)[k] - sl) <= 0: x = sl
            elif s * ((h1 if s > 0 else l1)[k] - e) >= obj * r: x = e + s * obj * r
            if x is not None: break
            if cero and s * (c1[k] - e) >= cero * r: sl = e
        dias = (I[k] - I[j]) / pd.Timedelta(days=1); R.append((I[j], (s * ((c1[k] if x is None else x) - e) - coste * e - swap * e * dias * (s > 0)) / r, dias, r / e)); libre = I[k] + pd.Timedelta(hours=1)
    return pd.DataFrame(R, columns=['t', 'r', 'dias', 'stop'])

def diaria(d, azar=None):
    """La misma regla en velas de un día desde 2000. azar: compra uno de cada cinco días, al azar, con la misma media, stop y objetivo"""
    o, h, l, c = (d[k].values for k in 'ohlc'); pc = d.c.shift(1); a = (np.maximum(d.h, pc) - np.minimum(d.l, pc)).rolling(20).mean().values; hh = d.h.rolling(20).max().shift(1).values; ma = d.c.rolling(200).mean().values; g = np.random.default_rng(azar); R = []; i = 201
    while i < len(d) - 1:
        if not (c[i] > ma[i] and (c[i] > hh[i] if azar is None else g.random() < .2)): i += 1; continue
        e = o[i + 1]; r = 1.5 * a[i]; x = None
        for k in range(i + 1, len(d)):
            x = o[k] if k > i + 1 and o[k] <= e - r else e - r if l[k] <= e - r else e + 2 * r if h[k] >= e + 2 * r else None
            if x is not None: break
        R.append((d.index[i + 1], ((c[k] if x is None else x) - e - .0002 * e - .00018 * e * (d.index[k] - d.index[i + 1]).days) / r)); i = k
    return pd.DataFrame(R, columns=['t', 'r'])

def dias(m):
    """Matriz día x hora; el día empieza a las 18:00 de Nueva York"""
    d = lee(m); d = d[d.index >= '2024-10-01']; dia = (d.index + pd.Timedelta(hours=6)).normalize(); k = (d.index.hour - 18) % 24; u, ix = np.unique(dia.values, return_inverse=True); A = {}
    for q in 'ohlc': A[q] = np.full((len(u), 24), np.nan); A[q][ix, k] = d[q].values
    ok = (np.isfinite(A['c']).sum(1) >= 14) & (pd.DatetimeIndex(u).dayofweek < 5); A = {q: v[ok] for q, v in A.items()}; cie = pd.DataFrame(A['c']).ffill(axis=1).values[:, -1]; pc = np.r_[np.nan, cie[:-1]]
    A['atr'] = pd.Series(np.fmax(np.nanmax(A['h'], 1), pc) - np.fmin(np.nanmin(A['l'], 1), pc)).rolling(14).mean().shift(1).values; A['sesgo'] = np.where(pc > pd.Series(cie).rolling(20).mean().shift(1).values, 1, -1); A['d'] = pd.DatetimeIndex(u[ok]); return A
hora = lambda h: (h - 18) % 24
def po3(A, a, ini, fin, w0, w1, conf):
    """Rango [ini, fin); barrida de un lado entre w0 y w1; entra al cerrar de vuelta dentro, o al romper el extremo de las 3 velas previas"""
    H, L, C = A['h'][a], A['l'][a], A['c'][a]; i0, i1, j0, j1 = map(hora, (ini, fin, w0, w1))
    if not np.isfinite(H[i0:i1]).any(): return
    hi, lo = np.nanmax(H[i0:i1]), np.nanmin(L[i0:i1]); xh, xl = -9e9, 9e9
    for k in range(i1, j1):
        if C[k] != C[k]: continue
        xh, xl = max(xh, H[k]), min(xl, L[k]); up, dn = xh > hi, xl < lo
        if up and dn or k < j0 and (up or dn): return
        if k < j0: continue
        if up and C[k] < (hi if conf == 'vuelve' else min(hi, np.nanmin(L[k - 3:k]))): return k, -1, xh, lo
        if dn and C[k] > (lo if conf == 'vuelve' else max(lo, np.nanmax(H[k - 3:k]))): return k, 1, xl, hi
def judas(A, a, ref, w1, lejos):
    """Se aleja 'lejos' ATR de la apertura de las 'ref' y vuelve a cerrar al otro lado"""
    H, L, C = A['h'][a], A['l'][a], A['c'][a]; j0 = hora(ref); o = A['o'][a, j0]; xh = xl = o; m = lejos * A['atr'][a]
    if o != o: return
    for k in range(j0, hora(w1)):
        if C[k] != C[k]: continue
        xh, xl = max(xh, H[k]), min(xl, L[k])
        if xh - o >= m and o - xl >= m: return
        if xh - o >= m and C[k] < o: return k, -1, xh, None
        if o - xl >= m and C[k] > o: return k, 1, xl, None
def corre(A, f, arg, filtro, obj, coste):
    R = []; fin = hora(16)
    for a in range(max(21, int(np.searchsorted(A['d'].values, np.datetime64(INICIO)))), len(A['d'])):
        z = f(A, a, *arg)
        if not z or filtro and z[1] != A['sesgo'][a] or z[0] >= fin - 1: continue
        k, s, sl, lado = z; e = y = A['c'][a, k]; r = s * (e - sl); tp = lado if obj == 'lado' else e + s * obj * r if obj else None
        if not r > max(coste * e * 2, .03 * A['atr'][a]): continue
        for q in range(k + 1, fin):
            o, h, l, c = (A[w][a, q] for w in 'ohlc')
            if c != c: continue
            if s * ((l if s > 0 else h) - sl) <= 0: y = sl if s * (o - sl) > 0 else o; break
            if tp is not None and s * ((h if s > 0 else l) - tp) >= 0: y = tp; break
            y = c
        R.append((A['d'][a], (s * (y - e) - coste * e) / r))
    return pd.DataFrame(R, columns=['t', 'r']).astype({'t': 'datetime64[ns]', 'r': float})
P3 = [('PO3', (i, f, a, b, c), s, o) for i, f, a, b in ((18, 0, 2, 5), (20, 0, 2, 5), (18, 0, 8, 11), (18, 8, 8, 11), (2, 8, 8, 11), (18, 0, 1, 11)) for c in ('vuelve', 'extremo') for s in (0, 1) for o in ('lado', 2., None)]
JU = [('Judas', (r, w, x), s, o) for r, w in ((0, 5), (0, 8), (0, 11), (8, 11), (2, 8)) for x in (.1, .15, .2, .25, .35) for s in (0, 1) for o in (2., None)]
def mercado(m): A = dias(m); return m, [corre(A, po3 if n == 'PO3' else judas, arg, s, o, COSTE.get(m, .00018)) for n, arg, s, o in P3 + JU]

def res(x): return f'{x.r.mean():+.2f}R en {len(x):3d}, gana {np.mean(x.r > 0):.0%}, 2025 {x.r[x.t < "2026"].mean():+.2f}, 2026 {x.r[x.t >= "2026"].mean():+.2f}' if len(x) > 9 else f'{len(x)} operaciones'
def ficha(n, x):
    e = x.r.cumsum().values; m = p = 0; mes = x.r.groupby(x.t.dt.to_period('M')).agg(['sum', 'size']).reindex(pd.period_range(INICIO + pd.Timedelta(days=30), x.t.max() if AHORA < x.t.max().timestamp() else pd.Timestamp(AHORA, unit='s'), freq='M'), fill_value=0)
    for v in x.r: m = m + 1 if v <= 0 else 0; p = max(p, m)
    return f'{n}: {res(x)}; suma {e[-1]:+.0f}R, peor caída {(np.maximum.accumulate(np.maximum(e, 0)) - e).max():.0f}R, racha {p}, dura {x.dias.median():.1f} días (media {x.dias.mean():.1f}), stop {100 * x.stop.median():.1f}%, sin las 3 mejores {x.r.sort_values()[:-3].mean():+.2f}R\n     por mes: ' + ' '.join(f'{k.strftime("%m/%y")}:{v:+.0f}({q})' for k, v, q in zip(mes.index, mes['sum'], mes['size']))
CAMBIOS = {'La regla tal cual': {}, 'Mirar solo a las 8:00 y a las 20:00': dict(horas=(8, 20)), 'Entrar 1 hora tarde': dict(tarde=1), 'Entrar 2 horas tarde': dict(tarde=2), 'Recoger a 1 vez el riesgo': dict(obj=1.), 'Recoger a 1,5 veces': dict(obj=1.5), 'Recoger a 3 veces': dict(obj=3.), 'Stop a la entrada al ganar 1 riesgo': dict(cero=1.), 'Stop más corto, 1 ATR': dict(stop=1.), 'Stop más largo, 2 ATR': dict(stop=2.), 'Media de 100 velas': dict(media=100), 'Media de 300 velas': dict(media=300), 'Casi sin media (20 velas)': dict(media=20), 'Máximo de 10 velas': dict(n=10), 'Máximo de 40 velas': dict(n=40), 'Mirar en cada vela, 6 al día': dict(horas=range(24)), 'Mirar solo a las 8:00 y 20:00': dict(horas=(8, 20)), 'Costes dobles': dict(coste=.0004, swap=.00036), 'Ventas, la regla al revés': dict(lado=-1)}
def fila(a): n, k, d = a; return f'{n:38s} {res(ruptura(d, **k))}'
def azar(a): return ruptura(a[1], azar=a[0]).r.mean()
def otro(m): return f'{m:9s} {res(ruptura(lee(m), coste=COSTE[m], swap=.0007 if m == "BTC-USD" else .00022))}'
if __name__ == '__main__':
    os.makedirs(DIR, exist_ok=True); MS = [m for v in GRUPOS.values() for m in v]
    with ThreadPoolExecutor(6) as ex: list(ex.map(baja, MS + ['GLD']))
    G = contado(); print('RUPTURA DEL ORO en 4 h, solo compras, con costes y swap'); print(ficha('Oro al contado', ruptura(G))); print(ficha('Futuro del oro', ruptura(lee('GC=F'))))
    with ProcessPoolExecutor(4) as ex:
        baja('GC=F', '1d', 9620); L = lee('GC=F', '1d'); L = L[(L > 0).all(axis=1)]; tr = lambda x: ' '.join(f'{p}-{q - 1}: {x.r[(x.t >= str(p)) & (x.t < str(q))].mean():+.2f}' for p, q in ((2000, 2007), (2007, 2013), (2013, 2019), (2019, 2025), (2025, 2027))); u = diaria(L); z = pd.concat([diaria(L, s) for s in range(30)]); print(f'\nEn velas de un día desde {L.index[0].date()}: {u.r.mean():+.2f}R en {len(u)} ({tr(u)})\n   comprando al azar con la misma media, stop y objetivo: {z.r.mean():+.2f}R ({tr(z)})')
        fd = ex.map(mercado, MS); fa = ex.map(azar, [(s, G) for s in range(24)]); fc = ex.map(fila, [(n, k, G) for n, k in CAMBIOS.items()]); fo = ex.map(otro, ['SI=F', 'NQ=F', 'ES=F', 'YM=F', 'CL=F', 'BTC-USD'])
        print('\nSi cambias algo (oro al contado)'); print(*fc, sep='\n'); q = np.array(list(fa)); print(f'Compras al azar con las mismas horas, media, stop y objetivo: {q.mean():+.2f}R (la mejor de {len(q)} tandas: {q.max():+.2f}R)'); print('\nLa misma regla en otros mercados'); print(*fo, sep='\n'); D = dict(fd)
    T = lambda x: x.r.mean() / x.r.std() * len(x) ** .5 if len(x) > 14 else -9
    for nom, L in (('POWER OF THREE', range(len(P3))), ('JUDAS SWING', range(len(P3), len(P3 + JU)))):
        print(f'\n{nom}: {len(L)} versiones por mercado, con costes, cierre a las 15:00 centrales'); Z = []
        for g, ms in GRUPOS.items():
            X = [pd.concat([D[m][j] for m in ms]) for j in L]; X = [x for x in X if len(x) >= 30]; print(f'{g:28s} media {np.mean([x.r.mean() for x in X]):+.2f}R, versiones que ganan los dos años: {np.mean([x.r[x.t < "2026"].mean() > 0 and x.r[x.t >= "2026"].mean() > 0 for x in X]):.0%}')
            Z += [(T(a), a.r.mean(), b.r.mean()) for a, b in ((x[x.t < '2026'], x[x.t >= '2026']) for x in X) if len(a) > 14 and len(b) > 14]
        Z = sorted(Z, reverse=True)[:max(len(Z) // 20, 5)]; print(f'Las {len(Z)} mejores de 2025 daban {np.mean([z[1] for z in Z]):+.2f}R; esas mismas, en 2026: {np.mean([z[2] for z in Z]):+.2f}R')
    j = len(P3) + JU.index(('Judas', (0, 5, .2), 1, 2.)); print('La mejor de Judas (0:00 a 5:00 de Nueva York, se aleja 0,2 ATR, a favor del sesgo, 2R)'); print('   euro y libra:', res(pd.concat([D[m][j] for m in GRUPOS['Euro y libra']]))); print('   otros 14 pares:', res(pd.concat([D[m][j] for m in PARES])))
