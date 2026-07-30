"""
Telemetry processor Lambda.

Triggered by an AWS IoT Rule whenever a GPS message is published to
`shuttle/{shuttleId}/location`. Validates the payload, derives direction
by comparing against the shuttle's previous known position, and writes a
single latest-status record to DynamoDB.
"""

from __future__ import annotations

import os
from typing import Any

from shared import dynamo
from shared.geo import infer_direction, is_valid_coordinate
from shared.logging_utils import log_event
from shared.models import ShuttleStatusRecord, to_iso8601, utcnow

# Reference coordinates are configurable via environment variables so the
# same code works for any campus without editing source.
CAMPUS_LATITUDE = float(os.environ.get("CAMPUS_LATITUDE", "12.9716"))
CAMPUS_LONGITUDE = float(os.environ.get("CAMPUS_LONGITUDE", "77.5946"))
HOSTEL_LATITUDE = float(os.environ.get("HOSTEL_LATITUDE", "12.9352"))
HOSTEL_LONGITUDE = float(os.environ.get("HOSTEL_LONGITUDE", "77.6146"))


class InvalidTelemetryError(ValueError):
    """Raised when an incoming telemetry message fails validation."""


def validate_payload(payload: dict[str, Any]) -> tuple[str, float, float, str]:
    """Validate required fields and types. Returns the validated fields or
    raises InvalidTelemetryError."""
    required_fields = ["shuttleId", "latitude", "longitude", "timestamp"]
    missing = [f for f in required_fields if f not in payload]
    if missing:
        raise InvalidTelemetryError(f"Missing required fields: {missing}")

    shuttle_id = payload["shuttleId"]
    if not isinstance(shuttle_id, str) or not shuttle_id.strip():
        raise InvalidTelemetryError("shuttleId must be a non-empty string")

    try:
        latitude = float(payload["latitude"])
        longitude = float(payload["longitude"])
    except (TypeError, ValueError):
        raise InvalidTelemetryError("latitude/longitude must be numeric")

    if not is_valid_coordinate(latitude, longitude):
        raise InvalidTelemetryError(
            f"latitude/longitude out of range: ({latitude}, {longitude})"
        )

    timestamp = payload["timestamp"]
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise InvalidTelemetryError("timestamp must be a non-empty ISO-8601 string")

    return shuttle_id, latitude, longitude, timestamp


def process_telemetry(payload: dict[str, Any]) -> ShuttleStatusRecord:
    """Core business logic: validate, look up prior state, derive direction,
    and return the record to persist. Kept separate from the Lambda handler
    so it can be unit tested without AWS."""
    shuttle_id, latitude, longitude, timestamp = validate_payload(payload)

    prior_item = dynamo.get_shuttle_item(shuttle_id)
    prev_lat = float(prior_item["lastLatitude"]) if prior_item else None
    prev_lon = float(prior_item["lastLongitude"]) if prior_item else None

    direction = infer_direction(
        prev_lat=prev_lat,
        prev_lon=prev_lon,
        curr_lat=latitude,
        curr_lon=longitude,
        campus_lat=CAMPUS_LATITUDE,
        campus_lon=CAMPUS_LONGITUDE,
        hostel_lat=HOSTEL_LATITUDE,
        hostel_lon=HOSTEL_LONGITUDE,
    )

    record = ShuttleStatusRecord(
        shuttle_id=shuttle_id,
        last_latitude=latitude,
        last_longitude=longitude,
        last_seen_at=timestamp,
        direction=direction,
        telemetry_status="ok",
        updated_at=to_iso8601(utcnow()),
    )

    dynamo.put_shuttle_item(record.to_item())
    return record


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """
    Entry point invoked by the AWS IoT Rule. The IoT rule passes through the
    MQTT message payload as the Lambda event (SQL: SELECT *, so `event` is
    the raw telemetry JSON).
    """
    try:
        log_event("info", "telemetry_received", payload=event)
        record = process_telemetry(event)
        log_event(
            "info",
            "telemetry_processed",
            shuttleId=record.shuttle_id,
            direction=record.direction,
            lastSeenAt=record.last_seen_at,
        )
        return {"statusCode": 200, "shuttleId": record.shuttle_id}
    except InvalidTelemetryError as exc:
        # Validation failures are expected occasionally (bad GPS fix, retry
        # storms, etc.) -- log clearly but never raise a stack trace that
        # could leak internals, and never log secrets/certs (we never
        # receive them here in the first place).
        log_event("error", "telemetry_invalid", reason=str(exc))
        return {"statusCode": 400, "error": "invalid_telemetry", "message": str(exc)}
    except Exception as exc:  # noqa: BLE001 - top-level safety net for a Lambda
        log_event("error", "telemetry_processing_failed", reason=str(exc))
        return {"statusCode": 500, "error": "internal_error"}
