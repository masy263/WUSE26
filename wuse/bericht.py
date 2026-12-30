"""Lokaler HTML-Bericht und Terminalausgabe aus denselben DataFrames.

Die Formatierung findet erst hier statt. Das Journal enthält weiterhin
die ungerundeten Zielwerte und die vollständige Buchungsreihenfolge.
"""

from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd


def zahl(wert, stellen=2):
    """Dezimaldarstellung für den Bericht, mit Gedankenstrich bei fehlenden Werten."""
    return "—" if pd.isna(wert) else f"{wert:.{stellen}f}".replace(".", ",")


def datum(wert):
    """Formatiert einen Zeitstempel oder ein ISO-Datum."""
    return "—" if pd.isna(wert) or not wert else f"{pd.Timestamp(wert):%d.%m.%Y}"


def prozent(faktor):
    """Relatives Regelmaß als Prozentwert mit Vorzeichen."""
    return "—" if pd.isna(faktor) else f"{faktor:+.0%}"


def tabelle(spalten, zeilen):
    """Erzeugt eine HTML-Tabelle. Zellen mit mehreren Zeilen sind Tupel.

    Alle Eingabewerte werden maskiert, auch Kommentare aus dem Journal.
    """
    kopf = "".join(f"<th>{escape(s)}</th>" for s in spalten)
    html = [f'<div class="scroll"><table><thead><tr>{kopf}</tr></thead><tbody>']
    for zeile in zeilen:
        html.append("<tr>")
        for zelle in zeile:
            texte = zelle if isinstance(zelle, tuple) else (zelle,)
            inhalt = "<br>".join(escape(str(t)) for t in texte)
            html.append(f"<td>{inhalt}</td>")
        html.append("</tr>")
    return "".join(html) + "</tbody></table></div>"


def handelsliste(p, status):
    """Liefert die Begründungen für Terminal und Bericht in identischer Form."""
    zeilen = []
    for b in p[p.Status == status].itertuples():
        name = f"{b.Kurz} · {b.Name} · {b.WKN} · Typ {b.Typ}"
        wert = f"Wert {zahl(b.Wert)} € · Ziel {zahl(b.Ziel)} €"
        if status == "Verkauf":
            grenze = f"VK ≥ {zahl(b.VK_grenze)} € ({prozent(b.VK_rel)})"
            aktion = "Komplettverkauf" if b.Typ == "D" else "Teilverkauf"
        else:
            grenze = (f"NK ≤ {zahl(b.NK_regel)} € ({prozent(b.NK_rel)})"
                      f" · effektiv ≤ {zahl(b.NK_eff)} €")
            aktion = "Nachkauf" if status == "Nachkauf" else "Rechnerischer Nachkauf"
        zaehler = f"NK {b.NK}/{int(b.Limit)}"
        if b.Typ != "D":
            zaehler += f" · letzter EK {datum(b.LetzterEK)} · zeitlich frei ab {datum(b.FreiAb)}"
        betrag = f"{aktion} {zahl(b.Betrag)} € · Restwert {zahl(b.Rest)} €"
        zeilen.append((name, wert, grenze, zaehler, betrag, b.Grund))
    return zeilen


def titelzeilen(p):
    """Stammdaten, Bewertung, relative und absolute Grenzen je Titel."""
    for b in p.itertuples():
        zaehler = "—" if pd.isna(b.NK) else f"{b.NK}/{int(b.Limit)}"
        dd = f"{zahl(b.DD)} € gebucht" if pd.notna(b.DD) else yahoo_dd(b)
        yield [
            (b.Name, f"{b.Kurz} · {b.WKN} · {b.Symbol}"),
            (b.Typ, f"{b.Branche} {b.Region}"),
            (zahl(b.N, 6), datum(b.Erstkauf)),
            (zahl(b.Kurs, 4), datum(b.Kursdatum)),
            (zahl(b.Wert), zahl(b.IVST)),
            dd,
            zahl(b.Ziel),
            (prozent(b.NK_rel), zahl(b.NK_regel), zahl(b.NK_eff)),
            (prozent(b.VK_rel), zahl(b.VK_grenze)),
            (zaehler, datum(b.LetzterEK), datum(b.FreiAb)),
            (b.Status, b.Grund),
        ]


