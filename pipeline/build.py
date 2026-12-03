"""Normalisierung der Rohdaten in eine SQLite-Datenbank (data/build/allris.sqlite)."""
import csv
import json
import re
import random
import sqlite3
import unicodedata
from collections import Counter

from . import actors, config, dokumente, maske, pdfkopf
from .geo import Ortsteile
from .geocode import (ANDERE_FORM, AUSSCHLUSS, WEG, Gazetteer, beziehungen, erkannte_arten, hausnummer_punkt_erlaubt,
                      nicht_erkannte_arten, plan_numbers, punkt_ausschluss, sperrmenge, vorlagenart_bezeichnung)
from .plans import Plans, plan_locations
from . import volltext
from .objekte import Objekte

SCHEMA = """
CREATE TABLE source (
  name TEXT PRIMARY KEY, url TEXT, license TEXT, retrieved_at TEXT);
CREATE TABLE organization (
  id TEXT PRIMARY KEY, name TEXT, short_name TEXT, org_type TEXT, classification TEXT,
  label TEXT, start_date TEXT, end_date TEXT, web TEXT, source TEXT);
CREATE TABLE paper (
  id TEXT PRIMARY KEY, reference TEXT, name TEXT, paper_type TEXT, date TEXT,
  under_direction_of TEXT REFERENCES organization, web TEXT,
  main_file_url TEXT, main_file_name TEXT, source TEXT);
CREATE TABLE paper_relation (
  parent_id TEXT, child_id TEXT, source TEXT, PRIMARY KEY (parent_id, child_id));
-- relatedPaper (wie geliefert, auch von ausgelassenen Vorlagen): nur für den Datenschutz, in beiden Richtungen eine
-- Beziehung wie paper_relation (geocode.sperrmenge in build und check.erlaubnis, seit Runde 20 auch Titelmaske
-- maske.aus_db und Volltextkette volltext.einwohner_kette); der Export zeigt nur paper_relation
CREATE TABLE paper_related (
  paper_id TEXT, related_id TEXT, source TEXT, PRIMARY KEY (paper_id, related_id));
CREATE TABLE meeting (
  id TEXT PRIMARY KEY, name TEXT, start_date TEXT, cancelled INTEGER, source TEXT);
CREATE TABLE agenda_item (
  id TEXT PRIMARY KEY, meeting_id TEXT REFERENCES meeting, number TEXT, name TEXT,
  result TEXT, public INTEGER, source TEXT);
-- je Eintrag der Beratungsfolge einer Vorlage eine Zeile und eine Station der Prozesslinie (Entscheidung 17.11.2026
-- (14)); `position` ist die Stelle in der Liste `consultation` der Vorlage. Dieselbe Kennung kann in derselben Vorlage
-- mehrfach stehen, je Eintrag mit eigener Sitzung und eigenem TOP (im Lauf vom 17.11.2026 7.562-mal; vorher galten
-- `id` bzw. `id` und `paper_id` als Schlüssel, und nur der letzte Eintrag blieb)
CREATE TABLE consultation (
  id TEXT, paper_id TEXT REFERENCES paper, position INTEGER,
  organization_id TEXT REFERENCES organization, role TEXT, authoritative INTEGER,
  meeting_id TEXT REFERENCES meeting, agenda_item_id TEXT REFERENCES agenda_item,
  source TEXT, link_source TEXT, PRIMARY KEY (id, paper_id, position));
CREATE TABLE location (
  id TEXT PRIMARY KEY, street TEXT, postal_code TEXT, sub_locality TEXT, description TEXT,
  lon REAL, lat REAL, ortsteil TEXT, ortsteil_nr INTEGER, stadtbezirk TEXT,
  level TEXT /* adresse | strasse | ortsteil | stadtbezirk | objekt | bebauungsplan */, source TEXT);
CREATE TABLE paper_location (
  paper_id TEXT REFERENCES paper, location_id TEXT REFERENCES location, stage TEXT,
  method TEXT, confidence TEXT, evidence TEXT, source_object TEXT,
  PRIMARY KEY (paper_id, location_id, method));
CREATE TABLE paper_plan (
  paper_id TEXT REFERENCES paper, plan_nr TEXT, evidence TEXT, match TEXT,
  PRIMARY KEY (paper_id, plan_nr));
-- Ortsbezüge aus dem Titel, die einem eindeutig zugeordneten Bebauungsplan weichen (Vorrang B3, Audit)
CREATE TABLE plan_precedence (
  paper_id TEXT REFERENCES paper, location_id TEXT REFERENCES location, method TEXT, evidence TEXT);
CREATE TABLE paper_originator (
  paper_id TEXT REFERENCES paper, actor TEXT, actor_type TEXT,
  organization_id TEXT REFERENCES organization, method TEXT, evidence TEXT, derived INTEGER);
-- confidence und kennung nur bei der Federführung aus dem Kopf der Vorlage (method „pdf_kopf“ aus mainFile,
-- „pdf_kopf_anlage“ aus auxiliaryFile; pipeline/dokumente.py: Kennung wie „VI/61“, ohne Organisation; Dezernat und
-- Dienststelle ordnet export über die Ämtertabelle zu, pipeline/aemter.py), sonst NULL
CREATE TABLE paper_responsibility (
  paper_id TEXT REFERENCES paper, organization_id TEXT REFERENCES organization, kind TEXT,
  method TEXT, evidence TEXT, derived INTEGER, confidence TEXT, kennung TEXT);
-- Vorlagen, die der Aufbau auslässt (ohne Drucksachennummer oder als gelöscht gemeldet, einlesen()); Zählung in der
-- Ausgabe von check; für den Datenschutz Startmenge ohne Hauskoordinate (check.erlaubnis, maske.aus_db), ihre
-- Beziehungen in paper_relation
CREATE TABLE skipped_paper (id TEXT PRIMARY KEY, reason TEXT, source TEXT);
-- Ortsangaben (OParl-Kennung) ausgelassener Vorlagen: kein genauer Punkt, auch nicht bei anderen Vorlagen mit derselben
-- Ortsangabe (build: grob); check prüft das
CREATE TABLE skipped_location (paper_id TEXT, location_id TEXT, PRIMARY KEY (paper_id, location_id));
-- Vorlagen, deren Vorlagenart nicht als Zeichenkette kam (Liste, Objekt; einlesen() macht Text daraus): Vorlagenart
-- gilt als nicht erkennbar, keine Hauskoordinate (Entscheidung 10.11.2026); check.erlaubnis liest sie
CREATE TABLE paper_type_other_form (paper_id TEXT PRIMARY KEY);
CREATE INDEX consultation_paper ON consultation(paper_id);
CREATE INDEX relation_child ON paper_relation(child_id);
CREATE INDEX paper_location_loc ON paper_location(location_id);
CREATE INDEX location_ortsteil ON location(ortsteil);
CREATE INDEX originator_paper ON paper_originator(paper_id);
CREATE INDEX responsibility_paper ON paper_responsibility(paper_id);
"""


def _read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


# Listenwertige Felder einer Vorlage (OParl 1.1) und ihrer Beratungen. Kommt statt der Liste ein einzelnes Objekt bzw.
# eine einzelne Adresse, wird es zur Liste mit diesem Element, null zur leeren Liste (Gegenprüfung der Generalprobe
# 09./10.11.2026: sonst Abbruch oder Werte, die in Zeichen zerlegt werden)
LISTENFELDER = ("auxiliaryFile", "consultation", "keyword", "location", "originatorOrganization", "originatorPerson",
                "relatedPaper", "subordinatedPaper", "superordinatedPaper", "underDirectionOf")
BERATUNG_LISTENFELDER = ("keyword", "organization")
# Gründe für das Auslassen (Spalte reason in skipped_paper) und ihr Text im Log von build und in der Ausgabe von check
OHNE_NUMMER = "ohne Drucksachennummer"
NUMMER_UNERWARTET = "Drucksachennummer in unerwarteter Form"
# von der Stadt als gelöscht gemeldet (OParl `deleted: true`, ersetzt die Vorlage über ihre Kennung): Art und Titel
# unbekannt, daher wie eine Vorlage ohne Drucksachennummer (Prüfung r19b: sonst verloren die verbundenen Vorlagen die
# Sperre)
GELOESCHT = "gelöscht"
AUSLASSUNG = {OHNE_NUMMER: "ohne Drucksachennummer", NUMMER_UNERWARTET: "mit Drucksachennummer in unerwarteter Form",
              GELOESCHT: "als gelöscht gemeldet (OParl deleted)"}
# Listen, deren Einträge build als Objekte mit Kennung liest: andere Einträge (etwa nur eine Adresse) fallen heraus
OBJEKTLISTEN = ("consultation", "location")
# Listen von Adressen, die build als Kennung (Zeichenkette) liest; in Beratungen das Gremium. Ein eingebettetes Objekt
# zählt mit seiner `id`, Einträge ohne Kennung fallen heraus (sonst Abbruch: Objekte sind keine Schlüssel)
ADRESSLISTEN = ("originatorOrganization", "originatorPerson", "relatedPaper", "subordinatedPaper",
                "superordinatedPaper", "underDirectionOf")
BERATUNG_ADRESSLISTEN = ("organization",)
BEZIEHUNGEN = ("subordinatedPaper", "superordinatedPaper")
# weitere Beziehung nur für den Datenschutz (Tabelle paper_related)
VERWANDT = "relatedPaper"


