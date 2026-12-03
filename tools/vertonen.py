"""Briefing vertonen: macht aus newsletter_latest.json eine MP3-Aufnahme.

Läuft automatisch in GitHub (Workflow .github/workflows/seite.yml) nach jedem
Push auf main. Stimme: Piper „Thorsten" (de_DE-thorsten-high, Lizenz CC0),
läuft offline, kein Konto, keine Kosten.

Ergebnis im Zielordner (Standard: _site/audio):
  briefing-<prüfsumme>.mp3   die ganze Ausgabe am Stück
  briefing.json              Kapitel: wo jede Meldung beginnt und endet

Aufruf:  python tools/vertonen.py <modell.onnx> [newsletter.json] [zielordner]
"""
import hashlib
import json
import os
import re
import sys

import lameenc
from piper import PiperVoice
from piper.config import SynthesisConfig

SECTIONS = [
    ('ki_stories', 'KI-Branche'),
    ('unternehmen_stories', 'Unternehmens-News'),
    ('boerse_stories', 'Börse und Gold'),
    ('politik_stories', 'Politik'),
]

# Pausen in Sekunden
PAUSE_SATZ = 0.28
PAUSE_TITEL = 0.55
PAUSE_RUBRIK = 0.6
PAUSE_MELDUNG = 1.0
MP3_KBPS = 48

# Aussprache: Abkürzungen ausschreiben und Wörter, die die Stimme sonst
# falsch liest, lautmalerisch schreiben (geprüft über die Lautschrift der Stimme).
SAY_RULES = [
    (r'\bz\.\s?B\.', 'zum Beispiel'),
    (r'\bu\.\s?a\.', 'unter anderem'),
    (r'\bd\.\s?h\.', 'das heißt'),
    (r'\bu\.\s?U\.', 'unter Umständen'),
    (r'\bbzw\.', 'beziehungsweise'),
    (r'\bca\.', 'circa'),
    (r'\binkl\.', 'inklusive'),
    (r'\bevtl\.', 'eventuell'),
    (r'\bggf\.', 'gegebenenfalls'),
    (r'\bNr\.', 'Nummer'),
    (r'\bvs\.', 'gegen'),
    (r'\bDr\.', 'Doktor'),
    (r'\bProf\.', 'Professor'),
    (r'\bMrd\b\.?', 'Milliarden'),
    (r'\bMio\b\.?', 'Millionen'),
    (r'\bBio\.', 'Billionen'),
    (r'\bTsd\b\.?', 'Tausend'),
    (r'\bS&P\b', 'S und P'),
    (r'\s*&\s*', ' und '),
    (r'\$\s?(\d[\d.,]*)', r'\1 Dollar'),
    (r'(\d)\s?\$', r'\1 Dollar'),
    (r'€\s?(\d[\d.,]*)', r'\1 Euro'),
    (r'(\d)\s?€', r'\1 Euro'),
    (r'\bUSD\b', 'Dollar'),
    (r'\bEUR\b', 'Euro'),
    # Buchstabenwörter
    (r'\bKI\b', 'K-I'),
    (r'\bUSA\b', 'U-S-A'),
    (r'\bEU\b', 'E-U'),
    (r'\bAWS\b', 'A-W-S'),
    (r'\bEZB\b', 'E-Z-B'),
    (r'\bAMD\b', 'A-M-D'),
    (r'\bCEO', 'C-E-O'),
    (r'\bIPO', 'I-P-O'),
    (r'\bAfD\b', 'A-F-D'),
    # Englische Namen
    (r'\bOpenAI\b', 'Open Ei Ei'),
    (r'\bxAI\b', 'X Ei Ei'),
    (r'\bAI\b', 'Ei Ei'),
    (r'\bClaude\b', 'Klohd'),
    (r'\bAnthropic', 'Änthropik'),
    (r'\bGemini\b', 'Dschemini'),
    (r'\bDow Jones\b', 'Dau Dschohns'),
    (r'\bFed\b', 'Fäd'),
    (r'\bFinancial Times\b', 'Fainänschel Taims'),
    (r'\bBroadcom\b', 'Brohdkom'),
    (r'\bSupreme Court\b', 'Supriem Kort'),
    (r'\bWhite House\b', 'Weit Haus'),
    (r'\bTrump', 'Tramp'),
    (r'\bAltman\b', 'Altmen'),
    (r'\s+', ' '),
]


def speakable(text):
    t = str(text or '')
    for pattern, repl in SAY_RULES:
        t = re.sub(pattern, repl, t)
    return t.strip()


def with_stop(s):
    s = str(s or '').strip()
    return s if re.search(r'[.!?]$', s) else s + '.'


class Recorder:
    def __init__(self, voice):
        self.voice = voice
        self.config = SynthesisConfig(length_scale=1.0)
        self.rate = voice.config.sample_rate
        self.pcm = bytearray()

    @property
    def seconds(self):
        return len(self.pcm) / 2 / self.rate

    def pause(self, sec):
        self.pcm += b'\x00\x00' * int(self.rate * sec)

    def say(self, text):
        first = True
        for chunk in self.voice.synthesize(speakable(text), syn_config=self.config):
            if not first:
                self.pause(PAUSE_SATZ)
            self.pcm += chunk.audio_int16_bytes
            first = False


def main():
    model = sys.argv[1]
    src = sys.argv[2] if len(sys.argv) > 2 else 'newsletter_latest.json'
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join('_site', 'audio')

    with open(src, encoding='utf-8') as f:
        data = json.load(f)
    voice = PiperVoice.load(model)
    rec = Recorder(voice)
    chapters = []

    rec.pause(0.3)
    for key, title in SECTIONS:
        stories = data.get(key) or []
        if not stories:
            continue
        rec.say(title + '.')
        rec.pause(PAUSE_RUBRIK)
        for i, story in enumerate(stories):
            start = rec.seconds
            rec.say(with_stop(story.get('titel')))
            rec.pause(PAUSE_TITEL)
            rec.say(story.get('text') or '')
            chapters.append({
                'rubrik': key,
                'index': i,
                'titel': story.get('titel') or '',
                'start': round(start, 2),
                'ende': round(rec.seconds, 2),
            })
            rec.pause(PAUSE_MELDUNG)

    enc = lameenc.Encoder()
    enc.set_bit_rate(MP3_KBPS)
    enc.set_in_sample_rate(rec.rate)
    enc.set_channels(1)
    enc.set_quality(2)
    mp3 = enc.encode(bytes(rec.pcm)) + enc.flush()

    os.makedirs(out, exist_ok=True)
    name = 'briefing-' + hashlib.sha1(mp3).hexdigest()[:10] + '.mp3'
    with open(os.path.join(out, name), 'wb') as f:
        f.write(mp3)
    manifest = {
        'generiert': data.get('generiert', ''),
        'stimme': 'Thorsten (Piper, CC0)',
        'datei': 'audio/' + name,
        'dauer': round(rec.seconds, 2),
        'kapitel': chapters,
    }
    with open(os.path.join(out, 'briefing.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print(f'{len(chapters)} Meldungen, {rec.seconds / 60:.1f} Minuten, {len(mp3) / 1e6:.1f} MB -> {name}')


if __name__ == '__main__':
    main()
