"""Foundation check: python main.py --check"""
import importlib
import sys

PACKAGES = ("webview", "psutil", "keyring", "faster_whisper", "sounddevice", "numpy", "piper_tts")


def run():
    print("FREY AI")
    failed = []
    if sys.version_info < (3, 11):
        failed.append("Python 3.11 or newer")
    for name in PACKAGES:
        try:
            importlib.import_module(name)
        except Exception:  # a broken audio or GUI library can raise many types
            failed.append(name)
    if failed:
        print("Missing or broken: " + ", ".join(failed))
        print("Foundation: NOT READY")
        return False
    print("System initialized.")
    print("Foundation: READY")
    return True
