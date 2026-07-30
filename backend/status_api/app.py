"""
Status API Lambda.

Handles `GET /shuttles/{shuttleId}/status` via API Gateway HTTP API.
Availability is calculated fresh on every request from `lastSeenAt`, so a
shuttle correctly flips to "Unavailable" even without new telemetry.
"""

from __future__ import annotations

import json
import os
from typing import Any

from shared import dynamo
from shared.logging_utils import log_event
from shared.models import ShuttleStatusRecord, compute_availability

# Comma-separated list of allowed origins for local development.
# For production, set this to your deployed frontend's exact origin(s)
# instead of "*" -- see README "CORS" section.
ALLOWED_ORIGIN = os.environ.get("CORS_ALLOWED_ORIGIN", "*")

# Reference coordinates, returned alongside shuttle status so the frontend
# map can plot Campus/Hostel markers without hardcoding them separately.
# Keep these in sync with the telemetry processor's env vars / template.yaml.
CAMPUS_LATITUDE = float(os.environ.get("CAMPUS_LATITUDE", "12.9716"))
CAMPUS_LONGITUDE = float(os.environ.get("CAMPUS_LONGITUDE", "77.5946"))
HOSTEL_LATITUDE = float(os.environ.get("HOSTEL_LATITUDE", "12.9352"))
HOSTEL_LONGITUDE = float(os.environ.get("HOSTEL_LONGITUDE", "77.6146"))


def _cors_headers() -> dict[str, str]:
    return {
        "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
        "Access-Control-Allow-Methods": "GET,OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
        "Content-Type": "application/json",
    }


def _response(status_code: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": _cors_headers(),
        "body": json.dumps(body),
    }


def get_shuttle_status(shuttle_id: str) -> dict[str, Any]:
    """Core business logic, kept separate from the handler for easy testing."""
    item = dynamo.get_shuttle_item(shuttle_id)

    if not item:
        return {
            "_not_found": True,
            "shuttleId": shuttle_id,
            "message": f"No data has ever been received for shuttle '{shuttle_id}'.",
        }

    record = ShuttleStatusRecord.from_item(item)
    availability, seconds_ago, message = compute_availability(record.last_seen_at)

    return {
        "shuttleId": record.shuttle_id,
        "availability": availability,
        "direction": record.direction if availability != "Status unknown" else "Direction unknown",
        "latitude": record.last_latitude,
        "longitude": record.last_longitude,
        "lastUpdatedAt": record.last_seen_at,
        "lastUpdatedSecondsAgo": seconds_ago,
        "message": message,
        "referencePoints": {
            "campus": {"latitude": CAMPUS_LATITUDE, "longitude": CAMPUS_LONGITUDE},
            "hostel": {"latitude": HOSTEL_LATITUDE, "longitude": HOSTEL_LONGITUDE},
        },
    }


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    try:
        # API Gateway HTTP API (payload format 2.0) path parameters
        path_params = event.get("pathParameters") or {}
        shuttle_id = path_params.get("shuttleId")

        http_method = (
            event.get("requestContext", {}).get("http", {}).get("method")
            or event.get("httpMethod")
        )
        if http_method == "OPTIONS":
            return {"statusCode": 204, "headers": _cors_headers(), "body": ""}

        if not shuttle_id:
            log_event("error", "status_api_missing_shuttle_id")
            return _response(400, {"error": "missing_shuttle_id"})

        result = get_shuttle_status(shuttle_id)

        if result.get("_not_found"):
            log_event("info", "status_api_shuttle_not_found", shuttleId=shuttle_id)
            return _response(
                404,
                {
                    "shuttleId": shuttle_id,
                    "error": "shuttle_not_found",
                    "message": result["message"],
                },
            )

        log_event(
            "info",
            "status_api_success",
            shuttleId=shuttle_id,
            availability=result["availability"],
        )
        return _response(200, result)

    except Exception as exc:  # noqa: BLE001 - top-level safety net for a Lambda
        log_event("error", "status_api_failed", reason=str(exc))
        return _response(500, {"error": "internal_error"})
