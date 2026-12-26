#!/usr/bin/env python3
"""Compara Oro_Indicador.mq5 con un cálculo aparte, sobre precios al azar y sobre un CSV real.
uso: oro.py programa [reales.csv]   (CSV: segundos del servidor, a +7 de Nueva York; apertura, máximo, mínimo, cierre; velas de 4 horas)"""
import os, re, subprocess, sys, tempfile
from itertools import accumulate
from concurrent.futures import ThreadPoolExecutor
from ict import D, H4, ano, azar
def mira(t, off): h = D(t + H4 - (off + 1) * 3600).hour; return any((x - h) % 24 < 4 for x in (8, 12, 20))   # hora central al cerrar la vela
def referencia(v, off, sp):
    """Operaciones, avisos y estado final con todas las velas de v; la última aún está abierta."""
    ops, avisos = [], {}; ab = roto = None; o, h, l, c = ([x[k] for x in v] for k in (1, 2, 3, 4)); N = len(v); tr = [0.] + [max(h[i], c[i - 1]) - min(l[i], c[i - 1]) for i in range(1, N)]; S = [0.] + list(accumulate(c))
    for i in range(202, N):
        viva = i == N - 1
        if ab:
            e, s, m, k = ab['e'], ab['s'], ab['m'], ab['i']; fin = None
            if l[i] < s + .005: fin = s if i == k else min(s, o[i])
            elif h[i] > m - .005: fin = m
            if fin is not None or viva: ops.append(dict(ab, t1=v[k][0], t2=v[i][0] + H4, sale=c[i] if fin is None else fin, cerrada=fin is not None))
            if fin is not None: ab = None
        if viva: break
        media = (S[i + 1] - S[i - 199]) / 200; techo = max(h[i - 20:i])
        if c[i] > techo and c[i] > media: roto = (techo, [v[j][0] for j in range(i - 20, i) if h[j] == techo])
        if mira(v[i][0], off):
            if roto and not ab and c[i] > roto[0] and c[i] > media:
                a = sum(tr[i - 19:i + 1]) / 20; e = round(o[i + 1] + sp, 2); ab = dict(i=i + 1, e=e, s=round(e - 1.5 * a, 2), m=round(e + 3 * a, 2), nivel=roto[0], tn=roto[1]); avisos[v[i][0]] = (ab['s'], ab['m'])
            roto = None
    return ops, avisos, ab, roto, sum(c[-200:]) / 200, max(h[N - 21:N - 1])
