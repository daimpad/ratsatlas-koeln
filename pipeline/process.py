"""Prozessebene: Schritte je Vorlage mit Evidenzstatus (PROMPT_prozessebene_v0.1, Abschnitt 3–4).

Evidenzstatus
- belegt            Schritt ist als Datenobjekt in einer Quelle vorhanden (OParl-API der Stadt)
- abgeleitet        aus Quelldaten erschlossen (Verknüpfung von Beratung und Sitzung, Textmuster, Vererbung)
- soll              nach Regelwerk zu erwarten, nicht dokumentiert (Soll-Modell noch nicht formalisiert)
- nicht_öffentlich  findet regelmäßig statt, ist extern nicht einsehbar
- unklar            aus öffentlichen Quellen nicht bestimmbar

Lücken werden als eigene Schritte ausgegeben, nicht weggelassen.
"""
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from . import config
from .actors import EINWOHNER_TYPES, POLITIK_TYPES, VERWALTUNG_TYPES

BERLIN = ZoneInfo("Europe/Berlin")

SONDER_TYPES = {
    "Dringlichkeitsentscheidung OB": "Dringlichkeitsentscheidung der Oberbürgermeisterin bzw. des Oberbürgermeisters",
    "Dringlichkeitsentscheidung BV": "Dringlichkeitsentscheidung in der Bezirksvertretung",
    "Eilentscheidung HA": "Eilentscheidung im Hauptausschuss",
}
NICHTOEFFENTLICH_TYPE = "Tagesordnungspunkte in nichtöffentlicher Sitzung"
# „zurückgestellt“ seit der Entscheidung 02.12.2026 (2): wie eine Schleife, kein abschließendes Ergebnis (im Lauf in der
# Nacht zum 1.12.2026 an 9.789 Stationen von 5.617 Vorlagen; bei mindestens 231 ergab es allein den Stand „entschieden“)
SCHLEIFE = ("vertagt", "verwiesen", "nicht aufgenommen", "weitere Lesung", "zurückgestellt")
# Ergebnisse, die eine Beratung abschließen, ohne dass das Gremium entschieden hat (Code-Prüfung 24.10.2026:
# „nicht abgestimmt“ einer entscheidenden Beratung galt als Entscheidung, 326 Vorlagen)
KEIN_BESCHLUSS = ("nicht abgestimmt", "ohne Votum")
VOLLZUG = ("beschlossen",)
# Rückzug einer Vorlage (Entscheidung 02.12.2026 (2), Antwort „A: eigener Stand“): Ergebnis mit „zurückgezogen“; in den
# Daten des Laufs in der Nacht zum 1.12.2026 nur „endgültig zurückgezogen“ (931 Stationen entscheidender Beratungen, 17
# anderer). Ein Rückzug ist abschließend (is_final), entscheidet die Vorlage aber nicht (entscheidet); ist er das
# Ergebnis, das zählt, ist der Stand „zurückgezogen“ (stand)
RUECKZUG = ("zurückgezogen",)

# Erläuterungen; in den Exporten steht nur der Schlüssel (`note`), die Texte stehen in der Seite.
NOTES = {
    "sonderweg": "Sonderweg: Entscheidung vor der Beratung, nachträgliche Genehmigung durch das Gremium.",
    "vorbereitung": "Erarbeitung, Mitzeichnung und Freigabe der Vorlage in der Verwaltung sind von "
                    "außen nicht einsehbar.",
    "datum": "Datum der Vorlage laut Ratsinformationssystem; ob es Erstellung, Freigabe oder "
             "Veröffentlichung bezeichnet, ist nicht dokumentiert.",
    "ohne_sitzung": "Beratung ist vorgesehen; Sitzung und Ergebnis sind (noch) nicht verknüpft.",
    "vollzug": "Ob und wann der Beschluss umgesetzt ist, steht in der Beschlusskontrolle; dafür gibt "
               "es keine öffentliche Schnittstelle.",
    "nichtoeffentlich": "Der Tagesordnungspunkt wurde nichtöffentlich beraten; Inhalte sind nicht einsehbar.",
    "datum_vor_vorlage": "Dieser Schritt liegt vor dem angegebenen Datum der Vorlage; die Quelle erklärt "
                         "die Abweichung nicht.",
}


def _ortszeit(ts):
    """Zeitpunkt in Kölner Ortszeit (Europe/Berlin): mit Zeitzone („Z“ oder Versatz) umgerechnet, ohne Zeitzone schon
    als Kölner Ortszeit gelesen."""
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return dt.astimezone(BERLIN) if dt.tzinfo else dt


