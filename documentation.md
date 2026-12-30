# WUSE-Portfolioanalyse – Softwaredokumentation

Die Analyse verbindet die Buchhaltung, das Regelwerk für Aktien und die Diversifikationsmatrix in einem Python-Lauf. Die [README](README.md) beschreibt die Bedienung. Dieses Dokument erklärt, wie eine Buchung zum heutigen Bestand, zum Zielwert und schließlich zu einem Handelssignal führt.

## 1. Anforderungen und Umsetzung

| Anforderung | Umsetzung | Stelle im Code |
| --- | --- | --- |
| Ein vollständiger Bericht für alle Titel | Eine lokale HTML-Datei mit Stammdaten, Kurs, Bestand, Ziel, Schwellen, Dividenden und Status je WKN. Auch geschlossene Positionen bleiben sichtbar. | [bericht.py](wuse/bericht.py) · `titelzeilen`, `dividenden`, `ausgeben` |
| Eigenen Dividenden Vorrang geben | Alle DD-Buchungen je WKN werden in EUR summiert. Bei fehlender DD-Historie zeigt der Bericht die Yahoo-Ausschüttungen je Anteil. | [portfolio_analyse.py](portfolio_analyse.py) · `buchhaltung`, [markt.py](wuse/markt.py) · `yahoo) |
| Handelssignale mit Begründung ausgeben | Eigene Terminalabschnitte für Verkäufe und Nachkäufe mit Typ, Positionswert, Ziel, Schwellen, Zähler, Frist und Betrag. | `handel`, `handelsliste` |
| Verhinderte Nachkäufe sichtbar machen | Die Liste **Gesperrt** enthält alle zutreffenden Gründe und den rechnerischen Kaufbetrag. | `handel`, `handelsliste` |
| Diversifikation prüfen | 56 Kombinationen aus Branche und Region. Die Top 10 folgen der größten Untergewichtung nach Marktwert. | `diversifikation`, `ausgeben` |
| Zielvorgaben individuell korrigieren | Eine Textdatei verschiebt ganze Sollpositionen. Die Korrektur fließt in die Matrix, die Summen und die Rangliste ein. | `korrekturen_einlesen`, [diversifikation.txt](diversifikation.txt) |
| Jede Transaktion nachvollziehbar darstellen | Eine mehrzeilige Tabellenzeile je Buchung mit Bestand, Ziel, Zähler und kumulierter IVST je Titel und Depot. | `buchhaltung`, `transaktionen` |
| Einfache, überprüfbare Berechnung | Tabellen mit pandas, benannte Funktionen, eine gemeinsame Regeltabelle und eine chronologische Schleife für die Zustandsänderungen. | [portfolio_analyse.py](portfolio_analyse.py) |

### Fachliche Grundlagen

- Das [Strategiepapier](260516_WUSE_strategiepapier.md) liefert die Typen A bis D, die Handelsregeln, die Regionen und die Branchen.
- Das [Matrix-Notebook](alt/261004_matrixCalc.ipynb) liefert die Berechnung der Sollgewichte und die Rangfolge nach Marktwert.
- Die [Diversifikationsübersicht](260916_PortfolioDiversifikation.md) liefert die Bezugsgröße von 100 Sollpositionen für manuelle Korrekturen.
- Die [Bestandsaufnahme der früheren Ansätze](261212_automatisierungSystematik.md) beschreibt Unterschiede zwischen Strategiepapier, Skripten und Notebook.

Die Analyse liest die Regeln aus dem Python-Code. Die genannten Papiere und das Notebook dienen als fachliche Referenz. Änderungen am Text des Strategiepapiers erfordern eine entsprechende Änderung der Parameter im Code.

### Geklärte Entscheidungen

| Frage | Festgelegte Regel |
| --- | --- |
| Wann steigt der Zielwert? | Am Jahrestag des Erstkaufs um 6 % auf das bisherige Ziel. |
| Was geschieht nach einem Nachkauf bei Typ C? | Der Kaufbetrag entspricht der halben tatsächlichen Lücke. Das Ziel bleibt erhalten. |
| Wann beginnt die Sperrfrist? | Mit jedem Kauf einschließlich Erstkauf. Die Frist beträgt drei Kalendermonate. |
| Welche Rangliste zählt? | Die zehn größten Untergewichte nach Marktwert. |
| Wie wird eine Sollposition verrechnet? | Ein Prozentpunkt im festen Raster von 100 Sollpositionen. |

Für Typ A gilt die Zielerhöhung um 10 % bei einem Verkauf. Typ D wird bei Erreichen der Verkaufsschwelle vollständig verkauft. Beide Regeln folgen dem Strategiepapier.

## 2. Aufbau und Datenfluss

Der Einstieg ist [portfolio_analyse.py](portfolio_analyse.py) im Projektverzeichnis. Die Hilfsfunktionen liegen im Python-Paket [wuse/](wuse/). Die früheren Skripte und Notebooks liegen in [alt/](alt/). Die Funktion `main()` verarbeitet die Kommandozeile, ermittelt den Zeitpunkt des Laufs und ruft `analyse()` auf. Die Berechnung liefert drei DataFrames. Erst danach erzeugt `ausgeben()` die Terminal- und HTML-Ausgabe.

```text
pfioParam.md ───────────────┐
                            ├─ einlesen ── buchhaltung ── Journal j
pfioTransactionInput.md ────┘                    │
                                                 └─ Titel mit Bestand
                                                       │
Yahoo Finance / lokaler Cache ── marktdaten ───────────┤
                                                       ▼
                                              handel ──── Portfolio p
                                                       │
diversifikation.txt ── korrekturen_einlesen ───────────┤
                                                       ▼
                                         diversifikation ── Matrix m

                p, j, m ── ausgeben ── Terminal und portfolio_analyse.html
