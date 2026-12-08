import logging
import sys
from logging.handlers import RotatingFileHandler

import config
from core import settings
from core.api import Api
from core.brain import Brain
from core.conversation import Conversation
from memory.store import Memory
from security.action_log import ActionLog
from voice.listener import Listener
from voice.speaker import Speaker


def build_brain():
    cloud = settings.load(config.SETTINGS_PATH)
    if not cloud:
        return Brain(config.OLLAMA_URL, config.MODEL, config.SYSTEM_PROMPT)
    key = settings.api_key()
    if not key:
        raise SystemExit("No API key found. Run: python main.py --setup")
    return Brain(cloud["api_url"], cloud["model"], config.SYSTEM_PROMPT, api_key=key)


def main():
    if "--check" in sys.argv:
        from core import check
        sys.exit(0 if check.run() else 1)
    if "--setup" in sys.argv:
        settings.setup(config.SETTINGS_PATH)
        return
    import webview

    config.LOG_PATH.parent.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[RotatingFileHandler(config.LOG_PATH, maxBytes=500_000, backupCount=3,
                                      encoding="utf-8")],
    )
    logging.getLogger("frey").info("starting")
    config.DB_PATH.parent.mkdir(exist_ok=True)
    api = Api(
        build_brain(),
        Conversation(config.DB_PATH),
        Listener(config.WHISPER_MODEL, config.RECORD_SECONDS),
        Speaker(),
        ActionLog(config.DB_PATH),
        Memory(config.DB_PATH),
        config.MAX_INPUT_CHARS,
        config.HISTORY_TURNS,
    )
    webview.create_window("Frey", str(config.UI_PATH), js_api=api,
                          width=1000, height=700, min_size=(720, 500))
    webview.start(debug=False)
    api.stop()
    logging.getLogger("frey").info("stopped")


if __name__ == "__main__":
    main()
