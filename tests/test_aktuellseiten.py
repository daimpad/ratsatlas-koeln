"""Unterseiten „Neu eingereicht“ und „Nächste Sitzungen“ (pipeline/aktuellseiten.py; Übernahme aus dem Ratsatlas Bonn
#249 mit den Kölner Antworten, Entscheidung 05.12.2026 (1)). Alle Vorlagen, Sitzungen, Gremien und Namen sind erfunden;
keine Anfragen an die Stadt."""
import json
import re
from pathlib import Path

import pytest

from pipeline import aktuellseiten, config, gebietsseiten, seo

HEUTE, STICHTAG = "2026-11-30", "2026-12-01"
TITEL_MASKE = "[Testdaten] Gehweg vor der Beispielstraße [Hausnummer ausgelassen]"


def _zeile(ref, titel, datum, art, gebiet):
    # Spalten wie export._search_index: Drucksache, Titel, Datum, Vorlagenart, Stand, Gebiet, Themen, Parteien, …
    return [ref, titel, datum, art, 0, gebiet, [], [], [], -1, []]


def _sitzung(datum, uhrzeit, gremium, **kw):
    return {"date": datum, "time": uhrzeit, "gremium": gremium, "name": f"Sitzung bei Erika Mustermann {datum}",
            "cancelled": False, "state": None, "web": "https://example.invalid/sitzung", "invitation": None,
            "agenda_items": 0, "source_object": f"https://example.invalid/oparl/meetings/{datum}-{gremium}", **kw}


INDEX = {
    "meta": {"funktionen": {}},
    "ortsteile": [{"name": "Probedorf", "slug": "probedorf", "stadtbezirk": "Musterbezirk", "count": 3}],
    "bezirke": [{"name": "Musterbezirk", "slug": "musterbezirk", "count": 1}],
    "ohne_ortsbezug": [{"jahr": "2026", "count": 2}],
    "aktuell": {"vorlagen": [{"reference": "9001/2026"}], "sitzungen": [{"date": STICHTAG}],
                "heute": HEUTE, "stichtag": STICHTAG},
}
SUCHE = {
    "types": ["Antrag nach § 3 der Geschäftsordnung des Rates", "Mitteilung"],
    "areas": [{"key": "bezirk:musterbezirk", "name": "Stadtbezirk Musterbezirk, ohne genaueren Ort"},
              {"key": "ohne:2026", "name": "stadtweit / ohne Ortsbezug 2026"},
              {"key": "ortsteil:probedorf", "name": "Probedorf"}],
    "rows": [
        _zeile("9001/2026", "[Testdaten] Spielplatz in Probedorf", "2026-11-30", 1, 2),
        _zeile("AN/9002/2026", "[Testdaten] Antrag im Musterbezirk", "2026-11-30", 0, 0),
        _zeile("9003/2026", TITEL_MASKE, "2026-11-12", -1, 1),
        _zeile("9004/2026", "[Testdaten] Mitteilung ohne Gebiet", "2026-11-01", 1, -1),
        _zeile("9005/2026", "[Testdaten] Zu alt", "2026-10-31", 1, 1),          # vor dem Zeitraum (1.11. bis 30.11.)
        _zeile("9006/2026", "[Testdaten] Nach dem Datenstand", "2026-12-01", 1, 1),
        _zeile("9007/2026", "[Testdaten] Ohne Datum", None, 1, 1),
    ],
}
ZEIT = {"meetings": [
    _sitzung("2026-11-30", "17:00", "Rat"),                                          # vor dem Stichtag
    _sitzung("2026-12-01", None, "Beispielbeirat"),                                  # ohne Uhrzeit: hinter 17:00
    _sitzung("2026-12-01", "17:00", "Rat", web=None),
    _sitzung("2026-12-02", "16:00", "Beispielausschuss", cancelled=True),            # abgesagt laut OParl
    _sitzung("2026-12-03", "16:00", "Beispielausschuss", hinweis="abgesagt"),        # abgesagt laut Namen
    _sitzung("2026-12-08", "18:30", "Bezirksvertretung Musterbezirk", hinweis="verschoben"),
    _sitzung("2026-12-09", "10:00", "unbekannt", web="javascript:alert(1)"),
    _sitzung("2027-01-26", "17:00", "Rat"),                                          # Stichtag + 56: noch dabei
    _sitzung("2027-01-27", "17:00", "Rat"),                                          # zu spät
]}


def _site(tmp, index=None, suche=SUCHE, zeit=ZEIT):
    site = Path(tmp)
    base = site / "data" / "export" / config.STADT
    base.mkdir(parents=True)
    (base / "index.json").write_text(json.dumps(INDEX if index is None else index), encoding="utf-8")
    if suche is not None:
        (base / "suche.json").write_text(json.dumps(suche), encoding="utf-8")
    if zeit is not None:
        (base / "zeit.json").write_text(json.dumps(zeit), encoding="utf-8")
    return site


