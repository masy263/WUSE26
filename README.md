# WUSE-Portfolioanalyse

Das Skript liest deine Stammdaten und Buchungen, berechnet den aktuellen Depotbestand und prüft die Aktienregeln. Im Terminal siehst du die Handelssignale, gesperrte Nachkäufe und die zehn größten Diversifikationslücken. Der lokale HTML-Bericht enthält zusätzlich die Rechenwerte aller Titel und das vollständige Journal.

Für den täglichen Gebrauch reicht diese Anleitung. Die [Softwaredokumentation](documentation.md) beschreibt die Anforderungen, Formeln, Entscheidungen und den Aufbau des Python-Codes.

## 1. Analyse starten

Öffne ein Terminal im Projektverzeichnis. Mit der vorhandenen Python-Umgebung genügt dieser Aufruf.

```bash
cd ~/Dokumente/WUSE
.venv/bin/python portfolio_analyse.py
```

Der letzte Teil der Terminalausgabe enthält den Pfad zum Bericht. Öffne [portfolio_analyse.html](portfolio_analyse.html) im Browser. Falls die Datei schon geöffnet ist, lade sie nach dem Lauf mit **Strg+R** neu. Die Datei enthält die Tabellen, die Gestaltung und die Suchfunktion. Zum Lesen genügt ein Browser.

Jeder erfolgreiche Lauf ersetzt den bisherigen Bericht. Für einen Vergleich mit einem früheren Stand kannst du die HTML-Datei vor dem nächsten Lauf unter einem anderen Namen kopieren.

### Welche Kurse soll das Skript verwenden?

| Aufruf im Projektverzeichnis | Verhalten |
| --- | --- |
| `.venv/bin/python portfolio_analyse.py` | Verwendet Yahoo-Daten aus den letzten 30 Minuten. Ruft ältere und fehlende Daten neu ab. |
| `.venv/bin/python portfolio_analyse.py --offline` | Verwendet ausschließlich lokale Marktdaten. Praktisch nach Buchungskorrekturen oder bei einer Änderung der Sollmatrix. |
| `.venv/bin/python portfolio_analyse.py --neu` | Fragt alle gehaltenen Symbole erneut bei Yahoo Finance ab. |
| `.venv/bin/python portfolio_analyse.py --help` | Zeigt die verfügbaren Optionen. |

Die Optionen `--offline` und `--neu` schließen sich gegenseitig aus. Auch im Offline-Modus gelten das **heutige Datum** für Zielwert und Sperrfristen sowie die **aktuellen Buchungsdateien**. Das Kursdatum steht separat im Bericht.

### Python-Umgebung neu einrichten

