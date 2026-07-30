"""
Minimal structured logging helper.

Emits single-line JSON log records so CloudWatch Logs Insights can query
them easily. Never logs secrets (certificates, keys, credentials) -- only
telemetry-relevant fields.
"""

from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def log_event(level: str, event: str, **fields: Any) -> None:
    """Log a single structured JSON line.

    Example: log_event("info", "telemetry_received", shuttleId="shuttle-a")
    """
    record = {"event": event, **fields}
    message = json.dumps(record, default=str)

    level = level.lower()
    if level == "error":
        logger.error(message)
    elif level == "warning":
        logger.warning(message)
    else:
        logger.info(message)
