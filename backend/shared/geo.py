"""
Geo utilities for the Campus Shuttle Live Availability System.

These are pure, dependency-free functions so they are trivial to unit test
and safe to import from both Lambda functions.
"""

from __future__ import annotations

import math
from typing import Optional

EARTH_RADIUS_METERS = 6_371_000.0

# Minimum change in distance (meters) between two consecutive GPS fixes
# required before we trust a direction inference. Below this, GPS noise
# could easily flip the sign, so we report "Direction unknown" instead.
MIN_MOVEMENT_METERS = 5.0


def haversine_distance_meters(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> float:
    """Great-circle distance between two lat/lon points, in meters."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return EARTH_RADIUS_METERS * c


def is_valid_coordinate(latitude: float, longitude: float) -> bool:
    """Basic sanity check for GPS coordinate values."""
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError):
        return False
    if math.isnan(lat) or math.isnan(lon):
        return False
    return -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0


def infer_direction(
    prev_lat: Optional[float],
    prev_lon: Optional[float],
    curr_lat: float,
    curr_lon: float,
    campus_lat: float,
    campus_lon: float,
    hostel_lat: float,
    hostel_lon: float,
    min_movement_meters: float = MIN_MOVEMENT_METERS,
) -> str:
    """
    Infer travel direction by comparing the shuttle's distance to the
    campus and hostel reference points before and after the latest fix.

    Returns one of: "Towards Campus", "Towards Hostel", "Direction unknown".
    """
    if prev_lat is None or prev_lon is None:
        return "Direction unknown"

    prev_to_campus = haversine_distance_meters(prev_lat, prev_lon, campus_lat, campus_lon)
    curr_to_campus = haversine_distance_meters(curr_lat, curr_lon, campus_lat, campus_lon)

    prev_to_hostel = haversine_distance_meters(prev_lat, prev_lon, hostel_lat, hostel_lon)
    curr_to_hostel = haversine_distance_meters(curr_lat, curr_lon, hostel_lat, hostel_lon)

    campus_delta = prev_to_campus - curr_to_campus  # positive => getting closer to campus
    hostel_delta = prev_to_hostel - curr_to_hostel  # positive => getting closer to hostel

    # Overall movement between the two fixes, used as a noise floor.
    movement = haversine_distance_meters(prev_lat, prev_lon, curr_lat, curr_lon)
    if movement < min_movement_meters:
        return "Direction unknown"

    if campus_delta > hostel_delta and campus_delta > 0:
        return "Towards Campus"
    if hostel_delta > campus_delta and hostel_delta > 0:
        return "Towards Hostel"

    return "Direction unknown"
