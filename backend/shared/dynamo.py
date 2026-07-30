"""
Thin DynamoDB access layer for the ShuttleStatus table.

Kept separate from Lambda handlers so business logic can be unit tested
without needing a real (or mocked) boto3 client for every test.
"""

from __future__ import annotations

import os
from typing import Any, Optional

_TABLE_NAME_ENV = "SHUTTLE_STATUS_TABLE"


def get_table_name() -> str:
    table_name = os.environ.get(_TABLE_NAME_ENV)
    if not table_name:
        raise RuntimeError(
            f"Environment variable {_TABLE_NAME_ENV} is not set. "
            "This should be injected by the SAM template."
        )
    return table_name


def get_table():
    # Imported lazily so pure business-logic unit tests can run (with
    # dynamo.get_shuttle_item / put_shuttle_item mocked) without requiring
    # boto3 to be installed at all -- it's provided by the Lambda runtime.
    import boto3

    dynamodb = boto3.resource("dynamodb")
    return dynamodb.Table(get_table_name())


def get_shuttle_item(shuttle_id: str) -> Optional[dict[str, Any]]:
    table = get_table()
    response = table.get_item(Key={"shuttleId": shuttle_id})
    return response.get("Item")


def put_shuttle_item(item: dict[str, Any]) -> None:
    table = get_table()
    table.put_item(Item=item)
