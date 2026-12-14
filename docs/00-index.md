# OtterPi-Core · Dokumentation

## Wofür dieses Repo da ist

Core dokumentiert **den Server**: die Maschine, die Plattform, den Betrieb.
Nicht die Anwendungen – die dokumentieren sich selbst.

## Einstieg

| Bereich | Inhalt |
|---|---|
| `registry/` | **Das Register** – Knoten, Geräte, Dienste. Die Quelle der Wahrheit. |
| `server/` | Hardware, Betriebssystem, Netzwerk, Speicher |
| `plattform/` | Was selbst gebaut wurde: Lüfter, Statusseite, Portal, Zertifikate |
| `betrieb/` | Deployment, Backup, Recovery, Sicherheit, Wartung |
| `entscheidungen/` | Warum etwas so ist (ADRs) |
| `vorfaelle/` | Was schiefging und was daraus folgte |
| `archiv/` | Die alte Dokumentation (01–26), unverändert |

## Werkzeuge

| Skript | Zweck |
|---|---|
| `src/utilities/inventory.py` | Bestandsaufnahme eines Knotens (JSON) |
| `src/utilities/validate_registry.py` | Register auf Fehler prüfen |
| `src/utilities/audit_registry.py` | Register gegen Inventur halten |

## Nicht zuständig

Anwendungsinterna, CHANGELOGs, Roadmaps, API-Details.
Die gehören in die jeweiligen Projekt-Repos.