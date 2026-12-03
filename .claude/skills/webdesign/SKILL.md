---
name: webdesign
description: Design und Code-Änderungen an der NewsRadar-Webseite (index.html). Verwenden, wenn Nicole das Aussehen, Layout, Farben oder Funktionen der Web-App ändern möchte oder Bugs vermutet.
---

# NewsRadar Webseite — Design & Änderungen

Die ganze App ist eine einzige Datei: `index.html` im Repository-Root.
Sie lädt `newsletter_latest.json` und zeigt die News an. Gehostet über
GitHub Pages, gelesen wird **ausschließlich vom `main`-Branch**.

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
- **Vorlesefunktion** (Web Speech API, Stimme des Geräts, kein Zusatzdienst):
  Knopf „Briefing anhören" mit Anzahl + geschätzter Dauer (155 Wörter/Min.),
  daneben Regler-Knopf (`#listen-settings`) für das Fenster **„Stimme &
  Tempo"** (`#sheet`, fährt von unten hoch; öffnet auch über den Tempo-Knopf
  `#p-rate` im Player). Schwebende Player-Leiste unten (zurück/weiter; Pause;
  Schließen; Spektral-Fortschrittsbalken), „Anhören" an jeder Karte liest nur
  diese Meldung.
  - **Tempo:** Stufen `TEMPOS` 0,8–1,5 (gespeichert in `nr-tempo`; der alte
    Schlüssel `nr-rate` wird absichtlich ignoriert). **Safari/iPhone rechnet
    das Tempo nicht linear um** (WebKit `mapSpeechRateToPlatformRate`:
    1,25 → Apple-Wert 0,625 statt 0,5 = mehr als doppelt so schnell; Nicole
    hat das als unverständlich gemeldet). Darum stauchen `APPLE_SPEECH` +
    `engineRate()` die Werte dort (1 + 0,25·log2(Tempo), z. B. 1,2 → 1,066).
    Die Formel ist geschätzt – wenn Nicole Stufen als zu groß/klein meldet,
    den Faktor 0,25 anpassen. Nie wieder rohe Werte wie 1,25 an iOS geben.
  - **Stimme:** `pickVoice()` sortiert deutsche Stimmen nach `voiceQuality()`
    (Premium > Erweitert > Standard > Einfach/`super-compact` > Roboterstimme/
    `eloquence`: Eddy, Flo, Grandma/Abuela …). Safari liefert laut WebKit auch
    die Minimal-Stimmen (`speechVoicesIncludingSuperCompact`); Siri-Stimmen
    gibt es für Webseiten nicht. Eigene Auswahl in `nr-voice` (voiceURI oder
    `system` = Gerätestandard). Jede Änderung spielt sofort eine Hörprobe
    bzw. startet beim Vorlesen den aktuellen Satz neu. Die gelesene Karte bekommt `.is-reading` (umlaufender Prisma-Rand
  per `@property --nr-angle`) und wird ins Bild gescrollt. Text wird in Sätze
  zerlegt, Abkürzungen werden ausgeschrieben (`SAY_RULES`). Pause = Abbruch +
  Neustart des Satzes (robuster als `speechSynthesis.pause()` auf iOS).
  Bildschirm-Wachhaltung über Wake Lock API, Neustart nach Rückkehr in den Tab.
  Ein Filterwechsel beendet das Vorlesen. Ohne Speech-API: Klasse `no-tts`
  am `<body>` blendet alles Vorlese-UI aus.
  Ungeprüft auf echtem iPhone: ob das Vorlesen bei gesperrtem Bildschirm
  weiterläuft (Vermutung: nein).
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
3. Vorlesen testen: `speechSynthesis` und `SpeechSynthesisUtterance` per
   `addInitScript` durch eine Attrappe ersetzen (Headless-Chromium hat keine
   Stimmen), dann ganzes Briefing, weiter/zurück, Tempo, Pause, Einzel-Karte
   und Filterwechsel durchspielen.
4. `python3 -c "import json; json.load(open('newsletter_latest.json'))"`.

## Veröffentlichen

- Direkt auf `main` committen und pushen (NIEMALS Branch/PR — siehe CLAUDE.md).
- Wenn der Push abgelehnt wird ("fetch first"): der tägliche News-Agent hat
  parallel gepusht → `git fetch origin main && git rebase origin/main`,
  dann erneut pushen.
- Nach dem Push `git log origin/main -1` prüfen.
- Nicole das Ergebnis in einfachen Worten beschreiben (sie ist keine
  Entwicklerin) und an den Link erinnern:
  https://nicolehahn2890.github.io/NewsRadar/