Diesen Schritt brauchst du nur, wenn die vorhandene `.venv` fehlt. Der geprüfte Stand verwendet Python 3.12.3, pandas 3.0.6, NumPy 2.5.4 und yfinance 1.7.0. Mit Python 3.12 lässt sich diese Umgebung so anlegen.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install pandas==3.0.6 numpy==2.5.4 yfinance==1.7.0
```

Für den Kursabruf braucht der Rechner eine Internetverbindung. Der Offline-Lauf benötigt für die Bewertung einen vorhandenen Kursbestand. Das Skript findet seine Eingaben relativ zu `portfolio_analyse.py`.

## 2. Welche Datei bearbeite ich?

| Datei | Verwendung |
| --- | --- |
| [pfioParam.md](pfioParam.md) | Stammdaten eines Titels anlegen oder ändern |
| [pfioTransactionInput.md](pfioTransactionInput.md) | Käufe, Verkäufe, Dividenden und sonstige Geldbewegungen eintragen |
| [diversifikation.txt](diversifikation.txt) | Sollpositionen zwischen Matrixfeldern verschieben |
| [portfolio_analyse.py](portfolio_analyse.py) | Analyse starten. Am Anfang stehen die Handelsregeln und Grundgewichte. |
| [wuse/](wuse/) | Hilfsfunktionen für Markdown, Marktdaten und Bericht |
| [alt/](alt/) | Frühere Skripte und Notebooks. Die aktuelle Analyse läuft unabhängig davon. |
| `data/marktdaten.csv` | Lokaler Kurs- und Dividendenbestand aus Yahoo Finance. Das Skript pflegt ihn automatisch. |
| `priceList.csv` | Ältere Kursliste als Reserve für Symbole ohne Yahoo-Cache |
| [portfolio_analyse.html](portfolio_analyse.html) | Ergebnis des letzten erfolgreichen Laufs |

Die Steuerdatei `diversifikation.txt` fällt unter das Muster `*.txt` in [.gitignore](.gitignore). Falls du die Sollkorrekturen mit Git sichern möchtest, nimm diese Datei ausdrücklich auf.

```bash
git add -f diversifikation.txt
```

## 3. Einen neuen Titel eintragen

In [pfioParam.md](pfioParam.md) steht genau eine Zeile pro WKN. Kopiere eine vorhandene Zeile und ersetze ihre Werte. Lass die Kopfzeile und die Trennzeile stehen. Die senkrechten Striche begrenzen die Spalten. Leerzeichen zum Ausrichten sind optional.

Beispiele aus der bestehenden Datei zum Vergleich.

```text
| Name                           | Kurz   | Symbol  | WKN    | Branche | Region | Typ |
| :----------------------------- | :----- | :------ | :----- | :------ | :----- | :-- |
| Novo Nordisk                   | NOVNOR | NOV.F   | A3EU6F | GUPH    | EUGB   | A   |
| MSCI Emerging Markets USD Dist | MSCIEM | XEMD.DE | DBX0RB |         |        | ETF |
```

- **Name** und **Kurz** dienen der Anzeige und Suche. Ein eindeutiges Kürzel erleichtert das Lesen der Matrix.
- **WKN** verbindet Stammdaten und Buchungen. Sie besteht aus sechs Großbuchstaben oder Ziffern. Führende Nullen bleiben erhalten.
- **Symbol** ist das Yahoo-Finance-Kürzel für die passende EUR-Notierung. Prüfe bei mehreren Notierungen, ob der Kurs zu genau der Anteilseinheit auf deiner Abrechnung passt.
- **Branche** und **Region** sind für Aktien Pflicht. Bei ETF kannst du beide Felder leer lassen.
- **Typ** ist `A`, `B`, `C`, `D` oder `ETF`. Die zulässigen Branchen und Regionen stehen in der [Dokumentation](documentation.md#matrixbasis).

**Bei einem vollständigen Verkauf** bleibt die Stammdatenzeile erhalten. Die WKN wird weiterhin für die Historie benötigt. Der Bestand ergibt sich aus den Buchungen.

**Bei einem Typwechsel** wirkt die Änderung auf die gesamte Historie des Titels. Das Skript kennt pro WKN einen aktuellen Typ. Auch die Zielwerte nach früheren Verkäufen können sich dadurch ändern.

## 4. Eine Buchung eintragen

Ergänze in [pfioTransactionInput.md](pfioTransactionInput.md) eine Zeile pro Vorgang. Lege neue WKN zuerst in den Stammdaten an. Die Zeilen stehen aufsteigend nach Datum. Bei mehreren Vorgängen am selben Tag zählt die Reihenfolge in der Datei.

Die folgenden Beispiele zeigen das Eingabeformat. Sie stehen bereits im Journal.

```text
| Datum  | Typ | WKN    | N         | Kurs    | WRG | Pos     | Kommentar |
| -----: | :-: | :----: | --------: | ------: | :-- | ------: | :-------- |
| 250804 | EK  | A3EU6F |  8.000000 | 42.7800 | EUR | -343.20 |           |
| 250805 | GB  |        |           |         |     |  +17.30 |           |
| 250819 | DD  | A3EU6F |  8.000000 |  3.7500 | DKK |   +2.93 |           |
| 261230 | VK  | A0F7DY |  6.109375 | 13.3450 | EUR |  +76.25 | Seven & I |
```

| Spalte | Eingabe |
| --- | --- |
| Datum | Sechs Stellen `JJMMTT`. `261230` bedeutet 30.12.2026. Keine zukünftigen Buchungen. |
| Typ | `EK` Kauf, `VK` Verkauf, `DD` Dividende, `GB` sonstige Geldbuchung |
| WKN | Pflicht für EK, VK und DD. Bei GB leer für einen Depotvorgang oder eine WKN für einen titelbezogenen Vorgang. |
| N | Positive Menge mit bis zu sechs Nachkommastellen. Bei DD die für die Zahlung angegebene Menge. Bei GB üblicherweise leer. |
| Kurs und WRG | Bei EK und VK positiver Kurs in `EUR`. Bei DD kannst du den Betrag je Anteil und die Originalwährung aus der Abrechnung übernehmen. |
| Pos | Tatsächlicher Geldfluss in EUR mit bis zu zwei Nachkommastellen. EK negativ, VK positiv. Bei DD und GB das Vorzeichen der Buchung übernehmen. |
| Kommentar | Freier Text in einer Zeile. Verwende darin keinen senkrechten Strich. |

**In den Eingabedateien gilt der Dezimalpunkt.** Schreibe beispielsweise `-60.13` und `8.420000`. Der Bericht zeigt diese Werte mit Dezimalkomma.

Der Betrag in `Pos` ist für die IVST-Rechnung maßgeblich. Übernimm den abgerechneten Betrag einschließlich der bereits berücksichtigten Kosten und Steuern. Bei einer Dividende in DKK gehört der gutgeschriebene EUR-Betrag in `Pos`.

Nach dem Speichern kannst du den Lauf mit `--offline` wiederholen. Prüfe im Bericht unter **Transaktionen** den Bestand und beide IVST-Summen der neuen Zeile. Bei einer neuen WKN brauchst du für die erste Bewertung normalerweise einen Online-Lauf.

## 5. Diversifikationsziele anpassen

Öffne [diversifikation.txt](diversifikation.txt). Jede aktive Zeile enthält zuerst die Region, dann die Branche und eine ganze Zahl mit Vorzeichen.

```text
# Eine Sollposition innerhalb der Branche RENG verschieben
JPKT, RENG -1
ROHL, RENG +1
```

Eine Sollposition entspricht **einem Prozentpunkt** im festen Raster von 100 Positionen. Das Beispiel senkt den Zielanteil für Rohstoffe in JPKT von 1,54 % auf 0,54 % und erhöht ihn in ROHL von 1,54 % auf 2,54 %.

- Alle aktiven Änderungen müssen zusammen null ergeben. Die Sollsumme bleibt so bei 100 %.
- Mehrere Einträge für dasselbe Feld addieren sich. Das Ergebnis je Feld muss mindestens null sein.
- Leerzeilen und Text ab `#` sind Kommentare. Zum Pausieren einer Verschiebung kommentiere beide Zeilen aus.
- Eine leere oder fehlende Datei aktiviert die ursprüngliche Matrix.

