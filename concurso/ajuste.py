"""FundedFast, regla mejorada: buscar cada dia solo la ganancia que falta para llegar a 1 punto, en vez de una fija.

Usa los dias reales del oro y las reglas de prueba.py. 40.000 meses por fila, a cara o cruz. Uso: python ajuste.py (necesita numpy)."""
import numpy as np
from datetime import date
from prueba import baja,puntos,NOV,PREMIO
R=np.random.default_rng(11); US=np.array([.12,.2,.3,.4,.5,.6,.7,.8]) # parte del recorrido que se pone de stop
def dias(D,coste,ancho=.7,desde=date(2025,1,20)):
    """Resultado de comprar y de vender cada dia para cada reparto stop/objetivo. Unidad: stop + objetivo = 70 % del rango medio"""
    d=[x for x in sorted(D) if x.weekday()<5]; ran=[max(x[2] for x in D[i])-min(x[3] for x in D[i]) for i in d]; out=[]
    for i,f in enumerate(d):
        v=[x for x in D[f] if 8<=x[0]<=15]
        if f<desde or i<14 or len(v)<7: continue
        W=ancho*np.mean(ran[i-14:i]); e=v[0][1]; fila=[]
        for s in(1,-1):
            g=[]
            for u in US:
                r=None
                for _,o,h,l,c in v:
                    if (e-l if s>0 else h-e)>=u*W: r=-u; break
                    if (h-e if s>0 else e-l)>=(1-u)*W: r=1-u; break
                g.append((s*(v[-1][4]-e)/W if r is None else r)-coste/W)
            fila.append(g)
        out.append(fila)
    return np.array(out)
nota=lambda s,q,n: s/n/np.maximum(.375,np.sqrt(np.maximum(q-s*s/n,0)/(n-1)))*n**.5
def mes(T,meta=1.,tope=2.,fija=None,luego=.2,N=14,M=40000):
    """Pierde 1.500 $ como mucho; gana lo que falta (o 'fija'); al llegar a la meta arriesga 'luego'. Miles de $"""
    i=R.integers(0,len(T)-N,M); s=np.zeros(M); q=s.copy(); X=np.zeros((N,M)); rt=s.copy()
    for d in range(N):
        a=np.full(M,tope)
        for x in np.arange(0,tope+.01,.05)[::-1]: a[nota(s+x,q+x*x,N)>=meta]=x
        ya=nota(s,q,N)>=meta; a=np.maximum(a,.4) if fija is None else np.full(M,fija); b=np.full(M,1.5); a[ya]=b[ya]=luego
        k=np.abs(US[None]-(b/(a+b))[:,None]).argmin(1); r=T[i+d,R.integers(0,2,M),k]*b/US[k]; X[d]=r; s+=r; q+=r*r; rt+=b
    return np.where((X.cumsum(0).min(0)>-12)&(rt>=4),puntos(X),-9)
if __name__=='__main__':
    T=dias(baja('GC=F'),.8); print(len(T),'dias. Premio con el nivel de noviembre | +25% | +50%')
    for n,k in(('Antes: 1.500/1.500 y 300 desde 1 punto',dict(fija=1.5,luego=.3)),('Ahora: buscar lo que falta, maximo 2.000',{}),('  con 22 dias',dict(N=22)),('  maximo 1.500',dict(tope=1.5)),('  meta 1,1',dict(meta=1.1))):
        v=mes(T,**k); print(f'{n:42}',' | '.join(f'{np.mean(g>0):.0%}, {g.mean():.0f} $' for g in(PREMIO[(NOV*m>v[:,None]).sum(1)] for m in(1,1.25,1.5))),flush=True)
