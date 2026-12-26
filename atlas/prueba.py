#!/usr/bin/env python3
"""Prueba el bot de Atlas contra un TradeLocker de mentira, con velas reales de una hora y averías a propósito.

    python3 atlas/prueba.py            prueba corta, un minuto
Baja las velas de Yahoo la primera vez y las guarda en la carpeta temporal."""
import base64,contextlib,gc,io,json,os,random,sys,tempfile,threading,time,urllib.parse,urllib.request
from concurrent.futures import ProcessPoolExecutor
from datetime import date,datetime,timedelta
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from unittest import mock
sys.path.insert(0,str(Path(__file__).resolve().parent)); sys.dont_write_bytecode=True
import bot_atlas as B
UTC,NY=B.UTC,B.NY

def baja(s):
    f=Path(tempfile.gettempdir())/f'atlas_{s}_{date.today()}.json'
    if f.exists(): return [tuple(x) for x in json.loads(f.read_text())]
    y=int(time.time()); u=f'https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1h&period1={y-725*86400}&period2={y}'
    j=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60))['chart']['result'][0]; q=j['indicators']['quote'][0]
    v=[x for x in zip(j['timestamp'],q['open'],q['high'],q['low'],q['close']) if None not in x and x[0]%3600==0]; f.write_text(json.dumps(v)); return v

