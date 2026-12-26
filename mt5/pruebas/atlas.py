"""Atlas Access: prueba +3 % con perdida maxima 10 % desde el maximo y 5 % al dia; fondeada 6 % (desde el maximo) y 3 % al dia, 3 dias de +0,5 %, mejor dia <=20 % de la ganancia, primer cobro a los 28 dias naturales (20 de bolsa), minimo 100 $.
Dias a cara o cruz con coste; 'v' = ventaja media por dia operado en parte del riesgo."""
import numpy as np
R=np.random.default_rng(5)
def dia(a,b,v,M): p=(b/(a+b)) + v*b/(a+b); return np.where(R.random(M)<p,a,-b)
def todo(saldo,ra,rb,ga,gb,v,dias=42,M=40000,op=1.):
    # fase 1
    e=np.zeros(M); mx=e.copy(); vivo=np.ones(M,bool); fin=np.full(M,99)
    for d in range(dias):
        j=vivo&(fin==99)&(R.random(M)<op); a=np.minimum(ra,3.05-e); a=np.maximum(a,.3); r=dia(a,rb,v,M); e=np.where(j,e+r,e); mx=np.maximum(mx,e); vivo&=~(j&(e<=mx-10)); fin=np.where(j&vivo&(e>=3)&(fin==99),d,fin)
    pasa=fin<99
    # fondeada desde fin+2 (pago y activacion)
    g=np.zeros(M); mx=g.copy(); best=g.copy(); q=g.copy(); vivo=pasa.copy(); cobra=np.zeros(M,bool); minimo=max(100/saldo*100,0)
    for d in range(dias):
        t=d-fin-2; j=vivo&~cobra&(t>=0)&(R.random(M)<op)
        r=dia(np.full(M,ga),gb,v,M); g=np.where(j,g+r,g); mx=np.maximum(mx,g); best=np.where(j,np.maximum(best,r),best); q+=j&(r>=.5); vivo&=~(j&(g<=np.minimum(mx-6,99)))
        cobra|=vivo&(t>=20)&(q>=3)&(g>=minimo)&(best<=.2*g+1e-9)
    return pasa.mean(),cobra.mean()
for v in(-.04,0.,.06):
    print('ventaja por dia',v)
    for nom,dias in(('60 dias',42),('90 dias',63),('6 meses',126)):
        best=max(((todo(5000,3.05,rb,.55,gb,v,dias,M=6000),rb,gb) for rb in(1.5,2.5,4) for gb in(.4,.55,.8,1.1,1.5,2.)),key=lambda x:x[0][1]); (_,rb,gb)=best; p,c=todo(5000,3.05,rb,.55,gb,v,dias); print(f'  {nom}: pasa {p:.0%}, cobra {c:.0%} (prueba riesgo {rb}%, fondeada +0,55/-{gb}%)')
