"""Einmalige Probe der Weboberfläche des Ratsinformationssystems (pipeline/risprobe.py, Entscheidung des Auftraggebers
04.12.2026 (1)): höchstens zwei Anfragen insgesamt (robots.txt, dann getfile.asp), nur mit beiden Freigaben, im
Zeitfenster, einmal über alle Läufe, Weiterleitungen nicht verfolgt, Ergebnis im Zustand und als eine Zeile im Log ohne
Nummern. Anfragen nur an den lokalen Testserver (conftest.py, `oparl`), der wie die Stadt behandelt wird (nicht lokal:
Zeitfenster, Pausen, Kontakt); alle Einträge, Nummern und Dateien sind erfunden."""
import json
import re
import types
from datetime import datetime, timedelta, timezone

import pytest

from pipeline import abruf, config, dokumente, risprobe, sessionnet

# Nacht im Zeitfenster: 04.12.2026, 23:30 Uhr Ortszeit (22:30 UTC)
NACHT = datetime(2026, 12, 4, 22, 30, tzinfo=timezone.utc)
ERLAUBT = (200, {"Content-Type": "text/plain; charset=utf-8"}, b"User-agent: *\nDisallow: /intern/\n")
GETFILE = ("/getfile.asp", {"id": "9001", "type": "do"})


def _eintrag(i, nummer, zeit, status="http_404"):
    """Erfundener Eintrag im Zustand der Dokumente (Form wie dokumente.FELDER)."""
    b = "https://oparl.example.invalid/bodies/test"
    return {"file": f"{b}/files/{i}", "paper": f"{b}/papers/{i}", "quelle": "auxiliaryFile", "sha256": "",
            "groesse": None, "zeit": zeit, "kennung": "", "trefferart": "", "status": status, "fehlerart": "",
            "fehlversuche": 0, "modified": "2026-11-20T10:00:00+01:00", "size": 1000,
            "accessUrl": f"{b}/downloadfiles/a/{nummer}.pdf", "downloadUrl": f"{b}/downloadfiles/{nummer}.pdf"}


# die erste Datei nach Zeit mit http_404 ist 0009001 (die mit „ok“ davor zählt nicht, die spätere auch nicht)
EINTRAEGE = [_eintrag(1, "0009005", "2026-12-02T22:40:00+00:00", status="ok_ohne"),
             _eintrag(2, "0009003", "2026-12-03T22:41:00+00:00"),
             _eintrag(3, "0009001", "2026-12-02T22:41:00+00:00")]


def _vorbereiten(oparl, monkeypatch, robots=ERLAUBT, datei=None, start=NACHT, informiert="ja", probe="ja",
                 eintraege=True):
    """Testserver als Weboberfläche (config.RIS_BASIS) wie die Stadt behandeln (nicht lokal), Scheinuhr, Freigaben;
    robots.txt und getfile.asp als Antworten des Testservers (Bytes oder (Status, Kopf, Bytes)); Einträge der Dokumente.
    Der Mindestabstand ist 0, damit die Tests kurz bleiben."""
    monkeypatch.setattr(config, "RIS_BASIS", oparl.b)
    for name, wert in (("RATSATLAS_STADT_INFORMIERT", informiert), ("RATSATLAS_RIS_PROBE", probe)):
        if wert is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, wert)
    uhr = types.SimpleNamespace(t=start)
    monkeypatch.setattr(abruf, "lokal", lambda url: False)
    monkeypatch.setattr(abruf, "MINDESTABSTAND", 0.0)
    monkeypatch.setattr(abruf, "_OEFFNER", abruf.oeffner({}))
    monkeypatch.setattr(abruf, "uhr", lambda: uhr.t)
    monkeypatch.setattr(config, "KONTAKT", "kontakt@example.invalid")
    if robots is not None:
        oparl.dateien["/robots.txt"] = robots
    oparl.dateien["/getfile.asp"] = dokumente._probedatei() if datei is None else datei
    if eintraege:
        for e in EINTRAEGE:
            if e["status"] == "ok_ohne":   # ein gelesener Eintrag (Status ok mit Kennung)
                e = {**e, "status": "ok", "trefferart": "kennung", "kennung": "VI/61"}
            dokumente._anhaengen(e)
    return uhr


