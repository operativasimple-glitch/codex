"""Banco de pruebas comun: precios diarios, senales y simulador del reto de Topstep. Lee los CSV que baja descargar.py."""
import numpy as np,pandas as pd
def D(n):
    d=pd.read_csv(n+'_1d.csv',header=None,names=['t','o','h','l','c']); d.index=pd.to_datetime(d.t,unit='s').dt.normalize(); return d[~d.index.duplicated(keep='last')]
MUL={'IWM':(2719.5,5,2.22),'DIA':(50880,.5,2.22),'SPY':(7494,5,3.7),'QQQ':(28272,2,2.2)}
ALL=('IWM','DIA','SPY','QQQ')
def tabla(n):
    d=D(n); c=d.c; r=c.pct_change(); sd=r.rolling(20).std(); v=D('VIX').c.reindex(d.index).ffill(); tl=D('TLT').c.pct_change().reindex(d.index); hy=D('HYG').c.pct_change().reindex(d.index)
    df=c.diff(); u=df.clip(lower=0).ewm(alpha=.5,adjust=False).mean(); w=(-df.clip(upper=0)).ewm(alpha=.5,adjust=False).mean(); ix=d.index
    x=pd.DataFrame(dict(no=(d.o.shift(-1)/c-1)/sd,di=(c.shift(-1)/d.o.shift(-1)-1)/sd,ibs=(c-d.l)/(d.h-d.l).replace(0,np.nan),rs=(u/(u+w)),r1=r/sd,r5=c.pct_change(5)/sd/5**.5,r20=c.pct_change(20)/sd/20**.5,
        m50=(c/c.rolling(50).mean()-1)/sd/7,m200=(c/c.rolling(200).mean()-1)/sd/14,vr=sd/r.rolling(250).std(),vix=v/v.rolling(250).mean(),v10=v/v.rolling(10).mean(),pn=(d.o/c.shift(1)-1)/sd,pd_=(c/d.o-1)/sd,
        tl=(tl/tl.rolling(60).std()).fillna(0),hy=(hy/hy.rolling(60).std()).fillna(0),lun=(ix.day_of_week==0)*1.,vie=(ix.day_of_week==4)*1.,sd=sd),index=ix)
    m=pd.Series(ix.month,index=ix); x['fm']=((m!=m.shift(-3))|(m!=m.shift(2)))*1.; return x.replace([np.inf,-np.inf],np.nan)
F=['ibs','rs','r1','r5','r20','m50','m200','vr','vix','v10','pn','pd_','tl','hy','lun','vie','fm']
T={n:tabla(n) for n in ALL}; I=T['IWM'].dropna().index
for n in ALL: I=I.intersection(T[n].dropna().index)
I=I[I>='2002-01-01']; T={n:T[n].reindex(I) for n in ALL}
SD={n:tabla(n).sd.dropna().iloc[-250:].median()*MUL[n][0]*MUL[n][1] for n in ALL}
INI='2008-01-01'
def evalua(z,mv,co,sg,vidas=3,R=6,L=95,sem=1,desde=INI,dias=(30,60,90),obj=100.6,sue=99.):
    """z: hay operacion; mv: $ al cierre; co: coste; sg: sd intra en $. Un inicio por dia de bolsa, R sorteos. Devuelve P por inicio."""
    s0=np.searchsorted(I,pd.Timestamp(desde)); st=np.repeat(np.arange(s0,len(I)-L-1),R); N=len(st); g=np.random.default_rng(sem); mv=np.clip(mv,-900,900)
    bal=np.zeros(N); fase=np.zeros(N,int); vid=np.full(N,vidas); fin=np.full(N,9999); viv=np.ones(N,bool); t0=np.zeros(N,int); r1=np.zeros(N,bool)
    for t in range(L):
        j=st+t; u=g.random(N); op=viv&z[j]&(fin==9999); q=mv[j]; c=co[j]; s2=sg[j]**2; a=obj-bal+c; b=sue-c+bal
        pu=np.where(q>=a,1.,np.exp(-2*a*np.maximum(a-q,0)/s2)); pd_=np.where(q<=-b,1.,np.exp(-2*b*np.maximum(b+q,0)/s2)); s=np.maximum(pu+pd_,1.)
        up=op&(u<pu/s); do=op&~up&(u<(pu+pd_)/s); me=op&~up&~do; bal[me]+=(q-c)[me]
        a1=up&(fase==0); a2=up&(fase==1); r1|=a1; fase[a1]=1; bal[a1]=0; t0[a1]=t; fin[a2]=t
        b1=do&(fase==0); vid[b1]-=1; bal[b1]=0; viv&=~(b1&(vid==0)); viv&=~(do&(fase==1)); viv&=~((t-t0>=63)&(fin==9999))
    f=fin.reshape(-1,R); return I[st[::R]],r1.mean(),{d:(f<=d*252/365).mean(1) for d in dias}
def orden(leg,quien,signo=None):
    """quien: array de str/None con el indice elegido cada dia; leg 'no' o 'di'"""
    n=len(I); z=np.zeros(n,bool); mv=np.zeros(n); co=np.zeros(n); sg=np.ones(n); intr={'no':.62,'di':.9}[leg]
    for k in ALL:
        w=np.array([q==k for q in quien]); z|=w; s=np.ones(n) if signo is None else signo; mv[w]=(T[k][leg].values*s)[w]*SD[k]; co[w]=MUL[k][2]; sg[w]=intr*SD[k]
    return z,mv,co,sg
def regla_base(): 
    a=T['IWM'].ibs.values<.3; b=T['DIA'].ibs.values<.3; return np.where(a,'IWM',np.where(b,'DIA',''))
def informe(nom,res,ref=None):
    d,r1,p=res; s=f"{nom:44} r1 {r1:.0%} | 30/60/90 d "+' '.join(f'{p[k].mean():.1%}' for k in p)
    if ref is not None:
        x=pd.Series(p[60]-ref[2][60],index=d).groupby(d.year).mean(); s+=f" | dif 60 d {x.mean()*100:+.1f} pts (t{x.mean()/x.std()*len(x)**.5:+.1f}, mejor en {(x>0).sum()}/{len(x)} anos)"
    return s
if __name__=='__main__':
    B=evalua(*orden('no',regla_base())); print(informe('REGLA GUARDADA',B))
    print(informe('solo M2K',evalua(*orden('no',np.where(T['IWM'].ibs.values<.3,'IWM',''))),B)); print(informe('comprar todas las noches',evalua(*orden('no',np.full(len(I),'IWM'))),B))
