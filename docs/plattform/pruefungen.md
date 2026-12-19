# Prüfungen

Wie der Gateway zu seinen Urteilen kommt. Zwei Ebenen, zwei Quellen.

## Die zwei Ebenen

| Ebene | Datei | Was | Takt |
|---|---|---|---|
| **Dienste** | `checks.py` | register-getrieben: Unit, Port, Bind, HTTP, Heartbeat, Journal | 30 s / 5 min |
| **Maschine** | `machine.py` | `/proc`, `/sys`, `systemctl show`, `dmesg` | 30 s |

`checks.py` beantwortet: „Läuft dieser Dienst, und tut er seine Arbeit?"
`machine.py` beantwortet: „Wie geht es der Maschine?"

Die Ampel in `_card_overview` fasst beides zusammen.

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

## Die Dienst-Prüfungen (`checks.py`)

| Prüfung | Typ | Quelle |
|---|---|---|
| Unit aktiv | `systemctl is-active` | Register: `unit` |
| Job-Ergebnis | `systemctl show -p Result` | Register: `kind = "job"` |
| Timer aktiv | `systemctl is-active` | Register: `timer` |
| Port lauscht | `ss -ltnH` | Register: `port` |
| Bind-Adresse | `ss -ltnH` gegen `bind` | Register: `bind` |
| HTTP antwortet | `curl -fsS` | Register: `health_url` |
| Heartbeat | `file_age`, `log_age`, `sqlite_max` | Register: `heartbeat`, `heartbeat_target`, `max_age` |
| Journal-Fehler | `journalctl -u … -p err -b` | Register: `journal_ignore` |

**Nicht jeder Dienst hat einen Heartbeat.** Er ist für Dienste gedacht,
die kontinuierlich liefern – LoggerPi und SmartHome alle 15 Minuten, bzw.
wenn das SmartHome-Gateway sendet. Eine Web-App, die auf Klicks wartet,
hat keinen Takt: Foodster, BLAST und OFB werden benutzt oder nicht. Dort
prüft die Engine nur Unit, Port und HTTP.

**Nicht gebaut:** `version_file` wird im Register geführt, aber nicht
geprüft. Es gibt keinen `check_version`.

## Die Maschinen-Werte (`machine.py`)

Diese Werte haben ein Urteil, stehen aber nicht in `checks.py`:

| Wert | Quelle | Urteil |
|---|---|---|
| CPU-Temperatur | `/sys/class/thermal/…` | `temp_warn` / `temp_crit` |
| CPU-Auslastung | `/proc/stat`, zwei Messungen | `cpu_warn` / `cpu_crit` |
| Load | `/proc/loadavg` | `load_warn` / `load_crit` |
| RAM | `/proc/meminfo` | `ram_warn` / `ram_crit` |
| zram-Swap | `/proc/meminfo`, `/proc/swaps` | `swap_warn` / `swap_crit` |
| SD-Karte | `df`, `findmnt` | `disk_warn` / `disk_crit` |
| Inodes | `df -i` | `inode_warn` / `inode_crit` |
| Hardware | `vcgencmd get_throttled` | Bitmasken |
| Root-Dateisystem | `findmnt` | `rw` → ok, `ro` → kritisch |
| Zeit | `timedatectl show` | synchronisiert / nicht |
| Failed Units | `systemctl --failed` | 0 → ok, n → kritisch |
| Kernel-Fehler | `dmesg --level=err` | 0 → ok, n → Warnung |
| MMC-Fehler | `dmesg`, gefiltert | 0 → ok, n → kritisch |
| Journal-Alter | `journalctl --list-boots` | ≥ 7 Tage → ok |
| Backups | `find` auf die NAS-Dateien | Alter pro Ziel |

Die Schwellen stehen in `[thresholds]` in `system.toml`.

## Was bewusst nicht geprüft wird

- **Historie** – keine Verläufe, keine Datenbank (ADR-013)
- **Top-Prozesse** – Momentaufnahme ohne Mehrwert für „ist etwas kaputt"
- **Benachrichtigungen** – die Alarm-Engine läuft in den Projekten
- **Volltext-Logs** – nur Zähler und die letzte Meldung
- **Zertifikate** – `certbot` braucht Schreibzugriff auf
  `/etc/letsencrypt/`, der Nutzen rechtfertigt keinen Rechte-Eingriff
- **Netzwerk-Erreichbarkeit** – kein Ping, kein DNS-Test, kein
  Internet-Check. Die Interfaces stehen in der Netzwerk-Karte, mehr nicht.
- **Unerwartete Listener** – es gibt keinen Abgleich „welche Ports sollten
  offen sein" gegen „welche sind offen"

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
- Abgelöste Seite: `plattform/statusseite.md`
- Nachfolger: `plattform/gateway.md`, `plattform/system-etage.md`