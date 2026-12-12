"""Structured JSON logging for the whole service."""

import logging
import sys

from pythonjsonlogger.json import JsonFormatter

HANDLER_NAME = "due_soon_json"


def configure_logging(level: str = "INFO") -> None:
    root = logging.getLogger()

    # Replace only our own handler, so calling this twice never duplicates log lines
    for existing in list(root.handlers):
        if existing.get_name() == HANDLER_NAME:
            root.removeHandler(existing)

    handler = logging.StreamHandler(sys.stdout)
    handler.set_name(HANDLER_NAME)
    handler.setFormatter(
        JsonFormatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s",
            rename_fields={"asctime": "time", "levelname": "level", "name": "logger"},
        )
    )
    root.addHandler(handler)
    root.setLevel(level.upper())

    # Send uvicorn's own logs through the same JSON handler
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.propagate = True
