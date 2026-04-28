"""
Logging configuration for the auth service.

Call ``configure_logging()`` once at application startup (in ``main.py``
lifespan) before any other code runs so that all loggers inherit the
correct level and format.
"""

import logging
import sys

from app.core.config import settings

# Log format used for all handlers.
_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%dT%H:%M:%S"


def configure_logging() -> None:
    """Configure the root logger with a consistent format and level.

    Level is driven by ``settings.LOG_LEVEL`` so it can be overridden per
    environment via .env without touching code.  Third-party libraries that
    are excessively verbose (e.g. ``asyncio``) are quieted to WARNING.
    """
    level = logging.getLevelName(settings.LOG_LEVEL.upper())

    logging.basicConfig(
        level=level,
        format=_LOG_FORMAT,
        datefmt=_DATE_FORMAT,
        stream=sys.stdout,
    )

    # Silence noisy third-party loggers — SQL queries are suppressed here;
    # set these to logging.INFO temporarily if you need to debug queries.
    for noisy in ("asyncio", "sqlalchemy.engine", "sqlalchemy.pool", "uvicorn.access"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    logging.getLogger(__name__).debug("Logging configured (level=%s)", settings.LOG_LEVEL)
