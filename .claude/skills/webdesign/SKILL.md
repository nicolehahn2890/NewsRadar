---
name: webdesign
description: Design und Code-Änderungen an der NewsRadar-Webseite (index.html). Verwenden, wenn Nicole das Aussehen, Layout, Farben oder Funktionen der Web-App ändern möchte oder Bugs vermutet.
---

# NewsRadar Webseite — Design & Änderungen

Die ganze App ist eine einzige Datei: `index.html` im Repository-Root.
Sie lädt `newsletter_latest.json` und zeigt die News an. Gehostet über
GitHub Pages; veröffentlicht wird bei jedem Push auf `main` über den Workflow
`.github/workflows/seite.yml` (erzeugt dabei auch die Vorlese-Aufnahme).

## Design-System (Stand: Prisma-Glas, Dezember 2026)

Das komplette Design steckt **inline im `<style>`-Block von `index.html`**.
Nicoles Vorgabe beim Umbau: Glas behalten, aber edler; nicht nach typischem
KI-Design aussehen; das Prisma hochwertig ausarbeiten.

- **Bewusst vermieden (nicht wieder einbauen):** Playfair Display + DM Sans,
  lila Glow-Schatten, Emojis als Icons, flacher Regenbogen-Verlauf,
  Bonbon-Farbflecken im Hintergrund, große Segmented-Control oben.
- **Zwei Themes** über `data-theme` am `<html>`-Tag: `light` (Standard) und
  `dark`. Auswahl in `localStorage` (`nr-theme`), schon im `<head>` per
  Inline-Script gesetzt. Umschalter = kleiner Rund-Knopf oben rechts
  (`#theme-toggle`, Mond/Sonne). `<meta name="theme-color">` wird mitgeschaltet
  (`#eef0f4` hell / `#0b0e15` dunkel).
- **Design System in Claude:** „NewsRadar - Prisma-Glas“
  (https://claude.ai/artifact/DyhVKbzRTZAkth19ceDNRW) enthält dieselben Werte
  als Tokens plus 19 Bausteine (dort mit Präfix `nr-` in den Klassennamen).
  Wer Farben, Schriften oder Abstände hier ändert, passt dort `tokens.json`
  mit an – und umgekehrt.
- **Spektrum = Rubrik-Farben** (je Theme eigene Werte, hell dunkler für
  Kontrast; alle Textfarben erreichen ≥ 4,5:1 auf Hintergrund und Glas): `--c-teal` Börse & Gold, `--c-blue` Unternehmen, `--c-violet`
  KI-Branche, `--c-rose` Politik, `--c-green` Rex + „Heute". Aliase
  `--cat-ki` usw. `--spectrum` = Verlauf in Rubrik-Reihenfolge. Pro Section
  wird `--accent` gesetzt, Karten/Icons erben die Farbe.
- **Glas-Material:** `.nr-glass` (Grundfläche, neutrale mehrlagige Schatten
  `--shadow`/`--shadow-lift`, innerer Lichtrand `--glass-highlight`),
  `.nr-glass--frosted` (blickdichter, für Story-Karten), `--pill`, `--sm`,
  `.nr-glass--interactive` (Lift + Press).
  `.nr-glass--edge` = haarfeine Spektralkante (Licht, das sich an der
  Glaskante bricht): oben links feines Spektrum, unten rechts heller Reflex,
  per Maske auf 1px Rand begrenzt.
- **Hintergrund:** ruhige, entsättigte Farbschleier + feine SVG-Körnung
  (`.nr-aura::before/::after`).
- **Schriften:** *Newsreader* (Logo, Section-Titel, Schlagzeilen; für
  Nachrichten am Bildschirm entworfen) und *Schibsted Grotesk* (Text,
  Bedienelemente) über `<link>` von Google Fonts. Fließtext 15,5 px, keine
  automatische Silbentrennung.
- **Kopfbereich:** Kicker „Tägliches Briefing" + Theme-Knopf, Wortmarke
  „News**Radar**" („Radar" mit `.nr-prism-text`: abgestimmtes Spektrum mit
  langsamem Lichtlauf), Pixel-Rex (SVG, viewBox 0 0 19 18, identisch mit dem
  App-Icon, Farbe `#34c08a`) mit Radar-Ping, Spektrallinie, Datumszeile wie
  bei einer Zeitung. Quellen-Filter = eine wischbare Chip-Zeile; aktiver Chip
  in ruhigem Dunkelgrau (`--ink`).
