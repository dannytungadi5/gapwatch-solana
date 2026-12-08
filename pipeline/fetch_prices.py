#!/usr/bin/env python3
"""Fetch hourly OHLCV for universe pools, paging back with before_timestamp.
Caches raw candles to data/raw/{SYM}_hourly.json. Usage: fetch_prices.py KEYFILE"""
import json, sys, time, urllib.request, urllib.parse, os, datetime as dt
BASE='https://pro-api.coingecko.com/api/v3'
def _load_key():
    import os, sys
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        return open(sys.argv[1]).read().strip()
    if os.environ.get('COINGECKO_API_KEY'):
        return os.environ['COINGECKO_API_KEY'].strip()
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
    if os.path.exists(env_path):
        for l in open(env_path):
            if l.startswith('COINGECKO_API_KEY='):
                return l.split('=', 1)[1].strip()
    raise SystemExit('Set COINGECKO_API_KEY in .env (see .env.example)')
KEY=_load_key()
OUT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
uni=json.load(open(f'{OUT}/config/universe.json'))
def get(path, params=None, retries=3):
    url=BASE+path
    if params: url+='?'+urllib.parse.urlencode(params)
    for a in range(retries):
        try:
            req=urllib.request.Request(url, headers={'x-cg-pro-api-key':KEY,'accept':'application/json'})
            return json.load(urllib.request.urlopen(req, timeout=40))
        except Exception as e:
            if a==retries-1: raise
            time.sleep(3*(a+1))
for a in uni['assets']:
    sym=a['symbol']; pool=a['pool']['address']
    candles={}
    before=None
    for page in range(8):
        params={'aggregate':1,'limit':1000,'currency':'usd'}
        if before: params['before_timestamp']=before
        r=get(f'/onchain/networks/solana/pools/{pool}/ohlcv/hour', params)
        lst=(r.get('data',{}) or {}).get('attributes',{}).get('ohlcv_list',[]) or []
        if not lst: break
        for c in lst: candles[c[0]]=c
        before=min(candles)-1
        if len(lst)<1000: break
        time.sleep(0.3)
    rows=sorted([candles[k] for k in candles])
    json.dump(rows, open(f'{OUT}/data/raw/{sym}_hourly.json','w'))
    if rows:
        f=dt.datetime.fromtimestamp(rows[0][0], dt.timezone.utc); l=dt.datetime.fromtimestamp(rows[-1][0], dt.timezone.utc)
        print(f'{sym}: {len(rows)} hourly candles {f:%Y-%m-%d %H:%M} .. {l:%Y-%m-%d %H:%M}')
    else:
        print(f'{sym}: NO DATA')
