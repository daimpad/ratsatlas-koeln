"""Kleiner Pipeline-Pull-Request vom 30.11.2026 (Entscheidung 30.11.2026 (2)):

- #47 (1) (Entscheidung 21.11.2026 (3)): Hinweis „verschoben“ aus dem Sitzungsnamen in termine.ics, den Themenkalendern,
  audit_zeit.tsv und verifikation_zeit.tsv als Zusatz „ (laut Sitzungsnamen verschoben)“, ohne Änderung der Zählung und
  ohne STATUS:CANCELLED (publish.zusatz_termin, export.verschobene_tage);
- Sitzungen nur für das Digitale Berichtswesen überall wie auf den Themenseiten (Entscheidung 25.11.2026 (2) (9) A):
  eine Regel process.berichtssitzung für zeit.json, termine.ics, Themenkalender, gremien.json, „Aktuell in Köln“, Feeds
  und die Zählung „sitzung“ der Zeitleiste; die Prozesslinie nennt die Station weiter wörtlich;
- Aufgabe #79 (Entscheidung 25.11.2026 (2) (6) A): kein „federführend: unbekannt“ in den Feeds.

Alle Gremien, Sitzungen, Namen und Vorlagen sind erfunden (direkte Aufrufe oder lokaler Testserver); keine Anfragen an
die Stadt."""
import json
import sqlite3
from datetime import date, timedelta

from pipeline import build, check, config, dossier, export, process as proc, publish, sessionnet

M = "https://example.invalid/oparl/meetings"
BERICHT_NAME = "[Testdaten] Berichtssitzung des Probeausschusses (nur für Digitales Berichtswesen)"
VERSCHOBEN = " (laut Sitzungsnamen verschoben)"


def _sitzung(k, gremium="Probebeirat", name=None, cancelled=False, hinweis=None, tag="2026-12-01"):
    """Erfundene Sitzung in der Form von export._meetings (ohne Hinweis kein Feld `hinweis`)."""
    m = {"date": tag, "time": "17:00", "gremium": gremium, "name": name or f"[Testdaten] {gremium}",
         "cancelled": cancelled, "state": None, "web": f"https://example.invalid/sitzung/{k}", "invitation": None,
         "agenda_items": 0, "start": f"{tag}T16:00:00Z", "end": None, "source_object": f"{M}/{k}"}
    return {**m, "hinweis": hinweis} if hinweis else m


# --- eine Regel für Sitzungen nur für das Digitale Berichtswesen -------------------------------------------------------

def test_berichtssitzung_eine_regel():
    """process.berichtssitzung erkennt beide Schreibweisen am Namen, ohne Groß- und Kleinschreibung; dossier nutzt
    dieselbe Regel (kein eigenes Muster mehr)."""
    for name in (BERICHT_NAME, "[Testdaten] Berichtswesen Probeausschuss 2026", "BERICHTSSITZUNG Probebeirat"):
        assert proc.berichtssitzung(name), name
    for name in ("[Testdaten] Probebeirat", "Bericht des Probebeirats", "", None, 7):
        assert not proc.berichtssitzung(name), name
    assert dossier.BERICHTSWESEN is proc.BERICHTSWESEN
    sitzungen = [_sitzung("1"), _sitzung("2", name=BERICHT_NAME), _sitzung("3", name=None)]
    assert proc.ohne_berichtssitzungen(sitzungen) == [sitzungen[0], sitzungen[2]]
    assert dossier.berichtssitzungen(sitzungen) == {f"{M}/2"}
    p = {"process": [{"meeting": "[Testdaten] Probebeirat", "meeting_id": f"{M}/1"},
                     {"meeting": BERICHT_NAME, "meeting_id": f"{M}/2"}]}
    assert dossier.ohne_berichtswesen(p)["process"] == p["process"][:1]


def _station(gremium, tag, result=None, meeting="[Testdaten] Probebeirat", number=None):
    return {"gremium": gremium, "start_date": f"{tag}T16:00:00+01:00", "result": result, "meeting": meeting,
            "meeting_id": f"{M}/{tag}", "number": number, "authoritative": 0, "role": "Vorberatung", "status": None}


