"""One-request Gemini TTS for the episode. Key from GEMINI_API_KEY only."""
import os, re, json, base64, wave, urllib.request
here = os.path.dirname(os.path.abspath(__file__))
md = open(os.path.join(here, 'GEMINI_VOICE.md')).read()
note = md.split('## Director note (sent as the first line of the prompt)\n')[1].split('\n\n')[0].replace('\n', ' ')
script = md.split('## Script (pauses in brackets)\n')[1].split('\n\n')[0]
model = os.environ.get('GEMINI_TTS_MODEL', 'gemini-3.8-flash-tts'); voice = os.environ.get('GEMINI_VOICE', 'Leda')
body = {"contents": [{"parts": [{"text": note + "\n\n" + script}]}],
        "generationConfig": {"responseModalities": ["AUDIO"],
                             "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
                             data=json.dumps(body).encode(), headers={'Content-Type': 'application/json',
                                                                      'x-goog-api-key': os.environ['GEMINI_API_KEY']})
r = json.load(urllib.request.urlopen(req, timeout=300))
pcm = base64.b64decode(r['candidates'][0]['content']['parts'][0]['inlineData']['data'])
with wave.open(os.path.join(here, 'voice_gemini.wav'), 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
print('wrote voice_gemini.wav', round(len(pcm) / 48000, 1), 's')