def _als_liste(obj, feld, angeglichen):
    wert = obj.get(feld)
    if isinstance(wert, list):
        return wert
    if feld in obj:
        angeglichen[feld] += 1
    return [] if wert is None else [wert]


def _adressen(werte, feld, angeglichen):
    out = []
    for x in werte:
        if isinstance(x, dict) and isinstance(x.get("id"), str) and x["id"]:
            angeglichen[f"{feld} (Objekt statt Adresse)"] += 1
            x = x["id"]
        if isinstance(x, str) and x:
            out.append(x)
        else:
            angeglichen[f"{feld} (Eintrag ohne Kennung)"] += 1
    return out


def _text(wert):
    """Zeichenkettenteile eines Werts in anderer Form (Liste, Objekt; Zahlen als Text) in der Reihenfolge der Quelle."""
    if isinstance(wert, str):
        return [wert.strip()] if wert.strip() else []
    if isinstance(wert, (int, float)) and not isinstance(wert, bool):
        return [str(wert)]
    teile = wert.values() if isinstance(wert, dict) else wert if isinstance(wert, list) else ()
    return [t for x in teile for t in _text(x)]


def einlesen(papers):
    """Vorlagen aus den Rohdaten in der Form, die build erwartet, vor jeder Verwendung (data/raw bleibt unverändert):
    listenwertige Felder als Liste (LISTENFELDER, in Beratungen BERATUNG_LISTENFELDER), in OBJEKTLISTEN nur Objekte mit
    Kennung, in ADRESSLISTEN (in Beratungen BERATUNG_ADRESSLISTEN) nur Kennungen (eingebettetes Objekt → seine `id`),
    `mainFile` nur als Objekt, `paperType` null oder fehlend wie eine leere Vorlagenart (""), in anderer Form (Liste,
    Objekt) als Text aus ihren Zeichenkettenteilen, damit die Regel für Eingaben greift (geocode.EINGABE), und mit dem
    Kennzeichen geocode.ANDERE_FORM (Vorlagenart nicht erkennbar, keine Hauskoordinate; Entscheidung 10.11.2026).
    Vorlagen ohne Drucksachennummer (`reference` fehlt, null oder leer) oder mit einer, die keine Zeichenkette ist,
    und als gelöscht gemeldete Vorlagen (`deleted: true`) werden ausgelassen, nie mit erfundener Nummer; ihre
    Beziehungen (BEZIEHUNGEN und VERWANDT) und die Kennungen ihrer Ortsangaben (`location`) bleiben für den Datenschutz
    erhalten. Liefert (Vorlagen, ausgelassene Vorlagen als {id, grund, BEZIEHUNGEN, VERWANDT, location}, Zähler der
    angeglichenen Felder)."""
    out, ausgelassen, angeglichen = [], [], Counter()
    for roh in papers:
        ref = roh.get("reference")
        if roh.get("deleted") or not isinstance(ref, str) or not ref.strip():
            grund = (GELOESCHT if roh.get("deleted") else OHNE_NUMMER if ref is None or isinstance(ref, str)
                     else NUMMER_UNERWARTET)
            ausgelassen.append({"id": roh["id"], "grund": grund,
                                **{f: _adressen(_als_liste(roh, f, Counter()), f, Counter())
                                   for f in BEZIEHUNGEN + (VERWANDT, "location")}})
            continue
        p = dict(roh)
        for feld in LISTENFELDER:
            p[feld] = _als_liste(roh, feld, angeglichen)
        for feld in OBJEKTLISTEN:
            gut = [x for x in p[feld] if isinstance(x, dict) and isinstance(x.get("id"), str) and x["id"]]
            angeglichen[f"{feld} (Eintrag ohne Objekt oder Kennung)"] += len(p[feld]) - len(gut)
            p[feld] = gut
        for feld in ADRESSLISTEN:
            p[feld] = _adressen(p[feld], feld, angeglichen)
        p["consultation"] = [{**c, **{f: _als_liste(c, f, angeglichen) for f in BERATUNG_LISTENFELDER}}
                             for c in p["consultation"]]
        for c in p["consultation"]:
            for feld in BERATUNG_ADRESSLISTEN:
                c[feld] = _adressen(c[feld], f"consultation/{feld}", angeglichen)
        if p.get("mainFile") is not None and not isinstance(p["mainFile"], dict):
            angeglichen["mainFile (kein Objekt)"] += 1
            p["mainFile"] = None
        typ = p.get("paperType")
        if typ is None:
            p["paperType"] = ""
        elif not isinstance(typ, str):
            angeglichen["paperType (keine Zeichenkette)"] += 1
            p["paperType"] = "; ".join(_text(typ))
            p[ANDERE_FORM] = True   # Vorlagenart nicht erkennbar: keine Hauskoordinate (geocode.vorlagenart_erkannt)
        out.append(p)
    return out, ausgelassen, +angeglichen


def _je_kennung_einmal(roh):
    """Rohdaten der Vorlagen je Kennung einmal: Dieselbe Vorlage kann beim seitenweisen Abruf zweimal vorkommen (neue
    Vorlagen verschieben die Seiten); doppelt eingetragene Einreichende und Zuständigkeiten vermeiden (Code-Prüfung
    23.10.2026). Als gelöscht gemeldete Vorlagen (`deleted`) nur, wenn es die Kennung nicht auch ohne Löschvermerk gibt;
    einlesen lässt sie aus und behält ihre Kennung für den Datenschutz (Prüfung r19b)."""
    vorhanden = {p["id"]: p for p in roh if not p.get("deleted")}
    geloescht = {p["id"]: p for p in roh if p.get("deleted") and p["id"] not in vorhanden}
    return [*vorhanden.values(), *geloescht.values()]


# Postleitzahl (fünfstellig, 5xxxx, als ganzes Wort): die einzige Zahl, die in Ortsangaben der Stadt stehen bleibt;
# check.datenschutz prüft mit derselben Regel (PLZ)
PLZ = re.compile(r"\b5[0-9]{4}\b")
# jede andere Ziffernfolge gilt als Hausnummer und fällt samt Buchstabenzusatz und Liste weg („12a“, „12-14“, „12/14“),
# auch längere: Vorher blieben fünf- und mehrstellige Nummern ganz oder teilweise stehen („Bebauungsplan 61459/04“ als
# „Bebauungsplan 61459/“, „Flurstück 12345/6“, „50823Köln“), und check meldete sie als Hausnummer (Prüfung r20a, zweite
# Korrektur)
_NUMMER = re.compile(r"(?<!\d)(?!\b5[0-9]{4}\b)\d+(?:\s?[a-zA-Z](?![a-zA-ZäöüÄÖÜß]))?"
                     r"(?:\s*(?:-|–|/|bis)\s*\d+(?:\s?[a-zA-Z](?![a-zA-ZäöüÄÖÜß]))?)*")


def _ziffern_angleichen(text):
    """Jedes Zeichen, dessen NFKC-Form eine Ziffer enthält, in dieser Form („½“ als „1/2“, „¹“ als „1“, „⒓“ als
    „12“): Für \\d sind solche Zeichen keine Ziffern, für die Titelmaske (maske._falten) schon. Vorher blieb
    „Severinstraße 12½“ als „Severinstraße ½“ stehen, und check hätte die Veröffentlichung mit einem Befund angehalten,
    den die Maske nicht behebt (Prüfung r20a, dritte Korrektur)."""
    return "".join(c if c.isdecimal() or not any(d.isdigit() for d in unicodedata.normalize("NFKC", c))
                   else unicodedata.normalize("NFKC", c).replace("\u2044", "/").rstrip(".") for c in text)


def ziffer_ausser_plz(text):
    """Steht in einer Ortsangabe eine Ziffer (auch nach NFKC, _ziffern_angleichen) außerhalb einer Postleitzahl?
    Dieselbe Regel wie ohne_hausnummer; check prüft damit die Ortsangaben der Stadt."""
    return bool(re.search(r"\d", PLZ.sub("", _ziffern_angleichen(text or ""))))


def ohne_hausnummer(text):
    """Ortsangabe der Stadt ohne Hausnummer (CLAUDE.md 5.2): bisher hätte eine Hausnummer in der Quelle die
    tägliche Veröffentlichung angehalten, statt die Straße zu zeigen (Code-Prüfung 23.10.2026). Ziffern auch nach NFKC
    (_ziffern_angleichen; Prüfung r20a, dritte Korrektur)."""
    out = re.sub(r"\s+,", ",", re.sub(r"\s{2,}", " ", _NUMMER.sub("", _ziffern_angleichen((text or "").strip()))))
    out = out.strip(" ,")
    return out or None


