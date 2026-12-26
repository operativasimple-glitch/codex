"""Baja los precios del dia y escribe datos.json para el terminal. Uso: python3 actualizar.py (sin instalar nada).
Se ejecuta despues de las 16:00 de Nueva York; antes, la ultima sesion completa es la del dia anterior."""
import json,math,time,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date,datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
NY=ZoneInfo('America/New_York'); AHORA=datetime.now(NY)
LISTA=[('IWM','IWM','Russell 2000'),('DIA','DIA','Dow Jones'),('QQQ','QQQ','Nasdaq 100'),('SPY','SPY','S&P 500'),('GC=F','ORO','Oro'),('CL=F','WTI','Petróleo'),('EURUSD=X','EUR/USD','Euro frente al dólar'),('BTC-USD','BTC','Bitcoin'),('^VIX','VIX','Miedo del mercado'),('^TNX','BONO 10A','Interés de EE. UU., %')]
FESTIVOS={date(2026,12,25):'Navidad',date(2027,1,1):'Año Nuevo',date(2027,1,18):'Martin Luther King',date(2027,2,15):'Día de los Presidentes',date(2027,3,26):'Viernes Santo',date(2027,5,31):'Memorial Day',date(2027,6,18):'Juneteenth',date(2027,7,5):'Independencia',date(2027,9,6):'Día del Trabajo',date(2027,11,25):'Acción de Gracias',date(2027,12,24):'Navidad'}
# bls.gov/schedule/2027, leido el 25/12/2026; todo a las 8:30 de Nueva York
DATOS={date(2027,1,8):'Empleo',date(2027,1,13):'IPC',date(2027,1,14):'IPP',date(2027,2,5):'Empleo',date(2027,2,11):'IPC',date(2027,2,12):'IPP',date(2027,3,5):'Empleo',date(2027,3,10):'IPC',date(2027,3,12):'IPP',date(2027,4,2):'Empleo',date(2027,4,13):'IPC',date(2027,4,14):'IPP'}
META={}; HOY={} # precio del momento y vela de hoy sin terminar
def baja(s,i='1d',dias=460):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?interval={i}&period1={int(time.time())-dias*86400}&period2={int(time.time())}"
    for k in range(3):
        try: x=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=40))['chart']['result'][0]; break
        except (OSError,KeyError,TypeError):
            if k==2: raise
            time.sleep(2+3*k)
    if i=='1d': META[s]=x['meta']
    q=x['indicators']['quote'][0]; z=ZoneInfo(x['meta'].get('exchangeTimezoneName') or 'America/New_York')
    return [(datetime.fromtimestamp(t,z),o,h,l,c) for t,o,h,l,c in zip(x['timestamp'],q['open'],q['high'],q['low'],q['close']) if None not in(o,h,l,c)]
def hecha(d): return d<AHORA.date() or (d==AHORA.date() and AHORA.hour*60+AHORA.minute>=16*60+5)
def diario(s):
    v={x[0].date():x for x in baja(s)}
    if not hecha(AHORA.date()) and AHORA.date() in v: HOY[s]=v[AHORA.date()]
    return [v[d] for d in sorted(v) if hecha(d)]
def ahora(s,c):
    """Ultimo precio, cambio frente al cierre anterior y hora de Nueva York; nada si no hay precio posterior al ultimo cierre"""
    m=META[s]; p,t=m.get('regularMarketPrice'),m.get('regularMarketTime')
    if not p or not t: return {}
    t=datetime.fromtimestamp(t,NY); return {} if t.replace(tzinfo=None)<=datetime.fromisoformat(c[0]+'T16:15') else dict(a=p,w=(p/c[1]-1)*100,t=t.strftime('%Y-%m-%dT%H:%M'))
def pos(x): return (x[4]-x[3])/(x[2]-x[3]) if x[2]>x[3] else .5
def rsi2(v):
    u=w=0.
    for a,b in zip(v,v[1:]): d=b[4]-a[4]; u=(u+max(d,0))/2; w=(w+max(-d,0))/2
    return 100*u/(u+w) if u+w else 50.
