import logging
import sys
from typing import Any

import structlog

APP_LOGGER_NAME = "app"
SENSITIVE_KEYS = frozenset({"password", "token", "api_key", "authorization", "secret"})
REDACTED = "***"


class _StdoutHandler(logging.StreamHandler):
    """Writes to the current sys.stdout so output capture keeps working."""

    def __init__(self) -> None:
        super().__init__(sys.stdout)

    @property
    def stream(self):  # type: ignore[override]
        return sys.stdout

    @stream.setter
    def stream(self, value) -> None:
        pass


def redact_sensitive(
    logger: Any, method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    """Last-resort masking of exact top-level sensitive keys (case-insensitive)."""
    for key in event_dict:
        if key.lower() in SENSITIVE_KEYS:
            event_dict[key] = REDACTED
    return event_dict


_SHARED_PROCESSORS: list[Any] = [
    structlog.contextvars.merge_contextvars,
    structlog.stdlib.add_logger_name,
    structlog.processors.add_log_level,
    structlog.processors.TimeStamper(fmt="iso", utc=True),
    redact_sensitive,
]

_configured = False


def configure_logging(level: int = logging.INFO) -> None:
    """Configure standard logging and structlog once; later calls only set the level."""
    global _configured
    app_logger = logging.getLogger(APP_LOGGER_NAME)
    app_logger.setLevel(level)
    if _configured:
        return

    handler = _StdoutHandler()
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            processors=[
                structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                structlog.processors.JSONRenderer(),
            ],
        )
    )
    app_logger.addHandler(handler)
    # Uvicorn's own handlers stay untouched; app events are not sent to the root logger.
    app_logger.propagate = False

    structlog.configure(
        processors=[
            *_SHARED_PROCESSORS,
            structlog.processors.format_exc_info,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=False,
    )
    _configured = True