def local_day(ts):
    """Kalendertag in Köln (Europe/Berlin); Sitzungszeiten können in UTC stehen (z. B. im Sommer 22:30Z = 00:30 Uhr)."""
    if not ts:
        return None
    if len(ts) == 10:
        return ts
    return _ortszeit(ts).date().isoformat()


def local_time(ts):
    """Uhrzeit „HH:MM“ in Köln (Europe/Berlin) zum selben Zeitpunkt wie local_day (Entscheidung 19.11.2026 (1) (D)):
    „2026-11-19T16:00:00Z“ ist 17:00 Uhr (im Sommer, etwa „2026-07-01T16:00:00Z“, 18:00 Uhr), „2026-11-19T23:30:00Z“
    00:30 Uhr am 20.11.; ohne Zeitzone gilt Kölner Ortszeit wie in local_day. Nur ein Datum: None."""
    if not ts or len(ts) <= 10:
        return None
    return _ortszeit(ts).strftime("%H:%M")


def massgeblich(tage, abgesagt=None):
    """Stelle des Eintrags, der zählt, unter Einträgen in ihrer Reihenfolge in der Beratungsfolge, je mit Sitzungstag
    (local_day) oder None (Entscheidung 17.11.2026 (15)): der späteste Sitzungstag, bei gleichem Tag der spätere
    Eintrag. Hat der letzte Eintrag keinen Sitzungstag (etwa ein neuer Termin, der noch nicht feststeht), zählt er wie
    vor der Entscheidung. `abgesagt`: je Eintrag, ob seine Sitzung abgesagt ist (`cancelled`); dann gilt die Regel nur
    unter den Einträgen ohne abgesagte Sitzung, auch für den letzten ohne Sitzungstag (Entscheidung 17.11.2026 (16)
    (A)). Sind alle abgesagt, gilt sie unter allen wie in (15) (Auslegung). None ohne Einträge."""
    if not tage:
        return None
    stellen = list(range(len(tage)))
    if abgesagt and not all(abgesagt):
        stellen = [i for i in stellen if not abgesagt[i]]
    if not tage[stellen[-1]]:
        return stellen[-1]
    return max((tage[i], i) for i in stellen if tage[i])[1]


def zaehlende(kennungen, tage, abgesagt=None):
    """Je Kennung der Beratung die Stelle ihres Eintrags, der für den Stand zählt ({Kennung: Stelle}), unter Einträgen
    in ihrer Reihenfolge in der Beratungsfolge, je mit Kennung, Sitzungstag (local_day oder None) und, wenn angegeben,
    ob die Sitzung abgesagt ist: nach massgeblich (Entscheidungen 17.11.2026 (15) (A) und (16) (A)); eine Kennung mit
    nur einem Eintrag zählt mit diesem."""
    je_kennung = {}
    for i, k in enumerate(kennungen):
        je_kennung.setdefault(k, []).append(i)
    return {k: stellen[massgeblich([tage[i] for i in stellen], abgesagt and [abgesagt[i] for i in stellen])]
            for k, stellen in je_kennung.items()}


def is_final(result):
    """Ergebnis, das die Beratung abschließt (nicht vertagt, verwiesen, nicht aufgenommen, zurückgestellt: SCHLEIFE)."""
    return bool(result) and not any(k in result for k in SCHLEIFE)


def ist_rueckzug(result):
    """Ob ein Ergebnis ein Rückzug der Vorlage ist (RUECKZUG, Entscheidung 02.12.2026 (2))."""
    return bool(result) and any(k in result for k in RUECKZUG)


def rueckzug(x):
    """Ob ein Eintrag der Beratungsfolge die Vorlage zurückzieht: eine entscheidende Beratung, deren Ergebnis ein
    Rückzug ist (ist_rueckzug). Bedingung für den Stand „zurückgezogen“ (stand) und das Ende des Weges bei diesem Stand
    (path_key)."""
    return bool(x["authoritative"]) and ist_rueckzug(x["result"])


