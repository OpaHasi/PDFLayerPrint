# PDFLayerPrint

Eine kleine Windows-App zum Anzeigen, Umschalten und Drucken von PDF-Layern. Die Oberflaeche basiert ab Version 1.1.1 auf Avalonia UI im Fluent-Stil.

## Start

```powershell
.\run.ps1
```

Nach dem EXE-Build kann die App auch direkt per Doppelklick gestartet werden:

```text
PDFLayerPrint.exe
```

## EXE neu bauen

```powershell
.\build_exe.ps1
```

## Updates

Die App prueft beim Start automatisch GitHub Releases unter `OpaHasi/PDFLayerPrint`.
Wenn eine neuere Version verfuegbar ist, kann die App die neue `PDFLayerPrint.exe` herunterladen,
beim Schliessen austauschen und danach neu starten.

Fuer ein Release auf GitHub:

1. Tag erstellen, z.B. `v1.0.0`
2. Release anlegen
3. `PDFLayerPrint.exe` als Release-Asset hochladen

Das Repo muss oeffentlich sein, damit die automatische Update-Pruefung ohne GitHub-Login funktioniert.
Mit installierter GitHub CLI kann `publish_github.ps1` Repo und Release vorbereiten.

Die App nutzt PyMuPDF als eingebettete PDF-Engine. Es wird kein Adobe Reader, kein externer PDF-Viewer und kein Kommandozeilen-Drucktool benötigt.

## Funktionen

- PDF öffnen
- Layer/Optional Content Groups anzeigen
- Layer ein- und ausschalten
- PDF-Seitenvorschau aktualisieren
- Vorschau skaliert die komplette Seite automatisch in den verfügbaren Bereich
- Scrollbars und Mausradnavigation in der PDF-Anzeige
- Drucker auswählen
- Alle Seiten drucken
- Bestimmte Seiten drucken, z.B. `2`, `4-5` oder `4,5,6,7`
- Light Mode und Dark Mode über `Settings`

## Hinweise

- Läuft nur unter Windows, weil der Druckpfad direkt Windows-GDI verwendet.
- PDFs ohne Layer können weiterhin angezeigt und gedruckt werden.
- Der Druck rendert jede Seite mit den aktuell ausgewählten Layern als Rasterbild und sendet dieses Bild an den gewählten Windows-Drucker.