def _anfragen(oparl):
    return [(p, q) for p, q, _ in oparl.anfragen]


def _zustand():
    return json.loads(config.ZUSTAND.read_text(encoding="utf-8")) if config.ZUSTAND.exists() else {}


def _logzeile(ausgabe):
    zeilen = [z for z in ausgabe.splitlines() if z.startswith("RIS-Probe: ")]
    assert len(zeilen) == 1, ausgabe
    return zeilen[0]


def _ohne_nummern(text):
    """Ohne Nummer der Datei (auch mit führenden Nullen) und ohne Adresse des Testservers."""
    return not re.search(r"9001|9003|127\.0\.0\.1", text)


def test_robots_erlaubt_zwei_anfragen(oparl, monkeypatch, capsys):
    """robots.txt erlaubt /getfile.asp: genau zwei Anfragen, die zweite an getfile.asp mit der Nummer der ersten Datei
    mit http_404 nach Zeit (ohne führende Nullen), beide mit dem User-Agent des Abrufs. Ergebnis im Zustand (HTTP-Code,
    Medientyp, PDF, Kopf erkannt, Formen der Adressen ohne Nummern) und als eine Zeile im Log ohne Nummern; die
    Einträge der Dokumente bleiben unverändert."""
    _vorbereiten(oparl, monkeypatch)
    vorher = config.DOKUMENTE.read_bytes()
    risprobe.schritt()
    assert _anfragen(oparl) == [("/robots.txt", {}), GETFILE]
    assert {ua for _, _, ua in oparl.anfragen} == {config.USER_AGENT}
    assert config.DOKUMENTE.read_bytes() == vorher
    z = _zustand()
    assert "letzter_abbruch" not in z and "sperre_verdacht" not in z
    p = z["ris_probe"]
    assert (p["ergebnis"], p["anfragen"], p["selbsttest"]) == ("fertig", 2, True)
    assert p["robots"] == {"http": 200, "ua_erlaubt": True, "stern_erlaubt": True, "crawl_delay": None,
                           "ergebnis": "erlaubt"}
    assert p["datei"] == {"http": 200, "ergebnis": "ok", "content_type": "application/pdf", "pdf": True, "status": "ok",
                          "trefferart": "kennung", "kopf_erkannt": True}
    assert p["form_robots"] == "http://N.N.N.N:N/robots.txt"
    assert p["form_datei"] == "http://N.N.N.N:N/getfile.asp?id&type"
    assert p["form_downloadUrl"] == "https://oparl.example.invalid/bodies/test/downloadfiles/N.pdf"
    aus = capsys.readouterr()
    zeile = _logzeile(aus.out)
    assert zeile == ("RIS-Probe: 2 Anfrage(n), Ergebnis fertig; robots.txt HTTP 200, erlaubt (/getfile.asp für den "
                     "User-Agent erlaubt, für * erlaubt); getfile.asp HTTP 200, ok, Content-Type application/pdf, PDF ja, "
                     "Kopf erkannt (Status ok, Trefferart kennung); Form robots.txt http://N.N.N.N:N/robots.txt, "
                     "getfile.asp http://N.N.N.N:N/getfile.asp?id&type, downloadUrl "
                     "https://oparl.example.invalid/bodies/test/downloadfiles/N.pdf")
    assert _ohne_nummern(aus.out + aus.err) and not re.search(r"\d", zeile.split("; Form ", 1)[1])
    assert json.dumps(p).find("9001") < 0


