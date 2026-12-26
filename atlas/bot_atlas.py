#!/usr/bin/env python3
"""Bot para la cuenta Access de Atlas Funded, en TradeLocker. Funciona en Mac con python3, sin instalar nada más.

Uso: python3 bot_atlas.py   (pregunta los datos y si solo mira o si opera)

Señales, las mismas del bot de MT5 y siempre con stop y objetivo:
  - Noche, Nasdaq: compra si la última sesión fue débil.
  - Noche, oro: compra si viene fuerte y el Nasdaq no dio señal.
  - Rotura, Nasdaq: a favor, si una hora cierra fuera de lo normal del día.
Una operación abierta como mucho. La contraseña se pide cada vez, salvo que elijas el arranque
automático: entonces la guarda el Llavero del Mac, nunca un archivo."""
import base64,getpass,json,math,os,plistlib,re,shlex,shutil,ssl,subprocess,sys,time,urllib.error,urllib.parse,urllib.request
from datetime import date,datetime,time as hora,timedelta,timezone
from pathlib import Path
from zoneinfo import ZoneInfo

VERSION='1.1'
NY=ZoneInfo('America/New_York'); UTC=timezone.utc
CARPETA=Path.home()/'BotAtlas'
SEGURO=ssl.create_default_context()
if sys.platform=='darwin' and os.path.exists('/etc/ssl/cert.pem'): SEGURO.load_verify_locations('/etc/ssl/cert.pem')
SITIOS=('https://demo.tradelocker.com/backend-api','https://live.tradelocker.com/backend-api')

# Todo en % del saldo inicial. 'limite' y 'diario' son los de Atlas; el bot frena antes.
PRUEBA=dict(nombre='prueba',meta=3.1,stop=2.2,freno=4.0,diario=5.0,limite=10.0,k=1.6,palanca=4.0)
FONDEADA=dict(nombre='fondeada',tope=.56,stop=1.35,freno=2.2,diario=3.0,limite=6.0,k=1.0,palanca=4.0,minimo=2.3,dias=3)
# Datos de las 8:30 que Atlas trata como noticia fuerte (BLS): esos días la noche se cierra a las 8:20. Los jueves, siempre
DATOS={date(2027,1,8),date(2027,1,13),date(2027,1,14),date(2027,2,5),date(2027,2,11),date(2027,2,12),date(2027,3,5),date(2027,3,10),date(2027,3,12),date(2027,4,2),date(2027,4,13),date(2027,4,14)}
ULTIMO_DATO=max(DATOS)


# ---------------------------------------------------------------- señales
# Una vela es (instante, apertura, máximo, mínimo, cierre), de una hora

def festivo(f):
    """Festivos de la bolsa de EE. UU. y sus medias sesiones"""
    m,d,w=f.month,f.day,f.weekday(); n=(d-1)//7+1
    if w==0 and ((n==3 and m in (1,2)) or (m==5 and d>=25) or (m==9 and n==1)): return True
    if m==11 and ((w==3 and n==4) or (w==4 and 23<=d<=29)): return True
    if m==12 and (d in (24,25) or (d==26 and w==0)): return True
    if m==1 and (d==1 or (d==2 and w==0)): return True
    if m==6 and (d==19 or (d==20 and w==0) or (d==18 and w==4)): return True
    if m==7 and (d in (3,4) or (d==5 and w==0)): return True
    return viernes_santo(f)

def viernes_santo(f):
    a=f.year; b=a%19; c=a//100; d=(c-c//4-(8*c+13)//25+19*b+15)%30; e=d-(d//28)*(1-(29//(d+1))*((21-b)//11)); j=(a+a//4+e+2-c+c//4)%7; p=e-j
    m=3+(p+40)//44; return f==date(a,m,p+28-31*(m//4))-timedelta(days=2)

def abre_bolsa(f): return f.weekday()<5 and not festivo(f)

def anterior(f):
    f-=timedelta(days=1)
    while not abre_bolsa(f): f-=timedelta(days=1)
    return f

def por_dia(velas):
    """Velas de 9:00 a 16:00 de Nueva York de cada día de bolsa: {fecha: {hora: vela}}"""
    D={}
    for v in velas:
        t=datetime.fromtimestamp(v[0],NY)
        if 9<=t.hour<=15 and abre_bolsa(t.date()): D.setdefault(t.date(),{})[t.hour]=v
    return dict(sorted(D.items()))

def sesiones(velas): return {d:s for d,s in por_dia(velas).items() if 9 in s and 15 in s and len(s)>=6}

def sigma(c):
    """Desviación típica de los últimos 20 cambios diarios, en tanto por uno"""
    x=[b/a-1 for a,b in zip(c[-21:],c[-20:])]; m=sum(x)/20; return (sum((y-m)**2 for y in x)/19)**.5

