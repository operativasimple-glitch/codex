"""La regla guardada sobre velas reales de una hora de los futuros, empezando cada lunes y cada dia 1 desde el 20/1/2025."""
import numpy as np,pandas as pd
from datos import D
FU={'RTY':('IWM',5),'YM':('DIA',.5)}; COSTE=2.22
def horas(n):
    d=pd.read_csv(f'{n}F_1h.csv',header=None,names=['t','o','h','l','c']); d.index=pd.to_datetime(d.t,unit='s',utc=True).dt.tz_convert('America/New_York'); return d[~d.index.duplicated()]
def noches(n,fechas,fin=9*60):
    h=horas(n); u=h.c.iloc[-1]*FU[n][1]; ix=h.index; v=h[['o','h','l','c']].values; out=[]
    for d in fechas:
        a=pd.Timestamp(d).tz_localize('America/New_York')+pd.Timedelta(hours=18)
        if d<ix[0].tz_localize(None): continue
        if a.weekday()==4: a+=pd.Timedelta(days=2)
        i=ix.searchsorted(a)
        if i>=len(ix) or ix[i]-a>pd.Timedelta(hours=26): continue
        j=ix.searchsorted(ix[i].normalize()+pd.Timedelta(days=1,minutes=fin))
        if j>i: out.append((ix[i],(v[i:j]/v[i,0]-1)*u))
    return out
def ronda(P,k,obj=100.6,sue=99.):
    b=0.
    for n,(t,w) in enumerate(P[k:],1):
        for o,h,l,c in w:
            if b+l-COSTE<=-sue: return -1,k+n,t
            if b+h-COSTE>=obj: return 1,k+n,t
        b+=w[-1,3]-COSTE
    return 0,len(P),None
def reto(P,k,vidas):
    while vidas and k<len(P):
        r,k,_=ronda(P,k)
        if r==1: break
        if r==0: return '',k,None
        vidas-=1
    if not vidas: return 'falla 1',k,None
    if k>=len(P): return '',k,None
    r,k,t=ronda(P,k); return {1:'cobra',-1:'falla 2',0:''}[r],k,t
ibs={n:(lambda d:(d.c-d.l)/(d.h-d.l).replace(0,np.nan))(D(e)) for n,(e,_) in FU.items()}
a=list(ibs['RTY'].index[ibs['RTY']<.3]); b=[d for d in ibs['YM'].index[ibs['YM']<.3] if d not in set(a)]
P=sorted(noches('RTY',a)+noches('YM',b),key=lambda x:x[0]); T=[t for t,_ in P]
for f,nom in(('W-MON','cada lunes'),('MS','cada dia 1')):
    S=pd.date_range('2025-01-20','2026-10-20',freq=f,tz='America/New_York'); R={'solo Starter':0,'Launchpad si falla la ronda 1':0,'Launchpad si falla cualquiera':0}
    for s in S:
        k=next((i for i,t in enumerate(T) if t>=s),len(T)); e,k2,t=reto(P,k,3)
        if e=='cobra':
            if (t-s).days<60:
                for m in R: R[m]+=1
        elif e:
            q=P[k2-1][0]+pd.Timedelta(days=5); k3=next((i for i,x in enumerate(T) if x>=q),len(T)); e2,_,t2=reto(P,k3,1)
            if e2=='cobra' and (t2-s).days<60: R['Launchpad si falla cualquiera']+=1; R['Launchpad si falla la ronda 1']+=e=='falla 1'
    print(f'{nom}, cobra en 60 dias de {len(S)} inicios:',R)
