"""Baja de Yahoo los precios que usan las pruebas. Las velas de una hora solo existen para los ultimos dos anos."""
import json,time,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
DIA={'IWM':'IWM','DIA':'DIA','SPY':'SPY','QQQ':'QQQ','^VIX':'VIX','TLT':'TLT','HYG':'HYG','6E=F':'6E','6B=F':'6B','6A=F':'6A','NG=F':'NG'}; HORA={'RTY=F':'RTYF','YM=F':'YMF'}
def baja(a):
    s,n,i=a; ya=int(time.time()); u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?interval={i}&period1={0 if i=='1d' else ya-729*86400}&period2={ya}"
    x=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60))['chart']['result'][0]; q=x['indicators']['quote'][0]
    L=[f'{t},{o},{h},{l},{c}' for t,o,h,l,c in zip(x['timestamp'],q['open'],q['high'],q['low'],q['close']) if None not in(o,h,l,c)]; open(f'{n}_{i}.csv','w').write('\n'.join(L)+'\n'); return f'{n}_{i}: {len(L)} velas'
with ThreadPoolExecutor(4) as ex: print('\n'.join(ex.map(baja,[(s,n,'1d') for s,n in DIA.items()]+[(s,n,'1h') for s,n in HORA.items()])))
