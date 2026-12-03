"""Dokumente (PDF-Köpfe): federführende Dienststelle aus dem Kopf der Verwaltungsvorlagen („Dezernat, Dienststelle“,
CLAUDE.md 5.3). Gebaut und getestet, aber abgeschaltet (Entscheidung des Auftraggebers 13.11.2026): Der Auftraggeber
ruft die Stadt vorher an; danach ist die erste Nacht mit Dokumenten der Test mit höchstens 100 Dateien (ERSTE_NACHT, im
Code, Entscheidung 17.11.2026 (3)), später gelten 300 je Nacht (Entscheidung 13.11.2026 (c)).

Freigabe: keine Anfrage ohne RATSATLAS_STADT_INFORMIERT=ja UND RATSATLAS_PDF_FREIGEGEBEN=ja (Repository-Variablen,
auch für lokale Testserver). Ohne beide schreibt der Schritt nichts (weder Zustand noch Abrufstatistik): Nächte ohne
Freigabe sind in Anfragen und Abrufzustand gleich wie ohne diesen Schritt.

Abrufpolitik: dieselbe wie beim Abruf der Metadaten (pipeline/abruf.py, `get_datei` teilt Abstand, Zeitfenster,
Zählwerk und Fehlerbehandlung mit `get_json`): eine Verbindung, mindestens 2 s Abstand, im nächtlichen Lauf fest 20 s
wie beim Abruf (RATSATLAS_ABSTAND im Dokumentschritt von pages.yml, Entscheidung 15.11.2026; ein eigener Prozess nach
dem Abrufschritt; der Abstand zählt ab dem Start des Prozesses, also auch zur letzten Anfrage des Abrufs), Zeitfenster
23–1 Uhr vor jedem Versuch, User-Agent mit RATSATLAS_KONTAKT (Pflicht), keine Weiterleitung, 401/403 sofortiger
Abbruch (HTTP 404 und 410 auf eine Datei: unten, „Fehlende Dateien“), 429/5xx Pausen nie über das Fenster hinaus.
Vor der ersten Anfrage gelten dieselben Pausen wie für den Abruf (sessionnet._pause_grund: 12-Stunden-Regel nach
jedem Abbruch, auch einem des Abrufs in dieser Nacht, Retry-After, sieben Tage nach drei Nächten mit möglicher
Sperre). Vorrang der Metadaten: Der Schritt läuft nach dem Abruf und nur, wenn dieser in derselben Nacht vollständig
war (`abruf_ok` in STAND.json; lokal genügt ein `abruf_ok`).
Abbrüche vermerkt er im selben Zustand (zustand_abruf.json): `letzter_abbruch` (kein weiterer Lauf in derselben
Nacht, auch kein Abruf), `sperre_verdacht` nach sessionnet.moegliche_sperre, `nicht_vor` aus einem Retry-After,
`tlsfehler`; dazu eigene Zählung unter `dokumente.verdacht` (Nächte mit möglicher Sperre beim Dokumentabruf, nach drei
Nächten sieben Tage keine Dokumente; zurückgesetzt nach einem Lauf ohne Abbruch mit mindestens einer gelesenen Datei),
weil ein vollständiger Abruf der Metadaten `sperre_verdacht` jede Nacht zurücksetzt. Das Ende des Zeitfensters ist
kein Fehler. Je Datei höchstens LESEFRIST Sekunden ab dem Senden für Verbindungsaufbau, Kopf und Inhalt (Wächter in
abruf.get_datei, auch bei tröpfelnder Antwort; Prüfung dok-f).

Fehlversuche je Datei (Prüfung dok-f, bestätigt als Entscheidung 13.11.2026 (b)): Ein Abbruch, der an der Datei liegen
kann (HTTP 401, 403, 429, Weiterleitung, „aufgegeben“ nach 429/5xx, Zeitüberschreitung, Lesefrist, abgeschnittene
Antwort), und `fehler_pruefung` (der Prüfprozess scheiterte) werden zur Datei vorläufig vermerkt (Status
`abbruch_<Art>` bzw. `fehler_pruefung`, Zähler `fehlversuche`). Die Sperrlogik bleibt dabei unverändert (Abbruch der
Nacht, gemeinsame und eigene Zählung). In der nächsten Nacht steht die Datei hinter allen anderen (so hält eine einzelne
Datei mit dauerhaftem Fehler die älteren nicht auf); nach FEHLVERSUCHE_GRENZE Nächten ohne Ergebnis wird sie nicht mehr
angefragt, bis sich ihre Merkmale ändern. Abbrüche der Ausführungsumgebung (tls, proxy) zählen nicht zur Datei.

Fehlende Dateien (Entscheidung 17.11.2026 (2)): HTTP 404 oder 410 auf eine einzelne Datei liegt an der Datei, nicht an
einer Sperre. Die Datei wird wie bisher endgültig vermerkt (`http_404`, `http_410`, erneut erst nach einer Änderung
ihrer Merkmale), dann geht es mit der nächsten Datei weiter (im festen Abstand, ohne `letzter_abbruch`). Die fünfte
solche Antwort derselben Nacht (GRENZE_FEHLENDE_DATEI, nicht über Variablen einstellbar; gezählt im Zustand unter
`dokumente.fehlende` zur Nacht in `dokumente.nacht`, ein zweiter Lauf derselben Nacht zählt weiter) beendet den Schritt
für diese Nacht wie vorher eine einzelne 404: Abbruch der Art `http` mit `letzter_abbruch` (12-Stunden-Regel), keine
Nacht mit möglicher Sperre; die Warnung nennt den Grund (vielleicht hat sich die Form der Adressen geändert). Nur hier:
abruf.get_datei, get_json und der Abruf der Metadaten brechen bei 404 weiter sofort ab. Jede Datei zählt wie bisher
zur Obergrenze.

Probe der accessUrl (Entscheidung 03.12.2026 (1), nach der Nacht zum 3.12.2026 mit fünf Antworten 404 auf
`downloadUrl`): Endet die Anfrage auf `downloadUrl` einer Datei mit HTTP 404 oder 410, endet die Nacht damit nicht
(weniger als GRENZE_FEHLENDE_DATEI) und hat die Datei eine `accessUrl`, die in der Vergleichsform _adresse anders
lautet und auf dem Host der OParl-API liegt (auf_oparl_host), wird direkt danach genau einmal je Nacht (über alle
Dateien und Läufe; vermerkt im Zustand unter `dokumente.probe_accessurl` vor dem Senden) die `accessUrl` derselben
Datei angefragt, nach derselben Abrufpolitik (abruf.get_datei) und mit demselben Prüfprozess. Vermerkt werden nur
HTTP-Code, Ergebnis der Prüfung (Status, Trefferart, ob eine Kennung erkannt wurde) und die Form beider Adressen
(adressform: Ziffernfolgen als „N“, aus der Query nur die Namen), im Zustand und als eine Zeile im Log. Die Probe zählt
nicht zur Obergrenze (eine Anfrage zusätzlich je Nacht); eine Antwort 404 oder 410 der Probe zählt zur Grenze der
fehlenden Dateien, ein Erfolg nicht. Der Eintrag der Datei bleibt `http_404` bzw. `http_410`, der Schritt fragt weiter
`downloadUrl` vor `accessUrl` an (kein Wechsel ohne Entscheidung des Auftraggebers). Andere Abbrüche der Probe wirken
wie bei jeder Datei (Zeitfenster, Sperrsignale, Abbruch der Nacht), ohne den Eintrag der Datei zu ändern. Dazu nennt
das Log ohne Anfrage die Verteilung der Adressformen über die Auswahl (adressformen_text).

Obergrenze: höchstens 300 Dateien je Nacht (HOECHSTENS_VORGABE, Entscheidung 13.11.2026 (c), Brief an die Stadt
Punkt 4); RATSATLAS_PDF_MAX kann sie nur senken (leer oder nicht gesetzt: 300; über 300: 300; 0, negativ oder
unlesbar: keine Anfrage; Prüfung stj). Erste Nacht mit Dokumenten (Entscheidung 17.11.2026 (3)): Solange
data/raw/dokumente_koepfe.jsonl keinen Eintrag aus einer früheren Nacht enthält, gelten höchstens ERSTE_NACHT = 100
Dateien, gleich was RATSATLAS_PDF_MAX sagt (wirksam: das Kleinere). Gezählt wird jede Datei, für die eine Anfrage
beginnt, im Zustand (`dokumente.nacht`, `dokumente.dateien`; Nacht = 12 Uhr bis 12 Uhr Ortszeit), vor dem Senden: Ein
zweiter Lauf in derselben Nacht (Push, Knopfdruck) liest nur den Rest, in der ersten Nacht also zusammen höchstens 100.

Auswahl (ohne Anfrage, aus papers.jsonl, organizations.json und beratungen.jsonl; fehlt eine der drei Dateien, keine
Anfrage): je Verwaltungsvorlage höchstens eine Datei: die Hauptdatei (`mainFile`); fehlt sie (in Köln bei allen rund
43.000 Vorlagen des vollständigen Abrufs; Prüfung stj), eine Datei aus `auxiliaryFile` nach Regel B (Entscheidung
17.11.2026 (1), ergänzt 13.11.2026 (a)): unter den PDF-Dateien (laut `mimeType`, ohne ihn nur mit der Endung „.pdf“) in
der Reihenfolge der Quelle zuerst die erste, deren `name` oder `fileName` die eigene Drucksache trägt (1234/2026,
1234-2026, 1234_2026); sonst die erste mit dem Wort „Vorlage“ (auch als Wortteil), deren Namen keine andere Nummer der
Form NNNN/JJJJ tragen (_fremde_nummer: eine Jahresspanne wie „2025/2026“ ist keine Nummer, Monat und Jahr eines
Datums wie „17-11-2026“ auch nicht, eine Nummer mit „AN/“ davor immer eine andere, auch „an/“ oder „AN “); sonst die
erste PDF-Datei, die dabei nicht übergangen wurde (Entscheidung 17.11.2026 (6): nie die Datei mit dem Wort „Vorlage“
und der Nummer einer anderen Drucksache; bleibt keine, wird für die Vorlage keine Datei gelesen, Grund
„nur_uebergangen“) (datei_wahl; Herkunft `quelle` im Eintrag). Welcher Zweig die Datei bestimmt hat (ZWEIGE: eigene
Drucksache, Wort „Vorlage“, erste übrige PDF-Datei) und die Hinweise (HINWEISE, je Vorlage: ob eine Datei mit dem Wort
„Vorlage“ wegen einer anderen Nummer übergangen wurde, und ob die über „Vorlage“ gewählte Datei auch das Wort
„Anlage“ trägt) zählen Log und Abrufstatistik (nur Zahlen). Nur Verwaltungsvorlagen der laufenden
Wahlperiode (Entscheidung 17.11.2026 (4)): Datum (`date`, fehlt es oder ist es unlesbar `created`; als Kalendertag in
Ortszeit Köln) ab AB_DATUM = 01.11.2025; ohne lesbares Datum keine Datei; ältere Jahre erst nach eigener Entscheidung
und Absprache mit der Stadt (nicht über Variablen einstellbar). Verwaltungsvorlagen: Drucksache NNNN/JJJJ und
Vorlagenart der Verwaltung (actors.VERWALTUNG_TYPES, nicht actors.EINWOHNER_TYPES, als Zeichenkette geliefert). Nie:
Vorlagen ohne Erlaubnis für Hauskoordinaten oder in der Titelmaske (gesperrt(): dieselben Funktionen und Angaben wie
build und check: geocode.punkt_ausschluss mit Eingaben, Vorlagen natürlicher Personen, Ausschuss für Anregungen und
Beschwerden, nicht erkennbare Vorlagenart, maske.py; Fixpunkt geocode.sperrmenge; Titelmaske maske.kette), nicht
öffentliche Beratungen
(`public` weder true noch fehlend) und Sammellisten nichtöffentlicher Punkte, und keine Datei, die auch bei einer
solchen Vorlage steht (Hauptdatei oder Anlage), auch bei einer ausgelassenen (ohne Drucksachennummer oder als gelöscht
gemeldet) und auch unter einer anderen Kennung mit derselben Adresse (Kennung, downloadUrl und accessUrl in der
Vergleichsform _adresse; Prüfung dok2). Gezählt werden Vorlagen ohne PDF-Datei (weder `mainFile` noch eine
PDF-Datei in `auxiliaryFile`) und Vorlagen, deren PDF-Dateien alle übergangen wurden. Nur Adressen auf dem Host der
OParl-API (config.OPARL_BODY: Schema, Host und Port gleich; `downloadUrl`, sonst `accessUrl`), nur PDF laut `mimeType`
(falls angegeben), höchstens MAX_BYTES laut `size`; eine gewählte Anlage, die daran scheitert, wird nicht durch eine
andere ersetzt. Neueste zuerst (Datum der Vorlage, dann `created`), Dateien mit Fehlversuch dahinter; die Obergrenze je
Nacht gilt für Haupt- und Anlagedateien zusammen. Schon verarbeitete Dateien (auch mit endgültigem Fehler) nur erneut,
wenn sich `modified`, `size`, `accessUrl` oder `downloadUrl` der Datei oder ihre Herkunft geändert haben (eine Anlage,
die zur Hauptdatei wird, einmal neu).

Verarbeitung: Vor der ersten Anfrage einer Nacht prüft ein Selbsttest den Prüfprozess an einer eingebauten Probedatei
mit erfundenem Kopf (`selbsttest`); liefert er nicht das erwartete Ergebnis (pypdf fehlt in der isolierten Umgebung,
eine andere Version antwortet anders, Absturz), geht keine Anfrage hinaus (Warnung). Die Antwort bleibt im
Arbeitsspeicher (höchstens MAX_BYTES, Lesefrist LESEFRIST), wird nie auf die Platte geschrieben und nach der Prüfung
verworfen, auch bei einem Fehler. Geprüft wird in einem eigenen Prozess
(pipeline/pdfkopf.py, `python -I`, ohne Umgebungsvariablen außer PATH, Grenzen für Speicher, Rechenzeit, Dateien und
Speicherabzüge, Frist PRUEF_FRIST; nur Seite 1 mit pypdf, keine externen Werkzeuge); er gibt nur Status, Trefferart,
Kennung und den Namen einer Fehlerklasse zurück, nie Text. Gespeichert wird je Datei nur Abgeleitetes in
data/raw/dokumente_koepfe.jsonl (config.DOKUMENTE; im Zwischenspeicher des Workflows wie die übrigen Rohdaten, nicht
im Repository, nicht auf der Seite, nicht im Datenpaket): OParl-Kennung der Datei und der Vorlage, SHA-256, Größe,
Zeitpunkt, Kennung, Trefferart, Status, Fehlerklasse, Zahl der Fehlversuche, Herkunft (`quelle`: mainFile oder
auxiliaryFile) und die Merkmale der Datei zur Erkennung von Änderungen (`modified`, `size`, `accessUrl`, `downloadUrl`
aus den Metadaten). Jeder Eintrag wird vor dem Schreiben und beim Lesen gegen feste Formen geprüft (FELDER,
pdfkopf.KENNUNG_FORM). Log und Abrufstatistik nennen nur Zahlen.

Verwendung: build übernimmt die Kennung als Federführung nur ohne `underDirectionOf`, nur für die Datei, die jetzt für
die Vorlage gilt, mit derselben Herkunft wie beim Lesen (kopf_der_vorlage), nur für Verwaltungsvorlagen wie in der
Auswahl und nur bei Vorlagen mit Erlaubnis für Hauskoordinaten (actors.responsibilities, pdfkopf.VERWENDUNG): aus
`mainFile` Methode „pdf_kopf“, Konfidenz „mittel“ bzw. „niedrig“ nach Trefferart, Fundstelle „Kopf der Vorlage (S. 1):
<Kennung>“; aus `auxiliaryFile` Methode „pdf_kopf_anlage“, Konfidenz eine Stufe niedriger („niedrig“; die
ausgeschriebene Form, aus der Hauptdatei schon „niedrig“, wird aus einer Anlage nicht übernommen), Fundstelle „Kopf der
Anlage (S. 1): <Kennung>“. Erscheint später die Hauptdatei oder ändert sich die Wahl unter `auxiliaryFile`, gilt das
alte Ergebnis nicht mehr; die neue Datei wird gelesen. Die Kennung bleibt ohne Organisation der OParl-Daten; Dezernat
und Dienststelle ordnet `export` über die Ämtertabelle zu (pipeline/aemter.py: `zuordnen` mit Kennung und Datum der
Vorlage), die Seite zeigt die Kennung und darunter diese Zuordnung.
"""
import hashlib
import json
import os
import posixpath
import re
import signal
import subprocess
import sys
import urllib.parse
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

