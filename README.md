# SAGE

A desktop AI assistant for Windows. It runs on your own computer.

## Features
- Desktop chat interface
- Local AI model through Ollama (no API key)
- Microphone input, transcribed on your computer
- Female voice replies (Windows built-in voices)
- CPU, RAM, disk and battery monitoring
- Emergency stop and action history

## Setup (Windows, Python 3.11 or 3.12)
1. Install [Ollama](https://ollama.com), then run `ollama pull llama3.2`
2. In this folder:

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

The first use of **Mic** downloads the speech model, so it needs internet once.
If there is no voice, add a female voice in Windows Settings > Time & language > Speech.

## Tests
```
pip install pytest
python -m pytest
```

## Privacy
Chats are stored unencrypted in `database/sage.db`, which Git ignores.
Use **Clear chat** to delete them.

## Roadmap
- [x] Foundation, chat, basic voice, basic monitoring
- [ ] Wake word, sleep and wake
- [ ] Windows control with confirmations
- [ ] Deeper PC diagnostics
- [ ] Computer vision
- [ ] Memory and planning
- [ ] 3D avatar
- [ ] Permissions and sensitive-file protection