def senal_noche(S,dias,k,oro):
    """(hay que comprar, sigma) con la sesión dias[k] ya cerrada"""
    c=[S[d][15][4] for d in dias[max(0,k-69):k+1]]; sd=sigma(c)
    if oro: return (c[-1]/c[-6]-1>1.5*sd or c[-1]>.99*max(c[-55:])),sd
    sube=baja=0.
    for p,q in zip(c,c[1:]): sube=.5*sube+.5*max(q-p,0); baja=.5*baja+.5*max(p-q,0)
    s=S[dias[k]].values(); alto=max(x[2] for x in s); bajo=min(x[3] for x in s)
    return (sube<.3*(sube+baja) or (alto>bajo and c[-1]-bajo<.3*(alto-bajo))),sd

def senal_rotura(S,dias,k,hoy):
    """Primera hora de hoy que cierra fuera de la banda: (hora de Nueva York del cierre, +1 o -1, sigma), o None"""
    prev=[S[d] for d in dias[k-13:k+1]]
    if len(prev)<14 or 9 not in hoy or not all(10+j in s for s in prev for j in range(4)): return None
    ruido=[sum(abs(s[10+j][4]/s[9][1]-1) for s in prev)/14 for j in range(4)]
    sd=sigma([S[d][15][4] for d in dias[k-20:k+1]]); ap=hoy[9][1]; ce=S[dias[k]][15][4]
    for j in range(4):
        v=hoy.get(10+j)
        if not v: return None
        if v[4]>max(ap,ce)*(1+ruido[j]): return 11+j,1,sd
        if v[4]<min(ap,ce)*(1-ruido[j]): return 11+j,-1,sd
    return None

def sale_noche(d):
    """Hora de Nueva York a la que se cierra la compra de noche"""
    return hora(8,20) if d in DATOS or d.weekday()==3 or d>ULTIMO_DATO else hora(9,20)

def tamano(R,ganado,hoy,sd):
    """(objetivo %, stop %, tamaño en veces el saldo inicial), o None si hoy no cabe otra operación"""
    tp=(R['meta']-ganado) if 'meta' in R else R['tope']-hoy; sl=min(R['stop'],R['freno']+hoy)
    if tp<.12 or sl<.3 or sd<=0: return None
    return tp,sl,min(R['k']*max(tp,sl)/(sd*100),R['palanca'])


# ---------------------------------------------------------------- conexión

class Rechazo(Exception): """El servidor contestó que no"""
class SinRed(Exception): """No hubo respuesta: no se sabe si la petición llegó"""

