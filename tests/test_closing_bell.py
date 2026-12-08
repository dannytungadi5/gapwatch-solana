"""Closing Bell snapshot tests: guards the live['assets'] nesting bug (v0.7.1)."""
import datetime as dt
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.closing_bell import build_snapshot

UNI = {'assets': [{'symbol': 'NVDA'}, {'symbol': 'TSLA'}]}
LIVE = {'generated_at': '2026-12-08T21:00:00+00:00',
        'session': {'status': 'overnight', 'open': False},
        'assets': {'NVDA': {'corrected_gap_pct': 1.8}, 'TSLA': {'corrected_gap_pct': -1.02}},
        'venues': {}}


class TestBuildSnapshot(unittest.TestCase):
    def test_gaps_read_from_nested_assets(self):
        snap = build_snapshot(now=dt.datetime(2026, 12, 8, 21, 5, tzinfo=dt.timezone.utc),
                              uni=UNI, live=LIVE)
        self.assertEqual(len(snap['gaps']), 2)
        self.assertEqual(snap['largest_corrected_gap']['symbol'], 'NVDA')
        self.assertEqual(snap['asset_count'], 2)

    def test_sha256_deterministic(self):
        a = build_snapshot(now=dt.datetime(2026, 12, 8, 21, 5, tzinfo=dt.timezone.utc),
                           uni=UNI, live=LIVE)
        b = build_snapshot(now=dt.datetime(2026, 12, 8, 21, 5, tzinfo=dt.timezone.utc),
                           uni=UNI, live=LIVE)
        self.assertEqual(a['sha256'], b['sha256'])
        # canonical form excludes the hash field itself
        self.assertNotIn('sha256', json.dumps({k: v for k, v in a.items() if k != 'sha256'}))

    def test_missing_asset_gap_is_skipped_not_null_largest(self):
        live = {'assets': {'NVDA': {'corrected_gap_pct': 1.8}}}
        snap = build_snapshot(now=dt.datetime(2026, 12, 8, 21, 5, tzinfo=dt.timezone.utc),
                              uni=UNI, live=live)
        self.assertEqual(len(snap['gaps']), 1)
        self.assertIsNotNone(snap['largest_corrected_gap'])


if __name__ == '__main__':
    unittest.main()
