"""Chooses the cloud or local model from the settings."""
import config
from core import settings
from core.brain import Brain


def build_brain():
    cloud = settings.load(config.SETTINGS_PATH)
    if not cloud:
        return Brain(config.OLLAMA_URL, config.MODEL, config.SYSTEM_PROMPT)
    key = settings.api_key()
    if not key:
        raise SystemExit("No API key found. Run: python main.py --setup")
    model = config.CLOUD_MODEL or cloud["model"]
    return Brain(cloud["api_url"], model, config.SYSTEM_PROMPT, api_key=key)