@pytest.mark.parametrize("text, ergebnis, ua, stern", [
    ("User-agent: *\nDisallow: /getfile.asp\n", "gesperrt", False, False),
    ("User-agent: *\nDisallow: /getfile.asp?\n", "gesperrt", False, False),     # nur mit Query gesperrt
    ("User-agent: ratsatlas-koeln\nDisallow: /\n", "gesperrt", False, True),    # nur für unseren User-Agent
    ("User-agent: ratsatlas-koeln\nAllow: /\n\nUser-agent: *\nDisallow: /getfile.asp\n", "gesperrt", True, False),
    ("User-agent: *\nDisallow: /intern/\nCrawl-delay: 60\n", "crawl_delay", True, True),
])
def test_robots_sperrt_eine_anfrage(oparl, monkeypatch, capsys, text, ergebnis, ua, stern):
    """robots.txt sperrt /getfile.asp für unseren User-Agent oder für * (bloß oder mit der Query der Probe) oder
    verlangt einen längeren Abstand als den des Abrufs: keine zweite Anfrage, kein Abbruch im Zustand."""
    _vorbereiten(oparl, monkeypatch, robots=(200, {"Content-Type": "text/plain"}, text.encode()))
    risprobe.schritt()
    assert _anfragen(oparl) == [("/robots.txt", {})]
    z = _zustand()
    p = z["ris_probe"]
    assert (p["ergebnis"], p["anfragen"], p["datei"]) == ("ohne_zweite_anfrage", 1, None)
    assert (p["robots"]["ergebnis"], p["robots"]["ua_erlaubt"], p["robots"]["stern_erlaubt"]) == (ergebnis, ua, stern)
    assert "letzter_abbruch" not in z
    zeile = _logzeile(capsys.readouterr().out)
    assert f"robots.txt HTTP 200, {ergebnis}" in zeile and "getfile.asp nicht angefragt" in zeile


def test_robots_fehlt_zwei_anfragen(oparl, monkeypatch):
    """robots.txt antwortet mit HTTP 404: keine Regeln, die zweite Anfrage folgt."""
    _vorbereiten(oparl, monkeypatch, robots=None)
    risprobe.schritt()
    assert _anfragen(oparl) == [("/robots.txt", {}), GETFILE]
    p = _zustand()["ris_probe"]
    assert p["robots"] == {"http": 404, "ergebnis": "fehlt"} and p["datei"]["kopf_erkannt"] is True
    assert "letzter_abbruch" not in _zustand()


@pytest.mark.parametrize("antwort, http, ergebnis, abbruch", [
    ((403, {}, b""), 403, "http", True),
    ((500, {}, b""), 500, "aufgegeben", True),          # genau ein Versuch, keine Wiederholung
    ((410, {}, b""), 410, "http", False),
    ((204, {}, b""), 204, "anderer_status", False),
    ((301, {"Location": "/start/9001"}, b""), 301, "weiterleitung", False),
])
def test_robots_anders_als_200_oder_404_keine_zweite_anfrage(oparl, monkeypatch, capsys, antwort, http, ergebnis,
                                                            abbruch):
    """Jede andere Antwort auf robots.txt (Code, Weiterleitung, Fehler des Servers): keine zweite Anfrage und keine
    Wiederholung. Seit 07.12.2026 (1) ist jeder Abbruch nur ein Ergebnis der Probe: kein letzter_abbruch, keine Nacht
    mit möglicher Sperre im gemeinsamen Zustand; 401/403/429 und „aufgegeben“ nach 5xx zusätzlich als Warnung."""
    _vorbereiten(oparl, monkeypatch, robots=antwort)
    risprobe.schritt()
    assert _anfragen(oparl) == [("/robots.txt", {})]
    z = _zustand()
    p = z["ris_probe"]
    assert (p["robots"]["http"], p["robots"]["ergebnis"], p["datei"], p["anfragen"]) == (http, ergebnis, None, 1)
    assert set(z) == {"ris_probe"} and p["zaehlt_fuer_sperre"] is False
    if ergebnis == "weiterleitung":
        assert p["robots"]["form_ziel"] == "http://N.N.N.N:N/start/N"
    aus = capsys.readouterr()
    assert _ohne_nummern(aus.out + aus.err)
    warnung = "nur Ergebnis der Probe, zählt nicht für die Sperre des Abrufs"
    assert (f"RIS-Probe: Abbruch {ergebnis} bei Anfrage 1" in aus.err and warnung in aus.err) == abbruch