- **Story-Karte:** Quelle in Rubrik-Farbe mit kurzem Strich, Etikett
  (`unternehmen` oder `land`), Schlagzeile, Text, Fußzeile mit Datum,
  grünem „Heute"-Badge und Knopf „Anhören".
- **Vorlesefunktion = fertige Aufnahme** (seit 3. Dezember 2026). Stimme
  „Thorsten“ (Piper, Modell `de_DE-thorsten-high`, Lizenz CC0, offline, kein
  Konto, 0 €). Nicole hat sie per Hörprobe ausgewählt.
  - **Nicht zurück zur Gerätestimme (Web Speech API)!** Safari gibt Webseiten
    nur die eingebaute Stimme „Anna“ (Schutz gegen Fingerprinting, WebKit-Bug
    203689/290497) – heruntergeladene Stimmen erscheinen nie. Nicole fand Anna
    unverständlich; zusätzlich rechnet Safari das Sprechtempo nicht linear um.
  - **Erzeugung:** `tools/vertonen.py` macht aus `newsletter_latest.json` eine
    **M4A (AAC, 48 kbit/s mono, `+faststart`, über PyAV `av`)** am Stück +
    `audio/briefing.json` mit Kapiteln
    (`rubrik`, `index`, `titel`, `start`, `ende` in Sekunden; Gesamt-`dauer`).
    Reihenfolge: Rubrik-Ansage, dann je Meldung Titel + Text, 1 s Pause
    zwischen Meldungen. Das Skript baut die Lautschrift selbst (nicht über
    `PiperVoice.synthesize`) und gibt sie per `phonemes_to_ids` an die Stimme.
  - **Aussprache englischer Wörter** (seit 3. Dezember 2026, Nicole: Firmen-
    namen und englische Begriffe klangen falsch). Ursache: Thorsten kennt nur
    deutsche Laute. Das Wörterbuch (espeak) schaltet bei Wörtern wie Google,
    Software, Deal selbst auf Englisch und lieferte Laute (ɹ, w, ð, ʌ …), die die
    Stimme nie gelernt hat → Nuscheln. Lösung in `tools/vertonen.py`: englische
    Lautschrift wird über `EN_DE` auf deutsche Laute abgebildet („wie ein
    deutscher Nachrichtensprecher“: w→v, θ→t, ð→d, æ→ä, amerikanisches ɑː ohne r
    → o wie in „Rock“). Gilt für espeaks eigene Englisch-Stellen (`(en)…(de)`)
    und für alle Einträge in **`tools/aussprache.txt`** (Abschnitte
    `[englisch]` – mit en-us gelesen, `[wortanfang]` – auch in Zusammen-
    setzungen wie „Cloudgeschäft“, `[buchstabieren]` – englische Buchstaben
    wie AWS, CEO, `[deutsch]` – Ersatzschreibweise wie KI → K-I). Groß-/Klein-
    schreibung zählt, Genitiv-s wird automatisch erkannt. **Neue Problemwörter
    nur dort eintragen** – Nicole will keine Wortlisten schreiben; sie nennt
    höchstens einzelne Wörter. Außerdem: „am 1. Januar“ → „am ersten Januar“,
    Fonds → „Fong“, Abkürzungen in Großbuchstaben werden buchstabiert (US →
    U-S, SEC, ETF …; Ausnahmen wie NATO, DAX in `ALS_WORT`).
    Prüfen: `Aussprache().saetze('Text')` zeigt die Lautschrift – das reicht
    für einzelne Wörter. Keine großen Testreihen: Nicole findet das bei
    solchen Kleinigkeiten übertrieben. (Die Lautzuordnung in `EN_DE` wurde
    einmalig per Whisper-Hörtest gewählt; nur bei grundsätzlichen Änderungen
    wiederholen – Download mit `HF_HUB_DISABLE_XET=1`.)
  - **Veröffentlichung:** Workflow `.github/workflows/seite.yml` läuft bei jedem
    Push auf `main`: stellt `_site/` zusammen (index.html, JSON, Icon), erzeugt
    die Aufnahme (Schritt mit `continue-on-error` – Seite geht auch ohne Audio
    online) und veröffentlicht per `actions/deploy-pages`. Die Aufnahme wird
    **nie committet** (`.gitignore`: `audio/`, `_site/`). GitHub Pages muss auf
    Source „GitHub Actions“ stehen. Neue Dateien, die die Seite braucht, im
    Schritt „Seite zusammenstellen“ mit kopieren!
  - **App:** `<audio id="nr-audio">` + Objekt `Reader`. `chapterFor(card)`
    ordnet Karte ↔ Kapitel über Rubrik + Index + Titel zu (passt die Aufnahme
    nicht, wird „Anhören“ ausgeblendet; ohne `briefing.json`: „Aufnahme noch
    nicht verfügbar“). „Briefing anhören“ mit Filter „Alle“ spielt die Datei
    am Stück (`continuous`, mit Rubrik-Ansagen); mit Quellen-Filter wird von
    Kapitel zu Kapitel gesprungen; „Anhören“ an einer Karte stoppt am
    Kapitelende. Start immer direkt im Tipp-Ereignis (`playFrom`), sonst
    blockiert iOS den Ton. Springen über `seekTo` → `seekTarget`: Ziel bleibt
    gesetzt und wird bei `loadedmetadata`/`canplay`/`playing`/`seeked`/
    `timeupdate` erneut versucht, bis die Position wirklich stimmt (max. 8 s,
    solange stumm). Nach Pause merkt sich `resumeAt` die Stelle; springt Safari
    beim Weiterhören zurück, geht es dorthin zurück.
    Zurück = Anfang der Meldung (nach > 3 s) bzw. vorige Meldung.
  - **Nicht zurück zu MP3!** Bis 4. Dezember 2026 war es MP3 (lameenc) ohne
    Längen-Kopf (Xing/Info). Das iPhone hielt die Datei für einen Live-Stream:
    Weiter-Pfeil, einzelne Meldung und Weiterhören nach Pause landeten immer
    bei Meldung 1 (Nicoles Meldung). Headless-Chromium kann kein AAC – für
    lokale Tests eine MP3-Kopie erzeugen und in `briefing.json` eintragen.
  - **Tempo:** `TEMPOS` 0,8–1,5 über `playbackRate` (linear, Tonhöhe bleibt),
    gespeichert in `nr-tempo`. Knopf „1× Tempo“ neben „Briefing anhören“ und
    `#p-rate` im Player öffnen das Fenster „Vorlese-Tempo“ (`#sheet`).
  - Sperrbildschirm: Titel/Rubrik über Media Session API, Vor/Zurück dort
    möglich. Die gelesene Karte bekommt `.is-reading` (umlaufender
    Prisma-Rand per `@property --nr-angle`) und wird ins Bild gescrollt.
    Ein Filterwechsel beendet das Vorlesen.
  - Von Nicole am 3. Dezember 2026 auf dem iPhone bestätigt: verständlicher
    als vorher, läuft bei gesperrtem Bildschirm weiter.
    Am 4. Dezember 2026 nach der Umstellung auf M4A bestätigt: Pause/Weiter,
    Weiter-Pfeil und einzelne Meldung funktionieren auf dem iPhone.