def _schreiben(tmp, **kw):
    site = _site(tmp, **kw)
    pfade = aktuellseiten.write(site, "https://example.invalid/", gebietsseiten._page)
    lesen = lambda p: (site / p / "index.html").read_text(encoding="utf-8") if (site / p / "index.html").exists() else None
    return pfade, lesen(aktuellseiten.NEU_PFAD), lesen(aktuellseiten.SITZUNGEN_PFAD)


def test_neue_vorlagen_30_tage_neueste_zuerst():
    liste = aktuellseiten.neue_vorlagen(SUCHE, INDEX, HEUTE)
    # 31.10. liegt vor dem Zeitraum, 1.12. nach dem Datenstand; bei gleichem Tag die Drucksache absteigend als Text
    assert [v["reference"] for v in liste] == ["AN/9002/2026", "9001/2026", "9003/2026", "9004/2026"]
    je = {v["reference"]: v for v in liste}
    assert (je["9001/2026"]["gebiet"], je["9001/2026"]["ort"]) == ("ortsteil:probedorf", "Probedorf")
    assert (je["AN/9002/2026"]["gebiet"], je["AN/9002/2026"]["ort"]) == ("bezirk:musterbezirk", "Stadtbezirk Musterbezirk")
    assert (je["9003/2026"]["gebiet"], je["9003/2026"]["ort"], je["9003/2026"]["paper_type"]) == ("ohne:2026", "stadtweit", None)
    assert (je["9004/2026"]["gebiet"], je["9004/2026"]["ort"]) == (None, None)
    assert aktuellseiten.NEU_TAGE == 30 and aktuellseiten.SITZUNGEN_TAGE == 56


def test_sitzungen_acht_wochen_ohne_abgesagte():
    liste = aktuellseiten.naechste_sitzungen(ZEIT, STICHTAG)
    assert [(m["date"], m["time"], m["gremium"]) for m in liste] == [
        ("2026-12-01", "17:00", "Rat"), ("2026-12-01", None, "Beispielbeirat"),
        ("2026-12-08", "18:30", "Bezirksvertretung Musterbezirk"), ("2026-12-09", "10:00", "unbekannt"),
        ("2027-01-26", "17:00", "Rat")]
    assert all(set(m) == {"date", "time", "gremium", "hinweis", "web"} for m in liste)   # kein Name, keine Frist


def test_seite_neu_eingereicht(tmp_path):
    pfade, neu, _ = _schreiben(tmp_path)
    assert pfade == ["neu-eingereicht/", "naechste-sitzungen/"]
    # Köln hat keine Seiten je Vorgang: Link in die Karte wie die Gebiets- und Themenseiten
    assert '<a class="akts-titel" href="../?gebiet=ortsteil:probedorf#9001/2026">[Testdaten] Spielplatz in Probedorf</a>' in neu
    assert 'href="../?gebiet=bezirk:musterbezirk#AN/9002/2026"' in neu
    assert ('<span class="akts-chip">Mitteilung</span><span class="akts-chip akts-chip-ort">Probedorf</span>'
            '<span class="akts-ref">Drucksache 9001/2026</span>') in neu
    assert '<span class="akts-chip">Vorlage</span><span class="akts-chip akts-chip-ort">stadtweit</span>' in neu
    # ohne Gebiet: ohne Link und ohne Ort (wie im Startfenster)
    assert ('<li><span class="akts-titel">[Testdaten] Mitteilung ohne Gebiet</span><span class="akts-chips">'
            '<span class="akts-chip">Mitteilung</span><span class="akts-ref">') in neu
    assert TITEL_MASKE in neu   # Titel aus suche.json, also maskiert wie in Liste und Suche
    for weg in ("Zu alt", "Nach dem Datenstand", "Ohne Datum", "9005/2026"):
        assert weg not in neu
    # je Tag eine Karte, die neuesten zuerst
    assert neu.index("Montag, 30.11.2026") < neu.index("Donnerstag, 12.11.2026") < neu.index("Sonntag, 01.11.2026")
    assert '<h2 class="akts-h" id="t2026-11-30">' in neu and "· 2 Vorlagen</span>" in neu and "· 1 Vorlage</span>" in neu
    assert "vom 01.11.2026 bis 30.11.2026 (Stand der Daten)" in neu and "4 Vorlagen." in neu
    assert '<a class="pb-knopf pb-knopf-leise" href="../rss/">' in neu