def test_zweiter_lauf_keine_anfrage(oparl, monkeypatch, capsys):
    """Nach der Probe fragt kein weiterer Lauf an, auch nicht in einer späteren Nacht; ebenso nach einem Absturz mit dem
    vor dem Senden vermerkten Eintrag („gesendet“)."""
    uhr = _vorbereiten(oparl, monkeypatch)
    risprobe.schritt()
    assert len(oparl.anfragen) == 2
    eintrag = _zustand()["ris_probe"]
    for t in (NACHT + timedelta(minutes=10), NACHT + timedelta(days=1), NACHT + timedelta(days=30)):
        uhr.t = t
        oparl.anfragen.clear()
        capsys.readouterr()
        risprobe.schritt()
        assert oparl.anfragen == [] and _zustand()["ris_probe"] == eintrag
        assert "RIS-Probe übersprungen (schon erfolgt" in capsys.readouterr().out
    sessionnet._zustand_setzen("ris_probe", {"zeit": NACHT.isoformat(), "ergebnis": "gesendet", "anfragen": 0})
    risprobe.schritt()
    assert oparl.anfragen == []


@pytest.mark.parametrize("informiert, probe", [("ja", None), ("ja", ""), ("ja", "nein"), ("ja", "Ja"), (None, "ja"),
                                               ("", "ja"), ("nein", "ja")])
def test_ohne_beide_freigaben_keine_anfrage_und_nichts_geschrieben(oparl, monkeypatch, capsys, informiert, probe):
    """Ohne RATSATLAS_RIS_PROBE=ja oder ohne RATSATLAS_STADT_INFORMIERT=ja: keine Anfrage, kein Zustand."""
    _vorbereiten(oparl, monkeypatch, informiert=informiert, probe=probe)
    risprobe.schritt()
    assert oparl.anfragen == [] and not config.ZUSTAND.exists()
    assert capsys.readouterr().out.startswith("RIS-Probe: abgeschaltet")


@pytest.mark.parametrize("start", [
    datetime(2026, 12, 4, 13, 0, tzinfo=timezone.utc),     # 14:00 Uhr Ortszeit
    datetime(2026, 12, 4, 21, 59, tzinfo=timezone.utc),    # 22:59 Uhr, kurz vor dem Fenster
    datetime(2026, 12, 4, 23, 55, tzinfo=timezone.utc),    # 0:55 Uhr: weniger als 10 Minuten bis zum Ende
])
def test_ausserhalb_des_zeitfensters_keine_anfrage(oparl, monkeypatch, capsys, start):
    """Außerhalb des Zeitfensters 23–1 Uhr oder mit weniger als zehn Minuten bis zu seinem Ende: keine Anfrage und kein
    Eintrag (in einer späteren Nacht ist die Probe dann möglich)."""
    _vorbereiten(oparl, monkeypatch, start=start)
    risprobe.schritt()
    assert oparl.anfragen == [] and "ris_probe" not in _zustand()
    assert "außerhalb des Zeitfensters" in capsys.readouterr().out


def test_weiterleitung_wird_nicht_verfolgt(oparl, monkeypatch, capsys):
    """Antwortet getfile.asp mit einer Weiterleitung, folgt keine Anfrage an das Ziel; vermerkt werden Code und Form des
    Ziels ohne Nummern, nur als Ergebnis (kein letzter_abbruch, keine Nacht mit möglicher Sperre)."""
    _vorbereiten(oparl, monkeypatch, datei=(302, {"Location": "/anmeldung/9001?id=9001"}, b""))
    oparl.dateien["/anmeldung/9001"] = dokumente._probedatei()
    risprobe.schritt()
    assert _anfragen(oparl) == [("/robots.txt", {}), GETFILE]
    z = _zustand()
    d = z["ris_probe"]["datei"]
    assert (d["http"], d["ergebnis"], d["form_ziel"], d["pdf"], d["kopf_erkannt"]) == \
        (302, "weiterleitung", "http://N.N.N.N:N/anmeldung/N?id", None, None)
    assert "letzter_abbruch" not in z and "sperre_verdacht" not in z
    aus = capsys.readouterr()
    zeile = _logzeile(aus.out)
    assert "getfile.asp HTTP 302, weiterleitung nach http://N.N.N.N:N/anmeldung/N?id" in zeile
    assert _ohne_nummern(aus.out + aus.err)