def entscheidet(x):
    """Ob ein Eintrag der Beratungsfolge die Vorlage entscheidet: eine entscheidende Beratung mit abschließendem
    Ergebnis (is_final), das keine Beratung ohne Beschluss ist (KEIN_BESCHLUSS) und kein Rückzug (RUECKZUG, seit der
    Entscheidung 02.12.2026 (2)). Bedingung für den Stand „entschieden“ (stand) und für das Ende des Weges bei diesem
    Stand (path_key, Entscheidungen 18.11.2026 (1) (A) und (2) (A2))."""
    return (bool(x["authoritative"]) and is_final(x["result"]) and not any(k in x["result"] for k in KEIN_BESCHLUSS)
            and not ist_rueckzug(x["result"]))


def letztes_ergebnis(eintraege):
    """Eintrag mit Ergebnis, der unter `eintraege` (in ihrer Reihenfolge in der Beratungsfolge, je mit `start_date` und
    `cancelled`, wo bekannt) zuletzt zählt: nach massgeblich über die Einträge mit Ergebnis (spätester Sitzungstag, bei
    gleichem Tag der spätere; ohne Sitzungstag am Ende dieser; Einträge abgesagter Sitzungen nur, wenn alle abgesagt
    sind). None ohne Eintrag mit Ergebnis."""
    mit = [x for x in eintraege if x.get("result")]
    if not mit:
        return None
    return mit[massgeblich([local_day(x.get("start_date")) for x in mit], [x.get("cancelled") for x in mit])]


def initiation_kind(paper_type):
    if paper_type in SONDER_TYPES:
        return "sonderweg"
    if paper_type == NICHTOEFFENTLICH_TYPE:
        return "nichtoeffentlich"
    if paper_type in EINWOHNER_TYPES:
        return "einwohner"
    if paper_type in POLITIK_TYPES:
        return "anfrage" if "Anfrage" in paper_type else "antrag"
    if paper_type in VERWALTUNG_TYPES:
        return "verwaltung"
    return "sonstige"


def steps(p):
    """Schrittfolge einer exportierten Vorlage (dict aus export._paper_detail). Ein Schritt aus einer Station der
    Prozesslinie (`process[]`) trägt am Ende `hinweis` und `gremium_key`, wenn seine Station sie trägt, mit demselben
    Wert (FELDER_AUS_STATION, Entscheidung 23.11.2026 (1) (E1)); sonst fehlen beide Felder."""
    return [s for s, _ in _schritte(p)]


def stationen_der_schritte(p):
    """Je Schritt von steps(p), in derselben Reihenfolge, die Stelle seiner Station in p["process"]; None bei
    Schritten, die nicht aus einer Station stammen (Initiierung, Vorbereitung, Datum der Vorlage, nichtöffentliche
    Beratung ohne Station, Folgevorlagen, Umsetzung). Für check.stationen, das `hinweis` und `gremium_key` der Schritte
    mit denen ihrer Station vergleicht (E1)."""
    return [i for _, i in _schritte(p)]


# Felder einer Station, die ihr Schritt mit demselben Wert trägt (E1); ohne Wert an der Station fehlt das Feld
FELDER_AUS_STATION = ("hinweis", "gremium_key")


# Sitzungen nur für das Digitale Berichtswesen der Stadt („Berichtssitzung des Mobilitätsausschusses (nur für Digitales
# Berichtswesen)“, „Berichtswesen Bauausschuss …“; im Sitzungskalender am 31.12. ohne Uhrzeit, Ergebnis „für das Digitale
# Berichtswesen“): keine Sitzung, zu der man kommen kann, und keine Beratung mit Datum. Erkannt nur am Namen der Sitzung
# nach der Maske (wie in zeit.json bzw. `meeting` an der Station). Eine Regel für alle Stellen (Entscheidung 25.11.2026
# (2) (9) A, umgesetzt am 30.11.2026 (2)): Themenseiten (dossier.berichtssitzungen, dossier.ohne_berichtswesen),
# Sitzungskalender (zeit.json, termine.ics, Themenkalender), gremien.json, „Aktuell in Köln“ (ohne_berichtssitzungen)
# und Feeds sowie Zählung „sitzung“ der Zeitleiste (berichtsschritte)
BERICHTSWESEN = re.compile(r"Berichtswesen|Berichtssitzung", re.I)


def berichtssitzung(name):
    """Ist `name` (Name einer Sitzung nach der Maske) der Name einer Sitzung nur für das Digitale Berichtswesen
    (BERICHTSWESEN)? Ohne Text nein."""
    return isinstance(name, str) and bool(BERICHTSWESEN.search(name))