def test_seite_naechste_sitzungen(tmp_path):
    _, _, sitz = _schreiben(tmp_path)
    assert "Woche vom 30.11. bis 06.12.2026" in sitz and "Woche vom 07.12. bis 13.12.2026" in sitz
    assert "Woche vom 25.01. bis 31.01.2027" in sitz and '<h2 class="akts-h" id="w2026-11-30">' in sitz
    assert '<span class="akts-cal" aria-hidden="true"><b>1</b>Di</span>' in sitz                       # Datumskachel
    assert "vom 01.12.2026 (Stand der Daten) bis 26.01.2027: 5 Sitzungen." in sitz
    # Uhrzeit, Tagesordnung oder „noch nicht veröffentlicht“, nie „folgt“ (in Köln verboten)
    assert "Dienstag, 01.12.2026, 17:00 Uhr · Tagesordnung noch nicht veröffentlicht" in sitz
    assert '<span class="akts-meta">Dienstag, 01.12.2026</span>' in sitz      # ohne Uhrzeit, mit Tagesordnung
    assert sitz.index("Beispielbeirat") > sitz.index('<span class="akts-name">Rat</span>')
    assert ('<a class="akts-to" href="https://example.invalid/sitzung" target="_blank" rel="noopener" title="Tagesordnung">'
            in sitz)
    assert '<span class="akts-chip">laut Sitzungsnamen verschoben</span>' in sitz
    assert "Gremium unbekannt" in sitz and ">unbekannt<" not in sitz
    assert "javascript:" not in sitz   # nur http(s) wird zum Link
    assert not re.search(r"\bfolg(t|en)\b", sitz, re.I)
    for weg in ("Beispielausschuss", "Erika", "Mustermann", "30.11.2026, 17:00", "27.01.2027", "Frist", "heute"):
        assert weg not in sitz, weg
    assert 'href="../data/export/koeln/termine.ics" download' in sitz


def test_grenzen_und_quellen_eingeklappt_ohne_skript(tmp_path):
    _, neu, sitz = _schreiben(tmp_path)
    for seite in (neu, sitz):
        assert '<details class="hh-mehr meta-acc">\n      <summary>Grenzen</summary>' in seite
        assert '<details class="hh-mehr meta-acc">\n      <summary>Quellen</summary>' in seite
        assert config.NAMENSNENNUNG in seite and 'href="../data/LICENSE-DATA.md"' in seite
        assert "<script" not in seite and "Content-Security-Policy" in seite and 'href="../page.css"' in seite
        assert seite.count("<h1>") == 1 and "Bonn" not in seite
        assert '<svg class="akts-svg"' in seite and 'aria-hidden="true"' in seite


def test_nicht_aktualisierte_listen(tmp_path):
    """Fehlt die Karte einer Liste in index.json (ausgesetzt oder nicht aktualisiert, export._aktuell), nennt die Seite
    das statt einer Liste: bei den Sitzungen ohne `stichtag`, bei den Vorlagen ohne `vorlagen`."""
    index = {**INDEX, "aktuell": {"sitzungen": [{"date": STICHTAG}], "heute": HEUTE}}
    pfade, neu, sitz = _schreiben(tmp_path, index=index)
    assert pfade == ["neu-eingereicht/", "naechste-sitzungen/"]
    assert "Die Liste der Sitzungen wurde beim letzten Abruf nicht aktualisiert" in sitz and "akts-card" not in sitz
    assert "Die Liste der Vorlagen wurde beim letzten Abruf nicht aktualisiert" in neu and "akts-card" not in neu
    assert "Spielplatz" not in neu


def test_leere_zeitraeume(tmp_path):
    index = {**INDEX, "aktuell": {**INDEX["aktuell"], "heute": "2026-06-30", "stichtag": "2028-01-01"}}
    _, neu, sitz = _schreiben(tmp_path, index=index)
    assert "In diesem Zeitraum hat keine Vorlage ein Datum." in neu and "0 Vorlagen." in neu
    assert "In diesem Zeitraum ist keine Sitzung angekündigt." in sitz and "0 Sitzungen." in sitz


@pytest.mark.parametrize("index", [
    {k: v for k, v in INDEX.items() if k != "aktuell"},                     # Kartenvorschau, ohne Karte
    {**INDEX, "aktuell": {"vorlagen": [{}]}},                                # ohne `heute`
    {**INDEX, "aktuell": {"vorlagen": [{}], "heute": "30.11.2026"}},         # unlesbar
])
def test_ohne_aktuell_keine_seiten(tmp_path, index):
    pfade, neu, sitz = _schreiben(tmp_path, index=index)
    assert pfade == [] and neu is None and sitz is None


def test_ohne_dateien(tmp_path):
    assert aktuellseiten.write(tmp_path, "https://example.invalid/", None) == []
    pfade, neu, sitz = _schreiben(tmp_path / "ohne_zeit", zeit=None)
    assert pfade == ["neu-eingereicht/"] and sitz is None


def test_seo_schreibt_seiten_und_sitemap(tmp_path, monkeypatch):
    """seo.write ruft aktuellseiten.write auf; beide Seiten stehen in der Sitemap."""
    monkeypatch.setattr(config, "THEMENSEITEN_FREIGEGEBEN", ())
    monkeypatch.setitem(config.ZUSATZTHEMEN, "themenseiten", False)
    site = _site(tmp_path)
    seo.write(site, "https://example.invalid/")
    karte = (site / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://example.invalid/neu-eingereicht/</loc>" in karte
    assert "<loc>https://example.invalid/naechste-sitzungen/</loc>" in karte
    assert '<link rel="canonical" href="https://example.invalid/naechste-sitzungen/">' in \
        (site / "naechste-sitzungen" / "index.html").read_text(encoding="utf-8")
