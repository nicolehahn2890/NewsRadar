"""Briefing vertonen: macht aus newsletter_latest.json eine Audio-Aufnahme (M4A).

Läuft automatisch in GitHub (Workflow .github/workflows/seite.yml) nach jedem
Push auf main. Stimme: Piper „Thorsten" (de_DE-thorsten-high, Lizenz CC0),
läuft offline, kein Konto, keine Kosten.

Aussprache: Die Stimme kennt nur deutsche Laute. Englische Namen und Begriffe
(Liste: tools/aussprache.txt, dazu alles, was das Wörterbuch der Stimme selbst
als Englisch erkennt) werden englisch in Lautschrift übersetzt und dann auf
die nächstliegenden deutschen Laute abgebildet – so, wie ein deutscher
Nachrichtensprecher sie ausspricht. Ohne diesen Schritt bekäme die Stimme
englische Laute, die sie nie gelernt hat, und nuschelt.

Ergebnis im Zielordner (Standard: _site/audio):
  briefing-<prüfsumme>.m4a   die ganze Ausgabe am Stück (AAC im MP4-Behälter)
  briefing.json              Kapitel: wo jede Meldung beginnt und endet

Aufruf:  python tools/vertonen.py <modell.onnx> [newsletter.json] [zielordner]
"""
import hashlib
import json
import os
import re
import sys
import unicodedata

import av
import numpy as np
from piper import PiperVoice, espeakbridge
from piper.config import SynthesisConfig
from piper.phonemize_espeak import ESPEAK_DATA_DIR

SECTIONS = [
    ('ki_stories', 'KI-Branche'),
    ('unternehmen_stories', 'Unternehmens-News'),
    ('boerse_stories', 'Börse und Gold'),
    ('politik_stories', 'Politik'),
]

LISTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'aussprache.txt')

# Pausen in Sekunden
PAUSE_SATZ = 0.28
PAUSE_TITEL = 0.55
PAUSE_RUBRIK = 0.6
PAUSE_MELDUNG = 1.0
AAC_BITRATE = 48000

# Format: AAC in M4A statt MP3. Unsere MP3 hatte keinen Längen-Kopf (Xing/Info);
# das iPhone behandelte sie dann wie einen Live-Stream – Springen zur nächsten
# Meldung, einzelne Meldungen und Weiterhören nach Pause gingen nicht
# (Nicole, 4. Dezember 2026). M4A ist Apples eigenes Format mit fester Länge
# und Sprungtabelle; der Kopf steht vorn (faststart), damit es sofort startet.

# Abkürzungen ausschreiben, Zeichen in Worte fassen (gilt für deutschen Text)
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
    (r'([Ff])onds\b', r'\1ong'),  # Fonds, Hedgefonds: französisch „Fong“
    (r'\bUSD\b', 'Dollar'),
    (r'\bEUR\b', 'Euro'),
    (r'\s+', ' '),
]

# „am 1. Januar“ -> „am ersten Januar“ (sonst liest die Stimme „eins. Januar“)
MONATE = ('Januar|Februar|März|April|Mai|Juni|Juli|August|September|'
          'Oktober|November|Dezember')
ORDNUNG = {1: 'ersten', 2: 'zweiten', 3: 'dritten', 7: 'siebten', 8: 'achten'}
EINER = ['', 'ein', 'zwei', 'drei', 'vier', 'fünf', 'sechs', 'sieben', 'acht', 'neun']
ZAHL = {4: 'vier', 5: 'fünf', 6: 'sechs', 9: 'neun', 10: 'zehn', 11: 'elf',
        12: 'zwölf', 13: 'dreizehn', 14: 'vierzehn', 15: 'fünfzehn',
        16: 'sechzehn', 17: 'siebzehn', 18: 'achtzehn', 19: 'neunzehn'}


# Abkürzungen in Großbuchstaben werden buchstabiert („SEC“ -> S-E-C, „GPUs“
# -> G-P-Us); sonst liest die Stimme sie wie Wörter („US“ -> „Us“).
# Ausnahmen: Abkürzungen, die man als Wort spricht.
ALS_WORT = {
    'NATO', 'NASA', 'DAX', 'MDAX', 'SDAX', 'VIX', 'OPEC', 'APEC', 'ASEAN',
    'UNO', 'UNESCO', 'UNICEF', 'NAFTA', 'FIFA', 'UEFA', 'ADAC', 'INSA', 'IREN',
    'EBITDA', 'AXON', 'SMART', 'START', 'MATCH', 'SAVE', 'DISH', 'PRO', 'CAR',
    'ARK', 'COVID', 'AIDS', 'LIDAR', 'RADAR', 'LASER', 'CERN', 'ESA',
}
_ABK_RE = re.compile(r'(?<![\w-])([A-ZÄÖÜ]{2,5})(s?)(?![\w])')


