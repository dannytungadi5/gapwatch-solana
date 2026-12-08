"""GapWatch gap-closure backtest engine (spec FINAL v3).
Prices in USD. Multiplier m=1 (xStocks 1:1, issuer-verified in config)."""
import math, random
import datetime as dt
from zoneinfo import ZoneInfo
from .session_calendar import NY, list_events, session_bounds

def _at_or_before(candles, ts):
    """candles: sorted [(epoch, close)]. Last close with epoch <= ts."""
    lo, hi, best = 0, len(candles)-1, None
    while lo <= hi:
        mid = (lo+hi)//2
        if candles[mid][0] <= ts: best = candles[mid]; lo = mid+1
        else: hi = mid-1
    return best

def _at_or_after(candles, ts):
    for c in candles:
        if c[0] >= ts: return c
    return None

def bootstrap_ci(values, fn, n=1000, seed=42):
    rnd = random.Random(seed)
    if not values: return (None, None)
    stats = []
    for _ in range(n):
        sample = [values[rnd.randrange(len(values))] for _ in range(len(values))]
        stats.append(fn(sample))
    stats.sort()
    return (stats[int(0.025*n)], stats[int(0.975*n)])

def median(xs):
    xs = sorted(xs)
    n = len(xs)
    if n == 0: return None
    return xs[n//2] if n % 2 else (xs[n//2-1]+xs[n//2]) / 2

def _mult_lookup(history):
    """history: [{'activationDateTime': iso, 'multiplier': m, 'previousMultiplier': pm}] -> fn(ts)->m in effect."""
    import datetime as _dt
    pts = sorted((int(_dt.datetime.fromisoformat(h['activationDateTime'].replace('Z','+00:00')).timestamp()), float(h['multiplier'])) for h in history)
    base = float(history[0]['previousMultiplier']) if history else 1.0
    def at(ts):
        m = base
        for act, mm in pts:
            if act <= ts: m = mm
            else: break
        return m
    return at

def run_backtest(hourly, minute, av_daily, start, end, m=1.0, cost_bp=30.0, mult_history=None):
    """hourly/minute: [(epoch,o,h,l,c)]; av_daily: {date: {open, close}} keyed by session date.
    Returns events + aggregates per spec."""
    m_at = _mult_lookup(mult_history) if mult_history else (lambda ts: m)
    h = sorted([(c[0], c[4]) for c in hourly])
    mi = sorted([(c[0], c[4]) for c in minute]) if minute else []
    events = []
    for close_dt, open_dt, etype in list_events(start, end):
        sess_date = close_dt.astimezone(NY).date()
        prev_close = av_daily.get(sess_date, {}).get('close')
        open_next = av_daily.get(open_dt.astimezone(NY).date(), {}).get('open')
        if not prev_close or not open_next: continue
        t_pre = open_dt - dt.timedelta(hours=1)
        key = open_dt.isoformat()
        mc = minute.get(key) if isinstance(minute, dict) else None
        if mc and abs(mc.get('offset_s', 99999)) <= 1800:
            tok_pre = (mc['t_pre_candle'][0], mc['t_pre_candle'][4])
        else:
            tok_pre = _at_or_before(h, int(t_pre.timestamp()))
        tok_close = _at_or_before(h, int(close_dt.timestamp()))
        if not tok_pre or not tok_close: continue
        if abs(tok_pre[0] - int(t_pre.timestamp())) > 7200: continue  # stale pre-open price
        if int(close_dt.timestamp()) - tok_close[0] > 7200: continue  # stale close price
        # baseline: median premium at close over previous 20 sessions with data
        prems = []
        d = sess_date
        while len(prems) < 20:
            d -= dt.timedelta(days=1)
            b = session_bounds(d)
            if not b: continue
            pc = av_daily.get(d, {}).get('close')
            tc = _at_or_before(h, int(b[1].timestamp()))
            if pc and tc and abs(tc[0] - int(b[1].timestamp())) <= 7200:
                prems.append(math.log(tc[1] / (m_at(int(b[1].timestamp()))*pc)))
            if (sess_date - d).days > 45: break
        if len(prems) < 10:
            baseline = None
        else:
            baseline = median(prems)
        gap_raw = math.log(tok_pre[1] / (m_at(int(close_dt.timestamp()))*prev_close))
        r_open = math.log(open_next / prev_close)
        ev = {'close': close_dt.isoformat(), 'open': open_dt.isoformat(), 'type': etype,
              'prev_close': prev_close, 'open_next': open_next,
              'token_at_pre': tok_pre[1], 'token_at_close': tok_close[1],
              'multiplier': m_at(int(close_dt.timestamp())),
              'gap_raw': gap_raw, 'baseline': baseline,
              'gap': (gap_raw - baseline) if baseline is not None else None,
              'r_open': r_open}
        if ev['gap'] is not None and abs(ev['gap']) >= 0.001:
            ev['closure_ratio'] = r_open / ev['gap']
            cr = ev['closure_ratio']
            ev['category'] = ('opposite' if cr < 0 else 'undershoot' if cr < 0.8
                              else 'matched' if cr <= 1.2 else 'overshoot')
            ev['hit'] = (r_open * ev['gap']) > 0
            # net_edge_bp = gap size after the cost haircut: an upper bound on
            # opportunity, NOT a realized return (see README honest limits).
            ev['net_edge_bp'] = (abs(ev['gap']) - cost_bp/1e4) * 1e4
            ev['tradable'] = ev['net_edge_bp'] > 0
        events.append(ev)
    usable = [e for e in events if e.get('closure_ratio') is not None]
    agg = {'n_events': len(events), 'n_usable': len(usable)}
    if usable:
        ratios = [e['closure_ratio'] for e in usable]
        hits = [1.0 if e['hit'] else 0.0 for e in usable]
        agg['median_closure'] = median(ratios)
        agg['hit_rate'] = sum(hits)/len(hits)
        agg['ci_median_closure'] = bootstrap_ci(ratios, median)
        agg['ci_hit_rate'] = bootstrap_ci(hits, lambda x: sum(x)/len(x))
        cats = {}
        for e in usable: cats[e['category']] = cats.get(e['category'], 0) + 1
        agg['categories'] = cats
        agg['by_type'] = {}
        for t in ('overnight','weekend','holiday'):
            sub = [e for e in usable if e['type'] == t]
            if sub:
                agg['by_type'][t] = {'n': len(sub), 'median_closure': median([e['closure_ratio'] for e in sub]),
                                     'hit_rate': sum(1 for e in sub if e['hit'])/len(sub)}
        agg['by_size'] = {}
        for lo, hi, name in ((0,0.005,'<0.5%'),(0.005,0.01,'0.5-1%'),(0.01,0.02,'1-2%'),(0.02,9,'>2%')):
            sub = [e for e in usable if lo <= abs(e['gap']) < hi]
            if sub:
                agg['by_size'][name] = {'n': len(sub), 'median_closure': median([e['closure_ratio'] for e in sub]),
                                        'hit_rate': sum(1 for e in sub if e['hit'])/len(sub)}
        agg['median_net_edge_bp'] = median([e['net_edge_bp'] for e in usable])
        agg['n_tradable'] = sum(1 for e in usable if e['tradable'])
    return {'events': events, 'agg': agg}
