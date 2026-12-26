#!/usr/bin/env python3
"""Compara Apertura_Indicador.mq5 con un cálculo aparte, sobre precios al azar y sobre un CSV real.
uso: apertura.py programa [reales.csv]   (CSV: segundos del servidor, a +7 de Nueva York; apertura, máximo, mínimo, cierre, volumen; velas de 5 minutos)"""
import math, os, random, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
D = lambda t: datetime.fromtimestamp(t, timezone.utc)
def azar(sem, n, vol=.0006, huecos=0., raro=False, tarde=1., primera=2.2):
    """Velas de 5 min del servidor (+7), de 11:00 a 18:55 de lunes a viernes. La primera de Nueva York (16:30) es más grande y con volumen cambiante. raro: saltos de precio, sesiones cortas, días sin primera vela y velas planas. tarde: cuánto se mueve después de las 10:30; primera: tamaño de la primera vela"""
    g = random.Random(sem); p, t, v = 7000., int(datetime(2024, 10, 7, 11, tzinfo=timezone.utc).timestamp()), []; corto = falta = False
    while len(v) < n:
        d = D(t); m = d.hour * 60 + d.minute
        if m == 660: corto, falta = raro and g.random() < .15, raro and g.random() < .1
        if d.weekday() < 5 and 660 <= m < 1380 and g.random() >= huecos and not (corto and m >= 1170 or falta and m == 990):
            if raro and g.random() < .1: p *= math.exp(vol * g.gauss(0, 2))
            k = primera if m == 990 else 1.5 if 990 < m < 1050 else 1 if m < 990 else tarde; q = [p]
            for _ in range(4): p *= math.exp(k * vol / 2 * g.gauss(0, 1)); q.append(p)
            if raro and m == 990 and g.random() < .1: p = q[-1] = q[0]
            v.append((t, *(round(x, 2) for x in (q[0], max(q), min(q), p)), int(1000 * math.exp(g.gauss(0, .5)) * (4 if m == 990 else 1))))
        t += 300
    return v
