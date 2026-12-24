#!/usr/bin/env python3
"""Copia tests/motor.inc dentro del bot y del indicador (bloque compartido).

El motor vive en un solo sitio; los dos .mq5 se entregan autocontenidos para
que instalarlos sea copiar dos archivos.   Uso: montar.py [--comprobar]"""
import re, sys, pathlib
AQUI = pathlib.Path(__file__).resolve().parent
motor = (AQUI / 'motor.inc').read_text(encoding='utf-8')
PAT = re.compile(r'//\+-+\+\n//\| >>> MOTOR DE NIVELES.*?<<< FIN DEL MOTOR DE NIVELES[^\n]*\n//\+-+\+\n', re.S)
mal = 0
for f in ('TresNiveles_Bot.mq5', 'TresNiveles_Indicador.mq5'):
    p = AQUI.parent / f
    viejo = p.read_text(encoding='utf-8-sig')
    assert len(PAT.findall(viejo)) == 1, f'{f}: no encuentro el bloque del motor'
    nuevo = PAT.sub(lambda m: motor, viejo)
    if '--comprobar' in sys.argv:
        mal += nuevo != viejo
        print(f, 'OK' if nuevo == viejo else 'DISTINTO del motor')
    else:
        p.write_text(nuevo, encoding='utf-8-sig')   # MetaEditor necesita BOM para los acentos
sys.exit(1 if mal else 0)
