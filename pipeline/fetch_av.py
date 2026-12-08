#!/usr/bin/env python3
"""Fetch AV daily series per universe symbol (1 request each; free tier 25/day).
Caches to data/raw/av_{SYM}.json."""
import json, os, time, urllib.request, urllib.parse
OUT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load_key():
    if os.environ.get('ALPHAVANTAGE_API_KEY'): return os.environ['ALPHAVANTAGE_API_KEY'].strip()
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        k = open(sys.argv[1]).read().strip()
        if not k: raise SystemExit('Keyfile is empty: ' + sys.argv[1])
        return k
    try:
        env = dict(l.split('=',1) for l in open(f'{OUT}/.env').read().splitlines() if '=' in l)
        k = env['ALPHAVANTAGE_API_KEY'].strip()
        if not k: raise SystemExit('ALPHAVANTAGE_API_KEY is empty in .env')
        return k
    except FileNotFoundError:
        raise SystemExit('No Alpha Vantage key: set ALPHAVANTAGE_API_KEY, pass a keyfile, or create .env (see .env.example)')
import sys
KEY=load_key()
uni=json.load(open(f'{OUT}/config/universe.json'))
for a in uni['assets']:
    sym=a['symbol']
    url='https://www.alphavantage.co/query?'+urllib.parse.urlencode({
        'function':'TIME_SERIES_DAILY','symbol':sym,'outputsize':'compact','apikey':KEY})
    r=json.load(urllib.request.urlopen(url, timeout=40))
    if 'Time Series (Daily)' not in r:
        print(sym, 'ERROR', str(r)[:150]); continue
    json.dump(r['Time Series (Daily)'], open(f'{OUT}/data/raw/av_{sym}.json','w'))
    days=sorted(r['Time Series (Daily)'])
    print(f'{sym}: {len(days)} days {days[0]} .. {days[-1]}')
    time.sleep(3)
