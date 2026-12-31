"""Log JSON mínimo, sem corpo de requisição ou valores secretos."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any

from .request_context import current_request_id


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": current_request_id() or None,
        }
        for key in ("error_type", "path"):
            value = getattr(record, key, None)
            if isinstance(value, str):
                payload[key] = value
        if record.exc_info and record.exc_info[0] is not None:
            payload["exception_type"] = record.exc_info[0].__name__
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
