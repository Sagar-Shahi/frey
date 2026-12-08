import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from core.api import Api
from core.brain import Brain, BrainError
from core.conversation import Conversation
from security.action_log import ActionLog
from system.monitor import snapshot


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
    yield Api(brain, Conversation(db), Silent(), Silent(), ActionLog(db), 100, 20)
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