class TradeLocker:
    def __init__(self,email,clave,servidor,sitios=SITIOS,duerme=time.sleep):
        self.cred=dict(email=email,password=clave,server=servidor); self.sitios=sitios; self.duerme=duerme; self.base=self.token=self.refresco=None; self.cuenta=self.num=None; self.col={}

    def _http(self,metodo,ruta,params=None,cuerpo=None,cab=None):
        u=self.base+ruta+('?'+urllib.parse.urlencode(params) if params else '')
        p=urllib.request.Request(u,method=metodo,data=None if cuerpo is None else json.dumps(cuerpo).encode(),headers={'Content-Type':'application/json','Accept':'application/json','User-Agent':'bot-atlas/'+VERSION,**(cab or {})})
        try:
            with urllib.request.urlopen(p,timeout=25,context=SEGURO if u[:5]=='https' else None) as r: txt=r.read().decode('utf-8','replace')
        except urllib.error.HTTPError as e:
            txt=e.read().decode('utf-8','replace')[:300]; x=Rechazo(f'{e.code}: {txt}'); x.codigo=e.code; raise x from None
        except (OSError,ValueError) as e: raise SinRed(str(getattr(e,'reason',e))) from None
        try: return json.loads(txt) if txt.strip() else {}
        except ValueError: raise SinRed('respuesta que no se entiende') from None

    def _caduca(self):
        try: x=self.token.split('.')[1]; return json.loads(base64.urlsafe_b64decode(x+'='*(-len(x)%4)))['exp']-time.time()
        except Exception: return 0

    def entra(self):
        fallo=None
        for s in ((self.base,) if self.base else self.sitios):
            self.base=s
            try: j=self._http('POST','/auth/jwt/token',cuerpo=self.cred); self.token,self.refresco=j['accessToken'],j['refreshToken']; self.visto=time.time(); return
            except (Rechazo,SinRed,KeyError) as e: fallo=e if fallo is None or isinstance(e,SinRed) else fallo; self.base=None if len(self.sitios)>1 and not self.cuenta else s
        raise fallo

    def _renueva(self):
        try: j=self._http('POST','/auth/jwt/refresh',cuerpo=dict(refreshToken=self.refresco)); self.token,self.refresco=j['accessToken'],j['refreshToken']; self.visto=time.time()
        except (Rechazo,KeyError): self.entra()

    def pide(self,metodo,ruta,params=None,cuerpo=None):
        """Las lecturas se repiten si fallan. Las órdenes, nunca: podrían entrar dos veces"""
        if self._caduca()<1800 and time.time()-self.visto>600: self._renueva()
        for n in range(5):
            cab={'Authorization':'Bearer '+self.token}
            if self.num is not None: cab['accNum']=str(self.num)
            try: j=self._http(metodo,ruta,params,cuerpo,cab)
            except Rechazo as e:
                if e.codigo==401 and n==0: self._renueva(); continue
                if e.codigo==429 and n<4: self.duerme(3*2**n); continue
                if e.codigo>=500:
                    if metodo=='GET' and n<4: self.duerme(3*2**n); continue
                    raise SinRed(str(e)) from None
                raise
            except SinRed:
                if metodo=='GET' and n<4: self.duerme(3*2**n); continue
                raise
            if isinstance(j,dict) and j.get('s') not in (None,'ok','no_data'): raise_(j)
            return j
        raise SinRed('demasiados intentos')

    def cuentas(self): return self.pide('GET','/auth/jwt/all-accounts').get('accounts') or []

    def elige(self,c):
        self.cuenta,self.num=str(c['id']),int(c['accNum']); d=self.pide('GET','/trade/config')['d']
        self.col={k:[x['id'] for x in d[k]['columns']] for k in ('positionsConfig','accountDetailsConfig','ordersHistoryConfig')}
        self.inst=self.pide('GET',f'/trade/accounts/{self.cuenta}/instruments')['d']['instruments']

    def estado(self): return dict(zip(self.col['accountDetailsConfig'],self.pide('GET',f'/trade/accounts/{self.cuenta}/state')['d']['accountDetailsData']))
    def posiciones(self): return [dict(zip(self.col['positionsConfig'],p)) for p in self.pide('GET',f'/trade/accounts/{self.cuenta}/positions')['d'].get('positions') or []]
    def historial(self): return [dict(zip(self.col['ordersHistoryConfig'],p)) for p in self.pide('GET',f'/trade/accounts/{self.cuenta}/ordersHistory')['d'].get('ordersHistory') or []]

    def busca(self,patron):
        """El contrato cuyo nombre encaja, con su tamaño real"""
        c=[i for i in self.inst if re.match(patron,str(i.get('name','')).upper()) and 'EQUIT' not in str(i.get('type','')).upper() and 'FUTURE' not in str(i.get('type','')).upper()]
        if not c: return None
        i=min(c,key=lambda x:(len(x['name']),x['name'])); r=lambda t:[x['id'] for x in i.get('routes') or [] if x.get('type')==t]
        x=dict(id=int(i['tradableInstrumentId']),nombre=i['name'],info=r('INFO'),ordenes=r('TRADE'))
        for ruta in x['info'][::-1]:
            try: self.pide('GET','/trade/quotes',dict(routeId=ruta,tradableInstrumentId=x['id'])); x['info']=[ruta]; break
            except Rechazo: continue
        d=None; buenas=[]
        for ruta in x['ordenes']+x['info']:
            try: d=self.pide('GET',f"/trade/instruments/{x['id']}",dict(routeId=ruta,locale='en'))['d']; buenas.append(ruta)
            except Rechazo: continue
        if not d: raise Rechazo('el servidor no da los datos de '+x['nombre'])
        x['abre']=any(r in buenas for r in x['ordenes']); x['ordenes'].sort(key=lambda r:r not in buenas)  # primero las que contestan
        t=d.get('tickSize'); t=t[0].get('tickSize') if isinstance(t,list) and t else t
        x.update(unidad=float(d['lotSize']),paso=float(d.get('lotStep') or .01),minimo=float(d.get('minLot') or d.get('lotStep') or .01),maximo=float(d.get('maxLot') or 1e9),moneda=d.get('quotingCurrency'),palanca=float(d.get('leverage') or 0),tick=float(t or .01)); return x

    def precio(self,x): q=self.pide('GET','/trade/quotes',dict(routeId=x['info'][0],tradableInstrumentId=x['id']))['d']; return float(q['bp']),float(q['ap'])

    def velas(self,x,desde,hasta):
        """Velas de una hora ya cerradas, de más antigua a más nueva"""
        r={}; a=desde
        while a<hasta:
            b=min(a+20*86400,hasta); j=self.pide('GET','/trade/history',{'routeId':x['info'][0],'from':int(a*1000),'to':int(b*1000),'resolution':'1H','tradableInstrumentId':x['id']})
            for v in (j.get('d') or {}).get('barDetails') or []: r[int(v['t'])//1000]=(int(v['t'])//1000,float(v['o']),float(v['h']),float(v['l']),float(v['c']))
            a=b; self.duerme(.6)
        return [r[t] for t in sorted(r) if t+3600<=hasta]

    def orden(self,x,ruta,lado,lotes,stop,objetivo,marca):
        return self.pide('POST',f'/trade/accounts/{self.cuenta}/orders',cuerpo=dict(price=0,qty=str(lotes),routeId=ruta,side=lado,validity='IOC',type='market',tradableInstrumentId=str(x['id']),stopLoss=stop,stopLossType='absolute',takeProfit=objetivo,takeProfitType='absolute',strategyId=marca))
    def cierra(self,pid): self.pide('DELETE',f'/trade/positions/{pid}',cuerpo=dict(qty='0'))
    def protege(self,pid,stop,objetivo): self.pide('PATCH',f'/trade/positions/{pid}',cuerpo=dict(stopLoss=stop,takeProfit=objetivo))

def raise_(j): x=Rechazo(str(j.get('errmsg') or j)[:300]); x.codigo=0; raise x


# ---------------------------------------------------------------- el bot

def dinero(x): return f'{x:,.2f}'.replace(',','_').replace('.',',').replace('_','.')+' $'
def pct(x): return f'{x:+.2f} %'.replace('.',',')

class Bot:
    MARCA='atlas-'
    def __init__(self,tl,opera,archivo,ahora=lambda:datetime.now(UTC),duerme=time.sleep,dice=print):
        self.tl=tl; self.opera=opera; self.archivo=Path(archivo); self.ahora=ahora; self.duerme=duerme; self.dice=dice; self.e={}; self.hist={}; self.parte=None; self.raro=0

    def log(self,*a):
        s=self.ahora().astimezone().strftime('%d/%m %H:%M')+'  '+' '.join(str(x) for x in a); self.dice(s)
        try:
            with open(self.archivo.with_suffix('.txt'),'a',encoding='utf-8') as f: f.write(s+'\n')
        except OSError: pass
    def guarda(self):
        t=self.archivo.with_suffix('.tmp'); t.write_text(json.dumps(self.e,ensure_ascii=False,indent=1),encoding='utf-8'); os.replace(t,self.archivo)

    def empieza(self,fase=None,inicial=None):
        """Recupera lo guardado o abre una cuenta nueva. Avisa si faltan los contratos"""
        if self.archivo.exists(): self.e=json.loads(self.archivo.read_text(encoding='utf-8'))
        else:
            s=float(self.tl.estado()['balance']); d=self.ahora().astimezone(UTC).date().isoformat()
            self.e=dict(fase=fase,inicial=inicial,base=inicial,pico=max(s,inicial),dia=d,saldo_dia=s,capital_dia=s,mejor=0.,dias=0,primera=None,espera=28,hecho={},op=None,parado=None)
        self.R=PRUEBA if self.e['fase']==1 else FONDEADA
        self.nq=self.tl.busca(r'^(NAS100|US100|USTEC|NDX100|NASDAQ|NQ100|UT100|NAS)'); self.oro=self.tl.busca(r'^(XAUUSD|GOLD)')
        for x,n in ((self.nq,'Nasdaq'),(self.oro,'oro')):
            if x: self.log(f"{n}: {x['nombre']}, 1 lote = {x['unidad']:g} unidades, mínimo {x['minimo']:g} lotes")
            if x and not x['abre']: self.log('OJO: el servidor puede rechazar las órdenes de '+n+'. Mándale a Claude una captura.')
            if not x: self.log('No encuentro el contrato de '+n+'. Mándale a Claude una captura de esta pantalla.')
        for x in (self.nq,self.oro):
            if x and x['moneda'] not in (None,'USD'): raise SystemExit(f"{x['nombre']} no va en dólares: no sé calcular el tamaño.")
        self.guarda()

    # --- cuentas
    def cuenta(self):
        """Lee saldo y posiciones, y pasa de día si toca"""
        e=self.e; pos=self.tl.posiciones(); saldo=float(self.tl.estado()['balance']); capital=saldo+sum(float(p.get('unrealizedPl') or 0) for p in pos); hoy=self.ahora().astimezone(UTC).date().isoformat()
        if hoy!=e['dia']:
            r=(saldo-e['saldo_dia'])/e['inicial']*100; e['mejor']=max(e['mejor'],r); e['dias']+=r>=.5
            if abs(r)>=.005: self.log(f"Resultado del día {e['dia']}: {pct(r)}")
            e.update(dia=hoy,saldo_dia=saldo,capital_dia=capital); self.guarda()
        if capital>e['pico']+.01: e['pico']=capital; self.guarda()
        self.saldo,self.capital,self.pos=saldo,capital,pos; self.hoy=(saldo-e['saldo_dia'])/e['inicial']*100; self.ganado=(saldo-e['base'])/e['inicial']*100

    def para(self,motivo): self.e['parado']=motivo; self.guarda(); self.log('PARADO.',motivo)

    def frena(self):
        """Antes de los límites de Atlas, cierra todo"""
        e=self.e; R=self.R; i=e['inicial']/100
        if self.capital<=e['pico']-(R['limite']-.7)*i: self.cierra_todo(); self.para(f"La cuenta ha bajado casi un {R['limite']:g} % desde su máximo. No sigas en ella."); return True
        if self.pos and self.capital<=e['capital_dia']-(R['diario']-.4)*i: self.cierra_todo(); e['hecho'].update(noche=e['dia'],rotura=e['dia']); self.guarda(); self.log('Freno del día: cerrado todo. Mañana sigue.'); return True
        return False

    def cierra_todo(self):
        if not self.opera: return
        for p in self.pos:
            if str(p.get('strategyId') or '').startswith(self.MARCA) or (self.e['op'] and str(p['id'])==self.e['op']['id']): self.cierra(p['id'])
    def cierra(self,pid):
        try: self.tl.cierra(pid); return True
        except (Rechazo,SinRed) as x: self.log('No se ha podido cerrar todavía, lo repito:',x); return False

    def vigila(self):
        """La operación abierta: hora de salida, protección y tamaño"""
        o=self.e['op']
        if not o: return
        p=next((p for p in self.pos if str(p['id'])==o['id']),None)
        if not p:
            r=self.saldo-o['saldo']; self.log(f"Operación cerrada: {'+' if r>=0 else '−'}{dinero(abs(r))}. Saldo {dinero(self.saldo)}"); self.e['op']=None; self.raro=0; self.guarda(); return
        t=self.ahora().timestamp()
        if t>=o['sale']: self.log('Hora de salir: cierro la operación.'); self.cierra(o['id']); return
        if not p.get('stopLossId') and t-o['entra']>30:
            try: self.tl.protege(o['id'],o['stop'],o['objetivo']); self.log('Puesto el stop que faltaba.'); o['entra']=t+90; self.guarda()
            except (Rechazo,SinRed) as x: self.log('La operación no tiene stop y no me deja ponerlo: la cierro.',x); self.cierra(o['id']); return
        x=self.nq if o['que']=='nq' else self.oro; bid,ask=self.tl.precio(x); px=bid if o['s']>0 else ask; espero=o['s']*(px-float(p['avgPrice']))*o['lotes']*x['unidad']; real=float(p.get('unrealizedPl') or 0)
        if abs(espero)>=max(6,self.e['inicial']*.001): self.raro=0 if real and .5<=real/espero<=2 else self.raro+1
        if self.raro>=4: self.cierra(o['id']); self.para(f'El tamaño del contrato no cuadra (esperaba {dinero(espero)} y hay {dinero(real)}). Mándale a Claude una captura.')

    # --- entradas
    def datos(self,x,dias):
        """Velas de una hora: el historial se baja una vez al día y luego solo lo nuevo"""
        t=self.ahora().timestamp(); h=self.hist.get(x['id']); d=self.ahora().astimezone(UTC).date()
        if not h or h[0]!=d: h=(d,{v[0]:v for v in self.tl.velas(x,t-dias*86400,t)}); self.hist[x['id']]=h
        else: h[1].update((v[0],v) for v in self.tl.velas(x,max(h[1] or [t-dias*86400])-7200,t))
        return [h[1][k] for k in sorted(h[1])]

    def entra(self,x,que,tipo,s,sd,sale):
        """Calcula el tamaño y manda la orden. Devuelve False si conviene reintentarlo"""
        e=self.e; z=tamano(self.R,self.ganado,self.hoy,sd); que_es=f"{'Compra' if s>0 else 'Venta'} de {x['nombre']} ({tipo})"
        if not z: self.log(que_es+': hoy ya no cabe otra operación.'); return True
        tp,sl,L=z; bid,ask=self.tl.precio(x); px=ask if s>0 else bid; i=e['inicial']
        lotes=L*i/(px*x['unidad'])
        if x['palanca']>0: lotes=min(lotes,.8*self.capital*x['palanca']/(px*x['unidad']))
        lotes=min(math.floor(lotes/x['paso']+1e-9)*x['paso'],x['maximo']); lotes=round(lotes,6)
        if lotes<x['minimo']-1e-9:
            if x['minimo']*x['unidad']*px>L*i*1.6: self.log(que_es+': el mínimo del contrato es demasiado grande para esta cuenta.'); return True
            lotes=x['minimo']
        valor=lotes*x['unidad']; ds=sl/100*i/valor; dt=tp/100*i/valor; red=lambda v:round(round(v/x['tick'])*x['tick'],6)
        if ask-bid>.06*min(ds,dt): self.log(que_es+f': el spread es muy ancho ({ask-bid:g}). Espero.'); return False
        stop,obj=red(px-s*ds),red(px+s*dt); self.log(f"{que_es}: {lotes:g} lotes a {px:g}, stop {stop:g} (−{dinero(sl/100*i)}), objetivo {obj:g} (+{dinero(tp/100*i)})"+('' if self.opera else '. SOLO MIRO: no la mando.'))
        if not self.opera: return True
        antes={str(p['id']) for p in self.pos}; saldo=self.saldo
        for ruta in x['ordenes']:
            duda=False
            try: self.tl.orden(x,ruta,'buy' if s>0 else 'sell',lotes,stop,obj,self.MARCA+tipo)
            except Rechazo as f: self.log('Orden rechazada:',f); continue
            except SinRed as f: self.log('No ha contestado; miro si ha entrado.',f); duda=True
            for n in range(12):
                self.duerme(2); p=next((p for p in self.tl.posiciones() if str(p['id']) not in antes and int(p['tradableInstrumentId'])==x['id']),None)
                if p: break
            if p:
                a=float(p['avgPrice']); e['op']=dict(id=str(p['id']),que=que,tipo=tipo,s=s,lotes=float(p['qty']),stop=red(a-s*ds),objetivo=red(a+s*dt),entra=self.ahora().timestamp(),sale=sale,saldo=saldo); e['primera']=e['primera'] or e['dia']; self.guarda(); self.log(f"Dentro a {a:g}. Sale como tarde a las {datetime.fromtimestamp(sale).strftime('%H:%M')} de tu hora.")
                if abs(a-px)>.05*dt:
                    try: self.tl.protege(p['id'],e['op']['stop'],e['op']['objetivo'])
                    except (Rechazo,SinRed) as f: self.log('Entró a otro precio y no he podido ajustar el objetivo:',f)
                return True
            if duda: return False
            try: u=next((h for h in reversed(self.tl.historial()) if str(h.get('strategyId') or '').startswith(self.MARCA)),{}); self.log('La orden no ha entrado. Estado:',u.get('status','desconocido'))
            except (Rechazo,SinRed): pass
        return False

    def intenta(self,clave,f):
        """Hasta tres intentos por señal, separados 5 minutos"""
        h=self.e['hecho']; t=self.ahora().timestamp(); d=self.e['dia']
        if h.get(clave)==d or t<h.get(clave+'_t',0): return
        n=h.get(clave+'_n',0)+1 if h.get(clave+'_d')==d else 1; h.update({clave+'_t':t+300,clave+'_n':n,clave+'_d':d}); ok=f()
        if ok or n>=3: h[clave]=d
        self.guarda()

    def noche(self):
        d=self.ahora().astimezone(UTC).date(); sale=datetime.combine(d,sale_noche(d),NY).timestamp(); prev=anterior(d); quiere=[]
        for x,que,dias,oro in ((self.nq,'nq',50,False),(self.oro,'oro',100,True)):
            if not x or quiere: continue
            S=sesiones(self.datos(x,dias)); ds=list(S)
            if len(ds)<(55 if oro else 22) or ds[-1]!=prev: self.log(f"{x['nombre']}: faltan velas ({len(ds)} días, la última del {ds[-1] if ds else '—'})."); continue
            ok,sd=senal_noche(S,ds,len(ds)-1,oro)
            if ok: quiere=[(x,que,sd)]
        if not quiere: self.log('Esta noche no hay señal.'); return True
        x,que,sd=quiere[0]; return self.entra(x,que,'noche',1,sd,sale)

    def rotura(self,h):
        ny=self.ahora().astimezone(NY); v=self.datos(self.nq,50); S=sesiones(v); hoy=por_dia(v).get(ny.date(),{}); ds=[d for d in S if d<ny.date()]
        if len(ds)<22 or ds[-1]!=anterior(ny.date()) or h-1 not in hoy: return False
        r=senal_rotura(S,ds,len(ds)-1,{k:x for k,x in hoy.items() if k<h})
        if r and r[0]==h: return self.entra(self.nq,'nq','rotura',r[1],r[2],datetime.combine(ny.date(),hora(15,45),NY).timestamp())
        if r or h>=14: self.e['hecho']['rotura']=self.e['dia']; self.log('Rotura: '+('ya pasó, no entro tarde.' if r else 'hoy no hay.')); return True
        self.e['hecho']['mirada']=f"{self.e['dia']} {h}"; return None

    def terminado(self):
        """¿Ya está la meta? En la fondeada, además, que se pueda pedir el cobro"""
        e=self.e; f=e['fase']
        if f==1:
            if self.ganado<3.: return False
            self.para('¡PRUEBA APROBADA! Mira el panel de Atlas. Cuando pagues la activación y te den la cuenta fondeada, arranca otra vez el bot con esa cuenta.'); return True
        mejor=max(e['mejor'],self.hoy); dias=e['dias']+(self.hoy>=.5)
        if self.ganado<max(self.R['minimo'],5*mejor) or dias<self.R['dias']: return False
        c=date.fromisoformat(e['primera'])+timedelta(days=e['espera']); d=self.ahora().astimezone(UTC).date()
        if e.get('avisado')!=str(d): e['avisado']=str(d); self.guarda(); self.log(f'¡YA PUEDES PEDIR EL COBRO en el panel de Atlas! Ganancia: {pct(self.ganado)}.' if d>c else f"Ganancia suficiente ({pct(self.ganado)}). Ya no opero, para no perderla. Pide el cobro a partir del {(c+timedelta(days=1)).strftime('%d/%m')}.")
        return True

    def paso(self):
        """Una vuelta. Devuelve los segundos hasta la siguiente"""
        self.cuenta(); e=self.e; t=self.ahora().astimezone(UTC); ny=t.astimezone(NY); lleno=t.hour*60+t.minute
        if self.frena(): return 20
        self.vigila()
        if t.timestamp()-(self.parte or 0)>=1800:
            self.parte=t.timestamp(); o=e['op']; self.log(f"Saldo {dinero(self.saldo)} ({pct(self.ganado)}). "+(f"Abierta: {o['tipo']}, va {dinero(self.capital-self.saldo)}" if o else 'Sin operación abierta')+('. '+e['parado'] if e['parado'] else ''))
        if e['parado'] or e['op'] or self.terminado(): return 20 if e['op'] else 60
        if self.pos:
            if e['hecho'].get('ajena')!=e['dia']: e['hecho']['ajena']=e['dia']; self.log('Hay una operación que no es mía. Mientras siga abierta no entro.')
            return 60
        d=t.date()
        if abre_bolsa(d) and 5<=lleno<180: self.intenta('noche',self.noche)
        elif abre_bolsa(ny.date()) and self.nq and 11<=ny.hour<=14 and 6<=ny.minute<25 and e['hecho'].get('rotura')!=e['dia'] and e['hecho'].get('mirada')!=f"{e['dia']} {ny.hour}": self.intenta('rotura',lambda:self.rotura(ny.hour))
        return 20 if e['op'] else 45

    def corre(self):
        fallos=0
        while True:
            try: s=self.paso(); fallos=0
            except (SinRed,Rechazo) as x:
                fallos+=1; s=min(30*fallos,300)
                if fallos in (1,5) or fallos%20==0: self.log('Sin conexión con TradeLocker, lo sigo intentando. El stop y el objetivo siguen puestos en su servidor.',x)
            except Exception as x:  # un fallo del programa no debe dejar sola una operación abierta
                fallos+=1; s=60
                if fallos in (1,5) or fallos%60==0: self.log('Error inesperado, sigo en marcha. Mándale a Claude una captura.',repr(x))
            self.duerme(s)


# ---------------------------------------------------------------- arranque

def pregunta(t,opciones):
    print('\n'+t)
    for i,o in enumerate(opciones,1): print(f'  {i}. {o}')
    while True:
        r=input('Escribe el número y pulsa Intro: ').strip()
        if r.isdigit() and 1<=int(r)<=len(opciones): return int(r)

# El arranque automático: la contraseña va al Llavero del Mac y, al iniciar sesión, se abre una ventana de Terminal con el bot
LLAVE='BotAtlas'; AGENTE=Path.home()/'Library/LaunchAgents/com.botatlas.arranque.plist'

def llavero_lee(email):
    r=subprocess.run(['security','find-generic-password','-a',email,'-s',LLAVE,'-w'],capture_output=True,text=True)
    try: return base64.b64decode(r.stdout.strip(),validate=True).decode() if r.returncode==0 else None
    except ValueError: return None
def llavero_guarda(email,clave):
    """Por la entrada estándar, para que la contraseña no aparezca en la lista de procesos"""
    if not re.fullmatch(r'[^\s"\\\\]+',email): return False
    subprocess.run(['security','-i'],input=f'add-generic-password -U -a "{email}" -s {LLAVE} -w "{base64.b64encode(clave.encode()).decode()}"\n',capture_output=True,text=True); return llavero_lee(email)==clave

def pon_arranque(tl,cuenta,opera):
    if not llavero_guarda(tl.cred['email'],tl.cred['password']): return False
    prog=CARPETA/'bot_atlas.py'; orden=CARPETA/'Bot Atlas.command'
    if Path(__file__).resolve()!=prog.resolve(): shutil.copyfile(__file__,prog)
    (CARPETA/'auto.json').write_text(json.dumps(dict(email=tl.cred['email'],servidor=tl.cred['server'],sitio=tl.base,cuenta=str(cuenta),opera=opera)),encoding='utf-8')
    orden.write_text(f'#!/bin/bash\n# Si el bot se cae, lo vuelve a arrancar. Con Control + C se para de verdad\nuntil {shlex.quote(sys.executable)} {shlex.quote(str(prog))} --auto; do echo "Se ha parado. Lo arranco otra vez en 1 minuto."; sleep 60 || exit; done\n',encoding='utf-8'); orden.chmod(0o755)
    AGENTE.parent.mkdir(parents=True,exist_ok=True); AGENTE.write_bytes(plistlib.dumps(dict(Label='com.botatlas.arranque',ProgramArguments=['/usr/bin/open','-a','Terminal',str(orden)],RunAtLoad=True))); return True
def quita_arranque():
    f=CARPETA/'auto.json'
    try: subprocess.run(['security','delete-generic-password','-a',json.loads(f.read_text(encoding='utf-8'))['email'],'-s',LLAVE],capture_output=True)
    except (OSError,ValueError,KeyError): pass
    for x in (AGENTE,f,CARPETA/'Bot Atlas.command'):
        try: x.unlink()
        except OSError: pass

def cerrojo(a):
    """Un solo bot por cuenta en este Mac. Hay que conservar lo que devuelve"""
    import fcntl
    f=open(a.with_suffix('.cerrojo'),'w')
    try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); return f
    except OSError: f.close(); return None

