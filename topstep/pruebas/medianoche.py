"""Estrategia "Midnight Open" del Nasdaq vista en un video (@trader42, 24/12/2026), con sus reglas:
- Nivel: apertura de las 00:00 de Nueva York. Tras dos velas de 1 minuto enteras a un lado, orden limitada en el nivel, a favor de ese lado.
- Stop 20 puntos, objetivo 80. Maximo dos operaciones al dia; se para tras ganar. Se cierra antes de la medianoche siguiente.
- Tras un stop: si el precio se va 40 puntos al mismo lado, repite; si se va 40 al otro y una vela de 5 minutos cierra alli, orden al otro lado.
Si stop y objetivo caen en la misma vela, cuenta el stop. La orden solo entra si el precio pasa del nivel (no basta con tocarlo).
Con velas de 5 minutos o de una hora, la confirmacion es una vela entera a un lado."""
import json,random,time,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date,datetime
from zoneinfo import ZoneInfo
NY=ZoneInfo('America/New_York'); COSTE=1.25 # puntos por operacion con 1 MNQ: comision y deslizamiento, unos 2,50 $
def trozo(a):
    s,i,d,h=a; u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?interval={i}&period1={d}&period2={h}"
    for k in range(4):
        try: x=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60))['chart']['result'][0]; break
        except OSError:
            if k==3: raise
            time.sleep(2+3*k)
    q=x['indicators']['quote'][0]; return [(t,o,h,l,c) for t,o,h,l,c in zip(x.get('timestamp',[]),q.get('open',[]),q.get('high',[]),q.get('low',[]),q.get('close',[])) if None not in(o,h,l,c)]
def baja(s,i):
    ya=int(time.time()); D=86400; T=[(s,i,ya-k*7*D+60,ya-(k-1)*7*D) for k in range(4,0,-1)] if i=='1m' else [(s,i,ya-(59 if i=='5m' else 729)*D,ya)]
    paso={'1m':60,'5m':300,'1h':3600}[i]; v={x[0]:x for t in T for x in trozo(t) if x[0]%paso==0}; return [(datetime.fromtimestamp(t,NY),*v[t][1:]) for t in sorted(v)]
def dias(B,H=0):
    """Trozos de 24 horas que empiezan a la hora H, con su nivel. Yahoo no da la vela de las 00:00 de martes a viernes, y en las de una hora
    pone como apertura el precio de las 00:05 o 00:09: el nivel es el ultimo precio antes de la hora, o la apertura si el mercado acaba de abrir"""
    out=[]; act=None; ini=None; paso=min((b[0]-a[0]).total_seconds() for a,b in zip(B[:50],B[1:51]))
    for a,x in zip([None]+B[:-1],B):
        if x[0].hour==H and x[0].minute<15 and (ini is None or x[0].date()!=ini.date()):
            ini=x[0].replace(minute=0); act=[]; out.append((a[4] if a and (ini-a[0]).total_seconds()<=paso+300 else x[1],act))
        if act is not None and (x[0]-ini).total_seconds()<86400: act.append(x)
    return [(N,v) for N,v in out if v[0][0].weekday()<5]
def dia(N,v,sl,tp,mov,conf,tick=.25,coste=COSTE,buena=False):
    """Devuelve la lista de (lado, puntos/stop) de un dia, ya con costes"""
    R=[]; lado=0; orden=False; pos=None; seg=0; prev=0; mm=None
    for t,o,h,l,c in v:
        nuevo=False
        if pos is None and orden:
            if (lado>0 and l<=N-tick) or (lado<0 and h>=N+tick):
                pos=min(N,o) if lado>0 else max(N,o); nuevo=True; orden=False
        if pos is not None:
            peor=(pos-l if lado>0 else h-pos); mejor=(h-pos if lado>0 else pos-l); r=None
            if buena and mejor>=tp: r=tp # la version amable: si cabe el objetivo, se da por ganada
            elif peor>=sl: r=-(sl if nuevo else max(sl,(pos-o)*lado))
            elif not nuevo and mejor>=tp: r=tp
            if r is not None:
                R.append((lado,(r-coste)/sl)); pos=None
                if r>0 or len(R)==2: return R
                mm=[0,0]; seg=lado; lado=0; continue
        elif not orden:
            if not R:
                s=1 if l>N else -1 if h<N else 0; prev=prev+s if s and prev*s>=0 else s
                if abs(prev)>=conf: lado=1 if prev>0 else -1; orden=True
            else:
                mm[0]=max(mm[0],h-N); mm[1]=max(mm[1],N-l); a=(mm[0] if seg>0 else mm[1])>=mov; b=(mm[1] if seg>0 else mm[0])>=mov and (c-N)*seg<0
                if b: lado=-seg; orden=True
                elif a: lado=seg; orden=True
    if pos is not None: R.append((lado,((v[-1][4]-pos)*lado-coste)/sl))
    return R
def prueba(B,conf,H=0,escala=False,desde=None,**k2):
    out=[]
    for N,v in dias(B,H):
        if desde and v[0][0].date()<desde: continue
        k=N/7000 if escala else 1 # en 2017-2020, los anos del video, el Nasdaq valia unos 7.000
        out.append((v[0][0].date(),dia(N,v,20*k,80*k,40*k,conf,**k2)))
    return out
