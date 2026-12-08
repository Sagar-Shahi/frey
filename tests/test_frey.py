import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from core.api import Api
from core.brain import Brain, BrainError
from core.conversation import Conversation
from core.events import Events
from core import intent, tools
from core.registry import Registry
from memory.store import Memory
from core.settings import check_url
from security.action_log import ActionLog
from system.monitor import snapshot
from voice.speaker import Speaker
from voice.speech_processor import SilenceDetector, clean_for_speech


class FakeOllama(BaseHTTPRequestHandler):
    def do_POST(self):
        sent = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        body = json.dumps({"message": {"content": "echo: " + sent["messages"][-1]["content"]}})
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


class Silent:
    def say(self, text): pass
    def stop(self): pass
    def listen(self): return "hello"


@pytest.fixture
def api(tmp_path):
    server = HTTPServer(("127.0.0.1", 0), FakeOllama)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    brain = Brain(f"http://127.0.0.1:{server.server_port}", "test", "system")
    db = tmp_path / "t.db"
    yield Api(brain, Conversation(db), Silent(), Silent(), ActionLog(db), Memory(db), 100, 20, Events(), Registry())
    server.shutdown()


def test_chat_is_saved_and_cleared(api):
    assert api.send("hi'); DROP TABLE messages;--")["reply"].startswith("echo: hi")
    assert [m["role"] for m in api.history()] == ["user", "assistant"]
    api.clear()
    assert api.history() == []


@pytest.mark.parametrize("bad", ["", "   ", None, 5, "x" * 101])
def test_bad_input_rejected(api, bad):
    assert "error" in api.send(bad)


def test_microphone_returns_text(api):
    assert api.listen() == {"text": "hello"}


def test_offline_model_gives_clear_error():
    with pytest.raises(BrainError, match="Cannot reach"):
        Brain("http://127.0.0.1:9", "m", "s", timeout=2).reply([])


def test_stats_in_range():
    stats = snapshot()
    assert all(0 <= stats[k] <= 100 for k in ("cpu", "ram", "disk"))


def test_memory_commands(api):
    assert "remember" in api.send("/remember I like tea")["reply"]
    assert api.send("/memories")["reply"] == "1. I like tea"
    assert "did not save" in api.send("/remember my password is abc")["reply"]
    api.send("/forget 1")
    assert api.send("/memories")["reply"] == "Nothing saved yet."


def test_cloud_format_and_redirect_refused():
    seen = []

    class Cloud(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append((self.path, self.headers["Authorization"]))
            self.rfile.read(int(self.headers["Content-Length"]))
            if self.path.startswith("/moved"):
                self.send_response(302)
                self.send_header("Location", "/elsewhere")
                self.end_headers()
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"choices":[{"message":{"content":"ok"}}]}')

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Cloud)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    assert Brain(base + "/v1", "m", "s", api_key="k").reply([]) == "ok"
    assert seen[0] == ("/v1/chat/completions", "Bearer k")
    with pytest.raises(BrainError):
        Brain(base + "/moved", "m", "s", api_key="k").reply([])
    assert len(seen) == 2
    server.shutdown()


def test_unencrypted_remote_address_rejected():
    with pytest.raises(ValueError):
        check_url("http://example.com/v1")


@pytest.mark.parametrize("cloud", [True, False])
def test_tool_calling(cloud):
    sent = []

    class Model(BaseHTTPRequestHandler):
        def do_POST(self):
            sent.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            if len(sent) == 1:
                message = {"role": "assistant", "content": None, "tool_calls": [
                    {"id": "1", "function": {"name": "get_system_status", "arguments": "{}"}}]}
            else:
                message = {"content": "done"}
            data = {"choices": [{"message": message}]} if cloud else {"message": message}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    assert Brain(url, "m", "s", api_key="k" if cloud else None).reply([]) == "done"
    result = sent[1]["messages"][-1]
    assert result["role"] == "tool" and "cpu" in json.loads(result["content"])
    server.shutdown()


def test_unknown_tool_refused():
    assert tools.run("delete_everything") == {"error": "unknown tool"}


def test_intent_and_local_report(api):
    assert intent.detect("Frey, check my laptop.") == "system_status"
    assert intent.detect("how do I check my laptop battery?") == "chat"
    assert "RAM:" in api.send("check my laptop")["reply"]


def test_failing_module_does_not_block_others():
    stopped = []

    class Good:
        def stop(self): stopped.append("good")

    class Bad:
        def stop(self): raise RuntimeError

    registry, events = Registry(), Events()
    registry.register("good", Good())
    registry.register("bad", Bad())
    registry.stop_all()
    events.subscribe("x", lambda _: 1 / 0)
    events.subscribe("x", stopped.append)
    events.publish("x", "event")
    assert stopped == ["good", "event"]


def blocks_until_done(levels):
    detector = SilenceDetector(0.1)
    for count, level in enumerate(levels, 1):
        if detector.done(level):
            return count, detector.heard
    return None, detector.heard


def test_recording_stops_after_pause():
    count, heard = blocks_until_done([0.001] * 5 + [0.2] * 10 + [0.001] * 40)
    assert heard and 26 <= count <= 28


def test_recording_gives_up_on_silence_and_has_a_limit():
    count, heard = blocks_until_done([0.001] * 100)
    assert not heard and 49 <= count <= 51
    assert blocks_until_done([0.2] * 300)[0] <= 201


def test_markdown_not_spoken():
    assert clean_for_speech("**Hi** see https://x.y/z") == "Hi see link"


def test_stop_interrupts_piper(tmp_path):
    voice = tmp_path / "v.onnx"
    voice.write_text("")
    speaker = Speaker(voice)
    seen = []

    def fake(text, ticket):
        speaker.stop()
        seen.append(ticket != speaker._ticket)

    speaker._piper = fake
    speaker.say("hello")
    assert seen == [True]