def _schritt(gremium, tag, result=None, number=None):
    s = {"typ": "beratung", "label": gremium, "role": "Vorberatung", "date": tag, "result": result}
    return {**s, "number": number} if number else s


def test_berichtsschritte_ueber_gremium_tag_ergebnis_und_top():
    """process.berichtsschritte: Stellen der Schritte, deren Station in einer Sitzung nur für das Digitale Berichtswesen
    liegt, über Gremium, Tag, Ergebnis und TOP-Nummer (die Schritte im Export sind gefiltert und nach Datum geordnet).
    Dieselbe Beratung am selben Tag in einer anderen Sitzung desselben Gremiums mit anderem Ergebnis bleibt."""
    p = {"process": [_station("Probeausschuss", "2026-12-31", "für das Digitale Berichtswesen", BERICHT_NAME, "1"),
                     _station("Probeausschuss", "2026-11-10", "beschlossen"),
                     _station("Probeausschuss", "2026-12-31", "vertagt")],
         "steps": [{"typ": "initiierung", "label": "Beschlussvorlage"},
                   _schritt("Probeausschuss", "2026-11-10", "beschlossen"),
                   _schritt("Probeausschuss", "2026-12-31", "vertagt"),
                   _schritt("Probeausschuss", "2026-12-31", "für das Digitale Berichtswesen", "1")]}
    assert proc.berichtsschritte(p) == {3}
    assert proc.berichtsschritte({**p, "process": p["process"][1:]}) == set()
    assert proc.berichtsschritte({"steps": p["steps"]}) == set()   # ohne Stationen
    # ohne Gremium an der Station wie in process.steps: „Gremium unbekannt“
    q = {"process": [{**p["process"][0], "gremium": None}],
         "steps": [_schritt("Gremium unbekannt", "2026-12-31", "für das Digitale Berichtswesen", "1")]}
    assert proc.berichtsschritte(q) == {0}


def _vorgang(amt=None):
    """Erfundener Vorgang mit einer Beratung im Probeausschuss und einer Station in einer Sitzung nur für das Digitale
    Berichtswesen (Ergebnis am 31.12.)."""
    return {"reference": "9001/2026", "name": "[Testdaten] Probevorlage", "paper_type": "Beschlussvorlage",
            "date": "2026-11-02", "amt": amt, "stand": "in Beratung", "web": "https://example.invalid/vorlage",
            "source_object": "https://example.invalid/oparl/papers/9001",
            "process": [_station("Probeausschuss", "2026-11-10", "beschlossen"),
                        _station("Probeausschuss", "2026-12-31", "für das Digitale Berichtswesen", BERICHT_NAME)],
            "steps": [_schritt("Probeausschuss", "2026-11-10", "beschlossen"),
                      _schritt("Probeausschuss", "2026-12-31", "für das Digitale Berichtswesen")]}


def test_events_ohne_berichtswesen_und_ohne_unbekannte_federfuehrung():
    """publish.events (alle Feeds): keine Ereignisse aus Sitzungen nur für das Digitale Berichtswesen; „federführend:
    …“ nur, wenn die Federführung bekannt ist (Aufgabe #79), kein Schalter mehr."""
    ohne = publish.events(_vorgang())
    assert [e["date"] for e in ohne] == ["2026-11-02", "2026-11-10"]
    assert ohne[0]["summary"] == "Beschlussvorlage · Stand: in Beratung"
    assert all("Berichtswesen" not in e["title"] + e["summary"] for e in ohne)
    mit = publish.events(_vorgang("[Testdaten] Amt für Proben"), with_followups=True)
    assert mit[0]["summary"] == "Beschlussvorlage · federführend: [Testdaten] Amt für Proben · Stand: in Beratung"
    assert [e["date"] for e in mit] == ["2026-11-02", "2026-11-10"]
    import inspect
    assert "federfuehrung_unbekannt" not in inspect.signature(publish.events).parameters