def marcha(b):
    if sys.platform=='darwin':
        try: subprocess.Popen(['caffeinate','-i','-w',str(os.getpid())])
        except OSError: pass
    print('\nEn marcha. Deja esta ventana abierta, el Mac enchufado y la tapa abierta. Para pararlo: Control + C.\n')
    try: b.corre()
    except KeyboardInterrupt: print('\nParado. Si hay una operación abierta, su stop y su objetivo siguen puestos, pero no se cerrará a su hora: ciérrala tú o vuelve a arrancar el bot.')

def automatico():
    """Arranque sin preguntas. Solo termina si hace falta la persona; si no hay red, espera"""
    print(f'\nBOT ATLAS {VERSION}, arranque automático\n'); otra='Pega otra vez la línea de instalación en Terminal.'
    try: g=json.loads((CARPETA/'auto.json').read_text(encoding='utf-8')); clave=llavero_lee(g['email'])
    except (OSError,ValueError,KeyError): g=clave=None
    if not clave: print('No encuentro la contraseña en el Llavero.',otra); return
    a=CARPETA/f"{'' if g['opera'] else 'mirar_'}cuenta_{g['cuenta']}.json"; llave=cerrojo(a)
    if not llave: print('El bot ya está en marcha en otra ventana. Puedes cerrar esta.'); return
    if not a.exists(): print('Falta el archivo de la cuenta.',otra); return
    n=0
    while True:
        try:
            tl=TradeLocker(g['email'],clave,g['servidor'],(g['sitio'],)); tl.entra(); c=next((x for x in tl.cuentas() if str(x['id'])==g['cuenta']),None)
            if not c: print('Esa cuenta ya no aparece en TradeLocker.',otra); return
            tl.elige(c); b=Bot(tl,g['opera'],a); b.empieza(); break
        except (SinRed,Rechazo,KeyError) as x:
            if getattr(x,'codigo',0) in (400,401) and not tl.token: print('TradeLocker no acepta la contraseña guardada.',otra); return
            n+=1; n%20!=1 or print('Todavía no puedo conectar, lo sigo intentando.',x); time.sleep(30)
    print('Operando de verdad.' if g['opera'] else 'Solo mirando: no manda órdenes.'); marcha(b)

