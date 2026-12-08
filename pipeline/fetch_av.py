#!/usr/bin/env python3
"""Fetch AV daily series per universe symbol (1 request each; free tier 25/day).
Caches to data/raw/av_{SYM}.json."""
import json, os, sys, time, urllib.request, urllib.parse
OUT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load_key(env_var=None, argv=None, env_path=None):
    '''Resolve the Alpha Vantage key: env var, then keyfile argument, then .env.
    Rejects empty/whitespace values and anything with unexpected characters.'''
    import re
    env_var = os.environ.get('ALPHAVANTAGE_API_KEY') if env_var is None else env_var
    argv = sys.argv if argv is None else argv
    env_path = f'{OUT}/.env' if env_path is None else env_path
    k = None
    if env_var and env_var.strip(): k = env_var.strip()
    elif len(argv) > 1 and os.path.exists(argv[1]): k = open(argv[1]).read().strip()
    else:
        try:
            env = dict(l.split('=',1) for l in open(env_path).read().splitlines() if '=' in l)
            k = (env.get('ALPHAVANTAGE_API_KEY') or '').strip()
        except FileNotFoundError:
            pass
    if not k:
        raise SystemExit('No Alpha Vantage key: set ALPHAVANTAGE_API_KEY, pass a keyfile, or create .env (see .env.example)')
    if not re.fullmatch(r'[A-Za-z0-9]{8,64}', k):
        raise SystemExit('Alpha Vantage key has an unexpected format (expected 8-64 alphanumerics)')
    return k
def main():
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

if __name__ == '__main__':
    main()