def test_feeds_je_gebiet_und_vorlage(tmp_path):
    """write_feeds: Gebietsfeed, Feed über die ganze Stadt und Feed je Vorlage ohne „unbekannt“ und ohne Eintrag aus
    der Sitzung nur für das Digitale Berichtswesen; die Beratung davor steht darin."""
    cache = {"p": _vorgang()}
    publish.write_feeds(tmp_path, {"ortsteil:probe": ["p"], "gesamt": ["p"]}, cache,
                        {"ortsteil:probe": "Probestadtteil"}, {"p": "ortsteil:probe"}, export.slug, "2025-01-01")
    dateien = sorted(tmp_path.rglob("*.xml"))
    assert [d.relative_to(tmp_path).as_posix() for d in dateien] == [
        "ganz-koeln.xml", "ortsteil-probe.xml", "vorlagen/9001-2026.xml"]
    for d in dateien:
        text = d.read_text(encoding="utf-8")
        assert "unbekannt" not in text and "Berichtswesen" not in text and "2026-12-31" not in text, d.name
        assert "Probeausschuss: „beschlossen“" in text, d.name


# --- „verschoben“ in Kalender und Tabellen (#47 (1)) --------------------------------------------------------------------

def test_zusatz_termin_eine_regel():
    """publish.zusatz_termin: Absage vor „verschoben“; „verschoben“ nur ohne Absage; sonst kein Zusatz."""
    assert publish.ZUSATZ_VERSCHOBEN == VERSCHOBEN
    assert publish.zusatz_termin(_sitzung("v", hinweis="verschoben")) == VERSCHOBEN
    assert publish.zusatz_termin(_sitzung("cv", cancelled=True, hinweis="verschoben")) == " (abgesagt)"
    assert publish.zusatz_termin(_sitzung("a", hinweis="abgesagt")) == " (laut Sitzungsnamen abgesagt)"
    assert publish.zusatz_termin(_sitzung("n")) == ""
    assert publish.zusatz_termin({"hinweis": "verschoben"}) == VERSCHOBEN   # Sitzung aus zeit.json ohne `cancelled`


def test_verschobene_tage():
    """export.verschobene_tage: nur, wenn alle nicht abgesagten Sitzungen des Gremiums an dem Tag laut Namen verschoben
    sind; eine abgesagte daneben zählt nicht mit, eine gehaltene nimmt den Zusatz weg. Zählung (sitzungstage) gleich."""
    s = [_sitzung("1", "A", hinweis="verschoben"),
         _sitzung("2", "B", hinweis="verschoben"), _sitzung("3", "B"),
         _sitzung("4", "C", hinweis="verschoben"), _sitzung("5", "C", hinweis="abgesagt"),
         _sitzung("6", "D", cancelled=True, hinweis="verschoben"),
         _sitzung("7", "E")]
    assert export.verschobene_tage(s) == {("A", "2026-12-01"), ("C", "2026-12-01")}
    assert export.verschobene_tage(list(reversed(s))) == export.verschobene_tage(s)
    assert export.sitzungstage(s) == {("A", "2026-12-01"): None, ("B", "2026-12-01"): None,
                                      ("C", "2026-12-01"): None, ("D", "2026-12-01"): "oparl",
                                      ("E", "2026-12-01"): None}