from . import abruf, actors, config, geocode, maske, pdfkopf, sessionnet, volltext
from .fetch import _now, _write

FREIGABE = "RATSATLAS_PDF_FREIGEGEBEN"
HOECHSTENS = "RATSATLAS_PDF_MAX"
HOECHSTENS_VORGABE = 300
# erste Nacht mit Dokumenten (kein Eintrag in config.DOKUMENTE aus einer früheren Nacht): höchstens so viele Dateien,
# gleich was RATSATLAS_PDF_MAX sagt (Entscheidung 17.11.2026 (3); Brief an die Stadt, Punkt 4)
ERSTE_NACHT = 100
# HTTP 404 oder 410 auf eine Datei: dateibezogen, weiter mit der nächsten; die GRENZE_FEHLENDE_DATEI-te Antwort dieser
# Art in derselben Nacht beendet den Schritt wie vorher eine einzelne (Entscheidung 17.11.2026 (2)); keine Variable
FEHLENDE_DATEI_HTTP = (404, 410)
GRENZE_FEHLENDE_DATEI = 5
# Probe der accessUrl nach HTTP 404/410 auf downloadUrl: höchstens eine je Nacht (Entscheidung 03.12.2026 (1)); Eintrag
# im Zustand unter `dokumente`, und Formen der Adressen in Log und Zustand (adressform)
PROBE = "probe_accessurl"
FORMEN_IM_LOG = 8   # Adressformen je Zeile der Verteilung (adressformen_text), der Rest zusammengefasst
RE_ZIFFERN = re.compile(r"\d+")   # alle Ziffern (auch außerhalb von ASCII)
# Rückstand nur aus der laufenden Wahlperiode: Verwaltungsvorlagen mit Datum ab dem 01.11.2025 (Beginn der Wahlperiode
# des Rates in NRW; Entscheidung 17.11.2026 (4)); ältere Jahre erst nach eigener Entscheidung und Absprache mit der
# Stadt, daher keine Variable
AB_DATUM = date(2025, 11, 1)
MAX_BYTES = 25_000_000           # je Datei (laut size, Content-Length und gelesen)
LESEFRIST = 120                  # Sekunden für eine ganze Antwort ab dem Senden (darüber: mögliche Sperre)
PRUEF_FRIST = 60                 # Sekunden für den Prüfprozess (Wanduhr)
PRUEF_CPU = 30                   # Sekunden Rechenzeit im Prüfprozess
PRUEF_SPEICHER = 1 << 30         # Adressraum des Prüfprozesses (1 GiB)
VERDACHT_NAECHTE = 3
VERDACHT_PAUSE = timedelta(days=7)
# Nächte ohne Ergebnis für dieselbe unveränderte Datei (vorläufiger Status), danach zurückgestellt bis zu einer Änderung
FEHLVERSUCHE_GRENZE = 2
SCHLUESSEL = "dokumente"         # Eintrag im Zustand (zustand_abruf.json)
RE_VERWALTUNGSVORLAGE = re.compile(r"^\d{1,4}/\d{4}$")
# Felder eines Eintrags in config.DOKUMENTE; nichts sonst wird geschrieben
FELDER = ("file", "paper", "quelle", "sha256", "groesse", "zeit", "kennung", "trefferart", "status", "fehlerart",
          "fehlversuche", "modified", "size", "accessUrl", "downloadUrl")
MERKMALE = ("modified", "size", "accessUrl", "downloadUrl")
# Herkunft der gelesenen Datei: die Hauptdatei oder, wenn sie fehlt, eine Datei aus `auxiliaryFile` (Entscheidung
# 13.11.2026 (a)); bestimmt Methode und Konfidenz der Federführung (pdfkopf.VERWENDUNG)
QUELLEN = ("mainFile", "auxiliaryFile")
# Name einer Datei in auxiliaryFile, der sie als Vorlage ausweist: das Wort „Vorlage“, auch als Wortteil
# („Beschlussvorlage“), in beliebiger Schreibung (daneben die Drucksache, _drucksache_muster)
RE_VORLAGE_WORT = re.compile(r"vorlage", re.I)
# Zweige der Regel B unter auxiliaryFile (datei_wahl, Entscheidung 17.11.2026 (1)) und Hinweise, nur als Zahlen in Log
# und Abrufstatistik (Prüfung stj): Ob die Regel die Vorlage selbst trifft, soll die Testnacht zeigen. Hinweise, je
# Vorlage höchstens einmal gezählt (auch wenn mehrere Dateien übergangen wurden; Prüfung stk): „uebergangen“ (eine
# Datei mit dem Wort „Vorlage“ trug eine andere Nummer und wurde übergangen; Zweige „vorlage“ und „erste“; bleibt keine
# andere PDF-Datei, wird keine gelesen und die Vorlage zählt unter GRUENDE „nur_uebergangen“, Entscheidung
# 17.11.2026 (6)), „auch_anlage“ (die über „Vorlage“ gewählte Datei trägt auch das Wort „Anlage“; Zweig „vorlage“)
ZWEIGE = {"drucksache": "mit eigener Drucksache", "vorlage": "mit dem Wort „Vorlage“", "erste": "erste übrige PDF-Datei"}
HINWEISE = {"uebergangen": ("Vorlagen mit einer wegen anderer Nummer NNNN/JJJJ übergangenen Datei mit dem Wort "
                            "„Vorlage“"),
            "auch_anlage": "über das Wort „Vorlage“ gewählt und auch mit dem Wort „Anlage“"}