```

| Modul | Aufgabe |
| --- | --- |
| [helperFunctions.py](wuse/helperFunctions.py) | Der vorhandene Markdown-Parser liest die beiden Tabellen als Zeichenketten. |
| [portfolio_analyse.py](portfolio_analyse.py) | Eingabeprüfung, Buchhaltung, Zielwert, Signale, Matrix und Kommandozeile |
| [markt.py](wuse/markt.py) | Yahoo-Abfrage, lokale Speicherung und Rückgriff auf vorhandene Kurse |
| [bericht.py](wuse/bericht.py) | Formatierung und Darstellung der berechneten Daten |

Die früheren Skripte nutzen das Projektverzeichnis für Daten und Ausgaben. Die alten Notebooks mit Dateizugriff erwarten als Arbeitsverzeichnis das Projektverzeichnis oder dessen Unterordner `alt/`. Das Matrix-Notebook liest weiterhin die ältere Datei `portfolioOutput.md`.

Die Fachlogik ist in Funktionen aufgebaut. Ein DataFrame lässt sich wie eine Tabelle mit benannten Spalten lesen. Jede Zeile hat eine feste Bedeutung. Die kumulierten Summen berechnet pandas für ganze Spalten. Für den Nachkaufzähler und die Wiedereröffnung ist der vorherige Zustand wichtig. Dafür läuft eine Schleife über die Buchungen eines Titels.

Der Datenfluss lässt sich im Notebook an jeder Stelle untersuchen. Beispielsweise liefert `buchhaltung()` den Bestand und das Ziel bereits vor dem ersten Kursabruf. Ein fehlender Kurs kann deshalb die Buchhaltung eines Titels nicht verändern.

## 3. Eingaben und Prüfung

### Stammdaten

[pfioParam.md](pfioParam.md) enthält pro Titel genau eine Zeile. Die WKN ist der Schlüssel für die Buchhaltung. Das Symbol dient ausschließlich der Zuordnung der Marktdaten. `Kurz` ist die lesbare Bezeichnung in der Matrix.

Der Parser aus `helperFunctions.py` liest Zeilen, die mit einem senkrechten Strich beginnen. Die erste Tabellenzeile liefert die Spaltennamen. Die zweite Zeile wird als Markdown-Trennzeile übersprungen. Die restlichen Zeilen ergeben die Daten. Leerzeichen an den Zellrändern werden entfernt.

`einlesen()` prüft die WKN auf Eindeutigkeit und sechs Zeichen aus `A–Z` oder `0–9`. Name, Kürzel und Symbol müssen ausgefüllt sein. Bei Aktien werden Branche und Region gegen die gültigen Kürzel geprüft. ETF dürfen beide Felder leer lassen.

Der Typ stammt aus den heutigen Stammdaten. Bei einer Änderung von B auf A berechnet das Skript auch ältere Verkäufe mit den Regeln für A. Für eine zeitabhängige Typzuordnung müsste das Journal die jeweiligen Typwechsel mit Datum enthalten.

### Buchungsjournal

[pfioTransactionInput.md](pfioTransactionInput.md) enthält die Vorgänge in zeitlicher Reihenfolge. Das Skript vergibt die laufende Nummer `Nr` ab 1. Das Datum wird aus `JJMMTT` eingelesen. Für gleich datierte Vorgänge gilt die Reihenfolge der Zeilen.

Die Spalte `Typ` hat in den Eingabedateien zwei Bedeutungen. Im Journal wird sie beim Einlesen in `Buchung` umbenannt. Die Menge aus `N` heißt anschließend `Menge`. Der Name `N` steht ab der Bestandsrechnung für die gehaltenen Anteile nach dem Vorgang.

Der Abgleich erfolgt über die WKN. `merge(..., how="left")` ergänzt Namen, Kürzel und Titeltyp zu jeder Buchung. Eine GB ohne WKN bleibt dabei als Depotbuchung erhalten.

| Buchungsart | Mengenwirkung | Geldfluss | Wirkung auf den Zähler |
| --- | ---: | --- | --- |
| EK | +Menge | negativ | Erstkauf startet bei 0, weiterer Kauf erhöht um 1 |
| VK | −Menge | positiv | setzt auf 0 |
| DD | 0 | gebuchter EUR-Betrag | unverändert |
| GB | 0 | gebuchter EUR-Betrag | unverändert |

Das Skript prüft die Reihenfolge, die zulässigen Buchungsarten, die WKN und positive Mengen bei EK, VK und DD. EK und VK brauchen einen positiven EUR-Kurs und das passende Vorzeichen bei `Pos`. Eine Buchung in der Zukunft oder ein negativer Bestand führt zum Abbruch. Die Buchhaltung übernimmt gebuchte Transaktionen auch dann, wenn ihr Betrag oder Zeitpunkt von der heutigen Strategie abweicht.

### Betrag und Menge als ganze Zahlen

Dezimalbrüche wie 0,1 lassen sich in binären Gleitkommazahlen oft nur näherungsweise darstellen. Bei vielen Buchungen könnte dadurch ein winziger Restbestand entstehen. `ganzzahl()` liest den Dezimaltext mit `Decimal` und skaliert ihn vor dem Summieren.

| Eingabe | Interne Spalte | Beispiel |
| --- | --- | --- |
| `Pos` in EUR | `Cent` | `-60.13` wird zu −6013 Cent |
| `Menge` in Anteilen | `Mio` | `8.420000` wird zu 8 420 000 Millionstel Anteilen |

Ein Bruchteil eines Cents oder eines Millionstels Anteils führt zu einer Fehlermeldung. Die Rückrechnung in EUR und Anteile erfolgt nach dem Summieren.

## 4. Buchhaltung

### Bestand pro WKN

Für jede Buchung gilt

```text
Bestand nach Buchung = Bestand davor + Vorzeichen × Menge
Vorzeichen           = +1 bei EK, −1 bei VK, 0 bei DD und GB
```

Im Code entspricht das einer Multiplikation der Mengenspalte mit dem Vorzeichen und einer kumulierten Summe je WKN. `groupby("WKN").cumsum()` führt für jeden Titel einen eigenen laufenden Summenzähler. Die ursprüngliche Reihenfolge der Zeilen bleibt erhalten.

Eine DD kann sich auf einen früheren Bestand beziehen. Deshalb vergleicht das Skript die angegebene Menge mit dem Bestand am Buchungstag und setzt bei einer Differenz `Abweichung` auf wahr. Die Angabe bleibt im Journal sichtbar. Der Bestand ergibt sich ausschließlich aus EK und VK.

### IVST je Titel und Depot

IVST ist hier die vorzeichenbehaftete Summe der tatsächlichen Zahlungsströme aus `Pos`. Die Rechnung übernimmt den Wert aus der Abrechnung. Kurs mal Menge kann wegen Gebühren, Steuern und Währungsumrechnung davon abweichen.

```text
IVST Titel = Summe aller Pos dieser WKN bis einschließlich der aktuellen Zeile
IVST Depot = Summe aller Pos aller WKN und aller Depotbuchungen bis zu dieser Zeile
```

Bei einer GB ohne WKN bleibt die Titelspalte leer. Ihr Betrag fließt in die Depotsumme ein. Bei einer GB mit WKN fließt er in beide Summen ein. Nach einem vollständigen Verkauf läuft die Geldhistorie der WKN weiter. Das gilt auch bei einem späteren Wiedereinstieg.

Ein negativer IVST bedeutet, dass bisher mehr Geld abgeflossen als zurückgeflossen ist. Der Marktwert ergibt sich separat aus dem heutigen Bestand und Kurs. Für das Handelsregelwerk zählen Marktwert und Zielwert.

### Beispiel Leifheit

Die WKN `646450` zeigt den Zusammenhang zwischen Menge, Geldfluss und Ziel. Die Werte stammen aus dem Journal. Die Buchungsnummern hängen von der jeweiligen Fassung der Datei ab.

| Datum | Art | Menge | Pos | Bestand danach | IVST Titel | Ziel danach | NK |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 09.12.2025 | EK | 20,000000 | −303,00 € | 20,000000 | −303,00 € | 300 € | 0 |
| 08.06.2026 | DD | 20,000000 | +17,67 € | 20,000000 | −285,33 € | 300 € | 0 |
| 12.10.2026 | EK | 9,578125 | −107,32 € | 29,578125 | −392,65 € | 300 € | 1 |

Das Ziel steht am 12.10.2026 noch bei 300 €. Erst am 09.12.2026 erreicht die Position ihren ersten Jahrestag. Ab dann beträgt ihr Ziel 318 €. Die historische Zeile behält den damals gültigen Wert. Das Datum des nächsten zeitlich zulässigen Nachkaufs ist der 12.01.2027. Der Zähler für Typ C steht bereits bei 1 von 1.

## 5. Zielwert, Zähler und Zeitfrist

### Zielwert

Eine neue Aktienposition startet mit 300 €. Der erste tatsächlich gezahlte Betrag kann davon abweichen. Die Funktion `zielwert()` verwendet das Eröffnungsdatum, das Berechnungsdatum und den Faktor aus Verkäufen.

```text
Zielwert = 300 € × 1,06^volle_Jahre × Verkaufsfaktor
```

Für Typ A ist der Verkaufsfaktor bei einer offenen Position gleich `1,10^Anzahl_der_Verkäufe`. Für B, C und D bleibt er bei 1. Die Erhöhung bei A wird durch eine gebuchte VK-Zeile ausgelöst. Ein bloßes Verkaufssignal verändert die Historie nicht.

Die Zahl voller Jahre ergibt sich aus der Differenz der Jahreszahlen. Liegt der Jahrestag im aktuellen Jahr noch in der Zukunft, zieht die Funktion ein Jahr ab. Bei einem Erstkauf am 29. Februar gilt in einem Nichtschaltjahr der 28. Februar.

Beispiel für Typ A nach zwei vollen Jahren und einem Teilverkauf.

```text
300 € × 1,06² × 1,10 = 370,788 €   →   Anzeige 370,79 €
```

Das Skript berechnet das Ziel für jede Buchung und zusätzlich für den heutigen Stichtag. Dadurch wird ein Jahrestag auch ohne neue Buchung berücksichtigt.

### Zustandswechsel

Für jede WKN hält die Schleife vier Werte im Speicher. `beginn` steht für die Eröffnung der aktuellen Position, `nk` für die Zahl der Nachkäufe, `faktor` für die Zielanpassungen und `frei_ab` für das Ende der Frist.

- **Eröffnung** – Wenn der Bestand nach einem EK genau der Kaufmenge entspricht, war er vorher null. Die Rechnung beginnt mit dem aktuellen Datum, NK 0 und Faktor 1.
- **Nachkauf** – Ein EK bei bestehendem Bestand erhöht den Zähler um eins und verschiebt die Frist.
- **Teilverkauf** – Jeder VK setzt den Zähler auf null. Bei Typ A erhöht er zusätzlich das Ziel. Die Frist bleibt an den letzten EK gebunden.
- **Vollständiger Verkauf** – Der Bestand fällt auf null. Die Position hat danach kein aktives Ziel. Bei einer Wiedereröffnung beginnen Ziel, Zähler und Frist neu.
- **DD und GB** – Die Zahlungen verändern weder den Zähler noch den Verkaufsfaktor. Ein zwischenzeitlich erreichter Jahrestag wirkt sich auf den angezeigten Zielwert aus.

### Zeitliche Sperre

Jeder EK startet eine Sperre von drei Kalendermonaten. Das Skript verwendet `pd.DateOffset(months=3)`. Der erste zulässige Tag ist das errechnete Datum selbst. Der 31. Januar führt beispielsweise zum 30. April.

Die Zeitregel verhindert auch einen weiteren Nachkauf am selben Tag. Die Regel bezieht sich auf den einzelnen Titel. Ein Verkauf hebt eine noch laufende Zeitfrist nicht auf. Umgekehrt setzt der Ablauf der Frist den Nachkaufzähler nicht zurück.

## 6. Handelsregeln

Die Parameter stehen am Anfang von [portfolio_analyse.py](portfolio_analyse.py). Die Prozente in `REGELN` sind als Faktoren gespeichert. Beispielsweise steht `-0.16` für eine Abweichung von −16 %.

| Typ | NK relativ | VK relativ | NK-Limit | Kaufanteil an der Lücke | Restfaktor nach VK | Sollanteil am Aktienwert |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | −16 % | +50 % | 3 | 100 % | 110 % | 50 % |
| B | −12 % | +25 % | 2 | 100 % | 100 % | 35 % |
| C | −10 % | +20 % | 1 | 50 % | 100 % | 15 % |
| D | — | +25 % | 0 | — | 0 % | 0 % |

Die Namen `NK_rel`, `VK_rel`, `Limit`, `Kaufanteil`, `Restfaktor` und `Soll` entsprechen den Spalten der Regeltabelle. Das `Soll` dieser Tabelle meint das Typgewicht. In der Diversifikationsmatrix steht `Soll` für das Gewicht einer Kombination aus Branche und Region.

### Marktwert und Schwellen

```text
Wert              = Anzahl × EUR-Kurs
NK-Regelgrenze    = Ziel × (1 + NK_rel)
NK-Betrag         = Kaufanteil × (Ziel − Wert)
NK-Mindestgrenze  = Ziel − 50 € / Kaufanteil
NK-effektiv       = Minimum aus NK-Regelgrenze und NK-Mindestgrenze
VK-Grenze         = Ziel × (1 + VK_rel)
VK-Restwert       = Ziel × Restfaktor
VK-Betrag         = Wert − VK-Restwert
```

Die Mindestgrenze folgt aus der Bedingung, dass der Kaufbetrag mindestens 50 € betragen muss. Für Typ C muss die gesamte Lücke deshalb mindestens 100 € betragen. Der Restwert bezeichnet den rechnerischen Positionswert unmittelbar nach dem vorgeschlagenen Vorgang zum selben Kurs.

| Typ bei 300 € Ziel | NK-Regelgrenze | NK-effektiv | VK-Grenze | VK-Restwert |
| --- | ---: | ---: | ---: | ---: |
| A | 252 € | 250 € | 450 € | 330 € |
| B | 264 € | 250 € | 375 € | 300 € |
| C | 270 € | 200 € | 360 € | 300 € |
| D | — | — | 375 € | 0 € |

Bei Typ A und einem Wert von 450 € ergibt sich ein Verkauf von 120 €. Erst die spätere VK-Buchung erhöht das Ziel auf 330 €. Bei Typ C und einem Wert von 200 € beträgt der Kauf 50 €. Der anschließende Wert liegt rechnerisch bei 250 €, das Ziel weiterhin bei 300 €.

### Wie der Status entsteht

Die Funktion `handel()` verbindet die Titel mit Kursen und Regeln. Sie berechnet alle Schwellen vor der Entscheidung. Dadurch bleiben die Grenzen auch bei gesperrten Nachkäufen sichtbar.

1. Ein Bestand von null erhält **Geschlossen** nach früherem Kauf oder **Ohne Bestand** bei einem bislang ungekauften Titel.
2. Ein gehaltener ETF erhält **ETF**. Er wird bewertet, hat aber keine Aktienregeln.
3. Eine gehaltene Aktie ohne verwendbaren Kurs erhält **Kurs fehlt**.
4. Ab der VK-Grenze gilt **Verkauf**. Für diesen Zweig spielen NK-Zähler und Zeitfrist keine Rolle.
5. Bei einem Wert bis zur relativen NK-Grenze prüft das Skript alle Sperren. Ohne Sperre gilt **Nachkauf**. Andernfalls gilt **Gesperrt**.
6. In den übrigen Fällen gilt **Halten**.

Eine Sperre greift bei einem zu kleinen Kaufbetrag, einem ausgeschöpften NK-Limit oder einem Datum vor `FreiAb`. Alle gleichzeitig zutreffenden Gründe erscheinen in `Grund`. Bei Typ D gibt es keine NK-Grenze und damit keinen Nachkaufzweig.

Die Gleichheit an der Schwelle zählt. Für den Vergleich verwendet der Code eine Toleranz von 0,000000001 € gegen numerische Rundungsfehler. Der Marktpreis wird zuvor auf sechs Dezimalstellen gerundet. Die Darstellung in Cent erfolgt erst im Bericht.

### Beispiel für zwei gleichzeitige Sperren

Für Leifheit am 30.12.2026 ergibt sich mit einem Kurs von 7,00 € folgende Rechnung.

```text
Wert            = 29,578125 × 7,00 € = 207,046875 €
Ziel            = 318 €
NK-Regelgrenze  = 318 € × 0,90 = 286,20 €
NK-effektiv     = min(286,20 €, 318 € − 100 €) = 218 €
Kaufbetrag      = (318 € − 207,046875 €) × 0,5 = 55,4765625 €
```

Der Betrag erreicht die Mindestgröße. Der Status bleibt **Gesperrt**, weil der Zähler bei 1/1 steht und der letzte Kauf am 12.10.2026 erfolgte. Die Zeitfrist endet am 12.01.2027. Die Zählersperre bleibt bis zu einem Verkauf bestehen.

### Reichweite der Entscheidung

Der Betrag ist ein rechnerischer EUR-Wert vor Kosten und Steuern. Das Skript erzeugt keine Order und berechnet keine ausführbare Stückelung. Die qualitative Prüfung vor einem Nachkauf bleibt ein eigener Arbeitsschritt. Das Strategiepapier sieht bei A eine kurze Ursachenprüfung und bei B und C eine Prüfung existenzieller Risiken vor. Die Ausgabe erinnert daran.

## 7. Marktdaten und Dividenden

### Abruf und lokale Speicherung

[markt.py](wuse/markt.py) erhält die Symbole der gehaltenen Titel. Ein mehrfach vorkommendes Symbol wird einmal abgefragt. Für jedes Symbol entsteht eine Zeile mit Kurs, Kursdatum, Abrufzeit, Quelle, Yahoo-Dividenden und gegebenenfalls einem Fehlertext.

`yahoo()` verwendet die Tageshistorie für ein Jahr. Die Abfrage fordert mit `auto_adjust=False` die unbereinigten Kurse und mit `actions=True` die Ausschüttungen an. Der letzte verfügbare Wert der Spalte `Close` dient als Kurs. Während eines Handelstags kann das der bisher letzte Tageswert sein. Die Kurswährung muss EUR sein. Ein fehlender, nicht positiver oder ungültiger Kurs und ein zukünftiges Kursdatum führen zu einem Abruffehler für dieses Symbol.

Der **Abrufzeitpunkt** beschreibt, wann die Daten geholt wurden. Das **Kursdatum** bezeichnet den Handelstag des letzten verfügbaren Kurses. Am Wochenende können beide Daten auseinanderliegen.

| Quelle | Verwendung |
| --- | --- |
| `data/marktdaten.csv` | Letzter erfolgreicher Yahoo-Abruf pro Symbol. Im Normalbetrieb gilt der Eintrag für 30 Minuten ab Abrufzeit. |
| `priceList.csv` | Reserve aus dem früheren Skript, falls für das Symbol kein Yahoo-Eintrag vorhanden ist. Die Datei enthält weder ein separates Kursdatum noch Dividenden. |
| Yahoo Finance | Aktualisiert im Normalbetrieb fehlende und abgelaufene Einträge. `--neu` erzwingt die Abfrage. |
| `--offline` | Verwendet die lokalen Einträge unabhängig von ihrem Alter und überspringt alle Netzabfragen. |

Ein fehlgeschlagener Abruf lässt einen vorhandenen Kurs in der Rechnung. Der Bericht weist den Fehler aus. Bei fehlendem Ersatz bleibt der Kurs unbekannt. Die Warnung **Kurse prüfen** umfasst fehlende Daten, Ersatzdaten aus `priceList.csv`, Abruffehler und Kursdaten, die mehr als vier Kalendertage zurückliegen.

Die 30 Minuten regeln die Häufigkeit des Abrufs. Die vier Tage regeln die Warnung im Bericht. Eine Warnung sperrt das Handelssignal nicht. Bei einem fehlenden Aktienkurs gibt es für diesen Titel kein Signal und für die gesamte Aktienmatrix keine Rangfolge.

### Symbol und Anteilseinheit

Die WKN verbindet die Buchungen mit dem Titel. Yahoo erhält das Symbol. Die Zuordnung zwischen WKN und Symbol liegt in den Stammdaten. Die Prüfung der Währung allein kann unterschiedliche Anteilseinheiten desselben Unternehmens nicht erkennen.

Beim Abgleich der Stammdaten wurden zwei Symbole korrigiert.

| WKN | Titel | Früheres Symbol | Verwendetes Symbol |
| --- | --- | --- | --- |
| A0KFC2 | Singtel | SIT.F | SIT4.F |
| A0MZ57 | Singapore Airlines | SIA.F | SIA1.F |

Die früheren Kurse führten zu stark erhöhten Positionswerten und damit auch zu falschen Gewichten in der Matrix. Bei der Anlage eines neuen Titels lohnt sich ein Vergleich des Yahoo-Kurses mit dem Kaufkurs derselben Anteilseinheit.

### Dividenden aus dem eigenen Journal

Die DD-Buchungen haben Vorrang. Die Entscheidung erfolgt je WKN über das Vorhandensein mindestens einer DD-Zeile. Die Summe kann dabei auch null sein.

| Spalte | Inhalt |
| --- | --- |
| `DD` | Summe aller DD-Beträge aus `Pos` in EUR über die gesamte Historie |
| `DD365` | Summe der DD-Beträge mit Buchungsdatum nach dem Stichtag minus 365 Tage |
| `DDdatum` | Datum der letzten DD-Buchung |

Bei Novo Nordisk stehen drei Gutschriften von 2,93 €, 5,32 € und 3,04 € im Journal. Die Summe beträgt 11,29 €. Am 30.12.2026 liegen die beiden letzten Zahlungen im 365-Tage-Fenster. Sie ergeben 8,36 €. Die in DKK ausgewiesenen Beträge je Anteil dienen der Dokumentation der Abrechnung.

Eine DD außerhalb des Zeitfensters bleibt in der Gesamtsumme. Wenn es nur ältere DD-Buchungen gibt, zeigt die persönliche 365-Tage-Summe null. Die ergänzenden Yahoo-Werte erscheinen dann nicht als persönliche Gutschrift.

### Dividenden aus Yahoo Finance

Bei Titeln ohne DD-Buchung verwendet der Bericht `YahooDD` und `YahooDatum`. `YahooDD` summiert die positiven Ausschüttungen der Kurshistorie für die letzten 365 Tage bis zum Abruf. `YahooDatum` bezeichnet den letzten solchen Eintrag. Der Betrag gilt für **einen Anteil** in der Währung der EUR-Notierung.

Ein erfolgreicher Abruf mit leerer Ausschüttungsliste ergibt 0 € je Anteil. Eine fehlende Quelle ergibt einen Gedankenstrich. Die Yahoo-Werte dienen der Information und gehen weder in IVST noch in den Bestand ein. Der Bericht multipliziert sie auch nicht mit der heutigen Stückzahl, weil der historische Bestand abweichen kann.

Im Offline-Betrieb bleibt der Zeitraum der Yahoo-Daten an den gespeicherten Abruf gebunden. Die persönlichen DD-Buchungen werden dagegen bei jedem Lauf zum aktuellen Stichtag neu ausgewertet.

## 8. Diversifikation

### Matrixbasis

Die Matrix umfasst acht Branchen und sieben Regionen. Daraus entstehen 56 Felder. Für die Sollwerte wird die Methode des [Notebooks](alt/261004_matrixCalc.ipynb) verwendet.

| Region | Bedeutung | Basisanteil |
| --- | --- | ---: |
| EUGB | Europa einschließlich UK | 30 % |
| USOA | USA | 25 % |
| CINA | China | 10 % |
| JPKT | Japan, Korea und Taiwan | 10 % |
| ROHL | Rohstoffländer | 10 % |
| SOIN | Indien und Südostasien | 10 % |
| SOFL | Sonderfälle und Opportunitäten | 5 % |

| Branche | Bedeutung | Intervall | Mittelwert | Normiertes Gewicht |
| --- | --- | ---: | ---: | ---: |
| INMB | Industrie und Maschinenbau | 15–20 % | 17,5 | 17,95 % |
| RENG | Rohstoffe und Energie | 10–20 % | 15 | 15,38 % |
| BKON | Basiskonsum | 10–15 % | 12,5 | 12,82 % |
| FINZ | Banken, Versicherungen und Börsenbetreiber | 10–15 % | 12,5 | 12,82 % |
| GUPH | Gesundheit und Pharma | 10–15 % | 12,5 | 12,82 % |
| TECH | Technologie | 10–15 % | 12,5 | 12,82 % |
| LUXS | Luxus und zyklischer Konsum | 5–10 % | 7,5 | 7,69 % |
| ISTR | Infrastruktur, Utilities und Kommunikation | 5–10 % | 7,5 | 7,69 % |

Die Branchenmittelwerte ergeben zusammen 97,5. Deshalb teilt die Rechnung jeden Mittelwert durch 97,5. Die Gewichte summieren sich anschließend auf 100 %. Der Regionsanteil steht bereits in Prozent.

```text
Basis in % = Branchenmittelwert / 97,5 × Regionsanteil in %
```

Für RENG und JPKT ergibt sich `15 / 97,5 × 10 = 1,538461… %`. ROHL hat ebenfalls einen Regionsanteil von 10 % und damit dieselbe Basis. Die Rechnung verwendet die vollständigen Zahlen. Die Anzeige rundet auf zwei Stellen.

### Individuelle Korrekturen

[diversifikation.txt](diversifikation.txt) enthält Verschiebungen in ganzen Sollpositionen. Die Reihenfolge in der Datei lautet Region, Branche, vorzeichenbehaftete Anzahl. Der interne Index verwendet zuerst die Branche und dann die Region.

```text
JPKT, RENG -1
ROHL, RENG +1
```

Die Bezugsgröße `SOLL_POSITIONEN` ist 100. Eine Korrektur um eine Position entspricht somit einem Prozentpunkt. Ein Kauf verändert den Ist-Anteil, während der Wert einer Sollposition konstant bleibt.

```text
Soll in % = Basis in % + Korrektur × 100 / SOLL_POSITIONEN
```

| Feld | Basis | Korrektur | Neues Soll |
| --- | ---: | ---: | ---: |
| RENG × JPKT | 1,53846 % | −1 | 0,53846 % |
| RENG × ROHL | 1,53846 % | +1 | 2,53846 % |

Die Verschiebung erhält das Gesamtgewicht von RENG. Die Regionssummen ändern sich dabei von 10 % auf 9 % für JPKT und von 10 % auf 11 % für ROHL. Der Bericht summiert die korrigierten Zellen für beide Achsen.

Die Textdatei kann auch Verschiebungen zwischen unterschiedlichen Branchen enthalten. Entscheidend ist, dass die Summe aller Korrekturen null ergibt und jedes Feld ein nicht negatives Soll behält. Das Skript verlangt keine separate Nullsumme pro Region oder Branche.

`korrekturen_einlesen()` addiert beliebig viele Einträge pro Feld. Groß- und Kleinschreibung sind gleichwertig. Kommentare beginnen mit `#`. Unbekannte Kürzel oder ein fehlerhaftes Format führen zu einer Meldung mit Zeilennummer. Eine nicht ausgeglichene Summe oder ein negatives Soll bricht die Analyse ab. Bei einer fehlenden oder leeren Datei gilt die Basis.

### Ist-Wert und Rangfolge

Die Matrix enthält alle gehaltenen Aktien der Typen A bis D. ETF, geschlossene Positionen und Titel ohne Bestand fallen aus der Berechnung heraus. Jede Aktie zählt mit ihrem gesamten Marktwert in genau einem Feld. SOFL ist eine eigenständige Region.

```text
Aktienwert    = Summe der Marktwerte aller gehaltenen Aktien
Feldwert      = Summe der Marktwerte der Aktien in diesem Feld
Ist in %      = 100 × Feldwert / Aktienwert
Lücke in pp   = Soll in % − Ist in %
Fehlbetrag    = Aktienwert × Lücke in pp / 100
```

Eine positive Lücke bedeutet Untergewicht. Eine negative Lücke bedeutet Übergewicht. Der Bericht sortiert die positiven Lücken absteigend und zeigt höchstens zehn Felder. Bei Gleichstand entscheidet die Reihenfolge der Felder in der Matrix. Alle 56 Kombinationen stehen in der vollständigen Tabelle. Ein leeres Feld hat einen Wert von null.

Der Fehlbetrag ist der Abstand zum Soll bei **gleichbleibendem Aktiengesamtwert**. Wird frisches Kapital eingezahlt, wächst der Nenner der Quote. Daher ist der Fehlbetrag eine Vergleichsgröße für die heutige Verteilung.

