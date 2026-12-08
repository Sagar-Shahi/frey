"""Female text-to-speech using the voices built into Windows."""
import subprocess
import sys
import threading

# The script is constant. Text is sent through stdin, never put in the command.
SCRIPT = (
    "[Console]::InputEncoding = [Text.Encoding]::UTF8;"
    "Add-Type -AssemblyName System.Speech;"
    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
    "$s.SelectVoiceByHints('Female');"
    "$s.Speak([Console]::In.ReadToEnd())"
)


class Speaker:
    def __init__(self):
        self._process = None
        self._lock = threading.Lock()

    @property
    def available(self):
        return sys.platform == "win32"

    def say(self, text):
        if not self.available:
            return
        with self._lock:
            self._kill()
            self._process = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", SCRIPT],
                stdin=subprocess.PIPE,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            process = self._process
        try:
            process.communicate(text.encode("utf-8"))
        except OSError:
            pass  # stopped while speaking

    def stop(self):
        with self._lock:
            self._kill()

    def _kill(self):
        if self._process and self._process.poll() is None:
            self._process.kill()