- `prefers-reduced-motion` schaltet alle Animationen ab.

## Stilregeln

- Eleganter Glas-Look beibehalten — kein grelles Redesign. Standard ist das
  **helle** Theme; Dunkel ist über den Umschalter erreichbar.
- Beide Themes immer mitdenken: Farben/Schatten über die `--glass-*`- und
  Text-Variablen (`--text-*`, `--shadow*`, `--c-*`) lösen, nie hart kodieren, sonst bricht eines der Themes.
- Mobile first: Nicole nutzt die Seite auf dem iPhone (Safari), max-width 720px.
- Alle Texte der Oberfläche auf Deutsch.
- **Kein** `apple-mobile-web-app-capable` / Standalone-Modus einbauen
  (Nicole will normales Safari-Verhalten; separater Speicher wäre die Folge).
- Story-Daten kommen NUR aus `newsletter_latest.json` — Struktur der Felder
  (`titel`, `text`, `quelle`, `datum_artikel`, `unternehmen`, bei Politik
  `land`) nicht ändern, die schreibt der tägliche News-Agent (siehe CLAUDE.md).
  Sections: `ki_stories`, `unternehmen_stories`, `boerse_stories`,
  `politik_stories`. Das Etikett oben rechts in der Karte zeigt `unternehmen`
  oder ersatzweise `land`.

