"""Einmalige Probe der Weboberfläche des Ratsinformationssystems (Entscheidung des Auftraggebers 04.12.2026 (1), Antwort
„A: Test mit 2 Anfragen“).

Anlass: In den Nächten zum 3. und 4.12.2026 lieferten `downloadUrl` (`…/downloadfiles/N.pdf`) und `accessUrl`
(`…/downloadfiles/a/N.pdf`) der Anlagen auf dem Host der OParl-API HTTP 404 (im Zustand der Dokumente als `http_404`
vermerkt). Bei anderen SessionNet-Instanzen liegen dieselben Dateien unter `getfile.asp?id=<Nummer>&type=do` der
Weboberfläche (Quelle: github.com/Schereo/Ratslotse, `FILE_URL_FIX`); ob die Nummer in Köln dieselbe ist, ist
ungeprüft. Die Probe klärt das mit höchstens zwei Anfragen insgesamt, einmal über alle Nächte und Läufe.

Freigabe: nur mit RATSATLAS_STADT_INFORMIERT=ja UND RATSATLAS_RIS_PROBE=ja (Repository-Variablen, auch für lokale
Testserver); ohne beide keine Anfrage und nichts geschrieben. Nur einmal insgesamt: Steht im Zustand des Abrufs
(config.ZUSTAND, zustand_abruf.json) schon ein Eintrag `ris_probe` (gleich mit welchem Inhalt), keine Anfrage. Der
Eintrag wird vor der ersten Anfrage geschrieben (so bleibt es auch nach einem Absturz bei einer Probe) und danach mit
dem Ergebnis ergänzt; pages.yml sichert den Zustand danach mit eigenem Schlüssel.

Vor der ersten Anfrage (sonst übersprungen ohne Schreiben, also in einer späteren Nacht erneut möglich): Zeitfenster
23–1 Uhr Ortszeit und mindestens RESTZEIT Sekunden bis zu seinem Ende (abruf.fenster_offen_nach), Kontakt im
User-Agent (Pflicht), dieselben Pausen wie Abruf und Dokumente (sessionnet._pause_grund: 12-Stunden-Regel nach jedem
Abbruch, Retry-After, sieben Tage nach drei Nächten mit möglicher Sperre; dokumente._pause: sieben Tage nach drei
Nächten mit möglicher Sperre beim Dokumentabruf) und eine Datei mit Status `http_404` im Zustand der Dokumente
(config.DOKUMENTE) mit lesbarer Nummer im Dateinamen der `downloadUrl` (kandidat: die erste nach Zeit). Für lokale
Testserver (abruf.lokal) entfallen Zeitfenster, Kontakt und Pausen wie im Dokumentschritt.

Abrufpolitik: abruf.get_roh, also derselbe Kern wie Abruf und Dokumente (eine Verbindung, Abstand ab dem Start des
Prozesses und nach jeder Antwort, im nächtlichen Lauf fest 20 s über RATSATLAS_ABSTAND, Zeitfenster vor jedem
Versuch, User-Agent config.USER_AGENT, keine Weiterleitung), aber ohne Wiederholung (pausen=[]): jede Anfrage genau ein
Versuch.

1. `<RIS_BASIS>/robots.txt` (höchstens ROBOTS_MAX Byte, Frist ROBOTS_FRIST). HTTP 200: urllib.robotparser auf den
   Text; erlaubt nur, wenn weder für unseren User-Agent noch für `*` der Pfad `/getfile.asp` (bloß und mit der Query
   der Probe) gesperrt ist und ein Crawl-delay für uns nicht über dem Abstand liegt. HTTP 404: keine Regeln, erlaubt.
   Jedes andere Ergebnis (anderer Code, Weiterleitung, Abbruch): keine zweite Anfrage.
2. Nur wenn erlaubt: `<RIS_BASIS>/getfile.asp?id=<n>&type=do` mit n = Ziffern aus dem Dateinamen der `downloadUrl` ohne
   führende Nullen. Die Antwort bleibt im Arbeitsspeicher (höchstens dokumente.MAX_BYTES, Frist dokumente.LESEFRIST)
   und wird nach der Prüfung verworfen. Vermerkt: HTTP-Code, Medientyp aus Content-Type (ohne Parameter), PDF-Kennung
   „%PDF-“ in den ersten 1024 Byte ja/nein und mit dem Prüfprozess des Dokumentschritts (dokumente.pruefen, nur nach
   bestandenem Selbsttest) Status, Trefferart und ob „Dezernat, Dienststelle“ erkannt wurde. Eine Weiterleitung wird
   nicht verfolgt (Code und Form des Ziels vermerkt).

Wertung von Abbrüchen (Entscheidung 07.12.2026 (1), Antwort A): Jeder Abbruch ist nur ein Ergebnis der Probe und
zählt nicht für die Sperre des Abrufs. Er steht nur im eigenen Eintrag `ris_probe` (`robots` bzw. `datei` mit `http`
und Art als `ergebnis`), dazu `zaehlt_fuer_sperre: false`; der gemeinsame Zustand bleibt unberührt (kein
`letzter_abbruch`, kein `sperre_verdacht`, kein `nicht_vor`). Zeitüberschreitung, Verbindungsabbruch, abgeschnittene
Antwort, 401/403/429, aufgegeben nach 5xx, Proxy und TLS erscheinen zusätzlich als Warnung im Log („nur Ergebnis der
Probe, zählt nicht für die Sperre des Abrufs“); Weiterleitung, zu groß, ungültige Adresse, Ende des Zeitfensters und
andere HTTP-Codes nur in der Logzeile. Anlass: In der Nacht zum 5.12.2026 zählte ein Abbruch der Probe (Art `sperre`
auf robots.txt) nach der früheren Regel als Nacht mit möglicher Sperre des OParl-Abrufs.

Einmalige Berichtigung (sperre_berichtigen, Entscheidung 07.12.2026 (1)): Der OParl-Abruf (sessionnet.fetch_all) ruft
sie nach dem Prüfen des Zustands und vor seiner Pausenregel auf, ohne Anfrage. Steht in `ris_probe` ein Abbruch, den
die frühere Regel als Nacht mit möglicher Sperre zählte (Art nach sessionnet.moegliche_sperre, nicht in NUR_ERGEBNIS;
nur Einträge ohne `zaehlt_fuer_sperre`), und noch kein Merker `sperre_berichtigt`, sinkt `sperre_verdacht.naechte` um
1 (nicht unter 0; bei 0 entfällt `sperre_verdacht`; `zuletzt`, `art`, `code` und `meldung` bleiben). War die Zählung
seit der Probe schon durch einen vollständigen Abruf zurückgesetzt (`abruf_ok` in STAND.json nach `ris_probe.zeit`),
bleibt sie unverändert. In jedem Fall wird `ris_probe.sperre_berichtigt` mit dem Zeitpunkt gesetzt: Die Berichtigung
wirkt genau einmal.

Ergebnis: im Zustand unter `ris_probe` (Zeit, Anfragen, Selbsttest, Formen der Adressen nach dokumente.adressform –
Ziffernfolgen als „N“, aus der Query nur die Namen –, Ergebnis von robots.txt und der Datei) und als eine Zeile im Log
ohne Nummern der Datei. Der Dokumentschritt bleibt unverändert (keine Adresse wird umgeschrieben).
"""
import os
import re
import types
import urllib.parse
import urllib.robotparser

from . import abruf, config, dokumente, pdfkopf, sessionnet

FREIGABE = "RATSATLAS_RIS_PROBE"
SCHLUESSEL = "ris_probe"         # Eintrag im Zustand (zustand_abruf.json)
ROBOTS_PFAD = "/robots.txt"
DATEI_PFAD = "/getfile.asp"
ROBOTS_MAX = 32_768              # Byte für robots.txt
ROBOTS_FRIST = 60                # Sekunden für die ganze Antwort auf robots.txt
RESTZEIT = 600                   # Sekunden, die das Zeitfenster vor der ersten Anfrage mindestens noch offen ist
# Dateiname der downloadUrl: Ziffern und „.pdf“ (in Köln …/downloadfiles/N.pdf)
RE_DATEINAME = re.compile(r"([0-9]{1,12})\.pdf", re.I)
# Medientyp aus Content-Type (ohne Parameter)
RE_MEDIENTYP = re.compile(r"[a-z0-9!#$&^_.+-]{1,64}/[a-z0-9!#$&^_.+-]{1,64}")
# Abbrüche ohne Warnung im Log (auch die übrigen zählen seit 07.12.2026 (1) nicht mehr für die Sperre des Abrufs; die
# frühere Regel vermerkte nur diese nicht im gemeinsamen Zustand, sperre_berichtigen)
NUR_ERGEBNIS = ("weiterleitung", "zu_gross", "adresse", "zeitfenster")


def freigegeben():
    """Beide Freigaben gesetzt? Ohne sie keine Anfrage und kein Schreibvorgang (auch nicht für lokale Testserver)."""
    return os.environ.get("RATSATLAS_STADT_INFORMIERT") == "ja" and os.environ.get(FREIGABE) == "ja"


def nummer(url):
    """Nummer aus dem Dateinamen einer downloadUrl (…/N.pdf) ohne führende Nullen; None, wenn keine oder 0."""
    if not isinstance(url, str):
        return None
    try:
        pfad = urllib.parse.urlsplit(url.strip()).path
    except ValueError:
        return None
    m = RE_DATEINAME.fullmatch(pfad.rsplit("/", 1)[-1])
    if not m or int(m.group(1)) == 0:
        return None
    return str(int(m.group(1)))


def kandidat(eintraege):
    """Die erste Datei nach Zeit (`zeit` des Eintrags) mit Status `http_404` und lesbarer Nummer in der `downloadUrl`:
    (Eintrag, Nummer) oder None. `eintraege`: dokumente.laden()."""
    passend = []
    for e in eintraege.values():
        n = nummer(e.get("downloadUrl")) if e.get("status") == "http_404" else None
        t = sessionnet._zeit(e.get("zeit"))
        if n is not None and t is not None:
            passend.append((t, e["file"], n, e))
    if not passend:
        return None
    _, _, n, e = min(passend, key=lambda x: (x[0], x[1]))
    return e, n


def adressen(n):
    """(Adresse von robots.txt, Adresse der Datei) auf config.RIS_BASIS."""
    basis = config.RIS_BASIS.rstrip("/")
    return basis + ROBOTS_PFAD, f"{basis}{DATEI_PFAD}?id={n}&type=do"


def medientyp(wert):
    """Medientyp aus Content-Type ohne Parameter, klein geschrieben; „(fehlt)“ oder „(unlesbar)“."""
    typ = (wert or "").split(";", 1)[0].strip().lower()
    if not typ:
        return "(fehlt)"
    return typ if RE_MEDIENTYP.fullmatch(typ) else "(unlesbar)"


def robots_auswerten(text, ziel):
    """Regeln aus robots.txt für /getfile.asp: {ua_erlaubt, stern_erlaubt, crawl_delay, ergebnis} mit ergebnis
    „erlaubt“, „gesperrt“ oder „crawl_delay“ (Crawl-delay für uns über dem Abstand)."""
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(text.splitlines())
    bloss = config.RIS_BASIS.rstrip("/") + DATEI_PFAD
    ua = all(rp.can_fetch(config.USER_AGENT, u) for u in (bloss, ziel))
    stern = all(rp.can_fetch("*", u) for u in (bloss, ziel))
    verzoegerung = rp.crawl_delay(config.USER_AGENT)
    verzoegerung = verzoegerung if isinstance(verzoegerung, (int, float)) and not isinstance(verzoegerung, bool) \
        else None
    if not (ua and stern):
        ergebnis = "gesperrt"
    elif verzoegerung is not None and verzoegerung > abruf.abstand(abruf.lokal(ziel)):
        ergebnis = "crawl_delay"
    else:
        ergebnis = "erlaubt"
    return {"ua_erlaubt": ua, "stern_erlaubt": stern, "crawl_delay": verzoegerung, "ergebnis": ergebnis}


def _code(a):
    return a.code if isinstance(a.code, int) and not isinstance(a.code, bool) else None


def _abbruch_vermerken(a, anfrage):
    """Abbruch der Probe melden (Entscheidung 07.12.2026 (1), Antwort A): nur ein Ergebnis der Probe, zählt nicht für
    die Sperre des Abrufs. Der gemeinsame Zustand bleibt unberührt (kein `letzter_abbruch`, kein `sperre_verdacht`,
    kein `nicht_vor`); das Ergebnis mit Art und Code steht im Eintrag `ris_probe` (_abbruch_ergebnis). Abbrüche außer
    NUR_ERGEBNIS und HTTP-Codes außer sessionnet.SPERRE_HTTP erscheinen als Warnung im Log, Meldung ohne Adresse (keine
    Nummern). Liefert, ob gewarnt wurde."""
    if a.art in NUR_ERGEBNIS or a.art == "http" and _code(a) not in sessionnet.SPERRE_HTTP:
        return False
    code = _code(a)
    meldung = f"RIS-Probe: Abbruch {a.art} bei Anfrage {anfrage}" + (f" (HTTP {code})" if code else "")
    sessionnet._warnung(f"{meldung}; nur Ergebnis der Probe, zählt nicht für die Sperre des Abrufs; keine weitere "
                        "Anfrage der Probe")
    return True


def _zaehlte_frueher(teil):
    """Zählte die frühere Regel (bis 07.12.2026) diesen Teil des Eintrags (`robots` oder `datei`) als Nacht mit
    möglicher Sperre? Art (`ergebnis`) nach sessionnet.moegliche_sperre und nicht in NUR_ERGEBNIS."""
    if not isinstance(teil, dict):
        return False
    art, code = teil.get("ergebnis"), teil.get("http")
    if not isinstance(art, str) or art in NUR_ERGEBNIS:
        return False
    return sessionnet.moegliche_sperre(types.SimpleNamespace(art=art, code=code))


def sperre_berichtigen(z=None):
    """Einmalige Berichtigung der Sperrzählung (Entscheidung 07.12.2026 (1), siehe Moduldoku): ohne Anfrage, vor der
    Pausenregel des Abrufs. `z`: der geprüfte Zustand (sessionnet._zustand_pruefen), sonst wird er gelesen. Liefert
    den Zustand nach der Berichtigung (unverändert, wenn sie nicht wirkt)."""
    if z is None:
        z = sessionnet._zustand()
    probe = z.get(SCHLUESSEL)
    if not isinstance(probe, dict) or "sperre_berichtigt" in probe or "zaehlt_fuer_sperre" in probe:
        return z
    if not any(_zaehlte_frueher(probe.get(teil)) for teil in ("robots", "datei")):
        return z
    probe_zeit = sessionnet._zeit(probe.get("zeit"))
    datum = probe_zeit.date().isoformat() if probe_zeit else "unbekannt"
    verdacht = z.get("sperre_verdacht")
    naechte = verdacht.get("naechte") if isinstance(verdacht, dict) else None
    ok = sessionnet._zeit(sessionnet._stand().get("abruf_ok"))
    zurueckgesetzt = probe_zeit is None or ok is not None and ok > probe_zeit
    neu = {SCHLUESSEL: {**probe, "sperre_berichtigt": abruf.uhr().isoformat(timespec="seconds")}}
    if not zurueckgesetzt and isinstance(naechte, int) and not isinstance(naechte, bool) and naechte > 0:
        neu["sperre_verdacht"] = {**verdacht, "naechte": naechte - 1} if naechte > 1 else None
        text = (f"Sperrzählung berichtigt: Vermerk der RIS-Probe vom {datum} zurückgenommen, jetzt {naechte - 1} von "
                f"{sessionnet.SPERRE_NAECHTE}")
    else:
        text = (f"Sperrzählung: Vermerk der RIS-Probe vom {datum} nicht mehr enthalten (Zählung seither zurückgesetzt "
                f"oder unlesbar), unverändert {naechte if isinstance(naechte, int) else 0} von "
                f"{sessionnet.SPERRE_NAECHTE}")
    sessionnet._zustand_aendern(**neu)
    print(text)
    return sessionnet._zustand()


def _abbruch_ergebnis(a):
    """Ergebnis einer Anfrage, die mit einem Abbruch endete: HTTP-Code (sonst None), Art, bei einer Weiterleitung die
    Form des Ziels."""
    aus = {"http": _code(a), "ergebnis": a.art or "abbruch"}
    if a.art == "weiterleitung":
        aus["form_ziel"] = dokumente.adressform(a.ziel)
    return aus