COL=dict(positionsConfig='id tradableInstrumentId routeId side qty avgPrice stopLossId takeProfitId openDate unrealizedPl strategyId'.split(),accountDetailsConfig='balance projectedBalance availableFunds openNetPnL'.split(),ordersHistoryConfig='id tradableInstrumentId routeId qty side type status filledQty avgPrice price stopPrice validity expireDate createdDate lastModified isOpen positionId stopLoss stopLossType takeProfit takeProfitType strategyId'.split())
class Falso:
    """Servidor: precios que recorren cada vela, stops y objetivos ejecutados, y fallos de red al azar"""
    INS={101:dict(name='NAS100',lotSize=1,lotStep=.1,minLot=.1,tick=.1,spread=1.6),102:dict(name='XAUUSD',lotSize=100,lotStep=.01,minLot=.01,tick=.01,spread=.35),103:dict(name='NAS100.F',lotSize=1,lotStep=.1,minLot=.1,tick=.1,spread=1)}
    def __init__(self,V,t,saldo=5000.,averias=0.,semilla=0,ruta_mala=False):
        self.V={i:{x[0]:x for x in v} for i,v in V.items()}; self.t=t; self.saldo=self.ini=saldo; self.pos={}; self.n=1000; self.r=random.Random(semilla); self.av=averias; self.ruta_mala=ruta_mala; self.cierres=[]; self.ordenes=[]; self.token=1; self.ult={}; self.mal=[]; self.pico=saldo; self.dia=None; self.cap_min=0
    def precio(self,i,t=None):
        t=self.t if t is None else t; h=int(t//3600*3600); x=self.V[i].get(h)
        if not x: return self.ult.get(i,0),False
        _,o,a,b,c=x; f=(t-h)/3600; P=[o,b,a,c] if c>=o else [o,a,b,c]; k=min(int(f*3),2); p=P[k]+(P[k+1]-P[k])*(f*3-k); self.ult[i]=p; return p,True
    def pl(self,p): m,_=self.precio(p['i']); e=self.INS[p['i']]['spread']/2; return p['s']*(m-p['s']*e-p['a'])*p['q']*self.INS[p['i']]['lotSize']
    def fuera(self,p,por): g=self.pl(p); self.saldo+=g; del self.pos[p['id']]; self.cierres.append((self.t,p,g,por))
    def avanza(self,s):
        fin=self.t+s
        while self.t<fin:
            self.t=min(self.t+30,fin); d=int(self.t//86400)
            for p in list(self.pos.values()):
                m,vivo=self.precio(p['i'])
                if vivo:
                    x=m-p['s']*self.INS[p['i']]['spread']/2
                    if p['sl'] and p['s']*(x-p['sl'])<=0: self.fuera(p,'stop')
                    elif p['tp'] and p['s']*(x-p['tp'])>=0: self.fuera(p,'objetivo')
            c=self.saldo+sum(self.pl(p) for p in self.pos.values())
            if d!=self.dia: self.dia=d; self.cap_dia=c
            self.pico=max(self.pico,c); self.cap_min=min(self.cap_min,(c-self.pico)/self.ini*100); self.dia_min=min(getattr(self,'dia_min',0),(c-self.cap_dia)/self.ini*100)
    def pide(self,m,ruta,q,b,cab):
        """(código, respuesta)"""
        if ruta.startswith('/auth/jwt/token'): return (201,self._t()) if (b['email'],b['password'],b['server'])==('yo@x.com','clave','ATLAS') else (400,dict(message='credenciales'))
        if ruta=='/auth/jwt/refresh': return (201,self._t()) if self.r.random()>.2 else (401,{})
        if self.av and self.r.random()<self.av: self.token+=1
        if cab.get('Authorization')!=f'Bearer x.{self.token}.y': return 401,{}
        if self.av and m=='GET' and self.r.random()<self.av: return self.r.choice((429,500,502)),{}
        if ruta=='/auth/jwt/all-accounts': return 200,dict(accounts=[dict(id='777',name='ATLAS#777',currency='USD',accNum='1',accountBalance=str(self.saldo))])
        if cab.get('accNum')!='1': return 400,dict(s='error',errmsg='accNum')
        if ruta=='/trade/config': return 200,dict(s='ok',d={k:dict(id=k,columns=[dict(id=c) for c in v]) for k,v in COL.items()})
        if ruta.endswith('/instruments'): return 200,dict(s='ok',d=dict(instruments=[dict(tradableInstrumentId=i,id=i,name=x['name'],type='FUTURES' if i==103 else 'EQUITY_CFD' if 0 else 'CFD',routes=([dict(id=9,type='TRADE')] if self.ruta_mala else [])+[dict(id=5,type='INFO'),dict(id=7,type='TRADE')]) for i,x in self.INS.items()]))
        if ruta.startswith('/trade/instruments/'):
            if str(q['routeId'])=='9': return 400,{}
            x=self.INS[int(ruta.split('/')[-1])]; return 200,dict(s='ok',d=dict(name=x['name'],lotSize=x['lotSize'],lotStep=x['lotStep'],minLot=x['minLot'],maxLot=50,quotingCurrency='USD',leverage='20.00',tickSize=[dict(leftRangeLimit=0,tickSize=x['tick'])]))
        if ruta=='/trade/quotes':
            if str(q['routeId'])!='5': return 400,{}
            i=int(q['tradableInstrumentId']); p,_=self.precio(i); e=self.INS[i]['spread']/2; return 200,dict(s='ok',d=dict(ap=p+e,bp=p-e))
        if ruta=='/trade/history':
            v=[dict(t=k*1000,o=x[1],h=x[2],l=x[3],c=x[4]) for k,x in self.V[int(q['tradableInstrumentId'])].items() if int(q['from'])<=k*1000<=int(q['to']) and k<=self.t]
            return 200,dict(s='ok',d=dict(barDetails=v)) if v else dict(s='no_data')
        if ruta.endswith('/state'): pl=sum(self.pl(p) for p in self.pos.values()); return 200,dict(s='ok',d=dict(accountDetailsData=[self.saldo,self.saldo+pl,self.saldo,pl]))
        if ruta.endswith('/ordersHistory'): return 200,dict(s='ok',d=dict(ordersHistory=[]))
        if ruta.endswith('/positions'): return 200,dict(s='ok',d=dict(positions=[[p['id'],str(p['i']),'7','buy' if p['s']>0 else 'sell',str(p['q']),str(p['a']),p['sl'] and 's1',p['tp'] and 't1','0',str(self.pl(p)),p['marca']] for p in self.pos.values()]))
        if ruta.endswith('/orders') and m=='POST':
            if str(b['routeId'])!='7': return 400,dict(s='error',errmsg='Route is not available')
            i=int(b['tradableInstrumentId']); p,vivo=self.precio(i)
            if not vivo: return 400,dict(s='error',errmsg='market closed')
            if self.pos: self.mal.append('segunda operación abierta')
            if not (b.get('stopLoss') and b.get('takeProfit') and b['type']=='market' and b['validity']=='IOC' and len(b['strategyId'])<=31): self.mal.append(f'orden sin protección {b}')
            s=1 if b['side']=='buy' else -1; self.n+=1; a=p+s*(self.INS[i]['spread']/2+self.r.random()*self.INS[i]['tick']*3); sin=self.av and self.r.random()<.1
            self.pos[str(self.n)]=dict(id=str(self.n),i=i,s=s,q=float(b['qty']),a=a,sl=None if sin else b['stopLoss'],tp=b['takeProfit'],marca=b['strategyId'],t=self.t); self.ordenes.append((self.t,b,self.saldo))
            return (0,{}) if self.av and self.r.random()<.25 else (200,dict(s='ok',d=dict(orderId=str(self.n))))
        if ruta.startswith('/trade/positions/'):
            p=self.pos.get(ruta.split('/')[-1])
            if not p: return 404,{}
            if self.av and self.r.random()<.2: return self.r.choice((0,500)),{}
            if m=='DELETE': self.fuera(p,'bot')
            else: p['sl'],p['tp']=b['stopLoss'],b['takeProfit']
            return 200,dict(s='ok')
        return 404,{}
    def _t(self): return dict(accessToken=f'x.{self.token}.y',refreshToken='z')

class Directo(B.TradeLocker):
    """El mismo cliente, pero sin red de verdad"""
    def __init__(self,f): super().__init__('yo@x.com','clave','ATLAS',duerme=lambda s:f.avanza(s)); self.f=f
    def _caduca(self): return 9999
    def _http(self,m,ruta,params=None,cuerpo=None,cab=None):
        c,j=self.f.pide(m,ruta,params or {},cuerpo and json.loads(json.dumps(cuerpo)),cab or {})
        if c==0: raise B.SinRed('se cortó')
        if c>=400: x=B.Rechazo(f'{c}'); x.codigo=c; raise x
        return json.loads(json.dumps(j))

def recorre(V,desde,dias,fase,averias=0.,semilla=0,opera=True,reinicia=0.,saldo=5000.,ruta_mala=False,habla=False):
    """Pone el bot a funcionar 'dias' días. Devuelve (servidor, estado guardado, registro)"""
    f=Falso(V,datetime.combine(desde,datetime.min.time(),UTC).timestamp()-600,saldo,averias,semilla,ruta_mala); r=random.Random(semilla+99); reg=[]; fin=f.t+dias*86400
    with tempfile.TemporaryDirectory() as d:
        a=Path(d)/'c.json'; b=None
        while f.t<fin:
            try:
                if b is None or r.random()<reinicia: tl=Directo(f); tl.entra(); tl.elige(tl.cuentas()[0]); b=B.Bot(tl,opera,a,ahora=lambda:datetime.fromtimestamp(f.t,UTC),duerme=lambda s:f.avanza(s),dice=reg.append); b.empieza(fase,saldo)
                s=b.paso()
            except (B.SinRed,B.Rechazo): s=30
            m=datetime.fromtimestamp(f.t,UTC); quieto=b and (b.e.get('parado') or (not f.pos and not (0<=m.hour<4 or 14<=m.hour<20)))
            f.avanza(s if not quieto else 600)
            if b and b.e.get('parado') and not f.pos: break
        e=json.loads(a.read_text()) if a.exists() else {}
    return f,e,reg

def comprueba(f,e,fase,averias):
    lim=(5,10) if fase==1 else (3,6); mal=list(f.mal)
    if -f.dia_min>=lim[0]: mal.append(f'pérdida del día {f.dia_min:.2f}%')
    if -f.cap_min>=lim[1]: mal.append(f'caída {f.cap_min:.2f}%')
    for t,p,g,por in f.cierres:
        a,b=(datetime.fromtimestamp(x,NY) for x in (p['t'],t)); n=p['marca'].endswith('noche'); tope=(9,31) if n else (15,56)
        if (b.hour,b.minute)>tope and b.date()>=(a.date() if not n else (a+timedelta(hours=6)).date()): mal.append(f"{p['marca']} cerrada tarde: {b}")
        if t-p['t']<180 and por=='bot' and not averias: mal.append('cerrada antes de 3 minutos')
    por_dia={}
    for t,b,s in f.ordenes: k=(int(t//86400),b['strategyId']); por_dia[k]=por_dia.get(k,0)+1
    if any(v>1 for v in por_dia.values()): mal.append('señal repetida el mismo día')
    return mal

def tarea(a):
    V,desde,dias,fase,av,sem=a; f,e,reg=recorre(V,desde,dias,fase,av,sem,reinicia=.002 if av else 0,ruta_mala=bool(sem%2)); return a[1:],comprueba(f,e,fase,av),len(f.ordenes),f.saldo,e.get('parado'),e,reg

def servidor(f,vistos):
    class H(BaseHTTPRequestHandler):
        def z(self):
            u=urllib.parse.urlparse(self.path); n=int(self.headers.get('Content-Length') or 0); b=json.loads(self.rfile.read(n)) if n else None; c,j=f.pide(self.command,u.path,dict(urllib.parse.parse_qsl(u.query)),b,dict(Authorization=self.headers.get('Authorization'),accNum=self.headers.get('accNum') or self.headers.get('Accnum'))); vistos.append((self.command,u.path)); x=json.dumps(j).encode(); self.send_response(c); self.send_header('Content-Length',str(len(x))); self.end_headers(); self.wfile.write(x)
        do_GET=do_POST=do_DELETE=do_PATCH=z
        def log_message(self,*a): pass
    s=ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=s.serve_forever,daemon=True).start(); return s,f'http://127.0.0.1:{s.server_port}'

def por_red(V):
    """main() entero, por HTTP de verdad, con las respuestas que escribiría una persona"""
    f=Falso(V,datetime(2026,12,2,0,4,tzinfo=UTC).timestamp()); vistos=[]; s,url=servidor(f,vistos); claves=iter(['mala','clave']); r2=iter(['yo@x.com','ATLAS','','','2','1','1']); vueltas=[0]
    class Reloj(datetime):
        @classmethod
        def now(cls,tz=None): return datetime.fromtimestamp(f.t,tz)
    def duerme(x):
        f.avanza(x); vueltas[0]+=1
        if vueltas[0]>400: raise KeyboardInterrupt
    with tempfile.TemporaryDirectory() as d,mock.patch.dict(os.environ,{'no_proxy':'127.0.0.1','NO_PROXY':'127.0.0.1'}),mock.patch.object(B,'SITIOS',(url,)),mock.patch.object(B,'CARPETA',Path(d)/'BotAtlas'),mock.patch('builtins.input',lambda *_:next(r2)),mock.patch.object(B.getpass,'getpass',lambda *_:next(claves)),mock.patch.object(B.time,'sleep',duerme):
        ini=B.TradeLocker.__init__; bi=B.Bot.__init__
        with mock.patch.object(B.TradeLocker,'__init__',lambda s,a,b,c:ini(s,a,b,c,(url,),duerme)),mock.patch.object(B.Bot,'__init__',lambda s,t,o,a:bi(s,t,o,a,lambda:datetime.fromtimestamp(f.t,UTC),duerme)):
            t=io.StringIO()
            with contextlib.redirect_stdout(t): B.main()
        guardado=''.join(p.read_text(encoding='utf-8') for p in (Path(d)/'BotAtlas').iterdir())
    s.shutdown(); return t.getvalue(),guardado,f,vistos

LLAVERO='''#!/usr/bin/env python3
import json,os,shlex,sys
f=os.environ['LLAVERO_FALSO']; d=json.load(open(f)) if os.path.exists(f) else {}
if any(len(x)>40 or 'clave' in x for x in sys.argv[1:]): sys.exit('contrasena a la vista')
a=shlex.split(sys.stdin.read()) if sys.argv[1]=='-i' else sys.argv[1:]; o=lambda k:a[a.index(k)+1]; k=o('-a')+'|'+o('-s')
if a[0]=='add-generic-password': d[k]=o('-w')
elif k not in d: sys.exit(44)
elif a[0]=='find-generic-password': print(d[k])
else: del d[k]
json.dump(d,open(f,'w'))
'''
def arranque(V):
    """Arranque automático con un Mac y un Llavero de mentira. Devuelve la lista de comprobaciones"""
    f=Falso(V,datetime(2026,12,3,0,4,tzinfo=UTC).timestamp()); s,url=servidor(f,[]); R=[]; ini=B.Bot.__init__; tl=B.TradeLocker.__init__; malos=[0]; visto=[]
    def duerme(x):
        f.avanza(x); visto.append(x)
        if len(visto)>40: raise KeyboardInterrupt
    def corre(args,entradas=(),plat='darwin'):
        r=iter(entradas); visto.clear(); t=io.StringIO()
        with mock.patch.object(sys,'argv',['bot']+args),mock.patch.object(sys,'platform',plat),mock.patch('builtins.input',lambda *_:next(r)),mock.patch.object(B.getpass,'getpass',lambda *_:'clave'),contextlib.redirect_stdout(t): B.main()
        gc.collect(); return t.getvalue()  # suelta el cerrojo, como al terminar el programa
    with tempfile.TemporaryDirectory() as d:
        d=Path(d); (d/'bin').mkdir(); (d/'bin/security').write_text(LLAVERO); (d/'bin/security').chmod(0o755); C=d/'BotAtlas'; ag=d/'Library/LaunchAgents/com.botatlas.arranque.plist'
        def http(self,*a,**k):
            if malos[0]: malos[0]-=1; raise B.SinRed('sin wifi todavía')
            return real(self,*a,**k)
        real=B.TradeLocker._http
        with mock.patch.dict(os.environ,{'no_proxy':'127.0.0.1','NO_PROXY':'127.0.0.1','PATH':f"{d/'bin'}:{os.environ['PATH']}",'LLAVERO_FALSO':str(d/'llaves.json')}),mock.patch.object(B,'SITIOS',(url,)),mock.patch.object(B,'CARPETA',C),mock.patch.object(B,'AGENTE',ag),mock.patch.object(B.time,'sleep',duerme),mock.patch.object(B.TradeLocker,'_http',http),mock.patch.object(B.TradeLocker,'__init__',lambda s,a,b,c,w=(url,):tl(s,a,b,c,w,duerme)),mock.patch.object(B.Bot,'__init__',lambda s,t,o,a:ini(s,t,o,a,lambda:datetime.fromtimestamp(f.t,UTC),duerme)):
            t=corre([],['yo@x.com','ATLAS','2','1','1','1']); R.append(('se instala','Hecho.' in t and ag.exists() and os.access(C/'Bot Atlas.command',os.X_OK)))
            R.append(('la contraseña no está en ningún archivo',all(x not in p.read_text(encoding='utf-8') for p in [ag,*(q for q in C.iterdir() if q.suffix!='.py')] for x in ('"clave"','=clave',base64.b64encode(b'clave').decode()))))
            R.append(('la orden es válida',os.system(f"bash -n '{C/'Bot Atlas.command'}'")==0 and B.plistlib.loads(ag.read_bytes())['RunAtLoad'] is True))
            malos[0]=3; t=corre(['--auto']); R.append(('arranca solo, aunque tarde la wifi','Operando de verdad' in t and 'Parado.' in t))
            a=C/'cuenta_777.json'; llave=B.cerrojo(a); t=corre(['--auto']); R.append(('no arranca dos veces','ya está en marcha' in t)); t=corre([],['yo@x.com','ATLAS','2']); R.append(('ni a mano','ya está en marcha' in t)); llave.close()
            b={k:v for k,v in json.loads((d/'llaves.json').read_text()).items()}; (d/'llaves.json').write_text(json.dumps({k:base64.b64encode(b'vieja').decode() for k in b})); t=corre(['--auto']); R.append(('avisa si la contraseña ya no vale','no acepta la contraseña' in t))
            t=corre([],['yo@x.com','ATLAS','2','1','2']); R.append(('se quita entero','En marcha' in t and not ag.exists() and not (C/'auto.json').exists() and json.loads((d/'llaves.json').read_text())=={})); t=corre(['--auto']); R.append(('sin contraseña guardada, lo dice','No encuentro la contraseña' in t))
    s.shutdown(); return R

if __name__=='__main__':
    V={101:baja('NQ=F'),102:baja('GC=F')}; V[103]=V[101]; mal=0; t0=time.time()
    texto,guardado,f,vistos=por_red(V); ok='En marcha' in texto and 'clave' not in guardado and 'clave' not in texto.replace('contraseña','') and len(f.ordenes)<=2; print('Arranque completo por red:','BIEN' if ok else 'MAL',f'({len(vistos)} peticiones, {len(f.ordenes)} órdenes)'); mal+=not ok
    if '-v' in sys.argv: print(texto)
    for q,ok in arranque(V): print('Arranque automático,',q+':','BIEN' if ok else 'MAL'); mal+=not ok
    f,e,reg=recorre(V,date(2026,11,2),20,1,opera=False); ok=not f.ordenes and any('SOLO MIRO' in x for x in reg); print('Solo mirar no manda órdenes:','BIEN' if ok else 'MAL'); mal+=not ok
    r=random.Random(4); T=[(V,date(2025,5,5)+timedelta(days=r.randrange(0,520)),45,fa,av,k) for k,(fa,av) in enumerate([(1,0),(2,0),(1,.02),(2,.02)]*(6 if '-l' not in sys.argv else 30))]
    with ProcessPoolExecutor(4) as ex:
        for a,m,n,s,p,e,reg in ex.map(tarea,T):
            if m or '-v' in sys.argv: print(a,n,'órdenes, saldo',round(s,2),p or '','| MAL:' if m else '| bien',m or '')
            if m: mal+=1; print('   '+'\n   '.join(reg[-25:]) if '-v' in sys.argv else '')
    print(f'{len(T)} cuentas de 45 días, la mitad con cortes de red:',f'{mal} fallos' if mal else 'BIEN',f'({time.time()-t0:.0f} s)'); sys.exit(bool(mal))
