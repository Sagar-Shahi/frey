"""Talks to a local Ollama model."""
import json
import urllib.error
import urllib.request


class BrainError(Exception):
    pass


class Brain:
    def __init__(self, url, model, system_prompt, timeout=120):
        self._url = url.rstrip("/") + "/api/chat"
        self._model = model
        self._system = system_prompt
        self._timeout = timeout
        # Ignore system proxies: the model is on this computer.
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def reply(self, history):
        body = json.dumps({
            "model": self._model,
            "stream": False,
            "messages": [{"role": "system", "content": self._system}, *history],
        }).encode()
        request = urllib.request.Request(
            self._url, body, {"Content-Type": "application/json"}
        )
        try:
            with self._opener.open(request, timeout=self._timeout) as response:
                text = json.load(response)["message"]["content"].strip()
        except urllib.error.HTTPError as error:
            if error.code == 404:
                raise BrainError(f"Model missing. Run: ollama pull {self._model}") from error
            raise BrainError(f"Ollama returned error {error.code}.") from error
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            raise BrainError("Cannot reach Ollama. Install it and make sure it is running.") from error
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise BrainError("Ollama sent an unreadable reply.") from error
        if not text:
            raise BrainError("The model returned an empty reply.")
        return text
