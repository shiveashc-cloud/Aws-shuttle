#!/usr/bin/env python3
"""
Local mock API server.

THIS IS A SIMULATION ONLY -- it does not use AWS API Gateway, AWS Lambda,
or DynamoDB. It serves the same JSON contract as the real status API
(GET /shuttles/{shuttleId}/status) so the React frontend can be developed
and demonstrated entirely offline.

Run it, then point the frontend's VITE_API_BASE_URL at
http://localhost:8000 (see frontend/.env.example).

    python simulator/mock_api_server.py

The dev/demo panel in the frontend calls the extra endpoint
POST /mock/seed with a body like {"state": "available-towards-campus"}
to instantly switch the mock shuttle into one of the three demo states.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

from mock_mode import (
    CAMPUS_LATITUDE,
    CAMPUS_LONGITUDE,
    HOSTEL_LATITUDE,
    HOSTEL_LONGITUDE,
    MOCK_STATE_PATH,
    seed_state,
)

HOST = "localhost"
PORT = 8000

SEED_PRESETS = {
    "available-towards-campus": ("Available", "Towards Campus", 5),
    "available-towards-hostel": ("Available", "Towards Hostel", 5),
    "unavailable": ("Unavailable", "Direction unknown", 300),
    "unknown": ("Status unknown", "Direction unknown", 0),
}


def _read_state() -> dict:
    if not MOCK_STATE_PATH.exists():
        return {
            "shuttleId": "shuttle-a",
            "availability": "Status unknown",
            "direction": "Direction unknown",
            "lastUpdatedAt": None,
            "message": "No GPS data has been received yet for this shuttle",
            "_simulation": True,
            "_note": "No mock state has been seeded yet.",
        }
    return json.loads(MOCK_STATE_PATH.read_text())


def _compute_seconds_ago(last_updated_at: str | None) -> int | None:
    if not last_updated_at:
        return None
    dt = datetime.strptime(last_updated_at, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc
    )
    return max(int((datetime.now(timezone.utc) - dt).total_seconds()), 0)


class MockHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):  # noqa: N802 - required BaseHTTPRequestHandler name
        self._send_json(204, {})

    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path.startswith("/shuttles/") and parsed.path.endswith("/status"):
            shuttle_id = parsed.path.split("/")[2]
            state = _read_state()

            if shuttle_id != state.get("shuttleId", "shuttle-a"):
                self._send_json(
                    404,
                    {
                        "shuttleId": shuttle_id,
                        "error": "shuttle_not_found",
                        "message": f"No mock data for shuttle '{shuttle_id}'.",
                    },
                )
                return

            # Recompute availability dynamically based on elapsed time,
            # mirroring the real Lambda's request-time calculation.
            seconds_ago = _compute_seconds_ago(state.get("lastUpdatedAt"))
            availability = state.get("availability", "Status unknown")
            if seconds_ago is not None and availability != "Status unknown":
                availability = "Available" if seconds_ago < 120 else "Unavailable"

            response = {
                "shuttleId": state.get("shuttleId", "shuttle-a"),
                "availability": availability,
                "direction": state.get("direction", "Direction unknown"),
                "latitude": state.get("latitude"),
                "longitude": state.get("longitude"),
                "lastUpdatedAt": state.get("lastUpdatedAt"),
                "lastUpdatedSecondsAgo": seconds_ago,
                "message": state.get("message", ""),
                "referencePoints": {
                    "campus": {"latitude": CAMPUS_LATITUDE, "longitude": CAMPUS_LONGITUDE},
                    "hostel": {"latitude": HOSTEL_LATITUDE, "longitude": HOSTEL_LONGITUDE},
                },
                "_simulation": True,
                "_note": "Served by the LOCAL MOCK API server, not real AWS infrastructure.",
            }
            self._send_json(200, response)
            return

        self._send_json(404, {"error": "not_found"})

    def do_POST(self):  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/mock/seed":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length) or b"{}")
            preset_key = body.get("state")
            preset = SEED_PRESETS.get(preset_key)

            if not preset:
                self._send_json(
                    400,
                    {
                        "error": "unknown_state",
                        "validStates": list(SEED_PRESETS.keys()),
                    },
                )
                return

            availability, direction, seconds_ago = preset
            seed_state(availability=availability, direction=direction, seconds_ago=seconds_ago)
            self._send_json(200, {"seeded": preset_key})
            return

        self._send_json(404, {"error": "not_found"})

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        print(f"[mock-api] {self.address_string()} - {format % args}")


def main() -> None:
    print("=== LOCAL MOCK API SERVER (SIMULATION ONLY, NO AWS) ===")
    print(f"Serving GET /shuttles/{{shuttleId}}/status on http://{HOST}:{PORT}")
    print("Seed demo states with POST /mock/seed { \"state\": \"...\" }")
    print(f"Valid states: {list(SEED_PRESETS.keys())}")
    server = HTTPServer((HOST, PORT), MockHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping mock API server.")
        server.server_close()


if __name__ == "__main__":
    main()
