import math

from shared.geo import haversine_distance_meters, infer_direction, is_valid_coordinate

CAMPUS = (12.9716, 77.5946)
HOSTEL = (12.9352, 77.6146)


def test_haversine_zero_distance():
    assert haversine_distance_meters(*CAMPUS, *CAMPUS) == 0


def test_haversine_known_distance_is_positive_and_symmetric():
    d1 = haversine_distance_meters(*CAMPUS, *HOSTEL)
    d2 = haversine_distance_meters(*HOSTEL, *CAMPUS)
    assert d1 > 0
    assert math.isclose(d1, d2, rel_tol=1e-9)


def test_is_valid_coordinate_accepts_valid():
    assert is_valid_coordinate(12.9716, 77.5946) is True
    assert is_valid_coordinate(-90, -180) is True
    assert is_valid_coordinate(90, 180) is True


def test_is_valid_coordinate_rejects_out_of_range():
    assert is_valid_coordinate(91, 0) is False
    assert is_valid_coordinate(0, 181) is False
    assert is_valid_coordinate(-91, 0) is False


def test_is_valid_coordinate_rejects_non_numeric():
    assert is_valid_coordinate("abc", 0) is False
    assert is_valid_coordinate(None, 0) is False


def test_infer_direction_unknown_with_no_prior_fix():
    result = infer_direction(
        None, None, *HOSTEL, *CAMPUS, *HOSTEL
    )
    assert result == "Direction unknown"


def test_infer_direction_towards_campus():
    # Start near hostel, move toward campus.
    prev_lat, prev_lon = HOSTEL
    curr_lat = HOSTEL[0] + (CAMPUS[0] - HOSTEL[0]) * 0.1
    curr_lon = HOSTEL[1] + (CAMPUS[1] - HOSTEL[1]) * 0.1

    result = infer_direction(
        prev_lat, prev_lon, curr_lat, curr_lon, *CAMPUS, *HOSTEL
    )
    assert result == "Towards Campus"


def test_infer_direction_towards_hostel():
    prev_lat, prev_lon = CAMPUS
    curr_lat = CAMPUS[0] + (HOSTEL[0] - CAMPUS[0]) * 0.1
    curr_lon = CAMPUS[1] + (HOSTEL[1] - CAMPUS[1]) * 0.1

    result = infer_direction(
        prev_lat, prev_lon, curr_lat, curr_lon, *CAMPUS, *HOSTEL
    )
    assert result == "Towards Hostel"


def test_infer_direction_unknown_when_movement_too_small():
    prev_lat, prev_lon = CAMPUS
    # Tiny nudge, far below the noise floor.
    curr_lat, curr_lon = CAMPUS[0] + 0.0000001, CAMPUS[1]

    result = infer_direction(
        prev_lat, prev_lon, curr_lat, curr_lon, *CAMPUS, *HOSTEL
    )
    assert result == "Direction unknown"
