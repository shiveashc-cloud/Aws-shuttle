from unittest.mock import patch

import pytest

from telemetry_processor.app import InvalidTelemetryError, process_telemetry, validate_payload

VALID_PAYLOAD = {
    "shuttleId": "shuttle-a",
    "latitude": 12.9716,
    "longitude": 77.5946,
    "timestamp": "2026-07-28T10:30:00Z",
}


def test_validate_payload_accepts_valid_message():
    shuttle_id, lat, lon, ts = validate_payload(VALID_PAYLOAD)
    assert shuttle_id == "shuttle-a"
    assert lat == 12.9716
    assert lon == 77.5946
    assert ts == "2026-07-28T10:30:00Z"


@pytest.mark.parametrize(
    "field",
    ["shuttleId", "latitude", "longitude", "timestamp"],
)
def test_validate_payload_rejects_missing_field(field):
    payload = dict(VALID_PAYLOAD)
    del payload[field]
    with pytest.raises(InvalidTelemetryError):
        validate_payload(payload)


def test_validate_payload_rejects_out_of_range_latitude():
    payload = dict(VALID_PAYLOAD, latitude=999)
    with pytest.raises(InvalidTelemetryError):
        validate_payload(payload)


def test_validate_payload_rejects_non_numeric_longitude():
    payload = dict(VALID_PAYLOAD, longitude="not-a-number")
    with pytest.raises(InvalidTelemetryError):
        validate_payload(payload)


def test_validate_payload_rejects_empty_shuttle_id():
    payload = dict(VALID_PAYLOAD, shuttleId="   ")
    with pytest.raises(InvalidTelemetryError):
        validate_payload(payload)


@patch("telemetry_processor.app.dynamo.put_shuttle_item")
@patch("telemetry_processor.app.dynamo.get_shuttle_item", return_value=None)
def test_process_telemetry_first_ever_fix_has_unknown_direction(mock_get, mock_put):
    record = process_telemetry(VALID_PAYLOAD)

    assert record.shuttle_id == "shuttle-a"
    assert record.direction == "Direction unknown"
    mock_put.assert_called_once()


@patch("telemetry_processor.app.dynamo.put_shuttle_item")
@patch("telemetry_processor.app.dynamo.get_shuttle_item")
def test_process_telemetry_derives_direction_towards_campus(mock_get, mock_put):
    # Prior fix was near the hostel; new fix moves toward campus.
    mock_get.return_value = {
        "shuttleId": "shuttle-a",
        "lastLatitude": 12.9352,
        "lastLongitude": 77.6146,
        "lastSeenAt": "2026-07-28T10:29:50Z",
        "direction": "Direction unknown",
        "telemetryStatus": "ok",
        "updatedAt": "2026-07-28T10:29:50Z",
    }
    payload = dict(VALID_PAYLOAD, latitude=12.9500, longitude=77.6000)

    record = process_telemetry(payload)

    assert record.direction == "Towards Campus"
    mock_put.assert_called_once()