# das Wort „Anlage“ am Wortanfang („Anlage 2“, „Anlagen“, nicht „Grünanlage“), nur für den Hinweis „auch_anlage“
RE_ANLAGE_WORT = re.compile(r"\banlage", re.I)
# „AN“ vor einer Nummer, wie in der Drucksache AN/NNNN/JJJJ eines Antrags oder einer Anfrage: ohne Buchstaben davor
# (auch nach „_“ wie in „Antrag_AN_1234_2026“, nicht „Plan 1234/2026“), in beliebiger Schreibung, mit „/“, „-“ oder
# „_“, auch mit einem Leerzeichen davor, oder nur mit einem Leerzeichen („AN/“, „an-“, „AN /“, „AN “; Prüfung stk).
# Eine Form je Eintrag, damit _drucksache_muster daraus Lookbehinds fester Breite bilden kann
AN_FORMEN = ("[/_-]", " [/_-]", " ")
RE_AN = r"(?<![^\W\d_])(?i:an)(?:" + "|".join(AN_FORMEN) + ")"
# Nummer der Form NNNN/JJJJ (auch mit „-“ oder „_“) in einem Dateinamen (_fremde_nummer), mit „AN/“ davor (RE_AN) als
# eigene Gruppe: die Nummer eines Antrags oder einer Anfrage; eine Jahresspanne wie „2025/2026“ (Schul- oder
# Haushaltsjahr) zählt nicht als Nummer, Monat und Jahr eines Datums auch nicht (_im_datum)
RE_NUMMER = re.compile(r"(?<![0-9])(?P<an>" + RE_AN + r")?(?P<nummer>\d{1,4})[/_-](?P<jahr>(?:19|20)\d{2})(?![0-9])")
# Tag eines Datums direkt vor einer höchstens zweistelligen Nummer: „17-11-2026“, „17_11_2026“, „1.11/2026“ sind Tag,
# Monat und Jahr, keine Nummer NNNN/JJJJ (_im_datum, Prüfung stk). Monat und Jahr ohne Tag („Stand 11/2025“) zählen
# weiter als Nummer: Ob Kölner Drucksachen in Dateinamen immer vierstellig stehen, ist ungemessen (TECHNIK.md)
RE_TAG_DAVOR = re.compile(r"(?<![0-9])[0-9]{1,2}[./_-]$")
# Status je Datei: aus dem Prüfprozess (pdfkopf.STATUS) oder vom Abruf
STATUS = (*pdfkopf.STATUS, "zeitueberschreitung", "fehler_pruefung", "zu_gross", "kein_pdf", "adresse")
RE_HTTP_STATUS = re.compile(r"http_[1-5]\d\d")
# vorläufige Status (Fehlversuch, die Datei kommt in einer späteren Nacht wieder dran): Abbruch, der an der Datei
# liegen kann, und ein gescheiterter Prüfprozess
RE_ABBRUCH = re.compile(r"abbruch_(?:sperre|aufgegeben|weiterleitung|http_[1-5]\d\d)")
VORLAEUFIG = ("fehler_pruefung",)
RE_SHA256 = re.compile(r"[0-9a-f]{64}")
# Gründe, aus denen eine Vorlage oder Datei nicht ausgewählt wird (Log und Abrufstatistik)
GRUENDE = {
    "drucksache": "Drucksache nicht NNNN/JJJJ", "vorlagenart": "keine Vorlagenart der Verwaltung",
    "ohne_datum": "ohne lesbares Datum (date, created)",
    "vor_wahlperiode": f"Datum vor dem {AB_DATUM:%d.%m.%Y} (vor der Wahlperiode)",
    "ohne_hauskoordinate": "ohne Hauskoordinate oder Titelmaske", "nicht_oeffentlich": "nicht öffentlich beraten",
    "ohne_datei": "ohne mainFile und ohne PDF-Datei in auxiliaryFile",
    # Regel B, Schritt 3 (Entscheidung 17.11.2026 (6)): alle PDF-Dateien in Schritt 2 übergangen, keine gelesen
    "nur_uebergangen": "nur PDF-Dateien mit dem Wort „Vorlage“ und anderer Nummer NNNN/JJJJ",
    "doppelt": "Datei schon ausgewählt",
    "datei_gesperrt": "Datei (Kennung oder Adresse) auch bei einer ausgeschlossenen Vorlage",
    "kein_pdf": "kein PDF laut mimeType",
    "fremder_host": "Adresse nicht auf dem Host der OParl-API", "zu_gross": f"über {MAX_BYTES // 1_000_000} MB laut size",
    "bekannt": "schon verarbeitet, unverändert",
    "fehlversuche": f"nach {FEHLVERSUCHE_GRENZE} Nächten ohne Ergebnis zurückgestellt",
}


def freigegeben():
    """Beide Freigaben gesetzt? Ohne sie keine Anfrage und kein Schreibvorgang (auch nicht für lokale Testserver)."""
    return os.environ.get("RATSATLAS_STADT_INFORMIERT") == "ja" and os.environ.get(FREIGABE) == "ja"


def hoechstens():
    """Dateien je Nacht aus RATSATLAS_PDF_MAX: nicht gesetzt oder leer → HOECHSTENS_VORGABE; eine ganze Zahl → sie,
    höchstens HOECHSTENS_VORGABE (die Variable senkt die Grenze nur, Prüfung stj: der Brief an die Stadt sagt
    „höchstens 300 Dokumente je Nacht“; 0 oder negativ → 0); unlesbar → 0 (keine Anfrage)."""
    wert = (os.environ.get(HOECHSTENS) or "").strip()
    if not wert:
        return HOECHSTENS_VORGABE
    return min(max(int(wert), 0), HOECHSTENS_VORGABE) if re.fullmatch(r"[+-]?\d{1,9}", wert) else 0


def _nacht(jetzt):
    """Nacht eines Zeitpunkts: 12 Uhr bis 12 Uhr Ortszeit Köln, benannt nach dem Abend (wie die 12-Stunden-Regel)."""
    return (jetzt.astimezone(abruf.ORTSZEIT) - timedelta(hours=12)).date().isoformat()


def erste_nacht(eintraege, nacht):
    """Erste Nacht mit Dokumenten (Entscheidung 17.11.2026 (3))? Ja, solange kein Eintrag (`eintraege`: laden()) aus
    einer früheren Nacht als `nacht` (_nacht) stammt. So erkennt sie auch ein zweiter Lauf derselben Nacht; fehlt die
    Datei (etwa nach einem Verlust des Zwischenspeichers), gilt wieder die vorsichtige Grenze."""
    return not any(_nacht(sessionnet._zeit(e["zeit"])) < nacht for e in eintraege.values())


def grenze_der_nacht(eintraege, nacht):
    """(Dateien je Nacht, erste Nacht?): hoechstens(); in der ersten Nacht mit Dokumenten höchstens ERSTE_NACHT, gleich
    was RATSATLAS_PDF_MAX sagt (wirksam das Kleinere)."""
    erste = erste_nacht(eintraege, nacht)
    return (min(hoechstens(), ERSTE_NACHT) if erste else hoechstens()), erste


def _ursprung(url):
    """(Schema, Host, Port) mit Standardport; None bei einer unlesbaren Adresse."""
    try:
        t = urllib.parse.urlsplit(url)
        port = t.port or {"http": 80, "https": 443}.get(t.scheme)
        return t.scheme, (t.hostname or "").rstrip("."), port
    except (ValueError, TypeError, AttributeError):
        return None


def auf_oparl_host(url):
    """Liegt die Adresse auf dem Host der OParl-API (config.OPARL_BODY: Schema, Host und Port gleich) und wäre sie
    sendbar (abruf.adresse_pruefen)? Sonst wird sie nicht gesendet."""
    if not isinstance(url, str) or abruf.adresse_pruefen(url):
        return False
    eigen, ziel = _ursprung(config.OPARL_BODY), _ursprung(url)
    return bool(eigen and ziel and eigen[1] and eigen == ziel)


# --- Einträge (nur Abgeleitetes) --------------------------------------------------------------------------------------

def _merkmal(wert):
    """Merkmal einer Datei aus den Metadaten: Zeichenkette (höchstens 2000 Zeichen) oder ganze Zahl, sonst None."""
    if isinstance(wert, bool):
        return None
    if isinstance(wert, int) or isinstance(wert, str) and len(wert) <= 2000:
        return wert
    return None


def vorlaeufig(status):
    """Vorläufiger Status (Fehlversuch): `fehler_pruefung` oder `abbruch_<Art>`."""
    return isinstance(status, str) and (status in VORLAEUFIG or bool(RE_ABBRUCH.fullmatch(status)))


def eintrag_gueltig(e):
    """Hat ein Eintrag genau die erlaubte Form (FELDER, Werte nach festen Mustern)? Was nicht passt, wird weder
    geschrieben noch gelesen: So gelangt kein Text des Dokuments in den Zustand."""
    if not isinstance(e, dict) or set(e) != set(FELDER):
        return False
    if not all(isinstance(e[k], str) and e[k] and len(e[k]) <= 2000 for k in ("file", "paper")):
        return False
    if e["quelle"] not in QUELLEN:
        return False
    status, art, kennung = e["status"], e["trefferart"], e["kennung"]
    if not (status in STATUS or isinstance(status, str) and RE_HTTP_STATUS.fullmatch(status) or vorlaeufig(status)):
        return False
    n = e["fehlversuche"]
    if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n <= 99 or vorlaeufig(status) != (n >= 1):
        return False
    if not isinstance(art, str) or not isinstance(kennung, str) or not isinstance(e["fehlerart"], str):
        return False
    if (art and (status != "ok" or art not in pdfkopf.TREFFERARTEN) or status == "ok" and not art
            or kennung and (art not in pdfkopf.MIT_KENNUNG or not pdfkopf.KENNUNG_FORM.fullmatch(kennung))
            or art in pdfkopf.MIT_KENNUNG and not kennung):
        return False
    if e["fehlerart"] and not pdfkopf.FEHLERART.fullmatch(e["fehlerart"]):
        return False
    if not (e["sha256"] == "" or isinstance(e["sha256"], str) and RE_SHA256.fullmatch(e["sha256"])):
        return False
    if not (e["groesse"] is None or isinstance(e["groesse"], int) and not isinstance(e["groesse"], bool)
            and 0 <= e["groesse"] <= MAX_BYTES):
        return False
    if not (isinstance(e["zeit"], str) and sessionnet._zeit(e["zeit"])):
        return False
    return all(_merkmal(e[k]) == e[k] for k in MERKMALE)


def laden():
    """Einträge je Datei (der letzte gilt); ungültige Zeilen werden verworfen und gezählt (Warnung). Liefert {Datei:
    Eintrag}."""
    if not config.DOKUMENTE.exists():
        return {}
    eintraege, verworfen = {}, 0
    with open(config.DOKUMENTE, encoding="utf-8", errors="replace") as f:
        for zeile in f:
            if not zeile.strip():
                continue
            try:
                e = json.loads(zeile)
            except (ValueError, RecursionError):
                e = None
            if eintrag_gueltig(e):
                eintraege[e["file"]] = e
            else:
                verworfen += 1
    if verworfen:
        sessionnet._warnung(f"{config.DOKUMENTE.name}: {verworfen} Zeilen in unerwarteter Form verworfen")
    return eintraege


def _schreiben(eintraege):
    """Alle Einträge geordnet und ohne Doppel (atomar)."""
    config.RAW.mkdir(parents=True, exist_ok=True)
    _write(config.DOKUMENTE, "".join(json.dumps({k: e[k] for k in FELDER}, ensure_ascii=True) + "\n"
                                     for _, e in sorted(eintraege.items())))


def _anhaengen(e):
    """Einen Eintrag sofort anhängen (ein Abbruch des Prozesses verliert so höchstens die laufende Datei)."""
    if not eintrag_gueltig(e):
        raise ValueError("Eintrag der Dokumente in unerwarteter Form; nicht geschrieben")
    config.RAW.mkdir(parents=True, exist_ok=True)
    with open(config.DOKUMENTE, "a", encoding="utf-8") as f:
        f.write(json.dumps({k: e[k] for k in FELDER}, ensure_ascii=True) + "\n")


def koepfe():
    """Dateien mit erkannter Kennung (Status ok, Trefferart mit Kennung): {Datei-Kennung: Eintrag}, für build. Ohne
    Datei: {} (der Aufbau bleibt dann wie ohne diesen Schritt)."""
    return {f: e for f, e in laden().items() if e["status"] == "ok" and e["trefferart"] in pdfkopf.MIT_KENNUNG}


def kopf_der_vorlage(p, koepfe_):
    """Eintrag mit Kennung für die Datei, die jetzt für die Vorlage gilt (datei_wahl), nur wenn er für dieselbe Datei mit
    derselben Herkunft gelesen wurde, und nur für Verwaltungsvorlagen wie in der Auswahl (sonst bekäme etwa ein Antrag
    mit derselben Datei als Anlage die Kennung der Verwaltung); sonst None. So ersetzt die Hauptdatei, die später
    erscheint, das Ergebnis einer Anlage, und eine geänderte Wahl unter auxiliaryFile das bisherige, sobald die neue Datei
    gelesen ist (bis dahin keine Federführung aus einem Kopf). `p`: Vorlage nach build.einlesen; `koepfe_`: koepfe()."""
    if not (RE_VERWALTUNGSVORLAGE.match(p["reference"]) and _verwaltungsvorlage(p)):
        return None
    datei, quelle = datei_wahl(p)
    e = koepfe_.get(datei["id"]) if datei else None
    return e if e and e["quelle"] == quelle else None


# --- Auswahl (ohne Anfrage) ---------------------------------------------------------------------------------------------

def gesperrt(papers, ausgelassen, orgs_by_id):
    """Vorlagen ohne Erlaubnis für Hauskoordinaten oder in der Titelmaske, mit denselben Funktionen und Angaben wie
    build (build.angaben_roh, geocode.punkt_ausschluss, geocode.sperrmenge über geocode.beziehungen) und maske.aus_db
    (maske.kette mit maske.ausgang_punktregel). `papers`, `ausgelassen`: nach build.einlesen. Liefert die Menge der IDs
    (auch Kennungen ohne Vorlage, über die eine Beziehung läuft)."""
    from . import build   # hier: build importiert dieses Modul
    gremien, amt = build.angaben_roh(papers, orgs_by_id)
    rel, related = geocode.beziehungen(papers + ausgelassen)
    start = {p["id"] for p in papers if geocode.punkt_ausschluss(p, gremien[p["id"]], amt[p["id"]])}
    start |= {a["id"] for a in ausgelassen}
    weg = geocode.sperrmenge(start, rel + related, {p["id"]: p["reference"] for p in papers})
    vorlagen = [(p["id"], p["reference"], p.get("paperType"), p.get("name"), amt[p["id"]]) for p in papers]
    punktregel = [p["id"] for p in papers if maske.ausgang_punktregel(p, gremien[p["id"]])]
    titelmaske = maske.kette(vorlagen, [a["id"] for a in ausgelassen], rel + related, punktregel=punktregel)
    return set(weg) | set(titelmaske)


def _nicht_oeffentlich(p, oeffentlich):
    """Eine Beratung auf einem nicht öffentlichen Tagesordnungspunkt (`public` in beratungen.jsonl weder true noch
    fehlend, vorsichtig: auch ein unerwarteter Wert wie "false" als Text) oder eine Sammelliste nichtöffentlicher Punkte
    (volltext.sammelliste)?"""
    return (any(oeffentlich.get(c.get("id"), True) not in (True, None)
                for c in p.get("consultation") or () if isinstance(c, dict))
            or volltext.sammelliste(p.get("name") if isinstance(p.get("name"), str) else ""))


def _verwaltungsvorlage(p):
    art = p.get("paperType")
    return (isinstance(art, str) and not p.get(geocode.ANDERE_FORM) and art in actors.VERWALTUNG_TYPES
            and art not in actors.EINWOHNER_TYPES)


def _kalendertag(wert):
    """Kalendertag aus einem ISO-Datum („2025-11-01“) oder Zeitpunkt („2025-11-01T10:00:00+01:00“: mit Zone in Ortszeit
    Köln umgerechnet, ohne Zone wie geschrieben); None für anderes oder Unlesbares."""
    if not isinstance(wert, str):
        return None
    wert = wert.strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", wert):
            return date.fromisoformat(wert)
        if re.match(r"\d{4}-\d{2}-\d{2}[T ]", wert):
            t = datetime.fromisoformat(wert)
            return t.astimezone(abruf.ORTSZEIT).date() if t.utcoffset() is not None else t.date()
    except (ValueError, OverflowError):
        return None
    return None


def datum_der_vorlage(p):
    """Datum einer Vorlage für den Zeitraum der Auswahl (Entscheidung 17.11.2026 (4)): `date`, fehlt es oder ist es
    unlesbar, `created` (_kalendertag); ohne beides None (die Vorlage wird nicht ausgewählt)."""
    return _kalendertag(p.get("date")) or _kalendertag(p.get("created"))


def _datei_ok(f):
    """Eintrag einer Dateiliste als Datei mit Kennung (Objekt, `id` als nicht leere Zeichenkette, nicht gelöscht)?"""
    return isinstance(f, dict) and isinstance(f.get("id"), str) and bool(f["id"]) and not f.get("deleted")


def _pdf_endung(wert):
    """Endet ein Dateiname oder der Pfad einer Adresse auf „.pdf“?"""
    if not isinstance(wert, str):
        return False
    try:
        pfad = urllib.parse.urlsplit(wert).path if "://" in wert else wert
    except ValueError:
        return False
    return pfad.lower().endswith(".pdf")


def _pdf_laut_metadaten(f):
    """Ist eine Datei aus auxiliaryFile eine PDF-Datei? Laut `mimeType`, falls angegeben (wie bei der Hauptdatei);
    fehlt er, nur mit der Endung „.pdf“ in `fileName`, `downloadUrl` oder `accessUrl`: Anlagen sind oft keine PDF-Dateien
    (Tabellen, Pläne), und eine Antwort ohne PDF-Kennung beendet die Nacht als mögliche Sperre."""
    mime = f.get("mimeType")
    if isinstance(mime, str) and mime.strip():
        return mime.split(";")[0].strip().lower() == "application/pdf"
    return any(_pdf_endung(f.get(k)) for k in ("fileName", "downloadUrl", "accessUrl"))


def _drucksache_muster(reference):
    """Muster der Drucksache NNNN/JJJJ in einem Dateinamen: Nummer (auch mit führenden Nullen; Gruppe „nummer“), „/“,
    „-“ oder „_“, Jahr, nicht innerhalb einer längeren Zahl („11234/2026“, „1234/20261“ nicht) und nicht als Teil der
    Drucksache eines Antrags oder einer Anfrage („AN/1234/2026“, auch „an/1234/2026“ oder „AN 1234/2026“, ist eine
    andere Nummer, RE_AN, _fremde_nummer); None für andere Drucksachen. Ob ein Treffer Monat und Jahr eines Datums ist,
    prüft _traegt_drucksache."""
    m = re.fullmatch(r"(\d{1,4})/(\d{4})", reference if isinstance(reference, str) else "")
    if not m:
        return None
    ohne_an = "".join(r"(?<!(?<![^\W\d_])(?i:an)" + form + ")" for form in AN_FORMEN)
    return re.compile(r"(?<![0-9])" + ohne_an + r"(?P<nummer>0*" + str(int(m.group(1))) + r")[/_-]" + m.group(2)
                      + r"(?![0-9])")


def _im_datum(name, m):
    """Ist der Treffer `m` (Gruppe „nummer“) in `name` Monat und Jahr eines Datums TT-MM-JJJJ (Tag mit „-“, „_“, „/“
    oder „.“ davor, RE_TAG_DAVOR)? Nur bei höchstens zweistelliger Nummer; „17-0011-2026“ bleibt eine Nummer
    (Prüfung stk)."""
    return len(m.group("nummer")) <= 2 and RE_TAG_DAVOR.search(name, 0, m.start("nummer")) is not None


def _traegt_drucksache(muster, namen):
    """Trägt einer der Namen die eigene Drucksache (`muster` aus _drucksache_muster), nicht nur als Monat und Jahr eines
    Datums (Drucksache 0011/2026 und „Anlage vom 17-11-2026“: nein; Prüfung stk)?"""
    return muster is not None and any(not _im_datum(n, m) for n in namen for m in muster.finditer(n))


def datei_wahl(p):
    """Datei, deren erste Seite für die Vorlage gelesen wird, und ihre Herkunft: (Datei, „mainFile“), sonst höchstens
    eine Datei aus `auxiliaryFile` nach Regel B (Entscheidung des Auftraggebers 17.11.2026 (1), ergänzt 13.11.2026 (a)):
    unter den PDF-Dateien (_pdf_laut_metadaten) in der Reihenfolge der Quelle zuerst die erste, deren `name` oder
    `fileName` die eigene Drucksache trägt (1234/2026, 1234-2026, 1234_2026); sonst die erste mit dem Wort „Vorlage“,
    deren Namen keine andere Nummer der Form NNNN/JJJJ tragen (_fremde_nummer); sonst die erste PDF-Datei, die dabei
    nicht übergangen wurde (Entscheidung 17.11.2026 (6)) (Datei, „auxiliaryFile“); ohne beides, auch wenn alle
    PDF-Dateien übergangen wurden, (None, None). Eine Hauptdatei in anderer Form als PDF bleibt die Wahl (ausgeschlossen
    als „kein PDF laut mimeType“, keine Anlage ersatzweise). Eine Funktion für die Auswahl und für build
    (kopf_der_vorlage): Eine Vorlage, die hier keine Datei hat, bekommt auch beim Aufbau keine Kennung aus einem
    Kopf."""
    f, quelle, _, _ = wahl_mit_zweig(p)
    return f, quelle


def _namen(f):
    return [f[k] for k in ("name", "fileName") if isinstance(f.get(k), str)]


def _fremde_nummer(namen, reference):
    """Trägt ein Name eine Nummer der Form NNNN/JJJJ (auch „-“, „_“), die nicht die eigene Drucksache ist? Keine Nummer
    ist eine Jahresspanne wie „2025/2026“ und Monat und Jahr eines Datums wie „17-11-2026“ (_im_datum); eine Nummer
    mit „AN/“ davor (Antrag oder Anfrage, RE_AN, auch „an/“ oder „AN “) ist immer eine andere, auch mit den Ziffern der
    eigenen Drucksache."""
    eigen = re.fullmatch(r"(\d{1,4})/(\d{4})", reference if isinstance(reference, str) else "")
    eigen = (int(eigen.group(1)), eigen.group(2)) if eigen else None
    for name in namen:
        for m in RE_NUMMER.finditer(name):
            if m.group("an"):
                return True
            n, j = m.group("nummer"), m.group("jahr")
            if (int(n), j) != eigen and not (len(n) == 4 and int(n) == int(j) - 1) and not _im_datum(name, m):
                return True
    return False


def wahl_mit_zweig(p):
    """datei_wahl mit dem Zweig der Regel und Hinweisen, nur zum Zählen (Prüfung stj): (Datei, Herkunft, Zweig,
    Hinweise). Zweig „mainFile“ oder unter auxiliaryFile nach Regel B (Entscheidung 17.11.2026 (1)) einer aus ZWEIGE:
    „drucksache“ (die erste PDF-Datei, deren Name die eigene Drucksache trägt), „vorlage“ (sonst die erste mit dem Wort
    „Vorlage“ ohne andere Nummer NNNN/JJJJ im Namen), „erste“ (sonst die erste PDF-Datei, die in Schritt 2 nicht
    übergangen wurde; Entscheidung 17.11.2026 (6): nie die Datei mit dem Wort „Vorlage“ und der Nummer einer anderen
    Drucksache, denn ihr Kopf kann die Kennung einer anderen Vorlage tragen). Hinweise (HINWEISE): „uebergangen“
    (mindestens eine Datei mit dem Wort „Vorlage“ wurde wegen einer anderen Nummer übergangen; Zweige „vorlage“ und
    „erste“) und „auch_anlage“ (die über „Vorlage“ gewählte Datei trägt auch das Wort „Anlage“). Ohne Datei (None, None,
    None, frozenset()); wurden alle PDF-Dateien übergangen, ebenfalls keine Datei, mit dem Hinweis: (None, None, None,
    frozenset({"uebergangen"})), gezählt in auswahl unter GRUENDE „nur_uebergangen“."""
    mf = p.get("mainFile")
    if _datei_ok(mf):
        return mf, "mainFile", "mainFile", frozenset()
    aux = p.get("auxiliaryFile")
    aux = [aux] if isinstance(aux, dict) else aux if isinstance(aux, list) else []
    pdfs = [f for f in aux if _datei_ok(f) and _pdf_laut_metadaten(f)]
    if not pdfs:
        return None, None, None, frozenset()
    muster = _drucksache_muster(p.get("reference"))
    for f in pdfs:   # 1. eigene Drucksache, in allen PDF-Dateien vor dem Wort „Vorlage“
        if _traegt_drucksache(muster, _namen(f)):
            return f, "auxiliaryFile", "drucksache", frozenset()
    hinweise, uebergangen = set(), set()
    for i, f in enumerate(pdfs):   # 2. das Wort „Vorlage“ ohne andere Nummer im Namen
        if any(RE_VORLAGE_WORT.search(n) for n in _namen(f)):
            if _fremde_nummer(_namen(f), p.get("reference")):
                hinweise.add("uebergangen")
                uebergangen.add(i)
                continue
            if any(RE_ANLAGE_WORT.search(n) for n in _namen(f)):
                hinweise.add("auch_anlage")
            return f, "auxiliaryFile", "vorlage", frozenset(hinweise)
    # 3. die erste PDF-Datei, die in Schritt 2 nicht übergangen wurde (eine ohne das Wort „Vorlage“, auch mit anderer
    # Nummer); bleibt keine, keine Datei (Entscheidung 17.11.2026 (6))
    for i, f in enumerate(pdfs):
        if i not in uebergangen:
            return f, "auxiliaryFile", "erste", frozenset(hinweise)
    return None, None, None, frozenset(hinweise)


def _adresse(wert):
    """Vergleichsform einer Datei-Kennung oder Adresse, nur für den Ausschluss und daher eher zu weit als zu eng
    (Prüfung dok2: dieselbe Datei kann unter einer anderen Kennung oder in anderer Schreibung stehen): ohne Schema,
    Port, Zugangsdaten und Fragment; Host ohne abschließenden Punkt; Pfad prozentdekodiert, mehrfache „/“
    zusammengefasst, „.“ und „..“ aufgelöst; Teile der Query dekodiert und sortiert; alles in Kleinbuchstaben. None für
    anderes als eine nicht leere Zeichenkette."""
    if not isinstance(wert, str) or not wert.strip():
        return None
    wert = wert.strip()
    try:
        t = urllib.parse.urlsplit(wert)
        host, pfad, query = (t.hostname or "").rstrip("."), t.path, t.query
    except ValueError:
        host, pfad, query = "", wert, ""
    pfad = posixpath.normpath(re.sub(r"/+", "/", "/" + urllib.parse.unquote(pfad)))
    teile = sorted(x for x in urllib.parse.unquote(query).split("&") if x)
    return (host + pfad + ("?" + "&".join(teile) if teile else "")).lower()


def _adressen_der_datei(f):
    """Vergleichsformen (_adresse) von Kennung, downloadUrl und accessUrl eines Dateiobjekts."""
    return {a for a in (_adresse(f.get(k)) for k in ("id", "downloadUrl", "accessUrl")) if a}


def _dateiadressen(p):
    """Vergleichsformen aller Dateien einer Vorlage in Rohform (wie in papers.jsonl, auch einer ausgelassenen):
    Kennung, downloadUrl und accessUrl jedes Eintrags in mainFile und auxiliaryFile, als Objekt, Liste oder Verweis
    (Zeichenkette), auch als gelöscht gemeldete Einträge."""
    aus = set()
    for feld in ("mainFile", "auxiliaryFile"):
        wert = p.get(feld)
        for f in wert if isinstance(wert, list) else [wert]:
            if isinstance(f, dict):
                aus |= _adressen_der_datei(f)
            elif _adresse(f):
                aus.add(_adresse(f))
    return aus


def adressform(url):
    """Form einer Adresse für Log und Zustand (Entscheidung 03.12.2026 (1)), ohne Nummern: Schema, Host (mit Port) und
    Pfad, jede Ziffernfolge als „N“, aus der Query nur die Namen der Parameter (ohne Werte), ohne Zugangsdaten und
    Fragment; höchstens 200 Zeichen. „(fehlt)“ ohne Adresse, „(unlesbar)“ für eine unlesbare."""
    if not isinstance(url, str) or not url.strip():
        return "(fehlt)"
    try:
        t = urllib.parse.urlsplit(url.strip())
        netz = (t.hostname or "") + (f":{t.port}" if t.port is not None else "")
    except ValueError:
        return "(unlesbar)"
    namen = [x.partition("=")[0] for x in t.query.split("&") if x]
    form = ((f"{t.scheme}://{netz}" if t.scheme or netz else "") + t.path
            + ("?" + "&".join(namen) if namen else ""))
    return RE_ZIFFERN.sub("N", form)[:200]


def adressformen_text(kandidaten):
    """Verteilung der Adressformen (adressform) über die Auswahl, ohne Anfrage und ohne Nummern (Entscheidung
    03.12.2026 (1)): je Form die Zahl der Dateien mit dieser `downloadUrl` und mit dieser `accessUrl` (häufigste zuerst,
    höchstens FORMEN_IM_LOG, der Rest zusammengefasst) und wie oft beide gleich sind (Vergleichsform _adresse)."""
    dl, acc = Counter(), Counter()
    gleich = verschieden = einzeln = 0
    for k in kandidaten:
        d, a = k.get("downloadUrl"), k.get("accessUrl")
        dl[adressform(d)] += 1
        acc[adressform(a)] += 1
        ad, aa = _adresse(d), _adresse(a)
        if ad and aa:
            gleich += ad == aa
            verschieden += ad != aa
        else:
            einzeln += 1
    formen = sorted(set(dl) | set(acc), key=lambda f: (-(dl[f] + acc[f]), f))
    teile = [f"{f}: downloadUrl {dl[f]}, accessUrl {acc[f]}" for f in formen[:FORMEN_IM_LOG]]
    rest = formen[FORMEN_IM_LOG:]
    if rest:
        teile.append(f"{len(rest)} weitere Formen: downloadUrl {sum(dl[f] for f in rest)}, accessUrl "
                     f"{sum(acc[f] for f in rest)}")
    return (f"Adressformen der Auswahl ({len(kandidaten)} Dateien; Ziffernfolgen als N, aus der Query nur die Namen): "
            + ("; ".join(teile) or "keine") + f"; downloadUrl und accessUrl gleich {gleich}, verschieden {verschieden}, "
            f"nur eine oder keine {einzeln}")


def auswahl(roh, orgs, beratungen, eintraege):
    """Dateien zum Lesen, neueste zuerst, und Zähler der Gründe, aus denen Vorlagen oder Dateien nicht in Frage kommen
    (GRUENDE). `roh`: Vorlagen wie in papers.jsonl; `orgs`: organizations.json; `beratungen`: Zeilen aus
    beratungen.jsonl; `eintraege`: laden(). Je Vorlage höchstens eine Datei (datei_wahl: mainFile, sonst eine aus
    auxiliaryFile; keine, wenn alle PDF-Dateien nach Regel B übergangen wurden, Grund „nur_uebergangen“), mit ihrer
    Herkunft (`quelle`); nur Verwaltungsvorlagen mit Datum ab AB_DATUM (datum_der_vorlage; ohne lesbares Datum keine).
    Die Sperre der Dateien unten gilt für die Vorlagen aller Jahre. Dateien, die auch bei
    einer Vorlage ohne Hauskoordinate (oder in der Titelmaske) oder einer nicht öffentlich beratenen stehen, werden nie
    gelesen (etwa eine Eingabe als Anlage einer Mitteilung), auch nicht die einer ausgelassenen Vorlage (ohne
    Drucksachennummer oder als gelöscht gemeldet; ohne
    Erlaubnis wie in gesperrt()), und auch nicht unter einer anderen Kennung mit derselben Adresse: verglichen werden
    Kennung, downloadUrl und accessUrl in der Vergleichsform _adresse (Prüfung dok2: vorher nur die Kennung, und nur bei
    Vorlagen nach build.einlesen). Eine Datei, die für eine Vorlage Hauptdatei und für eine andere Anlage ist, zählt als
    Hauptdatei. Schon verarbeitete Dateien erst wieder nach einer Änderung ihrer Merkmale oder ihrer Herkunft (eine
    Anlage, die zur Hauptdatei wird, wird einmal neu gelesen)."""
    from . import build   # hier: build importiert dieses Modul
    papers, ausgelassen, _ = build.einlesen(build._je_kennung_einmal(roh))
    orgs_by_id = {o["id"]: o for o in orgs if isinstance(o, dict) and isinstance(o.get("id"), str)}
    sperre = gesperrt(papers, ausgelassen, orgs_by_id)
    oeffentlich = {b.get("uri"): (b.get("agendaItem") or {}).get("public") for b in beratungen
                   if isinstance(b, dict) and isinstance(b.get("agendaItem"), (dict, type(None)))}
    # Dateien ausgeschlossener Vorlagen (Datenschutz, nicht öffentlich): nie lesen, auch nicht über eine andere
    # Vorlage. Aus den Rohdaten, damit die ausgelassenen Vorlagen dabei sind (`sperre` enthält ihre Kennungen,
    # build.einlesen aber nicht ihre Dateien), und aus jeder Zeile mit derselben Kennung (doppelt oder mit Löschvermerk)
    ohne = sperre | {p["id"] for p in papers if _nicht_oeffentlich(p, oeffentlich)}
    ausgeschlossen = set().union(*(_dateiadressen(r) for r in roh
                                   if isinstance(r, dict) and isinstance(r.get("id"), str) and r["id"] in ohne))
    gruende, wahl, kandidaten, gesehen = Counter(), [], [], set()
    for p in papers:
        if not RE_VERWALTUNGSVORLAGE.match(p["reference"]):
            gruende["drucksache"] += 1
        elif not _verwaltungsvorlage(p):
            gruende["vorlagenart"] += 1
        elif (tag := datum_der_vorlage(p)) is None:   # Zeitraum der Auswahl (Entscheidung 17.11.2026 (4))
            gruende["ohne_datum"] += 1
        elif tag < AB_DATUM:
            gruende["vor_wahlperiode"] += 1
        elif p["id"] in sperre:
            gruende["ohne_hauskoordinate"] += 1
        elif _nicht_oeffentlich(p, oeffentlich):
            gruende["nicht_oeffentlich"] += 1
        else:
            f, quelle, zweig, hinweise = wahl_mit_zweig(p)
            if f is None:   # ohne PDF-Datei oder nur mit übergangenen (Entscheidung 17.11.2026 (6))
                gruende["nur_uebergangen" if "uebergangen" in hinweise else "ohne_datei"] += 1
            else:
                wahl.append((p, f, quelle, zweig, hinweise))
    wahl.sort(key=lambda w: w[2] != "mainFile")   # stabil: Hauptdateien zuerst (eine Datei, die beides ist)
    for p, f, quelle, zweig, hinweise in wahl:
        mime = f.get("mimeType")
        url = f.get("downloadUrl") or f.get("accessUrl")
        size = f.get("size")
        merkmale = {k: _merkmal(f.get(k)) for k in MERKMALE}
        alt = eintraege.get(f["id"])
        unveraendert = bool(alt) and all(alt.get(k) == merkmale[k] for k in MERKMALE) and alt.get("quelle") == quelle
        # Fehlversuche zählen nur für dieselbe, unveränderte Datei
        fehlversuche = alt.get("fehlversuche", 0) if unveraendert and vorlaeufig(alt.get("status")) else 0
        if f["id"] in gesehen:
            gruende["doppelt"] += 1
        elif _adressen_der_datei(f) & ausgeschlossen:   # Kennung oder eine Adresse (auch `url`) ausgeschlossen
            gruende["datei_gesperrt"] += 1
        elif isinstance(mime, str) and mime.strip() and mime.split(";")[0].strip().lower() != "application/pdf":
            gruende["kein_pdf"] += 1
        elif not auf_oparl_host(url):
            gruende["fremder_host"] += 1
        elif isinstance(size, int) and not isinstance(size, bool) and size > MAX_BYTES:
            gruende["zu_gross"] += 1
        elif unveraendert and fehlversuche >= FEHLVERSUCHE_GRENZE:
            gruende["fehlversuche"] += 1
        elif unveraendert and not fehlversuche:
            gruende["bekannt"] += 1
        else:
            kandidaten.append({"file": f["id"], "paper": p["id"], "quelle": quelle, "url": url, **merkmale,
                               "_fehlversuche": fehlversuche, "_zweig": zweig, "_hinweise": hinweise,
                               "_ordnung": (str(p.get("date") or "") if isinstance(p.get("date"), str) else "",
                                            str(p.get("created") or "") if isinstance(p.get("created"), str) else "",
                                            p["id"])})
        gesehen.add(f["id"])
    kandidaten.sort(key=lambda k: k["_ordnung"], reverse=True)
    kandidaten.sort(key=lambda k: k["_fehlversuche"])   # stabil: nach einem Fehlversuch hinter allen anderen
    return kandidaten, gruende


# --- Prüfung einer Datei ------------------------------------------------------------------------------------------------

def _befehl():
    """Prüfprozess (pipeline/pdfkopf.py als Skript, isoliert: -I ohne Pfade aus der Umgebung und ohne Benutzerpakete)."""
    return [sys.executable, "-I", str(Path(pdfkopf.__file__).resolve()), str(PRUEF_SPEICHER), str(PRUEF_CPU)]


def pruefen(daten):
    """Seite 1 im eigenen Prozess prüfen: {status, trefferart, kennung, fehlerart}, nie Text. Die Standardfehlerausgabe
    des Prozesses wird verworfen (sie könnte Teile der Datei enthalten); nur PATH wird weitergegeben (keine Zugangsdaten
    aus der Umgebung). Zeitüberschreitung (Frist oder Rechenzeit): „zeitueberschreitung“; jede andere unerwartete
    Ausgabe: „fehler_pruefung“."""
    leer = {"trefferart": "", "kennung": "", "fehlerart": ""}
    try:
        r = subprocess.run(_befehl(), input=daten, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           timeout=PRUEF_FRIST, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")})
    except subprocess.TimeoutExpired:
        return {"status": "zeitueberschreitung", **leer}
    if r.returncode in (-signal.SIGXCPU, -signal.SIGKILL):
        return {"status": "zeitueberschreitung", **leer}
    ergebnis = pdfkopf.ergebnis_pruefen(r.stdout) if r.returncode == 0 else None
    return ergebnis or {"status": "fehler_pruefung", **leer}


def _probedatei():
    """Kleine PDF-Datei mit erfundenem Kopf für den Selbsttest (PDF 1.4, eine Seite, Helvetica, nur ASCII)."""
    strom = b"BT /F1 11 Tf 14 TL 56 780 Td (Probe) Tj T* (Dezernat, Dienststelle) Tj T* (VI/61) Tj T* ET"
    objekte = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> "
               b"/Contents 5 0 R >>",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
               b"<< /Length %d >>\nstream\n" % len(strom) + strom + b"\nendstream"]
    aus, lage = b"%PDF-1.4\n", []
    for i, o in enumerate(objekte, 1):
        lage.append(len(aus))
        aus += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(aus)
    aus += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objekte) + 1) + b"".join(b"%010d 00000 n \n" % x for x in lage)
    return aus + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objekte) + 1, xref)


PROBE_ERWARTET = {"status": "ok", "trefferart": "kennung", "kennung": "VI/61", "fehlerart": ""}


def selbsttest():
    """Liefert der Prüfprozess für die eingebaute Probedatei das erwartete Ergebnis? Sonst (pypdf fehlt in der isolierten
    Umgebung, eine andere Version antwortet anders, Absturz) keine Anfrage in dieser Nacht: Jede Datei käme als
    `fehler_pruefung` zurück, die Anfragen an die Stadt wären vergeudet."""
    return pruefen(_probedatei()) == PROBE_ERWARTET


# --- Zustand ------------------------------------------------------------------------------------------------------------

def _eigener_zustand(z, jetzt, grenze):
    """Eintrag `dokumente` im Zustand vorsichtig lesen: unlesbare Nacht oder Zahl → in dieser Nacht ausgeschöpft
    (`grenze`); unlesbare Zahl der fehlenden Dateien (`fehlende`, HTTP 404/410) → GRENZE_FEHLENDE_DATEI − 1 (die
    nächste solche Antwort in dieser Nacht beendet den Schritt, wie vor dem 17.11.2026 jede); unlesbare Zählung der
    Verdachtsnächte → VERDACHT_NAECHTE, unlesbarer Zeitpunkt → jetzt; unlesbare Probe der accessUrl (PROBE) → in
    dieser Nacht schon erfolgt. Liefert (Eintrag, Meldungen)."""
    d = z.get(SCHLUESSEL)
    if d is None:
        return {}, []
    meldungen = []
    if not isinstance(d, dict):
        meldungen.append(f"{SCHLUESSEL} ist kein Objekt")
        d = {}
    d = dict(d)
    if not isinstance(d.get("nacht"), str) or isinstance(d.get("dateien"), bool) \
            or not isinstance(d.get("dateien"), int) or d["dateien"] < 0:
        if "nacht" in d or "dateien" in d:
            meldungen.append(f"{SCHLUESSEL}.nacht/dateien unlesbar, gilt in dieser Nacht als ausgeschöpft")
            d.update(nacht=_nacht(jetzt), dateien=grenze)
    f = d.get("fehlende")
    if "fehlende" in d and (isinstance(f, bool) or not isinstance(f, int) or f < 0):
        meldungen.append(f"{SCHLUESSEL}.fehlende unlesbar, gilt als {GRENZE_FEHLENDE_DATEI - 1} (die nächste Antwort "
                         "404 oder 410 in dieser Nacht beendet den Schritt)")
        d["fehlende"] = GRENZE_FEHLENDE_DATEI - 1
    p = d.get(PROBE)
    if PROBE in d and not (isinstance(p, dict) and isinstance(p.get("nacht"), str)):
        # vorsichtig: gilt in dieser Nacht als erfolgt (keine Probe), in der nächsten Nacht wieder eine
        meldungen.append(f"{SCHLUESSEL}.{PROBE} unlesbar, gilt in dieser Nacht als erfolgt")
        d[PROBE] = {"nacht": _nacht(jetzt), "ergebnis": "unlesbar"}
    v = d.get("verdacht")
    if v is not None:
        if not isinstance(v, dict):
            v = {}
        v = dict(v)
        n = v.get("naechte")
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            meldungen.append(f"{SCHLUESSEL}.verdacht.naechte unlesbar, gilt als {VERDACHT_NAECHTE}")
            v["naechte"] = VERDACHT_NAECHTE
        t = sessionnet._zeit(v.get("zuletzt"))
        if t is None or t > jetzt:
            meldungen.append(f"{SCHLUESSEL}.verdacht.zuletzt unlesbar oder künftig, gilt als jetzt")
            v["zuletzt"] = jetzt.isoformat(timespec="seconds")
        d["verdacht"] = v
    return d, meldungen


def _eigener_zustand_setzen(**werte):
    """Werte im Eintrag `dokumente` setzen (None entfernt), Rest des Zustands unverändert."""
    d = sessionnet._zustand().get(SCHLUESSEL)
    d = dict(d) if isinstance(d, dict) else {}
    for k, v in werte.items():
        if v is None:
            d.pop(k, None)
        else:
            d[k] = v
    sessionnet._zustand_setzen(SCHLUESSEL, d)


def _pause(d, jetzt):
    v = d.get("verdacht") or {}
    if v.get("naechte", 0) >= VERDACHT_NAECHTE:
        bis = sessionnet._zeit(v["zuletzt"]) + VERDACHT_PAUSE
        if jetzt < bis:
            return (f"Dokumentabruf pausiert bis {bis.date().isoformat()}: {v['naechte']} Nächte in Folge mit möglicher "
                    "Sperre beim Abruf der Dokumente; bitte Kontakt zur Stadt aufnehmen")
    return None


def _metadaten_dieser_nacht(lokal, jetzt):
    """Vorrang der Metadaten: War der Abruf in dieser Nacht vollständig (`abruf_ok` in STAND.json)? Lokal genügt ein
    vollständiger Abruf."""
    s = sessionnet._stand()
    t = sessionnet._zeit(s.get("abruf_ok"))
    if t is None:
        return False
    return lokal or (_nacht(t) == _nacht(jetzt) and t <= jetzt + timedelta(minutes=5))


def _abbruch_vermerken(e, jetzt):
    """Abbruch im gemeinsamen Zustand wie beim Abruf (sessionnet._abbruch_vermerken, ohne STAND.json): `letzter_abbruch`
    (in dieser Nacht keine weitere Anfrage), `sperre_verdacht` nach sessionnet.moegliche_sperre, `nicht_vor`,
    `tlsfehler`; dazu die eigene Zählung `dokumente.verdacht`. Liefert die Meldung für die Warnung."""
    z = sessionnet._zustand()
    zeit = jetzt.isoformat(timespec="seconds")
    art, code = getattr(e, "art", "") or "programmfehler", getattr(e, "code", None)
    meldung = f"Dokumente: {e}"[:300]
    neu = {"letzter_abbruch": {"zuletzt": zeit, "art": art, "code": code, "meldung": meldung}}
    if art == "tls":
        sessionnet._naechte_zaehlen(z, "tlsfehler", jetzt, {"zuletzt": zeit, "art": art, "meldung": meldung}, neu)
    zusatz = ""
    if sessionnet.moegliche_sperre(e):
        bisher = z.get("sperre_verdacht") or {}
        neu["sperre_verdacht"] = {"naechte": bisher.get("naechte", 0) + 1, "zuletzt": zeit, "art": art, "code": code,
                                  "meldung": meldung}
        d, _ = _eigener_zustand(z, jetzt, 0)
        naechte = (d.get("verdacht") or {}).get("naechte", 0) + 1
        eigen = dict(z[SCHLUESSEL]) if isinstance(z.get(SCHLUESSEL), dict) else {}
        eigen["verdacht"] = {"naechte": naechte, "zuletzt": zeit, "art": art, "code": code}
        neu[SCHLUESSEL] = eigen
        zusatz = (f" Nacht mit möglicher Sperre ({naechte}. beim Dokumentabruf; nach {VERDACHT_NAECHTE} Nächten "
                  f"{VERDACHT_PAUSE.days} Tage keine Dokumente).")
    nicht_vor = getattr(e, "nicht_vor", None)
    if nicht_vor is not None:
        alt = sessionnet._zeit(z.get("nicht_vor"))
        if alt is None or nicht_vor > alt:
            neu["nicht_vor"] = nicht_vor.isoformat(timespec="seconds")
    sessionnet._zustand_aendern(**neu)
    return f"Dokumente abgebrochen; in derselben Nacht keine weitere Anfrage.{zusatz} {e}"[:600]


# --- Schritt ------------------------------------------------------------------------------------------------------------

def _regel_text(kandidaten, lauf=None):
    """Zweige der Regel B unter auxiliaryFile (ZWEIGE) in der Auswahl und, mit `lauf`, in diesem Lauf, dazu die Hinweise
    (HINWEISE) in der Auswahl, je Vorlage höchstens einmal; nur Zahlen (Prüfung stj, Entscheidung 17.11.2026 (1))."""
    zweige = Counter(k["_zweig"] for k in kandidaten)
    hinweise = Counter(h for k in kandidaten for h in k["_hinweise"])
    text = ("Regel unter auxiliaryFile: Auswahl " + ", ".join(f"{t} {zweige[z]}" for z, t in ZWEIGE.items())
            + " (Hinweise: " + ", ".join(f"{t} {hinweise[h]}" for h, t in HINWEISE.items()) + ")")
    if lauf is not None:
        text += "; in diesem Lauf " + ", ".join(f"{t} {lauf['zweige'][z]}" for z, t in ZWEIGE.items())
    return text


def _zusammenfassung(kandidaten, lauf, schon, grenze, gruende, fehlende=0, erste=False):
    """Text der Abrufstatistik und des Logs, nur Zahlen. `schon`, `fehlende`: angefragte Dateien und Dateien mit HTTP
    404/410 dieser Nacht vor diesem Lauf; `erste`: erste Nacht mit Dokumenten (grenze_der_nacht)."""
    ergebnisse, versucht = lauf["ergebnisse"], lauf["versucht"]
    arten = Counter(e["trefferart"] for e in ergebnisse if e["status"] == "ok")
    erkannt = sum(arten[a] for a in pdfkopf.MIT_KENNUNG)
    fehler = Counter(e["status"] for e in ergebnisse if e["status"] != "ok")
    nachrang = sum(1 for k in kandidaten if k["_fehlversuche"])
    auswahl_ = Counter(k["quelle"] for k in kandidaten)
    teile = [f"Auswahl {len(kandidaten)} Dateien (neu, geändert oder nach einem Fehlversuch erneut: {nachrang}), in "
             f"diesem Lauf {versucht} (in dieser Nacht {schon + versucht} von höchstens {grenze}"
             + (", erste Nacht mit Dokumenten" if erste else "") + ")",
             "Herkunft: Auswahl " + ", ".join(f"aus {q} {auswahl_[q]}" for q in QUELLEN) + "; in diesem Lauf "
             + ", ".join(f"aus {q} {lauf['quellen'][q]}" for q in QUELLEN)
             + f"; Vorlagen ohne PDF-Datei {gruende['ohne_datei']}",
             _regel_text(kandidaten, lauf),
             f"erkannt {erkannt} (" + ", ".join(f"{a} {arten[a]}" for a in pdfkopf.MIT_KENNUNG) + ")",
             "ohne Kennung " + ", ".join(f"{a} {arten[a]}" for a in pdfkopf.OHNE_KENNUNG),
             "nicht gelesen oder geprüft " + (", ".join(f"{s} {n}" for s, n in sorted(fehler.items())) or "0"),
             f"fehlende Dateien (HTTP 404/410): in diesem Lauf {lauf['fehlende']}, in dieser Nacht "
             f"{fehlende + lauf['fehlende']} (bei {GRENZE_FEHLENDE_DATEI} endet der Schritt für die Nacht)",
             "übersprungen: " + ", ".join(f"{GRUENDE[g]} {gruende[g]}" for g in GRUENDE)]
    return "; ".join(teile)


def schritt():
    """`python -m pipeline dokumente` (pages.yml nach dem Abruf). Ohne beide Freigaben: keine Anfrage, nichts
    geschrieben. Sonst eine Zeile `dokumente` in der Abrufstatistik (Anfragen, Dateien, erkannt, übersprungen je Grund),
    auch wenn der Schritt ohne Anfrage endet. Programm- und Einstellungsfehler: vermerkt (12-Stunden-Regel) und laut
    weitergereicht."""
    if not freigegeben():
        print("Dokumente (PDF-Köpfe): abgeschaltet; ohne RATSATLAS_STADT_INFORMIERT=ja und RATSATLAS_PDF_FREIGEGEBEN=ja "
              "keine Anfrage (Entscheidung 13.11.2026).")
        return
    vorher = abruf.statistik()
    zeile = {"datum": _now(), "liste": SCHLUESSEL, "modus": "pdf-koepfe", "objekte": 0}
    try:
        zeile["ergebnis"] = _lauf(zeile)
    except Exception as e:
        zeile["ergebnis"] = f"programmfehler: {type(e).__name__}: {e}"[:300]
        try:
            _abbruch_vermerken(e, abruf.uhr())
        except Exception as f:   # den eigentlichen Fehler nicht verdrängen
            sessionnet._warnung(f"Abbruch der Dokumente nicht im Zustand vermerkt ({type(f).__name__}: {f})")
        raise
    finally:
        sessionnet._differenz(zeile, vorher)
        sessionnet._statistik_sicher(zeile)
    print(f"Dokumente (PDF-Köpfe): {zeile['ergebnis']}")


def _uebersprungen(grund, warnung=False):
    (sessionnet._warnung if warnung else print)(f"Dokumente übersprungen ({grund}); keine Anfrage.")
    return f"übersprungen: {grund}"


def _lauf(zeile):
    """Prüfungen vor der ersten Anfrage, Auswahl, Lesen und Prüfen; liefert den Text für die Abrufstatistik."""
    jetzt = abruf.uhr()
    lokal = abruf.lokal(config.OPARL_BODY)
    grenze = hoechstens()
    if grenze <= 0:
        return _uebersprungen(f"{HOECHSTENS}={os.environ.get(HOECHSTENS)!r} ist 0, negativ oder unlesbar", True)
    fehlt = [f.name for f in (config.PAPERS, config.ORGANIZATIONS, config.BERATUNGEN) if not f.exists()]
    if fehlt:   # ohne Gremien und Beratungen ließen sich Ausschuss- und Öffentlichkeitsregel nicht anwenden
        return _uebersprungen(f"Rohdaten fehlen ({', '.join(fehlt)})")
    if not lokal and not abruf.im_zeitfenster():
        return _uebersprungen(f"außerhalb des Zeitfensters {config.ABRUF_ZEITFENSTER} Uhr")
    if not lokal and not config.KONTAKT:
        raise ValueError("RATSATLAS_KONTAKT fehlt (Kontakt im User-Agent ist Pflicht, CLAUDE.md 5.1); keine Anfrage "
                         "gesendet")
    z = sessionnet._zustand_pruefen()
    grund = sessionnet._pause_grund(z, lokal)
    if grund:
        return _uebersprungen(grund, True)
    d, meldungen = _eigener_zustand(z, jetzt, grenze)
    if meldungen:
        sessionnet._zustand_setzen(SCHLUESSEL, d)
        sessionnet._warnung(f"{config.ZUSTAND.name}: " + "; ".join(meldungen) + " (neu geschrieben)")
    grund = _pause(d, jetzt)
    if grund:
        return _uebersprungen(grund, True)
    if not _metadaten_dieser_nacht(lokal, jetzt):
        return _uebersprungen("Abruf der Metadaten in dieser Nacht nicht vollständig (Vorrang der Metadaten)")
    nacht = _nacht(jetzt)
    schon = d.get("dateien", 0) if d.get("nacht") == nacht else 0
    fehlende = d.get("fehlende", 0) if d.get("nacht") == nacht else 0   # HTTP 404/410 dieser Nacht (eine neue: 0)
    eintraege = laden()
    grenze, erste = grenze_der_nacht(eintraege, nacht)
    if erste:
        print(f"Dokumente: erste Nacht mit Dokumenten: höchstens {ERSTE_NACHT} Dateien (Entscheidung 17.11.2026 (3)); "
              f"in dieser Nacht höchstens {grenze}")
    roh = [json.loads(x) for x in config.PAPERS.read_text(encoding="utf-8").splitlines() if x.strip()]
    orgs = json.loads(config.ORGANIZATIONS.read_text(encoding="utf-8"))
    beratungen = [json.loads(x) for x in config.BERATUNGEN.read_text(encoding="utf-8").splitlines() if x.strip()]
    kandidaten, gruende = auswahl(roh, orgs, beratungen, eintraege)
    print(f"Dokumente: nur Verwaltungsvorlagen mit Datum ab dem {AB_DATUM:%d.%m.%Y} (Entscheidung 17.11.2026 (4)); "
          f"übergangen mit älterem Datum {gruende['vor_wahlperiode']}, ohne lesbares Datum {gruende['ohne_datum']}")
    anlagen = sum(1 for k in kandidaten if k["quelle"] == "auxiliaryFile")
    if anlagen or gruende["ohne_datei"] or gruende["nur_uebergangen"]:
        print(f"Dokumente: {anlagen} Dateien aus auxiliaryFile ausgewählt (ohne mainFile, Regel B, Entscheidungen "
              f"17.11.2026 (1) und (6)); {gruende['ohne_datei']} Verwaltungsvorlagen ohne mainFile und ohne PDF-Datei "
              f"in auxiliaryFile; {gruende['nur_uebergangen']} Verwaltungsvorlagen ohne Datei, weil alle PDF-Dateien "
              "das Wort „Vorlage“ und eine andere Nummer NNNN/JJJJ tragen; " + _regel_text(kandidaten))
    print("Dokumente: " + adressformen_text(kandidaten))   # ohne Anfrage (Entscheidung 03.12.2026 (1))
    rest = max(grenze - schon, 0)
    lauf = {"ergebnisse": [], "versucht": 0, "quellen": Counter(), "zweige": Counter(), "fehlende": 0}
    ergebnis = f"übersprungen: Obergrenze dieser Nacht erreicht ({schon} von höchstens {grenze})"
    try:
        if rest and kandidaten and not selbsttest():   # vor der ersten Anfrage: ohne heilen Prüfprozess keine
            ergebnis = _uebersprungen("Prüfprozess besteht den Selbsttest an der eingebauten Probedatei nicht (pypdf "
                                      "fehlt, andere Version oder Absturz)", True)
        elif rest:
            ergebnis = _lesen(kandidaten[:rest], nacht, schon, lauf, zeile, fehlende)
    finally:
        if config.DOKUMENTE.exists():   # angehängte Einträge zusammenführen (je Datei einer, geordnet)
            _schreiben({**eintraege, **{e["file"]: e for e in lauf["ergebnisse"]}})
    return f"{ergebnis}; " + _zusammenfassung(kandidaten, lauf, schon, grenze, gruende, fehlende, erste)


