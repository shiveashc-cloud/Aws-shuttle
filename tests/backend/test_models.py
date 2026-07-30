from datetime import datetime, timedelta, timezone

from shared.models import (
    AVAILABILITY_AVAILABLE,
    AVAILABILITY_UNAVAILABLE,
    AVAILABILITY_UNKNOWN,
    compute_availability,
    parse_iso8601,
    to_iso8601,
)


def test_compute_availability_unknown_when_never_seen():
    availability, seconds_ago, message = compute_availability(None)
    assert availability == AVAILABILITY_UNKNOWN
    assert seconds_ago is None


def test_compute_availability_available_when_recent():
    now = datetime(2026, 7, 28, 10, 30, 0, tzinfo=timezone.utc)
    last_seen = to_iso8601(now - timedelta(seconds=12))

    availability, seconds_ago, message = compute_availability(last_seen, now=now)

    assert availability == AVAILABILITY_AVAILABLE
    assert seconds_ago == 12
    assert "live" in message.lower()


def test_compute_availability_unavailable_after_threshold():
    now = datetime(2026, 7, 28, 10, 30, 0, tzinfo=timezone.utc)
    last_seen = to_iso8601(now - timedelta(seconds=121))

    availability, seconds_ago, _ = compute_availability(last_seen, now=now)

    assert availability == AVAILABILITY_UNAVAILABLE
    assert seconds_ago == 121


def test_compute_availability_boundary_at_120_seconds_is_unavailable():
    now = datetime(2026, 7, 28, 10, 30, 0, tzinfo=timezone.utc)
    last_seen = to_iso8601(now - timedelta(seconds=120))

    availability, seconds_ago, _ = compute_availability(last_seen, now=now)

    # Spec: "Available" if strictly less than 120 seconds old.
    assert availability == AVAILABILITY_UNAVAILABLE
    assert seconds_ago == 120


def test_parse_iso8601_handles_trailing_z():
    dt = parse_iso8601("2026-07-28T10:30:00Z")
    assert dt.tzinfo is not None
    assert dt.year == 2026 and dt.hour == 10
