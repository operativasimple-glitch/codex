"""Siete metodos cuantitativos con paseo adelante frente a la regla guardada (unos 100 s)."""
import os; os.environ['OMP_NUM_THREADS']='1'
from datos import *
import sys,warnings; warnings.filterwarnings('ignore')
from sklearn.linear_model import Ridge,LogisticRegression
from sklearn.ensemble import RandomForestRegressor,HistGradientBoostingRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
X={n:T[n][F].clip(-6,6).values for n in ALL}; yr=I.year.values
def predice(mk,leg,clase=False):
    """Paseo adelante: cada ano se predice con un modelo que solo ha visto anos anteriores, juntando los cuatro indices"""
    P={n:np.full(len(I),np.nan) for n in ALL}
    for y in range(2005,2027):
        tr=np.flatnonzero(yr<y)[:-1]; te=yr==y
        A=np.vstack([X[n][tr] for n in ALL]); b=np.concatenate([T[n][leg].values[tr] for n in ALL]).clip(-4,4); m=mk(); m.fit(A,(b>0).astype(int) if clase else b)
        for n in ALL: P[n][te]=(m.predict_proba(X[n][te])[:,1]-.5) if clase else m.predict(X[n][te])
    return P
def elige(P,leg,frec=.38,cand=('IWM','DIA'),corto=False):
    """El de mayor ventaja neta entre varianza; opera solo si esta en el 'frec' mejor de lo predicho en el pasado"""
    sc={}
    for n in cand: mu=P[n]*SD[n]; sc[n]=((np.abs(mu) if corto else mu)-MUL[n][2])/SD[n]**2
    M=np.array([sc[n] for n in cand]); k=np.nanargmax(np.where(np.isnan(M),-9,M),0); s=M[k,np.arange(len(I))]
    um=pd.Series(s).shift(1).expanding(250).quantile(1-frec).values; q=np.where(s>=um,np.array(cand)[k],'')
    sg=np.array([np.sign(P[c][i]) for i,c in enumerate(np.array(cand)[k])]) if corto else None
    return orden(leg,q,sg)
MOD={'regresion ridge':(lambda:make_pipeline(StandardScaler(),Ridge(300)),0),'regresion logistica':(lambda:make_pipeline(StandardScaler(),LogisticRegression(C=.01)),1),
 'bosque aleatorio':(lambda:RandomForestRegressor(120,max_depth=5,min_samples_leaf=150,max_features=.4,random_state=1),0),'boosting':(lambda:HistGradientBoostingRegressor(max_depth=3,learning_rate=.03,max_iter=80,min_samples_leaf=200,random_state=1),0),
 'vecinos parecidos (kNN)':(lambda:make_pipeline(StandardScaler(),KNeighborsRegressor(300)),0)}
def hmm(r,K=2,it=30):
    """Regimenes ocultos (EM gaussiano); devuelve prob. filtrada del estado tranquilo usando parametros del pasado"""
    n=len(r); out=np.full(n,np.nan)
    for y in range(2005,2027):
        tr=np.flatnonzero(yr<y); te=np.flatnonzero(yr<=y); x=r[tr]; mu=np.zeros(2); s=np.array([.6,1.8])*x.std(); A=np.array([[.97,.03],[.03,.97]]); pi=np.array([.5,.5])
        def paso(x,mu,s,A,pi):
            e=np.exp(-.5*((x[:,None]-mu)/s)**2)/s; a=np.zeros((len(x),2)); c=np.zeros(len(x)); a[0]=pi*e[0]; c[0]=a[0].sum(); a[0]/=c[0]
            for t in range(1,len(x)): a[t]=(a[t-1]@A)*e[t]; c[t]=a[t].sum(); a[t]/=c[t]
            return e,a,c
        for _ in range(8):
            e,a,c=paso(x,mu,s,A,pi); b=np.ones_like(a)
            for t in range(len(x)-2,-1,-1): b[t]=(A@(e[t+1]*b[t+1]))/c[t+1]
            g=a*b; g/=g.sum(1,keepdims=True); xi=(a[:-1,:,None]*A[None]*(e[1:]*b[1:])[:,None,:]/c[1:,None,None]).sum(0); A=xi/xi.sum(1,keepdims=True); mu=(g*x[:,None]).sum(0)/g.sum(0); s=np.sqrt((g*(x[:,None]-mu)**2).sum(0)/g.sum(0)); pi=g[0]
        _,a,_=paso(r[te],mu,s,A,pi); k=np.argmin(s); w=yr[te]==y; out[te[w]]=a[w,k]
    return out
