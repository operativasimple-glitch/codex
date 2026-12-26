#!/usr/bin/env python3
"""Compara ICT_Indicador.mq5 con un cálculo aparte, sobre precios al azar y sobre un CSV real.
uso: ict.py programa [reales.csv]   (CSV: segundos del servidor, a +7 de Nueva York; apertura, máximo, mínimo, cierre; velas de 4 horas)"""
import math, os, random, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
D = lambda t: datetime.fromtimestamp(t, timezone.utc); H4 = 14400
def azar(sem, n, fines, deriva, vol=.012):
    g = random.Random(sem); p, t, v, m = 20000., int(datetime(2023, 1, 2, tzinfo=timezone.utc).timestamp()), [], 0.
    while len(v) < n:
        if fines and D(t).weekday() >= 5: t += H4; continue
        if g.random() < .01: m = (g.choice((-1, 0, 1, 1)) if 9e3 < p < 9e4 else 1 if p < 9e3 else -1) * deriva
        if g.random() < .01: p *= math.exp(g.gauss(0, 2 * vol))      # salto entre velas
        q = [p]
        for _ in range(4): p *= math.exp(m + vol / 2 * g.gauss(0, 1)); q.append(p)
        v.append((t, *(round(x, 2) for x in (q[0], max(q), min(q), p)))); t += H4
    return v
def mira(t, off): h = D(t + H4 - (off + 1) * 3600).hour; return any((x - h) % 24 < 4 for x in (8, 16, 20))   # hora central al cerrar la vela
def referencia(v, off, sp):
    """Operaciones, avisos y estado final con todas las velas de v; la última aún está abierta."""
    ops, avisos = [], {}; orden = plan = abierta = None; o, h, l, c = ([x[k] for x in v] for k in (1, 2, 3, 4)); N = len(v)
    tr = [0.] + [max(h[i], c[i - 1]) - min(l[i], c[i - 1]) for i in range(1, N)]
    for i in range(202, N):
        viva = i == N - 1; t = v[i][0]
        if orden and l[i] + sp < orden['e'] + .005:
            e = min(orden['e'], o[i] + sp); st = min(orden['s'], e - .5 * orden['a']); abierta = dict(orden, i=i, e=e, s0=st, s=st, alto=e); orden = None
        if abierta:
            x = abierta; fin = None
            if l[i] < x['s'] + .005: fin = x['s'] if i == x['i'] else min(x['s'], o[i])
            if fin is not None or viva: ops.append(dict(t1=v[x['i']][0], e=x['e'], t2=t + H4, sale=c[i] if fin is None else fin, s0=x['s0'], f0=x['t0'], base=x['base'], borde=x['borde'], cerrada=fin is not None))
            if fin is not None: abierta = None
            elif not viva:
                x['alto'] = max(x['alto'], c[i]); s = x['alto'] - 3 * x['a']
                if mira(t, off) and s > x['s']: x['s'] = s; avisos[t] = ('sube', s)
        if viva: break
        if abierta: plan = None; continue
        ok = mira(t, off)
        if orden and ok and i - orden['k'] >= 12: orden = None; avisos[t] = ('quita',)
        if plan and l[i] <= plan['e']: plan = None
        media = sum(c[i - 199:i + 1]) / 200
        if c[i] > media and l[i] > h[i - 2] and (c[i] > max(h[i - 20:i]) or c[i - 1] > max(h[i - 21:i - 1])):
            a = sum(tr[i - 19:i + 1]) / 20; plan = dict(k=i, e=l[i], borde=l[i], base=h[i - 2], a=a, s=min(l[i - 2] - .1 * a, l[i] - .5 * a), t0=v[i - 2][0])
        if plan and ok: orden, plan = plan, None; avisos[t] = ('orden', orden['e'], orden['s'])
    return ops, avisos, orden, abierta, c[-1] > sum(c[-200:]) / 200