def test_audit_zeit_verschoben_zaehlt_als_treffer():
    """audit_zeit.tsv: Treffer mit Zusatz „ (laut Sitzungsnamen verschoben)“, Status und übrige Spalten wie bei einem
    Treffer ohne Hinweis."""
    sitzung = "Sitzung des Gremiums an diesem Tag in der OParl-API der Stadt"
    p = {"reference": "9001/2026", "date": "2026-11-20",
         "steps": [{"typ": "beratung", "label": g, "role": "beratend", "date": "2026-12-01"} for g in "ABC"]}
    s = [_sitzung("1", "A", hinweis="verschoben"), _sitzung("2", "B", hinweis="verschoben"), _sitzung("3", "B"),
         _sitzung("4", "C")]
    zeilen = {z[1]: z for z in export.time_audit_rows([p], s)[1:]}
    assert zeilen["beratung: A (beratend)"][3:] == [config.QUELLE_SITZUNG, "abgeleitet", sitzung + VERSCHOBEN]
    assert zeilen["beratung: B (beratend)"][3:] == [config.QUELLE_SITZUNG, "abgeleitet", sitzung]
    assert zeilen["beratung: C (beratend)"][3:] == [config.QUELLE_SITZUNG, "abgeleitet", sitzung]


def test_check_kalender_zusatz_verschoben(tmp_path, capsys):
    """check.absagen_kalender und check._sitzungen: Zusatz „verschoben“ nach publish.zusatz_termin; fehlt er oder steht
    er ohne Hinweis, ist das ein Befund (nur Zahlen). Das Gremium vor dem Zusatz bleibt ungeprüft wie in zeit.json."""
    sitzungen = [_sitzung("v", "Arbeitskreis 7", "Arbeitskreis - verschoben", hinweis="verschoben"),
                 _sitzung("n", "Arbeitskreis 7", "Arbeitskreis")]
    (tmp_path / "zeit.json").write_text(json.dumps({"meetings": [
        {k: v for k, v in m.items() if k not in ("start", "end")} for m in sitzungen]}, ensure_ascii=False))
    publish.write_calendar(tmp_path / "termine.ics", sitzungen, date(2026, 11, 21))
    assert "termine.ics: 2 Termine, davon ganztägig 0, abgesagt laut OParl 0, abgesagt laut Sitzungsnamen 0" in \
        capsys.readouterr().out
    summary = {e["UID"].rsplit("/", 1)[1]: (e["SUMMARY"], e["STATUS"]) for e in check._ics_ereignisse(
        tmp_path / "termine.ics")}
    assert summary == {"v": ("Arbeitskreis 7" + VERSCHOBEN, "CONFIRMED"), "n": ("Arbeitskreis 7", "CONFIRMED")}
    assert check.absagen_kalender(tmp_path) == ([], [])
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE organization (id TEXT, name TEXT)")
    db.execute("INSERT INTO organization VALUES ('o1', 'Arbeitskreis 7')")
    ohne, zahl = {}, {}
    from pipeline import maske
    assert check._sitzungen(tmp_path, db, maske.Maske([]), zahl, ohne) == set()
    db.close()
    assert ohne == {} and zahl == {"sitzungen": 4}
    # Gegenprobe: Zusatz vertauscht
    text = (tmp_path / "termine.ics").read_bytes().decode("utf-8")
    text = text.replace("SUMMARY:Arbeitskreis 7 (laut Sitzungsnamen", "SUMMARY:Arbeitskreis 7 (laut Sitzungs")
    text = text.replace("SUMMARY:Arbeitskreis 7\r\n", "SUMMARY:Arbeitskreis 7" + VERSCHOBEN + "\r\n")
    (tmp_path / "termine.ics").write_text(text, encoding="utf-8")
    capsys.readouterr()
    befunde, fehlend = check.absagen_kalender(tmp_path)
    assert fehlend == [] and befunde == [
        "Kalender: Termine in termine.ics, deren Zusatz am Ende der Zusammenfassung nicht dem Grund der Absage oder "
        "dem Hinweis „verschoben“ der Sitzung in zeit.json folgt (publish.zusatz_termin): 2"]
    assert "Arbeitskreis" not in capsys.readouterr().out


# --- Kette auf dem lokalen Testserver ---------------------------------------------------------------------------------

