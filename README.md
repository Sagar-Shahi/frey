# FREY AI

A desktop AI assistant for Windows. It runs on your own computer.

## Features
- Desktop chat interface
- Cloud AI (any OpenAI-compatible API) or a local Ollama model
- Say "check my laptop" for an instant local report
- The AI can read system status and top memory users (read-only)
- Basic memory: `/remember <fact>`, `/memories`, `/forget <number>`
- Error logging to `logs/frey.log` (no chat text)
- Microphone input that stops when you stop talking, transcribed on your computer
- Female AI voice (Piper, offline), with the Windows voice as backup
- CPU, RAM, disk and battery monitoring
- Emergency stop and action history

## Setup (Windows, Python 3.11 or 3.12)
In this folder:

```
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py --check
python main.py --setup-voice
python main.py --setup
python main.py
```

`--setup` asks for your provider's API address, model name and key. The key is
kept in Windows Credential Manager, never in a project file.

To run offline instead, skip `--setup`, install [Ollama](https://ollama.com) and
run `ollama pull llama3.2`. A local model needs a fair amount of RAM.

The first use of **Mic** downloads the speech model, so it needs internet once.
If there is no voice, add a female voice in Windows Settings > Time & language > Speech.

## Voice settings
`--setup-voice` downloads the voice once. Press **Mic** while FREY is talking to
interrupt it. Optional environment variables: `FREY_VOICE_SPEED` (0.5 to 2),
`FREY_VOICE_VOLUME` (0 to 1), `FREY_MIC` (a number from `python main.py --mics`),
`FREY_WHISPER` (`base.en` is more accurate but slower).

Piper is licensed GPL-3.0-or-later and each voice has its own licence. Check
both before distributing FREY.

## Tests
```
pip install pytest
python -m pytest
```

## Privacy
Chats are stored unencrypted in `database/frey.db`, which Git ignores.
Use **Clear chat** to delete them. Saved memories stay until you `/forget` them.
With a cloud model, your messages, recent history and memories are sent to that provider.
If the AI uses a system tool, those readings and program names are sent too.

## Roadmap
- [x] Foundation, chat, basic voice, basic monitoring
- [ ] Wake word, sleep and wake
- [ ] Windows control with confirmations
- [ ] Deeper PC diagnostics
- [ ] Computer vision
- [ ] Memory and planning
- [ ] 3D avatar
- [ ] Permissions and sensitive-file protection