def ano(v, y): ini = datetime(y - 2, 1, 1, tzinfo=timezone.utc).timestamp(); return [x for x in v if x[0] >= ini and D(x[0]).year <= y]
def prueba(nombre, prog, v, off, sp=30):
    v = [(t + (off - 7) * 3600 // H4 * H4, *x) for t, *x in v]
    with tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False) as f: f.writelines(','.join(map(str, x)) + '\n' for x in v)
    r = subprocess.run([prog, f.name, str(off - 7), str(sp)], capture_output=True, text=True); os.unlink(f.name); L = r.stdout.splitlines(); mal = []
    if r.returncode or not L: print(f'FALLA  {nombre}: el programa se cae {r.stderr[-200:]}'); return False
    y = D(v[-1][0]).year; ops, _, orden, ab, sesgo = referencia(ano(v, y), off, sp / 100); A = sorted(tuple(map(float, x.split()[1:])) for x in L if x.startswith('OP '))
    R = sorted((n['t1'], n['e'], n['t2'], n['sale'], n['s0'], n['f0'], n['base'], n['borde']) for n in ops)
    if len(A) != len(R) or len(R) < 10 or any(abs(a - b) > .011 for x, z in zip(A, R) for a, b in zip(x, z)): mal.append(f'operaciones distintas: {len(A)} y {len(R)} {[(x, z) for x, z in zip(A, R) if max(abs(a - b) for a, b in zip(x, z)) > .011][:2]}')
    fin = L[-1].split()
    if fin[1] != '0': mal.append(f'{fin[1]} operaciones cerradas cambiaron')
    if fin[3] != str(off): mal.append(f'desfase {fin[3]}, debía ser {off}')
    if int(fin[5]) > 63: mal.append(f'un texto de {fin[5]} letras: MetaTrader lo corta a 63')
    # avisos: cada uno en la primera vela tras el cierre que lo provoca
    esp, sig = [], {a[0]: b[0] for a, b in zip(v, v[1:])}
    for q in sorted({D(x[0]).year for x in v}):
        w = ano(v, q)
        if len(w) > 250: esp += [(sig[t], a) for t, a in sorted(referencia(w, off, sp / 100)[1].items()) if D(sig.get(t, 0)).year == q and t > w[251][0]]
    dado = [(int(x.split()[1]), x.split(' ', 2)[2]) for x in L if x.startswith('AVISO ')]; dado = [x for x in dado if x[0] > v[252][0]]; ok = len(dado) == len(esp)
    for (t, x), (u, a) in zip(dado, esp):
        num = [float(y) for y in re.findall(r'\d+\.\d\d', x)][:len(a) - 1]
        ok &= t == u and {'orden': 'orden de compra limitada en', 'sube': 'sube el stop a', 'quita': 'quita la orden'}[a[0]] in x and len(num) == len(a) - 1 and all(abs(m - n) < .011 for m, n in zip(num, a[1:]))
    if not ok: mal.append(f'avisos distintos: {len(dado)} y {len(esp)} {[(x, z) for x, z in zip(dado, esp) if x[0] != z[0]][:2]}')
    P = {x[:2]: x[3:] for x in L if x[0] == 'P' and x[1].isdigit()}; Z = [n for n in ops if n['cerrada']]; g = [(n['sale'] - n['e']) / (n['e'] - n['s0']) for n in Z]
    if P['P0'] != ('COMPRA ABIERTA' if ab else 'PON UNA ORDEN DE COMPRA LIMITADA' if orden else 'ESPERA UNA RUPTURA CON FVG' if sesgo else 'SESGO BAJISTA: NO SE COMPRA'): mal.append('título: ' + P['P0'])
    if orden and (f"{orden['e']:.2f}" not in P['P2'] or f"{orden['s']:.2f}" not in P['P3'] or 'lotes' not in P['P4']) or ab and f"{ab['s']:.2f}" not in P['P3']: mal.append(f'precios del panel: {P}')
    if f'Desde {D(ano(v, y)[202][0]).year}: {len(Z)} cerradas, gana {100 * sum(x > 0 for x in g) / len(Z):.0f} %, suma {sum(g):+.1f}R sin swap' not in P['P7']: mal.append(f'resumen: {P["P7"]} | {len(Z)} {sum(g):+.2f}')
    print(('FALLA  ' if mal else 'OK     ') + f'{nombre}: {len(R)} operaciones, {len(dado)} avisos, acaba en «{P["P0"]}»' + ''.join('\n         ' + m for m in mal)); return not mal
if __name__ == '__main__':
    prog = os.path.abspath(sys.argv[1]); C = [('ICT azar 1, abierto siempre, servidor a +7', azar(1, 4300, False, .002), 7), ('ICT azar 2, sin fines de semana', azar(2, 3900, True, .002), 7), ('ICT azar 3, servidor a +5', azar(3, 4000, True, .003), 5),
        ('ICT azar 4, servidor en hora de Nueva York', azar(4, 4100, False, .003), 0), ('ICT azar 5, sin comisión', azar(5, 3950, True, .002), 7, 0), ('ICT azar 6, muy movido', azar(6, 4200, False, .004, .03), 7)]
    C += [(os.path.basename(f), [tuple([int(float(x[0]))] + [float(y) for y in x[1:]]) for x in (l.split(',') for l in open(f))], 7) for f in sys.argv[2:]]
    with ThreadPoolExecutor(os.cpu_count()) as ex: sys.exit(0 if all(list(ex.map(lambda c: prueba(c[0], prog, *c[1:]), C))) else 1)
