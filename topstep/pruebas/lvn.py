"""LVN (zonas con poco volumen) y los "Math Levels" que @parallax753 enseno para el 22/12/2026. Con numpy; baja los precios de Yahoo; menos de un minuto.
1) Sus 16 niveles frente a lineas al azar ese mismo dia, con velas de 1 minuto (Yahoo solo guarda 30 dias: a partir del 20/1/2027 esta parte se salta).
2) LVN de la sesion anterior o de las cinco anteriores: orden en el nivel, a favor del rebote, frente a niveles al azar de los mismos dias.
Si stop y objetivo caen en la misma vela, cuenta el stop."""
import json,time,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import numpy as np
NY=ZoneInfo('America/New_York'); az=np.random.default_rng(3); ya=int(time.time())
NIVELES=np.array([28005.75,27979.5,27937,27896.25,27854,27830.75,27813.25,27811.25,27771,27729.25,27688.5,27683,27657,27646,27590.5,27580])
def baja(s,i,d,h):
    u=f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?interval={i}&period1={int(d)}&period2={int(h)}'
    x=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60))['chart']['result'][0]; q=x['indicators']['quote'][0]
    return np.array([(t,o,h,l,c,v or 0) for t,o,h,l,c,v in zip(x.get('timestamp',[]),q['open'],q['high'],q['low'],q['close'],q['volume']) if None not in(o,h,l,c)],float)
def rebotes(L,x,obj,st,sep=15):
    """Cada toque de un nivel llegando desde al menos 15 puntos: 1 si se aleja 'obj' antes de pasarse 'st'"""
    H,B,C=x[:,2],x[:,3],x[:,4]; out=[]
    for n in L:
        lado=k=0
        while k<len(C):
            if not lado: lado=1 if C[k]>n+sep else -1 if C[k]<n-sep else 0
            elif (B[k]<=n if lado>0 else H[k]>=n):
                for j in range(k,len(C)):
                    if (n-B[j] if lado>0 else H[j]-n)>=st: out.append(0); break
                    if j>k and (H[j]-n if lado>0 else n-B[j])>=obj: out.append(1); break
                else: break
                lado=0; k=j
            k+=1
    return out
def lvn(x,frac,ancho=.0004):
    p=x[-1,4]*ancho; lo=x[:,3].min(); n=int((x[:,2].max()-lo)/p)+1; V=np.zeros(n)
    for _,_,h,l,_,v in x: a,b=int((l-lo)/p),int((h-lo)/p); V[a:b+1]+=v/(b-a+1)
    k=np.exp(-.5*(np.arange(-6,7)/2)**2); V=np.convolve(V,k/k.sum(),'same')
    return [lo+(i+.5)*p for i in range(3,n-3) if V[i]==V[max(0,i-5):i+6].min() and V[i]<frac*min(V[:i].max(),V[i+1:].max())]
def opera(L,x,st,obj,coste):
    H,B,C=x[:,2],x[:,3],x[:,4]; o=x[0,1]; out=[]
    for n in L:
        s=1 if o>n*1.0005 else -1 if o<n*.9995 else 0; w=np.flatnonzero(B<=n if s>0 else H>=n) if s else []
        if not len(w): continue
        k=w[0]; R=n*st; mal=(n-B[k:] if s>0 else H[k:]-n)>=R; bien=(H[k:]-n if s>0 else n-B[k:])>=n*obj; bien[0]=False; a=mal.argmax() if mal.any() else 9**9; b=bien.argmax() if bien.any() else 9**9
        out.append((-1 if a<=b and a<9**9 else obj/st if b<9**9 else s*(C[-1]-n)/R)-coste/R)
    return out
def sesiones(x):
    d=np.array([(datetime.fromtimestamp(t,NY)+timedelta(hours=6)).date().toordinal() for t in x[:,0]]); G=[x[d==k] for k in np.unique(d)]; m=np.median([len(g) for g in G]); return [g for g in G if len(g)>m/2]
def general(D,i,ses,frac,st,obj):
    A,Z=[],[]
    for s,c in(('NQ=F',1.25),('ES=F',.5)):
        G=D[s,i]
        for k in range(ses,len(G)):
            a=np.concatenate(G[k-ses:k]); L=lvn(a,frac); A+=[(k,v) for v in opera(L,G[k],st,obj,c)]
            for _ in range(20 if L else 0): Z+=opera(az.uniform(a[:,3].min(),a[:,2].max(),len(L)),G[k],st,obj,c)
    m=np.mean(Z); dia={}
    for k,v in A: dia[k]=dia.get(k,0)+v-m
    g=np.array([*dia.values()]); v=np.array([v for _,v in A]); print(f'velas de {i}, perfil de {ses}, filtro {frac}, stop {st:.1%} objetivo {obj:.1%}: {len(v):3d} operaciones, gana {np.mean(v>0):.0%}, {v.mean():+.2f} R | al azar {np.mean(np.array(Z)>0):.0%}, {m:+.2f} R | t {g.sum()/(g@g)**.5:+.1f}')
if __name__=='__main__':
    a=datetime(2026,12,21,18,tzinfo=NY).timestamp()
    if ya-a<29*86400:
        x=baja('NQ=F','1m',a,a+27.7*3600); lo,hi=NIVELES.min(),NIVELES.max()
        for obj,st in((30,15),(45,15),(30,30)):
            w=rebotes(NIVELES,x,obj,st); z=[np.mean(rebotes(az.uniform(lo,hi,16),x,obj,st)) for _ in range(300)]; print(f'22/12, rebota {obj} puntos antes de pasarse {st}: sus niveles {sum(w)} de {len(w)} ({np.mean(w):.0%}); al azar {np.mean(z):.0%}; el azar los iguala o supera el {np.mean(np.array(z)>=np.mean(w)):.0%} de las veces')
    T=[(s,i) for s in('NQ=F','ES=F') for i in('5m','1h')]
    with ThreadPoolExecutor(4) as e: D=dict(zip(T,e.map(lambda t:sesiones(baja(*t,ya-(59 if t[1]=='5m' else 725)*86400,ya)),T)))
    for i,E in(('5m',((.001,.002),(.002,.002),(.002,.004))),('1h',((.004,.004),(.004,.008)))):
        for ses in(1,5):
            for frac in(.6,.9):
                for st,obj in E: general(D,i,ses,frac,st,obj)