@pytest.mark.parametrize("antwort, http, ergebnis, typ, pdf, abbruch", [
    ((200, {"Content-Type": "text/html; charset=utf-8"}, b"<html>[Testdaten]</html>"), 200, "ok", "text/html", False,
     False),
    ((200, {"Content-Type": None}, dokumente._probedatei()), 200, "ok", "(fehlt)", True, False),
    ((404, {}, b""), 404, "http", "", None, False),
    ((403, {}, b""), 403, "http", "", None, True),
])
def test_ergebnis_der_datei(oparl, monkeypatch, capsys, antwort, http, ergebnis, typ, pdf, abbruch):
    """HTML statt PDF: vermerkt als „PDF nein“, Kopf nicht geprüft; ohne Content-Type „(fehlt)“; 404 und 403 nur ein
    Ergebnis der Probe (Entscheidung 07.12.2026 (1)), 403 zusätzlich als Warnung."""
    _vorbereiten(oparl, monkeypatch, datei=antwort)
    risprobe.schritt()
    assert _anfragen(oparl) == [("/robots.txt", {}), GETFILE]
    z = _zustand()
    d = z["ris_probe"]["datei"]
    assert (d["http"], d["ergebnis"], d["content_type"], d["pdf"]) == (http, ergebnis, typ, pdf)
    assert d["kopf_erkannt"] is (True if pdf else None)
    assert set(z) == {"ris_probe"}
    aus = capsys.readouterr()
    assert _ohne_nummern(aus.out + aus.err)
    assert ("zählt nicht für die Sperre des Abrufs" in aus.err) == abbruch


def test_datei_zu_gross_nur_ergebnis(oparl, monkeypatch):
    """Größengrenze wie im Dokumentschritt (dokumente.MAX_BYTES): darüber nicht weiter gelesen, nur ein Ergebnis."""
    _vorbereiten(oparl, monkeypatch)
    monkeypatch.setattr(dokumente, "MAX_BYTES", 100)
    risprobe.schritt()
    z = _zustand()
    assert z["ris_probe"]["datei"]["ergebnis"] == "zu_gross" and "letzter_abbruch" not in z


@pytest.mark.parametrize("zustand", [
    {"letzter_abbruch": {"zuletzt": (NACHT - timedelta(hours=1)).isoformat(), "art": "sperre", "code": None,
                         "meldung": "[Testdaten]"}},
    {"nicht_vor": (NACHT + timedelta(days=2)).isoformat()},
    {"dokumente": {"verdacht": {"naechte": 3, "zuletzt": (NACHT - timedelta(days=1)).isoformat()}}},
])
def test_pausen_wie_abruf_und_dokumente(oparl, monkeypatch, zustand):
    """12-Stunden-Regel nach einem Abbruch, Retry-After und die Pause der Dokumente nach drei Nächten mit möglicher
    Sperre: keine Anfrage, kein Eintrag (die Probe bleibt für eine spätere Nacht)."""
    _vorbereiten(oparl, monkeypatch)
    sessionnet._zustand_aendern(**zustand)
    risprobe.schritt()
    assert oparl.anfragen == [] and "ris_probe" not in _zustand()


def test_ohne_datei_mit_http_404_keine_anfrage(oparl, monkeypatch, capsys):
    """Ohne Eintrag mit Status http_404 und lesbarer Nummer in der downloadUrl: keine Anfrage, kein Eintrag."""
    _vorbereiten(oparl, monkeypatch, eintraege=False)
    dokumente._anhaengen({**_eintrag(7, "kein-name", "2026-12-02T22:41:00+00:00")})
    risprobe.schritt()
    assert oparl.anfragen == [] and "ris_probe" not in _zustand()
    assert "keine Datei mit Status http_404" in capsys.readouterr().out


def test_ohne_kontakt_keine_anfrage(oparl, monkeypatch):
    """Ohne Kontakt im User-Agent (Pflicht): Einstellungsfehler vor der ersten Anfrage, kein Eintrag."""
    _vorbereiten(oparl, monkeypatch)
    monkeypatch.setattr(config, "KONTAKT", "")
    with pytest.raises(ValueError, match="RATSATLAS_KONTAKT"):
        risprobe.schritt()
    assert oparl.anfragen == [] and "ris_probe" not in _zustand()


