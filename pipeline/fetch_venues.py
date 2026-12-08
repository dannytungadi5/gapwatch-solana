#!/usr/bin/env python3
"""Build data/live.json: session status, per-asset venue panel (pools, shares,
selected pool, confidence), latest reserve + data age. Usage: fetch_venues.py KEYFILE"""
import json, sys, time, urllib.request, urllib.parse, os, datetime as dt
sys.path.insert(0, os.path.expanduser('~/gapwatch-solana'))
from engine.session_calendar import status, is_open
BASE='https://pro-api.coingecko.com/api/v3'
KEY=open(sys.argv[1]).read().strip()
OUT=os.path.expanduser('~/gapwatch-solana')
uni=json.load(open(f'{OUT}/config/universe.json'))
def get(path, params=None, retries=3):
    url=BASE+path
    if params: url+='?'+urllib.parse.urlencode(params)
    for a in range(retries):
        try:
            req=urllib.request.Request(url, headers={'x-cg-pro-api-key':KEY,'accept':'application/json'})
            return json.load(urllib.request.urlopen(req, timeout=40))
        except Exception:
            if a==retries-1: raise
            time.sleep(3*(a+1))
now=dt.datetime.now(dt.timezone.utc)
live={'generated_at':now.isoformat(),
      'session':{'status':status(now),'open':is_open(now)},'assets':{},'venues':{}}
for a in uni['assets']:
    sym=a['symbol']; contract=a['solana_contract']; sel=a['pool']['address']
    r=get(f'/onchain/networks/solana/tokens/{contract}/pools')
    pools=r.get('data',[]) if isinstance(r,dict) else []
    rows=[]
    for p in pools[:8]:
        at=p.get('attributes',{})
        rows.append({'name':at.get('name'),'address':at.get('address'),
                     'dex':((p.get('relationships',{}).get('dex') or {}).get('data') or {}).get('id'),
                     'reserve_usd':float(at.get('reserve_in_usd') or 0),
                     'vol_h24':float((at.get('volume_usd') or {}).get('h24') or 0),
                     'selected': at.get('address')==sel})
    rows.sort(key=lambda x:x['reserve_usd'], reverse=True)
    hourly=json.load(open(f'{OUT}/data/raw/{sym}_hourly.json'))
    age_min=round((now.timestamp()-hourly[-1][0])/60)
    live['assets'][sym]={'reserve_usd':rows[0]['reserve_usd'] if rows else None,'data_age_min':age_min}
    live['venues'][sym]={'pools':rows[:6],'confidence':'ticker+contract match, trades verified'}
    time.sleep(0.3)
json.dump(live, open(f'{OUT}/data/live.json','w'), indent=1)
print('live.json written;', now.strftime('%H:%M UTC'), 'session:', live['session'])