def ohne_berichtssitzungen(meetings):
    """Sitzungen (export._meetings, zeit.json) ohne die Sitzungen nur für das Digitale Berichtswesen (berichtssitzung
    über `name`), Reihenfolge unverändert."""
    return [m for m in meetings if not berichtssitzung(m.get("name"))]


def _schluessel_station(s):
    """Gremium, Kölner Tag, Ergebnis und TOP-Nummer einer Station, wie ihr Schritt sie trägt (_schritte: `label`,
    `date`, `result`, `number`)."""
    return (s.get("gremium") or "Gremium unbekannt", local_day(s.get("start_date")), s.get("result"), s.get("number"))


def berichtsschritte(p):
    """Stellen in p["steps"] (Beratungen und Entscheidungen), deren Station in einer Sitzung nur für das Digitale
    Berichtswesen liegt (berichtssitzung über den Namen `meeting` der Station). Zugeordnet über Gremium, Tag, Ergebnis
    und TOP-Nummer (_schluessel_station), nicht über die Reihenfolge: die Schritte im Export sind gefiltert und nach
    Datum geordnet. Ohne solche Station eine leere Menge."""
    bericht = {_schluessel_station(s) for s in p.get("process") or () if berichtssitzung(s.get("meeting"))}
    if not bericht:
        return set()
    return {i for i, st in enumerate(p.get("steps") or ()) if st.get("typ") in ("beratung", "entscheidung")
            and (st.get("label"), st.get("date"), st.get("result"), st.get("number")) in bericht}


def _schritte(p):
    """Schrittfolge wie steps(p) als Paare (Schritt, Stelle der Station in p["process"] oder None)."""
    kind = initiation_kind(p["paper_type"])
    out = [{
        "typ": "initiierung", "label": p["paper_type"], "status": "belegt",
        "date": None, "source": config.QUELLE_OPARL, "source_object": p["source_object"],
        "note": "sonderweg" if p["paper_type"] in SONDER_TYPES else None,
        "actors": [o["actor"] for o in p["originators"]],
        "actors_status": "abgeleitet" if p["originators"] else None,
    }]
    if kind in ("verwaltung", "sonderweg"):
        out.append({"typ": "vorbereitung", "label": "Verwaltungsinterne Vorbereitung",
                    "status": "nicht_öffentlich", "date": None, "note": "vorbereitung"})
    out.append({"typ": "veroeffentlichung", "label": "Datum der Vorlage", "status": "belegt",
                "date": p["date"], "source": config.QUELLE_OPARL, "source_object": p["source_object"],
                "note": "datum"})
    if kind == "nichtoeffentlich":
        out.append({"typ": "beratung", "label": "Nichtöffentliche Beratung", "status": "nicht_öffentlich",
                    "date": None, "note": "nichtoeffentlich"})

    decided = False
    station = {}   # id des Schritts -> Stelle seiner Station in p["process"]
    for i, s in enumerate(p["process"]):
        day = local_day(s["start_date"])
        step = {
            "typ": "entscheidung" if s["authoritative"] else "beratung",
            "label": s["gremium"] or "Gremium unbekannt", "role": s["role"],
            "status": "belegt", "source": config.QUELLE_OPARL,
            "date": day, "date_status": "abgeleitet" if day else "unklar",
            "date_source": config.QUELLE_SITZUNG if day else None,
            "number": s["number"], "result": s["result"], "stand": s["status"],
            "result_source": config.QUELLE_SITZUNG if s["result"] or s["number"] else None,
            "note": None if day or s["result"] else "ohne_sitzung",
        }
        if day and p["date"] and day < p["date"]:
            step["note"] = "datum_vor_vorlage"
        if s["result"] and any(k in s["result"] for k in SCHLEIFE):
            step["schleife"] = True
        if s["authoritative"] and s["result"] and any(k in s["result"] for k in VOLLZUG):
            decided = True
        for f in FELDER_AUS_STATION:
            if s.get(f):
                step[f] = s[f]
        station[id(step)] = i
        out.append(step)

    for sub in p["subordinated"]:
        early = sub.get("date") and p["date"] and sub["date"] < p["date"]
        out.append({"typ": "folgevorlage", "label": sub["paper_type"], "status": "belegt",
                    "date": sub.get("date"), "source": config.QUELLE_OPARL, "reference": sub["reference"],
                    "title": sub["name"], "note": "datum_vor_vorlage" if early else None})
    # ohne Umsetzung bei einer zurückgezogenen Vorlage, auch nach einem früheren Beschluss (Entscheidung 02.12.2026 (2))
    if decided and p.get("stand") != "zurückgezogen":
        out.append({"typ": "vollzug", "label": "Umsetzung durch die Verwaltung", "status": "unklar",
                    "date": None, "note": "vollzug"})

    # Datierte Schritte nach Datum; eine undatierte Beratung folgt der vorigen in der Beratungsfolge,
    # undatierte Folgevorlagen stehen am Ende
    head = [s for s in out if s["typ"] in ("initiierung", "vorbereitung")]
    tail = [s for s in out if s["typ"] == "vollzug"]
    mid = [s for s in out if s not in head and s not in tail]
    keys, carry = [], p["date"] or ""
    for i, s in enumerate(mid):
        if s["date"]:
            if s["typ"] in ("beratung", "entscheidung"):
                carry = s["date"]
            keys.append((s["date"], i))
        elif s["typ"] == "folgevorlage":
            keys.append(("9999", i))
        else:
            keys.append((carry, i))
    mid = [s for _, s in sorted(zip(keys, mid), key=lambda x: x[0])]
    return [(s, station.get(id(s))) for s in head + mid + tail]


