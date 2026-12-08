"""Speaks with a local Piper AI voice, or the Windows female voice as backup."""
import logging
import subprocess
import sys
import threading
from pathlib import Path

from voice.speech_processor import clean_for_speech

logger = logging.getLogger("frey.voice")

# The script is constant. Text is sent through stdin, never put in the command.
SCRIPT = (
    "[Console]::InputEncoding = [Text.Encoding]::UTF8;"
    "Add-Type -AssemblyName System.Speech;"
    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
    "$s.SelectVoiceByHints('Female');"
    "$s.Speak([Console]::In.ReadToEnd())"
)


class Speaker:
    def __init__(self, voice_path=None, speed=1.0, volume=1.0):
        self._voice_path = Path(voice_path) if voice_path else None
        self._speed = min(max(speed, 0.5), 2.0)
        self._volume = min(max(volume, 0.0), 1.0)
        self._voice = None
        self._process = None
        self._ticket = 0
        self._lock = threading.Lock()  # guards ticket and process
        self._playing = threading.Lock()  # one reply at a time

    def say(self, text):
        text = clean_for_speech(text)
        if not text:
            return
        ticket = self._interrupt()
        with self._playing:
            if ticket != self._ticket:
                return
            if self._voice_path and self._voice_path.is_file():
                try:
                    self._piper(text, ticket)
                    return
                except Exception as error:  # fall back rather than stay silent
                    logger.error("Piper failed: %s", type(error).__name__)
            self._windows(text, ticket)

    def stop(self):
        self._interrupt()

    def _interrupt(self):
        with self._lock:
            self._ticket += 1
            if self._process and self._process.poll() is None:
                self._process.kill()
            return self._ticket

    def _piper(self, text, ticket):
        import sounddevice as sd
        from piper_tts import PiperVoice, SynthesisConfig

        if self._voice is None:
            self._voice = PiperVoice.load(self._voice_path)
        options = SynthesisConfig(length_scale=1 / self._speed, volume=self._volume)
        for chunk in self._voice.synthesize(text, options):
            if ticket != self._ticket:
                return
            with sd.OutputStream(samplerate=chunk.sample_rate,
                                 channels=chunk.sample_channels, dtype="int16") as out:
                audio = chunk.audio_int16_array.reshape(-1, chunk.sample_channels)
                step = chunk.sample_rate // 10  # check for stop every 0.1 s
                for start in range(0, len(audio), step):
                    if ticket != self._ticket:
                        out.abort()
                        return
                    out.write(audio[start:start + step])

    def _windows(self, text, ticket):
        if sys.platform != "win32":
            return
        with self._lock:
            if ticket != self._ticket:
                return
            process = self._process = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", SCRIPT],
                stdin=subprocess.PIPE,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        try:
            process.communicate(text.encode("utf-8"))
        except OSError:
            pass  # stopped while speaking
