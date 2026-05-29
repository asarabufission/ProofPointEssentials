import logging
import os
from pathlib import Path
import structlog

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)


_VALID_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})


def setup_logging(log_level: str = "INFO") -> None:
    safe_level = log_level.upper() if log_level.upper() in _VALID_LOG_LEVELS else "INFO"
    numeric_level = getattr(logging, safe_level)

    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(LOG_DIR / "app.log", encoding="utf-8")
        ],
    )

    structlog.configure(
        wrapper_class=structlog.make_filtering_bound_logger(numeric_level),
        logger_factory=structlog.stdlib.LoggerFactory(),
    )


logger = structlog.get_logger()