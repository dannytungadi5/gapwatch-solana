#!/usr/bin/env python3
"""Build data/replay.json: for each asset, the largest-|gap| evaluated event with
its hourly token price path between the NYSE close and the next open.
Reads only repo data (backtest_results.json + raw hourly caches). No API calls."""
import json, os, datetime as dt

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bt = json.load(open(f'{OUT}/data/backtest_results.json'))
out = {}
for sym, r in bt.items():
    evs = [e for e in r['events'] if e.get('closure_ratio') is not None and e.get('gap') is not None]
    if not evs:
        continue
    ev = max(evs, key=lambda e: abs(e['gap']))
    cache = f'{OUT}/data/raw/{sym}_hourly.json'
    if not os.path.exists(cache):
        continue
    hrs = json.load(open(cache))
    t0 = int(dt.datetime.fromisoformat(ev['close']).timestamp())
    t1 = int(dt.datetime.fromisoformat(ev['open']).timestamp())
    path = [[c[0], round(c[4], 4)] for c in hrs if t0 - 3600 <= c[0] <= t1 + 3600]
    if len(path) < 4:
        continue
    out[sym] = {
        'close': ev['close'], 'open': ev['open'], 'type': ev['type'],
        'gap': ev['gap'], 'closure_ratio': ev['closure_ratio'], 'category': ev['category'],
        'prev_close': ev['prev_close'], 'open_next': ev['open_next'],
        'multiplier': ev['multiplier'], 'path': path,
    }
json.dump(out, open(f'{OUT}/data/replay.json', 'w'), indent=1)
for sym, v in out.items():
    print(f"{sym}: {v['close'][:10]} gap={v['gap']*100:.2f}% ratio={v['closure_ratio']:.2f} pts={len(v['path'])}")
print('saved data/replay.json')
