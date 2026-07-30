#!/usr/bin/env python3
"""
GPS tracker simulator for Shuttle A.

Simulates the physical GPS tracker installed on the shuttle. Publishes
location telemetry to AWS IoT Core over MQTT (mutual TLS), OR runs in a
local mock mode that requires no AWS credentials at all.

Usage examples:

    # Real AWS IoT Core mode (reads connection details from .env)
    python gps_simulator.py --mode towards-campus

    python gps_simulator.py --mode towards-hostel --interval 10

    # Stop publishing to demonstrate the shuttle becoming "Unavailable"
    # after 120 seconds -- just Ctrl+C, or use --pause to publish a few
    # messages and then idle without exiting:
    python gps_simulator.py --mode towards-campus --pause 30

    # Local mock mode -- no AWS credentials needed, writes to a local
    # mock status file consumed by the frontend's mock API. THIS IS A
    # SIMULATION ONLY and never touches AWS.
    python gps_simulator.py --mock --mode towards-campus

See simulator/mock_mode.py for the mock implementation and
simulator/.env.example for the required AWS IoT connection variables.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    # python-dotenv is a convenience only; .env can also be exported
    # manually into the shell environment.
    pass

SHUTTLE_ID = "shuttle-a"

# Reference coordinates -- keep in sync with template.yaml parameters /
# telemetry_processor environment variables so direction inference matches
# what the backend expects. Configurable via environment variables.
CAMPUS_LATITUDE = float(os.environ.get("CAMPUS_LATITUDE", "12.9716"))
CAMPUS_LONGITUDE = float(os.environ.get("CAMPUS_LONGITUDE", "77.5946"))
HOSTEL_LATITUDE = float(os.environ.get("HOSTEL_LATITUDE", "12.9352"))
HOSTEL_LONGITUDE = float(os.environ.get("HOSTEL_LONGITUDE", "77.6146"))

DEFAULT_INTERVAL_SECONDS = 10
DEFAULT_STEP_COUNT = 12  # number of GPS fixes to interpolate along the route


def interpolate_route(mode: str, step_count: int = DEFAULT_STEP_COUNT):
    """Yield (lat, lon) points moving from one reference point to the other."""
    if mode == "towards-campus":
        start = (HOSTEL_LATITUDE, HOSTEL_LONGITUDE)
        end = (CAMPUS_LATITUDE, CAMPUS_LONGITUDE)
    elif mode == "towards-hostel":
        start = (CAMPUS_LATITUDE, CAMPUS_LONGITUDE)
        end = (HOSTEL_LATITUDE, HOSTEL_LONGITUDE)
    else:
        raise ValueError(f"Unknown mode: {mode}")

    lat0, lon0 = start
    lat1, lon1 = end
    for step in range(step_count + 1):
        fraction = step / step_count
        lat = lat0 + (lat1 - lat0) * fraction
        lon = lon0 + (lon1 - lon0) * fraction
        yield lat, lon


def build_message(latitude: float, longitude: float) -> dict:
    return {
        "shuttleId": SHUTTLE_ID,
        "latitude": round(latitude, 6),
        "longitude": round(longitude, 6),
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def print_event(message: dict, destination: str) -> None:
    print(f"[{message['timestamp']}] -> {destination} :: {json.dumps(message)}")


# ---------------------------------------------------------------------------
# Real AWS IoT Core publishing (mutual TLS via AWS IoT Device SDK)
# ---------------------------------------------------------------------------

def load_iot_connection_config() -> dict:
    """
    Read AWS IoT connection details ONLY from environment variables / a
    local .env file (never hardcoded, never committed to Git).
    """
    required_vars = [
        "IOT_ENDPOINT",
        "IOT_CERT_PATH",
        "IOT_PRIVATE_KEY_PATH",
        "IOT_CA_CERT_PATH",
    ]
    missing = [v for v in required_vars if not os.environ.get(v)]
    if missing:
        raise RuntimeError(
            "Missing required environment variables for AWS IoT mode: "
            f"{missing}. Copy simulator/.env.example to simulator/.env and "
            "fill in your values, or pass --mock to run without AWS."
        )

    config = {
        "endpoint": os.environ["IOT_ENDPOINT"],
        "cert_path": os.environ["IOT_CERT_PATH"],
        "key_path": os.environ["IOT_PRIVATE_KEY_PATH"],
        "ca_path": os.environ["IOT_CA_CERT_PATH"],
        "client_id": os.environ.get("IOT_CLIENT_ID", f"{SHUTTLE_ID}-simulator"),
    }

    for path_key in ("cert_path", "key_path", "ca_path"):
        if not Path(config[path_key]).exists():
            raise RuntimeError(
                f"Certificate file not found: {config[path_key]} "
                f"(from {path_key}). Check your .env paths."
            )

    return config


def publish_to_iot_core(topic: str, message: dict, connection) -> None:
    """Publish a single message using the AWS IoT Device SDK v2 connection."""
    payload = json.dumps(message)
    publish_future, _ = connection.publish(
        topic=topic,
        payload=payload,
        qos=1,  # AT_LEAST_ONCE -- imported lazily, see build_iot_connection()
    )
    publish_future.result(timeout=10)


def build_iot_connection(config: dict):
    """
    Build an MQTT connection to AWS IoT Core using the AWS IoT Device SDK
    v2 for Python (`awsiotsdk`). Imported lazily so the script can still run
    in --mock mode on machines that haven't installed this dependency.
    """
    try:
        from awscrt import io, mqtt
        from awsiot import mqtt_connection_builder
    except ImportError as exc:
        raise RuntimeError(
            "The 'awsiotsdk' package is required for real AWS IoT mode. "
            "Install it with: pip install -r simulator/requirements.txt"
        ) from exc

    event_loop_group = io.EventLoopGroup(1)
    host_resolver = io.DefaultHostResolver(event_loop_group)
    client_bootstrap = io.ClientBootstrap(event_loop_group, host_resolver)

    mqtt_connection = mqtt_connection_builder.mtls_from_path(
        endpoint=config["endpoint"],
        cert_filepath=config["cert_path"],
        pri_key_filepath=config["key_path"],
        ca_filepath=config["ca_path"],
        client_bootstrap=client_bootstrap,
        client_id=config["client_id"],
        clean_session=False,
        keep_alive_secs=30,
    )

    connect_future = mqtt_connection.connect()
    connect_future.result(timeout=10)
    return mqtt_connection


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def run(
    mode: str,
    interval: float,
    pause: Optional[float],
    mock: bool,
    max_messages: Optional[int],
) -> None:
    topic = f"shuttle/{SHUTTLE_ID}/location"

    mqtt_connection = None
    mock_writer = None

    if mock:
        from mock_mode import MockStatusWriter

        mock_writer = MockStatusWriter()
        print("=== RUNNING IN LOCAL MOCK MODE (SIMULATION ONLY, NO AWS) ===")
    else:
        config = load_iot_connection_config()
        print(f"Connecting to AWS IoT Core endpoint {config['endpoint']} ...")
        mqtt_connection = build_iot_connection(config)
        print(f"Connected. Publishing to topic '{topic}'.")

    sent_count = 0
    try:
        while True:
            for lat, lon in interpolate_route(mode):
                message = build_message(lat, lon)

                if mock_writer is not None:
                    mock_writer.write(message, mode=mode)
                    print_event(message, destination=f"local mock ({mode})")
                else:
                    publish_to_iot_core(topic, message, mqtt_connection)
                    print_event(message, destination=f"AWS IoT Core topic '{topic}'")

                sent_count += 1
                if max_messages is not None and sent_count >= max_messages:
                    print(f"Reached max_messages={max_messages}, stopping.")
                    return

                time.sleep(interval)

            if pause:
                print(
                    f"Route complete. Pausing for {pause}s "
                    "(no telemetry sent -- watch the shuttle become Unavailable "
                    "after 120s of silence)."
                )
                time.sleep(pause)
    except KeyboardInterrupt:
        print("\nStopped by user (Ctrl+C). No further telemetry will be sent.")


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Campus shuttle GPS tracker simulator")
    parser.add_argument(
        "--mode",
        choices=["towards-campus", "towards-hostel"],
        required=True,
        help="Direction of simulated travel",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=DEFAULT_INTERVAL_SECONDS,
        help=f"Seconds between published messages (default: {DEFAULT_INTERVAL_SECONDS})",
    )
    parser.add_argument(
        "--pause",
        type=float,
        default=None,
        help=(
            "Seconds to idle (no publishing) after each full route completes. "
            "Use a value > 120 to demonstrate the shuttle becoming Unavailable."
        ),
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help=(
            "Run in local mock mode: writes to a local mock status file "
            "instead of publishing to AWS IoT Core. No AWS credentials "
            "required. Clearly a simulation, not real device telemetry."
        ),
    )
    parser.add_argument(
        "--max-messages",
        type=int,
        default=None,
        help="Stop automatically after sending this many messages (useful for tests/demos)",
    )
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    try:
        run(
            mode=args.mode,
            interval=args.interval,
            pause=args.pause,
            mock=args.mock,
            max_messages=args.max_messages,
        )
        return 0
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
