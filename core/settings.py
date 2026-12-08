"""Non-secret settings in settings.json. The API key lives in the OS credential store."""
import json
import os
from urllib.parse import urlsplit

SERVICE = "frey"
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def check_url(url):
    """Require HTTPS so keys and chats are never sent unencrypted."""
    parts = urlsplit(url)
    local = parts.scheme == "http" and parts.hostname in LOCAL_HOSTS
    if not parts.hostname or not (parts.scheme == "https" or local):
        raise ValueError("The API address must start with https://")
    return url.rstrip("/")


def load(path):
    """Return {} for the local model, or {"api_url", "model"} for a cloud one."""
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {"api_url": check_url(data["api_url"]), "model": str(data["model"])}


def api_key():
    if os.environ.get("FREY_API_KEY"):
        return os.environ["FREY_API_KEY"]
    import keyring
    return keyring.get_password(SERVICE, "api_key")


def setup(path):
    import getpass
    import keyring

    print("Connect an OpenAI-compatible provider.")
    url = check_url(input("API base address (ends in /v1 for OpenAI): ").strip())
    model = input("Model name: ").strip()
    key = getpass.getpass("API key (hidden): ").strip()
    if not model or not key:
        raise SystemExit("Model and key are both required. Nothing was saved.")
    keyring.set_password(SERVICE, "api_key", key)
    path.write_text(json.dumps({"api_url": url, "model": model}, indent=2), encoding="utf-8")
    print("Saved. The key is in your system credential store.")
