"""Concurso mensual gratis de FundedFast con sus reglas oficiales (version 1.1, 30/11/2026), dias reales del oro y del euro, y direccion a cara o cruz.
Una operacion al dia: entra a las 8:00 de Nueva York, stop al 35 % del rango medio de 14 dias, objetivo a la misma distancia (o al doble), cierra antes de las 16:00.
Uso: python prueba.py (con numpy; baja los precios de Yahoo; unos 15 s). Dinero en miles de dolares."""
import json,time,urllib.parse,urllib.request
from datetime import date,datetime
from zoneinfo import ZoneInfo
import numpy as np
NY=ZoneInfo('America/New_York'); azar=np.random.default_rng(5); M=40000
# Puntuacion de los 20 premiados de noviembre de 2026, recalculada con el grafico diario de fundedfast.com/trading-competition/november-2026-winners
NOV=np.sort([2.19,1.80,1.78,1.66,1.57,1.47,1.42,1.15,1.23,1.18,1.17,.95,1.26,.88,1.05,.77,.75,.83,.81,.92])[::-1]
PREMIO=np.array([500,250,175,125,100]+[70]*5+[50]*10+[0])
def baja(s):
    ya=int(time.time()); u=f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?interval=1h&period1={ya-725*86400}&period2={ya}'
    x=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60))['chart']['result'][0]; q=x['indicators']['quote'][0]; D={}
    for t,o,h,l,c in zip(x['timestamp'],q['open'],q['high'],q['low'],q['close']):
        if None not in(o,h,l,c): t=datetime.fromtimestamp(t,NY); D.setdefault(t.date(),[]).append((t.hour,o,h,l,c))
    return D
def tabla(D,coste,k,fs=.35,desde=date(2025,1,20)):
    """Por dia: resultado de comprar y de vender, en veces lo arriesgado, ya sin costes. Si stop y objetivo caen en la misma hora, cuenta el stop"""
    dias=[d for d in sorted(D) if d.weekday()<5]; ran=[max(x[2] for x in D[d])-min(x[3] for x in D[d]) for d in dias]; out=[]
    for i,d in enumerate(dias):
        v=[x for x in D[d] if 8<=x[0]<=15]
        if d<desde or i<14 or len(v)<7: continue
        st=fs*np.mean(ran[i-14:i]); e=v[0][1]; f=[]
        for s in(1,-1):
            r=None
            for _,o,h,l,c in v:
                if (e-l if s>0 else h-e)>=st: r=-1; break
                if (h-e if s>0 else e-l)>=k*st: r=k; break
            f.append((s*(v[-1][4]-e)/st if r is None else r)-coste/st)
        out.append(f)
    return np.array(out)
def puntos(x):
    """Media diaria / desviacion (minimo 375 $) x raiz de los dias operados. Cada dia suma entero hasta 3.000 $, luego un 25 % y como mucho 4.000 $"""
    c=np.where(x<=3,x,np.minimum(3+(x-3)/4,4)); n=len(x); return c.mean(0)/np.maximum(.375,c.std(0,ddof=1) if n>1 else 0)*n**.5
def mes(A,corte,alto,bajo,N,ventaja=0):
    """Arriesga 'bajo' si la app ensena 'corte' puntos o mas, y 'alto' si no. Exige los 4.000 $ de riesgo total y elimina al perder 12.000 $"""
    i=azar.integers(0,len(A)-N,M); X=np.zeros((N,M)); rt=np.zeros(M); viva=np.ones(M,bool)
    for d in range(N):
        r=np.where(puntos(X[:d])>=corte if d else False,bajo,alto)*viva; X[d]=np.maximum(r*(A[i+d,azar.integers(0,2,M)]+ventaja),-2.05); rt+=r; viva&=X.sum(0)>-12
    return np.where((rt>=4)&viva,puntos(X),-9)
def fila(n,p): print(f'{n:46}'+' | '.join(f'{np.mean(g>0):4.0%} {g.mean():3.0f} $' for g in(PREMIO[(NOV*m>p[:,None]).sum(1)] for m in(1,1.25,1.5))))
if __name__=='__main__':
    assert abs(puntos(np.array([[1.],[.5],[-.5],[.2]]))[0]-.3/np.std([1,.5,-.5,.2],ddof=1)*2)<1e-9 and abs(puntos(np.array([[7.],[9.],[8.]]))[0]-4/.375*3**.5)<1e-9 and abs(puntos(np.array([[5.],[5.]]))[0]-3.5/.375*2**.5)<1e-9
    O,E=baja('GC=F'),baja('6E=F'); oro,oro2,eur=tabla(O,.8,1),tabla(O,.8,2),tabla(E,.00012,1); print(len(oro),'dias; media por operacion a cara o cruz, en veces lo arriesgado: oro',round(oro.mean(),3),'euro',round(eur.mean(),3))
    print(' '*46+'prob. de premio y premio medio por mes: liston de noviembre | un 25 % mas alto | un 50 % mas alto')
    fila('oro, siempre 1.000 $',mes(oro,99,1,1,14))
    for c in(.8,1,1.2,1.5): fila(f'oro, 1.500 $ y 300 $ desde {c} puntos',mes(oro,c,1.5,.3,14))
    for n,A in(('oro, 22 dias en vez de 14',oro),('oro, objetivo doble',oro2),('euro',eur)): fila(n+', 1.500/300 desde 1',mes(A,1,1.5,.3,22 if '22' in n else 14))
    for v in(.05,.1): fila(f'oro, 1.500/300 desde 1, ventaja de {v}',mes(oro,1,1.5,.3,14,v))
