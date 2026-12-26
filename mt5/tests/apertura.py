#!/usr/bin/env python3
"""Compara Apertura_Indicador.mq5 con un cálculo aparte: operaciones, avisos, panel, diario y práctica, sobre precios al azar y sobre un CSV real.
uso: apertura.py programa [reales.csv]   (CSV: segundos del servidor, a +7 de Nueva York; apertura, máximo, mínimo, cierre, volumen; velas de 5 minutos)"""
import math, os, random, re, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
D = lambda t: datetime.fromtimestamp(t, timezone.utc); FECHA = lambda d: D(d * 86400).strftime('%Y.%m.%d'); COLOR = {1: 'verde', -1: 'roja', 0: ''}; DECIDE = {1: 'compra', -1: 'vende', 0: 'no'}
def tabla():
    """{día: (volumen de VTI en veces lo normal, color)} leyendo las letras del .mq5 y contando días de lunes a viernes en el calendario"""
    s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../Apertura_Indicador.mq5'), encoding='utf-8-sig').read(); s = s[s.index('const string TABLA[]='):]; T = {}; d = date(2007, 12, 31)
    for x in ''.join(re.findall(r'"([^"]*)"', s[:s.index('};')])):
        if x.isalpha(): T[(d - date(1970, 1, 1)).days] = ((ord(x.lower()) - 97) / 10, 1 if x.isupper() else -1)
        d += timedelta(3 if d.weekday() == 4 else 1)
    return T
TABLA = tabla()
def azar(sem, n, vol=.0006, huecos=0., raro=False, tarde=1., primera=2.2, ini=(2024, 10, 7)):
    """Velas de 5 min del servidor (+7), de 11:00 a 18:55 de lunes a viernes. La primera de Nueva York (16:30) es más grande. raro: saltos de precio, sesiones cortas, días sin primera vela y velas planas. tarde: cuánto se mueve después de las 10:30; primera: tamaño de la primera vela"""
    g = random.Random(sem); p, t, v = 7000., int(datetime(*ini, 11, tzinfo=timezone.utc).timestamp()), []; corto = falta = False
    while len(v) < n:
        d = D(t); m = d.hour * 60 + d.minute
        if m == 660: corto, falta = raro and g.random() < .15, raro and g.random() < .1
        if d.weekday() < 5 and 660 <= m < 1380 and g.random() >= huecos and not (corto and m >= 1170 or falta and m == 990):
            if raro and g.random() < .1: p *= math.exp(vol * g.gauss(0, 2))
            k = primera if m == 990 else 1.5 if 990 < m < 1050 else 1 if m < 990 else tarde; q = [p]
            for _ in range(4): p *= math.exp(k * vol / 2 * g.gauss(0, 1)); q.append(p)
            if raro and m == 990 and g.random() < .1: p = q[-1] = q[0]
            v.append((t, *(round(x, 2) for x in (q[0], max(q), min(q), p)), 1000))
        t += 300
    return v
