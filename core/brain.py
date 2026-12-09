"""Talks to a local Ollama model or an OpenAI-compatible API."""
import json
import urllib.error
import urllib.request

from core import tools

MAX_TOOL_ROUNDS = 3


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
        messages = [{"role": "system", "content": system}, *history]
        offer_tools = True
        rounds = 0
        while True:
            payload = {"model": self._model, "stream": False, "messages": messages}
            if offer_tools and rounds < MAX_TOOL_ROUNDS:
                payload["tools"] = tools.schemas()
            try:
                message = self._post(payload)
            except urllib.error.HTTPError as error:
                # Some models reject tools: try once more as plain chat.
                if error.code == 400 and "tools" in payload and rounds == 0:
                    offer_tools = False
                    continue
                raise BrainError(self._explain(error.code, self._reason(error))) from error
            calls = message.get("tool_calls")
            if not calls or "tools" not in payload:
                break
            rounds += 1
            messages.append(message)
            try:
                for call in calls:
                    result = {"role": "tool",
                              "content": json.dumps(tools.run(call["function"]["name"]))}
                    if self._cloud:
                        result["tool_call_id"] = call["id"]
                    messages.append(result)
            except (KeyError, TypeError) as error:
                raise BrainError("The AI sent an unreadable reply.") from error
        text = (message.get("content") or "")
        if not isinstance(text, str) or not text.strip():
            raise BrainError("The model returned an empty reply.")
        return text.strip()

    def _post(self, payload):
        request = urllib.request.Request(self._url, json.dumps(payload).encode(), self._headers)
        try:
            with self._opener.open(request, timeout=self._timeout) as response:
                data = json.load(response)
            message = data["choices"][0]["message"] if self._cloud else data["message"]
            if not isinstance(message, dict):
                raise TypeError
            return message
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            name = "the AI service" if self._cloud else "Ollama"
            raise BrainError(f"Cannot reach {name}. Check that it is running and you are connected.") from error
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise BrainError("The AI sent an unreadable reply.") from error

    @staticmethod
    def _reason(error):
        """The provider's own explanation, shortened. Never includes our request."""
        try:
            data = json.loads(error.read(4000))
            data = data[0] if isinstance(data, list) and data else data
            message = data["error"]["message"] if isinstance(data, dict) else ""
            return " ".join(str(message).split())[:200]
        except Exception:
            return ""

    def _explain(self, code, reason=""):
        if code == 400:
            return "The AI service rejected the request (400)" + (f": {reason}" if reason else ".")
        if code in (401, 403):
            return "The API key was rejected. Run: python main.py --setup"
        if code == 429:
            return "Rate limit or quota reached. Check your provider account."
        if code == 404:
            if self._cloud:
                return "Model or address not found. Run: python main.py --setup"
            return f"Model missing. Run: ollama pull {self._model}"
        return f"The AI service returned error {code}."
