
# logging.py

import logging
from logging.handlers import RotatingFileHandler

from config.paths import LOG_DIR
from config.settings import settings


def setup_logging():

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    log_file = LOG_DIR / "regulatoryrag.log"

    logger = logging.getLogger()

    logger.setLevel(
        getattr(logging, settings.logging.level.upper())
    )

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | "
        "%(name)s | %(message)s"
    )

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )

    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger