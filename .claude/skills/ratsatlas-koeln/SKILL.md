---
name: ratsatlas-koeln
description: Arbeitsweise im Repository ratsatlas-koeln (Ratsatlas Köln) – Abrufpolitik und Sperre der Kölner OParl-API, Pipeline mit Testdaten ausführen, Seite bauen und prüfen (Tests, Browser, axe), Konventionen zu Quellen, Lizenzen, Datenschutz und Hauskoordinaten, Veröffentlichung über Branch deploy und GitHub Pages. Verwenden bei jeder Änderung an pipeline/, site/, data/, tools/ oder den Workflows.
---

# ratsatlas-koeln – Arbeitsweise

Auftrag, Entscheidungen und offene Punkte stehen in `CLAUDE.md` (Abschnitte 2, 8, 9). Technik: `TECHNIK.md`. Abgeleitet aus dem Skill des Ratsatlas Bonn (`daimpad/ratsatlas-bonn`). Diese Datei beschreibt, **wie** im Repository gearbeitet wird.

## Grundsätze

- **Phasen:** Vor jeder Phase (CLAUDE.md 7) einen kurzen Plan vorlegen und auf Freigabe warten; jede Entscheidung des Auftraggebers mit Datum in CLAUDE.md Abschnitt 9 eintragen.
- **Quellentreu:** Jede angezeigte Angabe ist auf ihr Quellobjekt (OParl-ID) rückführbar. Abgeleitetes trägt `method`, `confidence`, `evidence`; Prozessschritte haben einen Evidenzstatus. Keine erfundenen URLs, Feldnamen oder Zahlen; Ungemessenes als offen kennzeichnen.
- **Abruf der Stadt:** Anfragen an Server der Stadt Köln nur über `pipeline/abruf.py` (eine Verbindung, ≥ 2 s Abstand, Zeitfenster 23–1 Uhr, Backoff bis Stunden, Verbindungsabbruch = mögliche Sperre, User-Agent mit Projektadresse). Gesperrt ohne `RATSATLAS_STADT_INFORMIERT=ja` (Repository-Variable). Aus der Arbeitsumgebung nie ohne ausdrückliche Freigabe abrufen, auch nicht einzelne Dateien von stadt-koeln.de oder offenedaten-koeln.de.
- **Datenschutz:** keine Wohnadressen natürlicher Personen. Hauskoordinaten (`strasse+hausnummer_punkt`) nur bei Verwaltungsvorlagen sowie politischen Anträgen und Anfragen (`geocode.hausnummer_punkt_erlaubt`; seit 10.11.2026 nur bei erkennbarer Vorlagenart, `geocode.VORLAGENART_PUNKT`, erkannte und nicht erkannte Arten im Log von `build` und in `check`), nie bei Anregungen und Beschwerden nach § 24 GO NRW oder Beratungen im Ausschuss für Bürgerbeteiligung, Anregungen und Beschwerden, nie neben einem Titel, den `maske.py` kürzt. Die Menge ohne Hauskoordinate bildet `geocode.sperrmenge` als Fixpunkt (verbundene Vorlagen samt `relatedPaper` aus `paper_related`, dieselbe Drucksache), eine Funktion für `build` und `check.erlaubnis`; Titelmaske und Volltextkette (`maske.kette`) rechnen mit derselben Funktion und denselben Beziehungen (`geocode.beziehungen`, `geocode.beziehungen_db`; Runde 20), keine eigene Graphlogik; Vererbung und OParl-Punkte (Stufe A) gesperrter Vorlagen höchstens auf Straßenabschnitt bzw. Stadtteil. Eingaben erkennt eine Funktion (`geocode.eingabe`, Vergleichstexte) für Punktregel und Titelmaske; `check` prüft beide Richtungen. Neue Regeln dazu immer in beiden über diese Funktion und mit Test in `tests/test_datenschutz_fixpunkt.py` (Fehler im Aufbau, den `check` meldet).
- **Volltexte:** bis zur Lizenzklärung keine Zitate, Auszüge oder PDFs im Repository, auf der Seite oder im Datenpaket.
- **Lizenzen:** Namensnennung „Datenquelle: Stadt Köln – offenedaten-koeln.de“ überall (`config.NAMENSNENNUNG`). Neue Quelle → `config.SOURCES`, `data/LICENSE-DATA.md`, README, Quellenzeile in `site/index.html`, Erklärung in `pipeline/technikseite.py` (Test `tests/test_workflows.py`).
- **Zusatzthemen aus Bonn:** bleiben im Code, abgeschaltet über `config.ZUSATZTHEMEN` (Pipeline) und `data-funktion` (Seite). Ganze Flächen tragen `data-freigabe` und fehlen ohne Freigabe im veröffentlichten HTML; Quellen in `connect-src` der CSP, die nur eine Funktion braucht, stehen in `seo.CSP_NUR_MIT_FREIGABE` (beides beim Bau in `pipeline/seo.py`, Runde 20). Freigabe einzeln durch den Auftraggeber.
- **Themenseiten:** Freigabe je Thema durch den Auftraggeber (Schlüssel in `config.THEMENSEITEN_FREIGEGEBEN` und Hauptschalter `ZUSATZTHEMEN["themenseiten"]`, beide gemeinsam), erst nach dem Prüfbogen mit echten Vorlagen (`python3 -I tools/themen_pruefbogen.py <entpacktes Datenpaket> <thema> <Ausgabeordner außerhalb jedes Git-Checkouts>`, im Gespräch durchgesehen; Ergebnis in `pruefung_text` und `pruefung_datum`). Freigegeben sind alle zehn Themen („verkehr“ am 25.11.2026, die übrigen neun am 27.11.2026). Zuordnung nur über Gremium (nur bei höchstens drei beratenden Ausschüssen, `Thema.tor_hoechstens`), Titelwörter und Folgevorlagen; Änderungen der Regeln mit erfundenen Titeln testen und am Datenpaket nachzählen (neue Treffer durchsehen). Der Prüfschalter `RATSATLAS_THEMEN_PRUEFUNG` wirkt nur mit Testdaten und steht nur in den beiden Bauten von `tests.yml` (erster Bau „aus“, zweiter mit allen zehn Schlüsseln `verkehr,bauen,umwelt,bildung,kinder,soziales,kultur,wirtschaft,sicherheit,beteiligung`); lokale Bauten mit Testdaten ohne `--themen` setzen ihn auf „aus“ (diese Testdaten haben die Tor-Ausschüsse der Themen nicht, etwa § 17, sonst Befund in `check`); Tests mit dem Testserver (`oparl`) schalten die Themenseiten aus, Tests mit Themenseiten setzen die Freigabe selbst. Mehr in `TECHNIK.md`, „Themenseiten“.
- **Testdaten:** `tools/testdaten.py` erzeugt erfundene Vorlagen („[Testdaten]“, `example.invalid`) nur für Entwicklung und Prüfung; nie veröffentlichen (`pages.yml` bricht ab).
- **Dokumentation:** `README.md` inhaltlich für Bürger:innen; Technisches in `TECHNIK.md`; Berichte je Phase in `inventur/BERICHT_phase*.md`, Ergebnisse je Phase als Zip-Paket, Audits als TSV.
- **Sprache:** Oberfläche, Kommentare und Commit-Nachrichten auf Deutsch, sachlich und ohne Superlative; „Stadtteil“ (nicht „Ortsteil“) in allem, was Leser:innen sehen. Interne Namen aus Bonn (`ortsteil_bez`, `BONN` als Pfadkonstante) bleiben bis zum gemeinsamen Kern.