def main():
    if '--auto' in sys.argv: return automatico()
    print(f'\nBOT ATLAS {VERSION}\nTus datos solo se mandan a TradeLocker. La contraseña no se ve al escribirla.\n'); CARPETA.mkdir(exist_ok=True); f=CARPETA/'acceso.json'
    try: g=json.loads(f.read_text(encoding='utf-8'))
    except (OSError,ValueError): g={}
    pon=lambda t,k:(input(f"{t}{' ['+g[k]+']' if g.get(k) else ''}: ").strip() or g.get(k,''))
    while True:
        em,se=pon('Correo de TradeLocker','email'),pon('Servidor (cópialo del correo de Atlas)','servidor'); g=dict(email=em,servidor=se); tl=TradeLocker(em,getpass.getpass('Contraseña de TradeLocker: '),se)
        try: tl.entra(); break
        except SinRed as x: print('\nNo hay conexión con TradeLocker:',x)
        except (Rechazo,KeyError) as x: print('\nNo me deja entrar. Revisa correo, servidor y contraseña.',x)
        print()
    f.write_text(json.dumps(g),encoding='utf-8'); cs=tl.cuentas()
    if not cs: raise SystemExit('Este usuario no tiene cuentas en ese servidor.')
    c=cs[0] if len(cs)==1 else cs[pregunta('¿Qué cuenta uso?',[f"{x['name']}  n.º {x['id']}  saldo {x.get('accountBalance')}" for x in cs])-1]; tl.elige(c); a=CARPETA/f"cuenta_{c['id']}.json"
    opera=pregunta('¿Qué hago?',['Solo mirar: digo lo que haría, sin mandar órdenes (empieza por aquí)','Operar de verdad en esta cuenta'])==2; fase=ini=None
    if not opera: a=a.with_name('mirar_'+a.name)
    llave=cerrojo(a)
    if not llave: print('\nEl bot ya está en marcha en otra ventana con esta cuenta. Páralo allí con Control + C y vuelve a probar.'); return
    if a.exists():
        n=json.loads(a.read_text(encoding='utf-8')); r=pregunta(f"Esta cuenta ya la conozco: {'prueba' if n['fase']==1 else 'fondeada'} de {n['inicial']:g} $.",['Seguir donde estaba','Empezar de cero con ella','Acabo de cobrar: empezar otra ronda'])
        if r==2: a.unlink()
        if r==3: s=float(tl.estado()['balance']); n.update(base=s,dias=0,primera=date.today().isoformat(),espera=14,parado=None,saldo_dia=s,capital_dia=s,pico=max(s,n['pico']),avisado=None); a.write_text(json.dumps(n),encoding='utf-8')
    if not a.exists():
        fase=pregunta('¿Qué cuenta es?',['La prueba (la de 5 $, meta +3 %)','La fondeada (ya aprobaste)']); s=float(tl.estado()['balance']); ini=min((5000,10000,25000,50000,100000,200000,300000,400000),key=lambda x:abs(x/s-1) if s>0 else x)
        if abs(ini/s-1)>.12 or pregunta(f'¿Es una cuenta de {ini:,} $?'.replace(',','.'),['Sí','No'])==2: ini=float(input('Escribe el tamaño de la cuenta, sin puntos: ').strip())
    b=Bot(tl,opera,a); b.empieza(fase,ini)
    if sys.platform=='darwin':
        r=pregunta('¿Que arranque solo cada vez que enciendas el Mac?',['Sí. La contraseña se guarda en el Llavero de este Mac','No'])
        if r==2: quita_arranque()
        elif pon_arranque(tl,c['id'],opera): print('\nHecho. Al iniciar sesión en el Mac se abrirá una ventana con el bot, con lo que has elegido ahora.')
        else: print('\nEl Llavero no me ha dejado guardar la contraseña, así que no arrancará solo. Mándale a Claude una captura. Por ahora sigo en marcha.')
    marcha(b)

if __name__=='__main__': main()