def dias(v, off):
    dia = {}; [dia.setdefault((x[0] - off * 3600) // 86400, []).append(((x[0] - off * 3600) % 86400 // 60, *x)) for x in v]; return dia
def escrito(v, off, sem):
    """Datos de VTI escritos a mano: días buenos, flojos, de otro color y sin color; en algunos no se escribe nada y vale la tabla"""
    g = random.Random(sem); E = {}
    for d, B in dias(v, off).items():
        s = next(((c > o) - (c < o) for m, _, o, h, l, c, _ in B if m == 570), 0) or 1; x = g.random()
        if x < .8 and (d + 4) % 7 not in (0, 6): E[d] = (round(g.uniform(1.3, 4), 2), s) if x < .4 else (round(g.uniform(.2, 1.29), 2), g.choice((s, -s, 0))) if x < .6 else (round(g.uniform(1.3, 4), 2), -s if x < .7 else 0)
    return E
def regla(d, s, E, minimo):
    x, c = E.get(d) or TABLA.get(d) or (0, 0); return (0 if not x else -1 if x < minimo - 1e-9 else 0 if not c else 1 if c == s else -1), x, c
def sigue(B, i, s, sp, ult=None, vale=2):
    """La operación del lado s tras la primera vela i: estado, operación y avisos. ult: la vela que aún está abierta; vale: con qué precio suyo se cuenta (2 apertura, 5 el último)"""
    _, _, o, h, l, c, _ = B[i]; op = None; que = 'pendiente'; av = []; stop = l if s > 0 else h + sp
    for m, t, O, H, L, C, _ in B[i + 1:]:
        g = 0 if s > 0 else sp
        if op and m >= 900: op.update(sale=O + g, t2=t, fin='hora'); av.append((t, 'cierra la operación', '')); break
        if not op and m >= 600: que = 'caducada'; av.append((t, 'bórrala', '')); break
        if t == ult: break
        alla, aca = (H > h, L < l) if s > 0 else (L < l, H > h)
        if not op:
            if not alla:
                if aca: que = 'anulada'; sig = [x[1] for x in B if x[1] > t]; av += [(sig[0], 'anula la orden', '')] if sig else []; break
                continue
            e = max(h, O) + sp if s > 0 else min(l, O); r = s * (e - stop); op = dict(t1=t, e=e, stop=stop, s=s, r=r, meta=e + 2 * s * r)
            if aca: op.update(sale=stop, t2=t + 300, fin='stop'); break
        elif (L <= stop) if s > 0 else (H + g >= stop): op.update(sale=min(stop, O) if s > 0 else max(stop, O + g), t2=t + 300, fin='stop'); break
        if (H >= op['meta']) if s > 0 else (L + g <= op['meta']): op.update(sale=op['meta'] if t == op['t1'] else max(op['meta'], O) if s > 0 else min(op['meta'], O + g), t2=t + 300, fin='objetivo'); break
    if op:
        if 'fin' not in op: op.update(sale=B[-1][vale if ult else 5] + (0 if s > 0 else sp), t2=ult or B[-1][1] + 300, fin='' if ult else 'corta')
        op['g'] = s * (op['sale'] - op['e']) / op['r']; que = op['fin'] or 'abierta'
    return que, op, av
def lectura(B, i, ult=None):
    """¿Ruptura o Judas? Solo con velas cerradas: rotura antes de las 10:00 y cruce del otro lado antes de las 10:30 de Nueva York"""
    _, _, _, h, l, _, _ = B[i]; C = [x for x in B[i + 1:] if x[1] != ult and x[0] < 630]; k = next((n for n, x in enumerate(C) if x[0] < 600 and (x[3] > h or x[4] < l)), None)
    if k is None: return 'Aún no ha roto'
    a, b = C[k][3] > h, C[k][4] < l; t = 'al alza' if a else 'a la baja'
    if a and b: return 'Rompió los dos lados'
    if any(x[4] < l if a else x[3] > h for x in C[k + 1:]): return f'Judas swing: rompió {t}'
    return f'Ruptura {t}: la vela cerró fuera' if (C[k][5] > h if a else C[k][5] < l) else f'Posible Judas {t}: la vela cerró dentro'
def referencia(v, off, sp, E={}, minimo=1.3, vale=2):
    """Operaciones, avisos, estado de hoy, velas dibujadas y diario con todas las velas de v; la última aún está abierta"""
    dia = dias(v, off); ult = v[-1][0]; hoy = max(dia); R = dict(ops=[], avisos=[], cajas={}, hoy=hoy, diario=[], est=dict(que='antes')); A = R['avisos']; tarde = dia[hoy][-1][0] >= 900
    for d in sorted(dia):
        B = dia[d]; P = [i for i, x in enumerate(B) if x[0] == 570]; A += [(x[1], 'en 5 minutos abre', '') for x in B if x[0] == 565]
        if P and B[P[0]][1] == ult: R['est'] = dict(que='formando')
        if not P or B[P[0]][1] == ult or (d + 4) % 7 in (0, 6): continue
        i = P[0]; _, t0, o, h, l, c, _ = B[i]; s = (c > o) - (c < o); es = d == hoy; si, x, cv = regla(d, s, E, minimo); R['cajas'][d] = (h, l)
        nivel, stop = (h + sp, l) if s > 0 else (l, h + sp); r = h + sp - l; q = dict(s=s, h=h, l=l, nivel=nivel, stop=stop, meta=nivel + 2 * s * r, r=r, si=si, x=x, c=cv, op=None, lee=lectura(B, i, ult if es else None)); bien = s and r > 4e-4 * nivel
        if bien:
            q['que'], op, av = sigue(B, i, s, sp, ult if es else None, vale); q['op'] = op
            if si >= 0: A += [(B[i + 1][1], ('Buy' if s > 0 else 'Sell') + ' Stop en', f'{nivel:.2f}', si)] * (i + 1 < len(B)) + av
            if op: R['ops'].append(op | dict(si=si))
        else: q['que'] = 'plana' if not s else 'pequeña'; op = None
        if x and (not es or tarde): R['diario'].append(';'.join([FECHA(d), f'{x:.2f}', COLOR[cv], COLOR[s] or 'sin color', DECIDE[s] if si > 0 and bien else 'no'] + ([f"{op['e']:.2f}", f"{op['sale']:.2f}", f"{op['g']:+.2f}"] if op else [''] * 3)))
        if es: R['est'] = q
    return R
def ano(v, y): ini = datetime(y - 1, 1, 1, tzinfo=timezone.utc).timestamp(); return [x for x in v if x[0] >= ini and D(x[0]).year <= y]
FIN = {'anulada': 'ANULA LA ORDEN: ROMPIÓ AL REVÉS', 'caducada': 'HOY NO HA ENTRADO', 'stop': 'HOY HA SALTADO EL STOP', 'objetivo': 'OBJETIVO CONSEGUIDO', 'hora': 'CIERRA SI SIGUE ABIERTA'}
def panel(q, P, minimo=1.3):
    """Lo que falla en el panel, o nada"""
    que = q['que']; m = []
    if que in ('antes', 'formando'): return [] if P[0] == 'ESPERA A LAS 8:35' and 'Aún no' in P[1] else [f'panel en espera: {P}']
    s, si, op = q['s'], q['si'], q['op']; no = que in ('plana', 'pequeña') or si < 0
    t = 'HOY NO SE OPERA' if no else ('¿QUÉ MARCA VTI?' if que == 'pendiente' else 'FALTA EL DATO DE VTI') if si == 0 else ('COMPRA' if s > 0 else 'VENDE') + ': PON LA ORDEN' if que == 'pendiente' else ('COMPRA' if s > 0 else 'VENTA') + ' EN MARCHA' if que == 'abierta' else FIN[que]
    e = [t, f"{q['l']:.2f} a {q['h']:.2f}, " + (COLOR[s] or 'plana'), 'Falta VTI' if not q['x'] else f"VTI: {q['x']:.2f}, " + (COLOR[q['c']] or 'falta su color')]
    if no: e += ['no tiene color' if que == 'plana' else 'pequeña' if que == 'pequeña' else f'VTI no llega a {minimo:.2f}' if q['x'] < minimo - 1e-9 else 'distinto color', ' ', ' ']
    elif op: e += [f"Entró a {op['e']:.2f}", f"Stop (S/L) {op['stop']:.2f}, objetivo (T/P) {op['meta']:.2f}", f"{op['g']:+.1f}R"]
    else: e += [('Buy' if s > 0 else 'Sell') + f" Stop en {q['nivel']:.2f}", f"Stop (S/L) {q['stop']:.2f}, objetivo (T/P) {q['meta']:.2f}", f"{math.floor(100 / q['r'] / .01 + 1e-9) * .01:.2f} lotes"]
    if not P[8].startswith(q['lee']): m.append(f"lectura: «{P[8]}», debía decir «{q['lee']}»")
    return m + [f'panel ({que}): «{P[i]}», debía decir «{x}»' for i, x in enumerate(e) if (P[i] != x if i == 0 or x == ' ' else x not in P[i])]
def corre(prog, v, off, sp, minimo, E, extra=()):
    with tempfile.TemporaryDirectory() as t:
        open(t + '/v', 'w').writelines(','.join(map(str, x)) + '\n' for x in v); open(t + '/e', 'w').writelines(f'{FECHA(d)};{x:.2f};{COLOR[c]}\r\n' for d, (x, c) in E.items())
        r = subprocess.run([prog, t + '/v', str(off - 7), str(sp), str(minimo), t + '/e', *extra], capture_output=True, text=True)
    return r, r.stdout.splitlines()
def grupo(L, k): return [x[3:] for x in L if re.match(k + r'\d ', x)]
def cola(L, off):
    f = L[-1].split(); m = [x for x in L if x.startswith('MAL ')]
    return m + [f'{f[1]} operaciones cerradas cambiaron'] * (f[1] != '0') + [f'desfase {f[3]}, debía ser {off}'] * (f[3] != str(off)) + [f'un texto de {f[5]} letras: MetaTrader lo corta a 63'] * (int(f[5]) > 63) + [L[-1]] * (f[7] != '0')
def prueba(nombre, prog, v, off, sp=50, minimo=1.3, E=None, pocas=8):
    v = [(t + (off - 7) * 3600, *x) for t, *x in v]; E = escrito(v, off, len(v)) if E is None else E; r, L = corre(prog, v, off, sp, minimo, E)
    if r.returncode or not L: print(f'FALLA  {nombre}: el programa se cae {r.stderr[-200:]}'); return False
    mal = cola(L, off); w = ano(v, D(v[-1][0]).year); q = referencia(w, off, sp / 100, E, minimo); A = sorted(tuple(map(float, x.split()[2:])) for x in L if x.startswith('OP ')); R = sorted((float(n['si'] > 0), n['t1'], n['e'], n['t2'], n['sale'], n['stop'], n['meta']) for n in q['ops'])
    if len(A) != len(R) or len(R) < pocas or any(abs(p - z) > .011 for x, y in zip(A, R) for p, z in zip(x, y)): mal.append(f'operaciones distintas: {len(A)} y {len(R)} {[(x, z) for x, z in zip(A, R) if max(abs(p - q) for p, q in zip(x, z)) > .011][:2]}')
    G = sorted((max(x[1], x[3]), min(x[1], x[3])) for x in (tuple(map(float, x.split()[1:])) for x in L if x.startswith('DIA '))); Q = sorted(tuple(round(y, 4) for y in x) for d, x in q['cajas'].items() if q['hoy'] - d < 30)
    if G != Q: mal.append(f'velas dibujadas distintas: {len(G)} y {len(Q)}')
    di = [x[7:] for x in L if x.startswith('DIARIO ')][1:]
    if di != q['diario']: mal.append(f'diario distinto: {len(di)} y {len(q["diario"])} {[(x, y) for x, y in zip(di, q["diario"]) if x != y][:2]}')
    ini = float(L[-2].split()[1]); junto = {}
    for y in sorted({D(x[0]).year for x in v if x[0] > ini}): junto |= {a[0]: a for a in referencia(ano(v, y), off, sp / 100, E, minimo)['avisos'] if a[0] > ini and D(a[0]).year == y}     # dos avisos en la misma vela: solo sale el último
    dado = [(int(x.split()[1]), x) for x in L if x.startswith('AVISO ')]; esp = [junto[t] for t in sorted(junto)]
    if len(dado) != len(esp) or any(t != z[0] or z[1] not in x or z[2] not in x or len(z) > 3 and ('si VTI llega' in x) != (z[3] == 0) for (t, x), z in zip(dado, esp)): mal.append(f'avisos distintos: {len(dado)} y {len(esp)} {[(x, z) for x, z in zip(dado, esp) if x[0] != z[0] or z[1] not in x[1]][:2]}')
    P = grupo(L, 'P'); est = q['est']; mal += panel(est, P, minimo); Z = [x for x in q['ops'] if x['si'] > 0 and x['fin']]; m = re.match(r'Con tu bróker desde [\d.]+: (\d+), gana (\d+) %, suma ([+-][\d.]+)R', P[7])
    if 'caduca a las 9:00' not in P[6] or 'a las 14:00' not in P[6]: mal.append(P[6])
    if (not m or int(m[1]) != len(Z) or abs(int(m[2]) - 100 * sum(n['g'] > 0 for n in Z) / len(Z)) > .51 or abs(float(m[3]) - sum(n['g'] for n in Z)) > .06) if Z else 'Aún no hay' not in P[7]: mal.append(f'resumen: {P[7]} | {len(Z)} {sum(n["g"] for n in Z):+.2f}')
    for k, x in (('G', (1.52, 1)), ('R', (1.52, -1)), ('B', (.8, -1)), ('M', (0, -1)), ('X', (2.4, -1))):      # lo que se teclea en el panel cambia la decisión de hoy
        y = referencia(w, off, sp / 100, E | {q['hoy']: x}, minimo, 5)['est']; mal += [f'al teclear {x}: {z}' for z in panel(y, grupo(L, k), minimo)] if est['que'] not in ('antes', 'formando') and not (x[0] == 0 and q['hoy'] in TABLA) else []
    print(('FALLA  ' if mal else 'OK     ') + f'{nombre}: {len(R)} operaciones ({len(Z)} cuentan), {len(dado)} avisos, acaba en «{P[0]}»' + ''.join('\n         ' + x for x in mal[:6])); return not mal
def practica(nombre, prog, v, off, sp=50, minimo=1.3, E=None, clics='CSN' * 25):
    """Botón PRACTICAR: cada día sale una vez, sin enseñar el futuro, y el resultado es el del cálculo aparte"""
    v = [(t + (off - 7) * 3600, *x) for t, *x in v]; E = escrito(v, off, len(v)) if E is None else E; r, L = corre(prog, v, off, sp, minimo, E, [clics])
    if r.returncode or not L: print(f'FALLA  {nombre}: el programa se cae {r.stderr[-200:]}'); return False
    mal = cola(L, off); dia = dias(ano(v, D(v[-1][0]).year), off); T = [int(x.split()[1]) for x in L if x.startswith('DIAP ')]; A, R = grupo(L, 'A'), grupo(L, 'R'); F = [x[9:].split(';') for x in L if x.startswith('PRACTICA ')]; vistas = [int(x.split()[1]) for x in L if x.startswith('VISTAS ')]; suma = bien = opera = 0
    if not len(T) == len(set(T)) == len(F) == len(clics): mal.append(f'días: {len(T)} preguntados, {len(set(T))} distintos, {len(F)} guardados y {len(clics)} pedidos')
    for n, (t, x, k) in enumerate(zip(T, F, clics)):
        d = (t - off * 3600) // 86400; B = dia[d]; i = next(j for j, y in enumerate(B) if y[0] == 570); _, _, o, h, l, c, _ = B[i]; s = (c > o) - (c < o); si, xv, cv = regla(d, s, E, minimo); toca = s if si > 0 else 0; opera += toca != 0
        yo = {'C': 1, 'S': -1, 'N': 0}[k]; que, op, _ = sigue(B, i, yo or s, sp / 100); g = op['g'] if yo and op else 0.; suma += g; bien += yo == toca; a, z = A[9 * n:9 * n + 9], R[9 * n:9 * n + 9]; le = lectura(B[:i + vistas[n]], i)
        if a[8].strip() or not z[8].startswith(le): mal.append(f'lectura «{z[8]}», debía ser «{le}»; al preguntar, «{a[8]}»')
        if x[0] != FECHA(d) or x[2:6] != [COLOR[cv] or 'sin color', COLOR[s], DECIDE[yo], DECIDE[toca]] or abs(float(x[1]) - xv) > .0051 or abs(float(x[6]) - g) > .0051: mal.append(f'guardado {x}, debía ser {FECHA(d), xv, COLOR[cv], COLOR[s], DECIDE[yo], DECIDE[toca], round(g, 2)}')
        if a[0] != 'PRÁCTICA: ¿QUÉ HACES?' or f'{l:.2f} a {h:.2f}, {COLOR[s]}' not in a[1] or COLOR[cv] not in a[2] or f'{h + sp / 100:.2f}' not in a[3] or f'{l:.2f}' not in a[4] or FECHA(d) in ''.join(a): mal.append(f'pregunta {a}')
        if not z[0].startswith('BIEN: ' if yo == toca else 'MAL: ') or (('NO OPERASTE' if not yo else f'{g:+.1f}R' if op else 'NO ENTRÓ') not in z[0]) or f'Era el {FECHA(d)}' != z[6] or f'Llevas {n + 1} ' + ('días' if n else 'día') + f', {bien} bien' not in z[7] or abs(float(re.search(r'suman ([+-][\d.]+)R', z[7])[1]) - suma) > .06 + .005 * n or ('no operar' if not toca else 'comprar' if toca > 0 else 'vender') not in z[4]: mal.append(f'respuesta {z}, debía ser {yo, toca, que, g}')
    if not .3 * len(T) < opera < .7 * len(T): mal.append(f'{opera} días con operación de {len(T)}: debían ser la mitad')
    print(('FALLA  ' if mal else 'OK     ') + f'{nombre}: {len(T)} días, {opera} con operación, {bien} bien, {suma:+.1f}R' + ''.join('\n         ' + x for x in mal[:6])); return not mal
def hasta(v, que, lado=None):
    """Corta los precios justo cuando el panel debe estar en ese estado"""
    for n in range(len(v) - 1, 9000, -1):
        e = referencia(v[n - 2600:n], 7, .5)['est']
        if e['que'] == que and (lado is None or e['s'] == lado): return v[:n]
    raise SystemExit(f'no hay ningún día «{que}»')
def caso(a):
    """Precios cortados en ese estado, y el dato de VTI de hoy: bueno, flojo, de otro color, sin color o sin escribir"""
    v, que, lado, vti = a; v = hasta(v, que, lado); E = escrito(v, 7, 3); d = max(dias(v, 7)); s = referencia(v[-2600:], 7, .5)['est'].get('s') or 1; E[d] = dict(si=(1.5, s), no=(1.1, s), otro=(1.9, -s), color=(1.9, 0)).get(vti); return v, {k: x for k, x in E.items() if x}
if __name__ == '__main__':
    prog = os.path.abspath(sys.argv[1]); F = (2027, 1, 4); N = 14000; w = azar(6, N, huecos=.03, raro=True); f = azar(11, N, ini=F)      # F: después del último dato de la tabla
    C = [('Apertura azar 1, servidor a +7', azar(1, 36000), 7), ('Apertura azar 2, servidor a +5', azar(2, N), 5), ('Apertura azar 3, servidor en hora de Nueva York', azar(3, N), 0), ('Apertura azar 4, faltan velas', azar(4, N, huecos=.06), 7), ('Apertura azar 5, muy movido y sin comisión', azar(5, N, vol=.002), 7, 0), ('Apertura azar 6, saltos, sesiones cortas y velas planas', w, 7), ('Apertura azar 7, volumen mínimo 1', azar(7, N), 7, 50, 1.0), ('Apertura azar 8, casi sin movimiento', azar(8, N, vol=.00012), 7, 20), ('Apertura, solo con la tabla', azar(12, 30000), 7, 50, 1.3, {}), ('Apertura, sin ningún dato de VTI', f, 7, 50, 1.3, {})]
    u, z, y, q = azar(1, N), azar(9, N, tarde=.15), azar(10, N, primera=7.), azar(8, N, vol=.00012); K = [(u, 'pendiente', 1, 'si'), (u, 'pendiente', -1, 'si'), (f, 'pendiente', 1, 'falta'), (u, 'pendiente', -1, 'color'), (u, 'pendiente', 1, 'no'), (u, 'abierta', 1, 'si'), (u, 'abierta', -1, 'si'), (u, 'abierta', 1, 'otro'), (f, 'abierta', -1, 'falta'), (u, 'stop', None, 'si'), (u, 'objetivo', None, 'si'), (f, 'objetivo', None, 'falta'), (z, 'hora', None, 'si'), (u, 'anulada', None, 'si'), (u, 'anulada', None, 'otro'), (y, 'caducada', None, 'si'), (u, 'antes', None, 'si'), (u, 'formando', None, 'si'), (w, 'plana', None, 'si'), (q, 'pequeña', None, 'si')]
    with ProcessPoolExecutor(os.cpu_count()) as ex: X = list(ex.map(caso, K))
    C += [(f'Apertura, panel en «{k[1]}»' + {1: ', compra', -1: ', venta', None: ''}[k[2]] + dict(si='', no=', VTI flojo', otro=', VTI de otro color', color=', VTI sin color', falta=', falta VTI')[k[3]], v, 7, 50, 1.3, E) for k, (v, E) in zip(K, X)]
    reales = [[tuple([int(float(x[0]))] + [float(y) for y in x[1:]]) for x in (l.split(',') for l in open(f))] for f in sys.argv[2:]]; C += [(os.path.basename(f), v, 7, 50, 1.3, {}) for f, v in zip(sys.argv[2:], reales)]
    Q = [('Práctica 1, servidor a +7', azar(21, 26000), 7), ('Práctica 2, servidor a +5', azar(22, 26000), 5, 80), ('Práctica 3, saltos, sesiones cortas y faltan velas', azar(23, 30000, huecos=.03, raro=True), 7), ('Práctica 4, primera vela enorme', azar(24, 26000, primera=5.), 7), ('Práctica 5, solo con la tabla', azar(25, 36000), 7, 50, 1.3, {}, 'CSN' * 10)]
    with ThreadPoolExecutor(os.cpu_count()) as ex: a, b = ex.map(lambda c: prueba(c[0], prog, *c[1:]), C), ex.map(lambda c: practica(c[0], prog, *c[1:]), Q); sys.exit(0 if all(list(a) + list(b)) else 1)
