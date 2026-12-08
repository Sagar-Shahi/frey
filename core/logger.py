"""Central logging. Never log chat text or keys."""
import logging
from logging.handlers import RotatingFileHandler


def setup(path):
    path.parent.mkdir(exist_ok=True)
    handler = RotatingFileHandler(path, maxBytes=500_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logger = logging.getLogger("frey")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    return logger