Bei einem fehlenden Aktienkurs bleiben Ist, Lücke und Fehlbetrag für alle Felder offen. Ein unvollständiger Nenner würde sämtliche Gewichte verschieben. Ein fehlender ETF-Kurs lässt die Aktienmatrix berechenbar.

### Einfluss der Korrektur auf die Top 10

Beim Prüflauf am 30.12.2026 betrug der Aktienwert 27.806,76 €. Das Feld RENG × JPKT enthielt Inpex mit 266,75 €. Daraus folgt ein Ist-Anteil von rund 0,96 %.

| Rechnung | Soll | Ist | Lücke |
| --- | ---: | ---: | ---: |
| Basis | 1,54 % | 0,96 % | +0,58 pp |
| Mit Korrektur | 0,54 % | 0,96 % | −0,42 pp |

Die Korrektur verschiebt das Feld aus der Liste der Untergewichte. Im selben Datenstand rückt BKON × USOA auf Platz zehn. Das Beispiel zeigt, wie die Rangfolge auf eine reine Änderung der Zielvorgaben reagiert.

### Summen nach Region, Branche und Typ

Der Bericht zeigt zusätzlich die Summen pro Region, Branche und Typ. Bei diesen Tabellen lautet die Differenz **Ist minus Soll**. Eine positive Abweichung bedeutet dort Übergewicht. Die Feldtabelle verwendet dagegen **Soll minus Ist**, damit die gesuchten Lücken positiv sind.

