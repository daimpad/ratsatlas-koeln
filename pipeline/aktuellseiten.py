"""Unterseiten zum Block „Aktuell in Köln“ im Startfenster (Übernahme aus dem Ratsatlas Bonn, daimpad/ratsatlas-bonn
#249 @185ceca, mit den Kölner Antworten vom 05.12.2026; TECHNIK.md, Entscheidung 05.12.2026 (1)):

- neu-eingereicht/: alle Vorlagen aus ganz Köln mit Datum in den letzten NEU_TAGE Tagen bis zum Kölner Tag des Abrufs
  der Vorlagen (index.json `aktuell.heute`), neueste zuerst, je Tag eine Karte; je Vorlage Titel (aus suche.json, also
  maskiert wie in Liste und Suche), Art, Ort (Stadtteil, „Stadtbezirk …“ oder „stadtweit“) und Drucksache. Köln hat
  keine Seiten je Vorgang: Der Titel führt in die Karte (`?gebiet=…#Drucksache`, wie die Gebiets- und Themenseiten);
  eine Vorlage ohne Gebiet steht ohne Link und ohne Ort da (wie im Startfenster).
- naechste-sitzungen/: alle nicht abgesagten Sitzungen aus zeit.json vom Stichtag der Sitzungen (index.json
  `aktuell.stichtag`, export.stichtag) bis SITZUNGEN_TAGE Tage danach, je Kalenderwoche eine Karte; je Sitzung
  Datumskachel, Gremium, Uhrzeit, Hinweis „verschoben“ aus dem Sitzungsnamen und Link zur Tagesordnung, sonst
  „Tagesordnung noch nicht veröffentlicht“. Absage nach export.absage (OParl `cancelled` oder Hinweis „abgesagt“ aus dem
  Namen); Sitzungen nur für das Digitale Berichtswesen stehen nicht in zeit.json. Kein Sitzungsname, keine Frist.

Beide Seiten entstehen nur, wenn index.json `aktuell` hat (nicht in der Kartenvorschau und ohne Daten). Fehlt die Karte
einer Liste in `aktuell`, weil die Liste ausgesetzt oder nicht aktualisiert ist (export._aktuell), nennt die Seite das
statt einer Liste: Bei den Sitzungen fehlt dann `aktuell.stichtag`, bei den Vorlagen `aktuell.vorlagen`. Grenzen und
Quellen stehen eingeklappt (pipeline/akkordeon.py). Symbole als Inline-SVG: Die Seiten laden nur page.css und kein
Skript (Content-Security-Policy ohne Inline-Skripte). Keine Erzeugungszeitpunkte (stabile Ausgabe)."""
import json
import re
from collections import defaultdict
from datetime import date, timedelta
from html import escape
from urllib.parse import quote

from . import akkordeon, config
from .export import absage
from .gebietsseiten import _date, _map_url

ROOT = "../"
NEU_PFAD = "neu-eingereicht/"
SITZUNGEN_PFAD = "naechste-sitzungen/"
NEU_TAGE = 30
SITZUNGEN_TAGE = 56   # 8 Wochen
WOCHENTAG = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
ORT_OHNE = "stadtweit"   # kurzer Chip für Vorlagen ohne Ortsbezug (im Vorgang „stadtweit / ohne Ortsbezug“)
ISO_TAG = re.compile(r"\d{4}-\d{2}-\d{2}")


def _tag_text(iso):
    return f"{WOCHENTAG[date.fromisoformat(iso).weekday()]}, {_date(iso)}"


def _gueltig(tag):
    """Kalendertag JJJJ-MM-TT aus index.json oder None."""
    if not isinstance(tag, str) or not ISO_TAG.fullmatch(tag):
        return None
    try:
        return date.fromisoformat(tag).isoformat()
    except ValueError:
        return None