def yahoo_dd(b):
    """Die Yahoo-Ausschüttungen beziehen sich auf einen Anteil."""
    if pd.isna(b.YahooDD):
        return "—"
    return f"{zahl(b.YahooDD, 4)} € je Anteil"


def dividenden(p):
    """Buchungen haben Vorrang. Yahoo liefert Ausschüttungen pro Anteil."""
    for b in p.itertuples():
        if pd.notna(b.DD):
            quelle = "DD · Depot"
            betrag = f"{zahl(b.DD365)} € gesamt"
            letzter = datum(b.DDdatum)
        elif pd.notna(b.YahooDD):
            quelle = "Yahoo Finance"
            betrag = yahoo_dd(b)
            letzter = datum(b.YahooDatum)
        else:
            quelle = "Keine Daten"
            betrag = letzter = "—"
        yield [b.Kurz, b.Name, b.WKN, quelle, zahl(b.DD), betrag, letzter,
               b.Quelle if pd.notna(b.Quelle) else "—", b.Abruf if pd.notna(b.Abruf) else "—",
               b.Abruffehler if pd.notna(b.Abruffehler) else ""]


def transaktionen(j):
    """Bestand und Ziel gelten nach der Buchung. DD-Mengen bleiben sichtbar."""
    for b in j.itertuples():
        titel = (b.Name, f"{b.Kurz} · {b.WKN} · Typ {b.Typ}") if b.WKN else "Depot"
        menge = zahl(float(b.Menge), 6) if b.Menge else "—"
        kurs = f"{b.Kurs} {b.WRG}" if b.Kurs else "—"
        hinweis = "DD-Menge ≠ Bestand" if b.Abweichung else ""
        yield [(b.Nr, datum(b.Datum)), titel, (b.Buchung, menge, kurs),
               zahl(b.Cent / 100), zahl(b.N, 6) if b.WKN else "—", zahl(b.Ziel),
               (zahl(b.NK, 0), datum(b.FreiAb)), zahl(b.IVST), zahl(b.Gesamt),
               (b.Kommentar, hinweis)]


def matrixzeilen(m):
    """Soll, Ist und Fehlbetrag. Positives Vorzeichen bedeutet Untergewicht."""
    for b in m.itertuples():
        yield [b.Branche, b.Region, zahl(b.Soll), zahl(b.Ist), zahl(b.Luecke),
               zahl(b.Fehlbetrag), b.Titel or "—"]


