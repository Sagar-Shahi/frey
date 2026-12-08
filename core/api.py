"""The only functions the interface can call. All input is validated here."""
import logging
import threading

from core import intent
from core.brain import BrainError
from system.monitor import snapshot

logger = logging.getLogger("frey")


class Api:
    # Attributes start with "_" so pywebview does not expose them to JavaScript.
    def __init__(self, brain, conversation, listener, speaker, log,
                 memory, max_chars, history_turns,
                 events, registry):
        self._brain = brain
        self._conversation = conversation
        self._listener = listener
        self._speaker = speaker
        self._log = log
        self._memory = memory
        self._max_chars = max_chars
        self._history_turns = history_turns
        self._events = events
        self._registry = registry
        self._busy = threading.Lock()
        self._mic = threading.Lock()
        self._generation = 0

    def history(self):
        return self._conversation.recent(self._history_turns)

    def stats(self):
        return snapshot()

    def actions(self):
        return self._log.recent()

    def send(self, text, speak=False):
        if not isinstance(text, str) or not text.strip():
            return {"error": "Type a message first."}
        text = text.strip()
        if len(text) > self._max_chars:
            return {"error": f"Message is longer than {self._max_chars} characters."}
        answer = self._memory.command(text)
        if answer is not None:
            self._events.publish("action", "memory command")
            return {"reply": answer}
        if intent.detect(text) == "system_status":
            report = intent.status_report()
            self._conversation.add("user", text)
            self._conversation.add("assistant", report)
            self._events.publish("action", "local system check")
            if speak is True:
                threading.Thread(target=self._speaker.say, args=(report,), daemon=True).start()
            return {"reply": report}
        if not self._busy.acquire(blocking=False):
            return {"error": "Frey is still answering."}
        try:
            generation = self._generation
            history = self._conversation.recent(self._history_turns)
            history.append({"role": "user", "content": text})
            try:
                facts = [fact for _, fact in self._memory.all()]
                answer = self._brain.reply(history, facts)
            except BrainError as error:
                logger.warning("AI request failed: %s", error)
                return {"error": str(error)}
            if generation != self._generation:
                return {"stopped": True}
            self._conversation.add("user", text)
            self._conversation.add("assistant", answer)
            self._events.publish("action", "chat reply")
            if speak is True:
                threading.Thread(target=self._speaker.say, args=(answer,), daemon=True).start()
            return {"reply": answer}
        except Exception as error:
            # Type only: exception text could contain chat content or the key.
            logger.error("send failed: %s", type(error).__name__)
            return {"error": "Something went wrong. See logs/frey.log."}
        finally:
            self._busy.release()

    def listen(self):
        if not self._mic.acquire(blocking=False):
            return {"error": "Already listening."}
        try:
            generation = self._generation
            self._speaker.stop()
            self._events.publish("action", "microphone used")
            text = self._listener.listen()
            if generation != self._generation:
                return {"stopped": True}
            return {"text": text} if text else {"error": "I did not hear anything."}
        except Exception as error:  # audio drivers raise many types
            logger.error("microphone failed: %s", type(error).__name__)
            self._events.publish("action", f"microphone failed: {type(error).__name__}")
            return {"error": "Microphone or speech model unavailable. See README."}
        finally:
            self._mic.release()

    def stop(self):
        """Emergency stop: silence, stop recording, discard pending results."""
        self._generation += 1
        self._registry.stop_all()
        self._events.publish("action", "emergency stop")
        return True

    def clear(self):
        self.stop()
        self._conversation.clear()
        self._events.publish("action", "conversation cleared")
        return True