def test_programmfehler_vermerkt_und_kein_zweiter_versuch(oparl, monkeypatch):
    """Scheitert die Probe nach dem Vermerk an einem Programmfehler, steht er im Eintrag, der Fehler wird weitergereicht,
    und ein weiterer Lauf fragt nicht an."""
    _vorbereiten(oparl, monkeypatch)

    def kaputt(daten):
        raise RuntimeError("[Testdaten]")
    monkeypatch.setattr(dokumente, "pruefen", kaputt)
    monkeypatch.setattr(dokumente, "selbsttest", lambda: True)
    with pytest.raises(RuntimeError):
        risprobe.schritt()
    p = _zustand()["ris_probe"]
    assert (p["ergebnis"], p["anfragen"]) == ("programmfehler: RuntimeError", 2)
    oparl.anfragen.clear()
    risprobe.schritt()
    assert oparl.anfragen == []


@pytest.mark.parametrize("url, nummer", [
    ("https://h.example.invalid/oparl/bodies/b/downloadfiles/0009001.pdf", "9001"),
    ("https://h.example.invalid/downloadfiles/12.PDF", "12"),
    ("https://h.example.invalid/downloadfiles/9001.pdf?x=1", "9001"),
    ("https://h.example.invalid/downloadfiles/a/77.pdf", "77"),
    ("https://h.example.invalid/downloadfiles/0000.pdf", None),
    ("https://h.example.invalid/downloadfiles/x9001.pdf", None),
    ("https://h.example.invalid/downloadfiles/9001", None),
    ("https://h.example.invalid/downloadfiles/1234567890123.pdf", None),
    (None, None),
])
def test_nummer_aus_der_downloadurl(url, nummer):
    assert risprobe.nummer(url) == nummer


def test_kandidat_erste_datei_mit_http_404_nach_zeit():
    eintraege = {e["file"]: e for e in EINTRAEGE}
    e, n = risprobe.kandidat(eintraege)
    assert n == "9001" and e["file"].endswith("/files/3")
    assert risprobe.kandidat({}) is None


# --- Entscheidung 07.12.2026 (1), Antwort A: Abbrüche der Probe zählen nicht für die Sperre des Abrufs; einmalige
# Berichtigung des nach der früheren Regel gezählten Vermerks (risprobe.sperre_berichtigen). Alle Zustände erfunden.

def _alter_vermerk(naechte, probe_zeit, verdacht_zeit, teil="robots", art="sperre", code=None, **probe):
    """Zustand wie nach der früheren Regel: Eintrag ris_probe ohne `zaehlt_fuer_sperre` mit einem Abbruch (Art, Code)
    und, wenn `naechte`, `sperre_verdacht` mit einem späteren echten Vermerk des Abrufs."""
    eintrag = {"zeit": probe_zeit.isoformat(timespec="seconds"), "ergebnis": "ohne_zweite_anfrage", "anfragen": 1,
               "selbsttest": True, "robots": None, "datei": None, **probe}
    eintrag[teil] = {"http": code, "ergebnis": art}
    werte = {"ris_probe": eintrag}
    if naechte:
        werte["sperre_verdacht"] = {"naechte": naechte, "zuletzt": verdacht_zeit.isoformat(timespec="seconds"),
                                    "art": "http", "code": 401, "meldung": "[Testdaten] HTTP 401"}
    sessionnet._zustand_aendern(**werte)