Das Strategiepapier nennt ein Toleranzband von ±5 Prozentpunkten für Regionen und Branchen. Der Bericht zeigt den aktuellen Abstand. Eine dauerhafte Abweichung lässt sich erst durch Vergleich mehrerer Zeitpunkte beurteilen. Die Top 10 enthalten auch kleinere Lücken innerhalb des Toleranzbands.

Die Typgewichte verwenden denselben Aktiengesamtwert. Die Sollwerte für A, B, C und D stammen aus `REGELN`. Die Korrekturen in der Matrix verändern diese Typgewichte nicht.

## 9. Ergebnisse und DataFrames

### Terminal und HTML

`bericht.ausgeben()` erhält die drei berechneten Tabellen. Die Funktion `handelsliste()` erzeugt die Texte für Terminal und HTML gemeinsam. Die Schwellen und Beträge stammen aus den Spalten des Portfolios. Die Darstellung führt keine zweite Handelsrechnung aus.

Der HTML-Bericht enthält die aktuelle Zusammenfassung, Warnungen, Handelslisten, Matrix, Titelübersicht, Dividenden, Transaktionen und Regeln. Die Suchfelder filtern im Browser nur die sichtbaren Zeilen. Die kumulierten Werte bleiben auf die vollständige Buchungsfolge bezogen.