def schritt():
    """`python -m pipeline risprobe` (pages.yml nach dem Dokumentschritt und dessen Sicherung). Ohne beide Freigaben:
    keine Anfrage, nichts geschrieben."""
    if not freigegeben():
        print("RIS-Probe: abgeschaltet; ohne RATSATLAS_STADT_INFORMIERT=ja und RATSATLAS_RIS_PROBE=ja keine Anfrage "
              "(Entscheidung 04.12.2026 (1)).")
        return
    grund = _vorher()
    if grund:
        print(f"RIS-Probe übersprungen ({grund}); keine Anfrage.")
        return
    eintrag, n = kandidat(dokumente.laden())
    print("RIS-Probe: " + logzeile(_probe(eintrag, n)))


def _vorher():
    """Prüfungen vor der ersten Anfrage; liefert den Grund, ohne Anfrage zu enden, sonst None."""
    lokal = abruf.lokal(config.RIS_BASIS)
    if not lokal and not abruf.fenster_offen_nach(RESTZEIT):
        return (f"außerhalb des Zeitfensters {config.ABRUF_ZEITFENSTER} Uhr oder weniger als {RESTZEIT // 60} Minuten "
                "bis zu seinem Ende")
    if not lokal and not config.KONTAKT:
        raise ValueError("RATSATLAS_KONTAKT fehlt (Kontakt im User-Agent ist Pflicht, CLAUDE.md 5.1); keine Anfrage "
                         "gesendet")
    z = sessionnet._zustand_pruefen()
    if SCHLUESSEL in z:
        return "schon erfolgt; die Probe läuft nur einmal (Entscheidung 04.12.2026 (1))"
    grund = sessionnet._pause_grund(z, lokal)
    if grund:
        return grund
    d, _ = dokumente._eigener_zustand(z, abruf.uhr(), 0)
    grund = dokumente._pause(d, abruf.uhr())
    if grund:
        return grund
    if kandidat(dokumente.laden()) is None:
        return f"keine Datei mit Status http_404 und lesbarer Nummer in der downloadUrl in {config.DOKUMENTE.name}"
    return None


def _probe(eintrag, n):
    """Die beiden Anfragen; vor der ersten im Zustand vermerkt, danach mit dem Ergebnis. Liefert den Eintrag."""
    vorher = abruf.statistik()["anfragen"]
    robots_url, ziel = adressen(n)
    selbst = dokumente.selbsttest()   # ohne Netz; ohne heilen Prüfprozess wird der Kopf nicht geprüft
    probe = {"zeit": abruf.uhr().isoformat(timespec="seconds"), "ergebnis": "gesendet", "anfragen": 0,
             "selbsttest": selbst, "form_robots": dokumente.adressform(robots_url),
             "form_datei": dokumente.adressform(ziel), "form_downloadUrl": dokumente.adressform(eintrag["downloadUrl"]),
             "robots": None, "datei": None, "zaehlt_fuer_sperre": False}   # 07.12.2026 (1), sperre_berichtigen
    sessionnet._zustand_setzen(SCHLUESSEL, probe)

    def fertig(ergebnis):
        probe.update(ergebnis=ergebnis, anfragen=abruf.statistik()["anfragen"] - vorher)
        sessionnet._zustand_setzen(SCHLUESSEL, probe)
        return probe

    try:
        kopf, daten = {}, None
        try:
            daten = abruf.get_roh(robots_url, ROBOTS_MAX, ROBOTS_FRIST, "text/plain", kopf, pausen=[])
            if kopf.get("status") == 200:
                probe["robots"] = {"http": 200, **robots_auswerten(daten.decode("utf-8", errors="replace"), ziel)}
            else:   # eine andere Antwort 2xx: keine zweite Anfrage
                probe["robots"] = {"http": kopf.get("status"), "ergebnis": "anderer_status"}
        except abruf.Abbruch as a:
            if a.art == "http" and a.code == 404:
                probe["robots"] = {"http": 404, "ergebnis": "fehlt"}   # keine Regeln: erlaubt
            else:
                probe["robots"] = _abbruch_ergebnis(a)
                _abbruch_vermerken(a, 1)
        finally:
            daten = None
        if probe["robots"]["ergebnis"] not in ("erlaubt", "fehlt"):
            return fertig("ohne_zweite_anfrage")
        probe["datei"] = _datei(ziel, selbst)
        return fertig("fertig")
    except Exception as e:   # Programm- oder Einstellungsfehler: vermerkt, laut weitergereicht (kein zweiter Versuch)
        fertig(f"programmfehler: {type(e).__name__}"[:80])
        raise