@pytest.mark.parametrize("antwort", [
    (401, {}, b""),
    (403, {}, b""),
    (429, {"Retry-After": "86400"}, b""),
    (503, {}, b""),
])
def test_probe_abbruch_erhoeht_die_sperrzaehlung_nicht(oparl, monkeypatch, capsys, antwort):
    """Ein Abbruch der Probe mit möglicher Sperre (401/403, 429 mit Retry-After, aufgegeben nach 5xx) lässt den
    gemeinsamen Zustand unberührt: `sperre_verdacht` bleibt bei 1, kein `letzter_abbruch`, kein `nicht_vor`. Das
    Ergebnis steht nur in ris_probe (Art und Code) und als Warnung im Log."""
    _vorbereiten(oparl, monkeypatch, robots=antwort)
    verdacht = {"naechte": 1, "zuletzt": (NACHT - timedelta(days=1)).isoformat(), "art": "http", "code": 401,
                "meldung": "[Testdaten]"}
    sessionnet._zustand_setzen("sperre_verdacht", verdacht)
    risprobe.schritt()
    z = _zustand()
    assert set(z) == {"sperre_verdacht", "ris_probe"} and z["sperre_verdacht"] == verdacht
    p = z["ris_probe"]
    assert p["robots"]["http"] == antwort[0] and p["robots"]["ergebnis"] in ("http", "aufgegeben")
    assert p["zaehlt_fuer_sperre"] is False and "sperre_berichtigt" not in p
    assert "nur Ergebnis der Probe, zählt nicht für die Sperre des Abrufs" in capsys.readouterr().err
    # die eigene Probe der neuen Regel wird nie „berichtigt“
    assert risprobe.sperre_berichtigen() == z and _zustand() == z


def test_berichtigung_genau_einmal(oparl, capsys):
    """2 → 1 mit Merker und Logzeile nur mit Zahlen; `zuletzt`, `art`, `code` und `meldung` des echten Vermerks
    bleiben. Ein zweiter Aufruf ändert nichts (bleibt 1)."""
    _alter_vermerk(2, NACHT, NACHT + timedelta(days=2))
    vorher = _zustand()["sperre_verdacht"]
    z = risprobe.sperre_berichtigen()
    assert z == _zustand() and z["sperre_verdacht"] == {**vorher, "naechte": 1}
    merker = z["ris_probe"]["sperre_berichtigt"]
    assert sessionnet._zeit(merker) is not None
    assert capsys.readouterr().out.strip() == ("Sperrzählung berichtigt: Vermerk der RIS-Probe vom 2026-12-04 "
                                               "zurückgenommen, jetzt 1 von 3")
    roh = config.ZUSTAND.read_bytes()
    assert risprobe.sperre_berichtigen() == z
    assert config.ZUSTAND.read_bytes() == roh and capsys.readouterr().out == ""


@pytest.mark.parametrize("teil, art, code", [("robots", "sperre", None), ("robots", "http", 403),
                                             ("datei", "http", 401), ("datei", "aufgegeben", 503)])
def test_berichtigung_eins_auf_null_entfernt_den_schluessel(oparl, capsys, teil, art, code):
    """1 → 0: `sperre_verdacht` entfällt; der Merker steht in ris_probe. Gilt für robots.txt und getfile.asp."""
    _alter_vermerk(1, NACHT, NACHT, teil=teil, art=art, code=code)
    z = risprobe.sperre_berichtigen()
    assert "sperre_verdacht" not in z and "sperre_verdacht" not in _zustand()
    assert "sperre_berichtigt" in z["ris_probe"]
    assert capsys.readouterr().out.strip().endswith("zurückgenommen, jetzt 0 von 3")


@pytest.mark.parametrize("teil, art, code, extra", [
    ("robots", "fehlt", 404, {}),                       # robots.txt fehlt: kein Abbruch
    ("robots", "erlaubt", 200, {}),
    ("robots", "gesperrt", 200, {}),
    ("robots", "weiterleitung", 301, {}),               # nach der früheren Regel nur ein Ergebnis
    ("robots", "http", 410, {}),
    ("datei", "http", 404, {}),
    ("datei", "zu_gross", 200, {}),
    ("datei", "ok", 200, {}),
    ("robots", "sperre", None, {"zaehlt_fuer_sperre": False}),             # Probe nach der neuen Regel
    ("robots", "sperre", None, {"sperre_berichtigt": "2026-12-07T22:10:00+00:00"}),   # schon berichtigt
])
def test_ohne_gezaehlten_abbruch_der_probe_keine_aenderung(oparl, capsys, teil, art, code, extra):
    """Ohne einen nach der früheren Regel gezählten Abbruch in ris_probe (oder schon berichtigt): nichts geschrieben."""
    _alter_vermerk(2, NACHT, NACHT + timedelta(days=2), teil=teil, art=art, code=code, **extra)
    roh = config.ZUSTAND.read_bytes()
    z = risprobe.sperre_berichtigen()
    assert config.ZUSTAND.read_bytes() == roh and z["sperre_verdacht"]["naechte"] == 2
    assert capsys.readouterr().out == ""