def _ortsnamen(index):
    """Kurzer Ort je Gebietsschlüssel wie export_all (`ortsname`): Stadtteil, „Stadtbezirk …“, Jahre ohne Ortsbezug als
    „stadtweit“."""
    namen = {f"ortsteil:{o['slug']}": o["name"] for o in index.get("ortsteile") or ()}
    namen.update({f"bezirk:{b['slug']}": f"Stadtbezirk {b['name']}" for b in index.get("bezirke") or ()})
    namen.update({f"ohne:{x['jahr']}": ORT_OHNE for x in index.get("ohne_ortsbezug") or ()})
    return namen


def neue_vorlagen(suche, index, heute):
    """Vorlagen mit Datum von NEU_TAGE - 1 Tagen vor `heute` bis `heute` aus suche.json (Titel maskiert, Gebiet zum
    Öffnen nach export._heimat), neueste zuerst wie export._aktuell (Datum, dann Drucksache absteigend als Text)."""
    ab = (date.fromisoformat(heute) - timedelta(days=NEU_TAGE - 1)).isoformat()
    arten, gebiete, namen = suche.get("types") or [], suche.get("areas") or [], _ortsnamen(index)
    liste = []
    for zeile in suche.get("rows") or ():
        ref, titel, datum, art, gebiet = zeile[0], zeile[1], zeile[2], zeile[3], zeile[5]
        tag = (datum or "")[:10]
        if not tag or not ab <= tag <= heute:
            continue
        key = gebiete[gebiet]["key"] if isinstance(gebiet, int) and 0 <= gebiet < len(gebiete) else None
        liste.append({"reference": ref, "date": tag, "name": titel,
                      "paper_type": arten[art] if isinstance(art, int) and 0 <= art < len(arten) else None,
                      "gebiet": key, "ort": namen.get(key) if key else None})
    return sorted(liste, key=lambda v: (v["date"], v["reference"] or ""), reverse=True)


def naechste_sitzungen(zeit, stichtag):
    """Sitzungen aus zeit.json vom `stichtag` bis SITZUNGEN_TAGE Tage danach ohne abgesagte (export.absage), nach Tag
    und Uhrzeit; ohne Uhrzeit hinter denen mit Uhrzeit am selben Tag (wie export._aktuell), dann nach Gremium."""
    bis = (date.fromisoformat(stichtag) + timedelta(days=SITZUNGEN_TAGE)).isoformat()
    liste = [{"date": m["date"], "time": m.get("time"), "gremium": m.get("gremium"), "hinweis": m.get("hinweis"),
              "web": m.get("web")}
             for m in zeit.get("meetings") or () if isinstance(m, dict) and _gueltig(m.get("date"))
             and stichtag <= m["date"] <= bis and not absage(m)]
    return sorted(liste, key=lambda m: (m["date"], m["time"] is None, m["time"] or "", m["gremium"] or ""))


def _gruppen(eintraege, schluessel):
    gruppen = defaultdict(list)
    for e in eintraege:
        gruppen[schluessel(e["date"])].append(e)
    return gruppen


def _woche(iso):
    """Montag der Kalenderwoche."""
    d = date.fromisoformat(iso)
    return (d - timedelta(days=d.weekday())).isoformat()


# Symbole wie im Startfenster „Los geht's“ (site/index.html, i-doc, i-calendar, i-external), hier eingebettet: die
# Textseiten laden kein Symbolblatt
SYMBOL = {
    "doc": '<path d="M14 3H6.5A2.5 2.5 0 0 0 4 5.5v13A2.5 2.5 0 0 0 6.5 21h11a2.5 2.5 0 0 0 2.5-2.5V9z"/>'
           '<path d="M14 3v6h6M8 13h8M8 17h5"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "external": '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v4.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 18.5v-11'
                'A1.5 1.5 0 0 1 5.5 6H10"/>',
}


def _symbol(name):
    return (f'<svg class="akts-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{SYMBOL[name]}</svg>')