STAENDE = ("entschieden", "zurückgezogen", "beraten, ohne Entscheidung", "in Beratung", "offen", "ohne Beratungsfolge")


def stand(p):
    """Stand des Verfahrens (STAENDE):
    - zurückgezogen: das Ergebnis, das zuletzt zählt (letztes_ergebnis), ist ein Rückzug in einer entscheidenden
      Beratung (rueckzug; Entscheidung 02.12.2026 (2)); folgt dem Rückzug eine Beratung mit Ergebnis, gilt er nicht
      als Stand und entscheidet nicht (entscheidet), der Stand folgt dann den übrigen Regeln
    - entschieden: eine entscheidende Beratung hat ein abschließendes Ergebnis (entscheidet; kein Rückzug, nicht
      „zurückgestellt“, das seit derselben Entscheidung wie „vertagt“ nicht abschließt)
    - beraten, ohne Entscheidung: alle Beratungen abgeschlossen, keine davon entscheidend
      (z. B. Mitteilungen und Stellungnahmen, die zur Kenntnis genommen wurden)
    - in Beratung: mindestens eine Beratung hat ein Ergebnis, andere stehen aus oder wurden vertagt (auch
      zurückgestellt)
    - offen: noch keine Beratung mit Ergebnis
    Bei einer Kennung mehrfach in derselben Vorlage übergibt export._paper_detail nur den Eintrag, der zählt
    (massgeblich), nach einer Vertagung also den neuen Termin, ohne Einträge abgesagter Sitzungen, außer alle sind
    abgesagt (Entscheidung 17.11.2026 (16) (A))."""
    s = p["process"]
    if not s:
        return "ohne Beratungsfolge"
    letzte = letztes_ergebnis(s)
    if letzte is not None and rueckzug(letzte):
        return "zurückgezogen"
    if any(entscheidet(x) for x in s):
        return "entschieden"
    if not any(x["result"] for x in s):
        return "offen"
    if any(not is_final(x["result"]) for x in s):
        return "in Beratung"
    return "beraten, ohne Entscheidung"


