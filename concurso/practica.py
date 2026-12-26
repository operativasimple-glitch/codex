"""Concurso gratis de Trading.com: probabilidad de quedar entre los 50 primeros y de convertir el credito en dinero.

Velas reales de una hora del EUR/USD desde el 20/01/2025. Sentido a cara o cruz. Coste oficial: 1,2 pips, mas la noche.
Si en la misma hora se tocan el stop y el objetivo, cuenta el stop. Uso: python practica.py (necesita numpy; tarda un minuto)."""
import datetime as dt,json,time,urllib.request
from concurrent.futures import ProcessPoolExecutor
from zoneinfo import ZoneInfo
import numpy as np
NY=ZoneInfo('America/New_York'); COSTE=.00012; NOCHE=.00003 # euros por euro y dia, media de comprar y vender
def velas():
    y=int(time.time()); u=f'https://query1.finance.yahoo.com/v8/finance/chart/EURUSD=X?interval=1h&period1={y-725*86400}&period2={y}'
    j=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60))['chart']['result'][0]; q=j['indicators']['quote'][0]; a=dt.datetime(2025,1,20,tzinfo=NY).timestamp()
    return np.array([x for x in zip(j['timestamp'],q['open'],q['high'],q['low'],q['close']) if None not in x and x[0]>=a],float)
def juega(X,meta,horas,palanca=35,tope=.25,lunes=False,M=15000,semilla=1):
    """Cada operacion busca llegar de una vez a 1+meta y se corta al perder 'tope' del saldo. Al llegar, se para. Devuelve el saldo final"""
    R=np.random.default_rng(semilla); t,O,H,L,C=X.T; h=[dt.datetime.fromtimestamp(a,NY) for a in t]; sale=[i for i,a in enumerate(h) if a.hour==8 and a.weekday()<5 and (not lunes or a.weekday()==0) and t[i]+horas*3600<=t[-1]]
    k=R.choice(sale,M); fin=t[k]+horas*3600; G=1+meta; e=np.ones(M); e0=e.copy(); P=np.ones(M); s=np.ones(M); ob=np.zeros(M); st=np.zeros(M); no=np.zeros(M); ab=np.zeros(M,bool); act=~ab
    while act.any():
        n=act&~ab
        P=np.where(n,O[k],P); s=np.where(n,R.choice([-1,1],M),s); e0=np.where(n,e,e0); ob=np.where(n,(G/e+.006-1)/palanca+COSTE/P,ob); st=np.where(n,tope/palanca-COSTE/P,st); no=np.where(n,0,no)+NOCHE/24; ab|=n
        fav=np.where(s>0,H[k]/P-1,1-L[k]/P); con=np.where(s>0,1-L[k]/P,H[k]/P-1); hueco=s*(1-O[k]/P); pe=act&(con>=st); ga=act&~pe&(fav>=ob); sig=np.minimum(k+1,len(t)-1); ult=act&~pe&~ga&(t[sig]>=fin)
        r=np.where(pe,-np.maximum(st,hueco),np.where(ga,ob,s*(C[k]/P-1))); c=pe|ga|ult; e=np.where(c,np.maximum(e0*(1+palanca*(r-COSTE/P-no)),0),e); ab&=~c; act&=(t[sig]<fin)&(k<len(t)-1)&(ab|((e<G)&(e>.03))); k=sig
    return e
def p(a): X,m,h,l,z=a; return np.mean(juega(X,m,h,lunes=l,semilla=z)>=1+m)
if __name__=='__main__':
    X=velas(); mitad=len(X)//2; D,E,F4,F2=81,28*24-15,45*24-15,16*24-15
    T=[('Diciembre, 4 dias',D,True,(.05,.08,.10,.12)),('Enero, 28 dias',E,False,(.12,.18,.20,.25)),('Credito, 45 dias',F4,False,(.12,.26,.50)),('Credito, 16 dias',F2,False,(.12,.26,.50))]
    with ProcessPoolExecutor(4) as ex:
        for n,h,l,ms in T: print(f'{n:20}',' | '.join(f'+{m:.0%}: {v:.0%}' for m,v in zip(ms,ex.map(p,[(X,m,h,l,7) for m in ms]))),flush=True)
        a=list(ex.map(p,[(x,m,h,l,8) for x in(X[:mitad],X[mitad:]) for m,h,l in((.10,D,True),(.20,E,False),(.26,F4,False))])); print('Por mitades del periodo:',' | '.join(f'dic {a[i]:.0%}, ene {a[i+1]:.0%}, credito {a[i+2]:.0%}' for i in(0,3)))
        for n,md,me in(('listones de noviembre y verano',.10,.20),('listones mas altos',.15,.30)):
            d,e,c,f=ex.map(p,[(X,md,D,True,9),(X,me,E,False,9),(X,.26,F4,False,9),(X,.26,F2,False,9)]); print(f'{n}: ganar el credito en diciembre o enero {1-(1-d)*(1-e):.0%}; 25 $ o mas retirables en 60 dias {d*c+(1-d)*e*f:.0%}; solo con enero {e:.0%} y {e*f:.0%}')
