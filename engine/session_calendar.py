"""NYSE session calendar. All session logic in America/New_York.
Status values: regular | early_close | holiday | weekend; plus helpers
for 'is market open at t' and event windows (close -> next open)."""
import datetime as dt
from zoneinfo import ZoneInfo

NY = ZoneInfo('America/New_York')

HOLIDAYS = {
    # 2025
    dt.date(2025,1,1), dt.date(2025,1,9), dt.date(2025,1,20), dt.date(2025,2,17),
    dt.date(2025,4,18), dt.date(2025,5,26), dt.date(2025,6,19), dt.date(2025,7,4),
    dt.date(2025,9,1), dt.date(2025,11,27), dt.date(2025,12,25),
    # 2026
    dt.date(2026,1,1), dt.date(2026,1,19), dt.date(2026,2,16), dt.date(2026,4,3),
    dt.date(2026,5,25), dt.date(2026,6,19), dt.date(2026,7,3), dt.date(2026,9,7), dt.date(2026,11,26),
    dt.date(2026,12,25),
}
EARLY_CLOSES = {
    dt.date(2025,7,3), dt.date(2025,11,28), dt.date(2025,12,24),
    dt.date(2026,11,27), dt.date(2026,12,24),
}

def day_kind(d: dt.date) -> str:
    if d.weekday() >= 5: return 'weekend'
    if d in HOLIDAYS: return 'holiday'
    if d in EARLY_CLOSES: return 'early_close'
    return 'regular'

def session_bounds(d: dt.date):
    """Return (open_dt, close_dt) aware datetimes for a trading day, else None."""
    if day_kind(d) in ('weekend','holiday'): return None
    close_h = 13 if day_kind(d) == 'early_close' else 16
    return (dt.datetime(d.year,d.month,d.day,9,30,tzinfo=NY),
            dt.datetime(d.year,d.month,d.day,close_h,0,tzinfo=NY))

def is_open(t: dt.datetime) -> bool:
    t = t.astimezone(NY)
    b = session_bounds(t.date())
    return bool(b) and b[0] <= t < b[1]

def status(t: dt.datetime) -> str:
    t = t.astimezone(NY)
    if is_open(t): return day_kind(t.date())  # regular or early_close
    return day_kind(t.date()) if day_kind(t.date()) in ('weekend','holiday') else 'overnight'

def prev_session_close(t: dt.datetime):
    """Most recent session close at or before t (as aware datetime)."""
    t = t.astimezone(NY)
    d = t.date()
    for i in range(0, 12):
        dd = d - dt.timedelta(days=i)
        b = session_bounds(dd)
        if b and b[1] <= t: return b[1]
    return None

def next_session_open(t: dt.datetime):
    """Next session open strictly after t."""
    t = t.astimezone(NY)
    d = t.date()
    for i in range(0, 12):
        dd = d + dt.timedelta(days=i)
        b = session_bounds(dd)
        if b and b[0] > t: return b[0]
    return None

def event_type(close_dt: dt.datetime, open_dt: dt.datetime) -> str:
    """overnight | weekend | holiday (multi-day) based on gap length and days."""
    span_days = (open_dt.date() - close_dt.date()).days
    if span_days <= 1: return 'overnight'
    # any full weekend day inside the window -> weekend, else holiday
    d = close_dt.date() + dt.timedelta(days=1)
    while d < open_dt.date():
        if d.weekday() >= 5: return 'weekend'
        d += dt.timedelta(days=1)
    return 'holiday'

def list_events(start: dt.date, end: dt.date):
    """All (close_dt, next_open_dt, type) events whose close is in [start,end]."""
    out = []
    d = start
    while d <= end:
        b = session_bounds(d)
        if b:
            no = next_session_open(b[1])
            if no: out.append((b[1], no, event_type(b[1], no)))
        d += dt.timedelta(days=1)
    return out