def normal(v,n=20):
    """Movimiento diario normal: desviacion tipica de los ultimos n cambios de cierre a cierre, en tanto por uno"""
    r=[b[4]/a[4]-1 for a,b in zip(v[-n-1:],v[-n:])]; m=sum(r)/n; return math.sqrt(sum((x-m)**2 for x in r)/(n-1))
def bolsa(d): return d.weekday()<5 and d not in FESTIVOS
def sigue(d):
    d+=timedelta(1)
    while not bolsa(d): d+=timedelta(1)
    return d
def entrada(d):
    """Noche que sigue a la sesion d: cuando se entra, cuando se cierra y si no se debe entrar"""
    f=next((x for x in(d+timedelta(k) for k in range(1,4)) if x in FESTIVOS),None) if sigue(d)-d>timedelta(1) else None
    if f: return dict(no=f'Antes de un festivo ({FESTIVOS[f]}) no se entra.')
    e=d if d.weekday()<4 else d+timedelta(2); c=sigue(d); return dict(entra=e.isoformat(),cierra=c.isoformat(),hora='08:15' if c in DATOS else '09:25',dato=DATOS.get(c,''))
def historial(iwm,dia,n=30):
    """Que habria pasado cada noche con 1 micro, saldo 0 y los limites de la regla (+100 / -100), en futuros reales de una hora"""
    H={k:[x for x in baja(s,'1h',200)] for k,s in(('M2K','RTY=F'),('MYM','YM=F'))}; V={'M2K':5,'MYM':.5}; D={x[0].date():x for x in dia}; out=[]
    for x in iwm:
        d=x[0].date(); k='M2K' if pos(x)<.3-1e-9 else 'MYM' if d in D and pos(D[d])<.3-1e-9 else None; e=entrada(d)
        if not k or 'no' in e: continue
        a=datetime.fromisoformat(e['entra']+'T18:00').replace(tzinfo=NY); b=datetime.fromisoformat(e['cierra']+'T'+('08:00' if e['dato'] else '09:00')).replace(tzinfo=NY); v=[y for y in H[k] if a<=y[0]<b]
        if not v or v[0][0]-a>timedelta(hours=2) or b>AHORA: continue
        r=None
        for _,o,h,l,c in v:
            if (l-v[0][1])*V[k]-2.22<=-98: r=-100; break
            if (h-v[0][1])*V[k]-2.22>=100: r=100; break
        out.append(dict(f=d.isoformat(),k=k,r=r if r is not None else round((v[-1][4]-v[0][1])*V[k]-2.22,1)))
    return out[-n:]
def mapa():
    """Cuanto se mueve 1 M2K en cada hora (maximo menos minimo, en dolares), de media en cada mes"""
    G={}
    for t,o,h,l,c in baja('RTY=F','1h',725):
        if t<AHORA-timedelta(hours=1): G.setdefault((t.year,t.month),{}).setdefault(t.hour,[]).append((h-l)*5)
    H=[*range(18,24),*range(17)]; ms=[m for m in sorted(G) if sum(len(v)>=8 for v in G[m].values())>=22]
    return dict(h=H,m=[f'{a}-{b:02d}-01' for a,b in ms],v=[[round(sum(x)/len(x)) if (x:=G[m].get(h)) else None for h in H] for m in ms])
def concurso():
    """Orden del oro para el concurso gratis: direccion de los ultimos 20 dias y stop al 35 % del rango medio de 14 dias, con velas de una hora"""
    D={}
    for t,o,h,l,c in baja('GC=F','1h',60):
        if t.weekday()<5 and hecha(t.date()): D.setdefault(t.date(),[]).append((h,l,c))
    v=[D[d] for d in sorted(D) if len(D[d])>=12]; r=[max(x[0] for x in w)-min(x[1] for x in w) for w in v[-14:]]; return dict(o='Compra' if v[-1][-1][2]>=v[-21][-1][2] else 'Vende',d=round(.35*sum(r)/len(r)))