def build():
    for path in (config.PAPERS, config.ORGANIZATIONS):
        if not path.exists():
            raise SystemExit(f"Fehlt: {path} – zuerst `python -m pipeline fetch` ausführen.")
    if not config.CONSULTATIONS_LITE.exists():
        print(f"Hinweis: {config.CONSULTATIONS_LITE} fehlt – Beratungen ohne Sitzung/TOP.")
    papers, ausgelassen, angeglichen = einlesen(_je_kennung_einmal(_read_jsonl(config.PAPERS)))
    for grund, n in sorted(Counter(a["grund"] for a in ausgelassen).items()):
        print(f"{n} Vorlagen {AUSLASSUNG[grund]} ausgelassen")
    if angeglichen:
        print("Feldformen angeglichen (einzelner Wert → Liste, null → leere Liste, Objekt in einer Adressliste → seine "
              "Kennung, Einträge ohne Objekt oder Kennung entfernt, mainFile ohne Objekt → fehlend, paperType ohne "
              "Zeichenkette → Text): " + ", ".join(f"{k} {n}" for k, n in sorted(angeglichen.items())))
    orgs = json.loads(config.ORGANIZATIONS.read_text())
    # Zeilen aus beratungen.jsonl je Kennung in der Reihenfolge der Datei: sessionnet.beratungen schreibt je Eintrag
    # einer Vorlage eine Zeile, eine Kennung in mehreren Vorlagen oder mehrfach in derselben Vorlage steht also mehrfach
    # da (_sitzung_und_top wählt je Eintrag)
    lite = {}
    for z in _read_jsonl(config.CONSULTATIONS_LITE) if config.CONSULTATIONS_LITE.exists() else ():
        lite.setdefault(z["uri"], []).append(z)
    stand = json.loads(config.STAND.read_text()) if config.STAND.exists() else {}

    config.BUILD.mkdir(parents=True, exist_ok=True)
    config.EXPORT.mkdir(parents=True, exist_ok=True)   # Audits entstehen schon beim Aufbau
    config.DB.unlink(missing_ok=True)
    db = sqlite3.connect(config.DB)
    db.executescript(SCHEMA)

    strassen_stand = (json.loads(config.STRASSEN.read_text())["meta"].get("retrieved_at")
                      if config.STRASSEN.exists() else None)
    bplan_stand = (json.loads(config.BPLAN.read_text())["meta"].get("retrieved_at")
                   if config.BPLAN.exists() else None)
    retrieved = {
        config.QUELLE_OPARL: stand.get("papers"),
        config.QUELLE_GEO: stand.get("geo"),
        config.QUELLE_STRASSEN: stand.get("geo") or strassen_stand,
        config.QUELLE_BPLAN: stand.get("bplan") or bplan_stand,
        "osm": stand.get("objekte"),
    }
    db.executemany("INSERT INTO source VALUES (?,?,?,?)",
                   [(k, v["url"], v["license"], retrieved.get(k)) for k, v in config.SOURCES.items()])

    orgs_by_id = {o["id"]: o for o in orgs}
    db.executemany(
        f"INSERT INTO organization VALUES (?,?,?,?,?,?,?,?,?,'{config.QUELLE_OPARL}')",
        [(o["id"], o["name"], o.get("shortName"), o.get("organizationType"),
          o.get("classification"),
          actors.amt_label(o) if o.get("organizationType") == "Verwaltungsbereich" else o["name"],
          o.get("startDate"), o.get("endDate"), o.get("web")) for o in orgs])

    papers_by_id = {p["id"]: p for p in papers}
    ortsteile = Ortsteile()
    meetings, agenda, locations, bv_bezirke = {}, {}, {}, {}
    rows = {k: [] for k in ("paper", "rel", "related", "cons", "ploc", "orig", "resp", "plan")}
    # Einträge, deren Kennung in beratungen.jsonl steht: mit verschiedener Sitzung oder verschiedenem TOP
    # (`verschieden`), ohne eigene Verweise mit übernommener Verknüpfung (`uebernommen`), ohne passende Zeile (`ohne`)
    lite_zaehler = Counter()

    # Beziehungen (auch ausgelassener Vorlagen ohne Drucksachennummer: Sie fehlen in `paper`, der Export zeigt sie
    # nicht, sie zählen aber für den Datenschutz; check.erlaubnis und maske.aus_db lesen paper_relation und
    # paper_related über geocode.beziehungen_db)
    rows["rel"], rows["related"] = beziehungen(papers + ausgelassen)
    gremien, _ = angaben_roh(papers, orgs_by_id)
    gesperrt = _ohne_hauskoordinate(papers, ausgelassen, gremien, orgs_by_id, rows["rel"], rows["related"])
    # Federführung aus dem Kopf der Vorlage (pipeline/dokumente.py): nur Vorlagen ohne underDirectionOf und mit Erlaubnis
    # für Hauskoordinaten (nicht in `gesperrt`), Datei = die jetzt gewählte (Hauptdatei, sonst eine Anlage: datei_wahl)
    # mit derselben Herkunft wie beim Lesen (dokumente.kopf_der_vorlage); ohne Datei der Dokumente nichts
    koepfe = dokumente.koepfe()
    # OParl-Ortsangaben einer Vorlage ohne Erlaubnis: kein genauer Punkt (Stufe A), auch nicht für andere Vorlagen mit
    # derselben Ortsangabe (vorsichtige Auslegung); dazu die Ortsangaben ausgelassener Vorlagen (alle ohne Erlaubnis;
    # Prüfung r19b: sonst gab eine erlaubte Vorlage den Punkt einer ausgelassenen Eingabe weiter)
    grob = ({loc["id"] for p in papers if p["id"] in gesperrt for loc in p.get("location") or []}
            | {loc for a in ausgelassen for loc in a.get("location") or ()})
    # Ortsangaben außerhalb von `grob` mit Punkt außerhalb aller Kölner Stadtteile (Punkt verworfen, Entscheidung
    # 19.11.2026 (4) (d)): Kennung → Stadtteil laut Stadt (subLocality) vorhanden; für die Zeile im Log und die Zählung
    # der Straßennamen aus der Stadtteilfläche (unten bei `points`)
    verworfen = {}

    for p in papers:
        mf = p.get("mainFile") or {}
        rows["paper"].append((p["id"], p.get("reference"), p.get("name"), p.get("paperType"),
                              p.get("date"), (p.get("underDirectionOf") or [None])[0],
                              p.get("web"), mf.get("accessUrl"), mf.get("fileName")))

        bezirke = set()
        # jeder Eintrag eine eigene Zeile mit eigener Sitzung und eigenem TOP (Entscheidung 17.11.2026 (14)); Sitzungen
        # und TOPs aller Einträge kommen in `meeting` und `agenda_item`
        for pos, c in enumerate(p.get("consultation") or []):
            org = (c.get("organization") or [None])[0]
            name = (orgs_by_id.get(org) or {}).get("name", "")
            bz = bv_bezirk(name)
            if bz:
                bezirke.add(bz)
            kandidaten = lite.get(c["id"], ())
            lc = _sitzung_und_top(kandidaten, c)
            if kandidaten:
                lite_zaehler["verschieden"] += len({_lite_schluessel(z) for z in kandidaten}) > 1
                if not lc:
                    lite_zaehler["ohne"] += 1
                elif _eigene_verweise(c) == (None, None):
                    lite_zaehler["uebernommen"] += 1
            m, a = lc.get("meeting"), lc.get("agendaItem")
            if m:
                meetings[m["uri"]] = (m["uri"], m.get("name"), m.get("startDate"),
                                      int(bool(m.get("cancelled"))))
            if a:
                agenda[a["uri"]] = (a["uri"], m["uri"] if m else None, a.get("number"),
                                    a.get("name"), a.get("result"),
                                    None if a.get("public") is None else int(a["public"]))
            rows["cons"].append((c["id"], p["id"], pos, org, c.get("role"),
                                 int(bool(c.get("authoritative"))),
                                 m["uri"] if m else None, a["uri"] if a else None,
                                 config.QUELLE_SITZUNG if (m or a) else None))

        for loc in p.get("location") or []:
            geom = (loc.get("geojson") or {}).get("geometry") or {}
            lon = lat = ot = None
            punkt = geom.get("type") == "Point"
            # Punkt der Stadt bei einer Vorlage mit Erlaubnis: genau nur in einem Kölner Stadtteil (Entscheidung
            # 19.11.2026 (4) (d)); außerhalb aller Stadtteile wird er verworfen, und es gilt die Regel ohne Punkt (e)
            im = ortsteile.locate(*geom["coordinates"][:2]) if punkt and loc["id"] not in grob else None
            if im:
                lon, lat = geom["coordinates"][:2]
                ot = im
                level, method, conf = "strasse", "oparl_location", "hoch"
            else:
                # Köln: Ort meist nur als subLocality (Stadtteil) ohne Geometrie → Stadtteilfläche (CLAUDE.md 5.2, Stufe A);
                # ohne Erlaubnis für Hauskoordinaten (grob) gilt ein Punkt nur für seinen Stadtteil (Stadtteilfläche wie
                # bei subLocality; Datenschutz, Prüfung r19), außerhalb der Stadtteile ohne Koordinate; ein verworfener
                # Punkt (außerhalb von grob und aller Stadtteile) zählt gar nicht, nur subLocality
                treffer = ortsteile.by_name(loc.get("subLocality"))
                if punkt and loc["id"] not in grob:
                    verworfen[loc["id"]] = bool(treffer)
                elif not treffer and punkt:
                    im = ortsteile.locate(*geom["coordinates"][:2])
                    treffer = ortsteile.by_name(im["ortsteil_bez"]) if im else None
                if treffer:
                    ot, pt = treffer
                    lon, lat = round(pt.x, 6), round(pt.y, 6)
                    level, method, conf = "ortsteil", "oparl_sublocality", "mittel"
                else:
                    level, method, conf = "strasse", "oparl_location", "niedrig"
            locations[loc["id"]] = (
                loc["id"], ohne_hausnummer(loc.get("streetAddress")), loc.get("postalCode"),
                loc.get("subLocality"), ohne_hausnummer(loc.get("description")), lon, lat,
                ot["ortsteil_bez"] if ot else None, ot["ortsteil"] if ot else None,
                ot["bezirk_bez"] if ot else None, level, config.QUELLE_OPARL)
            rows["ploc"].append((p["id"], loc["id"], "A", method, conf,
                                 ohne_hausnummer(loc.get("description")) or loc.get("subLocality"), loc["id"]))

        bv_bezirke[p["id"]] = bezirke
        for nr, ev in plan_numbers(p.get("name")):
            rows["plan"].append((p["id"], nr, ev))
        for r in actors.originators(p, orgs, bezirke):
            rows["orig"].append((p["id"], r["actor"], r["actor_type"], r["organization_id"],
                                 r["method"], r["evidence"], 1))
        kopf = dokumente.kopf_der_vorlage(p, koepfe) if koepfe and p["id"] not in gesperrt else None
        for r in actors.responsibilities(p, orgs_by_id, papers_by_id, kopf):
            rows["resp"].append((p["id"], r["organization_id"], r["kind"], r["method"],
                                 r["evidence"], r["derived"], r.get("confidence"), r.get("kennung")))

    # nur Zahlen (Entscheidung 19.11.2026 (4)): je Ortsangabe einmal, auch wenn mehrere Vorlagen sie nennen
    print(f"Ortsangaben der Stadt mit Punkt außerhalb aller Kölner Stadtteile bei Vorlagen, die einen Punkt haben "
          f"dürfen: {len(verworfen)} (Punkt verworfen; davon mit Kölner Stadtteil laut Stadt "
          f"{sum(verworfen.values())})")

    # Straßenpunkte aus den Ortsangaben der Stadt für Namen, die im Straßenverzeichnis fehlen (Entscheidung 20.11.2026
    # (1) (b)): nur Zeilen mit einem Punkt der Stadt in einem Kölner Stadtteil, also Ebene `strasse` mit Koordinate (oben
    # oparl_location, hoch). Eine Ortsangabe ohne eigenen Punkt, deren Zeile nur den Punkt der Stadtteilfläche trägt
    # (Ebene `ortsteil`, oparl_sublocality), liefert keinen mehr. Ortsangaben in `grob` (ihr Punkt gilt nur für den
    # Stadtteil) und mit verworfenem Punkt tragen nie Ebene `strasse` mit Koordinate; die Bedingung zu `grob` sichert das
    # für den Datenschutz zusätzlich ab.
    zeilen_stadt = [loc for loc in locations.values() if loc[-1] == config.QUELLE_OPARL and loc[0] not in grob]
    points = [(loc[1], loc[5], loc[6]) for loc in zeilen_stadt if loc[10] == "strasse" and loc[5] is not None]
    gaz = Gazetteer(street_points=points)
    # nur Zahlen, einmal je Lauf: Straßennamen, die bis zu dieser Entscheidung nur über den Punkt einer Stadtteilfläche
    # in den Gazetteer kamen und ihn jetzt nicht mehr erreichen. Dieselben Zeilen, die vorher zusätzlich in `points`
    # standen (Ebene `ortsteil` außerhalb von `grob`, ohne verworfenen Punkt), dieselbe Regel wie Gazetteer._add_points
    # (Name nicht im Straßenverzeichnis, Punkt in einem Kölner Stadtteil, je Name einmal); ein Name, den der Gazetteer
    # auch aus einem Punkt der Stadt kennt, zählt nicht. Wie viele Vorlagen darüber einen Ortsbezug bekamen, zählt die
    # Zeile nicht (dafür liefe Stufe B ein zweites Mal); für die Wirkung ist sie eine Obergrenze, denn Namen unter vier
    # Zeichen oder mit dem Namen eines Stadtteils oder Stadtbezirks sucht Gazetteer.street_re nicht.
    flaeche = [(loc[1], loc[5], loc[6]) for loc in zeilen_stadt if loc[10] == "ortsteil" and loc[0] not in verworfen]
    print(f"Straßennamen nur aus Ortsangaben der Stadt ohne eigenen Punkt (Punkt der Stadtteilfläche), die der "
          f"Gazetteer bisher als Straßenpunkt aufnahm und jetzt nicht mehr kennt (nicht im Straßenverzeichnis, je Name "
          f"einmal): {len(gaz.neue_strassen(flaeche))}")
    rows["ploc"] += _stage_b(papers, bv_bezirke, locations, gaz, gremien, gesperrt)
    plans = Plans()
    rows["plan"] = [(pid, nr, ev, plans.classify(nr)[0]) for pid, nr, ev in rows["plan"]]
    plan_locs, plan_rows = plan_locations([r[:3] for r in rows["plan"]], ortsteile, plans)
    locations.update(plan_locs)
    # Vorrang: Bei eindeutigem Plan gilt der Geltungsbereich; Straßen- und Ortsnamen aus dem Titel treten zurück
    sure = {r[0] for r in plan_rows if r[4] == "hoch"}
    precedence = [(r[0], r[1], r[3], r[5]) for r in rows["ploc"] if r[0] in sure and r[2] == "B"]
    rows["ploc"] = [r for r in rows["ploc"] if not (r[0] in sure and r[2] == "B")]
    rows["ploc"] += plan_rows
    print(f"Bebauungspläne: {len({r[0] for r in plan_rows})} Vorlagen mit Geltungsbereich, "
          f"{len({r[0] for r in rows['plan']})} mit Plannummer im Titel, "
          f"{len(sure)} eindeutig (Vorrang vor {len(precedence)} Ortsbezügen aus dem Titel)")
    rows["ploc"] += _objects_in_titles(papers, locations, gaz, {r[0] for r in rows["ploc"]})
    rows["ploc"] += _fulltext(papers, bv_bezirke, locations, gaz, {r[0] for r in rows["ploc"]}, ausgelassen, gesperrt,
                              rows["rel"] + rows["related"])
    rows["ploc"] += _inherited(papers, papers_by_id, rows["ploc"], locations, gaz, gesperrt)
    # nach der Vererbung und vor _from_committee: dieselbe Menge für die Regel und die Zeile im Log (Entscheidung
    # 20.11.2026 (5))
    unklar = _nur_unklarer_ort(rows["ploc"], locations)
    rows["ploc"] += _from_committee(papers, bv_bezirke, locations, gaz, {r[0] for r in rows["ploc"]}, unklar)
    print(_nur_unklarer_ort_zeile(unklar, bv_bezirke, gaz, papers_by_id))

    # OR REPLACE: ändert sich die Quelle während des seitenweisen Abrufs, kann eine Vorlage doppelt kommen
    db.executemany(f"INSERT OR REPLACE INTO paper VALUES (?,?,?,?,?,?,?,?,?,'{config.QUELLE_OPARL}')", rows["paper"])
    db.executemany(f"INSERT OR IGNORE INTO paper_relation VALUES (?,?,'{config.QUELLE_OPARL}')", rows["rel"])
    db.executemany(f"INSERT OR IGNORE INTO paper_related VALUES (?,?,'{config.QUELLE_OPARL}')", rows["related"])
    db.executemany(f"INSERT INTO meeting VALUES (?,?,?,?,'{config.QUELLE_SITZUNG}')", meetings.values())
    db.executemany(f"INSERT INTO agenda_item VALUES (?,?,?,?,?,?,'{config.QUELLE_SITZUNG}')", agenda.values())
    # je Eintrag eine Zeile (Schlüssel id, paper_id und position, Entscheidung 17.11.2026 (14)); ohne OR REPLACE: Die
    # Vorlagen stehen je Kennung einmal da (_je_kennung_einmal), ein Eintrag kann also keinen anderen ersetzen
    db.executemany(f"INSERT INTO consultation VALUES (?,?,?,?,?,?,?,?,'{config.QUELLE_OPARL}',?)", rows["cons"])
    print(beratungen_zeile(rows["cons"], lite_zaehler["verschieden"], lite_zaehler["uebernommen"],
                           lite_zaehler["ohne"]))
    db.executemany("INSERT INTO location VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", locations.values())
    db.executemany("INSERT OR IGNORE INTO paper_plan VALUES (?,?,?,?)", rows["plan"])
    db.executemany("INSERT INTO plan_precedence VALUES (?,?,?,?)", precedence)
    db.executemany("INSERT OR IGNORE INTO paper_location VALUES (?,?,?,?,?,?,?)", rows["ploc"])
    db.executemany("INSERT INTO paper_originator VALUES (?,?,?,?,?,?,?)", rows["orig"])
    db.executemany("INSERT INTO paper_responsibility VALUES (?,?,?,?,?,?,?,?)", rows["resp"])
    if koepfe:
        n = Counter(r[3] for r in rows["resp"])
        print(f"Federführung aus dem Kopf der Vorlage (PDF, Seite 1): {n[pdfkopf.METHODE]} Vorlagen aus mainFile, "
              f"{n[pdfkopf.METHODE_ANLAGE]} aus auxiliaryFile (Konfidenz eine Stufe niedriger, ausgeschriebene Form "
              f"nicht übernommen), ohne underDirectionOf mit Kennung (ohne Organisation, Zuordnung zur Ämtertabelle im "
              f"Export; {len(koepfe)} Dateien mit Kennung)")
    db.executemany(f"INSERT OR IGNORE INTO skipped_paper VALUES (?, ?, '{config.QUELLE_OPARL}')",
                   [(a["id"], a["grund"]) for a in ausgelassen])
    db.executemany("INSERT OR IGNORE INTO skipped_location VALUES (?, ?)",
                   [(a["id"], loc) for a in ausgelassen for loc in a.get("location") or ()])
    db.executemany("INSERT OR IGNORE INTO paper_type_other_form VALUES (?)",
                   [(p["id"],) for p in papers if p.get(ANDERE_FORM)])
    db.commit()
    db.close()
    # Sitzungen und TOPs: nur die, auf die eine Beratung einer aufgenommenen Vorlage verweist (über beratungen.jsonl);
    # alle Sitzungen stehen in meetings.json (kommende Sitzungen, zeit.json, termine.ics; TECHNIK.md)
    print(f"{len(papers)} Vorlagen, {len(rows['cons'])} Beratungen (Einträge), {len(meetings)} Sitzungen und "
          f"{len(agenda)} TOPs mit Beratung einer Vorlage, {len(locations)} Orte → {config.DB}")


