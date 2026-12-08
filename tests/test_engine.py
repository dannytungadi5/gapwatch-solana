"""Unit tests for the backtest engine and session calendar."""
import datetime as dt
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.backtest import run_backtest
from engine.session_calendar import NY, day_kind, event_type, list_events, session_bounds


def mk_day(d, ref_close, open_next, tok_close, tok_pre, prems_close=100.0):
    """Build one close->open event's data: AV rows + hourly candles."""
    b = session_bounds(d)
    nb = session_bounds(d + dt.timedelta(days=1)) or session_bounds(d + dt.timedelta(days=2)) \
         or session_bounds(d + dt.timedelta(days=3))
    return b, nb


class TestCalendar(unittest.TestCase):
    def test_weekday_session_bounds(self):
        b = session_bounds(dt.date(2026, 12, 7))  # Monday
        self.assertIsNotNone(b)
        self.assertEqual(b[0].hour, 9)      # 09:30 ET
        self.assertEqual(b[1].hour, 16)     # 16:00 ET

    def test_weekend_no_session(self):
        self.assertIsNone(session_bounds(dt.date(2026, 12, 6)))  # Sunday

    def test_christmas_holiday(self):
        self.assertIsNone(session_bounds(dt.date(2026, 12, 25)))

    def test_day_kind(self):
        self.assertEqual(day_kind(dt.date(2026, 12, 7)), 'regular')
        self.assertEqual(day_kind(dt.date(2026, 12, 5)), 'weekend')

    def test_event_type_weekend(self):
        close_dt, open_dt = session_bounds(dt.date(2026, 12, 4))[1], session_bounds(dt.date(2026, 12, 7))[0]
        self.assertEqual(event_type(close_dt, open_dt), 'weekend')
        c2, o2 = session_bounds(dt.date(2026, 12, 7))[1], session_bounds(dt.date(2026, 12, 8))[0]
        self.assertEqual(event_type(c2, o2), 'overnight')


class TestClosureCategories(unittest.TestCase):
    """Synthetic two-event backtest: known gap and open move -> known category."""

    def _run(self, open_moves):
        # 30 sessions of history ending Friday 2026-12-04; all refs 100.
        start = dt.date(2026, 10, 26)
        days = []
        d = start
        while d <= dt.date(2026, 12, 8):
            if session_bounds(d): days.append(d)
            d += dt.timedelta(days=1)
        av = {d: {'open': 100.0, 'close': 100.0} for d in days}
        # continuous hourly candles, flat at 100 (zero premium at every close)
        t0 = int(session_bounds(days[0])[0].timestamp())
        t1 = int(session_bounds(days[-1])[1].timestamp())
        hourly = [[ts, 100.0, 100.0, 100.0, 100.0, 1.0] for ts in range(t0, t1 + 1, 3600)]
        # last event: gap of +2% developing after the last close, then open moves as specified
        last_close = days[-2]
        last_open = days[-1]
        close_ts = int(session_bounds(last_close)[1].timestamp())
        av[last_open]['open'] = 100.0 * (1 + open_moves)
        for c in hourly:
            if c[0] > close_ts:
                c[4] = 102.0
        return run_backtest(hourly, {}, av, start, dt.date(2026, 12, 8), m=1.0)

    def test_matched(self):
        r = self._run(0.02)  # open retraces the full gap
        ev = r['events'][-1]
        self.assertAlmostEqual(ev['closure_ratio'], 1.0, places=2)
        self.assertEqual(ev['category'], 'matched')
        self.assertTrue(ev['hit'])

    def test_undershoot(self):
        r = self._run(0.01)  # open retraces half the gap
        ev = r['events'][-1]
        self.assertAlmostEqual(ev['closure_ratio'], 0.5, places=2)
        self.assertEqual(ev['category'], 'undershoot')
        self.assertTrue(ev['hit'])

    def test_overshoot(self):
        r = self._run(0.03)  # open retraces 1.5x the gap
        ev = r['events'][-1]
        self.assertAlmostEqual(ev['closure_ratio'], 1.5, places=1)
        self.assertEqual(ev['category'], 'overshoot')
        self.assertTrue(ev['hit'])

    def test_opposite(self):
        r = self._run(-0.01)  # open moves against the gap
        ev = r['events'][-1]
        self.assertLess(ev['closure_ratio'], 0)
        self.assertEqual(ev['category'], 'opposite')
        self.assertFalse(ev['hit'])

    def test_multiplier_applied(self):
        # multiplier 2: token at 102 with m=2 == effective 51 vs ref 100 -> gap ~ -49% log
        start = dt.date(2026, 12, 7)
        days = [d for d in (dt.date(2026, 12, 7), dt.date(2026, 12, 8)) if session_bounds(d)]
        av = {d: {'open': 100.0, 'close': 100.0} for d in days}
        b = session_bounds(dt.date(2026, 12, 7))
        hourly = [[int(b[1].timestamp()) - k * 3600, 100., 100., 100., 100., 1.] for k in range(-30, 2)]
        r = run_backtest(hourly, {}, av, start, dt.date(2026, 12, 8), m=2.0)
        ev = r['events'][-1]
        self.assertAlmostEqual(ev['gap_raw'], math.log(100.0 / (2.0 * 100.0)), places=6)


if __name__ == '__main__':
    unittest.main()
