"""Pure audio and text helpers (no hardware needed)."""
import re


def clean_for_speech(text):
    """Remove markdown and links so they are not read aloud."""
    text = re.sub(r"```.*?```", " code block. ", text, flags=re.S)
    text = re.sub(r"https?://\S+", "link", text)
    return re.sub(r"[*_#`>|]+", "", text).strip()


class SilenceDetector:
    """Decides when to stop recording, from the loudness of each audio block."""

    def __init__(self, block_seconds, pause=1.2, wait=5.0, limit=20.0, floor=0.01):
        self._block = block_seconds
        self._pause, self._wait, self._limit, self._floor = pause, wait, limit, floor
        self._noise = None
        self._elapsed = self._quiet = 0.0
        self.heard = False

    def done(self, level):
        self._elapsed += self._block
        if self._noise is None:
            # Capped, so speaking immediately does not raise the threshold too far.
            self._noise = min(level, self._floor)
        if level > max(self._floor, self._noise * 3):
            self.heard = True
            self._quiet = 0.0
        else:
            self._quiet += self._block
        if self._elapsed >= self._limit:
            return True
        return self._quiet >= self._pause if self.heard else self._elapsed >= self._wait