def beratungen_zeile(cons, verschieden=0, uebernommen=0, ohne=0):
    """Zeile für das Log von build (nur Zahlen; Entscheidungen 17.11.2026 (11) und (14)): Einträge der Beratungen
    (Zeilen von rows["cons"]: Kennung, Vorlage, …; je Eintrag eine Zeile der Datenbank), Kennungen in mehreren Vorlagen
    mit ihren Einträgen und Vorlagen, Kennungen mehrfach in derselben Vorlage (jeder Eintrag eine eigene Station) und,
    unter den Einträgen, deren Kennung in beratungen.jsonl steht (_sitzung_und_top): mit verschiedener Sitzung oder
    verschiedenem TOP in beratungen.jsonl (`verschieden`), ohne eigene Verweise mit über die Kennung übernommener
    Verknüpfung (`uebernommen`) und ohne passende Zeile, also ohne Sitzung und TOP (`ohne`; Prüfung bk)."""
    je_paar = Counter((r[0], r[1]) for r in cons)
    vorlagen = {}
    for cid, pid in je_paar:
        vorlagen.setdefault(cid, set()).add(pid)
    mehrere = [cid for cid, v in vorlagen.items() if len(v) > 1]
    doppelt = [n for n in je_paar.values() if n > 1]
    return (beratungen_text(len(cons), len(mehrere), sum(je_paar[cid, pid] for cid in mehrere for pid in vorlagen[cid]),
                            len(set().union(*(vorlagen[cid] for cid in mehrere))), len(doppelt), sum(doppelt))
            + f"; {verschieden} Einträge mit einer Kennung, die in beratungen.jsonl mit verschiedener Sitzung oder "
              f"verschiedenem TOP steht (je Eintrag nach seinen eigenen Verweisen zugeordnet); {uebernommen} Einträge "
              f"ohne eigene Sitzung oder TOP, Verknüpfung über die Kennung übernommen; {ohne} Einträge ohne Sitzung und "
              f"TOP, obwohl ihre Kennung in beratungen.jsonl steht (eigene Verweise passen zu keiner Zeile, oder ohne "
              f"eigene Verweise mit verschiedenen Zeilen)")


