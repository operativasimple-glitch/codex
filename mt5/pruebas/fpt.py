#!/usr/bin/env python3
"""Prueba la estrategia FPT (Fair Price Theory) con velas reales de 1 minuto y compara el bot con este cálculo.

    python3 mt5/pruebas/fpt.py      (necesita g++; Yahoo solo da los últimos 30 días de 1 minuto)"""
import json,os,random,subprocess,sys,tempfile,time,urllib.request
from datetime import date,datetime
from pathlib import Path
from zoneinfo import ZoneInfo
NY=ZoneInfo('America/New_York'); AQUI=Path(__file__).resolve().parent.parent
def baja(s):
    f=Path(tempfile.gettempdir())/f'fpt_{s}_{date.today()}.json'
    if f.exists(): return json.loads(f.read_text())
    r={}; y=time.time(); a=y-29*86400
    while a<y:
        u=f'https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1m&period1={int(a)}&period2={int(min(a+7*86400,y))}'
        j=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60))['chart']['result'][0]; q=j['indicators']['quote'][0]
        for x in zip(j.get('timestamp') or [],*(q.get(c) or [] for c in ('open','high','low','close'))):
            if None not in x and x[0]%60==0: r[x[0]]=x
        a+=7*86400
    v=[r[k] for k in sorted(r)]; f.write_text(json.dumps(v)); return v
def opera(v,modo='empuje',rr=1.,coste=2.,N=5,azar=None,perd=99):
    """Una operación a la vez. Entra en la apertura de la vela siguiente a la señal. Devuelve (instante, sentido, tipo, fin, resultado en R)"""
    r=[]; atr=0; libre=-1; H=[datetime.fromtimestamp(x[0],NY) for x in v]; M=[h.hour*60+h.minute for h in H]; dia=None; justo={}
    for k,(t,o,h,l,c) in enumerate(v):
        atr=h-l if k==0 else atr+(max(h,v[k-1][4])-min(l,v[k-1][4])-atr)/14; m=M[k]
        if H[k].date()!=dia: dia=H[k].date(); justo={}; malas=0
        if m in(570,840): justo[m]=o
        ini=840 if m>=840 else 570; d=m-ini
        if d<0 or d>=(90 if ini==570 else 60) or ini not in justo or k<=max(libre,58) or k+1>=len(v) or malas>=perd: continue
        s=(c>o)-(c<o)
        if not s or h<=l or (o-l if s>0 else h-o)>.2*(h-l) or not all(c>x[2] if s>0 else c<x[3] for x in v[k-N:k]): continue
        F=justo[ini]; tipo='empuje' if d<15 else 'vuelta'
        if tipo=='empuje' and (d<3 or s*(c-F)<=0 or modo=='vuelta'): continue
        if tipo=='vuelta' and (s*(F-c)<=0 or modo=='empuje'): continue
        if azar: s=azar.choice((1,-1))
        sl=50 if atr>20 else 25 if atr>=7 else 16.5; e=v[k+1][1]; q=k+1; g=None
        while q<len(v) and g is None:
            _,_,hh,ll,_=v[q]
            if M[q]>=955 or M[q]<565: g=s*(v[q][1]-e)/sl; break
            if (ll<=e-sl if s>0 else hh>=e+sl): g=-1
            elif (hh>=e+sl*rr if s>0 else ll<=e-sl*rr): g=rr
            else: q+=1
        if g is None: break
        r.append((v[k+1][0],s,tipo,v[min(q,len(v)-1)][0],g-coste/sl)); libre=q-1; malas+=g<=0
    return r
def resumen(r):
    x=[a[4] for a in r]; n=len(x); m=sum(x)/n; D={}
    for a in r: D.setdefault(a[0]//86400,[]).append(a[4])
    L=list(D.values()); z=random.Random(1); b=sorted((lambda q:sum(map(sum,q))/sum(map(len,q)))([z.choice(L) for _ in L]) for _ in range(1000)); return f'{n:4} operaciones en {len(L)} días, gana {sum(y>0 for y in x)/n:.0%}, media {m:+.3f} veces el riesgo (95%: {b[25]:+.2f} a {b[974]:+.2f})'
if __name__=='__main__':
    v=baja('NQ=F'); print('Nasdaq,',datetime.fromtimestamp(v[0][0],NY).date(),'a',datetime.fromtimestamp(v[-1][0],NY).date())
    for co in(.75,2.):
        for m in('empuje','vuelta','completa'):
            for rr in(1.,1.5): print(f'coste {co:4} puntos | {m:8} 1:{rr:<3} |',resumen(opera(v,m,rr,co)))
    print('a cara o cruz, 1:1, coste 2     |',resumen([x for i in range(20) for x in opera(v,'completa',1.,2.,azar=random.Random(i))]))
    d=Path(tempfile.mkdtemp()); T=AQUI/'tests'; (d/'b.cpp').write_text(subprocess.run([sys.executable,T/'traducir.py',AQUI/'FPT_Bot.mq5'],capture_output=True,text=True,check=True).stdout)
    subprocess.run(['g++','-std=c++20','-O2','-w',f'-I{T}',f'-DBOT_CPP="{d}/b.cpp"',T/'fpt_main.cpp','-o',d/'fpt'],check=True)
    (d/'v.csv').write_text('\n'.join(f"{int(x[0]+datetime.fromtimestamp(x[0],NY).utcoffset().total_seconds()+7*3600)},{x[1]},{x[2]},{x[3]},{x[4]}" for x in v)); mal=0
    for num,m in enumerate(('empuje','completa','vuelta')):
        for rr in(1.,1.5):
            p=subprocess.run([d/'fpt',d/'v.csv','0',f'InpModo={num}',f'InpRR={rr}','InpObjetivo=0','InpTotal=90','InpDiaria=80','InpMaxPerdidas=99','InpMaxOps=99','InpRiesgo=0.5'],capture_output=True,text=True,check=True); B=[l.split(',') for l in p.stdout.split()]; P=opera(v,m,rr,0)
            b=[(int(x[0]),1 if x[1]=='compra' else -1,x[2],float(x[6])>0) for x in B]; q=[(int(t+datetime.fromtimestamp(t,NY).utcoffset().total_seconds()+7*3600),s,k,g>0) for t,s,k,_,g in P]; ig=len(set(b)&set(q)); ok=ig>=.97*max(len(b),len(q)); mal+=not ok; print(f'bot frente a cálculo, {m} 1:{rr}: {ig} iguales de {len(b)} y {len(q)}','BIEN' if ok else 'MAL')
            if not ok or '-v' in sys.argv: print('  solo bot',sorted(set(b)-set(q))[:4],'solo cálculo',sorted(set(q)-set(b))[:4])
    p=subprocess.run([d/'fpt','limites'],capture_output=True,text=True); print(p.stdout.strip()); mal+=p.returncode
    p=subprocess.run([d/'fpt',d/'v.csv','2'],capture_output=True,text=True,check=True); print('Con los valores de fábrica y spread de 2 puntos:\n'+p.stderr); sys.exit(bool(mal))
