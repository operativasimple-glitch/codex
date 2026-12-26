#!/usr/bin/env python3
"""Compara Judas_Indicador.mq5 con un cálculo aparte, sobre precios al azar y sobre un CSV real.
uso: judas.py programa [reales.csv]   (CSV: segundos del servidor, a +7 de Nueva York; apertura, máximo, mínimo, cierre; velas de 1 hora)"""
import math, os, random, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
D = lambda t: datetime.fromtimestamp(t, timezone.utc)
def azar(sem, n, vol=.0025, huecos=0., raro=False):
    """Velas de 1 h del servidor (+7): de lunes a viernes, sin la primera hora del día. La noche tiende a volver, para que haya barridas. raro: saltos de precio entre velas, medias sesiones y noches sin la vela de las 6:00"""
    g = random.Random(sem); p, t, v = 20000., int(datetime(2024, 3, 4, tzinfo=timezone.utc).timestamp()), []; m = p
    while len(v) < n:
        d = D(t)
        if raro and d.hour == 0: corto, falta = g.random() < .1, g.random() < .15
        if d.weekday() < 5 and d.hour and g.random() >= huecos and not (raro and (corto and d.hour > 12 or falta and d.hour == 13)):
            if raro: p *= math.exp(vol * g.gauss(0, 1.2) * (g.random() < .2))
            if d.hour == 7: m = p
            q = [p]; tira = .25 * math.log(m / p) if 7 <= d.hour < 15 else 0.
            for _ in range(4): p *= math.exp(tira / 4 + vol / 2 * g.gauss(0, 1)); q.append(p)
            v.append((t, *(round(x, 2) for x in (q[0], max(q), min(q), p))))
        t += 3600
    return v
