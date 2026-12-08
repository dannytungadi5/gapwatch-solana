#!/usr/bin/env python3
"""Closing Bell: one memo transaction per trading day on Solana devnet.

Builds a canonical snapshot of the day's gap state, hashes it (SHA-256), and
writes the hash + summary fields into a memo transaction signed by the
dedicated devnet wallet. The snapshot lives in this repo (data/bell/); the
on-chain memo notarizes it. Devnet only - labeled testnet everywhere.

Usage:
  python3 pipeline/closing_bell.py snapshot            # build snapshot + hash only
  python3 pipeline/closing_bell.py send KEYPAIR_JSON   # snapshot + sign + send memo
KEYPAIR_JSON: path to a Solana keypair JSON array file (kept outside this repo).
"""
import hashlib, json, os, sys, datetime as dt

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEVNET_RPC = 'https://api.devnet.solana.com'
MEMO_PROGRAM = 'MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr'


def build_snapshot(now=None, uni=None, live=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    uni = uni or json.load(open(f'{OUT}/config/universe.json'))
    live = live or json.load(open(f'{OUT}/data/live.json'))
    assets = uni['assets']
    live_assets = live.get('assets', {})
    gaps = []
    for a in assets:
        g = (live_assets.get(a['symbol']) or {}).get('corrected_gap_pct')
        if g is not None:
            gaps.append({'symbol': a['symbol'], 'corrected_gap_pct': g})
    largest = max(gaps, key=lambda x: abs(x['corrected_gap_pct'])) if gaps else None
    snap = {
        'chain': 'solana-devnet',
        'session_date_utc': now.date().isoformat(),
        'built_at_utc': now.isoformat(timespec='seconds'),
        'asset_count': len(assets),
        'largest_corrected_gap': largest,
        'gaps': gaps,
        'source': 'data/live.json (CoinGecko API onchain data)',
    }
    canonical = json.dumps(snap, sort_keys=True, separators=(',', ':')).encode()
    snap['sha256'] = hashlib.sha256(canonical).hexdigest()
    return snap


def save_snapshot(snap):
    d = f"{OUT}/data/bell"
    os.makedirs(d, exist_ok=True)
    path = f"{d}/{snap['session_date_utc']}.json"
    json.dump(snap, open(path, 'w'), indent=2)
    return path


def memo_text(snap):
    lg = snap['largest_corrected_gap'] or {}
    return (f"GapWatch Closing Bell | devnet | {snap['session_date_utc']} | "
            f"assets={snap['asset_count']} | "
            f"largest={lg.get('symbol','-')} {lg.get('corrected_gap_pct','-')}% | "
            f"sha256={snap['sha256']}")


def send_memo(keypair_path, text):
    from solders.keypair import Keypair
    from solders.pubkey import Pubkey
    from solders.instruction import Instruction
    from solders.message import Message
    from solders.transaction import Transaction
    from solana.rpc.api import Client
    kp = Keypair.from_bytes(json.load(open(keypair_path)))
    client = Client(DEVNET_RPC)
    ix = Instruction(Pubkey.from_string(MEMO_PROGRAM), text.encode(), [])
    bh = client.get_latest_blockhash().value.blockhash
    msg = Message([ix], kp.pubkey())
    tx = Transaction([kp], msg, bh)
    sig = client.send_transaction(tx).value
    return str(sig)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'snapshot'
    snap = build_snapshot()
    path = save_snapshot(snap)
    text = memo_text(snap)
    print(f'snapshot: {path}')
    print(f'memo ({len(text)} chars): {text}')
    if cmd == 'send':
        sig = send_memo(sys.argv[2], text)
        url = f'https://explorer.solana.com/tx/{sig}?cluster=devnet'
        bells_path = f'{OUT}/data/bells.json'
        bells = json.load(open(bells_path)) if os.path.exists(bells_path) else []
        # one bell per session date: a resend supersedes earlier entries for the date
        for b in bells:
            if b.get('date') == snap['session_date_utc'] and not b.get('superseded'):
                b['superseded'] = True
        bells.append({'date': snap['session_date_utc'], 'missed': False,
                      'hash': snap['sha256'], 'explorer': url})
        json.dump(bells, open(bells_path, 'w'), indent=1)
        print(f'signature: {url}')
