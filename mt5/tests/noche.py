#!/usr/bin/env python3
"""Compara Noche_Indicador.mq5 con un cálculo aparte, sobre precios al azar y sobre un CSV real.
uso: noche.py programa [reales.csv]   (CSV: segundos en hora de Nueva York, apertura, máximo, mínimo, cierre; velas de 30 min)"""
import math, os, random, statistics, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
U = timezone.utc
# Calendario oficial de la Bolsa de Nueva York, escrito a mano: días cerrados y días que acaban a mediodía
CERRADO = {date.fromisoformat(x) for x in '2025-01-01 2025-01-20 2025-02-17 2025-04-18 2025-05-26 2025-06-19 2025-07-04 2025-09-01 2025-11-27 2025-12-25 2026-01-01 2026-01-19 2026-02-16 2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26 2026-12-25'.split()}
CORTO = {date.fromisoformat(x) for x in '2025-07-03 2025-11-28 2025-12-24 2026-11-27 2026-12-24'.split()}
MUDO = {date(2025, 4, 18), date(2025, 12, 25), date(2026, 1, 1), date(2026, 4, 3), date(2026, 12, 25), date(2025, 1, 1)}   # sin una sola vela
def habil(d): return d.weekday() < 5 and d not in CERRADO and d not in CORTO
def azar(sem, dias, continuo):
    g = random.Random(sem); p, vol, v, d = 20000., .012, [], date(2025, 6, 2)
    for _ in range(dias):
        vol = min(.03, max(.005, vol * math.exp(.12 * g.gauss(0, 1))))
        for k in range(48):
            m = k * 30; w = d.weekday()
            if w == 5 or (w == 4 and m >= 1020) or (w == 6 and m < 1080): continue
            if m // 60 == 17 and not continuo: continue
            if d in MUDO and m < 1080: continue
            if d + timedelta(1) in MUDO and m >= 1020: continue
            if (d in CERRADO or d in CORTO) and 780 <= m < 1080: continue
            if g.random() < .004: p *= math.exp(-1.5 * vol)      # salto entre dos velas, a veces por encima del stop
            if d == date(2026, 4, 2) and 570 <= m < 960: p *= .999   # señal segura en la víspera del Viernes Santo
            o = p; q = [o]
            for _ in range(4): p *= math.exp(vol / math.sqrt(46 * 4) * g.gauss(0, 1) * (3 if g.random() < .01 else 1)); q.append(p)
            v.append((int(datetime(d.year, d.month, d.day, tzinfo=U).timestamp()) + m * 60, *(round(x, 2) for x in (o, max(q), min(q), p))))
        d += timedelta(1)
    return v
def referencia(v):
    """Noches, señales y resumen. Las horas son de Nueva York."""
    B = {}
    for t, *x in v: z = datetime.fromtimestamp(t, U); B[(z.date(), z.hour * 60 + z.minute)] = x
    ult = datetime.fromtimestamp(v[-1][0], U); D = []
    for d in sorted({k[0] for k in B}):
        s = [B[d, m] for m in range(570, 960, 30) if (d, m) in B]
        if habil(d) and len(s) >= 12 and (d, 930) in B and (d, 930) != (ult.date(), ult.hour * 60 + ult.minute): D.append((d, max(x[1] for x in s), min(x[2] for x in s), s[-1][3]))
    N, S = [], []
    for i in range(20, len(D)):
        d, h, l, c = D[i]
        if h <= l or 100 * (c - l) / (h - l) >= 30: continue
        e = d + timedelta(2 if d.weekday() == 4 else 0)
        if not habil(e + timedelta(1)): continue
        S.append((i, d, e)); sd = statistics.stdev(D[j][3] / D[j - 1][3] - 1 for j in range(i - 19, i + 1))
        ks = [(e, m) for m in range(1080, 1440, 30)] + [(e + timedelta(1), m) for m in range(0, 570, 30)]; ks = [k for k in ks if k in B]
        if not ks or ks[0][0] != e or ks[0][1] > 1200: continue
        p1 = B[ks[0]][0]; st = p1 - sd * p1; sale = None
        for k in ks:
            o, _, lo, c2 = B[k]; fin = k; p2 = c2
            if lo <= st: p2 = min(st, o); sale = k; break
        abierta = sale is None and ult < datetime(e.year, e.month, e.day, 9, 30, tzinfo=U) + timedelta(1)
        f = lambda k: int(datetime(k[0].year, k[0].month, k[0].day, tzinfo=U).timestamp()) + k[1] * 60
        N.append(dict(i=i, dia=d, entra=e, t1=f(ks[0]), p1=p1, t2=f(fin) + 1800, p2=p2, st=st, r=(p2 - p1 - 1.5) / (sd * p1), abierta=abierta))
    return N, S