def ausgeben(pfad, jetzt, p, j, m, regeln, minimum, monate, start, wachstum):
    """Schreibt einen vollständigen Bericht und die wichtigsten Listen ins Terminal."""
    aktiv = p[p.N > 0]
    aktien = aktiv[aktiv.Typ != "ETF"]
    warnungen = []
    alt = aktiv[(aktiv.Quelle != "Yahoo Finance") | (aktiv.Abruffehler != "")
                | (aktiv.Kursdatum < (jetzt - pd.Timedelta(days=4)).date().isoformat())]
    if len(alt):
        warnungen.append("Kurse prüfen – alte oder fehlende Daten für " + ", ".join(alt.Kurz))
    if m.Ist.isna().any():
        warnungen.append("Marktwertmatrix ohne Rangfolge – Aktienkurse fehlen oder kein Bestand.")
    if j.Abweichung.any():
        warnungen.append(f"{j.Abweichung.sum()} DD-Buchungen mit abweichender Stückzahl")
    fehlt = aktiv[aktiv.YahooDD.isna() & aktiv.DD.isna()]
    if len(fehlt):
        warnungen.append("Dividenden fehlen für " + ", ".join(fehlt.Kurz))

    print(f"\nWUSE    {jetzt:%d.%m.%Y %H:%M}    {len(aktiv)} Positionen"
          f"    {len(j)} Buchungen    IVST {zahl(j.Gesamt.iloc[-1])} €")
    for warnung in warnungen:
        print("! " + warnung)
    teile = [KOPF, f"<h1>WUSE · Portfolioanalyse</h1><p>{jetzt:%d.%m.%Y %H:%M} · "
             f"{len(aktiv)} offene Positionen · {len(j)} Buchungen · "
             f"IVST {zahl(j.Gesamt.iloc[-1])} €</p>"]
    if aktiv.Wert.notna().all():
        etfs = aktiv[aktiv.Typ == "ETF"]
        teile.append(f"<p>Depotwert {zahl(aktiv.Wert.sum())} € · Aktien {zahl(aktien.Wert.sum())} € "
                     f"· ETF {zahl(etfs.Wert.sum())} € · gebuchte Dividenden {zahl(p.DD.sum())} €</p>")
    teile.extend(f'<p class="warn">{escape(w)}</p>' for w in warnungen)
    teile.append('<nav><a href="#handel">Handel</a><a href="#matrix">Diversifikation</a>'
                 '<a href="#titel">Titel</a><a href="#dd">Dividenden</a>'
                 '<a href="#journal">Transaktionen</a><a href="#regeln">Regeln</a></nav>')
    teile.append('<h2 id="handel">Handel</h2>')
    for status in ("Verkauf", "Nachkauf", "Gesperrt", "Kurs fehlt"):
        liste = handelsliste(p, status)
        ueberschrift = f"{status} ({len(liste)})"
        print(f"\n{ueberschrift}")
        teile.append(f"<h3>{ueberschrift}</h3>")
        if status == "Nachkauf":
            hinweis = "Vor jedem Nachkauf Ursachen und Unternehmensrisiken mit KI prüfen."
            print(hinweis)
            teile.append(f"<p>{hinweis}</p>")
        for zeile in liste:
            print("  " + zeile[0])
            print("    " + " · ".join(zeile[1:3]))
            print("    " + " · ".join(zeile[3:5]))
            if zeile[5]:
                print("    " + zeile[5])
            teile.append("<article>" + "<br>".join(escape(t) for t in zeile if t) + "</article>")

    korrekturen = m[m.Korrektur != 0]
    if not korrekturen.empty:
        print("\nSollkorrekturen aus diversifikation.txt")
        for b in korrekturen.itertuples():
            print(f"  {b.Region}, {b.Branche} {b.Korrektur:+d}    "
                  f"{zahl(b.Basis)} % → {zahl(b.Soll)} %")
    top = m[m.Luecke > 0].nlargest(10, "Luecke")
    print("\nDiversifikation · größte Lücken nach Aktienwert")
    print("  Branche Region    Soll %    Ist %   Lücke pp    Fehlbetrag €")
    for b in top.itertuples():
        print(f"  {b.Branche:7} {b.Region:6} {zahl(b.Soll):>8} {zahl(b.Ist):>8}"
              f" {zahl(b.Luecke):>10} {zahl(b.Fehlbetrag):>14}")
    spalten = ["Branche", "Region", "Soll %", "Ist %", "Lücke pp", "Fehlbetrag €", "Bestand"]
    teile.append('<h2 id="matrix">Diversifikation</h2><p>Basis sind die gehaltenen Aktien '
                 'einschließlich Typ D. Die Lücke entspricht Soll minus Ist in Prozentpunkten. '
                 'Der Fehlbetrag bezieht sich auf den heutigen Aktienwert.</p>')
    if not korrekturen.empty:
        teile.append("<h3>Sollkorrekturen aus diversifikation.txt</h3>"
                     "<p>Eine Position entspricht einem Prozentpunkt im Zielraster "
                     "mit 100 Sollpositionen. Die Korrekturen gelten für alle "
                     "folgenden Auswertungen der Matrix.</p>")
        teile.append(tabelle(["Region", "Branche", "Basis %", "Positionen", "Soll %", "Ist %"],
                             [[b.Region, b.Branche, zahl(b.Basis), f"{b.Korrektur:+d}",
                               zahl(b.Soll), zahl(b.Ist)] for b in korrekturen.itertuples()]))
    teile.append("<h3>Top 10 nach Marktwert</h3>")
    teile.append(tabelle(spalten, matrixzeilen(top)))
    teile.append("<h3>Alle Branchen und Regionen</h3>")
    teile.append(tabelle(spalten, matrixzeilen(m)))
    teile.append("<h3>Regionen und Branchen</h3><p>Das Strategiepapier sieht für die "
                 "übergeordneten Gewichte ein Toleranzband von ±5 Prozentpunkten vor. "
                 "Die Abweichung zeigt den heutigen Stand.</p>")
    summen = []
    for achse in ("Region", "Branche"):
        for name, gruppe in m.groupby(achse, sort=False):
            soll = gruppe.Soll.sum()
            ist = gruppe.Ist.sum(min_count=1)
            summen.append([achse, name, zahl(soll), zahl(ist), zahl(ist - soll)])
    teile.append(tabelle(["Ebene", "Kürzel", "Soll %", "Ist %", "Ist − Soll pp"], summen))
    teile.append("<h3>Aktien nach Typ</h3>")
    gruppen = aktien.groupby("Typ").Wert.sum().reindex(regeln.index, fill_value=0)
    typzeilen = []
    for typ, wert in gruppen.items():
        ist = wert / gruppen.sum() * 100 if m.Ist.notna().all() else float("nan")
        typzeilen.append([typ, regeln.at[typ, "Soll"], zahl(ist), zahl(ist - regeln.at[typ, "Soll"])])
    teile.append(tabelle(["Typ", "Soll %", "Ist %", "Ist − Soll pp"], typzeilen))

    teile.append('<h2 id="titel">Alle Titel</h2><p>Beträge in EUR. Die effektive '
                 'NK-Grenze berücksichtigt den Mindestbetrag. Das Datum der Freigabe '
                 'bezieht sich auf die Zeitfrist. Der Zähler kann einen Kauf weiterhin sperren.</p>')
    teile.append(tabelle(["Name / Kurz · WKN · Symbol", "Typ / Branche Region", "Anteile / Erstkauf",
                          "Kurs / Kursdatum", "Wert / IVST", "DD gesamt / Yahoo 365 Tage",
                          "Ziel", "NK % / Regel / effektiv",
                          "VK % / Grenze", "NK / letzter EK / frei ab", "Status"], titelzeilen(p)))
    teile.append('<h2 id="dd">Dividenden und Kursquellen</h2><p>DD gesamt umfasst alle '
                 'gebuchten Dividenden in EUR. Bei fehlenden DD-Buchungen steht die '
                 'Yahoo-Summe pro Anteil für die letzten 365 Tage bis zum Kursabruf. '
                 'Die letzte Zahlung ist bei Yahoo das Ausschüttungsdatum aus der Kurshistorie.</p>')
    teile.append(tabelle(["Kurz", "Name", "WKN", "DD-Quelle", "DD gesamt €", "365 Tage",
                          "Letzte DD", "Kursquelle", "Abruf", "Fehler"], dividenden(p)))

    teile.append('<h2 id="journal">Transaktionen</h2><p>Alle Zeilen in Buchungsreihenfolge. '
                 'Bestand, Ziel und Zähler gelten unmittelbar nach der Buchung. '
                 'IVST addiert die vorzeichenbehafteten EUR-Beträge aus Pos je WKN und '
                 'für das ganze Depot, einschließlich DD und GB. Gebuchte DD-Mengen '
                 'können vom Bestand am Zahlungstag abweichen.</p>')
    teile.append(tabelle(["Nr. / Datum", "Titel", "Art / Menge / Kurs", "Pos €", "Bestand",
                          "Ziel €", "NK / frei ab", "IVST Titel €", "IVST Depot €",
                          "Kommentar / Hinweis"], transaktionen(j)))

    teile.append(f'<h2 id="regeln">Rechenweg</h2><p>Aktien starten bei {start} €. '
                 f'An jedem Jahrestag des Erstkaufs wächst das Ziel um {wachstum:.0%}. '
                 'Ein Verkauf von Typ A erhöht das Ziel zusätzlich. Bei vollständigem '
                 'Verkauf endet die Position. Bei Wiedereröffnung beginnt die Rechnung neu.</p>'
                 f'<p>Jeder EK sperrt weitere Nachkäufe für {monate} Kalendermonate. '
                 'Der Erstkauf startet bei NK 0. Jeder weitere EK zählt einmal. '
                 'Jeder VK setzt den Zähler zurück. Die Frist läuft ab dem letzten EK.</p>'
                 f'<p>Nachkaufbetrag = Kaufanteil × (Ziel − Wert). Mindestens {minimum} €. '
                 'Effektive NK-Grenze = kleinerer Wert aus relativer Schwelle und '
                 'Ziel minus Mindestbetrag geteilt durch Kaufanteil. '
                 'Verkaufsbetrag = Wert − Ziel × Restfaktor. Die Beträge gelten '
                 'vor Kosten und Steuern. Vergleiche erfolgen vor der Anzeigerundung.</p>')
    teile.append(tabelle(["Typ", "NK", "VK", "NK-Limit", "Kaufanteil", "Restfaktor"],
                         [[typ, prozent(r.NK_rel), prozent(r.VK_rel), int(r.Limit),
                           f"{r.Kaufanteil:.0%}", f"{r.Restfaktor:.0%}"]
                          for typ, r in regeln.iterrows()]))
    teile.append("<p>Die Eingaben stehen in pfioParam.md und pfioTransactionInput.md. "
                 "Die Typen stammen aus den aktuellen Stammdaten. ETF haben keine "
                 "Aktienregeln. Die Matrixbasis ist das Produkt aus Regionsanteil "
                 "und normiertem Mittelwert des Branchenintervalls wie in alt/261004_matrixCalc.ipynb. "
                 "Das Soll ergibt sich aus der Basis plus den Korrekturen aus diversifikation.txt.</p>"
                 "</main></body></html>")
    with NamedTemporaryFile("w", dir=pfad.parent, encoding="utf-8", delete=False) as tmp:
        tmp.write("\n".join(teile))
    Path(tmp.name).replace(pfad)
    print(f"\nBericht {pfad}")


