# Programacion dinamica: en cada estado (dias que quedan, ronda, vidas, saldo) decide si operar o esperar segun el tipo de noche. Es lo mejor que se puede hacer con estas senales.
from datos import *
from math import erf
mw=(T['IWM'].ibs<.3).values; ma=(T['IWM'].m200>0).values; dw=(T['DIA'].ibs<.3).values&~mw; no=T['IWM'].no.values*SD['IWM']; nd=T['DIA'].no.values*SD['DIA']; w=I>=INI
TI={'M2K debil sobre media':(mw&ma,no,'IWM'),'M2K debil bajo media':(mw&~ma,no,'IWM'),'solo MYM debil':(dw,nd,'DIA'),'sin senal':(~mw&~dw,no,'IWM')}
G=np.arange(-98,101,2.); H=42; tr=[];pr=[];nm=[]
z=lambda x:.5*(1+np.vectorize(erf)(x/2**.5))
for k,(m,x,n) in TI.items():
    m=m&np.isfinite(x)&w; mu=x[m].mean()-MUL[n][2]; s=.62*SD[n]; pr.append(m.sum()/w.sum()); nm.append(k); M=np.zeros((len(G),len(G)+2)); K=2*mu/s**2
    for i,b in enumerate(G):
        # paseo con barreras (serie de imagenes): prob. de quedar en cada saldo sin tocar; el resto se reparte segun la formula de la ruina
        a,c=99+b,100.6-b; L=a+c; y=G-b; d=np.zeros(len(G))
        for q in range(-6,7): d+=np.exp(-((y-2*q*L)**2)/2/s**2)-np.exp(-((y+2*a+2*q*L)**2)/2/s**2)
        d=np.clip(d,0,None)*np.exp(mu*y/s**2-mu*mu/2/s**2)*2/s/(2*np.pi)**.5; d=np.where((y>-a)&(y<c),d,0); v=(1-np.exp(-K*(G+99)))/(1-np.exp(-K*199.6)); p0=(1-np.exp(-K*a))/(1-np.exp(-K*L)); up=np.clip(p0-(d*v).sum(),0,1); M[i,:-2]=d; M[i,-2]=up; M[i,-1]=max(0,1-d.sum()-up)
    tr.append(M); print(f'{k:24} {pr[-1]:.0%} de los dias, ventaja neta {mu:+.1f}$, gana una ronda {(1-np.exp(-K*99))/(1-np.exp(-K*199.6)):.0%}')
c0=int(np.argmin(abs(G)))
def V(pol):
    V2=np.zeros(len(G)); V1=np.zeros((4,len(G)))
    for t in range(H):
        N2=np.zeros(len(G)); N1=np.zeros((4,len(G)))
        for M,p,k in zip(tr,pr,range(4)):
            q=M[:,:-2]@V2+M[:,-2]; N2+=p*(np.maximum(q,V2) if pol is None else (q if pol[k] else V2))
            for l in(1,2,3): q=M[:,:-2]@V1[l]+M[:,-2]*V2[c0]+M[:,-1]*(V1[l-1][c0] if l>1 else 0); N1[l]+=p*(np.maximum(q,V1[l]) if pol is None else (q if pol[k] else V1[l]))
        V2,V1=N2,N1
    return V1[3][c0],V2[c0]
for nom,pol in(('regla guardada',(1,1,1,0)),('solo sobre la media',(1,0,0,0)),('operar siempre',(1,1,1,1)),('OPTIMO (Bellman)',None)): a,b=V(pol); print(f'{nom:22} cobra en 60 dias {a:.1%}  (desde la segunda ronda {b:.1%})')