def _karte_kopf(symbol, titel, zusatz, anker):
    zusatz = f' <span class="akts-zusatz">· {zusatz}</span>' if zusatz else ""
    return (f'<h2 class="akts-h" id="{anker}"><span class="akts-icon">{_symbol(symbol)}</span>'
            f'<span class="akts-h-text">{titel}{zusatz}</span></h2>')


def _anzahl(n, eins, viele):
    return f"{n} {eins}" if n == 1 else f"{n} {viele}"


def _vorlage(v):
    titel = escape(v["name"] or v["reference"])
    kopf = (f'<a class="akts-titel" href="{escape(_map_url(ROOT, v["gebiet"]) + "#" + quote(v["reference"]))}">{titel}</a>'
            if v["gebiet"] else f'<span class="akts-titel">{titel}</span>')
    ort = f'<span class="akts-chip akts-chip-ort">{escape(v["ort"])}</span>' if v["ort"] else ""
    return (f'<li>{kopf}<span class="akts-chips"><span class="akts-chip">{escape(v["paper_type"] or "Vorlage")}</span>'
            f'{ort}<span class="akts-ref">Drucksache {escape(v["reference"])}</span></span></li>')


def _gremium(g):
    """Fehlendes Gremium (export.gremium_der_sitzung: „unbekannt“) in Worten, wie im Startfenster."""
    return escape(g) if g and g != "unbekannt" else "Gremium unbekannt"


def _sitzung(m):
    d = date.fromisoformat(m["date"])
    uhr = f', {escape(m["time"])} Uhr' if m.get("time") else ""
    web = m.get("web") if isinstance(m.get("web"), str) and re.match(r"https?://", m["web"], re.I) else None
    to = "" if web else " · Tagesordnung noch nicht veröffentlicht"
    chip = ('<span class="akts-chips"><span class="akts-chip">laut Sitzungsnamen verschoben</span></span>'
            if m.get("hinweis") == "verschoben" else "")
    link = (f'<a class="akts-to" href="{escape(web)}" target="_blank" rel="noopener" title="Tagesordnung">'
            f'{_symbol("external")}<span class="visually-hidden">Tagesordnung {_gremium(m["gremium"])}, {_date(m["date"])} '
            f'(Ratsinformationssystem, neuer Tab)</span></a>') if web else ""
    return (f'<li class="akts-sitzung"><span class="akts-cal" aria-hidden="true"><b>{d.day}</b>'
            f'{WOCHENTAG[d.weekday()][:2]}</span><span class="akts-body"><span class="akts-name">{_gremium(m["gremium"])}</span>'
            f'<span class="akts-meta">{_tag_text(m["date"])}{uhr}{to}</span>{chip}</span>{link}</li>')


def _quellen(text):
    return akkordeon.absatz(f"{text} {escape(config.NAMENSNENNUNG)}. "
                            f'<a href="{ROOT}data/LICENSE-DATA.md">Lizenzen der Daten</a>.')


def _ende(grenzen, quellen):
    return (akkordeon.mehr("Grenzen", "<ul>" + "".join(f"<li>{g}</li>" for g in grenzen) + "</ul>")
            + akkordeon.mehr("Quellen", _quellen(quellen))
            + f'    <p><a href="{ROOT}">Zur Karte</a> · <a href="{ROOT}begriffe/">Begriffe</a></p>')


