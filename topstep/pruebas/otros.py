# Divisas y gas (micros permitidos), tendencia y reversion; y sesion de dia tras hueco. Todo con reglas de manual, sin ajustar nada.
from datos import *
B=evalua(*orden('no',regla_base())); PR={'6E':(12500,2.2),'6B':(6250,2.2),'6A':(10000,2.0),'NG':(1000,2.5)}; n=len(I); CC={}
for k,(m,c) in PR.items():
    d=D(k); d=d[(d.c>0)]; r=(d.c.shift(-1)/d.c-1).where(lambda x:x.abs()<.25); px=d.c.iloc[-1]; u=px*m; s=d.c.pct_change().rolling(60).std()
    CC[k]=pd.DataFrame(dict(r=(r/s).shift(0),m1=np.sign(d.c.pct_change(21)),m12=np.sign(d.c.pct_change(250)),d1=-np.sign(d.c.pct_change()),z5=-(d.c/d.c.rolling(5).mean()-1)/s)).reindex(I); CC[k].attrs=dict(sd=s.iloc[-250:].median()*u,c=c)
def arma(f):
    z=np.zeros(n,bool); mv=np.zeros(n); co=np.zeros(n); sg=np.ones(n)
    for k in CC:
        x=CC[k]; s=np.nan_to_num(f(x)); w=(s!=0)&x.r.notna().values&~z; z|=w; mv[w]=(x.r.values*s)[w]*x.attrs['sd']; co[w]=x.attrs['c']; sg[w]=.9*x.attrs['sd']
    return z,mv,co,sg
print({k:round(v.attrs['sd']) for k,v in CC.items()}); print(informe('REGLA GUARDADA',B))
for nom,f in(('divisas/gas: tendencia 12 meses',lambda x:x.m12.values),('divisas/gas: tendencia 1 mes',lambda x:x.m1.values),('divisas/gas: tendencia 1 y 12 de acuerdo',lambda x:np.where(x.m1==x.m12,x.m12,0)),('divisas/gas: contra el ultimo dia',lambda x:x.d1.values),('divisas/gas: contra desvio de 5 dias >1,5 sd',lambda x:np.where(x.z5.abs()>1.5,np.sign(x.z5),0))): print(informe(nom,evalua(*arma(f)),B))
q=regla_base(); g={k:T[k].no.values for k in ALL}
for nom,sig in(('de dia tras noche debil: seguir el hueco',lambda k:np.sign(g[k])),('de dia tras noche debil: contra el hueco',lambda k:-np.sign(g[k])),('de dia: comprar tras dia debil',lambda k:np.ones(n))):
    s=np.where(q=='IWM',sig('IWM'),sig('DIA')); print(informe(nom,evalua(*orden('di',q,s)),B))
f=np.where(T['IWM'].ibs.values>.7,'IWM',np.where(T['DIA'].ibs.values>.7,'DIA','')); print(informe('noche: vender tras dia fuerte',evalua(*orden('no',f,-np.ones(n))),B)); print(informe('noche: comprar tras dia fuerte',evalua(*orden('no',f)),B))
# noche y dia seguidos: si la noche acaba sin tocar +-100, seguir hasta las 16:00
z,mv,co,sg=orden('no',q); d=np.where(q=='IWM',T['IWM'].di*SD['IWM'],np.where(q=='DIA',T['DIA'].di*SD['DIA'],0)); print(informe('regla guardada, pero hasta las 16:00',evalua(z,mv+d,co,np.where(z,sg/.62*1.1,1)),B))
