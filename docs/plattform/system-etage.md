# System-Etage

Die zweite Etage: die Maschine und die Infrastruktur. Was sie zeigt, woher
die Werte kommen und in welcher Reihenfolge sie gebaut wird.

Stand: Dezember 2026 · geplant, nicht gebaut

## Die vier Tabs

| Tab | Pfad | Inhalt |
|---|---|---|
| **Übersicht** | `/system` | globale Ampel, Integrität, System, Netzwerk, Zertifikate, Backups |
| **Leistung** | `/system/performance` | CPU-Temp, Load, Frequenz, Prozesse, Kühlung, Kennlinie |
| **Speicher** | `/system/storage` | RAM, zram-Swap, SD-Karte, Inodes, Journal, Disk-I/O |
| **Dienste** | `/system/services` | alle 23 Dienste, mit RAM und Uptime |

## Die zwei Darstellungsformen

| Form | Wo | Warum |
|---|---|---|
| **Karten mit Zeilen** | Übersicht, Leistung, Speicher | Temp, Load, RAM sind Zeilen mit Balken und Markern |
| **Kacheln** | Dienste | ein Dienst = eine Kachel mit Lampe, Buttons, RAM |

Die Karten folgen `status.cgi`: Balken mit Markern an den Schwellen,
Lampen mit Animationen (`pulse-warn`, `pulse-critical`).

## Die Parser — 16

**Bestehend (aus `status.cgi`):**

| # | Parser | Quelle |
|---|---|---|
| 1 | `_system()` | `/proc/uptime`, `/etc/os-release`, `uname`, `/proc/device-tree/model`, `nproc`, `/proc/meminfo` |
| 2 | `_temperature()` | `/sys/class/thermal/thermal_zone0/temp` |
| 3 | `_load()` | `/proc/loadavg` |
| 4 | `_ram()` | `/proc/meminfo` |
| 5 | `_swap()` | `/proc/swaps`, `/proc/meminfo` |
| 6 | `_disk()` | `df`, `findmnt`, `lsblk`, `/sys/class/block/.../device/` |
| 7 | `_network()` | `hostname -I`, `ip route`, `ip -6 addr`, `/sys/class/net/` |
| 8 | `_fan()` | `/sys/class/pwm/...`, `/run/otterpi/fan-rpm`, `fan_control.STEPS` |
| 9 | `_hardware()` | `vcgencmd get_throttled` |

**Neu:**

| # | Parser | Quelle | Takt |
|---|---|---|---|
| 10 | `_certificates()` | `certbot certificates` | 5 min |
| 11 | `_journal()` | `journalctl --disk-usage` | 5 min |
| 12 | `_backups()` | `stat` auf die NAS-Dateien | 5 min |
| 13 | `_diskio()` | `/proc/diskstats` | 30 s |
| 14 | `_netdev()` | `/proc/net/dev` | 30 s |
| 15 | `service_memory()` | `systemctl show -p MemoryCurrent -p MemoryPeak -p MemorySwapCurrent` | 30 s |
| 16 | `service_uptime()` | `systemctl show -p ActiveEnterTimestamp` | 30 s |

## Die Struktur

`machine.py` hat **eine** Funktion nach außen:

```python
def collect(thresholds):
    return {...}
```

Innen sind die 16 Parser einzeln — jeder testbar, jeder mit einem
eigenen Test. Die Schwellen kommen als Parameter; `machine.py` liest das
Register nicht selbst.

Die Kennlinie kommt per Import aus `fan_control.py`:

```python
from fan_control import STEPS, INTERVAL, HYSTERESIS
```

Kein Parsen, keine doppelte Quelle. `fan_control.py` bleibt
self-contained.

## Die Stufen

| Stufe | Parser | Ergebnis |
|---|---|---|
| **0** | CSS nach `static/gateway.css` | `render.py` schrumpft, bevor es wächst |
| **1** | 1–5 (Dateien) | System, Temperatur, Load, RAM, Swap |
| **2** | 6–9 (Subprozesse) | SD-Karte, Netzwerk, Kühlung, Hardware |
| **3** | 13–14 (neue Dateien) | Disk-I/O, Netzwerk-Traffic |
| **4** | 10–12, 15–16 (teuer) | Zertifikate, Journal, Backups, RAM pro Dienst, Uptime |

Nach jeder Stufe: Tests, `ruff`, `pytest`, Commit, Push, Deploy, Prüfen.

## Die Schwellen

Aus `[thresholds]` in `system.toml`:

| Maß | warn | crit |
|---|---|---|
| RAM | 70 | 85 |
| CPU-Temp | 65 | 80 |
| SD-Karte | 75 | 90 |
| Load | 50 | 87.5 |
| Swap | 50 | 80 |
| Inodes | 80 | 90 |

## Der Zugang

`status.makki.route64.de` bleibt der Vhost. Er zeigt heute auf
`status.cgi`, später auf `127.0.0.1:8020/system`. Der Vhost ist
LAN-only (`allow`/`deny`), Etage 2 erbt das.

`status.cgi` bleibt produktiv, bis Etage 2 nachweislich dasselbe kann
(ADR-002). Dann fällt `fcgiwrap` mit weg.

## Was Etage 2 nicht zeigt

- **Historie** — keine Verläufe, keine Datenbank (ADR-013)
- **Aktionen** — kein Neustart, kein sudo (ADR-004)
- **Anwendungsinterna** — Queue, Jobs, Batches gehören in die Projekte