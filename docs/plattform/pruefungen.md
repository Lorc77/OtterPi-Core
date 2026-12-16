# Prüfungen

Der Katalog: was die neue Statusseite prüfen soll. Das ist die Vorlage
für die Check-Engine – nicht die Implementierung.

## Vier Zustände

| | Bedeutung |
|---|---|
| 🟢 grün | geprüft, in Ordnung |
| 🟡 gelb | läuft, aber auffällig – Heartbeat zu alt, Bind weicht ab, weicher Check fehlgeschlagen |
| 🔴 rot | läuft nicht, oder ein harter Check ist fehlgeschlagen |
| ⚪ grau | nicht prüfbar – keine Unit, keine Checks, oder anderer Knoten |

Gelb ist die interessante Farbe. Sie ist der Grund, warum ein laufender
Prozess nicht mit „gesund" verwechselt wird. Grau ist die ehrliche: Wo
nichts geprüft wurde, wird nichts behauptet.

### Hart und weich

| Typ | Checks | Wirkung |
|---|---|---|
| hart | `unit`, `timer`, `port`, `http` | Fehler → rot |
| weich | `bind`, `heartbeat`, `journal` | Fehler → gelb |

Die Unterscheidung ist der Grund, warum ein Dienst, der läuft aber zu
weit offen ist, gelb wird statt rot.

## Prüfgruppen

### Dienst

| Prüfung | Typ | Quelle |
|---|---|---|
| Unit aktiv | `systemctl is-active` | Register: `unit` |
| Port lauscht | `ss` | Register: `port`, `bind` |
| HTTP antwortet | `http` | Register: `health_url` |
| Version | `version_file` | Register |
| Heartbeat | `file_age`, `log_age`, `sqlite_max` | Register |
| Journal-Fehler | `journalctl -p err` | Register: `journal_ignore` |

**Nicht jeder Dienst hat einen Heartbeat.** Er ist für Dienste gedacht,
die kontinuierlich liefern – LoggerPi und SmartHome alle 15 Minuten, bzw.
wenn das SmartHome-Gateway sendet. Eine Web-App, die auf Klicks wartet,
hat keinen Takt: Foodster, BLASTund OFB werden benutzt oder nicht. Dort
prüft die Engine nur Unit, Port und HTTP.

### Netzwerk

- Gateway erreichbar
- DNS löst auf
- Internet erreichbar
- `eth0` up, `wlan0` erwartet down

### Hardware

- CPU-Temperatur (Schwellen aus `[thresholds]`)
- `vcgencmd get_throttled`: Unterspannung, Drosselung, Temperatur-Limit
- SD-Karte: Belegung, Inodes

### Speicher

- RAM, zram-Swap
- Root-Dateisystem schreibbar

### Sicherheit

- Erwartete Ports offen
- **Unerwartete** Listener → Warnung
- Zertifikate gültig, Ablaufdatum

### Backup

- Alter der letzten Sicherung pro Ziel

### Journal

- Deckt das Journal mindestens `journal_min_days` (7) ab?
  Weniger heißt: Die Historie ist zu kurz für eine Diagnose.

## Was bewusst nicht geprüft wird

- **Historie** – keine Verläufe, keine Datenbank
- **Top-Prozesse** – Momentaufnahme ohne Mehrwert für „ist etwas kaputt"
- **Benachrichtigungen** – die Alarm-Engine läuft in den Projekten
- **Volltext-Logs** – nur Zähler und die letzte Meldung

## Prüftypen statt Shell

Das Register beschreibt **was** geprüft wird, nicht **wie**:

```
heartbeat = "sqlite_max"
heartbeat_target = "/var/lib/…/batches.sqlite3"
max_age = "30m"
```

Die Engine kennt `file_age`, `log_age`, `sqlite_max`, `http`. Kein
Kommando in der Konfiguration, keine Injection, keine unprüfbaren
Sonderfälle.

## Wer prüft, läuft als derselbe User

Ein Prüfdienst, der Datenbanken liest, läuft als derselbe Benutzer wie
die Dienste, die diese Datenbanken schreiben. SQLite legt im WAL-Modus
`-shm` und `-wal` mit den Rechten des öffnenden Prozesses an — ein
Fremduser mit ACLs erzeugt Dateien, die die eigentlichen Dienste nicht
mehr schreiben können.

Rechte werden nicht verbogen, damit ein fremder User darf. Entweder
derselbe User, oder die API des Dienstes.

## Bezug

- Register: `registry/services.toml`, `registry/system.toml`
- Schwellen: `[thresholds]` in `system.toml`
- Bestehende Seite: `plattform/statusseite.md`