def prueba(nombre, prog, v, off, sp=30):
    v = [(t + (off - 7) * 3600 // H4 * H4, *x) for t, *x in v]
    with tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False) as f: f.writelines(','.join(map(str, x)) + '\n' for x in v)
    r = subprocess.run([prog, f.name, str(off - 7), str(sp)], capture_output=True, text=True); os.unlink(f.name); L = r.stdout.splitlines(); mal = []
    if r.returncode or not L: print(f'FALLA  {nombre}: el programa se cae {r.stderr[-200:]}'); return False
    y = D(v[-1][0]).year; ops, _, ab, roto, media, techo = referencia(ano(v, y), off, sp / 100); A = sorted(tuple(map(float, x.split()[1:])) for x in L if x.startswith('OP ')); R = sorted(ops, key=lambda n: n['t1'])
    if len(A) != len(R) or len(R) < 10 or any(max(abs(p - q) for p, q in zip(x, (n['t1'], n['e'], n['t2'], n['sale'], n['s'], n['m']))) > .011 or x[6] not in n['tn'] or abs(x[7] - n['nivel']) > .011 for x, n in zip(A, R)): mal.append(f'operaciones distintas: {len(A)} y {len(R)}')
    fin = L[-1].split()
    if fin[1] != '0': mal.append(f'{fin[1]} operaciones cerradas cambiaron')
    if fin[3] != str(off): mal.append(f'desfase {fin[3]}, debía ser {off}')
    if int(fin[5]) > 63: mal.append(f'un texto de {fin[5]} letras: MetaTrader lo corta a 63')
    if 'MEDIA 1' not in L: mal.append('la línea de la media no coincide')
    # avisos: cada uno en la primera vela tras el cierre que lo provoca
    esp, sig = [], {a[0]: b[0] for a, b in zip(v, v[1:])}
    for q in sorted({D(x[0]).year for x in v}):
        w = ano(v, q)
        if len(w) > 250: esp += [(sig[t], a) for t, a in sorted(referencia(w, off, sp / 100)[1].items()) if D(sig.get(t, 0)).year == q and t > w[251][0]]
    dado = [(int(x.split()[1]), x) for x in L if x.startswith('AVISO ')]; dado = [x for x in dado if x[0] > v[252][0]]; ok = len(dado) == len(esp)
    for (t, x), (u, a) in zip(dado, esp): num = [float(z) for z in re.findall(r'(?:stop|objetivo) (\d+\.\d\d)', x)]; ok &= t == u and 'compra ahora' in x and 'lotes' in x and len(num) == 2 and max(abs(m - n) for m, n in zip(num, a)) < .011
    if not ok: mal.append(f'avisos distintos: {len(dado)} y {len(esp)} {[(x, z) for x, z in zip(dado, esp) if x[0] != z[0]][:2]}')
    P = {x[:2]: x[3:] for x in L if x[0] == 'P' and x[1].isdigit()}; Z = [n for n in ops if n['cerrada']]; g = [(n['sale'] - n['e']) / (n['e'] - n['s']) for n in Z]; ahora = ab and ab['i'] == len(ano(v, y)) - 1; alza = v[-1][4] > media
    if P['P0'] != ('COMPRA AHORA, A MERCADO' if ahora else 'COMPRA ABIERTA' if ab else 'ESPERA A QUE ROMPA' if alza else 'SESGO BAJISTA: NO SE COMPRA'): mal.append('título: ' + P['P0'])
    pide = [f"{ab['s']:.2f}" in P['P3'], f"{ab['m']:.2f}" in P['P4'], f"{ab['e']:.2f}" in P['P2'], ('lotes' in P['P5']) == bool(ahora)] if ab else [f'{roto[0]:.2f}' in P['P2'] and 'Ha roto' in P['P2']] if roto else [f'{max(techo, media):.2f}' in P['P2']]
    if not all(pide): mal.append(f'precios del panel: {P}')
    q = re.match(r'Desde (\d+): (\d+) cerradas, gana (\d+) %, suma ([+-][\d.]+)R sin swap', P['P7'])
    if not q or int(q[1]) != D(ano(v, y)[202][0]).year or int(q[2]) != len(Z) or abs(int(q[3]) - 100 * sum(x > 0 for x in g) / len(Z)) > .51 or abs(float(q[4]) - sum(g)) > .06: mal.append(f'resumen: {P["P7"]} | {len(Z)} {sum(g):+.2f}')
    print(('FALLA  ' if mal else 'OK     ') + f'{nombre}: {len(R)} operaciones, {len(dado)} avisos, acaba en «{P["P0"]}»' + ''.join('\n         ' + m for m in mal)); return not mal
def hasta(v, estado, off=7):
    """Corta los precios justo cuando el panel debe estar en ese estado, para probar cada uno."""
    for n in range(len(v) - 1, 1500, -1):
        w = ano(v[:n], D(v[n - 1][0]).year); _, _, ab, roto, media, _ = referencia(w, off, .3); s = 'ahora' if ab and ab['i'] == len(w) - 1 else 'abierta' if ab else 'roto' if roto else 'sube' if w[-1][4] > media else 'baja'
        if s == estado: return v[:n]
if __name__ == '__main__':
    prog = os.path.abspath(sys.argv[1]); u = azar(1, 4300, False, .002); C = [('Oro azar 1, abierto siempre, servidor a +7', u, 7), ('Oro azar 2, sin fines de semana', azar(2, 3900, True, .002), 7), ('Oro azar 3, servidor a +5', azar(3, 4000, True, .003), 5),
        ('Oro azar 4, servidor en hora de Nueva York', azar(4, 4100, False, .003), 0), ('Oro azar 5, sin comisión', azar(5, 3950, True, .002), 7, 0), ('Oro azar 6, muy movido', azar(6, 4200, False, .004, .03), 7)]
    C += [(f'Oro, panel en «{e}»', hasta(u[1700:], e), 7) for e in ('ahora', 'abierta', 'roto', 'sube', 'baja')]
    C += [(os.path.basename(f), [tuple([int(float(x[0]))] + [float(y) for y in x[1:]]) for x in (l.split(',') for l in open(f))], 7) for f in sys.argv[2:]]
    with ThreadPoolExecutor(os.cpu_count()) as ex: sys.exit(0 if all(list(ex.map(lambda c: prueba(c[0], prog, *c[1:]), C))) else 1)
