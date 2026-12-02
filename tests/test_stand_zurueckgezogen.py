"""Entscheidung 02.12.2026 (2) (Antwort vom selben Tag: „A: eigener Stand“): Stand „zurückgezogen“, wenn das Ergebnis,
das zuletzt zählt, ein Rückzug in einer entscheidenden Beratung ist; „zurückgestellt“ schließt nicht ab (wie eine
Schleife). Nur erfundene Einträge und Testdaten."""
import json
import re
import sqlite3
from pathlib import Path

from pipeline import check, glossar, process, prozessbild, publish

ROOT = Path(__file__).resolve().parents[1]
RUECKZUG, ZURUECKGESTELLT = "endgültig zurückgezogen", "zurückgestellt"
BESCHLOSSEN, GEAENDERT, VERTAGT, KENNTNIS = "ungeändert beschlossen", "geändert beschlossen", "vertagt", "Kenntnis genommen"
T1, T2, T3 = "2026-09-08T15:00:00Z", "2026-09-15T15:00:00Z", "2026-10-06T15:00:00Z"


def e(start, result, authoritative=True, gremium="Rat"):
    return {"gremium": gremium, "role": "Entscheidung" if authoritative else "Beratung",
            "authoritative": authoritative, "start_date": start, "result": result}


def stand(*eintraege):
    return process.stand({"process": list(eintraege)})


def weg(*eintraege, kennungen=None):
    """Stand wie export._paper_detail und Ende wie export._paths (je Eintrag eine eigene Kennung, wenn nicht
    angegeben)."""
    s = list(eintraege)
    k = kennungen or [f"k{i}" for i in range(len(s))]
    zaehlt = set(process.zaehlende(k, [process.local_day(x["start_date"]) for x in s]).values())
    st = process.stand({"process": [x for i, x in enumerate(s) if i in zaehlt]})
    return (st,) + process.path_key({"process": s, "stand": st}, k)[1:]


def test_rueckzug_als_letztes_ergebnis_ist_stand_zurueckgezogen():
    assert "zurückgezogen" in process.STAENDE and process.STAENDE.index("zurückgezogen") == 1
    assert stand(e(T1, RUECKZUG)) == "zurückgezogen"
    assert stand(e(T1, BESCHLOSSEN, False, "Bezirksvertretung"), e(T2, RUECKZUG)) == "zurückgezogen"
    # ein früherer Beschluss (andere Kennung), danach der Rückzug: das Ergebnis, das zuletzt zählt, ist der Rückzug
    assert stand(e(T1, BESCHLOSSEN), e(T2, RUECKZUG)) == "zurückgezogen"
    # Einträge ohne Ergebnis nach dem Rückzug (etwa ein späterer Termin, der nicht mehr stattfindet) ändern nichts
    assert stand(e(T1, RUECKZUG), e(None, None)) == stand(e(T1, RUECKZUG), e("2026-12-10T15:00:00Z", None)) \
        == "zurückgezogen"
    # nur die Ergebniswerte zählen; jede Form mit „zurückgezogen“
    assert stand(e(T1, "zurückgezogen")) == "zurückgezogen"
    # ein Rückzug in einer nicht entscheidenden Beratung ist kein Stand und entscheidet nicht
    assert stand(e(T1, RUECKZUG, False, "Bezirksvertretung")) == "beraten, ohne Entscheidung"
    assert not process.entscheidet(e(T1, RUECKZUG)) and process.rueckzug(e(T1, RUECKZUG))
    assert process.is_final(RUECKZUG) and process.ist_rueckzug(RUECKZUG) and not process.ist_rueckzug(BESCHLOSSEN)


def test_rueckzug_danach_neue_beratung_ist_nicht_zurueckgezogen():
    assert stand(e(T1, RUECKZUG), e(T3, GEAENDERT)) == "entschieden"
    assert stand(e(T1, RUECKZUG), e(T3, VERTAGT)) == "in Beratung"
    assert stand(e(T1, RUECKZUG), e(T3, KENNTNIS, False, "Bezirksvertretung")) == "beraten, ohne Entscheidung"
    # nach dem Sitzungstag, nicht nach der Stelle in der Beratungsfolge
    assert stand(e(T3, RUECKZUG), e(T1, GEAENDERT)) == "zurückgezogen"
    assert stand(e(T3, GEAENDERT), e(T1, RUECKZUG)) == "entschieden"


def test_zurueckgestellt_ist_keine_entscheidung():
    assert not process.is_final(ZURUECKGESTELLT) and not process.entscheidet(e(T1, ZURUECKGESTELLT))
    assert stand(e(T1, ZURUECKGESTELLT)) == "in Beratung"
    assert stand(e(T1, BESCHLOSSEN, False, "Bezirksvertretung"), e(T2, ZURUECKGESTELLT)) == "in Beratung"
    assert stand(e(T1, ZURUECKGESTELLT), e(T3, BESCHLOSSEN)) == "entschieden"
    # Stand „entschieden“ entsteht nicht mehr durch „zurückgestellt“ (vorher abschließend)
    assert all(stand(*f) != "entschieden" for f in ([e(T1, ZURUECKGESTELLT)],
                                                     [e(T1, KENNTNIS, False), e(T2, ZURUECKGESTELLT)]))


def test_ende_des_weges_bei_rueckzug_und_zurueckgestellt():
    # Stand „zurückgezogen“: das Ende ist der Rückzug wörtlich, auch nach einem früheren Beschluss
    assert weg(e(T1, BESCHLOSSEN, False, "Bezirksvertretung"), e(T2, RUECKZUG)) == ("zurückgezogen", RUECKZUG,
                                                                                     "ergebnis")
    assert weg(e(T1, BESCHLOSSEN), e(T2, RUECKZUG)) == ("zurückgezogen", RUECKZUG, "ergebnis")
    # Rückzug, danach eine Entscheidung: das Ende ist die Entscheidung, auch wenn der Rückzug zuletzt in der Folge steht
    assert weg(e(T1, RUECKZUG), e(T3, GEAENDERT)) == ("entschieden", GEAENDERT, "ergebnis")
    assert weg(e(T3, GEAENDERT), e(T1, RUECKZUG)) == ("entschieden", GEAENDERT, "ergebnis")
    # Rückzug, danach vertagt (andere Kennung): kein Rückzug am Ende bei anderem Stand
    assert weg(e(T1, RUECKZUG), e(T3, VERTAGT)) == ("in Beratung", VERTAGT, "ergebnis")
    assert weg(e(T1, RUECKZUG), e(T3, KENNTNIS, False, "Bezirksvertretung")) == (
        "beraten, ohne Entscheidung", "beraten, ohne Entscheidung", "stand")
    # „zurückgestellt“ zuletzt neben einem Beschluss: das Ende ist der Beschluss wie bei „vertagt“
    assert weg(e(T1, BESCHLOSSEN), e(T3, ZURUECKGESTELLT)) == ("entschieden", BESCHLOSSEN, "ergebnis")
    assert weg(e(T1, BESCHLOSSEN, False, "Bezirksvertretung"), e(T3, ZURUECKGESTELLT)) == (
        "in Beratung", ZURUECKGESTELLT, "ergebnis")


def _vorlage(stand_, *stationen):
    p = {"paper_type": "Beschlussvorlage", "source_object": "https://example.invalid/oparl/papers/1",
         "reference": "9001/2026", "name": "[Testdaten] Umgestaltung des Probewegs", "date": "2026-09-01", "amt": "",
         "originators": [], "subordinated": [], "stand": stand_,
         "process": [{**s, "number": "1", "status": None, "cancelled": False} for s in stationen]}
    p["steps"] = [{k: v for k, v in s.items() if v not in (None, [], False)} for s in process.steps(p)]
    return p


def test_schritte_ohne_umsetzung_und_feed_mit_stand():
    p = _vorlage("zurückgezogen", e(T1, BESCHLOSSEN), e(T2, RUECKZUG))
    assert [s["typ"] for s in p["steps"]][-1] == "entscheidung" and "vollzug" not in {s["typ"] for s in p["steps"]}
    assert _vorlage("entschieden", e(T1, BESCHLOSSEN))["steps"][-1]["typ"] == "vollzug"
    q = _vorlage("in Beratung", e(T1, ZURUECKGESTELLT))
    assert [s.get("schleife") for s in q["steps"] if s["typ"] == "entscheidung"] == [True]
    # Feeds: Zusammenfassung der neuen Vorlage nennt den Stand; Ergebnisse wörtlich
    ereignisse = publish.events(p)
    assert ereignisse[0]["summary"].endswith("Stand: zurückgezogen")
    assert any(RUECKZUG in (x.get("title") or "") + (x.get("summary") or "") for x in ereignisse[1:])
    # Feed je Vorlage nur, wo sich noch etwas ändern kann: ein Rückzug zählt nicht als offen
    assert "zurückgezogen" not in publish.OPEN


def _gebiete(tmp_path, papers):
    d = tmp_path / "ortsteile"
    d.mkdir(parents=True)
    (d / "probe.json").write_text(json.dumps({"papers": papers}, ensure_ascii=False))
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE consultation (id TEXT, paper_id TEXT, position INTEGER)")
    for p in papers:
        for i, _ in enumerate(p["process"]):
            db.execute("INSERT INTO consultation VALUES (?, ?, ?)", (f"{p['source_object']}-{i}", p["source_object"], i))
    return db


def test_check_zaehlt_staende_und_prueft_rueckzug(tmp_path, capsys):
    gut = [dict(_vorlage("zurückgezogen", e(T1, BESCHLOSSEN, False), e(T2, RUECKZUG)), source_object="p/1"),
           dict(_vorlage("in Beratung", e(T1, ZURUECKGESTELLT)), source_object="p/2"),
           dict(_vorlage("entschieden", e(T1, RUECKZUG), e(T3, GEAENDERT)), source_object="p/3")]
    befunde, fehlend = check.staende(_gebiete(tmp_path / "a", gut), base=tmp_path / "a")
    out = capsys.readouterr().out
    assert befunde == [] and fehlend == []
    assert ("Vorlagen je Stand: entschieden 1, zurückgezogen 1, beraten, ohne Entscheidung 0, in Beratung 1, offen 0, "
            "ohne Beratungsfolge 0") in out
    assert "Ende des Weges (prozesse.json) bei Rückzug: 0 Vorlagen mit Stand „zurückgezogen“ ohne Rückzug am Ende, " \
           "0 Vorlagen mit Rückzug am Ende und anderem Stand" in out
    # Plausibilität: Stand „zurückgezogen“ ohne Rückzug, „entschieden“ nur durch „zurückgestellt“ oder Rückzug,
    # unbekannter Stand
    schlecht = [dict(_vorlage("zurückgezogen", e(T1, BESCHLOSSEN)), source_object="p/4"),
                dict(_vorlage("entschieden", e(T1, ZURUECKGESTELLT)), source_object="p/5"),
                dict(_vorlage("entschieden", e(T1, RUECKZUG)), source_object="p/6"),
                dict(_vorlage("erledigt", e(T1, BESCHLOSSEN)), source_object="p/7")]
    befunde, _ = check.staende(_gebiete(tmp_path / "b", schlecht), base=tmp_path / "b")
    out = capsys.readouterr().out
    assert befunde == ["Stand: Vorlagen mit einem Stand außerhalb von process.STAENDE: 1",
                       "Stand: Vorlagen mit Stand „zurückgezogen“ ohne Rückzug in einer entscheidenden Beratung: 1",
                       "Stand: Vorlagen mit Stand „entschieden“ ohne Beratung, die entscheidet (etwa nur Rückzug oder "
                       "„zurückgestellt“): 2"]
    assert ", unbekannt 1" in out and "1 Vorlagen mit Stand „zurückgezogen“ ohne Rückzug am Ende" in out
    # ohne Gebietsdateien nichts zu prüfen
    assert check.staende(sqlite3.connect(":memory:"), base=tmp_path / "leer") == ([], [])


def test_themenseiten_zeigen_zurueckgezogen():
    lg = prozessbild.legende()
    assert "zurückgezogen" in lg and 'stroke-dasharray="3 2"' in prozessbild._zeichen("zurueckgezogen")
    m = {"art": "punkt", "ziel": "punkt-1", "x": 10, "y": 10, "eintraege": [
        {"art": "zurueckgezogen", "nr": 1, "reference": "9001/2026", "name": "[Testdaten] Probe",
         "stand": "zurückgezogen", "gremium": "Rat", "date": "2026-10-06"}]}
    assert 'stroke-dasharray="3 2"' in prozessbild._marke(m, None) and "– zurückgezogen" in prozessbild._marke(m, None)
    balken = prozessbild.stand_balken({"straenge": [{"titel": "Probe", "vorlagen": [{"stand": "zurückgezogen"},
                                                                                     {"stand": "entschieden"}]}]})
    assert 'class="pb-seg pb-s5"' in balken and "zurückgezogen" in balken
    css = (ROOT / "site" / "page.css").read_text()
    assert ".pb-zurueckgezogen {" in css and ".pb-s5 {" in css
    # nur Tokens, die page.css selbst festlegt (die Themenseiten laden style.css nicht)
    tokens = set(re.findall(r"(--[\w-]+):", re.search(r":root \{([^}]*)\}", css).group(1)))
    for regel in re.findall(r"\.pb-(?:zurueckgezogen|s5) \{([^}]*)\}", css):
        assert set(re.findall(r"var\((--[\w-]+)\)", regel)) <= tokens, regel
    quelle = (ROOT / "pipeline" / "dossier.py").read_text()
    assert '"zurueckgezogen" if e["stand"] == "zurückgezogen"' in quelle