def abkuerzung(m):
    wort, mehrzahl = m.group(1), m.group(2)
    if wort in ALS_WORT or re.fullmatch('[IVX]+', wort):
        return m.group(0)
    teile = list(wort)
    if mehrzahl:
        teile[-1] += 's'
    return '-'.join(teile)


def ordnungszahl(n):
    if n in ORDNUNG:
        return ORDNUNG[n]
    if n in ZAHL:
        return ZAHL[n] + 'ten'
    zehner = {2: 'zwanzig', 3: 'dreißig'}[n // 10]
    return (EINER[n % 10] + 'und' if n % 10 else '') + zehner + 'sten'


def datum(m):
    n = int(m.group(1))
    return (ordnungszahl(n) if 1 <= n <= 31 else m.group(1) + '.') + ' ' + m.group(2)

# --- Englische Laute -> deutsche Laute ---------------------------------------
# Links: Lautschrift des englischen Wörterbuchs (amerikanisch und britisch),
# rechts: der nächstliegende Laut, den die deutsche Stimme gelernt hat.
# Ausgewählt per Hörtest mit Spracherkennung (Whisper), Dezember 2026.
# Längere Lautfolgen stehen vorn, damit sie zuerst greifen.
# Amerikanisches „ɑː“ ohne folgendes r ist der kurze o-Laut aus „Bedrock“,
# „Anthropic“, „Amazon“ – Deutsche sprechen ihn wie in „Rock“ (britisch ɒ).
EN_DE = [
    ('eɪ', 'ɛɪ'), ('oʊ', 'oː'), ('əʊ', 'oː'), ('ɔɪ', 'ɔø'), ('eə', 'ɛː'),
    ('ɪə', 'iːɐ'), ('ʊə', 'uːɐ'), ('ɜː', 'œɾ'), ('ɔː', 'ɔː'), ('ɑːɹ', 'ɑːR'), ('ɑː', 'ɑː'),
    ('iː', 'iː'), ('uː', 'uː'), ('aɪ', 'aɪ'), ('aʊ', 'aʊ'), ('tʃ', 'tʃ'),
    ('dʒ', 'dʒ'), ('æ', 'ɛ'), ('ʌ', 'a'), ('ɑ', 'a'), ('ɒ', 'ɔ'), ('ᵻ', 'ɪ'),
    ('ɐ', 'ə'), ('ɚ', 'ɜ'), ('ɜ', 'œ'), ('θ', 't'), ('ð', 'd'), ('w', 'v'),
    ('ɾ', 't'), ('ʔ', ''), ('ɬ', 'l'), ('ɫ', 'l'), ('̩', ''), ('ɹ', 'R'),
]
_EN_DE_MAP = dict(EN_DE)
_EN_DE_RE = re.compile('|'.join(re.escape(k) for k, _ in EN_DE))
_VOKAL = 'aɑeɛiɪoɔuʊyʏøœəɜɐ'
# englisches r: vor einem Vokal wie deutsches r, sonst wie in „Uhr“
_R_RE = re.compile('R(?=[ˈˌ]*[' + _VOKAL + '])')

# Englische Buchstabennamen; * markiert, wo die Betonung sitzt
BUCHSTABEN = {
    'A': '*eɪ', 'B': 'b*iː', 'C': 's*iː', 'D': 'd*iː', 'E': '*iː', 'F': '*ɛf',
    'G': 'dʒ*iː', 'H': '*eɪtʃ', 'I': '*aɪ', 'J': 'dʒ*eɪ', 'K': 'k*eɪ',
    'L': '*ɛl', 'M': '*ɛm', 'N': '*ɛn', 'O': '*oʊ', 'P': 'p*iː', 'Q': 'kj*uː',
    'R': '*ɑːɹ', 'S': '*ɛs', 'T': 't*iː', 'U': 'j*uː', 'V': 'v*iː',
    'W': 'd*ʌbəljuː', 'X': '*ɛks', 'Y': 'w*aɪ', 'Z': 'z*iː',
}

_FREMD_RE = re.compile(r'\((\w+)\)(.*?)(?:\(de\)|$)')
_WORT = r'[\wÄÖÜäöüß]'


def englisch_zu_deutsch(laute, amerikanisch=True):
    """Englische Lautschrift auf die Laute der deutschen Stimme abbilden."""
    def ersetze(m):
        k = m.group(0)
        if k == 'ɑː' and amerikanisch:
            return 'ɔ'
        return _EN_DE_MAP[k]
    t = _EN_DE_RE.sub(ersetze, laute)
    return _R_RE.sub('r', t).replace('R', 'ɾ')


def espeak(sprache, text):
    espeakbridge.set_voice(sprache)
    return espeakbridge.get_phonemes(text)


class Aussprache:
    """Text -> Lautschrift für die Stimme, Satz für Satz."""

    def __init__(self, pfad=LISTE):
        espeakbridge.initialize(str(ESPEAK_DATA_DIR))
        self.englisch = {}
        self.anfang = {}
        self.buchstaben = set()
        self.deutsch = []
        self.cache = {}
        abschnitt = None
        with open(pfad, encoding='utf-8') as f:
            for zeile in f:
                zeile = zeile.strip()
                if not zeile or zeile.startswith('#'):
                    continue
                if zeile.startswith('[') and zeile.endswith(']'):
                    abschnitt = zeile[1:-1].strip()
                    continue
                wort, _, ersatz = (s.strip() for s in zeile.partition('='))
                ersatz = ersatz or wort
                if abschnitt == 'englisch':
                    self.englisch[wort] = ersatz
                elif abschnitt == 'wortanfang':
                    self.anfang[wort] = ersatz
                elif abschnitt == 'buchstabieren':
                    self.buchstaben.add(wort)
                elif abschnitt == 'deutsch':
                    self.deutsch.append(
                        (re.compile(r'(?<!' + _WORT + ')' + re.escape(wort) + r'(?!' + _WORT + ')'), ersatz))
        ganz = sorted(set(self.englisch) | self.buchstaben | set(self.anfang), key=len, reverse=True)
        anf = sorted(self.anfang, key=len, reverse=True)
        teile = []
        if ganz:
            teile.append(r'(?P<ganz>' + '|'.join(re.escape(w) for w in ganz) + r")(?P<s>s|'s|’s)?(?!" + _WORT + ')')
        if anf:
            teile.append(r'(?P<anfang>' + '|'.join(re.escape(w) for w in anf) + r')(?=[a-zäöüß])')
        self.muster = re.compile(r'(?<!' + _WORT + ')(?:' + '|'.join(teile) + ')') if teile else None

    def englisch_laute(self, wort):
        if wort not in self.cache:
            if wort in self.buchstaben:
                namen = [BUCHSTABEN[c] for c in wort.upper() if c in BUCHSTABEN]
                laute = ''.join(n.replace('*', 'ˈ' if i == len(namen) - 1 else 'ˌ')
                                for i, n in enumerate(namen))
            else:
                text = self.englisch.get(wort) or self.anfang.get(wort) or wort
                laute = ' '.join(p for p, _, _ in espeak('en-us', text) if p)
            self.cache[wort] = englisch_zu_deutsch(laute)
        return self.cache[wort]

    def deutscher_text(self, text):
        text = re.sub(r'\b(\d{1,2})\.\s?(' + MONATE + r')\b', datum, text)
        for muster, ersatz in SAY_RULES:
            text = re.sub(muster, ersatz, text)
        for muster, ersatz in self.deutsch:
            text = muster.sub(ersatz, text)
        return _ABK_RE.sub(abkuerzung, text)

    def saetze(self, text):
        """Liefert eine Liste von Sätzen, jeder als Lautschrift-Text."""
        saetze = []
        satz = []

        def dazu(laute, zeichen=''):
            if laute:
                if satz and not satz[-1].endswith(' '):
                    satz.append(' ')
                satz.append(laute)
            if zeichen:
                satz.append(zeichen)
                if zeichen in ',;:':
                    satz.append(' ')
                elif zeichen in '.!?':
                    fertig()

        def fertig():
            laute = ''.join(satz).strip()
            if re.search('[' + _VOKAL + ']', laute):
                saetze.append(laute)
            satz.clear()

        def deutsch(stueck):
            stueck = self.deutscher_text(stueck)
            # Satzzeichen am Anfang (z. B. nach einem englischen Namen) selbst setzen
            vorne = re.match(r'^[\s,;:.!?]*', stueck).group(0)
            for z in vorne:
                if z in ',;:.!?':
                    dazu('', z)
            stueck = stueck[len(vorne):]
            if not re.search(_WORT, stueck):
                for z in stueck:
                    if z in ',;:.!?':
                        dazu('', z)
                return
            for laute, zeichen, _ in espeak('de', stueck):
                # Wörter, die das Wörterbuch selbst als Englisch kennt
                laute = _FREMD_RE.sub(
                    lambda m: englisch_zu_deutsch(m.group(2), False) if m.group(1) == 'en' else m.group(2), laute)
                dazu(laute, zeichen)

        pos = 0
        if self.muster:
            for m in self.muster.finditer(text):
                deutsch(text[pos:m.start()])
                if m.group('ganz'):
                    laute = self.englisch_laute(m.group('ganz'))
                    if m.group('s'):
                        laute += 's'
                else:
                    laute = self.englisch_laute(m.group('anfang'))
                dazu(laute)
                pos = m.end()
        deutsch(text[pos:])
        fertig()
        return saetze


def with_stop(s):
    s = str(s or '').strip()
    return s if re.search(r'[.!?]$', s) else s + '.'


class Recorder:
    def __init__(self, voice, aussprache):
        self.voice = voice
        self.aussprache = aussprache
        self.config = SynthesisConfig(length_scale=1.0)
        self.rate = voice.config.sample_rate
        self.pcm = bytearray()
        self.unbekannt = set()

    @property
    def seconds(self):
        return len(self.pcm) / 2 / self.rate

    def pause(self, sec):
        self.pcm += b'\x00\x00' * int(self.rate * sec)

    def audio(self, laute):
        zeichen = list(unicodedata.normalize('NFD', laute))
        self.unbekannt.update(z for z in zeichen if z not in self.voice.config.phoneme_id_map)
        ids = self.voice.phonemes_to_ids(zeichen)
        wav = np.asarray(self.voice.phoneme_ids_to_audio(ids, self.config), dtype=np.float32).squeeze()
        spitze = float(np.max(np.abs(wav))) if wav.size else 0.0
        wav = wav / spitze if spitze > 1e-8 else np.zeros_like(wav)
        return (np.clip(wav, -1.0, 1.0) * 32767).astype(np.int16).tobytes()

    def say(self, text):
        for i, laute in enumerate(self.aussprache.saetze(str(text or ''))):
            if i:
                self.pause(PAUSE_SATZ)
            self.pcm += self.audio(laute)


def m4a_schreiben(pfad, pcm, rate):
    """16-Bit-Mono-PCM als AAC in eine M4A-Datei schreiben."""
    samples = np.frombuffer(bytes(pcm), dtype=np.int16)
    with av.open(pfad, 'w', format='ipod', options={'movflags': '+faststart'}) as box:
        spur = box.add_stream('aac', rate=rate)
        spur.layout = 'mono'
        spur.bit_rate = AAC_BITRATE
        stueck = 1024 * 32
        for i in range(0, len(samples), stueck):
            teil = samples[i:i + stueck].reshape(1, -1)
            frame = av.AudioFrame.from_ndarray(teil, format='s16', layout='mono')
            frame.sample_rate = rate
            frame.pts = i
            for paket in spur.encode(frame):
                box.mux(paket)
        for paket in spur.encode(None):
            box.mux(paket)


def main():
    model = sys.argv[1]
    src = sys.argv[2] if len(sys.argv) > 2 else 'newsletter_latest.json'
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join('_site', 'audio')

    with open(src, encoding='utf-8') as f:
        data = json.load(f)
    voice = PiperVoice.load(model)
    rec = Recorder(voice, Aussprache())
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

    os.makedirs(out, exist_ok=True)
    tmp = os.path.join(out, 'briefing.tmp.m4a')
    m4a_schreiben(tmp, rec.pcm, rec.rate)
    with open(tmp, 'rb') as f:
        daten = f.read()
    name = 'briefing-' + hashlib.sha1(daten).hexdigest()[:10] + '.m4a'
    os.replace(tmp, os.path.join(out, name))
    manifest = {
        'generiert': data.get('generiert', ''),
        'stimme': 'Thorsten (Piper, CC0)',
        'datei': 'audio/' + name,
        'dauer': round(rec.seconds, 2),
        'kapitel': chapters,
    }
    with open(os.path.join(out, 'briefing.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    if rec.unbekannt:
        print('Hinweis: unbekannte Laute übersprungen:', ' '.join(sorted(rec.unbekannt)))
    print(f'{len(chapters)} Meldungen, {rec.seconds / 60:.1f} Minuten, {len(daten) / 1e6:.1f} MB -> {name}')


if __name__ == '__main__':
    main()