Die Ausgabe verwendet Dezimalkommas, EUR-Beträge mit zwei Stellen, Kurse mit vier Stellen und Anteile mit sechs Stellen. Fehlende Werte erscheinen als Gedankenstrich. Der Bericht maskiert Eingabetexte für HTML, damit beispielsweise ein kaufmännisches Und-Zeichen im Namen korrekt erscheint.

Die HTML-Datei und der Marktdatenbestand werden jeweils zunächst in eine temporäre Datei im Zielverzeichnis geschrieben. Erst nach dem Schreiben ersetzt die neue Datei die vorherige. Der HTML-Bericht ist ein einzelner aktueller Stand. Für eine Zeitreihe müssen frühere Berichte separat aufbewahrt werden.

### Portfolio p

Eine Zeile pro WKN aus den Stammdaten. Die Tabelle enthält auch Titel mit Bestand null.

| Spalten | Bedeutung |
| --- | --- |
| `WKN`, `Name`, `Kurz`, `Symbol`, `Branche`, `Region`, `Typ` | Stammdaten |
| `N`, `IVST` | Gehaltene Anteile und bisheriger Geldfluss je WKN |
| `Erstkauf`, `LetzterEK`, `FreiAb` | Beginn der letzten Position, letzter Kauf und erster zeitlich zulässiger Nachkauftermin |
| `NK`, `Limit` | Nachkäufe seit Eröffnung oder letztem VK und Obergrenze des Typs |
| `Ziel`, `Wert` | Aktueller Zielwert und Marktwert in EUR |
| `Kurs`, `Kursdatum`, `Abruf`, `Quelle`, `Abruffehler` | Marktpreis und Herkunft |
| `DD`, `DD365`, `DDdatum`, `YahooDD`, `YahooDatum` | Persönliche Dividenden und Marktdaten |
| `NK_rel`, `VK_rel`, `Kaufanteil`, `Restfaktor`, `Soll` | Parameter des Titeltyps |
| `NK_regel`, `NK_eff`, `VK_grenze` | Absolute Grenzen in EUR |
| `Status`, `Grund`, `Betrag`, `Rest` | Ergebnis der Entscheidung, Sperrgründe, rechnerischer Betrag und verbleibender Wert |

