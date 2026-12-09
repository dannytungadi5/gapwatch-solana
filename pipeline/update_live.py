#!/usr/bin/env python3
"""Refresh data/live.json: session status, current price, raw/corrected gap,
baseline premium, venue volume shares + SPOF badge. Same math as the backtest.
Usage: update_live.py KEYFILE  (2 API calls per asset)"""
import json, math, os, sys, time, urllib.request, urllib.parse, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.session_calendar import status as sess_status, session_bounds, is_open, NY
from engine.backtest import median, _at_or_before, _mult_lookup

BASE = 'https://pro-api.coingecko.com/api/v3'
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
uni = json.load(open(f'{OUT}/config/universe.json'))

def get(path, params=None, retries=3):
    url = BASE + path
    if params: url += '?' + urllib.parse.urlencode(params)
    for a in range(retries):
        try:
            req = urllib.request.Request(url, headers={'x-cg-pro-api-key': KEY, 'accept': 'application/json'})
            return json.load(urllib.request.urlopen(req, timeout=40))
        except Exception:
            if a == retries - 1: raise
            time.sleep(3 * (a + 1))

def ohlcv(pool, res, limit):
    r = get(f'/onchain/networks/solana/pools/{pool}/ohlcv/{res}', {'aggregate': 1, 'limit': limit, 'currency': 'usd'})
    return (r.get('data', {}) or {}).get('attributes', {}).get('ohlcv_list', []) or []

now = dt.datetime.now(dt.timezone.utc)
live = json.load(open(f'{OUT}/data/live.json')) if os.path.exists(f'{OUT}/data/live.json') else {}
live['generated_at'] = now.isoformat()
live['session'] = {'status': sess_status(now), 'open': is_open(now)}
live.setdefault('assets', {})

for a in uni['assets']:
    sym = a['symbol']; pool = a['pool']['address']
    # refresh hourly cache (recent 10 days)
    cache_path = f'{OUT}/data/raw/{sym}_hourly.json'
    rows = json.load(open(cache_path)) if os.path.exists(cache_path) else []
    candles = {c[0]: c for c in rows}
    for c in ohlcv(pool, 'hour', 240):
        candles[c[0]] = c
    rows = sorted(candles[k] for k in candles)
    json.dump(rows, open(cache_path, 'w'))
    time.sleep(0.3)
    mins = ohlcv(pool, 'minute', 3)
    h = sorted([(c[0], c[4]) for c in rows])
    price_now, price_ts = (mins[-1][4], mins[-1][0]) if mins else (h[-1][1], h[-1][0])

    mh = json.load(open(f"{OUT}/data/raw/mult_history_{a['xstock_symbol']}.json"))
    m_at = _mult_lookup(mh.get('nodes', []))
    av_raw = json.load(open(f'{OUT}/data/raw/av_{sym}.json'))
    av = {dt.date.fromisoformat(d): {'open': float(v['1. open']), 'close': float(v['4. close'])}
          for d, v in av_raw.items()}

    # most recent session with a reference close
    ref_date = max(av)
    ref_close = av[ref_date]['close']
    # baseline: median premium at close over previous 20 sessions with data
    prems = []
    d = ref_date
    while len(prems) < 20:
        b = session_bounds(d)
        if b:
            pc = av.get(d, {}).get('close')
            tc = _at_or_before(h, int(b[1].timestamp()))
            if pc and tc and abs(tc[0] - int(b[1].timestamp())) <= 7200:
                prems.append(math.log(tc[1] / (m_at(int(b[1].timestamp())) * pc)))
        d -= dt.timedelta(days=1)
        if (ref_date - d).days > 45: break
    baseline = median(prems) if len(prems) >= 10 else None
    gap_raw = math.log(price_now / (m_at(int(now.timestamp())) * ref_close))
    gap_corr = (gap_raw - baseline) if baseline is not None else None
    entry = live['assets'].get(sym, {})
    entry.update({
        'price_usd': price_now,
        'price_ts': dt.datetime.fromtimestamp(price_ts, dt.timezone.utc).isoformat(),
        'ref_close': ref_close, 'ref_session': ref_date.isoformat(),
        'multiplier': m_at(int(now.timestamp())),
        'raw_gap_pct': round((math.exp(gap_raw) - 1) * 100, 3),
        'baseline_premium_pct': round((math.exp(baseline) - 1) * 100, 3) if baseline is not None else None,
        'corrected_gap_pct': round((math.exp(gap_corr) - 1) * 100, 3) if gap_corr is not None else None,
        'data_age_min': round((now.timestamp() - price_ts) / 60, 1),
    })
    # alert: corrected gap above threshold + liquidity floor (spec: no alert at usual premium)
    floor_ok = (entry.get('reserve_usd') or 0) >= 50_000
    thr = 0.5
    entry['alert_threshold_pct'] = thr
    entry['alert'] = bool(floor_ok and gap_corr is not None and abs((math.exp(gap_corr) - 1) * 100) >= thr)
    live['assets'][sym] = entry
    # alert log: persist every fired alert, deduped per asset + reference session
    if entry['alert']:
        alerts_path = f'{OUT}/data/alerts.json'
        alerts = json.load(open(alerts_path)) if os.path.exists(alerts_path) else []
        rec = next((r for r in alerts if r['sym'] == sym and r['ref_session'] == entry['ref_session']), None)
        if rec is None:
            alerts.append({
                'sym': sym, 'ref_session': entry['ref_session'],
                'fired_at': now.isoformat(), 'last_seen': now.isoformat(),
                'corrected_gap_pct': entry['corrected_gap_pct'],
                'raw_gap_pct': entry['raw_gap_pct'],
                'threshold_pct': thr, 'reserve_usd': entry.get('reserve_usd'),
                'session_status': live['session']['status'],
            })
        else:
            rec['last_seen'] = now.isoformat()
            rec['corrected_gap_pct'] = entry['corrected_gap_pct']
            rec['raw_gap_pct'] = entry['raw_gap_pct']
            rec['reserve_usd'] = entry.get('reserve_usd')
            rec['session_status'] = live['session']['status']
        alerts.sort(key=lambda r: r['fired_at'])
        json.dump(alerts, open(alerts_path, 'w'), indent=1)
    print(f"{sym}: px={price_now:.2f} raw={entry['raw_gap_pct']}% base={entry['baseline_premium_pct']} corr={entry['corrected_gap_pct']}% age={entry['data_age_min']}m")
    time.sleep(0.3)

# venue volume shares + SPOF badge (denominator: pools listed for this contract)
for sym, v in (live.get('venues') or {}).items():
    pools = v.get('pools') or []
    tot = sum(p.get('vol_h24') or 0 for p in pools)
    for p in pools:
        p['vol_share'] = round((p.get('vol_h24') or 0) / tot, 4) if tot else None
    top = max(pools, key=lambda p: p.get('vol_h24') or 0) if pools else None
    v['volume_share_scope'] = 'share of 24h volume across the pools listed for this verified contract (CoinGecko onchain API)'
    v['single_point_of_failure'] = bool(top and tot and (top.get('vol_h24') or 0) / tot >= 0.8)

json.dump(live, open(f'{OUT}/data/live.json', 'w'), indent=1)
print('saved data/live.json')
