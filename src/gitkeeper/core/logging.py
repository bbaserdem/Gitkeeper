import logging
from pathlib import Path

from .paths import default_log_path


class Verbosity:
    QUIET = 0
    NORMAL = 1
    VERBOSE = 2


def setup_logging(verbosity: int) -> None:
    level = logging.INFO
    if verbosity <= Verbosity.QUIET:
        level = logging.WARNING
    elif verbosity >= Verbosity.VERBOSE:
        level = logging.DEBUG

    logger = logging.getLogger()
    if logger.handlers:
        return

    logger.setLevel(level)

    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    console.setLevel(level)
    logger.addHandler(console)

    log_path = default_log_path()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(log_path)
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)
    logger.addHandler(file_handler)