def _datei(ziel, selbst):
    """Anfrage 2: die Datei unter getfile.asp; nur im Arbeitsspeicher, nach der Prüfung verworfen."""
    kopf, daten = {}, None
    try:
        daten = abruf.get_roh(ziel, dokumente.MAX_BYTES, dokumente.LESEFRIST, "application/pdf", kopf, pausen=[])
        pdf = abruf.PDF_KENNUNG in daten[:abruf.PDF_KENNUNG_BEREICH]
        aus = {"http": kopf.get("status"), "ergebnis": "ok", "content_type": medientyp(kopf.get("content_type")),
               "pdf": pdf, "status": "", "trefferart": "", "kopf_erkannt": None}
        if pdf and selbst:
            e = dokumente.pruefen(daten)
            aus.update(status=e["status"], trefferart=e["trefferart"],
                       kopf_erkannt=e["status"] == "ok" and e["trefferart"] in pdfkopf.MIT_KENNUNG)
        return aus
    except abruf.Abbruch as a:
        _abbruch_vermerken(a, 2)
        return {**_abbruch_ergebnis(a), "content_type": "", "pdf": None, "status": "", "trefferart": "",
                "kopf_erkannt": None}
    finally:
        daten = None   # nur im Arbeitsspeicher (auch bei einem Fehler)


def _http(wert):
    return f"HTTP {wert}" if isinstance(wert, int) else "ohne HTTP-Status"


def logzeile(p):
    """Eine Zeile für das Log aus dem Eintrag `ris_probe`: Codes, Ergebnisse und Formen der Adressen, ohne Nummern der
    Datei (die Formen tragen Ziffernfolgen als „N“)."""
    r = p.get("robots") or {}
    teile = [f"{p.get('anfragen', 0)} Anfrage(n), Ergebnis {p.get('ergebnis')}"]
    if r:
        text = f"robots.txt {_http(r.get('http'))}, {r.get('ergebnis')}"
        if "ua_erlaubt" in r:
            text += (f" (/getfile.asp für den User-Agent {'erlaubt' if r['ua_erlaubt'] else 'gesperrt'}, für * "
                     f"{'erlaubt' if r['stern_erlaubt'] else 'gesperrt'}"
                     + (", Crawl-delay gesetzt" if r.get("crawl_delay") is not None else "") + ")")
        if r.get("form_ziel"):
            text += f" nach {r['form_ziel']}"
        teile.append(text)
    d = p.get("datei")
    if d:
        text = f"getfile.asp {_http(d.get('http'))}, {d.get('ergebnis')}"
        if d.get("form_ziel"):
            text += f" nach {d['form_ziel']}"
        if d.get("ergebnis") == "ok":
            kopf = ("Kopf nicht geprüft" if d.get("kopf_erkannt") is None
                    else ("Kopf erkannt" if d["kopf_erkannt"] else "Kopf nicht erkannt")
                    + f" (Status {d.get('status')}" + (f", Trefferart {d['trefferart']})" if d.get("trefferart")
                                                         else ")"))
            text += f", Content-Type {d.get('content_type')}, PDF {'ja' if d.get('pdf') else 'nein'}, {kopf}"
        teile.append(text)
    elif r:
        teile.append("getfile.asp nicht angefragt")
    if not p.get("selbsttest"):
        teile.append("Selbsttest des Prüfprozesses nicht bestanden")
    teile.append(f"Form robots.txt {p.get('form_robots')}, getfile.asp {p.get('form_datei')}, downloadUrl "
                 f"{p.get('form_downloadUrl')}")
    return "; ".join(teile)
