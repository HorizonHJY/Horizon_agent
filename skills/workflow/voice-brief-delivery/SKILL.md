---
name: voice-brief-delivery
description: Use when asked for a voice note, spoken brief, or audio summary; produces a WhatsApp OGG voice note via configured TTS or local macOS say+ffmpeg.
---

# Voice Brief Delivery

Produce a spoken brief and deliver it as a WhatsApp voice note. Use this for
"语音简报", "读给我听", "send a voice note", or a scheduled audio summary.

1. Write the script before generating audio. Keep it 45-90 seconds when spoken.
   Lead with the current state or version, then shipped items, then risks, and
   end with what the user must look at. Use plain spoken language; do not read
   markdown, code, long URLs, or tables aloud. Match the language of the
   request; Chinese is the default in this workspace.

2. Try the built-in TTS tool first: `tts` with `{text, channel: "whatsapp"}`.
   If it returns audio, stop; the audio is delivered automatically. If it fails
   with "no provider registered" or "not configured", use the local fallback.
   Do not promise voice capability from the tool list alone: the tool can exist
   while no speech provider is configured, so run this step before answering.

3. Local macOS fallback (works without an API key):

   ```bash
   say -v "Flo (Chinese (China mainland))" -o /tmp/voice.aiff -f /tmp/voice.txt
   ffmpeg -y -loglevel error -i /tmp/voice.aiff -c:a libopus -b:a 32k -ar 48000 -ac 1 /Users/horizon/voice-brief.ogg
   ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 /Users/horizon/voice-brief.ogg
   ```

   List voices with `say -v '?' | grep zh_CN`. Keep the OGG under the user's
   home directory; media paths under `/tmp` are rejected for attachments.
   A 60-90 second note is roughly 30-300 KB; reject a 0-byte file.

4. Send the file as a voice note:

   ```text
   message action=upload-file, channel=whatsapp, target=<E.164>,
   media=/Users/horizon/voice-brief.ogg, mimeType=audio/ogg,
   filename=voice-brief.ogg, asVoice=true
   ```

   Require `ok: true` and a `messageId` before reporting success.

5. Follow the voice with one short text line naming the items the user must
   look at. Do not repeat the whole script in text.

6. Remove the temporary AIFF and text file from `/tmp`; keep the OGG only if it
   may be reused. If the user wants a more natural voice, configure a TTS
   provider instead of the local voice.

## Delivery rules

- Send voice only when the user asks for it or a standing schedule explicitly
  says so; do not replace ordinary text replies.
- For a project brief, state the live version or status first, then what
  shipped, then the open risks, then the exact items needing the user's eyes.
- Keep one voice note per request. A second note needs a second request.
