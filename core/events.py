"""Small publish/subscribe hub so modules do not call each other directly."""
import logging
from collections import defaultdict

logger = logging.getLogger("frey.events")


class Events:
    def __init__(self):
        self._handlers = defaultdict(list)

    def subscribe(self, name, handler):
        self._handlers[name].append(handler)

    def publish(self, name, data=None):
        for handler in list(self._handlers.get(name, ())):
            try:
                handler(data)
            except Exception as error:  # one bad listener must not stop the rest
                logger.error("%s handler failed: %s", name, type(error).__name__)
