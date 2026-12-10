import logging

_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def setup_logging(level_name: str) -> None:
    raw = level_name.strip().upper() if level_name and level_name.strip() else "INFO"
    level = getattr(logging, raw, None)
    logger = logging.getLogger("taskflow")
    if not isinstance(level, int):
        _configure(logger, logging.INFO)
        logger.warning("unknown LOG_LEVEL %r, using INFO", level_name)
        return
    _configure(logger, level)
    logger.info("logging configured at %s", raw)


def _configure(logger: logging.Logger, level: int) -> None:
    logger.setLevel(level)
    logger.propagate = True
    if logger.handlers:
        return
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(_FORMAT))
    logger.addHandler(handler)
