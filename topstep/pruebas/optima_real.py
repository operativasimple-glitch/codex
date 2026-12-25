import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from optima import *
import numpy as np
# politica optima guardada por dias restantes; se aplica a las fechas reales
PO2=np.zeros((H+1,4,len(G)),bool); PO1=np.zeros((H+1,4,4,len(G)),bool); V2=np.zeros(len(G)); V1=np.zeros((4,len(G)))
for t in range(1,H+1):
    N2=np.zeros(len(G)); N1=np.zeros((4,len(G)))
    for M,p,k in zip(tr,pr,range(4)):
        q=M[:,:-2]@V2+M[:,-2]; PO2[t,k]=q>V2+1e-4; N2+=p*np.maximum(q,V2)
        for l in(1,2,3): q=M[:,:-2]@V1[l]+M[:,-2]*V2[c0]+M[:,-1]*(V1[l-1][c0] if l>1 else 0); PO1[t,l,k]=q>V1[l]+1e-4; N1[l]+=p*np.maximum(q,V1[l])
    V2,V1=N2,N1
for k in range(4): print(f'{nm[k]:22} opera (saldo 0) ronda 1, 3 vidas: con',[t for t in(42,30,20,10,5,2) if PO1[t,3,k,c0]],'dias | ronda 2: con',[t for t in(42,30,20,10,5,2) if PO2[t,k,c0]],'dias')
tipo=np.where(mw&ma,0,np.where(mw,1,np.where(dw,2,3))); mv=np.where(tipo==2,nd,no); mv=np.clip(np.nan_to_num(mv),-900,900); co=np.full(len(I),2.22); sg=np.where(tipo==2,.62*SD['DIA'],.62*SD['IWM'])
def sim(pol,R=12,sem=1,Lh=42):
    s0=np.searchsorted(I,pd.Timestamp(INI)); st=np.repeat(np.arange(s0,len(I)-Lh-1),R); N=len(st); g=np.random.default_rng(sem); bal=np.zeros(N); f=np.zeros(N,int); vid=np.full(N,3); fin=np.zeros(N,bool); viv=np.ones(N,bool)
    for t in range(Lh):
        j=st+t; u=g.random(N); k=tipo[j]; b=np.clip(np.round((bal+98)/2).astype(int),0,len(G)-1); r=Lh-t
        ope=(k!=3) if pol is None else np.where(f==0,PO1[r,np.maximum(vid,1),k,b],PO2[r,k,b]); op=viv&~fin&ope; q=mv[j]; c=co[j]; s2=sg[j]**2; a=100.6-bal+c; d=99.-c+bal
        pu=np.where(q>=a,1.,np.exp(-2*a*np.maximum(a-q,0)/s2)); pd_=np.where(q<=-d,1.,np.exp(-2*d*np.maximum(d+q,0)/s2)); s=np.maximum(pu+pd_,1.); up=op&(u<pu/s); do=op&~up&(u<(pu+pd_)/s); me=op&~up&~do; bal[me]+=(q-c)[me]
        a2=up&(f==1); fin|=a2; a1=up&(f==0); f[a1]=1; bal[a1]=0; b1=do&(f==0); vid[b1]-=1; bal[b1]=0; viv&=~(b1&(vid==0)); viv&=~(do&(f==1))
    return pd.Series(fin.reshape(-1,R).mean(1),index=I[st[::R]])
a,b=sim(None),sim(1); x=(b-a).groupby(b.index.year).mean(); print(f'fechas reales 2008-2026: regla {a.mean():.1%}  optimo {b.mean():.1%}  dif {100*x.mean():+.1f} pts (t{x.mean()/x.std()*len(x)**.5:+.1f}, mejor en {(x>0).sum()}/{len(x)} anos)')
