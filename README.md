# 🦦 OtterPi-Core

Die Zentrale für den OtterPi-Heimserver: was er ist, was darauf läuft und
wie er wieder aufgebaut wird.

Core dokumentiert **den Server** – die Maschine, die Plattform, den
Betrieb. Nicht die Anwendungen: Die leben in ihren eigenen Repos und
dokumentieren sich selbst.

**Einstieg:** [`docs/README.md`](docs/README.md) – dort stehen die
Grundsätze und die Navigation durch die Dokumentation.

**Änderungen:** [`CHANGELOG.md`](CHANGELOG.md) – was sich wann geändert
hat.

## Aufbau

| Pfad | Inhalt |
|---|---|
| `registry/` | Das Register – Knoten, Geräte, Dienste. Die Quelle der Wahrheit. |
| `docs/` | Die Dokumentation, gegliedert nach `server/`, `plattform/`, `betrieb/`, `entscheidungen/`, `vorfaelle/`, `archiv/` |
| `src/` | Was deployt wird, und die Werkzeuge – siehe [`src/README.md`](src/README.md) |

## Werkzeuge

| Skript | Zweck |
|---|---|
| `src/utilities/inventory.py` | Bestandsaufnahme eines Knotens (JSON) |
| `src/utilities/validate_registry.py` | Register auf Fehler prüfen |
| `src/utilities/audit_registry.py` | Register gegen Inventur halten |

## Nicht zuständig

Anwendungsinterna, CHANGELOGs, Roadmaps, API-Details.
Die gehören in die jeweiligen Projekt-Repos.