def bayes():
    """Casillas de senales (debil, media 200, VIX) con contraccion bayesiana hacia la media; opera la casilla cuya ventaja neta esperada es positiva"""
    q=np.full(len(I),'',dtype=object); mejor=np.full(len(I),-9.)
    for n in('IWM','DIA'):
        t=T[n]; k=(np.digitize(t.ibs,[.3,.7])*4+(t.m200>0)*2+(t.v10>1)).values.astype(int); y=t.no.values; s=np.zeros(12); c=np.zeros(12); tot=0.; m=0
        for i in range(len(I)):
            g=tot/m if m else 0.; po=(s[k[i]]+400*g)/(c[k[i]]+400); e=(po*SD[n]-MUL[n][2])/SD[n]**2
            if m>500 and po*SD[n]>1.6*MUL[n][2] and e>mejor[i]: mejor[i]=e; q[i]=n
            if i<len(I)-1: s[k[i]]+=y[i]; c[k[i]]+=1; tot+=y[i]; m+=1
    return orden('no',q)
B=evalua(*orden('no',regla_base()))
def corre(k):
    if k in MOD:
        mk,c=MOD[k]; L=[]
        P=predice(mk,'no',c); ic=np.mean([np.corrcoef(P[n][yr>=2008],T[n].no.values[yr>=2008])[0,1] for n in ALL]); P2=P if not c else {n:P[n]*1.2 for n in ALL}
        L.append(informe(f'{k}, noche (corr. {ic:+.3f})',evalua(*elige(P2,'no')),B)); L.append(informe(f'  {k} + regla (coinciden o >)',evalua(*mezcla(P2)),B))
        Q=predice(mk,'di',c); ic=np.mean([np.corrcoef(Q[n][yr>=2008],T[n].di.values[yr>=2008])[0,1] for n in ALL]); Q=Q if not c else {n:Q[n]*1.6 for n in ALL}
        L.append(informe(f'  {k}, de dia y en los dos sentidos ({ic:+.3f})',evalua(*elige(Q,'di',corto=True)),B)); return L
    if k=='hmm':
        q=regla_base(); p=hmm(D('SPY').c.pct_change().reindex(I).fillna(0).values); return [informe('regimen oculto: regla solo en calma',evalua(*orden('no',np.where(p>.5,q,''))),B),informe('regimen oculto: regla solo en tension',evalua(*orden('no',np.where(p<=.5,q,''))),B)]
    if k=='bayes': z=bayes(); return [informe(f'casillas bayesianas ({z[0][yr>=2008].mean()*21:.0f} noches/mes)',evalua(*z),B)]
def mezcla(P):
    q=regla_base(); n=len(I); s=np.where(q=='IWM',P['IWM'],np.where(q=='DIA',P['DIA'],np.nan)); med=pd.Series(s).shift(1).expanding(60).quantile(.35).values; return orden('no',np.where((q!='')&(s>=med),q,''))
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    print(informe('REGLA GUARDADA',B),flush=True)
    with ProcessPoolExecutor(4) as ex:
        for L in ex.map(corre,['bosque aleatorio','boosting','vecinos parecidos (kNN)','hmm','regresion ridge','regresion logistica','bayes']): print('\n'.join(L),flush=True)