def test_glossar_seite_und_chat_kennen_jeden_stand():
    assert set(glossar.STAENDE) == set(process.STAENDE)
    assert "Stand der Vorlage „zurückgezogen“" in glossar.ERGEBNISSE["zurückgezogen"]
    assert RUECKZUG in glossar.ERGEBNISSE and ZURUECKGESTELLT in glossar.ERGEBNISSE
    html = (ROOT / "site" / "index.html").read_text()
    optionen = re.search(r'<select id="f-stand">(.*?)</select>', html, re.S).group(1)
    assert re.findall(r"<option>([^<]+)</option>", optionen) == list(process.STAENDE)
    erklaert = re.search(r"<h3>Was bedeutet der Stand\?</h3>\s*<dl>(.*?)</dl>", html, re.S).group(1)
    assert re.findall(r"<dt>([^<]+)</dt>", erklaert) == list(process.STAENDE)
    chat = (ROOT / "site" / "chat" / "tools.js").read_text()
    assert json.loads(re.search(r"const STAENDE = (\[.*?\]);", chat).group(1)) == list(process.STAENDE)


def test_testdaten_mit_rueckzug_und_zurueckgestellt():
    """tools/testdaten.py hängt Vorlagen mit Rückzug und „zurückgestellt“ an; ihr Stand nach process.stand (die
    Beratung im Rat ist entscheidend, jede Beratung eine eigene Kennung)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("testdaten", ROOT / "tools" / "testdaten.py")
    td = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(td)
    staende = []
    for ref, _, titel, folge, erwartet in td.RUECKZUG_VORLAGEN:
        eintraege = [e(f"{tag}T15:00:00Z", ergebnis, org == "rat") for org, tag, ergebnis in folge]
        assert stand(*eintraege) == erwartet, ref
        assert re.fullmatch(r"(AN/)?9\d{3}/2026", ref) and "{t}" in titel
        staende.append(erwartet)
    assert {"zurückgezogen", "in Beratung", "entschieden"} <= set(staende)
    assert any(ZURUECKGESTELLT in x for _, _, _, f, _ in td.RUECKZUG_VORLAGEN for _, _, x in f)


def test_mitwirken_zurueckgezogen_immer_abgeschlossen():
    """Antwort (3) A zur Entscheidung 02.12.2026 (2): site/mitwirken.js (kontext) wertet einen Vorgang mit Stand
    „zurückgezogen“ immer als abgeschlossen („erledigt“, nicht „beschlossen“), auch wenn danach noch ein Termin ohne
    Ergebnis eingetragen ist; mit anderem Stand öffnet ein solcher Termin den Vorgang wie bisher."""
    import shutil
    import subprocess

    import pytest
    node = shutil.which("node")
    if not node:
        pytest.skip("node fehlt")
    modul = (ROOT / "site" / "mitwirken.js").as_uri()
    schritte = [{"typ": "beratung", "label": "Bezirksvertretung 1 (Innenstadt)", "date": "2026-09-15",
                 "result": BESCHLOSSEN},
                {"typ": "entscheidung", "label": "Rat", "date": "2026-10-06", "result": RUECKZUG},
                {"typ": "entscheidung", "label": "Rat", "date": "2026-12-10"}]
    faelle = [{"stand": "zurückgezogen", "steps": schritte},
              {"stand": "zurückgezogen", "steps": schritte[:2]},
              {"stand": "entschieden", "steps": [{**schritte[1], "result": BESCHLOSSEN}, schritte[2]]}]
    code = (f"import {{ kontext }} from {json.dumps(modul)};\n"
            f"console.log(JSON.stringify({json.dumps(faelle, ensure_ascii=False)}"
            f".map((p) => {{ const k = kontext(p, '2026-12-02'); return [k.status, k.abschluss]; }})));")
    r = subprocess.run([node, "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [["abgeschlossen", "erledigt"], ["abgeschlossen", "erledigt"], ["offen", None]]


def test_glossar_zurueckgestellt_als_allgemeine_erklaerung():
    """Antwort (2) A zur Entscheidung 02.12.2026 (2): die Erklärung zu „zurückgestellt“ trägt die Fundstelle
    „allgemeine Erklärung“ wie Begriffe ohne Kölner Quelle (glossar.ALLGEMEIN), in glossar.json und auf begriffe/."""
    from pipeline import begriffsseite
    assert glossar.ERGEBNISSE_FUNDSTELLE == {ZURUECKGESTELLT: glossar.ALLGEMEIN}
    assert glossar.glossar()["ergebnisse_fundstelle"] == {ZURUECKGESTELLT: "allgemeine Erklärung"}
    ergebnisse = dict((k, f) for key, _, _, eintraege in begriffsseite.abschnitte() if key == "ergebnisse"
                      for k, _, f, _ in eintraege)
    assert ergebnisse[ZURUECKGESTELLT] == "allgemeine Erklärung" and ergebnisse[RUECKZUG] is None
    html = begriffsseite.body("../")
    zeile = next(z for z in html.split("\n") if f">{ZURUECKGESTELLT}</dt>" in z)
    assert "Fundstelle: allgemeine Erklärung" in zeile
