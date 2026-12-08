"""Keeps track of modules so they can all be stopped safely."""
import logging

logger = logging.getLogger("frey.registry")


class Registry:
    def __init__(self):
        self._modules = {}

    def register(self, name, module):
        if name in self._modules:
            raise ValueError(f"Module already registered: {name}")
        self._modules[name] = module
        return module

    def get(self, name):
        return self._modules[name]

    def stop_all(self):
        for name, module in reversed(list(self._modules.items())):
            stop = getattr(module, "stop", None)
            if stop is None:
                continue
            try:
                stop()
            except Exception as error:  # keep stopping the others
                logger.error("could not stop %s: %s", name, type(error).__name__)
