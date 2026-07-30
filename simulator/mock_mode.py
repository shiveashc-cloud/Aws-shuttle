"""
Local mock mode for the GPS simulator.

THIS IS A SIMULATION ONLY. It does not talk to AWS IoT Core, AWS Lambda,
or DynamoDB. It writes the shuttle's current mock status to a small local
JSON file, which `simulator/mock_api_server.py` serves over HTTP so the
frontend can be demonstrated without any AWS credentials.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MOCK_STATE_PATH = Path(__file__).parent / "mock_state.json"

MESSAGE_AVAILABLE = "GPS tracker is sending live updates"


class MockStatusWriter:
    """Writes the latest simulated GPS fix + derived status to a local
    JSON file that mock_api_server.py reads from."""

    def __init__(self, path: Path = MOCK_STATE_PATH):
        self.path = path

    def write(self, message: dict[str, Any], mode: str) -> None:
        direction = "Towards Campus" if mode == "towards-campus" else "Towards Hostel"
        state = {
            "shuttleId": message["shuttleId"],
            "availability": "Available",
            "direction": direction,
            "latitude": message["latitude"],
            "longitude": message["longitude"],
            "lastUpdatedAt": message["timestamp"],
            "message": MESSAGE_AVAILABLE,
            "_simulation": True,
            "_note": "This value was written by the LOCAL MOCK simulator, not real AWS telemetry.",
        }
        self.path.write_text(json.dumps(state, indent=2))


# Reference coordinates, kept in sync with the backend defaults, used to
# place the mock shuttle marker somewhere sensible for each demo preset.
CAMPUS_LATITUDE = 12.9716
CAMPUS_LONGITUDE = 77.5946
HOSTEL_LATITUDE = 12.9352
HOSTEL_LONGITUDE = 77.6146

# Midpoint along the route -- used for "Towards Campus"/"Towards Hostel"
# demo presets so the marker sits between the two endpoints, not on top
# of either one.
_MID_LATITUDE = (CAMPUS_LATITUDE + HOSTEL_LATITUDE) / 2
_MID_LONGITUDE = (CAMPUS_LONGITUDE + HOSTEL_LONGITUDE) / 2


def seed_state(
    availability: str,
    direction: str,
    seconds_ago: int = 5,
    path: Path = MOCK_STATE_PATH,
) -> None:
    """Directly seed a specific demo state (used by the dev/demo panel via
    mock_api_server.py) without needing to run the publishing loop."""
    now = datetime.now(timezone.utc)
    last_updated = now.timestamp() - seconds_ago
    last_updated_dt = datetime.fromtimestamp(last_updated, tz=timezone.utc)

    messages = {
        "Available": MESSAGE_AVAILABLE,
        "Unavailable": "GPS tracker has not reported recently",
        "Status unknown": "No GPS data has been received yet for this shuttle",
    }

    state = {
        "shuttleId": "shuttle-a",
        "availability": availability,
        "direction": direction,
        "latitude": _MID_LATITUDE,
        "longitude": _MID_LONGITUDE,
        "lastUpdatedAt": last_updated_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "message": messages.get(availability, MESSAGE_AVAILABLE),
        "_simulation": True,
        "_note": "This value was written by the LOCAL MOCK simulator, not real AWS telemetry.",
    }
    path.write_text(json.dumps(state, indent=2))


if __name__ == "__main__":
    # Quick manual smoke test: seed an "Available, Towards Campus" state.
    seed_state("Available", "Towards Campus")
    print(f"Wrote mock state to {MOCK_STATE_PATH}")
    time.sleep(0)