def beratungen_text(eintraege, mehrere, mehrere_eintraege, mehrere_vorlagen, doppelt, doppelt_eintraege):
    """Gemeinsamer Text für das Log von build (beratungen_zeile) und die Ausgabe von check (aus der Datenbank)."""
    return (f"Beratungen: {eintraege} Einträge (je Eintrag eine Zeile der Datenbank); {mehrere} Kennungen in mehreren "
            f"Vorlagen ({mehrere_eintraege} Einträge, {mehrere_vorlagen} Vorlagen); {doppelt}-mal eine Kennung "
            f"mehrfach in derselben Vorlage ({doppelt_eintraege} Einträge, jeder Eintrag eine eigene Station)")


def _lite_schluessel(z):
    """(Sitzung, TOP) einer Zeile aus beratungen.jsonl als Kennungen (None, wenn sie fehlen)."""
    return (z.get("meeting") or {}).get("uri"), (z.get("agendaItem") or {}).get("uri")


def _eigene_verweise(c):
    """(Sitzung, TOP), auf die die Beratung `c` selbst verweist: `meeting` und `agendaItem` als nicht leere
    Zeichenkette (derselbe Textvergleich wie sessionnet.beratungen), sonst None."""
    return tuple(x if isinstance(x, str) and x else None for x in (c.get("meeting"), c.get("agendaItem")))


def _sitzung_und_top(kandidaten, c):
    """Zeile aus beratungen.jsonl für die Beratung `c` einer Vorlage, aus den Zeilen mit ihrer Kennung (`kandidaten`,
    Reihenfolge der Datei). sessionnet.beratungen schreibt je Eintrag einer Vorlage eine Zeile, wenn sich ein eigener
    Verweis auflösen lässt; steht dieselbe Kennung in mehreren Vorlagen oder mehrfach in derselben, gibt es mehrere
    (jeder Eintrag wählt nach seinen eigenen Verweisen, Entscheidung 17.11.2026 (14)). Verweist die Beratung selbst auf
    Sitzung oder TOP (_eigene_verweise), gilt immer die Zeile, die dazu passt, gleich wie viele Zeilen es gibt: zuerst
    Sitzung und TOP, dann der TOP (die Sitzung kam dann aus dem TOP), dann die Sitzung ohne TOP; passt keine, schrieb
    sessionnet.beratungen für diesen Eintrag keine Zeile, und die Beratung bleibt ohne Sitzung und TOP, statt die einer
    anderen Vorlage zu übernehmen (Entscheidung 17.11.2026 (11)). Vorher galt das nur bei verschiedenen Zeilen; bei nur
    einer übernahm eine Beratung mit eigenen, nicht auflösbaren Verweisen die Station einer anderen Vorlage (Prüfung bk).
    Ohne eigene Verweise (OParl-Lite in Bonn; in Köln eine Beratung ohne Sitzung und TOP) gilt wie bisher die letzte
    Zeile, wenn alle in Sitzung und TOP gleich sind (die Verknüpfung kommt dann über die Kennung von einem anderen
    Eintrag), sonst keine."""
    m, t = _eigene_verweise(c)
    if m is None and t is None:
        return kandidaten[-1] if len({_lite_schluessel(z) for z in kandidaten}) == 1 else {}
    for passt in (lambda k: k == (m, t), lambda k: t is not None and k[1] == t,
                  lambda k: m is not None and k == (m, None)):
        treffer = [z for z in kandidaten if passt(_lite_schluessel(z))]
        if treffer:
            return treffer[-1]
    return {}


def angaben_roh(papers, orgs_by_id):
    """Angaben der Vorlagen (nach einlesen) für Punktregel und Titelmaske aus den Rohdaten, eine Funktion für den Aufbau
    und die Auswahl der Dokumente (pipeline/dokumente.py): ({ID: Namen der beratenden Gremien in der Beratungsfolge},
    {ID: Name der federführenden Organisation aus underDirectionOf oder None})."""
    gremien = {p["id"]: [(orgs_by_id.get((c.get("organization") or [None])[0]) or {}).get("name", "")
                         for c in p.get("consultation") or [] if isinstance(c, dict)] for p in papers}
    amt = {p["id"]: (orgs_by_id.get((p.get("underDirectionOf") or [None])[0]) or {}).get("name") for p in papers}
    return gremien, amt