Bei einem gesperrten Nachkauf zeigen `Betrag` und `Rest` die hypothetische Rechnung. Bei gehaltenen Positionen ohne Signal sind diese Felder leer.

### Journal j

Eine Zeile pro Buchung in Eingabereihenfolge. Alle Zustandswerte gelten unmittelbar nach dieser Buchung.

| Spalten | Bedeutung |
| --- | --- |
| `Nr`, `Datum`, `Buchung`, `WKN`, `Kommentar` | Identifikation der Buchung |
| `Name`, `Kurz`, `Typ` | Zugeordnete Stammdaten |
| `Menge`, `Kurs`, `WRG`, `Pos` | Eingabewerte als Text |
| `Cent`, `Mio`, `Bestand` | Geldfluss in Cent, Menge und Bestand in Millionstel Anteilen |
| `N`, `IVST`, `Gesamt` | Bestand in Anteilen und kumulierter Geldfluss in EUR je Titel und Depot |
| `Ziel`, `NK`, `FreiAb` | Zielwert, Nachkaufzähler und Zeitfrist am Buchungstag |
| `Abweichung` | DD-Menge unterscheidet sich vom Bestand am Buchungstag |

### Matrix m

Eine Zeile pro Kombination aus Branche und Region.

| Spalten | Bedeutung |
| --- | --- |
| `Branche`, `Region`, `Titel` | Feld und Kürzel der enthaltenen Aktien |
| `Basis`, `Korrektur`, `Soll` | Ursprünglicher Prozentanteil, Verschiebung in Positionen und korrigierter Prozentanteil |
| `Wert`, `Ist` | Marktwert des Felds in EUR und Anteil am Aktienwert in Prozent |
| `Luecke`, `Fehlbetrag` | Soll minus Ist in Prozentpunkten und EUR |

## 10. Analyse im Notebook prüfen

Die folgenden Zellen lassen sich in einem Notebook mit dem Python-Kernel der Projektumgebung ausführen. Das Arbeitsverzeichnis sollte das WUSE-Verzeichnis sein. Der Aufruf verwendet lokale Kurse und liefert die drei Tabellen direkt. Er schreibt keinen HTML-Bericht.

```python
from datetime import datetime
from portfolio_analyse import analyse

p, j, m = analyse(datetime.now(), offline=True)
```

### Eine Position Schritt für Schritt untersuchen

