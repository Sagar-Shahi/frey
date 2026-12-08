"""Talks to a local Ollama model or an OpenAI-compatible API."""
import json
import urllib.error
import urllib.request


class BrainError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect could forward the API key to another site, so refuse it."""

    def redirect_request(self, *args, **kwargs):
        return None


class Brain:
    def __init__(self, url, model, system_prompt, timeout=120, api_key=None):
        self._cloud = api_key is not None
        path = "/chat/completions" if self._cloud else "/api/chat"
        self._url = url.rstrip("/") + path
        self._model = model
        self._system = system_prompt
        self._timeout = timeout
        self._headers = {"Content-Type": "application/json"}
        handlers = [NoRedirect()]
        if self._cloud:
            self._headers["Authorization"] = f"Bearer {api_key}"
        else:
            # Ignore system proxies: the model is on this computer.
            handlers.append(urllib.request.ProxyHandler({}))
        self._opener = urllib.request.build_opener(*handlers)

    def reply(self, history, memories=()):
        system = self._system
        if memories:
            system += "\nFacts the user asked you to remember:\n- " + "\n- ".join(memories)
        body = json.dumps({
            "model": self._model,
            "stream": False,
            "messages": [{"role": "system", "content": system}, *history],
        }).encode()
        request = urllib.request.Request(self._url, body, self._headers)
        try:
            with self._opener.open(request, timeout=self._timeout) as response:
                data = json.load(response)
            message = data["choices"][0]["message"] if self._cloud else data["message"]
            text = message["content"].strip()
        except urllib.error.HTTPError as error:
            raise BrainError(self._explain(error.code)) from error
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            name = "the AI service" if self._cloud else "Ollama"
            raise BrainError(f"Cannot reach {name}. Check that it is running and you are connected.") from error
        except (ValueError, KeyError, IndexError, TypeError, AttributeError) as error:
            raise BrainError("The AI sent an unreadable reply.") from error
        if not text:
            raise BrainError("The model returned an empty reply.")
        return text

    def _explain(self, code):
        if code in (401, 403):
            return "The API key was rejected. Run: python main.py --setup"
        if code == 429:
            return "Rate limit or quota reached. Check your provider account."
        if code == 404:
            if self._cloud:
                return "Model or address not found. Run: python main.py --setup"
            return f"Model missing. Run: ollama pull {self._model}"
        return f"The AI service returned error {code}."