def _lesen(auswahl_, nacht, schon, lauf, zeile, fehlende=0):
    """Dateien nacheinander lesen und prüfen; zählt je Datei vor dem Senden (`dokumente.dateien`, `lauf["versucht"]`).
    HTTP 404 oder 410 auf eine Datei (Entscheidung 17.11.2026 (2)): zur Datei vermerkt, gezählt (`dokumente.fehlende`
    zur Nacht, mit `fehlende` aus früheren Läufen derselben Nacht; `lauf["fehlende"]`), weiter mit der nächsten Datei;
    die GRENZE_FEHLENDE_DATEI-te dieser Nacht beendet den Schritt wie vorher eine einzelne (Abbruch der Art `http`,
    `letzter_abbruch`, keine Nacht mit möglicher Sperre). Liefert „ok“, „unterbrochen: …“ (Zeitfenster) oder
    „abbruch: …“."""
    gelesen, ergebnisse = 0, lauf["ergebnisse"]
    for k in auswahl_:
        lauf["versucht"] += 1
        lauf["quellen"][k["quelle"]] += 1
        lauf["zweige"][k["_zweig"]] += 1
        # mit der Nacht auch die Zahl der fehlenden Dateien (in einer neuen Nacht 0: entfernt)
        _eigener_zustand_setzen(nacht=nacht, dateien=schon + lauf["versucht"],
                                fehlende=fehlende + lauf["fehlende"] or None)
        daten = None
        try:
            daten = abruf.get_datei(k["url"], MAX_BYTES, LESEFRIST)
            e = pruefen(daten)
            # ein gescheiterter Prüfprozess ist kein Ergebnis der Datei: vorläufig (Fehlversuch)
            e.update(sha256=hashlib.sha256(daten).hexdigest(), groesse=len(daten),
                     fehlversuche=k["_fehlversuche"] + 1 if vorlaeufig(e["status"]) else 0)
            gelesen += 1
        except abruf.Abbruch as a:
            status = ("zu_gross" if a.art == "zu_gross" else "adresse" if a.art == "adresse"
                      else "kein_pdf" if a.art == "unlesbar"
                      else f"http_{a.code}" if a.art == "http" and a.code not in sessionnet.SPERRE_HTTP else None)
            leer = {"trefferart": "", "kennung": "", "fehlerart": "", "sha256": "", "groesse": None}
            if status:   # dateibezogene Ergebnisse: so wird die Datei erst nach einer Änderung erneut gelesen
                _vermerken(k, {"status": status, **leer, "fehlversuche": 0}, ergebnisse, zeile)
            elif _abbruch_status(a):   # kann an der Datei liegen: vorläufig, in der nächsten Nacht hinter den anderen
                _vermerken(k, {"status": _abbruch_status(a), **leer, "fehlversuche": k["_fehlversuche"] + 1},
                           ergebnisse, zeile)
            if a.art in ("zu_gross", "adresse"):
                continue
            if a.art == "http" and a.code in FEHLENDE_DATEI_HTTP:   # liegt an der Datei, kein Sperrsignal
                a = _fehlende_datei(k, a, nacht, fehlende, lauf)
                if a is None:
                    continue   # nächste Datei im festen Abstand (abruf._anfrage), ohne letzter_abbruch
            if a.art == "zeitfenster":
                return f"unterbrochen: Zeitfenster endete ({a})"
            meldung = _abbruch_vermerken(a, abruf.uhr())
            sessionnet._warnung(meldung)
            return f"abbruch: {a}"[:300]
        finally:
            daten = None   # die Datei nur im Arbeitsspeicher, nach der Prüfung verworfen (auch bei einem Fehler)
        _vermerken(k, e, ergebnisse, zeile)
    if gelesen:   # ein Lauf ohne Abbruch mit gelesener Datei setzt die eigene Zählung zurück
        _eigener_zustand_setzen(verdacht=None)
    return "ok"


def _fehlende_datei(k, a, nacht, fehlende, lauf):
    """HTTP 404 oder 410 (`a`) auf die Datei `k` (Entscheidung 17.11.2026 (2)): zählen (`lauf["fehlende"]`, im Zustand
    `dokumente.fehlende` mit `fehlende` aus früheren Läufen derselben Nacht); endet die Nacht damit nicht, einmal je
    Nacht die Probe der accessUrl (_probe_faellig, _probe_accessurl; Entscheidung 03.12.2026 (1)): Ihre Antwort 404 oder
    410 zählt mit, ein Erfolg nicht; ein anderer Abbruch der Probe (außer `zu_gross`, `adresse` und `unlesbar`, seit der
    Entscheidung 03.12.2026 (2): keine PDF-Kennung zählt bei der Probe nur als Ergebnis) wird zurückgegeben und
    wirkt wie bei jeder Datei. Liefert None (weiter mit der nächsten Datei) oder den Abbruch, der den Schritt beendet
    (die GRENZE_FEHLENDE_DATEI-te Antwort 404/410 dieser Nacht: dieselbe Art und dieselben Folgen wie vorher eine
    einzelne 404, mit dem Grund vorn in der Meldung)."""
    lauf["fehlende"] += 1
    n = fehlende + lauf["fehlende"]
    _eigener_zustand_setzen(fehlende=n)
    if n < GRENZE_FEHLENDE_DATEI and _probe_faellig(k, nacht):
        p = _probe_accessurl(k, nacht, a.code)
        if p is not None and p.art == "http" and p.code in FEHLENDE_DATEI_HTTP:
            lauf["fehlende"] += 1
            n += 1
            _eigener_zustand_setzen(fehlende=n)
            a = p
        elif p is not None and p.art not in ("zu_gross", "adresse", "unlesbar"):
            # „unlesbar“ (keine PDF-Kennung, etwa eine HTML-Seite) ist bei der Probe nur ein Ergebnis, keine Nacht mit
            # möglicher Sperre (Entscheidung 03.12.2026 (2), Antwort A); vermerkt in `probe_accessurl`
            return p
    if n < GRENZE_FEHLENDE_DATEI:
        return None
    return abruf.Abbruch(f"{n} Dateien mit HTTP 404 oder 410 in dieser Nacht (Grenze {GRENZE_FEHLENDE_DATEI}; "
                         f"vielleicht hat sich die Form der Adressen geändert), zuletzt {a}", a.art, a.ziel, a.code,
                         a.nicht_vor)


def _probe_faellig(k, nacht):
    """Probe der accessUrl nach HTTP 404/410 auf die downloadUrl der Datei `k` (Entscheidung 03.12.2026 (1))? Nur wenn
    die Anfrage an `downloadUrl` ging, die Datei eine `accessUrl` hat, die in der Vergleichsform (_adresse) anders lautet
    und auf dem Host der OParl-API liegt (auf_oparl_host: Schema, Host und Port wie config.OPARL_BODY), und in dieser
    Nacht noch keine Probe vermerkt ist (`dokumente.probe_accessurl.nacht`; unlesbar: keine)."""
    dl, acc = k.get("downloadUrl"), k.get("accessUrl")
    if not (isinstance(dl, str) and dl and k.get("url") == dl and isinstance(acc, str) and acc):
        return False
    if _adresse(acc) is None or _adresse(acc) == _adresse(dl) or not auf_oparl_host(acc):
        return False
    d = sessionnet._zustand().get(SCHLUESSEL)
    p = d.get(PROBE) if isinstance(d, dict) else None
    if p is None:
        return True
    return isinstance(p, dict) and isinstance(p.get("nacht"), str) and p["nacht"] != nacht


def _probe_accessurl(k, nacht, ausloeser):
    """Die accessUrl der Datei `k` einmal anfragen und prüfen wie eine Datei (abruf.get_datei, pruefen; Entscheidung
    03.12.2026 (1)), ohne den Eintrag der Datei zu ändern. Vor dem Senden im Zustand vermerkt (`dokumente.
    probe_accessurl` mit der Nacht: höchstens eine Probe je Nacht, auch nach einem Absturz), danach mit dem Ergebnis:
    `http` („2xx“ bei Erfolg, sonst der Code oder leer), `ergebnis` („ok“ oder die Art des Abbruchs), `status` und
    `trefferart` des Prüfprozesses, `kopf_erkannt` (Kennung erkannt), die Formen beider Adressen (adressform) und der
    auslösende Code; dazu eine Zeile im Log ohne Nummern. Die Antwort bleibt nur im Arbeitsspeicher und wird verworfen.
    Liefert None (Erfolg) oder den Abbruch der Probe."""
    eintrag = {"nacht": nacht, "zeit": abruf.uhr().isoformat(timespec="seconds"), "ausloeser": ausloeser,
               "form_downloadUrl": adressform(k["downloadUrl"]), "form_accessUrl": adressform(k["accessUrl"])}
    _eigener_zustand_setzen(**{PROBE: {**eintrag, "ergebnis": "gesendet"}})
    daten, fehler = None, None
    try:
        daten = abruf.get_datei(k["accessUrl"], MAX_BYTES, LESEFRIST)
        e = pruefen(daten)
        ergebnis = {"http": "2xx", "ergebnis": "ok", "status": e["status"], "trefferart": e["trefferart"],
                    "kopf_erkannt": e["status"] == "ok" and e["trefferart"] in pdfkopf.MIT_KENNUNG}
    except abruf.Abbruch as a:
        fehler = a
        ergebnis = {"http": str(a.code) if a.art == "http" and isinstance(a.code, int) else "",
                    "ergebnis": a.art or "abbruch", "status": "", "trefferart": "", "kopf_erkannt": False}
    finally:
        daten = None   # nur im Arbeitsspeicher, nach der Prüfung verworfen (auch bei einem Fehler)
    _eigener_zustand_setzen(**{PROBE: {**eintrag, **ergebnis}})
    if fehler is None:
        kopf = ("Kopf erkannt" if ergebnis["kopf_erkannt"] else "Kopf nicht erkannt") + \
            f" (Status {ergebnis['status']}" + (f", Trefferart {ergebnis['trefferart']})" if ergebnis["trefferart"]
                                                 else ")")
        antwort = "HTTP 2xx"
    else:
        kopf = "Kopf nicht geprüft"
        antwort = (f"HTTP {ergebnis['http']}" if ergebnis["http"]
                   else f"ohne HTTP-Status (Abbruch {ergebnis['ergebnis']})")
        if fehler.art == "http" and fehler.code in FEHLENDE_DATEI_HTTP:
            kopf += ", zählt zur Grenze der fehlenden Dateien"
    print(f"Dokumente: Probe accessUrl nach {ausloeser} auf downloadUrl: {antwort}, {kopf}; Form downloadUrl "
          f"{eintrag['form_downloadUrl']}, accessUrl {eintrag['form_accessUrl']}")
    return fehler


def _abbruch_status(a):
    """Vorläufiger Status einer Datei nach einem Abbruch, der an ihr liegen kann: HTTP 401/403/429
    (`abbruch_http_<Code>`), Weiterleitung, „aufgegeben“ (nach 429/5xx) und `sperre` (Zeitüberschreitung, Lesefrist,
    abgeschnittene Antwort); None für Abbrüche der Ausführungsumgebung (tls, proxy) und alle übrigen."""
    if a.art == "http" and a.code in sessionnet.SPERRE_HTTP:
        status = f"abbruch_http_{a.code}"
    elif a.art in ("sperre", "aufgegeben", "weiterleitung"):
        status = f"abbruch_{a.art}"
    else:
        return None
    return status if RE_ABBRUCH.fullmatch(status) else None


def _vermerken(k, e, ergebnisse, zeile):
    # Zeitpunkt nach derselben Uhr wie die Nacht (abruf.uhr, im Betrieb die Systemzeit wie _now): erste_nacht vergleicht
    # die Nacht der Einträge mit der des Laufs
    eintrag = {"file": k["file"], "paper": k["paper"], "quelle": k["quelle"],
               "zeit": abruf.uhr().isoformat(timespec="seconds"),
               **{m: k[m] for m in MERKMALE},
               **{f: e[f] for f in ("status", "trefferart", "kennung", "fehlerart", "sha256", "groesse",
                                    "fehlversuche")}}
    _anhaengen(eintrag)
    ergebnisse.append(eintrag)
    zeile["objekte"] = len(ergebnisse)
