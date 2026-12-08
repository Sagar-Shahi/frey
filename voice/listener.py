"""Records until you stop talking and transcribes on this computer."""
import threading

from voice.speech_processor import SilenceDetector


class Listener:
    RATE = 16000
    BLOCK = 1600  # 0.1 seconds

    def __init__(self, model_name, device=None):
        self._model_name = model_name
        self._device = device
        self._model = None
        self._stop = threading.Event()

    def listen(self):
        # Imported here so the app still opens if audio packages are broken.
        import numpy as np
        import sounddevice as sd
        from faster_whisper import WhisperModel

        self._stop.clear()
        if self._model is None:
            self._model = WhisperModel(self._model_name, device="cpu", compute_type="int8")
        detector = SilenceDetector(self.BLOCK / self.RATE)
        blocks = []
        with sd.InputStream(samplerate=self.RATE, channels=1, dtype="float32",
                            device=self._device) as stream:
            while not self._stop.is_set():
                data, _ = stream.read(self.BLOCK)
                blocks.append(data.copy())
                if detector.done(float(np.sqrt(np.mean(data ** 2)))):
                    break
        if self._stop.is_set() or not detector.heard:
            return ""
        audio = np.concatenate(blocks).flatten()
        segments, _ = self._model.transcribe(audio, vad_filter=True)
        return " ".join(s.text.strip() for s in segments).strip()

    def stop(self):
        self._stop.set()