KOPF = """<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>WUSE · Portfolioanalyse</title>
<style>
body { font: 15px/1.5 system-ui, sans-serif; color: #172f39; background: #f7f8f6; margin: 0 }
main { margin: auto; max-width: 1500px; padding: 1.5rem 3vw }
h1,h2,h3 { line-height: 1.2; margin: 1.4em 0 .5em }
h2 { scroll-margin-top: 4rem; border-bottom: 2px solid #29766c; padding-bottom: .35em }
p { max-width: 90ch }
nav { position: sticky; top: 0; background: #163d44; padding: .8rem; z-index: 1 }
a { color: white; margin-right: 1.4rem }
article { background: white; border-left: 4px solid #29766c; padding: .8rem; margin-bottom: .5rem }
.warn { color: #833915; font-weight: 600 }
.scroll { overflow: auto; max-height: 72vh; margin-bottom: 1.5rem }
table { background: white; border-spacing: 0; width: 100%; font-size: .88rem;
        font-variant-numeric: tabular-nums }
th,td { text-align: left; vertical-align: top; white-space: nowrap; padding: .6em .8em;
        border-bottom: 1px solid #dce5e3 }
th { position: sticky; top: 0; background: #dceae6 }
tr:nth-child(even) { background: #f1f5f4 }
tr:hover { background: #fff3d4 }
input { font: inherit; margin: .4rem 0 1rem; padding: .4rem; width: min(25rem, 85%) }
@media print { .scroll {overflow: visible; max-height: none} nav,input {display: none}
               th,td {white-space: normal} table {font-size: 8pt} }
</style>
<script>
document.addEventListener("DOMContentLoaded", function () {
  for (const id of ["titel", "dd", "journal"]) {
    const heading = document.getElementById(id)
    const rows = heading.parentElement.querySelector("#" + id + " ~ .scroll").querySelectorAll("tbody tr")
    const input = document.createElement("input")
    input.type = "search"
    input.placeholder = "Name, Kürzel, WKN oder Text suchen"
    input.setAttribute("aria-label", heading.textContent + " filtern")
    heading.nextElementSibling.after(input)
    input.addEventListener("input", function () {
      const query = input.value.toLowerCase().trim()
      for (const row of rows) row.hidden = !row.textContent.toLowerCase().includes(query)
    })
  }
})
</script></head><body><main>"""