def _ohne_hauskoordinate(papers, ausgelassen, gremien, orgs_by_id, rel, related):
    """IDs ohne Erlaubnis für Hauskoordinaten, gleiches Urteil wie check.erlaubnis (geocode.sperrmenge): Startmenge sind
    Eingaben, Vorlagen natürlicher Personen, Beratungen im Ausschuss für Anregungen und Beschwerden, Vorlagen mit leerer
    oder nicht erkennbarer Vorlagenart (Entscheidung 10.11.2026), Vorlagen, deren Titel maske.py ohne Hausnummer zeigt
    (Einwohnerschaft, Bauordnung, Naturschutz; federführende Organisation aus `underDirectionOf` wie in maske.aus_db),
    und die ausgelassenen Vorlagen (ohne Drucksachennummer keine Erlaubnis, geocode.REFERENZ_PUNKT); dazu als Fixpunkt
    alle verbundenen Vorlagen (über- und untergeordnet, relatedPaper) und alle Vorlagen mit derselben Drucksache (auch
    Stammdrucksache und Fassungen /N, geocode.stammdrucksache; vorsichtige Auslegung: auch eine Vorlage unbekannter Art kann eine Eingabe sein und sperrt ihre Beantwortung).
    Log: Gründe, Wege, relatedPaper, der Umfang der Titelmaske (_titelmaske_zeile) und die erkannten und nicht
    erkannten Vorlagenarten mit Anzahl (nur die Art), damit das Muster geocode.VORLAGENART_PUNKT nach dem Vollabruf in
    beide Richtungen geprüft und ergänzt werden kann."""
    _, amt = angaben_roh(papers, orgs_by_id)
    grund = {p["id"]: punkt_ausschluss(p, gremien.get(p["id"], ()), amt[p["id"]]) for p in papers}
    start = {pid for pid, g in grund.items() if g} | {a["id"] for a in ausgelassen}
    drucksachen = {p["id"]: p["reference"] for p in papers}
    weg = sperrmenge(start, rel + related, drucksachen)
    ohne_verwandt = sperrmenge(start, rel, drucksachen)
    je_grund, je_weg = Counter(grund.values()), Counter(weg[i] for i in grund if i in weg)
    print(f"Ohne Erlaubnis für Hauskoordinaten: {len(weg.keys() & grund.keys())} von {len(papers)} Vorlagen ("
          + ", ".join([f"{text} {je_grund[g]}" for g, text in AUSSCHLUSS.items()]
                      + [f"{text} {je_weg[w]}" for w, text in WEG.items()]) + ")")
    # relatedPaper: ob Köln das Feld füllt, ist ungemessen (Vollabruf); Vorlagen, die nur darüber gesperrt sind
    print(f"relatedPaper: {len({a for a, _ in related} & grund.keys())} Vorlagen mit relatedPaper "
          f"({len(set(related))} Verweise); ohne Hauskoordinate nur über relatedPaper: "
          f"{len((weg.keys() - ohne_verwandt.keys()) & grund.keys())} Vorlagen")
    # Grund „Titel ohne Hausnummer“ nur wegen „Einwohner“ im Titel einer erkannten Vorlage (nicht Bauordnung oder
    # Naturschutz): weiter gefasst als der Auftrag (nur maske.AMT_PRIVAT), Entscheidung des Auftraggebers offen (Prüfung
    # r19b); die Zahlen zeigen nach dem Vollabruf, was die Regel kostet
    titel = {pid for pid, g in grund.items() if g == "maske" and not maske.privat({"amt_name": amt[pid]})}
    ohne_titel = sperrmenge(start - titel, rel + related, drucksachen) if titel else weg
    print(f"„Einwohner“ im Titel einer erkannten Vorlage (Grund Titel ohne Hausnummer, nicht Bauordnung oder "
          f"Naturschutz; Entscheidung offen): {len(titel)} Vorlagen; ohne Hauskoordinate nur darüber: "
          f"{len((weg.keys() - ohne_titel.keys()) & grund.keys())} Vorlagen")
    print(_titelmaske_zeile(papers, ausgelassen, amt, rel, related, gremien))
    print(nicht_erkannte_arten(Counter(vorlagenart_bezeichnung(p) for p in papers if grund[p["id"]] == "vorlagenart")))
    print(erkannte_arten(Counter(vorlagenart_bezeichnung(p) for p in papers if grund[p["id"]] is None)))
    return set(weg)


def _titelmaske_zeile(papers, ausgelassen, amt, rel, related, gremien=None):
    """Zeilen für das Log: Umfang der Titelmaske (maske.kette mit denselben Angaben und Beziehungen wie maske.aus_db
    beim Export), was davon nur über relatedPaper hinzukommt (Entscheidung 10.11.2026, Runde 20: Umfang nach der ersten
    Abrufnacht prüfen) und was über Gremium oder Vorlagenart als Ausgangspunkt (maske.ausgang_punktregel mit den Namen
    der beratenden Gremien wie geocode.punkt_ausschluss; Entscheidung 13.11.2026: Kosten nach dem Vollabruf ablesen).
    Nur Zahlen, keine Titel: Vorlagen in der Maske, Vorlagen nur über relatedPaper bzw. nur über die Punktregel und
    davon die Titel, in denen die Maske eine Hausnummer ausblendet (nur für diese gerechnet: die Maske braucht je Titel
    mit Ziffer etwa 1 ms)."""
    vorlagen = [(p["id"], p["reference"], p.get("paperType"), p.get("name"), amt[p["id"]]) for p in papers]
    aus = [a["id"] for a in ausgelassen]
    punktregel = [p["id"] for p in papers if maske.ausgang_punktregel(p, (gremien or {}).get(p["id"], ()))]
    mit = maske.kette(vorlagen, aus, rel + related, punktregel=punktregel)
    ohne = maske.kette(vorlagen, aus, rel, punktregel=punktregel)
    ohne_regel = maske.kette(vorlagen, aus, rel + related)
    nur = [p for p in papers if p["id"] in mit and p["id"] not in ohne]
    zusatz = [p for p in papers if p["id"] in mit and p["id"] not in ohne_regel]
    m = maske.Maske({p["reference"] for p in nur + zusatz}) if nur or zusatz else None
    gekuerzt = sum(m(p.get("name"), p["reference"]) != p.get("name") for p in nur)
    gekuerzt_regel = sum(m(p.get("name"), p["reference"]) != p.get("name") for p in zusatz)
    return (f"Titelmaske (maske.py, Hausnummer im Titel ausgeblendet; verbundene Vorlagen auch über relatedPaper): "
            f"{sum(p['id'] in mit for p in papers)} Vorlagen; nur über relatedPaper: {len(nur)} Vorlagen, davon "
            f"{gekuerzt} mit gekürztem Titel\n"
            f"Titelmaske über Gremium oder Vorlagenart (Ausschuss für Anregungen und Beschwerden, Vorlagenart nicht "
            f"erkennbar; Entscheidung 13.11.2026): {len(punktregel)} Ausgangsvorlagen; ohne diese Regel nicht in der "
            f"Maske: {len(zusatz)} Vorlagen zusätzlich, davon {gekuerzt_regel} mit gekürztem Titel")


def _add_location(r, locations, gaz):
    """Ort einer Gazetteer-Zeile in die Ortstabelle; liefert die Orts-ID."""
    if r["level"] == "adresse":   # Hauskoordinate (nur Verwaltungsvorlagen und politische Anträge)
        loc_id, source = f"adresse:{r['name']} {r['hausnummer']}|{r['ortsteil']}", r["source"]
        nr = gaz.ot_by_name[r["ortsteil"]]["ortsteil"]
        locations[loc_id] = (loc_id, f"{r['name']} {r['hausnummer']}", None, None, f"{r['name']} {r['hausnummer']}",
                             r["lon"], r["lat"], r["ortsteil"], nr, r["bezirk"], "adresse", source)
        return loc_id
    if r["level"] == "strasse":
        loc_id, source = f"strasse:{r['name']}|{r['ortsteil']}", r["source"]
    elif r["level"] == "objekt":   # Gebäude oder Anlage aus OSM (Stufe C)
        loc_id, source = f"objekt:{r['name']}|{r['ortsteil']}", "osm"
    else:
        loc_id, source = f"{r['level']}:{r['name']}", config.QUELLE_GEO
    nr = gaz.ot_by_name[r["ortsteil"]]["ortsteil"] if r["ortsteil"] else None
    locations[loc_id] = (loc_id, r["name"] if r["level"] in ("strasse", "objekt") else None, None, None,
                         r["name"], r["lon"], r["lat"], r["ortsteil"], nr, r["bezirk"],
                         r["level"], source)
    return loc_id


def _objects_in_titles(papers, locations, gaz, placed):
    """Gebäude und Anlagen aus dem Verzeichnis (OSM) im Titel von Vorlagen ohne eigenen Ortsbezug (Stufe B, Methode
    „objekt_name“, Konfidenz „niedrig“); Audit und einmalig eine Stichprobe."""
    obj = Objekte()
    if not len(obj):
        return []
    out, audit, found = [], [], {}
    for p in papers:
        if p["id"] in placed:
            continue
        for o in obj.im_titel(p.get("name")):
            r = dict(level="objekt", name=o["name"], ortsteil=o["ortsteil"], bezirk=o["bezirk"], lon=o["lon"], lat=o["lat"])
            ev = f"Name im Titel: {o['name']}; Lage laut OpenStreetMap ({o['art']}, {o['osm']})"
            out.append((p["id"], _add_location(r, locations, gaz), "B", "objekt_name", "niedrig", ev, p["id"]))
            audit.append((p["reference"], o["name"], o["art"], o["ortsteil"], o["osm"]))
            found.setdefault(p["reference"], (p, []))[1].append(o)
    _write(config.EXPORT / "audit_objekte_titel.tsv", ["drucksache", "gebäude oder anlage", "art", "ortsteil", "osm"],
           sorted(audit))
    print(f"Gebäude und Anlagen im Titel: {len(found)} Vorlagen ohne eigenen Ortsbezug, {len(out)} Ortsbezüge")
    path = config.EXPORT / "objekte" / "stichprobe_objekte.tsv"
    if found and not path.exists():
        pick = sorted(random.Random(20261021).sample(sorted(found), min(30, len(found))))
        path.parent.mkdir(parents=True, exist_ok=True)
        _write(path, ["nr", "drucksache", "titel", "link", "gebäude oder anlage (Ortsteil)", "urteil (richtig/teilweise/falsch)",
                      "anmerkung"],
               [[i, ref, found[ref][0].get("name"), found[ref][0].get("web") or "",
                 "; ".join(f"{o['name']} ({o['ortsteil']})" for o in found[ref][1]), "", ""]
                for i, ref in enumerate(pick, 1)])
        print(f"Stichprobe Gebäude und Anlagen: {len(pick)} → {path}")
    return out