## Bekannte Stolperfallen (bereits gefixt — nicht wieder einbauen)

- Datums-Strings IMMER mit `iso + 'T00:00:00'` parsen (siehe `formatDate`),
  sonst verrutscht das Datum je nach Zeitzone um einen Tag.
- Texte immer durch `escapeHtml()` schicken, bevor sie in `innerHTML` landen.
- JSON-Fetch mit Cache-Buster `?v=' + Date.now()` lassen, sonst zeigt
  Safari alte News.

## Testen vor dem Push (Pflicht)

1. JS-Syntax: **beide** `<script>`-Blöcke extrahieren (das frühe Theme-Script
   im `<head>` + das App-Script am Ende) und je `node --check` laufen lassen.
2. Browser-Test: In der Cloud-Umgebung ist Chromium + Playwright
   vorinstalliert (`require('playwright')` in Node). Seite über
   `python3 -m http.server` ausliefern, mit `devices['iPhone 13']` öffnen und
   Screenshots hell + dunkel ansehen. Prüfen: Datum, Filter-Chips, Anzahl
   Karten pro Section, Filter-Klick, Theme-Knopf (`data-theme`,
   `theme-color`, `localStorage('nr-theme')`), keine waagerechte Scrollleiste,
   keine Konsolenfehler.
3. Vorlesen testen: Aufnahme lokal erzeugen (venv mit `piper-tts==1.8.0`
   und `av==19.0.2`, Modell von huggingface.co – Host ist in der Cloud-Umgebung
   freigegeben), `_site/` wie im Workflow zusammenstellen und über einen
   Server **mit Range-Unterstützung** ausliefern (`python3 -m http.server`
   kann das nicht – dann klappt das Springen nicht). Headless-Chromium spielt
   kein AAC → MP3-Kopie zum Testen (siehe oben). Safari-Verhalten simulieren:
   `currentTime`-Setter per `addInitScript` die ersten Sprünge ignorieren
   lassen. Durchspielen: ganzes Briefing, weiter/zurück, Pause, Tempo,
   Einzel-Karte bis Kapitelende, Quellen-Filter mit mehreren Meldungen,
   Fall ohne `audio/briefing.json`.
4. `python3 -c "import json; json.load(open('newsletter_latest.json'))"`.

## Veröffentlichen

- Direkt auf `main` committen und pushen (NIEMALS Branch/PR — siehe CLAUDE.md).
- Wenn der Push abgelehnt wird ("fetch first"): der tägliche News-Agent hat
  parallel gepusht → `git fetch origin main && git rebase origin/main`,
  dann erneut pushen.
- Nach dem Push `git log origin/main -1` prüfen. Die Seite ist erst nach dem
  Workflow-Lauf (ca. 3–6 Min.) aktuell; Status über
  `gh api repos/nicolehahn2890/NewsRadar/actions/runs?per_page=3`.
- Nicole das Ergebnis in einfachen Worten beschreiben (sie ist keine
  Entwicklerin) und an den Link erinnern:
  https://nicolehahn2890.github.io/NewsRadar/
