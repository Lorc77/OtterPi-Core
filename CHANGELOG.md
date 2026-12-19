# Changelog

Alle nennenswerten Änderungen an diesem Projekt.

Das Format folgt [Keep a Changelog](https://keepachangelog.com/de/1.1.0/),
die Versionierung [Semantic Versioning](https://semver.org/lang/de/).

## [Unreleased]

## [1.1.0] - 2026-12-19

Etage 3 ist vollständig. Der fünfte Tab.

### Hinzugefügt

- **Diagnose-Tab** `/system/diagnostics`
- **Befunde-Karte** — was nicht grün ist, mit Log-Link pro Befund
- **Zustandswechsel** — die letzten 100 Wechsel im RAM
- **Logs-Karte** — Dropdown aller Units, Zeitraum, Priorität, Zeilen
- **Log-Seite** — `journalctl` mit Leitplanken, Journal-Reichweite
- **Sonderfälle** — System (alle) und Kernel

### Geändert

- **`_card_findings`** zählt alle Register-Dienste, nicht nur die
  geprüften — der LoggerPi-Observer erscheint jetzt als „nicht prüfbar"

## [1.0.0] - 2026-12-19

Etage 2 ist vollständig. `status.cgi` und `fcgiwrap` sind abgelöst.

### Hinzugefügt

- **Etage 2** mit vier Tabs: Übersicht, Leistung, Speicher, Dienste
- **Übersicht-Karte** mit globaler Ampel, 12 Zeilen Integrität und
  10 Zeilen Betrieb
- **Kühlungs-Karte** mit Lüfterkennlinie (neun Stützpunkte), Marker und
  Regelung
- **Backups-Karte** mit drei Zielen (LoggerPi, SmartHome, Foodster)
- **Kopf-Karte** auf `/system/services` mit Zustandsverteilung und
  Failed Units
- **Vier stille Fehler**: Zeit-Synchronisation, Failed Units,
  Kernel-Fehler, MMC-Fehler
- **Journal-Alter** aus `journalctl --list-boots`, gelb unter 7 Tagen
- **Frequenz-Durchschnitt** aus `time_in_state` über alle Kerne
- **RAM und Laufzeit** pro Dienst in den Kacheln
- **Tab-Leiste** auf Etage 2
- **Etagen-Buttons** nur im LAN (Renderer prüft `X-Real-IP`)
- **Zweispaltiges Karten-Grid** mit Breakpoint bei 700 px

### Geändert

- **Werte nur auf Etage 2** — die Einstiegsseite zeigt keine Zahlen
  mehr (ADR-005)
- **`/system/services` zeigt alle Gruppen**, auch die Anwendungen
- **Buttons auf Etage 2 ausgeblendet**
- **Deutsche Monatsnamen** im Boot-Zeitstempel
- **Einheitliche Kartenabstände** (20 px zwischen Karten, 8 px innen)

### Entfernt

- **`status.cgi`** — abgelöst, liegt als Zeitdokument unter
  `src/dashboard/status.cgi`
- **`fcgiwrap`** — gestoppt, deaktiviert, deinstalliert
- **`/var/www/status`** — geleert, nur der ACME-Webroot bleibt
- **Prozesszahl** — ohne Urteil, kostete alle 30 s einen `iterdir()`
- **`_certificates()`** — bewusst nicht gebaut (kein Schreibzugriff auf
  `/etc/letsencrypt/`)

### Behoben

- **`service_memory` und `service_uptime`** ordneten die Werte falsch zu:
  `systemctl show` gibt die Properties je nach Aufruf in anderer
  Reihenfolge aus. Die Blöcke werden jetzt an der Leerzeile getrennt.
- **Frequenz zeigte immer den Maximalwert** — der Momentwert fiel immer
  in die Aktivitätsphase des Checkers. Jetzt steht der Ø daneben.
- **Emoji-Darstellung** — `⚙️`, `⚡️`, `🛡️`, `🖥️`, `⛪️` mit
  Variation Selector, damit sie in jedem Browser farbig sind.

## [0.1.0] - 2026-12-16

Der Gateway als Dienst, Etage 1.

### Hinzugefügt

- **Check-Engine** (`checks.py`) mit vier Zuständen (ADR-006)
- **Renderer** (`render.py`) mit Kacheln aus dem Register
- **Register** (`registry/services.toml`, `registry/system.toml`)
- **Deployment** (`install.sh`, `update.sh`, `uninstall.sh`, Wrapper)
- **Vhosts** `makki.route64.de` und `zoology.makki.route64.de`
- **Tests** und Ruff

### Geändert

- **`index.html`** abgelöst — der Gateway ist die Startseite

## [1.0-baseline] - 2026-09-01

Der erste Stand: Dokumentation und Dashboard.

### Hinzugefügt

- Erste Dokumentation (später nach `docs/archiv/` verschoben)
- `status.cgi` als Shell-Dashboard
- `index.html` als statisches Portal
- Lüftersteuerung (`fan_control.py`, `fan_rpm.py`)
- Zertifikatsprüfung (`check-mesh-cert.sh`)

[Unreleased]: https://github.com/Lorc77/OtterPi-Core/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/Lorc77/OtterPi-Core/releases/tag/v1.0.0
[1.0-baseline]: https://github.com/Lorc77/OtterPi-Core/releases/tag/v1.0-baseline