def _fulltext(papers, bv_bezirke, locations, gaz, placed, ausgelassen=(), gesperrt=frozenset(), paare=None):
    """Ortsbezüge aus dem Volltext der Hauptdatei (volltext.py) für Vorlagen ohne eigenen Ortsbezug; Audit und
    einmalig eine Stichprobe (ohne Textauszüge). `ausgelassen`: Vorlagen ohne Drucksachennummer (einlesen); mit ihnen
    verbundene Vorlagen werden wie die Kette der Einwohnerschaft nicht aus dem Volltext verortet. `gesperrt`: IDs ohne
    Erlaubnis für Hauskoordinaten; eine Straße, die nur aus einer Ortsangabe der Stadt bekannt ist, gilt für sie nur als
    Stadtteil (_stadtteil_statt_stadtpunkt). `paare`: dieselben Beziehungen wie für die Hauskoordinaten (über- und
    untergeordnet und relatedPaper; volltext.einwohner_kette), ohne Angabe aus den Vorlagen."""
    texts = volltext.load_texts()
    if not texts:
        print(f"Volltext: {config.TEXTE} fehlt – keine Verortung aus Dokumenten.")
        return []
    out, audit, found = [], [], {}
    kette = volltext.einwohner_kette(papers, ausgelassen, paare)
    for p in papers:
        text = texts.get((p.get("mainFile") or {}).get("id"))
        if not text or p["id"] in placed or not volltext.allowed(p.get("paperType")) or p["id"] in kette:
            continue
        if volltext.titel_ohne_ort(p.get("name")):
            audit.append((p["reference"], "Titel ohne gemeinsamen Ort, nicht verortet", "", "", "", "", "", ""))
            continue
        rows, info = volltext.locate(gaz, text, bv_bezirke.get(p["id"], ()))
        if p["id"] in gesperrt:
            rows = _stadtteil_statt_stadtpunkt(rows, gaz)
        if not rows:
            audit.append((p["reference"], info["befund"], info.get("teil", ""), "", "", "", "", ""))
        for r in rows:
            out.append((p["id"], _add_location(r, locations, gaz), "B", r["method"], r["confidence"], r["evidence"], p["id"]))
            audit.append((p["reference"], info["befund"], r["teil"], r["method"], r["name"], r["ortsteil"] or "",
                          r["confidence"], r["nennungen"]))
        if rows:
            found[p["reference"]] = (p, rows)
    _write(config.EXPORT / "audit_volltext.tsv",
           ["drucksache", "befund", "teil", "methode", "ort", "ortsteil", "konfidenz", "nennungen"], sorted(audit, key=str))
    n_text = sum(1 for p in papers if texts.get((p.get("mainFile") or {}).get("id")))
    befunde = Counter(a[1].split(" (")[0] for a in {(a[0], a[1]) for a in audit})
    print(f"Volltext: {n_text} Vorlagen mit Text, {len(found)} neu verortet ({len(out)} Ortsbezüge); Befunde {dict(befunde)}")
    _fulltext_sample(found)
    return out


def _fulltext_sample(found):
    """30 Vorgänge mit Verortung aus dem Volltext zur Prüfung (je Vorgang eine Zeile; wird nie überschrieben)."""
    path = config.EXPORT / "volltext" / "stichprobe_volltext.tsv"
    if path.exists() or not found:
        return
    seen, cases = set(), []
    for ref in sorted(found):
        if ref[:6] not in seen:
            seen.add(ref[:6]); cases.append(ref)
    pick = sorted(random.Random(20261020).sample(cases, min(30, len(cases))))
    path.parent.mkdir(parents=True, exist_ok=True)
    _write(path, ["nr", "drucksache", "titel", "link", "orte (Ortsteil)", "konfidenz", "teil", "urteil (richtig/falsch/unklar)",
                  "anmerkung"],
           [[i, ref, found[ref][0].get("name"), found[ref][0].get("web") or "",
             "; ".join(f"{r['name']} ({r['ortsteil']})" if r["ortsteil"] and r["level"] == "strasse" else r["name"] for r in found[ref][1]),
             "/".join(sorted({r["confidence"] for r in found[ref][1]})), found[ref][1][0]["teil"], "", ""]
            for i, ref in enumerate(pick, 1)])
    print(f"Stichprobe Volltext: {len(pick)} → {path}")