def referencia(v, off, sp, F=22, aleja=.1):
    """Operaciones, avisos y estado con todas las velas de v; la última aún está abierta."""
    dia = {}; [dia.setdefault((x[0] + (6 - off) * 3600) // 86400, {}).__setitem__((x[0] + (6 - off) * 3600) % 86400 // 3600, x) for x in v]; ult = v[-1][0]; hoy = max(dia); tr = []; prev = None; ops = []; estado = {}; cajas = {}
    for d in sorted(dia):
        B = dia[d]; laboral = (d + 4) % 7 in (1, 2, 3, 4, 5); asia = [B[k] for k in range(2, 6) if k in B]; est = dict(que='antes')
        if len(tr) >= 14 and asia and laboral and 6 in B:
            a = sum(tr[-14:]) / 14; o = B[6][1]; hi, lo = max(x[2] for x in asia), min(x[3] for x in asia); cajas[d] = (hi, lo, o); s = 0; xh = xl = o; roto = dos = barre = False; cerradas = [k for k in range(6, 13) if k in B and B[k][0] != ult]
            for k in cerradas:
                _, _, h, l, c = B[k]
                if s: roto |= l <= stop if s > 0 else h >= stop; continue
                xh, xl = max(xh, h), min(xl, l); up, dn = xh > hi and xh - o >= aleja * a, xl < lo and o - xl >= aleja * a; barre = up or dn
                if up and dn: dos = True; break
                if up and c < o: s, stop = -1, xh
                elif dn and c > o: s, stop = 1, xl
            lado = s and s * (B[cerradas[-1]][4] - o) > 0; E = [k for k in range(13, F) if k in B]; est = dict(que='dos' if dos else 'nada' if not s and not barre else 'sin vuelta' if not s else 'roto' if roto else 'otro lado' if not lado else 'posible', s=s, hi=hi, lo=lo, o=o)
            if E and s and not dos and not roto and lado and cerradas[-1] == 12:
                e = B[E[0]][1] + (sp if s > 0 else 0); r = s * (e - stop)
                if r > .03 * a:
                    fin = t2 = None; C = [k for k in range(F, 24) if k in B]
                    for k in E:
                        t, p, h, l, c = B[k]; gira = 0 if s > 0 else sp
                        if (l <= stop) if s > 0 else (h + sp >= stop): fin = p + gira if k != E[0] and s * (p + gira - stop) <= 0 else stop; t2 = t + 3600; break
                    toca = fin is not None; abierta = not toca and not C and d == hoy
                    if not toca: fin, t2 = (B[C[0]][1] + gira, B[C[0]][0]) if C else (c + gira, t + 3600)
                    ops.append(dict(t1=B[E[0]][0], e=e, t2=t2, sale=fin, stop=stop, s=s, cerrada=not abierta, r=s * (fin - e) / r)); est.update(que='entra' if abierta and B[E[0]][0] == ult else 'abierta' if abierta else 'stop' if toca else 'cierra', op=ops[-1])
        estado = est
        if len(B) >= 14 and laboral:
            H, L = max(x[2] for x in B.values()), min(x[3] for x in B.values()); tr.append(max(H, prev or H) - min(L, prev or L)); prev = B[max(B)][4]
    return ops, estado, cajas, (max(B) if B else 0), hoy
def ano(v, y): ini = datetime(y - 2, 1, 1, tzinfo=timezone.utc).timestamp(); return [x for x in v if x[0] >= ini and D(x[0]).year <= y]
MOTIVO = {'dos': 'los dos lados', 'nada': 'No ha barrido', 'sin vuelta': 'no ha vuelto', 'roto': 'tocó el stop', 'otro lado': 'otra vez de lado'}
def prueba(nombre, prog, v, off, sp=30, cierre=15):
    F = cierre + 7 if 9 <= cierre <= 15 else 22; v = [(t + (off - 7) * 3600, *x) for t, *x in v]   # F: la misma hora, contada desde las 17:00 centrales
    with tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False) as f: f.writelines(','.join(map(str, x)) + '\n' for x in v)
    r = subprocess.run([prog, f.name, str(off - 7), str(sp), str(cierre)], capture_output=True, text=True); os.unlink(f.name); L = r.stdout.splitlines(); mal = []
    if r.returncode or not L: print(f'FALLA  {nombre}: el programa se cae {r.stderr[-200:]}'); return False
    w = ano(v, D(v[-1][0]).year); ops, est, cajas, hora, hoy = referencia(w, off, sp / 100, F); A = sorted(tuple(map(float, x.split()[1:])) for x in L if x.startswith('OP ')); R = sorted((n['t1'], n['e'], n['t2'], n['sale'], n['stop']) for n in ops)
    if len(A) != len(R) or len(R) < 10 or any(abs(p - q) > .011 for x, z in zip(A, R) for p, q in zip(x, z)): mal.append(f'operaciones distintas: {len(A)} y {len(R)} {[(x, z) for x, z in zip(A, R) if max(abs(p - q) for p, q in zip(x, z)) > .011][:2]}')
    fin = L[-1].split()
    if fin[1] != '0': mal.append(f'{fin[1]} operaciones cerradas cambiaron')
    if fin[3] != str(off): mal.append(f'desfase {fin[3]}, debía ser {off}')
    if int(fin[5]) > 63: mal.append(f'un texto de {fin[5]} letras: MetaTrader lo corta a 63')
    G = sorted(tuple(map(float, x.split()[2:])) for x in L if x.startswith('DIA F')); Q = sorted((x[1], x[0]) for d, x in cajas.items() if hoy - d < 30)
    if sorted((min(x[1], x[3]), max(x[1], x[3])) for x in G) != [tuple(round(y, 4) for y in x) for x in Q]: mal.append(f'cajas de Asia distintas: {len(G)} y {len(Q)}')
    # avisos: entrar en la primera vela de la decisión; cerrar en la de salida, si no saltó el stop
    ini = float(L[-2].split()[1]); esp = []; T = {x[0] for x in v}
    for y in sorted({D(x[0]).year for x in v if x[0] > ini}):
        for n in referencia(ano(v, y), off, sp / 100, F)[0]:
            if D(n['t1']).year == y: esp += ([(n['t1'], 'compra ahora' if n['s'] > 0 else 'vende ahora', n['stop'])] if n['t1'] > ini else []) + ([(n['t2'], 'cierra la operación', None)] if n['cerrada'] and n['t2'] > ini and n['t2'] in T and (n['t2'] + (6 - off) * 3600) % 86400 // 3600 >= F and abs(n['sale'] - n['stop']) > .011 else [])
    dado = [(int(x.split()[1]), x) for x in L if x.startswith('AVISO ')]
    if len(dado) != len(esp) or any(t != u or q not in x or z and f'stop {z:.2f}' not in x for (t, x), (u, q, z) in zip(dado, sorted(esp, key=lambda k: k[0]))): mal.append(f'avisos distintos: {len(dado)} y {len(esp)} {[(x, z) for x, z in zip(dado, esp) if x[0] != z[0]][:2]}')
    P = {x[:2]: x[3:] for x in L if x[0] == 'P' and x[1].isdigit()}; Z = [n for n in ops if n['cerrada']]; q = est['que']; op = est.get('op')
    titulo = {'entra': 'COMPRA AHORA, A MERCADO' if est.get('s') == 1 else 'VENDE AHORA, A MERCADO', 'abierta': 'COMPRA ABIERTA' if est.get('s') == 1 else 'VENTA ABIERTA', 'stop': 'HOY YA HA SALTADO EL STOP', 'cierra': 'CIERRA SI SIGUE ABIERTA'}.get(q, 'HOY NO SE OPERA' if q != 'antes' and hora >= 13 else 'ESPERA: SE DECIDE A LAS 6:00')
    if f'cierra a las {F - 7}:00' not in P['P6']: mal.append(f'hora de cierre: {P["P6"]}')
    if P['P0'] != titulo: mal.append(f'título: {P["P0"]}, debía ser {titulo}')
    if q == 'antes': ok = 'Aún no' in P['P1']
    else: ok = f"{est['lo']:.2f} a {est['hi']:.2f}" in P['P1'] and f"{est['o']:.2f}" in P['P2'] and (f"{op['e']:.2f}" in P['P3'] and f"{op['stop']:.2f}" in P['P4'] and (('lotes' in P['P5']) if q == 'entra' else f"{op['r']:+.1f}R" in P['P5']) if op else ('posible ' + ('compra' if est['s'] > 0 else 'venta') if q == 'posible' and hora < 13 else MOTIVO.get(q, '')) in P['P3'])
    if not ok: mal.append(f'texto del panel ({q}): {P}')
    m = re.match(r'Desde (\d+): (\d+) cerradas, gana (\d+) %, suma ([+-][\d.]+)R', P['P7'])
    if not m or int(m[2]) != len(Z) or abs(int(m[3]) - 100 * sum(n['r'] > 0 for n in Z) / len(Z)) > .51 or abs(float(m[4]) - sum(n['r'] for n in Z)) > .06: mal.append(f'resumen: {P["P7"]} | {len(Z)} {sum(n["r"] for n in Z):+.2f}')
    print(('FALLA  ' if mal else 'OK     ') + f'{nombre}: {len(R)} operaciones, {len(dado)} avisos, acaba en «{P["P0"]}»' + ''.join('\n         ' + x for x in mal)); return not mal
def hasta(v, que, lado=None, noche=False):
    """Corta los precios justo cuando el panel debe estar en ese estado."""
    for n in range(len(v) - 1, 3000, -1):
        _, e, _, h, _ = referencia(ano(v[:n], D(v[n - 1][0]).year)[-900:], 7, .3)
        if e['que'] == que and (lado is None or e['s'] == lado) and (que == 'antes' or 'op' in e or (h < 13) == noche): return v[:n]
if __name__ == '__main__':
    prog = os.path.abspath(sys.argv[1]); u = azar(1, 9000); C = [('Judas azar 1, servidor a +7', u, 7), ('Judas azar 2, servidor a +5', azar(2, 7000), 5), ('Judas azar 3, servidor en hora de Nueva York', azar(3, 7000), 0), ('Judas azar 4, faltan velas', azar(4, 7000, huecos=.04), 7), ('Judas azar 5, muy movido y sin comisión', azar(5, 7000, vol=.006), 7, 0), ('Judas azar 6, saltos, medias sesiones y noches sin una vela', azar(6, 9000, raro=True), 7), ('Judas azar 7, cierre a las 14:00', azar(7, 8000, raro=True), 7, 30, 14), ('Judas azar 8, cierre a las 9:00 y servidor a +5', azar(8, 7000), 5, 30, 9), ('Judas azar 9, hora de cierre imposible', azar(9, 6000), 7, 30, 16), ('Judas azar 10, hora de cierre demasiado temprana', azar(10, 5000), 7, 30, 8)]
    E = [('entra', 1), ('entra', -1), ('abierta', 1), ('abierta', -1), ('stop', None), ('cierra', None), ('dos', None), ('nada', None), ('sin vuelta', None), ('roto', None), ('otro lado', None), ('antes', None)]; N = [('posible', 1), ('posible', -1), ('nada', None), ('sin vuelta', None)]
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        C += [(f'Judas, panel en «{q}»' + (' de noche' if n else '') + ('' if s is None else ', compra' if s > 0 else ', venta'), hasta(u, q, s, n), 7) for q, s, n in [(q, s, False) for q, s in E] + [(q, s, True) for q, s in N]]
        C += [(os.path.basename(f), [tuple([int(float(x[0]))] + [float(y) for y in x[1:]]) for x in (l.split(',') for l in open(f))], 7) for f in sys.argv[2:]]; sys.exit(0 if all(list(ex.map(lambda c: prueba(c[0], prog, *c[1:]), C))) else 1)
