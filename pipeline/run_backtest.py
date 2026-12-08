#!/usr/bin/env python3
"""Run the flagship backtest for the universe from cached raw data."""
import json, os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.backtest import run_backtest
OUT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
uni=json.load(open(f'{OUT}/config/universe.json'))
results={}
for a in uni['assets']:
    sym=a['symbol']
    hourly=json.load(open(f'{OUT}/data/raw/{sym}_hourly.json'))
    av_raw=json.load(open(f'{OUT}/data/raw/av_{sym}.json'))
    av={dt.date.fromisoformat(d): {'open': float(v['1. open']), 'close': float(v['4. close'])}
        for d,v in av_raw.items()}
    start=min(av); end=max(av)
    mh=json.load(open(f"{OUT}/data/raw/mult_history_{a['xstock_symbol']}.json"))
    mn = {}
    mnpath = f'{OUT}/data/raw/{sym}_minutes.json'
    if os.path.exists(mnpath):
        mn = json.load(open(mnpath))
    r=run_backtest(hourly, mn, av, start, end, mult_history=mh.get('nodes', []))
    agg=r['agg']
    results[sym]=r
    print(f"== {sym}: n={agg.get('n_events')} usable={agg.get('n_usable')}")
    if agg.get('n_usable'):
        print(f"   median closure={agg['median_closure']:.3f} CI={['%.3f'%x for x in agg['ci_median_closure']]} hit_rate={agg['hit_rate']:.2f} CI={['%.2f'%x for x in agg['ci_hit_rate']]}")
        print(f"   categories={agg['categories']}")
        print(f"   by_type={json.dumps(agg['by_type'], default=str)[:220]}")
        print(f"   by_size={json.dumps(agg['by_size'], default=str)[:220]}")
        print(f"   net_edge_bp median={agg['median_net_edge_bp']:.1f} tradable={agg['n_tradable']}")
json.dump(results, open(f'{OUT}/data/backtest_results.json','w'), indent=1, default=str)
print('saved data/backtest_results.json')