def referencia(v, off, sp, minimo=1.3):
    """Operaciones, avisos y estado de hoy con todas las velas de v; la última aún está abierta"""
    dia = {}; [dia.setdefault((x[0] - off * 3600) // 86400, []).append(((x[0] - off * 3600) % 86400 // 60, *x)) for x in v]; ult = v[-1][0]; hoy = max(dia); vols = []; ops = []; avisos = []; cajas = {}; est = dict(que='antes')
    for d in sorted(dia):
        B = dia[d]; P = [i for i, x in enumerate(B) if x[0] == 570]
        if P and B[P[0]][1] == ult: est = dict(que='formando')
        if not P or B[P[0]][1] == ult or (d + 4) % 7 in (0, 6): continue
        i = P[0]; _, t0, o, h, l, c, vo = B[i]; rel = vo / (sum(vols[-14:]) / 14) if len(vols) >= 14 else 0; vols.append(vo); s = (c > o) - (c < o); es = d == hoy
        cajas[d] = (h, l)
        nivel, stop = (h + sp, l) if s > 0 else (l, h + sp); r = h + sp - l; q = dict(que='', s=s, h=h, l=l, nivel=nivel, stop=stop, meta=nivel + 2 * s * r, r=r, rel=rel)
        if not s or r <= 4e-4 * nivel: q['que'] = 'plana' if not s else 'pequeña'; est = q if es else est; continue
        R = B[i + 1:]; avisos.append((d, R[0][1] if R else None, 'verde, Buy Stop' if s > 0 else 'roja, Sell Stop', f'{nivel:.2f}', rel)); op = None; q['que'] = 'pendiente'
        for m, t, O, H, L, C, _ in R:
            g = 0 if s > 0 else sp
            if op and m >= 900: op.update(sale=O + g, t2=t, fin='hora'); avisos.append((d, t, 'cierra la operación', '', rel)); break
            if not op and m >= 600: q['que'] = 'caducada'; avisos.append((d, t, 'bórrala', '', rel)); break
            if t == ult: break
            alla, aca = (H > h, L < l) if s > 0 else (L < l, H > h)
            if not op:
                if not alla:
                    if aca: q['que'] = 'anulada'; sig = [x[1] for x in B if x[1] > t]; avisos.append((d, sig[0] if sig else None, 'anula la orden', '', rel)); break
                    continue
                e = max(h, O) + sp if s > 0 else min(l, O); op = dict(t1=t, e=e, stop=stop, s=s); op['r'] = s * (e - stop); op['meta'] = e + 2 * s * op['r']; op['d'] = d; op['rel'] = rel
                if aca: op.update(sale=stop, t2=t + 300, fin='stop'); break
            elif (L <= stop) if s > 0 else (H + g >= stop): op.update(sale=min(stop, O) if s > 0 else max(stop, O + g), t2=t + 300, fin='stop'); break
            if (H >= op['meta']) if s > 0 else (L + g <= op['meta']): op.update(sale=op['meta'] if t == op['t1'] else max(op['meta'], O) if s > 0 else min(op['meta'], O + g), t2=t + 300, fin='objetivo'); break
        if op:
            if 'fin' not in op: op.update(sale=B[-1][2 if es else 5] + (0 if s > 0 else sp), t2=ult if es else B[-1][1] + 300, fin='' if es else 'corta')
            op['g'] = s * (op['sale'] - op['e']) / op['r']; q['que'] = op['fin'] or 'abierta'; q['op'] = op
            ops.append(op)
        if es: est = q
    return ops, avisos, est, cajas, hoy, [x for x in ops if x['fin'] and x['rel'] > minimo]
def ano(v, y): ini = datetime(y - 1, 1, 1, tzinfo=timezone.utc).timestamp(); return [x for x in v if x[0] >= ini and D(x[0]).year <= y]
TITULO = {'antes': 'ESPERA A LAS 8:35', 'formando': 'ESPERA A LAS 8:35', 'plana': 'HOY NO SE OPERA', 'pequeña': 'HOY NO SE OPERA', 'anulada': 'ANULA LA ORDEN: ROMPIÓ AL REVÉS', 'caducada': 'HOY NO HA ENTRADO', 'stop': 'HOY HA SALTADO EL STOP', 'objetivo': 'OBJETIVO CONSEGUIDO', 'hora': 'CIERRA SI SIGUE ABIERTA'}
def prueba(nombre, prog, v, off, sp=50, minimo=1.3):
    v = [(t + (off - 7) * 3600, *x) for t, *x in v]
    with tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False) as f: f.writelines(','.join(map(str, x)) + '\n' for x in v)
    r = subprocess.run([prog, f.name, str(off - 7), str(sp), str(minimo)], capture_output=True, text=True); os.unlink(f.name); L = r.stdout.splitlines(); mal = []
    if r.returncode or not L: print(f'FALLA  {nombre}: el programa se cae {r.stderr[-200:]}'); return False
    ops, _, est, cajas, hoy, Z = referencia(ano(v, D(v[-1][0]).year), off, sp / 100, minimo); A = sorted(tuple(map(float, x.split()[2:])) for x in L if x.startswith('OP ')); R = sorted((n['t1'], n['e'], n['t2'], n['sale'], n['stop'], n['meta']) for n in ops)
    if len(A) != len(R) or len(R) < 8 or any(abs(p - q) > .011 for x, z in zip(A, R) for p, q in zip(x, z)): mal.append(f'operaciones distintas: {len(A)} y {len(R)} {[(x, z) for x, z in zip(A, R) if max(abs(p - q) for p, q in zip(x, z)) > .011][:2]}')
    fin = L[-1].split()
    if fin[1] != '0': mal.append(f'{fin[1]} operaciones cerradas cambiaron')
    if fin[3] != str(off): mal.append(f'desfase {fin[3]}, debía ser {off}')
    if int(fin[5]) > 63: mal.append(f'un texto de {fin[5]} letras: MetaTrader lo corta a 63')
    G = sorted((max(x[1], x[3]), min(x[1], x[3])) for x in (tuple(map(float, x.split()[1:])) for x in L if x.startswith('DIA'))); Q = sorted(tuple(round(y, 4) for y in x) for d, x in cajas.items() if hoy - d < 30)
    if G != Q: mal.append(f'velas dibujadas distintas: {len(G)} y {len(Q)}')
    ini = float(L[-2].split()[1]); esp = []   # avisos de cada día, haya o no volumen: el volumen que manda se mira aparte
    for y in sorted({D(x[0]).year for x in v if x[0] > ini}): esp += [a for a in referencia(ano(v, y), off, sp / 100, minimo)[1] if a[1] and a[1] > ini and D(a[1]).year == y]
    dado = [(int(x.split()[1]), x) for x in L if x.startswith('AVISO ')]; esp = sorted(((t, q, z) for _, t, q, z, _ in esp), key=lambda k: k[0]); junto = {}
    for t, q, z in esp: junto[t] = (q, z)      # dos avisos en la misma vela: solo sale el último
    esp = [(t, *x) for t, x in sorted(junto.items())]
    if len(dado) != len(esp) or any(t != u or q not in x or z not in x for (t, x), (u, q, z) in zip(dado, esp)): mal.append(f'avisos distintos: {len(dado)} y {len(esp)} {[(x, z) for x, z in zip(dado, esp) if x[0] != z[0] or z[1] not in x[1]][:2]}')
    P = {x[:2]: x[3:] for x in L if x[0] == 'P' and x[1].isdigit()}; q = est['que']; op = est.get('op'); s = est.get('s')
    titulo = TITULO.get(q) or (('COMPRA' if s > 0 else 'VENDE') + f' SOLO SI VTI PASA DE {minimo:.2f}' if q == 'pendiente' else ('COMPRA' if s > 0 else 'VENTA') + ' EN MARCHA')
    if q == 'corta': titulo = P['P0']
    if P['P0'] != titulo: mal.append(f'título: {P["P0"]}, debía ser {titulo}')
    if 'caduca a las 9:00' not in P['P6'] or 'a las 14:00' not in P['P6']: mal.append(P['P6'])
    if q in ('antes', 'formando'): ok = 'Aún no' in P['P1']
    else:
        ok = f"{est['l']:.2f} a {est['h']:.2f}" in P['P1'] and (f"{est['rel']:.2f}" in P['P2'] or not est['rel'])
        if q == 'plana': ok &= 'color' in P['P3']
        elif q == 'pequeña': ok &= 'pequeña' in P['P3']
        elif op: ok &= f"{op['e']:.2f}" in P['P3'] and f"{op['stop']:.2f}" in P['P4'] and f"{op['meta']:.2f}" in P['P4'] and f"{op['g']:+.1f}R" in P['P5']
        else: ok &= ('Buy' if s > 0 else 'Sell') + f" Stop en {est['nivel']:.2f}" in P['P3'] and f"{est['stop']:.2f}" in P['P4'] and f"{est['meta']:.2f}" in P['P4'] and f"{math.floor(100 / est['r'] / .01 + 1e-9) * .01:.2f} lotes" in P['P5']
    if not ok: mal.append(f'texto del panel ({q}): {P} {est}')
    m = re.match(r'Con tu bróker desde [\d.]+: (\d+), gana (\d+) %, suma ([+-][\d.]+)R', P['P7'])
    if not m or int(m[1]) != len(Z) or abs(int(m[2]) - 100 * sum(n['g'] > 0 for n in Z) / len(Z)) > .51 or abs(float(m[3]) - sum(n['g'] for n in Z)) > .06: mal.append(f'resumen: {P["P7"]} | {len(Z)} {sum(n["g"] for n in Z):+.2f}')
    print(('FALLA  ' if mal else 'OK     ') + f'{nombre}: {len(R)} operaciones, {len(dado)} avisos, acaba en «{P["P0"]}»' + ''.join('\n         ' + x for x in mal)); return not mal
def hasta(v, que, lado=None):
    """Corta los precios justo cuando el panel debe estar en ese estado"""
    for n in range(len(v) - 1, 9000, -1):
        e = referencia(v[n - 2600:n], 7, .5)[2]
        if e['que'] == que and (lado is None or e['s'] == lado): return v[:n]
    raise SystemExit(f'no hay ningún día «{que}»')
def corta(a): return hasta(*a)
if __name__ == '__main__':
    prog = os.path.abspath(sys.argv[1]); u = azar(1, 14000); w = azar(6, 14000, huecos=.03, raro=True); z = azar(9, 14000, tarde=.15); y = azar(10, 14000, primera=7.)
    C = [('Apertura azar 1, servidor a +7', azar(1, 36000), 7), ('Apertura azar 2, servidor a +5', azar(2, 14000), 5), ('Apertura azar 3, servidor en hora de Nueva York', azar(3, 14000), 0), ('Apertura azar 4, faltan velas', azar(4, 14000, huecos=.06), 7), ('Apertura azar 5, muy movido y sin comisión', azar(5, 14000, vol=.002), 7, 0), ('Apertura azar 6, saltos, sesiones cortas y velas planas', w, 7), ('Apertura azar 7, volumen mínimo 1', azar(7, 14000), 7, 50, 1.0), ('Apertura azar 8, casi sin movimiento', azar(8, 14000, vol=.00012), 7, 20), ('Apertura azar 9, tardes quietas', z, 7), ('Apertura azar 10, primera vela enorme', y, 7)]
    E = [(u, 'pendiente', 1), (u, 'pendiente', -1), (u, 'abierta', 1), (u, 'abierta', -1), (u, 'stop'), (u, 'objetivo'), (z, 'hora'), (u, 'anulada'), (y, 'caducada'), (u, 'antes'), (u, 'formando'), (w, 'plana'), (azar(8, 14000, vol=.00012), 'pequeña')]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(os.cpu_count()) as ex: K = list(ex.map(corta, E))
    C += [(f'Apertura, panel en «{e[1]}»' + ('' if len(e) < 3 else ', compra' if e[2] > 0 else ', venta'), k, 7) for e, k in zip(E, K)]
    C += [(os.path.basename(f), [tuple([int(float(x[0]))] + [float(y) for y in x[1:]]) for x in (l.split(',') for l in open(f))], 7) for f in sys.argv[2:]]
    with ThreadPoolExecutor(os.cpu_count()) as ex: sys.exit(0 if all(list(ex.map(lambda c: prueba(c[0], prog, *c[1:]), C))) else 1)