def test_kette_testserver_berichtswesen_und_verschoben(oparl, capsys):
    """Abruf, Aufbau und Export mit dem Testserver: Eine Sitzung nur für das Digitale Berichtswesen (Rat, mit einer
    Beratung der ersten Vorlage und Ergebnis) fehlt in zeit.json, termine.ics, gremien.json (nächste Sitzung des Rates
    ist die laut Namen verschobene danach, mit Zusatz im Kalender) und „Aktuell in Köln“; die Feeds nennen ihre Beratung
    nicht, die Prozesslinie der Vorlage nennt sie wörtlich; das Log zählt sie. check ohne Befund; eine eingeschleuste
    Sitzung in zeit.json ist ein Befund."""
    b, heute = oparl.b, date.today()
    oparl.orgs[0]["classification"] = "Bezirksvertretungen"
    oparl.orgs[1]["classification"] = "Rat"
    tag = {k: (heute + timedelta(days=n)).isoformat() for k, n in (("bericht", 10), ("verschoben", 20), ("rat", 30))}
    namen = {"bericht": "Berichtssitzung des Rates (nur für Digitales Berichtswesen)", "verschoben": "Rat - verschoben",
             "rat": "Rat"}
    for k in tag:
        oparl.meetings.append({
            "id": f"{b}/meetings/{k}", "type": "https://schema.oparl.org/1.1/Meeting", "name": namen[k],
            "start": f"{tag[k]}T17:00:00+01:00", "organization": [f"{b}/organizations/rat"],
            "modified": "2026-11-01T08:00:00+01:00",
            **({"agendaItem": [{"id": f"{b}/agendaitems/91", "number": "9.1", "name": "TOP 9.1",
                                "result": "für das Digitale Berichtswesen", "public": True}]} if k == "bericht" else {})})
    oparl.papers[0]["consultation"].append({"id": f"{b}/consultations/91", "meeting": f"{b}/meetings/bericht",
                                            "agendaItem": f"{b}/agendaitems/91", "role": "Kenntnisnahme",
                                            "authoritative": False})
    sessionnet.fetch_all()
    build.build()
    capsys.readouterr()
    export.export()
    log = capsys.readouterr().out
    assert ("Sitzungen nur für das Digitale Berichtswesen (nicht in zeit.json, im Kalender, in gremien.json und "
            "„Aktuell in Köln“): 1") in log.splitlines()
    base = config.EXPORT / config.STADT
    zeit = json.loads((base / "zeit.json").read_text())
    ids = {m["source_object"].rsplit("/", 1)[1]: m for m in zeit["meetings"]}
    assert "bericht" not in ids and {"verschoben", "rat"} <= set(ids)
    ics = {e["UID"].rsplit("/", 1)[1]: e for e in check._ics_ereignisse(base / "termine.ics")}
    assert "bericht" not in ics
    assert (ics["verschoben"]["SUMMARY"], ics["verschoben"]["STATUS"]) == ("Rat" + VERSCHOBEN, "CONFIRMED")
    assert ics["rat"]["SUMMARY"] == "Rat"
    rat = next(e for e in json.loads((base / "gremien.json").read_text())["gremien"] if e["name"] == "Rat")
    assert rat["naechste_sitzung"]["source_object"] == f"{b}/meetings/verschoben"
    assert rat["naechste_sitzung"]["hinweis"] == "verschoben"
    aktuell = json.loads((base / "index.json").read_text())["aktuell"]
    assert [s["source_object"].rsplit("/", 1)[1] for s in aktuell["sitzungen"]] == ["verschoben", "rat"]
    feeds = "".join(p.read_text(encoding="utf-8") for p in (base / "feeds").rglob("*.xml"))
    assert "Berichtswesen" not in feeds and tag["bericht"] not in feeds and "unbekannt" not in feeds
    vorlage = next(p for ordner in ("ortsteile", "bezirke", "ohne-ortsbezug") for f in (base / ordner).glob("*.json")
                   for p in json.loads(f.read_text())["papers"] if p["source_object"] == f"{b}/papers/1")
    assert [s["meeting"] for s in vorlage["process"]][-1] == namen["bericht"]   # Prozesslinie wörtlich
    assert any(s.get("result") == "für das Digitale Berichtswesen" for s in vorlage["steps"])
    # Zeitleiste: die Beratung im Berichtswesen zählt nicht bei „sitzung“
    assert zeit["areas"]["gesamt"]["sitzung"][zeit["months"].index(tag["bericht"][:7])] == 0
    capsys.readouterr()
    assert check.berichtswesen() == []
    assert "in zeit.json 0, in termine.ics 0" in capsys.readouterr().out
    assert check.absagen_kalender() == ([], [])
    assert check.hinweise_sitzungen()[0] == []
    db = sqlite3.connect(config.DB)
    assert check.gremien(db)[0] == []
    db.close()
    # Gegenprobe: eine Sitzung nur für das Digitale Berichtswesen in zeit.json und termine.ics
    zeit["meetings"].append({**ids["rat"], "name": namen["bericht"], "source_object": f"{b}/meetings/x"})
    (base / "zeit.json").write_text(json.dumps(zeit, ensure_ascii=False))
    text = (base / "termine.ics").read_bytes().decode("utf-8")
    text = text.replace("DESCRIPTION:Rat\\n", f"DESCRIPTION:{namen['bericht']}\\n", 1)
    (base / "termine.ics").write_text(text, encoding="utf-8")
    capsys.readouterr()
    assert check.berichtswesen() == [
        "Berichtswesen: Sitzungen nur für das Digitale Berichtswesen in zeit.json: 1",
        "Berichtswesen: Termine nur für das Digitale Berichtswesen in termine.ics: 1"]
    assert "Berichtssitzung" not in capsys.readouterr().out


