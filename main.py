import webview

import config
from core.api import Api
from core.brain import Brain
from core.conversation import Conversation
from security.action_log import ActionLog
from voice.listener import Listener
from voice.speaker import Speaker


def main():
    config.DB_PATH.parent.mkdir(exist_ok=True)
    api = Api(
        Brain(config.OLLAMA_URL, config.MODEL, config.SYSTEM_PROMPT),
        Conversation(config.DB_PATH),
        Listener(config.WHISPER_MODEL, config.RECORD_SECONDS),
        Speaker(),
        ActionLog(config.DB_PATH),
        config.MAX_INPUT_CHARS,
        config.HISTORY_TURNS,
    )
    webview.create_window("Frey", str(config.UI_PATH), js_api=api,
                          width=1000, height=700, min_size=(720, 500))
    webview.start(debug=False)
    api.stop()


if __name__ == "__main__":
    main()
