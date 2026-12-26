"""Plan para crecer con cuentas FTMO EE. UU. de 1 paso: Nasdaq tras un dia debil y oro tras un tramo fuerte.
Uso: python crecer.py [carpeta para los precios]. Necesita numpy, pandas y g++. Tarda menos de un minuto."""
import sys,os,json,time,tempfile,subprocess,urllib.request,urllib.parse,datetime as dt
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
import numpy as np,pandas as pd
NY=ZoneInfo('America/New_York'); T=sys.argv[1] if len(sys.argv)>1 else tempfile.mkdtemp(); RIESGO=1.5
def baja(s,i,dias):
    f=os.path.join(T,f'{s}_{i}.json')
    if not os.path.exists(f):
        y=int(time.time()); u=f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?interval={i}&period1={y-dias*86400}&period2={y}'
        open(f,'wb').write(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read())
    x=json.load(open(f))['chart']['result'][0]; q=x['indicators']['quote'][0]; return [v for v in zip(x['timestamp'],q['open'],q['high'],q['low'],q['close']) if None not in v]
def diario(s):
    d=pd.DataFrame(baja(s,'1d',7900),columns=['t','o','h','l','c']); d.index=pd.to_datetime(d.t,unit='s').dt.normalize(); return d[~d.index.duplicated(keep='last')]
with ThreadPoolExecutor(4) as ex: (Q,G,nq,gc)=[a.result() for a in (ex.submit(diario,'QQQ'),ex.submit(diario,'GLD'),ex.submit(baja,'NQ=F','1h',725),ex.submit(baja,'GC=F','1h',725))]
ix=Q.index.intersection(G.index); S={}
for n,d,c in(('N',Q,.00015),('O',G,.0002)):
    d=d.loc[ix]; sd=d.c.pct_change().rolling(20).std(); z=(d.c-d.l)/(d.h-d.l).replace(0,np.nan)<.3 if n=='N' else (d.c/d.c.shift(5)-1>1.5*sd)|(d.c>.99*d.c.rolling(55).max()); S[n]=pd.DataFrame(dict(z=z,sd=sd,x=((d.o.shift(-1)/d.c-1)-c)/sd,c=c))
dias=[t for t in ix if t>=pd.Timestamp('2006-01-03')][:-1]; HO={'N':{v[0]:v for v in nq},'O':{v[0]:v for v in gc}}; STOP={'N':1.,'O':2.}
# --- A) sorteos con crecer.cpp
pd.DataFrame({'a':S['N'].z*1,'b':S['N'].x,'c':S['O'].z*1,'d':S['O'].x}).loc[dias].dropna().to_csv(os.path.join(T,'noches.txt'),sep=' ',header=False,index=False)
subprocess.run(['g++','-std=c++17','-O2','-o',os.path.join(T,'crecer'),os.path.join(os.path.dirname(os.path.abspath(__file__)),'crecer.cpp')],check=True)
with ThreadPoolExecutor(3) as ex: print(*ex.map(lambda q:subprocess.run([os.path.join(T,'crecer'),os.path.join(T,'noches.txt'),str(q),str(RIESGO)],capture_output=True,text=True,check=True).stdout,(0,.5,1)),sep='\n')
# --- B) calculo aparte, en Python y con las fechas en su orden
def dia_(t,n,meta): x=S[n].x[t]; return None if x!=x else (-1.05*STOP[n] if x<=-STOP[n] else min(x,meta))
def hora_(t,n,meta):
    a=dt.datetime.combine(t.date()+dt.timedelta(days=2 if t.weekday()==4 else 0),dt.time(18),NY); b=int(a.timestamp()); p=[HO[n][b+3600*k] for k in range(15) if b+3600*k in HO[n]]; sd,c=S[n].sd[t],S[n].c[t]
    if len(p)<8: return None
    o=p[0][1]
    for v in p:
        if v[3]/o-1<=-STOP[n]*sd: return min(-STOP[n],(v[1]/o-1)/sd)-c/sd-.01
        if (v[2]/o-1-c)/sd>=meta: return meta
    return (p[-1][4]/o-1-c)/sd
def cuenta(i0,mov):
    b=m=0.;suelo=-10.;ok=ini=None;libre=i0
    for i in range(i0,min(i0+504,len(dias))):
        t=dias[i]
        if i<libre: continue
        if ok and b>=1 and m<=.5*b:
            if i-ini>=10: return i-i0,b*90
            continue
        h=0.; L=[n for n in 'NO' if S[n].z[t]]
        for n in L:
            R=min(RIESGO if len(L)<2 else min(RIESGO,1.25),(b+h-suelo-.1)/1.05,(2.9+min(h,0))/1.05)/STOP[n]
            if R<.03: continue
            g=mov(t,n,99. if ok or b+h>=10 else (10-b-h)/R)
            if g is None: continue
            h+=g*R; ini=i if ini is None else ini
        b+=h;m=max(m,h)
        if b<=suelo+.15: return 'rota',0
        suelo=max(suelo,b-10)
        if not ok and b>=10-1e-6 and m<=.5*b+1e-6: ok=True;b=m=0.;suelo=-10.;ini=None;libre=i+4
    return None,0
def res(L,nom,meses):
    c=[a for a in L if isinstance(a[0],int)]; print(f'{nom}: {len(L)} inicios, cobra en '+', '.join(f'{k} meses {sum(a[0]<=21*k for a in c)/len(L):.0%}' for k in meses)+f'; se rompe antes {sum(a[0]=="rota" for a in L)/len(L):.0%}; primer cobro medio {np.mean([a[1] for a in c]):.0f} $ en 10.000')
A=[(i,cuenta(i,dia_)) for i in range(0,len(dias)-505,10)]; res([a for _,a in A],'Fechas en orden, 2006-2024',(3,6,12,24))
for a,b in((2006,2012),(2013,2018),(2019,2024)): res([x for i,x in A if a<=dias[i].year<=b],f'  {a}-{b}',(6,12,24))
W=[i for i,t in enumerate(dias) if t>=pd.Timestamp('2025-01-20') and dias[i-1].isocalendar()[1]!=t.isocalendar()[1]]
res([cuenta(i,hora_) for i in W if len(dias)-i>126],'Velas reales de 1 hora, cada lunes desde el 20/1/2025',(3,6)); res([cuenta(i,hora_) for i in W if len(dias)-i>252],'  los que tienen un ano por delante',(6,12))
for n in 'NO':
    x=[(dia_(t,n,99.),hora_(t,n,99.)) for t in dias if t>=pd.Timestamp('2025-01-20') and S[n].z[t]]; x=np.array([a for a in x if None not in a]); print('Nasdaq' if n=='N' else 'Oro',len(x),'noches desde 20/1/2025: media con datos diarios %+.3f, con velas de 1 hora %+.3f (en movimientos normales)'%tuple(x.mean(0)))