def test_ohne_ris_probe_keine_aenderung(oparl, capsys):
    """Testdaten und frische Installation: ohne Eintrag ris_probe keine Änderung, auch ohne Zustandsdatei."""
    assert risprobe.sperre_berichtigen() == {} and not config.ZUSTAND.exists()
    sessionnet._zustand_setzen("sperre_verdacht", {"naechte": 2, "zuletzt": NACHT.isoformat(), "art": "sperre",
                                                   "code": None, "meldung": "[Testdaten]"})
    roh = config.ZUSTAND.read_bytes()
    risprobe.sperre_berichtigen()
    assert config.ZUSTAND.read_bytes() == roh and capsys.readouterr().out == ""


def test_berichtigung_nach_zurueckgesetzter_zaehlung_nur_merker(oparl, capsys):
    """Setzte ein vollständiger Abruf nach der Probe die Zählung zurück (`abruf_ok` in STAND.json nach ris_probe.zeit),
    enthält sie den Vermerk der Probe nicht mehr: Zahl unverändert, nur der Merker (wirkt dann nie mehr)."""
    _alter_vermerk(2, NACHT, NACHT + timedelta(days=3))
    sessionnet._stand_setzen(abruf_ok=(NACHT + timedelta(days=1)).isoformat(timespec="seconds"))
    z = risprobe.sperre_berichtigen()
    assert z["sperre_verdacht"]["naechte"] == 2 and "sperre_berichtigt" in z["ris_probe"]
    assert "unverändert 2 von 3" in capsys.readouterr().out
    roh = config.ZUSTAND.read_bytes()
    risprobe.sperre_berichtigen()
    assert config.ZUSTAND.read_bytes() == roh


def test_berichtigung_vor_der_pausenpruefung_des_abrufs(oparl, monkeypatch, capsys):
    """Szenario der Nächte zum 5. und 7.12.2026: Zustand mit 2 Nächten, eine davon der Vermerk der Probe; in dieser
    Nacht endet der Abruf erneut mit HTTP 401. Danach 2 von 3 (nicht 3) und keine Pause; die Berichtigung sendet keine
    Anfrage."""
    jetzt = datetime.now(timezone.utc)
    _alter_vermerk(2, jetzt - timedelta(days=3), jetzt - timedelta(hours=20))

    def abgelehnt(url, pausen=None):
        raise abruf.Abbruch(f"HTTP 401: {url}", "http", code=401)
    monkeypatch.setattr(abruf, "get_json", abgelehnt)
    sessionnet.fetch_all()
    z = _zustand()
    assert z["sperre_verdacht"]["naechte"] == 2 and z["sperre_verdacht"]["code"] == 401
    assert "sperre_berichtigt" in z["ris_probe"]
    assert sessionnet._pause_grund(z, True) is None
    aus = capsys.readouterr()
    assert "Sperrzählung berichtigt: Vermerk der RIS-Probe vom" in aus.out and "jetzt 1 von 3" in aus.out
    assert "Nacht mit möglicher Sperre (2. ohne vollständigen Lauf" in aus.err
    assert oparl.anfragen == []


def test_berichtigung_hebt_die_pause_vor_dem_abruf_auf(oparl):
    """Drei Nächte, eine davon der Vermerk der Probe: ohne Berichtigung pausierte der Abruf sieben Tage; mit ihr läuft er
    (lokaler Testserver), und der vollständige Lauf setzt die Zählung zurück."""
    jetzt = datetime.now(timezone.utc)
    _alter_vermerk(3, jetzt - timedelta(days=3), jetzt - timedelta(hours=20))
    assert sessionnet._pause_grund(_zustand(), True)   # ohne Berichtigung: pausiert
    sessionnet.fetch_all()
    assert oparl.anfragen
    stand = json.loads(config.STAND.read_text())
    assert "abruf_uebersprungen" not in stand and "abruf_ok" in stand
    z = _zustand()
    assert "sperre_verdacht" not in z and "sperre_berichtigt" in z["ris_probe"]