def path_key(p, kennungen):
    """Weg einer Vorlage für die Aggregatdarstellung: Gremien mit Rolle (in der Beratungsfolge), dann das Ende, ein
    Ergebnis einer entscheidenden Beratung (wörtlich aus der Quelle) oder ersatzweise der Stand. `kennungen`: die
    Kennung der Beratung je Eintrag von p["process"] (intern, nicht im Export). Je Kennung zählt ihr Eintrag nach
    zaehlende, wie für den Stand in export._paper_detail (Entscheidungen 17.11.2026 (15) (A) und (16) (A)). Das Ende
    ist das Ergebnis des letzten entscheidenden Eintrags mit Ergebnis nach der Stelle; hat der zählende Eintrag seiner
    Kennung ein Ergebnis und ist er entscheidend, dessen Ergebnis (seit der Nachprüfung von (15); eine Kennung mit nur
    einem Eintrag zählt mit diesem); ohne entscheidenden Eintrag mit Ergebnis der Stand. Seit der Entscheidung
    18.11.2026 (1) folgt es dem Stand, wo es ihm widersprach:
    - (A) Entscheidet einer der zählenden Einträge (entscheidet, der Stand ist dann „entschieden“) und schließt dieses
      Ende die Beratung nicht ab (nicht is_final, etwa „vertagt“), ist das Ende das Ergebnis des entscheidenden;
      entscheiden mehrere, dessen mit dem spätesten Sitzungstag nach massgeblich (bei gleichem Tag des späteren in der
      Beratungsfolge; hat der letzte von ihnen keinen Sitzungstag, gilt er; mit der Angabe abgesagter Sitzungen wie
      überall, wo massgeblich gilt, bestätigt 18.11.2026). Ein Ende, das abschließt, bleibt bei diesem Stand, wie es
      war: Nach der Entscheidung ändern sich nur Vorlagen, deren Ende dem Stand widerspricht (die erste Zahl der Zeile
      in check).
    - (B) Bei anderem Stand: Hat der zählende Eintrag kein Ergebnis (etwa ein neuer Termin ohne Ergebnis oder ein
      letzter Eintrag ohne Sitzungstag), ist das Ende der Stand (vorher das Ergebnis des Eintrags nach der Stelle).
    Seit der Entscheidung 18.11.2026 (2) gelten (A) und (B) für mehr Enden:
    - (A2) Bei Stand „entschieden“ gilt (A) für jedes Ende, das nicht entscheidet (entscheidet; das Ende stammt nach
      dem Aufbau von einem entscheidenden Eintrag), also auch für „ohne Votum“ und „nicht abgestimmt“ (KEIN_BESCHLUSS);
      ein Ende, das entscheidet, bleibt, auch wenn ein anderer entscheidender Eintrag einen späteren Sitzungstag hat.
    - (B2) Bei anderem Stand ist das Ende auch dann der Stand, wenn der zählende Eintrag nicht entscheidend ist (mit
      oder ohne Ergebnis; vorher das Ergebnis des Eintrags nach der Stelle); ist er entscheidend und hat ein Ergebnis,
      dessen Ergebnis wie bisher.
    Damit widersprechen sich Stand und Ende nach dem Aufbau nicht mehr (in check sind die ersten beiden Zahlen der
    Zeile „Stand und Ende des Weges …“ und die erste Zahl der Zeile danach 0).
    Seit der Entscheidung 02.12.2026 (2) (Stand „zurückgezogen“, stand): Ist der Stand der zählenden Einträge
    „zurückgezogen“, ist das Ende der Rückzug wörtlich (Ergebnis des Eintrags nach letztes_ergebnis). Ein Rückzug
    entscheidet nicht (entscheidet): Bei Stand „entschieden“ weicht ein Rückzug am Ende nach (A2) der Entscheidung; bei
    anderem Stand ist das Ende nach (B2) der Stand, wenn der zählende Eintrag der Kennung des Endes ein Rückzug ist (ein
    Rückzug, dem eine Beratung mit Ergebnis folgt). „zurückgestellt“ schließt nicht ab (SCHLEIFE) und wird bei Stand
    „entschieden“ wie „vertagt“ durch die Entscheidung ersetzt (A)."""
    stations = [f"{s['gremium'] or '?'} ({s['role'] or '?'})" for s in p["process"]]
    tage = [local_day(s["start_date"]) for s in p["process"]]
    abgesagt = [s.get("cancelled") for s in p["process"]]
    zaehlt = zaehlende(kennungen, tage, abgesagt)
    final = z = None
    for i in reversed(range(len(p["process"]))):
        s = p["process"][i]
        if s["authoritative"] and s["result"]:
            z = p["process"][zaehlt[kennungen[i]]]
            final = z["result"] if z["authoritative"] and z["result"] else s["result"]
            break
    entscheidend = sorted(i for i in zaehlt.values() if entscheidet(p["process"][i]))
    zaehlend = [p["process"][i] for i in sorted(set(zaehlt.values()))]
    if stand({"process": zaehlend}) == "zurückgezogen":
        final = letztes_ergebnis(zaehlend)["result"]
    elif entscheidend:
        if not entscheidet({"authoritative": True, "result": final}):
            final = p["process"][entscheidend[massgeblich([tage[i] for i in entscheidend],
                                                          [abgesagt[i] for i in entscheidend])]]["result"]
    elif z is not None and (not (z["authoritative"] and z["result"]) or rueckzug(z)):
        final = None
    # Stand wie im Export (export._paper_detail: bei einer Kennung mehrfach in derselben Vorlage nach dem Eintrag, der
    # zählt, massgeblich)
    return tuple(stations), final or p.get("stand") or stand(p), "ergebnis" if final else "stand"
