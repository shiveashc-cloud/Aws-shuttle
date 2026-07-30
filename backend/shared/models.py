"""
Shared data model / status-computation logic for shuttle status records.

Used by both the telemetry processor Lambda (writes) and the status API
Lambda (reads + computes freshness at request time).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

# Availability thresholds
AVAILABLE_MAX_AGE_SECONDS = 120

AVAILABILITY_AVAILABLE = "Available"
AVAILABILITY_UNAVAILABLE = "Unavailable"
AVAILABILITY_UNKNOWN = "Status unknown"

MESSAGE_AVAILABLE = "GPS tracker is sending live updates"
MESSAGE_UNAVAILABLE = "GPS tracker has not reported recently"
MESSAGE_UNKNOWN = "No GPS data has been received yet for this shuttle"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def parse_iso8601(value: str) -> datetime:
    """Parse an ISO-8601 timestamp (with trailing 'Z' allowed) into an
    aware UTC datetime."""
    v = value.strip()
    if v.endswith("Z"):
        v = v[:-1] + "+00:00"
    dt = datetime.fromisoformat(v)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def to_iso8601(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class ShuttleStatusRecord:
    """The single latest-status record stored in DynamoDB per shuttle."""

    shuttle_id: str
    last_latitude: float
    last_longitude: float
    last_seen_at: str  # ISO-8601 UTC, from the GPS telemetry timestamp
    direction: str
    telemetry_status: str  # free-form note, e.g. "ok"
    updated_at: str  # ISO-8601 UTC, when this record was written

    def to_item(self) -> dict[str, Any]:
        return {
            "shuttleId": self.shuttle_id,
            "lastLatitude": self.last_latitude,
            "lastLongitude": self.last_longitude,
            "lastSeenAt": self.last_seen_at,
            "direction": self.direction,
            "telemetryStatus": self.telemetry_status,
            "updatedAt": self.updated_at,
        }

    @staticmethod
    def from_item(item: dict[str, Any]) -> "ShuttleStatusRecord":
        return ShuttleStatusRecord(
            shuttle_id=str(item["shuttleId"]),
            last_latitude=float(item["lastLatitude"]),
            last_longitude=float(item["lastLongitude"]),
            last_seen_at=str(item["lastSeenAt"]),
            direction=str(item.get("direction", "Direction unknown")),
            telemetry_status=str(item.get("telemetryStatus", "ok")),
            updated_at=str(item.get("updatedAt", item["lastSeenAt"])),
        )


def compute_availability(
    last_seen_at: Optional[str], now: Optional[datetime] = None
) -> tuple[str, Optional[int], str]:
    """
    Compute (availability, seconds_ago, message) for a shuttle given the
    last-seen timestamp. This is calculated fresh on every request so that
    availability correctly flips to "Unavailable" even without new telemetry.
    """
    if now is None:
        now = utcnow()

    if not last_seen_at:
        return AVAILABILITY_UNKNOWN, None, MESSAGE_UNKNOWN

    last_seen_dt = parse_iso8601(last_seen_at)
    age_seconds = int((now - last_seen_dt).total_seconds())
    age_seconds = max(age_seconds, 0)

    if age_seconds < AVAILABLE_MAX_AGE_SECONDS:
        return AVAILABILITY_AVAILABLE, age_seconds, MESSAGE_AVAILABLE

    return AVAILABILITY_UNAVAILABLE, age_seconds, MESSAGE_UNAVAILABLE
