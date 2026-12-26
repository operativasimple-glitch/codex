#!/usr/bin/env python3
"""Traduce un .mq5 a C++ con cambios puramente sintácticos (arrays e inputs)."""
import re, sys
src = open(sys.argv[1], encoding='utf-8-sig').read()
src = re.sub(r'^\s*#(property|include).*$', '', src, flags=re.M)
src = re.sub(r'^\s*input\s+group\s+.*$', '', src, flags=re.M)
src = re.sub(r'^#define\s+(\w+)\s+("[^"]*")', r'#define \1 string(\2)', src, flags=re.M)   # para poder sumarlo a otro texto
ins = re.findall(r'^\s*input\s+(\w+)\s+(\w+)\s*=', src, flags=re.M)
src = re.sub(r'^\s*input\s+(\w+)\s+(\w+)\s*=', r'\1 \2 =', src, flags=re.M)
T = r'(double|int|long|datetime|string|MqlRates|MqlCalendarValue|SSesion)'
src = re.sub(r'\b' + T + r'\s*&\s*(\w+)\s*\[\s*\]', r'MArr<\1> &\2', src)          # parámetros
def decl(m):
    return m.group(1) + 'MArr<' + m.group(2) + '> ' + re.sub(r'\[\s*\]', '', m.group(3)) + ';'
src = re.sub(r'^(\s*)' + T + r'\s+(\w+\[\s*\](?:\s*,\s*\w+\[\s*\])*)\s*;', decl, src, flags=re.M)
# MQL5 permite usar funciones antes de declararlas
protos = re.findall(r'^((?:bool|void|int|double|string|datetime)\s+\w+\([^;{}]*?\))\s*\n\s*\{', src, flags=re.M)
protos += re.findall(r'^((?:bool|void|int|double|string|datetime)\s+\w+\([^;{}]*?\))\s*\{', src, flags=re.M)
corte = src.index('//--- FUNCIONES' if '//--- FUNCIONES' in src else '//--- EMA del último elemento')
head = '\n'.join(p + ';' for p in dict.fromkeys(protos))
extra = re.findall(r'^enum ENUM_BLOQUEO.*?;\n', src, flags=re.M | re.S)
for e in extra: src = src.replace(e, '')
src = src[:corte] + ''.join(extra) + head + '\n' + src[corte:]
print('#include "mql5.h"\n' + src)
print('void PonInput(const std::string &k,double v){')
for t, n in ins:
    if t != 'string': print(f'  if(k=="{n}"){{ {n}=({t})v; return; }}')
print('  fprintf(stderr,"input desconocido %s\\n",k.c_str()); exit(2); }')
