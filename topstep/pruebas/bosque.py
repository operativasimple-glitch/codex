from metodos import *
import sys
modo=sys.argv[1]
def rf(sem,prof=5,hoja=150,arb=60): return lambda:RandomForestRegressor(arb,max_depth=prof,min_samples_leaf=hoja,max_features=.4,random_state=sem)
if modo=='semillas':
    for s in(2,3): P=predice(rf(s),'no'); [print(informe(f'bosque semilla {s}, opera {f:.0%} de noches',evalua(*elige(P,'no',f)),B),flush=True) for f in(.25,.38,.5)]
if modo=='forma':
    for p,h in((3,300),(8,60)): P=predice(rf(4,p,h),'no'); [print(informe(f'bosque prof {p}, hoja {h}, {f:.0%} de noches',evalua(*elige(P,'no',f)),B),flush=True) for f in(.38,)]
    P=predice(rf(5),'no'); print(informe('bosque, tambien MES',evalua(*elige(P,'no',.38,('IWM','DIA','SPY'))),B)); print(informe('bosque, solo M2K',evalua(*elige(P,'no',.38,('IWM',))),B),flush=True)
    imp=RandomForestRegressor(100,max_depth=5,min_samples_leaf=150,max_features=.4,random_state=1).fit(np.vstack([X[n][:-1] for n in ALL]),np.concatenate([T[n].no.values[:-1] for n in ALL]).clip(-4,4)).feature_importances_; print('pesa mas:',', '.join(f'{F[i]} {imp[i]:.0%}' for i in np.argsort(-imp)[:8]))
if modo=='media':
    Z=[]
    for k in('regresion ridge','regresion logistica'): P=predice(MOD[k][0],'no',MOD[k][1]); Z.append(P)
    Z.append(predice(rf(6),'no')); Z.append(predice(MOD['boosting'][0],'no'))
    es=lambda P:{n:(P[n]-np.nanmean(P[n][yr<2008]))/np.nanstd(P[n][yr<2008]) for n in ALL}; E=[es(P) for P in Z]; M={n:.075+.06*np.mean([e[n] for e in E],0) for n in ALL}
    for f in(.25,.38,.5): print(informe(f'media de los 4 modelos, {f:.0%} de noches',evalua(*elige(M,'no',f)),B),flush=True)
if modo=='placebo':
    # la noche siguiente se baraja por bloques de 21 dias entre fechas: destruye la relacion, conserva todo lo demas
    out=[]
    for s in range(3):
        g=np.random.default_rng(s); bl=np.arange(len(I))//21; o=np.argsort(g.random(bl.max()+1)[bl],kind='stable'); sv={n:T[n].no.copy() for n in ALL}
        for n in ALL: T[n]['no']=sv[n].values[o]
        B0=evalua(*orden('no',regla_base())); r=evalua(*elige(predice(rf(s,arb=40),'no'),'no')); out.append((B0[2][60].mean(),r[2][60].mean()))
        for n in ALL: T[n]['no']=sv[n]
        print(f'placebo {s}: regla {out[-1][0]:.1%}  bosque {out[-1][1]:.1%}  dif {100*(out[-1][1]-out[-1][0]):+.1f}',flush=True)