def body_neu(vorlagen, heute, liste_da=True):
    """Seite neu-eingereicht/; `liste_da`: False, wenn index.json die Karte „Neu eingereicht“ nicht nennt (Liste der
    Vorlagen ausgesetzt oder nicht aktualisiert, export._aktuell); dann ein Satz statt der Liste."""
    ab = (date.fromisoformat(heute) - timedelta(days=NEU_TAGE - 1)).isoformat()
    if liste_da:
        teile = "".join(f'    <section class="akts-card akts-card-neu">'
                        f'{_karte_kopf("doc", _tag_text(d), _anzahl(len(liste), "Vorlage", "Vorlagen"), "t" + d)}'
                        f'<ul class="akts-liste">{"".join(_vorlage(v) for v in liste)}</ul></section>\n'
                        for d, liste in _gruppen(vorlagen, lambda d: d).items())
        lead = (f"Alle Vorlagen aus ganz Köln mit Datum vom {_date(ab)} bis {_date(heute)} (Stand der Daten), die "
                f"neuesten zuerst: {_anzahl(len(vorlagen), 'Vorlage', 'Vorlagen')}.")
        leer = "" if vorlagen else "    <p>In diesem Zeitraum hat keine Vorlage ein Datum.</p>\n"
    else:
        teile, leer = "", ""
        lead = ("Die Liste der Vorlagen wurde beim letzten Abruf nicht aktualisiert; deshalb fehlen hier die neuen "
                "Vorlagen. Näheres steht im Hinweis zum Datenstand auf der Karte.")
    grenzen = [
        "Grundlage ist das Datum der Vorlage laut Ratsinformationssystem.",
        "Vorlagen, die das Ratsinformationssystem nicht über die OParl-Schnittstelle anbietet (etwa nichtöffentliche), "
        "fehlen.",
        "In Titeln sind Hausnummern ausgelassen, wo die Regeln des Ratsatlas es zum Schutz privater Angaben verlangen.",
        "Der Ort ist das Gebiet, unter dem die Vorlage auf der Karte steht; er ist teils abgeleitet. „stadtweit“ heißt: "
        "ohne erkannten Ortsbezug.",
        "Änderungen nach dem letzten Abruf erscheinen erst mit dem nächsten Abruf; maßgeblich ist das "
        "Ratsinformationssystem der Stadt Köln.",
    ]
    return (f"""    <h1>Neu eingereicht</h1>
    <p class="lead">{lead}</p>
    <p><a class="pb-knopf pb-knopf-leise" href="{ROOT}rss/">Neue Vorlagen abonnieren (Feed)</a></p>
{teile}{leer}"""
            + _ende(grenzen, "Vorlagen: Ratsinformationssystem der Stadt Köln (OParl-Schnittstelle). Orte abgeleitet "
                             "(Ratsatlas Köln)."))