def prueba(nombre, prog, v, off, vivo=22):
    with tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False) as f: f.writelines(f'{t + off * 3600},{o},{h},{l},{c}\n' for t, o, h, l, c in v)
    r = subprocess.run([prog, f.name, str(off - 7)], capture_output=True, text=True); os.unlink(f.name); L = r.stdout.splitlines(); mal = []
    if r.returncode or not L: print(f'FALLA  {nombre}: el programa se cae'); return False
    N, S = referencia(v); ny = lambda t: datetime.fromtimestamp(int(t) - off * 3600, U)
    A = sorted(tuple(map(float, x.split()[1:])) for x in L if x.startswith('NOCHE ')); R = sorted((n['t1'] + off * 3600, n['p1'], n['t2'] + off * 3600, n['p2'], n['st']) for n in N)
    if A and N[-1]['abierta']: A[-1] = A[-1][:3] + (R[-1][3],) + A[-1][4:]   # la noche en curso se dibuja con la última vela cerrada, no al instante
    if len(A) != len(R) or not R or any(abs(a - b) > .011 for x, y in zip(A, R) for a, b in zip(x, y)): mal.append(f'noches distintas: {len(A)} y {len(R)} {[(x, y) for x, y in zip(A, R) if max(abs(a - b) for a, b in zip(x, y)) > .011][:2]}')
    fin = L[-1].split() if L else ['']*4; Z = [n for n in N if not n['abierta']]; tot = sum(n['r'] for n in Z); gana = sum(n['r'] > 0 for n in Z)
    if fin[:2] != ['CAMBIOS', '0']: mal.append('una noche cerrada cambió: ' + ' '.join(fin[:2]))
    if fin[3:4] != [str(off)]: mal.append(f'desfase {fin[3:4]}, debía ser {off}')
    if int(fin[5]) > 63: mal.append(f'un texto de {fin[5]} letras: MetaTrader lo corta a 63')
    if f'Últimas {len(Z)} noches: gana {100 * gana / max(1, len(Z)):.0f} %, suma {tot:+.1f}R' not in L[-1]: mal.append(f'resumen: {L[-1]} | {len(Z)} {gana} {tot:+.2f}')
    P = [(ny(x.split()[1]), x.split(' ', 2)[2]) for x in L if x.startswith('PANEL ')]; av = [(ny(x.split()[1]), x) for x in L if x.startswith('AVISO ')]
    compra = [t for (t, x), (_, a) in zip(P, [(0, '')] + P) if ': COMPRA|' in x and ': COMPRA|' not in a]; debe = [d for i, d, e in S if i >= vivo]
    if [t.date() for t in compra if t.date() >= debe[0]] != debe or any((t.hour, t.minute) != (16, 0) for t in compra): mal.append(f'el panel no dice COMPRA a las 16:00 justo los días con señal: {sorted({str(t.date()) for t in compra} ^ {str(d) for d in debe})[:6]} {[str(t) for t in compra if (t.hour, t.minute) != (16, 0)][:4]}')
    ini = N[0]['dia'] if not debe else debe[0]; ent = [t for t, x in av if 'toca comprar' in x]; sal = [t for t, x in av if 'cierra la compra' in x]; E1 = [n['entra'] for n in N if n['i'] >= vivo]
    if [t.date() for t in ent if t.date() >= ini] != E1 or any((t.hour, t.minute) != (18, 0) for t in ent): mal.append('avisos de entrada')
    if [t.date() - timedelta(1) for t in sal if t.date() > ini] != [e for e in E1 if e + timedelta(1) <= ny(v[-1][0] + off * 3600).date()] or any(t.hour != 9 or t.minute < 25 for t in sal): mal.append('avisos de salida')
    ch = lambda h, m: f'{(h + off) % 24:02d}:{m:02d} en el gráfico'
    if any(f'17:05 ({ch(18, 5)})' not in x or f'Cierra a las 08:25 ({ch(9, 25)})' not in x or ('EL DOMINGO' in x) != ('el domingo' in x) or ('EL DOMINGO' in x) != (t.weekday() in (4, 6)) for t, x in P if ': COMPRA|' in x): mal.append('horas del panel')
    if any('lotes' not in x for t, x in P if ': COMPRA|' in x or x.startswith('COMPRADO')): mal.append('falta el tamaño')
    print(('FALLA  ' if mal else 'OK     ') + f'{nombre}: {len(N)} noches, {len(compra)} días con COMPRA, {len(ent)} avisos de entrada y {len(sal)} de salida' + ''.join('\n         ' + m for m in mal)); return not mal
if __name__ == '__main__':
    prog = os.path.abspath(sys.argv[1]); C = [('azar 1, servidor a +7', azar(1, 395, False), 7), ('azar 2, servidor en hora de Nueva York', azar(2, 395, False), 0), ('azar 3, servidor en UTC de invierno', azar(3, 395, False), 5),
        ('azar 4, bróker que no para a las 17:00', azar(4, 395, True), 7), ('azar 5, bróker que no para, a +5', azar(5, 395, True), 5), ('azar 6, servidor a -3', azar(6, 395, False), -3)]
    if len(sys.argv) > 2: C.append(('precios reales', [tuple([int(float(x[0]))] + [float(y) for y in x[1:]]) for x in (l.split(',') for l in open(sys.argv[2]))], 7))
    with ThreadPoolExecutor(os.cpu_count()) as ex: sys.exit(0 if all(list(ex.map(lambda c: prueba(c[0], prog, *c[1:]), C))) else 1)