def practica():
    """Tabla publica del concurso de practica de Trading.com: rentabilidad de los puestos 10 y 50 este mes. Si no responde, la pagina usa la meta fija"""
    try:
        x=json.load(urllib.request.urlopen(urllib.request.Request(f'https://www.trading.com/us/pubapi/v1/demo-contest/leaderboards?month={AHORA:%Y-%m}&limit=50&offset=0',headers={'User-Agent':'mi-terminal/1.0'}),timeout=20)); v={int(e['position']):float(e['monthROI']) for e in x['data']['entries']}
        return dict(mes=f'{AHORA:%Y-%m}',n=int(x['metadata']['totalEntities']),p10=round(v[10],1),p50=round(v[50],1),f=str(x['data']['updatedAt'])[:10])
    except (OSError,ValueError,KeyError,TypeError) as e: print('Sin tabla de Trading.com:',repr(e)[:150]); return None
def main():
    with ThreadPoolExecutor(5) as ex: P=dict(zip([s for s,_,_ in LISTA],ex.map(diario,[s for s,_,_ in LISTA])))
    i=P['IWM'][-1]; ses=i[0].date(); d=next((x for x in P['DIA'] if x[0].date()==ses),None)
    if d is None: raise SystemExit('DIA no tiene la sesion '+str(ses))
    pi,pd=pos(i),pos(d); k='M2K' if pi<.3-1e-9 else 'MYM' if pd<.3-1e-9 else ''
    q=P['QQQ'][-1]; g=P['GC=F'][-1]
    M=[]
    for s,a,n in LISTA:
        v=P[s]; c=[x[4] for x in v]; M.append(dict(s=a,n=n,c=c[-1],v=(c[-1]/c[-2]-1)*100,h=v[-1][2],l=v[-1][3],p=round(pos(v[-1]),4),m=round((c[-1]/(sum(c[-200:])/len(c[-200:]))-1)*100,1),d=v[-1][0].date().isoformat(),y=[float(f'{x:.6g}') for x in c[-60:]],**ahora(s,(v[-1][0].date().isoformat(),c[-1]))))
    J=dict(sesion=ses.isoformat(),hecho=AHORA.strftime('%Y-%m-%dT%H:%M'),proxima=sigue(ses).isoformat(),senal=k,noche=entrada(ses),va={k:round(pos(HOY[k]),4) for k in('IWM','DIA') if k in HOY and bolsa(AHORA.date())},
        bot=[dict(n='Nasdaq',s=pos(q)<.3 or rsi2(P['QQQ'])<30,p=round(pos(q),3),r=round(rsi2(P['QQQ']))),dict(n='Oro',s=pos(g)<.3 or rsi2(P['GC=F'])<30,p=round(pos(g),3),r=round(rsi2(P['GC=F'])))],
        nasdaq=dict(p=round(pos(q),4),d=round(normal(P['QQQ']),5)),
        mercados=M,mapa=mapa(),concurso=concurso(),practica=practica(),historial=historial(P['IWM'][-140:],P['DIA'][-140:]),
        agenda=sorted([dict(f=x.isoformat(),n=n,t='dato') for x,n in DATOS.items() if x>ses]+[dict(f=x.isoformat(),n=n,t='festivo') for x,n in FESTIVOS.items() if x>ses],key=lambda e:e['f'])[:9])
    if any(isinstance(x,float) and not math.isfinite(x) for m in M for x in m.values()): raise SystemExit('Hay un precio que no es un numero')
    Path(__file__).with_name('datos.json').write_text(json.dumps(J,ensure_ascii=False,separators=(',',':')),encoding='utf-8'); print(ses,'senal:',k or 'ninguna',f'IWM {pi:.0%} DIA {pd:.0%}',J['noche'],'| bot:',J['bot'],'| noches:',len(J['historial']),'suma',round(sum(x['r'] for x in J['historial'])),'ganadas',sum(x['r']>0 for x in J['historial']))
if __name__=='__main__': main()