Speichere die Datei und wiederhole die Analyse. Das Terminal zeigt die geänderten Sollwerte vor der Rangliste. Im Bericht findest du unter **Diversifikation** die Ausgangswerte, Korrekturen, neuen Ziele und Ist-Anteile.

## 6. Ergebnisse lesen

### Terminal

| Abschnitt | Bedeutung |
| --- | --- |
| Verkauf | Der Positionswert erreicht die Verkaufsschwelle. Der Betrag zeigt den rechnerischen Verkauf vor Kosten und Steuern. |
| Nachkauf | Die Schwelle und der Mindestbetrag sind erreicht. Zähler und Frist erlauben den Nachkauf. Die Ursachenprüfung gemäß Strategiepapier steht noch aus. |
| Gesperrt | Die relative Nachkaufschwelle ist erreicht. Die Ausgabe nennt alle greifenden Sperren und den rechnerischen Betrag. |
| Kurs fehlt | Für die betreffende Aktie fehlt ein verwendbarer Kurs. |
| Diversifikation | Die größten positiven Abstände zwischen Soll und Ist nach Aktienwert. `pp` bedeutet Prozentpunkte. |

Bei **NK 1/2** gab es seit der Eröffnung oder dem letzten Verkauf einen Nachkauf. Der Typ erlaubt zwei. **Zeitlich frei ab** bezeichnet den ersten Tag nach Ablauf der Frist. Ein ausgeschöpfter Zähler bleibt bis zum nächsten Verkauf wirksam.