def _write(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def _stadtteil_statt_stadtpunkt(rows, gaz):
    """Ortsbezüge (Zeilen aus Gazetteer.locate bzw. volltext.locate) einer Vorlage ohne Erlaubnis für Hauskoordinaten:
    Eine Straße, die das Straßenverzeichnis nicht kennt, kennt der Gazetteer nur aus dem Punkt der Ortsangabe einer
    anderen Vorlage (Quelle oparl-koeln, Gazetteer._add_points); dieser Punkt ist oft eine Anschrift. Für eine gesperrte
    Vorlage gilt eine solche Straße nur als Stadtteil des Punkts (Ebene „ortsteil“, Punkt des Stadtteils wie bei einem
    Stadtteilnamen; Methode und Konfidenz bleiben, die Fundstelle nennt den Grund), wie der Rückfall in Stufe A. Prüfung
    r19b: Vorher stand eine Eingabe, die eine solche Straße mit Hausnummer nennt, auf dem Punkt, den die Stadt für die
    Anschrift einer erlaubten Vorlage angibt."""
    out = []
    for r in rows:
        if r.get("source") == config.QUELLE_OPARL and r["level"] == "strasse" and r.get("ortsteil") in gaz.ot_point:
            pt = gaz.ot_point[r["ortsteil"]]
            r = dict(r, level="ortsteil", name=r["ortsteil"], lon=round(pt.x, 6), lat=round(pt.y, 6),
                     source=config.QUELLE_GEO,
                     evidence=f"{r['evidence']} (Straße nur aus einer Ortsangabe der Stadt bekannt: Stadtteil)")
        elif r.get("source") == config.QUELLE_OPARL and r["level"] == "strasse":
            continue   # ohne Stadtteil kein Ortsbezug (Gazetteer._add_points nimmt nur Punkte in einem Stadtteil)
        out.append(r)
    return out


def _stage_b(papers, bv_bezirke, locations, gaz, gremien=None, gesperrt=None):
    """Stufe B: Ortsbezüge aus dem Titel (Straße, Ortsteil, Stadtbezirk); Hauskoordinate nur, wo erlaubt, und bei
    Vorlagen ohne Erlaubnis kein Punkt aus der Ortsangabe einer anderen Vorlage (_stadtteil_statt_stadtpunkt).
    `gesperrt`: IDs ohne Hauskoordinate (geocode.sperrmenge, mit verbundenen Vorlagen); ohne Angabe die Regel je
    Vorlage."""
    if not gaz.streets:
        print(f"Hinweis: {config.STRASSEN} fehlt oder ist leer – Stufe B ohne Straßen.")
    out, hnr = [], {}
    for p in papers:
        punkt = (p["id"] not in gesperrt if gesperrt is not None
                 else hausnummer_punkt_erlaubt(p, (gremien or {}).get(p["id"], ())))
        rows = gaz.locate(p.get("name"), bv_bezirke.get(p["id"], ()), punkt_erlaubt=punkt)
        for r in rows if punkt else _stadtteil_statt_stadtpunkt(rows, gaz):
            if "hnr_vorher" in r:
                hnr.setdefault((p["reference"], r["name"]), (r["hnr_vorher"], r.get("hnr_ohne_lage") or r["ortsteil"],
                                                              "hnr_ohne_lage" not in r, p))
            out.append((p["id"], _add_location(r, locations, gaz), "B", r["method"], r["confidence"], r["evidence"], p["id"]))
    print(f"Stufe B: {len({r[0] for r in out})} Vorlagen, {len(out)} Ortsbezüge")
    _hnr_audit(hnr)
    return out


def _hnr_audit(hnr):
    """Wirkung der Regel „strasse+hausnummer“ je Vorlage und Straße (ohne die Hausnummer selbst); dazu einmalig
    eine Stichprobe zur Prüfung von Hand (je Vorgang eine Zeile: alle geänderten, dazu eindeutige bis 30; wird nie
    überschrieben)."""
    def wirkung(before, after, used):
        if not used:
            return "ohne Wirkung: Abschnitt im Ortsteil fehlt im Straßenverzeichnis"
        return "bestätigt" if before == [after] else "eindeutig" if after in before else "geändert"
    rows = sorted((ref, street, "; ".join(before), after, wirkung(before, after, used))
                  for (ref, street), (before, after, used, _) in hnr.items())
    with open(config.EXPORT / "audit_hausnummern.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["drucksache", "strasse", "ortsteile_ohne_hausnummer", "ortsteil_der_hausnummer", "wirkung"])
        w.writerows(rows)
    counts = {}
    for r in rows:
        counts[r[4]] = counts.get(r[4], 0) + 1
    print(f"Hausnummern: {len(rows)} Nennungen", counts)
    sample_file = config.EXPORT / "hausnummern" / "stichprobe_hausnummern.tsv"
    if sample_file.exists():
        return
    papers = {(ref, street): v[3] for (ref, street), v in hnr.items()}
    def one_per_case(rs):  # Stellungnahmen und Änderungsanträge teilen die sechsstellige Drucksachennummer
        seen, out = set(), []
        for r in rs:
            if r[0][:6] not in seen:
                seen.add(r[0][:6]); out.append(r)
        return out
    changed = one_per_case([r for r in rows if r[4] == "geändert"])
    clear = [r for r in one_per_case([r for r in rows if r[4] == "eindeutig"]) if r[0][:6] not in {c[0][:6] for c in changed}]
    pick = changed + random.Random(20261020).sample(clear, min(len(clear), 30 - len(changed)))
    sample_file.parent.mkdir(parents=True, exist_ok=True)
    with open(sample_file, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["nr", "drucksache", "titel", "link", "strasse", "ortsteile_ohne_hausnummer", "ortsteil_der_hausnummer",
                    "wirkung", "urteil (richtig/falsch/unklar)", "anmerkung"])
        for i, r in enumerate(pick, 1):
            p = papers[(r[0], r[1])]
            w.writerow([i, r[0], p.get("name"), p.get("web") or "", *r[1:], "", ""])
    print(f"Stichprobe Hausnummern: {len(pick)} → {sample_file}")


# Kurzform „BV Innenstadt“: Schreibvariante in explore/ergebnisse/gremien_koeln.tsv (Zeilen „belegt“, aus
# Sekundärquellen, Abgleich mit dem RIS offen)
BV_NAME = re.compile(r"^(?:Bezirksvertretung|BV)\s+(?:(\d+)\s*)?(?:\((.+)\)|(.+))?$")


def bv_bezirk(name):
    """Stadtbezirk einer Bezirksvertretung aus dem Gremiennamen: „Bezirksvertretung 3 (Lindenthal)“ → „Lindenthal“,
    „Bezirksvertretung 3“ → „Lindenthal“ (Nummer der Hauptsatzung), „Bezirksvertretung Porz“ → „Porz“,
    „BV Innenstadt“ → „Innenstadt“."""
    from .geocode import BEZIRKE_KOELN
    m = BV_NAME.match((name or "").strip())
    if not m:
        return None
    nr, klammer, rest = m.groups()
    if klammer or rest:
        return (klammer or rest).strip()
    return BEZIRKE_KOELN.get(int(nr)) if nr else None


def _bezirk_aus_gremium(pid, bv_bezirke, gaz):
    """Stadtbezirk für `district_from_committee`: der der einzigen beratenden Bezirksvertretung einer Vorlage, wenn er
    zu den Kölner Stadtbezirken der Gebietsdaten gehört; sonst None."""
    bz = bv_bezirke.get(pid) or set()
    if len(bz) != 1:
        return None
    name = next(iter(bz))
    return name if name in gaz.bezirk_point else None


def _nur_unklarer_ort(ploc, locations):
    """IDs der Vorlagen mit mindestens einem Ortsbezug, deren Ortsbezüge alle auf einen unklaren Ort der Stadt zeigen:
    eine Ortsangabe der Stadt ohne Kölner Stadtteil laut Stadt und ohne Punkt in einem Kölner Stadtteil (Ort der Quelle
    `oparl-koeln` ohne Stadtteil und ohne Koordinate, oparl_location, niedrig, „Ort unklar“; eigene oder vererbte; auch
    mit verworfenem Punkt außerhalb aller Stadtteile, Entscheidung 19.11.2026 (4) (d)). Eine Funktion für die Regel in
    _from_committee und die Zeile im Log (_nur_unklarer_ort_zeile), damit Regel und Zählung gleich bleiben."""
    orte = {}
    for r in ploc:
        orte.setdefault(r[0], set()).add(r[1])
    return {pid for pid, ids in orte.items()
            if all(locations[i][-1] == config.QUELLE_OPARL and locations[i][7] is None and locations[i][5] is None
                   for i in ids)}


def _nur_unklarer_ort_zeile(unklar, bv_bezirke, gaz, papers_by_id):
    """Zeile im Log, nur Zahlen (Entscheidungen 20.11.2026 (1) (d) und (5)): Vorlagen nur mit unklarem Ort der Stadt
    (`unklar` aus _nur_unklarer_ort). Die in genau einer Bezirksvertretung eines Kölner Stadtbezirks beratenen
    (dieselbe Bedingung über _bezirk_aus_gremium wie in _from_committee) erhalten seit 20.11.2026 (5)
    `district_from_committee` und stehen im Export unter ihrem Stadtbezirk. Die übrigen stellt der Export unter „ohne
    Ortsbezug“ (kein Ortsbezug mit Stadtteil oder auf Ebene Stadtbezirk), je Jahr nach dem Datum, die ohne Datum in
    keine Jahresdatei (export_all: Jahr aus substr(date, 1, 4)). Gezählt werden alle, davon die ohne Datum (auch die
    mit Stadtbezirk; keine von ihnen steht in einer Jahresdatei „ohne Ortsbezug“) und die mit genau einer
    Bezirksvertretung."""
    ohne_datum = sum(papers_by_id[pid].get("date") is None for pid in unklar)
    mit_bv = sum(_bezirk_aus_gremium(pid, bv_bezirke, gaz) is not None for pid in unklar)
    return (f"Vorlagen nur mit unklarem Ort der Stadt (alle Ortsbezüge auf Ortsangaben der Stadt ohne Kölner Stadtteil "
            f"laut Stadt und ohne Punkt in einem Kölner Stadtteil; unter „ohne Ortsbezug“, außer denen ohne Datum und "
            f"denen mit Stadtbezirk aus der beratenden Bezirksvertretung): {len(unklar)}; davon ohne Datum (in keiner "
            f"Jahresdatei „ohne Ortsbezug“): {ohne_datum}; davon in genau einer Bezirksvertretung eines Kölner "
            f"Stadtbezirks beraten (erhalten district_from_committee, Entscheidung 20.11.2026 (5)): {mit_bv}")


def _from_committee(papers, bv_bezirke, locations, gaz, placed, unklar=frozenset()):
    """Schwache Evidenz `district_from_committee` (CLAUDE.md 5.2): Vorlagen ohne Ortsbezug (nicht in `placed`) oder nur
    mit unklarem Ort der Stadt (`unklar`, _nur_unklarer_ort; eigene oder vererbte, Entscheidung 20.11.2026 (5)), die in
    genau einer Bezirksvertretung beraten wurden, erhalten deren Stadtbezirk (Konfidenz niedrig), bei jeder
    Vorlagenart. Der Ortsbezug auf den unklaren Ort der Stadt bleibt daneben stehen."""
    out = []
    for p in papers:
        name = None if p["id"] in placed and p["id"] not in unklar else _bezirk_aus_gremium(p["id"], bv_bezirke, gaz)
        if name is None:
            continue
        pt = gaz.bezirk_point[name]
        r = dict(level="stadtbezirk", name=name, ortsteil=None, bezirk=name, lon=round(pt.x, 6), lat=round(pt.y, 6))
        out.append((p["id"], _add_location(r, locations, gaz), "B", "district_from_committee", "niedrig",
                    f"nur in der Bezirksvertretung {name} beraten", p["id"]))
    print(f"Stadtbezirk aus der beratenden Bezirksvertretung: {len(out)} Vorlagen; davon nur mit unklarem Ort der "
          f"Stadt (Entscheidung 20.11.2026 (5)): {sum(r[0] in unklar for r in out)}")
    return out


def _strassenabschnitt(loc, locations, gaz):
    """Orts-IDs des Straßenabschnitts zu einer Hauskoordinate (Ort der Ebene „adresse“ aus _add_location): dieselbe
    Straße im Stadtteil der Hausnummer, ohne Nummer, wie die Rückfallstufe in _stage_b („strasse+hausnummer“); leer,
    wenn das Straßenverzeichnis die Straße dort nicht kennt."""
    strasse, ortsteil = loc[1].rsplit(" ", 1)[0], loc[7]   # Straße „Name Hausnummer“; die Hausnummer ohne Leerzeichen
    return sorted({_add_location(dict(level="strasse", name=strasse, ortsteil=ortsteil, bezirk=e["bezirk"], lon=e["lon"],
                                      lat=e["lat"], source=e["source"]), locations, gaz)
                   for e in gaz.streets.get(strasse, ()) if e["ortsteil"] == ortsteil})


def _inherited(papers, papers_by_id, own_rows, locations=None, gaz=None, gesperrt=frozenset()):
    """Vorlagen ohne eigenen Ortsbezug erben die Ortsbezüge der übergeordneten Vorlage. Eine Vorlage ohne Erlaubnis für
    Hauskoordinaten (`gesperrt`, geocode.sperrmenge) erbt nie eine Hauskoordinate: statt des Orts der Ebene „adresse“
    den Straßenabschnitt (_strassenabschnitt), sonst nichts von diesem Ort. Mit dem Fixpunkt ist die übergeordnete
    Vorlage einer gesperrten Vorlage selbst gesperrt und hat keine Hauskoordinate; die Regel hier sichert das zusätzlich
    ab (Prüfung r19: vorher erbte eine Kopie mit derselben Drucksache wie eine Eingabe den Punkt, check hielt an)."""
    own = {}
    for r in own_rows:
        own.setdefault(r[0], []).append(r)
    out = []
    for p in papers:
        if p["id"] in own:
            continue
        for parent_id in p.get("superordinatedPaper") or []:
            parent = papers_by_id.get(parent_id)
            ev = f"übergeordnete Vorlage {parent.get('reference') if parent else parent_id}"
            # abgeleitet, daher Stufe B; die Konfidenz liegt höchstens bei „mittel“
            for _, loc_id, _, _, conf, _, _ in own.get(parent_id, []):
                conf = "mittel" if conf == "hoch" else conf
                if p["id"] in gesperrt and locations[loc_id][10] == "adresse":
                    out += [(p["id"], abschnitt, "B", "vererbt", conf, f"{ev} (Straßenabschnitt ohne Hausnummer)",
                             parent_id) for abschnitt in _strassenabschnitt(locations[loc_id], locations, gaz)]
                    continue
                out.append((p["id"], loc_id, "B", "vererbt", conf, ev, parent_id))
    print(f"Vererbt: {len({r[0] for r in out})} Vorlagen")
    return out
