#!/usr/bin/env python3
"""Fetch minute OHLCV around each event's t_pre (1h before next open) for precision.
Usage: fetch_minutes.py KEYFILE. Saves data/raw/{SYM}_minutes.json keyed by event open iso."""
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
bt=json.load(open(f'{OUT}/data/backtest_results.json'))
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
only=sys.argv[2] if len(sys.argv)>2 else None
for a in uni['assets']:
    if only and a['symbol']!=only: continue
    sym=a['symbol']; pool=a['pool']['address']
    events=bt[sym]['events']
    out={}
    for ev in events:
        open_ts=int(dt.datetime.fromisoformat(ev['open']).timestamp())
        t_pre=open_ts-3600
        r=get(f'/onchain/networks/solana/pools/{pool}/ohlcv/minute',
              {'aggregate':1,'limit':180,'currency':'usd','before_timestamp':t_pre+600})
        lst=(r.get('data',{}) or {}).get('attributes',{}).get('ohlcv_list',[]) or []
        cands=[c for c in lst if abs(c[0]-t_pre)<=1800]
        if cands:
            best=min(cands, key=lambda c: abs(c[0]-t_pre))
            out[ev['open']]={'t_pre_candle':best,'offset_s':best[0]-t_pre}
        time.sleep(0.15)
    json.dump(out, open(f'{OUT}/data/raw/{sym}_minutes.json','w'))
    offs=[v['offset_s'] for v in out.values()]
    print(f'{sym}: {len(out)}/{len(events)} events with minute candle, max offset {max(map(abs,offs)) if offs else "-"}s')
