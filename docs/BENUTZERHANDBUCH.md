# Benutzerhandbuch: von den Unterlagen zur fertigen ELSTER-Erklärung

Für Arbeitnehmerinnen und Arbeitnehmer in Deutschland. English version: [USER_GUIDE.md](USER_GUIDE.md). Alle Beispiele sind
erfunden. Dies ist eine Hilfe zur Selbsthilfe, keine Steuerberatung; maßgeblich sind ELSTER und das Finanzamt.
Wenn Sie die Befehle selbst ausführen, verlässt in den Schritten 1 bis 7 nichts Ihren Computer. Im Chat wird alles, was der
Agent liest, an Anthropic gesendet. Die Ausgaben des Programms sind auf Englisch, die Formularbegriffe auf Deutsch.

## 1. Einmalig einrichten
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
git config core.hooksPath .githooks
```
Einrichtung prüfen (alle Zeilen sollten OK zeigen):
```bash
python -m taxhelper doctor
```
In jedem neuen Terminal zuerst `source .venv/bin/activate` ausführen.

## 2. Steuerjahr beginnen
Im ersten Jahr:
```bash
cp templates/my-tax-data.template.md private/my-tax-data.md
cp templates/documents.template.md private/documents.md
cp templates/inputs.template.md private/inputs.md
```
In jedem weiteren Jahr (archiviert die alten Dateien und übernimmt gleichbleibende Antworten zur Bestätigung):
```bash
python -m taxhelper new-year --year 2026 --carry
```

## 3. Unterlagen einlesen
PDF-Dateien in den Ordner `private/` legen, dann:
```bash
python -m taxhelper read-pdf --year 2026 --write-documents
```
Vergleichen Sie `private/documents.md` mit Ihrer Lohnsteuerbescheinigung. Bei mehreren Arbeitgebern beginnt jede Bescheinigung
mit einer eigenen Zeile `- employer: Name`, das Hauptarbeitsverhältnis zuerst.

## 4. Fragen beantworten
`private/my-tax-data.md` ausfüllen oder im Chat schreiben: „Weiter mit meinen Fragen für 2026“. Offene Fragen anzeigen:
```bash
python -m taxhelper intake-check
```

## 5. Angaben für die Schätzung
`private/inputs.md` ausfüllen. Unbekannte Werte leer lassen, nie raten. Ja und Nein werden als `yes` / `no` oder `ja` / `nein` erkannt.

| Situation | Zeile |
|---|---|
| Zusammenveranlagung | `joint` |
| Bürotage, Urlaub, Krankheit, einfache Entfernung | `office_days`, `vacation_days`, `sick_days`, `km_one_way` |
| Lohn des Ehepartners | `spouse_gross` und die weiteren Zeilen mit `spouse_` |
| Elterngeld, Kurzarbeitergeld, Arbeitslosengeld, Krankengeld | `wage_replacement` |
| Alleinerziehend | `single_parent`, `single_parent_months`, `child_share` |
| Kinderbetreuung, Schulgeld | `childcare`, `school_fees` (eine Zeile je Kind) |
| Krankheitskosten nach Erstattung | `medical_costs` |
| Behinderung, Pflege von Angehörigen | `disability`, `care` |
| Doppelte Haushaltsführung, Reisekosten (Ausland: mit den Pauschalen der BMF-Liste) | `second_home`, `business_trip` |
| Gewerkschaftsbeiträge | `union_fees` |
| Unterhalt an oder vom geschiedenen Ehepartner (Realsplitting) | `alimony`, `alimony_received` |
| Erste Ausbildung oder Erststudium | `training` |
| Gesetzliche Rente | `pension` |
| Haushaltsnahe Dienstleistungen (auch aus der Nebenkostenabrechnung), Handwerker | `household_services`, `craftsman_labour` (nur Arbeitskosten) |
| Haushaltshilfe im Minijob | `household_minijob` |
| Volljähriges Kind in Ausbildung, auswärts untergebracht | `child_away` |
| Unterhalt an Angehörige | `support` |
| Zinsen bei einer deutschen Bank | `kap_interest`, `kap_withheld`, `kap_allowance_used` |

## 6. Prüfen und schätzen
```bash
python -m taxhelper crosscheck
python -m taxhelper summary --year 2026
```
- **CONFLICT:** Zwei Dateien widersprechen sich. Zuerst klären.
- **CHECK:** Etwas ist ungewöhnlich oder fehlt in der Schätzung.
- **Abgabepflicht:** Das Ergebnis nennt gefundene Gründe nach § 46 EStG. Steuerklasse III allein ist keiner. Ohne Grund ist die Abgabe freiwillig, vier Jahre lang; ein Schreiben des Finanzamts geht immer vor.
- **ASSUMED:** Eine wichtige Angabe fehlt. Ergänzen und `summary` erneut ausführen.

## 7. ELSTER-Checkliste
```bash
python -m taxhelper elster-sheet --year 2026
```
`private/2026-elster-sheet.md` zeigt je Formular, was einzutragen ist. Tragen Sie die Rohwerte ein; ELSTER rechnet selbst.

## 8. Ausfüllen und absenden
1. Erklärung in ELSTER öffnen, Daten über den Belegabruf übernehmen und mit den Unterlagen vergleichen.
2. Die Checkliste Formular für Formular abarbeiten.
3. In ELSTER „Prüfen“ wählen, das Ergebnis mit der Schätzung vergleichen und selbst absenden.
4. PDF und Übertragungsprotokoll aufbewahren.

## Hilfe bei Fehlern
| Meldung | Lösung |
|---|---|
| `ModuleNotFoundError` oder `pdfplumber is needed` | `source .venv/bin/activate`, dann `pip install -r requirements.txt` |
| `holds values for tax year ...` | Datei aus einem anderen Jahr: `new-year` ausführen oder richtige Bescheinigung eintragen |
| `cannot read ...` oder `must be yes or no` | Zeile berichtigen oder leer lassen |
| `unknown line` | Schreibweise mit `templates/inputs.template.md` vergleichen |
| `appears twice in the documents file` | Jede Bescheinigung mit `- employer: Name` beginnen |
| `BLOCKED ...` beim Commit | Persönliche Datei vorgemerkt: `git restore --staged DATEI` |