Für einen Nachkauf gibt es zwei Grenzen. Bei Typ B mit 300 € Ziel liegt die relative Schwelle bei 264 €. Der Mindestbetrag von 50 € senkt die effektive Grenze auf 250 €. Bei 255 € erscheint die Position unter **Gesperrt**.

Das Skript berechnet Beträge in EUR. Die Ausführung und die anschließende Buchung erledigst du selbst. Für Nachkäufe sieht das Strategiepapier eine vorherige KI-Rücksprache vor.

### HTML-Bericht

Die Navigation führt zu **Handel**, **Diversifikation**, **Titel**, **Dividenden**, **Transaktionen** und **Regeln**. In den drei langen Tabellen kannst du nach Namen, Kürzel, WKN oder einem anderen Text suchen. Ein leeres Suchfeld zeigt wieder alle Zeilen. Die Tabellen lassen sich horizontal und vertikal scrollen.

- **Titel** zeigt je WKN den aktuellen Stand. Bei einer geschlossenen Position bleibt die Historie erhalten.
- **Dividenden** zeigt Quelle, Zeitraum und Einheit. `€ gebucht` ist die persönliche Summe aus dem Journal. `€ je Anteil` ist die Yahoo-Summe für 365 Tage.
- **Transaktionen** zeigt den Zustand unmittelbar nach jedem Vorgang. `IVST Titel` summiert alle Geldflüsse dieser WKN. `IVST Depot` summiert alle Buchungen bis zu dieser Zeile. Auch nach dem Filtern bleiben die ursprünglichen Summen sichtbar.
- **Regeln** enthält die Rechenwege und Parameter. Ein Gedankenstrich steht für einen fehlenden oder hier nicht anwendbaren Wert.

## 7. Wenn etwas auffällt

| Meldung oder Beobachtung | Vorgehen |
| --- | --- |
| `Fehler bei der Analyse` | Prüfe die genannte Datei oder Buchungsnummer. Zähle ab der ersten Datenzeile, ohne Tabellenkopf und Trennzeile. Nach einem Abbruch kann die HTML-Datei noch vom vorigen Lauf stammen. |
| `Unbekannte WKN` oder `Negativer Bestand` | Prüfe WKN, Menge, Buchungsart und Reihenfolge. Eine fehlende Eröffnungsbuchung kann einen späteren Verkauf ins Minus bringen. |
| `DD-Menge ≠ Bestand` | Vergleiche die Dividendenabrechnung mit dem Bestand am Buchungstag. Ein früherer Anspruchsstichtag kann die Abweichung erklären. Nur EK und VK ändern den Bestand. |
| `Kurse prüfen` | Vergleiche Kursdatum, Abruf und Fehler in **Dividenden und Kursquellen**. Bei einem fehlgeschlagenen Abruf kann ein älterer Kurs in die Rechnung eingehen. |
| Ungewöhnlich hoher oder niedriger Positionswert | Vergleiche WKN, Yahoo-Symbol, Börsenplatz und Anteilseinheit. Ein Hinterlegungsschein (ADR) kann mehrere Aktien oder einen Bruchteil einer Aktie abbilden. |
| Leere Top 10 | Prüfe, ob ein Aktienkurs fehlt. Bei unvollständiger Bewertung unterdrückt das Skript die Rangfolge für das gesamte Aktienportfolio. |
| `Summe der Korrekturen` oder `negatives Soll` | Prüfe die Gegenbuchung beziehungsweise die Größe der Verschiebung in `diversifikation.txt`. |
| `ModuleNotFoundError` | Verwende den Python-Interpreter aus `.venv` oder richte die Umgebung wie oben ein. |

Die [Softwaredokumentation](documentation.md) enthält weitere Beispiele, die Spalten der DataFrames und einen Prüflauf für das Notebook.
