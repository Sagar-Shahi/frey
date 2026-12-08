import subprocess
import sys

import config
from core import logger, settings
from core.api import Api
from core.conversation import Conversation
from core.events import Events
from core.model_manager import build_brain
from core.registry import Registry
from memory.store import Memory
from security.action_log import ActionLog
from voice.listener import Listener
from voice.speaker import Speaker


def main():
    if "--check" in sys.argv:
        from core import check
        sys.exit(0 if check.run() else 1)
    if "--mics" in sys.argv:
        from voice.audio_manager import microphones
        for index, name in microphones():
            print(index, name)
        return
    if "--setup-voice" in sys.argv:
        config.VOICE_DIR.mkdir(exist_ok=True)
        subprocess.run([sys.executable, "-m", "piper_tts.download_voices",
                        config.VOICE_NAME, "--data-dir", str(config.VOICE_DIR)], check=True)
        return
    if "--setup" in sys.argv:
        settings.setup(config.SETTINGS_PATH)
        return
    import webview

    log = logger.setup(config.LOG_PATH)
    log.info("starting")
    config.DB_PATH.parent.mkdir(exist_ok=True)
    registry = Registry()
    events = Events()
    action_log = ActionLog(config.DB_PATH)
    events.subscribe("action", action_log.record)
    api = Api(
        build_brain(),
        Conversation(config.DB_PATH),
        registry.register("listener", Listener(config.WHISPER_MODEL, config.MIC_DEVICE)),
        registry.register("speaker", Speaker(
            config.VOICE_PATH, config.VOICE_SPEED, config.VOICE_VOLUME)),
        action_log,
        Memory(config.DB_PATH),
        config.MAX_INPUT_CHARS,
        config.HISTORY_TURNS,
        events,
        registry,
    )
    webview.create_window("Frey", str(config.UI_PATH), js_api=api,
                          width=1000, height=700, min_size=(720, 500))
    try:
        webview.start(debug=False)
    finally:
        api.stop()
        log.info("stopped")


if __name__ == "__main__":
    main()