```python
wkn = "646450"

buchungen = j.loc[j.WKN == wkn, [
    "Datum", "Buchung", "Menge", "Pos", "N", "IVST", "Gesamt",
    "Ziel", "NK", "FreiAb"
]]
display(buchungen)

heute = p.loc[p.WKN == wkn, [
    "Kurz", "Typ", "N", "Kurs", "Wert", "Ziel", "NK_regel",
    "NK_eff", "VK_grenze", "NK", "Limit", "Status", "Grund"
]]
display(heute)
```

Die beiden Tabellen zeigen den Unterschied zwischen dem Ziel am letzten Buchungstag und dem heutigen Ziel. Für einen anderen Titel genügt die Änderung der WKN.

### Summen prüfen

```python
from math import isclose

assert len(j) == j.Nr.nunique()
assert (j.Bestand >= 0).all()
assert j.Gesamt.iloc[-1] == j.Cent.sum() / 100
assert isclose(p.DD.sum(), j.loc[j.Buchung == "DD", "Cent"].sum() / 100)

# Geldbuchungen ohne WKN gehören ausschließlich in die Depotsumme.
depotbuchungen = j.loc[j.WKN == "", "Cent"].sum() / 100
assert isclose(p.IVST.sum() + depotbuchungen, j.Gesamt.iloc[-1])

assert len(m) == 56
assert isclose(m.Soll.sum(), 100)
assert m.Korrektur.sum() == 0
assert (m.Soll >= 0).all()

aktien = p[(p.N > 0) & (p.Typ != "ETF")]
if not aktien.empty and aktien.Wert.notna().all():
    assert isclose(m.Wert.sum(), aktien.Wert.sum())
    assert isclose(m.Ist.sum(), 100)
    assert isclose(m.Luecke.sum(), 0, abs_tol=1e-10)
```

### Wirkung der Sollkorrekturen vergleichen

```python
from portfolio_analyse import diversifikation, korrekturen_einlesen, ORDNER

korrektur = korrekturen_einlesen(ORDNER / "diversifikation.txt")
basis = diversifikation(p, korrektur * 0)

vergleich = m[["Branche", "Region", "Basis", "Korrektur", "Soll", "Ist", "Luecke"]].copy()
vergleich["Luecke_vorher"] = basis.Luecke
display(vergleich.loc[vergleich.Korrektur != 0])
display(m.loc[m.Luecke > 0].nlargest(10, "Luecke"))
```

Die zweite Matrix verwendet dieselben Bestände und Kurse. Nur die Korrekturen werden für diesen Vergleich auf null gesetzt. Die Datei bleibt erhalten.

### Kontrollfälle für Änderungen am Regelwerk

| Ausgangslage | Erwartetes Ergebnis |
| --- | --- |
| Erstkauf am 09.12.2025, Stichtag 08.12.2026 | Ziel 300 € |
| Derselbe Erstkauf, Stichtag 09.12.2026 | Ziel 318 € |
| Erstkauf am 29.02.2024, Stichtag 28.02.2025 | Ziel 318 € |
| Typ A, Ziel 300 €, Wert 450 € | Verkauf 120 €, Restwert 330 € |
| Typ B, Ziel 300 €, Wert 250 €, Frist frei und NK 0/2 | Nachkauf 50 € |
| Typ C, Ziel 300 €, Wert 201 € | Gesperrt wegen 49,50 € Kaufbetrag |
| Typ C, Ziel 300 €, Wert 200 €, Frist frei und NK 0/1 | Nachkauf 50 €, Restwert 250 € |
| Typ D, Ziel 300 €, Wert 375 € | Komplettverkauf |
| EK am 31.01., sonst alle NK-Bedingungen erfüllt | Am 29.04. gesperrt, ab 30.04. zeitlich frei |
| Teilverkauf nach zwei Nachkäufen | NK 0, Frist ab letztem EK bleibt bestehen |
| Vollständiger Verkauf und späterer EK | Neues Startziel 300 €, NK 0, neue Frist |
| DD mit abweichender Menge | Hinweis im Journal, Bestand unverändert |
| Fehlender Aktienkurs | Keine Rangfolge für die Aktienmatrix |
| Verschiebung um −1 und +1 | Sollsumme 100 %, beide Felder um je einen Prozentpunkt verändert |

## 11. Grenzen und Pflege

- **Historische Typen** – Die WKN trägt einen aktuellen Typ. Eine spätere Änderung wirkt rückwirkend auf die Zielrechnung. Die Buchungen bleiben als Eingabedaten erhalten.
- **Kapitalmaßnahmen** – Das Journal kennt EK, VK, DD und GB. Für Splits, Fusionen und Bezugsrechte existiert keine eigene Buchungsart. Die Bestandsrechnung setzt vergleichbare Anteilseinheiten über die gesamte Historie voraus.
- **Währung** – Für die Bewertung sind EUR-Kurse erforderlich. Der EUR-Geldfluss kommt aus `Pos`. Eine automatische Währungsumrechnung ist nicht vorgesehen.
- **Kursqualität** – Ein alter Ersatzkurs kann trotz Warnung zu einem Signal führen. Für die Eignung des Symbols und der Anteilseinheit bleibt die Zuordnung in den Stammdaten maßgeblich.
- **Vergleich über die Zeit** – Die Analyse berechnet den aktuellen Zustand aus der gesamten Historie. Eine dauerhaft über- oder untergewichtete Region lässt sich durch archivierte Berichte untersuchen.
- **Konfiguration** – Änderungen an Schwellen und Grundgewichten gehören in den Parameterblock von `portfolio_analyse.py`. Einzelne Verschiebungen in der Matrix gehören in `diversifikation.txt`. Die Bezeichnungen im Bericht und die Kontrollfälle sollten bei einer Regeländerung mitgeprüft werden.
- **Dateiverwaltung** – Die Git-Regeln schließen unter anderem `*.txt`, CSV-Dateien und den Inhalt von `data/` aus. Die Sollkorrekturen brauchen deshalb eine ausdrückliche Aufnahme in Git, falls sie mit dem Code versioniert werden sollen. Der HTML-Bericht enthält die vollständigen Depotdaten.
