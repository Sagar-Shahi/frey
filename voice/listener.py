"""Records from the microphone and transcribes on this computer."""


class Listener:
    RATE = 16000

    def __init__(self, model_name, seconds):
        self._model_name = model_name
        self._seconds = seconds
        self._model = None

    def listen(self):
        # Imported here so the app still opens if audio packages are broken.
        import sounddevice as sd
        from faster_whisper import WhisperModel

        if self._model is None:
            self._model = WhisperModel(self._model_name, device="cpu", compute_type="int8")
        audio = sd.rec(self._seconds * self.RATE, samplerate=self.RATE,
                       channels=1, dtype="float32")
        sd.wait()
        segments, _ = self._model.transcribe(audio.flatten(), vad_filter=True)
        return " ".join(s.text.strip() for s in segments).strip()

    def stop(self):
        try:
            import sounddevice as sd
            sd.stop()
        except (ImportError, OSError):
            pass
