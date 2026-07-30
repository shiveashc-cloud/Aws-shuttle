import json
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from status_api.app import get_shuttle_status, lambda_handler
from shared.models import to_iso8601


def _api_gateway_event(shuttle_id: str, method: str = "GET") -> dict:
    return {
        "requestContext": {"http": {"method": method}},
        "pathParameters": {"shuttleId": shuttle_id},
    }


@patch("status_api.app.dynamo.get_shuttle_item", return_value=None)
def test_get_shuttle_status_returns_not_found_marker_when_missing(mock_get):
    result = get_shuttle_status("shuttle-z")
    assert result["_not_found"] is True


@patch("status_api.app.dynamo.get_shuttle_item")
def test_get_shuttle_status_available_when_recent(mock_get):
    now = datetime.now(timezone.utc)
    mock_get.return_value = {
        "shuttleId": "shuttle-a",
        "lastLatitude": 12.9716,
        "lastLongitude": 77.5946,
        "lastSeenAt": to_iso8601(now - timedelta(seconds=10)),
        "direction": "Towards Campus",
        "telemetryStatus": "ok",
        "updatedAt": to_iso8601(now),
    }

    result = get_shuttle_status("shuttle-a")

    assert result["availability"] == "Available"
    assert result["direction"] == "Towards Campus"
    assert result["lastUpdatedSecondsAgo"] < 15


@patch("status_api.app.dynamo.get_shuttle_item")
def test_get_shuttle_status_unavailable_after_threshold_even_without_new_event(mock_get):
    now = datetime.now(timezone.utc)
    mock_get.return_value = {
        "shuttleId": "shuttle-a",
        "lastLatitude": 12.9716,
        "lastLongitude": 77.5946,
        "lastSeenAt": to_iso8601(now - timedelta(seconds=200)),
        "direction": "Towards Campus",
        "telemetryStatus": "ok",
        "updatedAt": to_iso8601(now - timedelta(seconds=200)),
    }

    result = get_shuttle_status("shuttle-a")

    assert result["availability"] == "Unavailable"


@patch("status_api.app.dynamo.get_shuttle_item", return_value=None)
def test_lambda_handler_returns_404_for_unknown_shuttle(mock_get):
    response = lambda_handler(_api_gateway_event("does-not-exist"), None)
    assert response["statusCode"] == 404
    body = json.loads(response["body"])
    assert body["error"] == "shuttle_not_found"


def test_lambda_handler_returns_400_when_shuttle_id_missing():
    event = {"requestContext": {"http": {"method": "GET"}}, "pathParameters": None}
    response = lambda_handler(event, None)
    assert response["statusCode"] == 400


def test_lambda_handler_handles_options_preflight():
    response = lambda_handler(_api_gateway_event("shuttle-a", method="OPTIONS"), None)
    assert response["statusCode"] == 204
    assert "Access-Control-Allow-Origin" in response["headers"]


@patch("status_api.app.dynamo.get_shuttle_item")
def test_lambda_handler_success_response_shape(mock_get):
    now = datetime.now(timezone.utc)
    mock_get.return_value = {
        "shuttleId": "shuttle-a",
        "lastLatitude": 12.9716,
        "lastLongitude": 77.5946,
        "lastSeenAt": to_iso8601(now - timedelta(seconds=5)),
        "direction": "Towards Hostel",
        "telemetryStatus": "ok",
        "updatedAt": to_iso8601(now),
    }

    response = lambda_handler(_api_gateway_event("shuttle-a"), None)
    body = json.loads(response["body"])

    assert response["statusCode"] == 200
    assert set(body.keys()) == {
        "shuttleId",
        "availability",
        "direction",
        "latitude",
        "longitude",
        "lastUpdatedAt",
        "lastUpdatedSecondsAgo",
        "message",
        "referencePoints",
    }
    assert set(body["referencePoints"].keys()) == {"campus", "hostel"}
    assert body["latitude"] == 12.9716
    assert body["longitude"] == 77.5946
