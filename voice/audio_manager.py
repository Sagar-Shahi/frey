"""Microphone discovery."""


def microphones():
    import sounddevice as sd

    return [(index, device["name"]) for index, device in enumerate(sd.query_devices())
            if device["max_input_channels"] > 0]