## Pipeline

```bash
pip install -r requirements.txt pytest
export RATSATLAS_THEMEN_PRUEFUNG=aus   # Testdaten ohne Themenseiten (wie der erste Bau in tests.yml)
python tools/testdaten.py          # nur lokal, ohne Abruf
python -m pipeline build && python -m pipeline export && python -m pipeline package
python tools/seite_bauen.py && python -m http.server -d _site 8765
```

| Modul | Aufgabe |
|---|---|
| `abruf.py`, `sessionnet.py` | Abrufpolitik; SessionNet-Adapter ins Bonner Rohdatenformat, inkrementell, Abrufstatistik; Sperre und Zeitfenster gelten als „übersprungen“ |
| `geodaten.py` | Stadtteile, Stadtbezirke, Straßen- und Hausnummernverzeichnis aus den Kölner Geodaten (`python -m pipeline geo-koeln`) |
| `build.py`, `geocode.py`, `geo.py` | SQLite, Stufe A (`subLocality`), Stufe B (Straßen, Stadtteile, eindeutige Bezirksformen, Hausnummern), `district_from_committee` |
| `actors.py`, `process.py`, `topics.py` | Einreichende, Prozessschritte, Themen |
| `export.py`, `publish.py`, `paket.py` | Exporte `data/export/koeln/`, Feeds, Kalender, GeoJSON, DCAT, Audits, Datenpaket |
| `seo.py` und Seitenmodule | Gebiets-, Begriffs-, Feed- und Technikseite, Adressen aus `SITE_URL` |
| `dossier.py`, `prozessbild.py`, `mitwirken.py`, `themenseiten/` | Themenseiten (`thema/`), nur für freigegebene Themen |

## Prüfen vor jedem Push

1. `python -m pytest tests` (lokaler OParl-Testserver, keine Anfragen an die Stadt) und die Syntax aller Skripte unter `site`, `tests/browser` und `tools` wie im Schritt „Syntax der Webseite“ von `.github/workflows/tests.yml`: `node --check datei.js`, ES-Module (Zeile beginnt mit `import` oder `export`) mit `node --input-type=module --check < datei.js` (`node --check` allein meldet in Node 22 keinen Syntaxfehler in einem Modul).
2. Bei Änderungen an Verortung oder Akteuren: Tests mit erfundenen Titeln in `tests/test_geokodierung.py` ergänzen.
3. Bei Oberflächenänderungen: Die Browserprüfungen (`tests/browser/gremien.js`, `navigation.js`, `bedienung.js`, Prüfbogen; `themen.js` im zweiten Bau mit Testdaten) und `tools/wcag_pruefen.js` (axe-core, WCAG 2.1 A/AA, Tab-Reihenfolge und sichtbarer Fokus in 1440 × 900, 1024 × 768, 390 × 844 und 320 × 256) laufen im Job „browser“ von `tests.yml` und dürfen keinen Befund melden; lokal mit Testdaten und totem Proxy aufgerufen wie in `TECHNIK.md`, „Browserprüfungen in CI“.
4. `python tools/linkpruefung.py _site` meldet keine defekten inneren Links.

## Veröffentlichung

- Arbeitsbranch laut Sitzung; nach jedem Merge von `main` neu ansetzen; jede Änderung als Pull Request, Zusammenführen nur auf Wunsch des Auftraggebers.
- `.github/workflows/pages.yml`: Abruf (gesperrt bis zur Freigabe) → Build → Export → Paket → Seite → Branch `deploy` (ohne Zip, mit `.htaccess`) und Spiegel auf GitHub Pages mit Canonical auf `SITE_URL`.
- `kacheln.yml`: graue Kacheln im Branch `kacheln`; `live.yml` erst nach der Einrichtung in Plesk regelmäßig (`docs/PLESK.md`).
- Keine Zugangsdaten im Repository; Plesk richtet der Auftraggeber ein.