# --- G12: Federführung aus der Ämtertabelle angeglichen an aemter.json (Variante A) -------------------------------------

def _g12_tabelle(tmp_path):
    """Erfundene Ämtertabelle (Stand 01.11.2026, geprüft am 13.11.2026): Dezernat, Einheit des Dezernats, Dienststelle,
    zwei Untereinheiten, Punktdienststelle mit „•“ und Eintrag mit „●“ (beide mit abgeleiteter übergeordneter
    Dienststelle)."""
    import csv
    from pipeline import aemter

    def zeile(dez, code, ebene, name, ober="", markierung=""):
        return {"gueltig_ab": "2026-11-01", "dezernat": dez, "dienststelle": code,
                "kennung": f"{dez}/{code}" if code else dez, "ebene": ebene, "uebergeordnet": ober, "name": name,
                "kurzname": "", "eigenbetriebsaehnlich": "", "markierung": markierung,
                "fundstelle": f"Seite 1, Spalte Dezernat {dez}, Eintrag {code or 0}",
                "quelle": "https://example.invalid/plan", "abgerufen": "2026-11-13T22:00:00Z", "sha256": "0" * 64}
    zeilen = [zeile("VI", "", "dezernat", "Probebereich"), zeile("VI", "VI/1", "dezernatseinheit", "Probebüro"),
              zeile("VI", "61", "dienststelle", "Probeamt"), zeile("VI", "610", "untereinheit", "Probeabteilung", "61"),
              zeile("VI", "61/1", "untereinheit", "Probestelle", "61"),
              zeile("VI", "6100", "punktdienststelle", "Probepunkt", "61", "•"),
              zeile("VI", "6199", "punktdienststelle", "Probeeinrichtung", "61", "●")]
    pfad = tmp_path / "aemter_g12.tsv"
    with open(pfad, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=aemter.SPALTEN, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(zeilen)
    return pfad


def _g12(pfad, **angabe):
    from pipeline import aemter
    return aemter.fuer_export(aemter.zuordnen(**angabe, datum="2026-11-05", pfad=pfad), pfad)


def test_g12_untereinheit_bis_zur_dienststelle(tmp_path):
    """Treffer auf eine Untereinheit (Kennung, Name, dreiteilige Kennung mit Nummer des Plans): im Export die
    Dienststelle mit Status „eindeutig bis zur Dienststelle“, ohne `uebergeordnet` und ohne Ebene „untereinheit“; der
    Treffer im Plan (aemter.zuordnen) bleibt die Untereinheit."""
    from pipeline import aemter
    pfad = _g12_tabelle(tmp_path)
    assert aemter.zuordnen(kennung="VI/610", datum="2026-11-05", pfad=pfad)["eintrag"]["ebene"] == "untereinheit"
    amt = _g12(pfad, kennung="VI/61")
    assert amt["status"] == aemter.EINDEUTIG
    for angabe in ({"kennung": "VI/610"}, {"kennung": "VI/61/610"}, {"name": "Probestelle"},
                   {"name": "610 Probeabteilung"}):
        aus = _g12(pfad, **angabe)
        assert aus["status"] == aemter.NUR_DIENSTSTELLE, angabe
        assert {k: v for k, v in aus.items() if k not in ("status", "methode")} == \
            {k: v for k, v in amt.items() if k not in ("status", "methode")}, angabe
        assert (aus["kennung"], aus["label"], aus["ebene"]) == ("VI/61", "61 Probeamt", "dienststelle")
        assert "uebergeordnet" not in aus and "Probeabteilung" not in json.dumps(aus, ensure_ascii=False)


def test_g12_eintrag_mit_kreis_nur_felder_ohne_zuordnung(tmp_path):
    """Treffer auf einen Eintrag mit „●“: zugeordnet (Status unverändert), nur die Felder von `ohne_zuordnung` in
    aemter.json (Nummer, Name, `label`, Markierung, Fundstelle) neben Status und Plan; kein Dezernat, keine Kennung,
    keine Ebene, kein `uebergeordnet`."""
    from pipeline import aemter
    pfad = _g12_tabelle(tmp_path)
    for angabe in ({"name": "Probeeinrichtung"}, {"name": "6199 Probeeinrichtung"}, {"kennung": "VI/6199"}):
        aus = _g12(pfad, **angabe)
        assert aus["status"] == aemter.EINDEUTIG, angabe
        assert set(aus) == {"status", "methode", "stand", "geprueft", *aemter.FELDER_OHNE_ZUORDNUNG}, angabe
        eintrag = aemter.aufbau(pfad)["ohne_zuordnung"][0]
        assert {k: aus[k] for k in ("nummer", "name", "label", "markierung")} == \
            {k: eintrag[k] for k in ("nummer", "name", "label", "markierung")}
        assert aus["fundstelle"] == aemter.fundstelle({"gueltig_ab": "2026-11-01", "fundstelle": eintrag["fundstelle"]})


def test_g12_punkt_ohne_uebergeordnet_und_alles_in_aemter_json(tmp_path):
    """Punktdienststelle mit „•“: wie bisher zugeordnet, aber ohne die abgeleitete übergeordnete Dienststelle. Jede
    Zuordnung über den Namen eines Eintrags der Tabelle steht in aemter.json (Kennung und Bezeichnung bzw. unter
    `ohne_zuordnung`)."""
    from pipeline import aemter
    pfad = _g12_tabelle(tmp_path)
    punkt = _g12(pfad, name="6100 Probepunkt")
    assert (punkt["status"], punkt["kennung"], punkt["ebene"]) == (aemter.EINDEUTIG, "VI/6100", "punktdienststelle")
    assert "uebergeordnet" not in punkt
    aufbau = aemter.aufbau(pfad)
    kennungen = {d["kennung"]: d["label"] for d in aufbau["dezernate"]}
    kennungen |= {e["kennung"]: e["label"] for d in aufbau["dezernate"] for e in d["einheiten"]}
    ohne = {e["label"] for e in aufbau["ohne_zuordnung"]}
    for z in aemter.lesen(pfad):
        aus = _g12(pfad, name=aemter.label(z) if z["ebene"] != "dezernat" else f"Dezernat {z['dezernat']}")
        assert aus["status"] in aemter.ZUGEORDNET, z["dienststelle"]
        assert "uebergeordnet" not in aus
        assert (kennungen.get(aus["kennung"]) == aus["label"] if "kennung" in aus and aus["ebene"] != "dezernat"
                else aus.get("dezernat_label") in kennungen.values() if "kennung" in aus else aus["label"] in ohne)


def test_g12_check_gegen_aemter_json(tmp_path, capsys):
    """check.federfuehrung_aemter: Export und audit_federfuehrung.tsv aus aemter.fuer_export ohne Befund; Zuordnungen in
    der Form bis zum 30.11.2026 (Untereinheit mit übergeordneter Dienststelle, „●“ mit Dezernat und Kennung) und eine
    Kennung, die nicht in aemter.json steht, sind Befunde, nur mit Zahlen."""
    from pipeline import aemter
    pfad = _g12_tabelle(tmp_path)
    base = tmp_path / "export" / "koeln"
    (base / "ortsteile").mkdir(parents=True)
    (base / aemter.DATEI_AUFBAU).write_text(json.dumps(aemter.aufbau(pfad), ensure_ascii=False))
    angaben = [{"kennung": "VI/610"}, {"name": "Probeeinrichtung"}, {"name": "6100 Probepunkt"}, {"kennung": "VI"},
               {"kennung": "VI/VI/1"}, {"kennung": "VI/99"}]

    def vorlagen(ergebnisse):
        return [{"reference": f"900{i}/2026", "date": "2026-11-05", "paper_type": "Beschlussvorlage",
                 "source_object": f"https://example.invalid/oparl/papers/{i}",
                 "responsibility": [{"kind": "federfuehrend", "method": "underDirectionOf", "name": "x",
                                     "aemtertabelle": a}]} for i, a in enumerate(ergebnisse)]

    def schreiben(ergebnisse):
        papers = vorlagen(ergebnisse)
        (base / "ortsteile" / "probe.json").write_text(json.dumps({"papers": papers}, ensure_ascii=False))
        export._write_tsv(tmp_path / "export" / "audit_federfuehrung.tsv", export.FEDERFUEHRUNG_AUDIT,
                          export.federfuehrung_audit_rows(papers))

    neu = [_g12(pfad, **a) for a in angaben]
    schreiben(neu)
    capsys.readouterr()
    assert check.federfuehrung_aemter(base, tmp_path / "export" / "audit_federfuehrung.tsv") == []
    assert "Zuordnungen im Export 5 (zu einem anderen Plan 0), in audit_federfuehrung.tsv 5" in capsys.readouterr().out
    # Form bis zum 30.11.2026 (aemter.fuer_export vor G12) und eine fremde Kennung
    alt_unter = {**neu[0], "status": aemter.EINDEUTIG, "kennung": "VI/610", "dienststelle": "610",
                 "name": "Probeabteilung", "label": "610 Probeabteilung", "ebene": "untereinheit",
                 "uebergeordnet": {"dienststelle": "61", "name": "Probeamt", "label": "61 Probeamt"}}
    alt_kreis = {**neu[1], "kennung": "VI/6199", "dezernat": "VI", "dezernat_label": "Dezernat VI – Probebereich",
                 "ebene": "punktdienststelle"}
    fremd = {**neu[3], "kennung": "VI/62", "label": "62 Fremdamt", "ebene": "dienststelle"}
    schreiben([alt_unter, alt_kreis, fremd])
    befunde = check.federfuehrung_aemter(base, tmp_path / "export" / "audit_federfuehrung.tsv")
    assert befunde == [
        "Federführung: Export: Zuordnungen mit uebergeordnet: 1",
        "Federführung: Export: Zuordnungen mit Ebene untereinheit: 1",
        "Federführung: Export: Zuordnungen mit Kennung, die nicht so in aemter.json stehen: 3",
        "Federführung: audit_federfuehrung.tsv: Zuordnungen mit Kennung, die nicht so in aemter.json stehen: 3"], befunde
    assert "Probe" not in capsys.readouterr().out + " ".join(befunde)
    assert check.federfuehrung_aemter(tmp_path / "leer") == []   # ohne aemter.json nichts zu prüfen
