---
name: text-to-speech
description: Turn text into speech audio (MP3) with ElevenLabs from the command line — voice-overs, audio summaries, demo narration, multilingual (German/English). Use when the user wants audio from text.
---

# Text-to-speech (ElevenLabs)

```bash
elevenlabs-tts "Willkommen bei der Gewerbekarte Berlin." --out intro.mp3
cat script.txt | elevenlabs-tts --out narration.mp3
elevenlabs-tts --voices                          # list voice ids + names
elevenlabs-tts "Hi" --voice <VOICE_ID> --model eleven_multilingual_v2 --out hi.mp3
```

- Key `ELEVENLABS_API_KEY` comes from the shared store. If missing, ask the user to run
  `agent-secret set ELEVENLABS_API_KEY` in their terminal (skill `secrets`).
  Optional default voice: `agent-secret set ELEVENLABS_VOICE_ID`, then
  `agent-secret exec ELEVENLABS_VOICE_ID -- elevenlabs-tts …`, or pass `--voice`.
- **Every call spends credits**: keep test texts to one sentence; confirm long jobs with the user.
- Default model `eleven_multilingual_v2` handles German and English. Output is MP3 (44.1 kHz).
- Hand the file to the user (e.g. send/attach it); don't paste audio bytes into the chat.
