"""
Publish times for scheduled posts (backlog while the user is away from this machine).

Times must carry an explicit UTC offset or Z, e.g. "2026-10-15T18:00+03:00" or "2026-10-15T15:00Z", so nothing is
scheduled in the wrong zone (Kyiv is UTC+3 until 2026-10-25, then UTC+2). Platforms differ in how far ahead they accept:
YouTube any future time; Facebook Page posts at least 10 minutes and at most ~30 days ahead (Meta's documented window).
"""
from datetime import datetime, timedelta, timezone

MIN_AHEAD = timedelta(minutes=15)


def parse(value, max_ahead_days=None):
    """ISO 8601 string with offset -> aware UTC datetime; raises SystemExit with a clear message if unusable."""
    try:
        t = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        raise SystemExit(f"publish time {value!r} is not ISO 8601 (example: 2026-10-15T18:00+03:00)")
    if t.tzinfo is None:
        raise SystemExit(f"publish time {value!r} has no UTC offset - write it like 2026-10-15T18:00+03:00")
    t = t.astimezone(timezone.utc)
    now = datetime.now(timezone.utc)
    if t < now + MIN_AHEAD:
        raise SystemExit(f"publish time {value!r} is less than 15 minutes from now (or in the past)")
    if max_ahead_days and t > now + timedelta(days=max_ahead_days):
        raise SystemExit(f"publish time {value!r} is more than {max_ahead_days} days ahead - too far for this platform")
    return t


def rfc3339(t):
    """YouTube's publishAt format."""
    return t.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def unix(t):
    """Facebook's scheduled_publish_time format."""
    return int(t.timestamp())


def describe(t):
    kyiv = t + timedelta(hours=3 if t < datetime(2026, 10, 25, 1, tzinfo=timezone.utc) else 2)
    return f"{t:%Y-%m-%d %H:%M} UTC (Kyiv {kyiv:%a %d %b %H:%M})"