def resumen(D,n=4000):
    G=[[r for _,r in x] for _,x in D]; T=[r for g in G for r in g]; m=sum(T)/len(T); az=random.Random(1); b=[]
    for _ in range(n):
        s=k=0
        for g in az.choices(G,k=len(G)): s+=sum(g); k+=len(g)
        b.append(s/max(k,1))
    b.sort(); return dict(dias=len(G),n=len(T),gana=sum(r>0 for r in T)/len(T),m=m,lo=b[int(.025*n)],hi=b[int(.975*n)])
def pinta(t,D): r=resumen(D); print(f"{t:58s} {r['dias']:4d} dias {r['n']:4d} op. gana {r['gana']:.1%} media {r['m']:+.3f}R (95%: {r['lo']:+.3f} a {r['hi']:+.3f})",flush=True); return r
def simula(vela,**k):
    """dias de mentira para comprobar las reglas: lista de (o,h,l,c) desde medianoche"""
    b=datetime(2026,1,5,tzinfo=NY).timestamp(); return dia(vela[0][0],[(datetime.fromtimestamp(b+60*i,NY),*x) for i,x in enumerate(vela)],20,80,40,2)
def comprueba():
    e=COSTE/20; z=lambda L:[(s,round(r,4)) for s,r in L]
    arriba=[(100,101,99,101),(101,106,101,105),(105,107,102,106)] # dos velas enteras por encima
    assert simula(arriba+[(106,107,104,105)])==[]                                                     # no vuelve al nivel: no entra
    assert simula(arriba+[(106,107,100,105),(105,190,104,190)])==[]                                   # solo lo toca: no entra
    assert z(simula(arriba+[(106,107,99,105),(105,181,104,180)]))==[(1,round(4-e,4))]                  # entra y llega al objetivo
    assert z(simula(arriba+[(106,107,79,85)]))==[(1,round(-1-e,4))]                                    # stop en la misma vela
    assert z(simula(arriba+[(106,107,99,105),(105,185,79,120)]))==[(1,round(-1-e,4))]                  # stop y objetivo a la vez: stop
    assert z(simula(arriba+[(106,107,99,105),(105,111,104,110)]))==[(1,round(.5-e,4))]                 # se cierra al final del dia
    st=arriba+[(106,107,79,85)]
    assert z(simula(st+[(85,141,84,140),(140,140,99,101),(101,182,100,181)]))==[(1,round(-1-e,4)),(1,round(4-e,4))]   # repite al mismo lado
    assert z(simula(st+[(85,86,59,60),(60,101,60,90),(90,91,19,20)]))==[(1,round(-1-e,4)),(-1,round(4-e,4))]         # se da la vuelta
    abajo=[(100,100,98,98),(98,99,95,96),(96,99,94,95),(95,101,94,96),(96,97,19,20)]; assert z(simula(abajo))==[(-1,round(4-e,4))]
if __name__=='__main__':
    comprueba(); print('Reglas comprobadas con dias de mentira'); T0=date(2025,1,20)
    P=[('NQ=F','1m'),('NQ=F','5m'),('NQ=F','1h'),('ES=F','1h'),('YM=F','1h'),('RTY=F','1h')]
    with ThreadPoolExecutor(3) as ex: V=dict(zip(P,ex.map(lambda a:baja(*a),P)))
    for k,v in V.items(): print(k,len(v),v[0][0].date(),v[-1][0].date())
    pinta('Nasdaq, tal cual (20/80 puntos), velas de 1 minuto',prueba(V[P[0]],2)); pinta('Nasdaq, tal cual (20/80 puntos), velas de 5 minutos',prueba(V[P[1]],1))
    pinta('Nasdaq, stop a escala del precio, velas de 5 minutos',prueba(V[P[1]],1,escala=True)); r=pinta('Nasdaq, stop a escala, velas de 1 h desde el 20/1/2025',prueba(V[P[2]],1,escala=True,desde=T0))
    pinta('   lo mismo, dando por buenas todas las velas dudosas',prueba(V[P[2]],1,escala=True,desde=T0,buena=True))
    for a in (2025,2026): pinta(f'   solo {a}',[x for x in prueba(V[P[2]],1,escala=True,desde=T0) if x[0].year==a])
    for s,n,tk,co in (('ES=F','S&P 500',.25,.5),('YM=F','Dow',1,5),('RTY=F','Russell',.1,.5)): pinta(f'{n}, stop a escala, velas de 1 h',prueba(V[(s,'1h')],1,escala=True,desde=T0,tick=tk,coste=co))
    h={}
    for x in V[P[1]]:
        q=x[0].replace(minute=0); y=h.get(q); h[q]=(q,y[1] if y else x[1],max(y[2],x[2]) if y else x[2],min(y[3],x[3]) if y else x[3],x[4])
    pinta('Control: los 39 dias de 5 minutos, juntados en velas de 1 h',prueba([h[q] for q in sorted(h)],1,escala=True))
    print('La misma regla con la apertura de otras horas (Nasdaq, 1 h):'); O=[]
    for H in [h for h in range(24) if h not in(17,)]:
        D=prueba(V[P[2]],1,H=H,escala=True,desde=T0); T=[q for _,x in D for _,q in x]; O.append((sum(T)/len(T),H,len(T)))
    print('  '.join(f'{H}h {m:+.2f}' for m,H,_ in sorted(O,key=lambda x:x[1]))); print('puesto de la medianoche:',sorted(O,reverse=True).index(next(x for x in O if x[1]==0))+1,'de',len(O),'| media de todas',round(sum(m for m,_,_ in O)/len(O),3))
