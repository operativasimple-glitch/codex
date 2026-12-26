"""FundedFast, metodo de enero de 2027: entrar tarde y apostar cada dia justo lo que falta.

Por que funciona: sin saber hacia donde ira el precio, arriesgar b para ganar a sale bien b/(a+b) de las veces. Cuanto menos falte, mejor.
 1. Quien entra tarde necesita menos dias operados y, con menos dias, hace falta menos ganancia para los mismos puntos.
 2. El limite de 2.000 $ solo para ese dia: se puede usar entero, en dos entradas de menos de 1.500 $.
 3. Al llegar a la meta, los dias que falten se hacen con el riesgo minimo.
 4. Cuando quedan 7 dias se mira el puesto 20 y se ajusta la meta.
Dias reales del oro desde el 20/1/2025, a cara o cruz y con costes. Uso: python metodo.py (necesita numpy; unos 15 s)."""
import numpy as np
from datetime import date
from prueba import baja,NOV,PREMIO
U=np.round(np.arange(.1,.951,.005),3)  # parte del recorrido que se pone de stop
def tabla(D,ancho=.7,desde=date(2025,1,20)):
    """Resultado de cada dia para cada reparto stop/objetivo (-9 stop, 9 objetivo, si no lo que se movio), rango medio y movimiento de la primera hora. Si caen en la misma vela, cuenta el stop"""
    d=[x for x in sorted(D) if x.weekday()<5]; ran=[max(x[2] for x in D[f])-min(x[3] for x in D[f]) for f in d]; T=[]; F=[]; R=[]
    for i,f in enumerate(d):
        v=[x for x in D[f] if 8<=x[0]<=15]
        if f<desde or i<14 or len(v)<7: continue
        adr=np.mean(ran[i-14:i]); W=ancho*adr; e=v[0][1]; R.append(W); F.append((v[0][4]-e)/adr)
        T.append([[next((-9 if (e-l if s>0 else h-e)>=u*W else 9 for _,_,h,l,_ in v if (e-l if s>0 else h-e)>=u*W or (h-e if s>0 else e-l)>=(1-u)*W),s*(v[-1][4]-e)/W) for u in U] for s in(1,-1)])
    return np.array(T),np.array(F),np.array(R)
def nota(s,q,n): n=np.maximum(n,1); return s/n/np.maximum(.375,np.sqrt(np.maximum(q-s*s/n,0)/np.maximum(n-1,1)))*np.sqrt(n)
def ganancia(s,q,n,nm,c):
    """La ganancia mas pequena, de 100 en 100 $, que deja la puntuacion en la meta. Si en un dia no se llega, un paso intermedio"""
    a=np.full(len(s),np.nan)
    for x in np.arange(.1,4.01,.1)[::-1]: a[nota(s+x,q+x*x,np.maximum(n+1,nm))>=c+.03]=x
    return np.where(np.isnan(a),np.where(c<1,3.5,1.3),np.maximum(a,.2))
def mes(T,F,W,D,m,coste=.8,b=1.98,meta=.95,ver=7,M=12000,semilla=7,dias=None):
    """D dias habiles desde que se entra; el liston final es 0,75 x m y a falta de 'ver' dias se conoce con un 8 % de error. Miles de $"""
    R=np.random.default_rng(semilla); i=R.integers(0,len(T)-D,M) if dias is None else R.choice(dias,M); s=np.zeros(M); q=s.copy(); total=s.copy(); riesgo=s.copy(); n=np.zeros(M,int); u5=n.copy(); nm=int(np.ceil(.6*D-1e-9)); viva=np.ones(M,bool); visto=.75*m*np.exp(R.normal(0,.08,M))
    for d in range(D):
        t=D-d; c=np.where(t<=ver,np.maximum(visto+.06,.8),meta); ya=nota(s,q,np.maximum(n,nm))>=c; a=ganancia(s,q,n,nm,c); k=i+d; l=R.integers(0,2,M)
        r=T[k,l,np.abs(U[None]-(b/(a+b))[:,None]).argmin(1)]; x=np.where(r==-9,-b,np.where(r==9,a,r*(a+b)))-(a+b)*coste/W[k]
        juega=~ya&viva; chico=ya&viva&(((t<=5)&(3-u5>=t))|(nm-n>=t)); x=np.where(juega,np.clip(x,-2.05,None),np.where(chico,.17*F[k]*(1-2*l)-.002,0)); op=juega|chico
        n+=op; u5+=op&(t<=5); riesgo+=np.where(juega,b,np.where(chico,.17,0)); total+=x; viva&=total>-12; x=np.where(x<=3,x,np.minimum(3+(x-3)/4,4)); s+=x; q+=x*x
    p=np.where((n>=nm)&(u5>=3)&viva&(riesgo>=4*D/22),nota(s,q,n),-9); g=PREMIO[(NOV*m>p[:,None]).sum(1)]; return f'{np.mean(g>0):4.0%} ({g.mean():.0f} $)'
if __name__=='__main__':
    T,F,W=tabla(baja('GC=F')); h=len(T)//2; f=lambda n,D=14,**k: print(f'{n:40}',' | '.join(mes(T,F,W,D,m,**k) for m in(1,1.25,1.5,2)),flush=True)
    print(len(T),'dias. Premio y dinero medio con el nivel de noviembre | +25% | +50% | el doble')
    f('Entrar el 25 de enero (13 dias)',13); f('Entrar el 22 de enero (14 dias)'); f('Entrar el primer dia (22 dias)',22); f('  con el doble de coste',coste=1.6)
    f('  primera mitad de las fechas',dias=np.arange(h-14)); f('  segunda mitad',dias=np.arange(h,len(T)-14)); f('  sin mirar el puesto 20',ver=0); f('  arriesgando 1.500 $',b=1.5)