def body_sitzungen(sitzungen, stichtag):
    """Seite naechste-sitzungen/; `stichtag` None, wenn die Liste der Sitzungen beim letzten Abruf nicht aktualisiert
    worden ist (export.sitzungsliste_aktuell): dann ein Satz statt der Liste."""
    if stichtag:
        bis = (date.fromisoformat(stichtag) + timedelta(days=SITZUNGEN_TAGE)).isoformat()

        def kopf(montag, liste):
            sonntag = (date.fromisoformat(montag) + timedelta(days=6)).isoformat()
            return _karte_kopf("calendar", f"Woche vom {_date(montag)[:6]} bis {_date(sonntag)}",
                               _anzahl(len(liste), "Sitzung", "Sitzungen"), "w" + montag)
        teile = "".join(f'    <section class="akts-card akts-card-sitzungen">{kopf(w, liste)}'
                        f'<ul class="akts-liste">{"".join(_sitzung(m) for m in liste)}</ul></section>\n'
                        for w, liste in _gruppen(sitzungen, _woche).items())
        lead = (f"Alle angekündigten Sitzungen von Rat, Ausschüssen, Bezirksvertretungen und weiteren Gremien vom "
                f"{_date(stichtag)} (Stand der Daten) bis {_date(bis)}: {_anzahl(len(sitzungen), 'Sitzung', 'Sitzungen')}.")
        leer = "" if sitzungen else "    <p>In diesem Zeitraum ist keine Sitzung angekündigt.</p>\n"
    else:
        teile, leer = "", ""
        lead = ("Die Liste der Sitzungen wurde beim letzten Abruf nicht aktualisiert; deshalb fehlen hier die nächsten "
                "Sitzungen. Näheres steht im Hinweis zum Datenstand auf der Karte.")
    grenzen = [
        "Der Zeitraum beginnt am Tag des Datenstands; Sitzungen dieses Tages können schon vorbei sein.",
        "Abgesagte Sitzungen fehlen: wenn die Schnittstelle sie als abgesagt kennzeichnet oder der Sitzungsname eine "
        "Absage nennt. „laut Sitzungsnamen verschoben“ heißt: Der Name nennt eine Verschiebung; die Sitzung steht am "
        "Tag laut Schnittstelle.",
        "„Tagesordnung noch nicht veröffentlicht“ steht, solange die Daten keinen Link zur Sitzung im "
        "Ratsinformationssystem enthalten. Steht keine Uhrzeit da, nennt die Schnittstelle keine.",
        "Sitzungen nur für das Digitale Berichtswesen fehlen.",
        "Änderungen nach dem letzten Abruf erscheinen erst mit dem nächsten Abruf; maßgeblich ist das "
        "Ratsinformationssystem der Stadt Köln.",
    ]
    return (f"""    <h1>Nächste Sitzungen</h1>
    <p class="lead">{lead}</p>
    <p><a class="pb-knopf" href="{ROOT}data/export/koeln/termine.ics" download>Alle Termine in den Kalender (.ics)</a></p>
{teile}{leer}"""
            + _ende(grenzen, "Sitzungen und Tagesordnungen: Ratsinformationssystem der Stadt Köln (OParl-Schnittstelle). "
                             "Gremium aus der Organisation der Sitzung, sonst aus dem Sitzungsnamen; Hinweis „verschoben“ "
                             "aus dem Sitzungsnamen (beides abgeleitet)."))


def _laden(pfad):
    return json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else None


def write(site, site_url, page):
    """Schreibt neu-eingereicht/ und naechste-sitzungen/; gibt die Pfade für die Sitemap zurück. Ohne `aktuell` mit
    gültigem `heute` in index.json (Kartenvorschau, keine Karte) keine Seite; ohne suche.json bzw. zeit.json fehlt die
    jeweilige Seite."""
    base = site / "data" / "export" / config.STADT
    index = _laden(base / "index.json") or {}
    aktuell = index.get("aktuell") if isinstance(index.get("aktuell"), dict) else {}
    heute = _gueltig(aktuell.get("heute"))
    if not heute:
        return []
    stichtag = _gueltig(aktuell.get("stichtag"))
    seiten = []
    suche = _laden(base / "suche.json")
    if suche:
        vorlagen = neue_vorlagen(suche, index, heute) if aktuell.get("vorlagen") else []
        seiten.append((NEU_PFAD, "Neu eingereicht: Vorlagen der letzten 30 Tage – Ratsatlas Köln",
                       "Alle neuen Vorlagen aus Rat, Ausschüssen und Bezirksvertretungen der Stadt Köln der letzten 30 "
                       "Tage, nach Tag geordnet.",
                       body_neu(vorlagen, heute, bool(aktuell.get("vorlagen")))))
    zeit = _laden(base / "zeit.json")
    if zeit:
        seiten.append((SITZUNGEN_PFAD, "Nächste Sitzungen: Rat, Ausschüsse, Bezirksvertretungen – Ratsatlas Köln",
                       "Alle angekündigten Sitzungen der Stadt Köln der nächsten 8 Wochen mit Gremium, Uhrzeit und "
                       "Tagesordnung.",
                       body_sitzungen(naechste_sitzungen(zeit, stichtag) if stichtag else [], stichtag)))
    for pfad, titel, beschreibung, body in seiten:
        out = site / pfad / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(site_url, pfad, titel, beschreibung, body, ROOT), encoding="utf-8")
    return [pfad for pfad, *_ in seiten]
