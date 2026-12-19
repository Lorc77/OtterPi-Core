# System-Etage

Die zweite Etage: die Maschine und die Infrastruktur. Was sie zeigt, woher
die Werte kommen und wie sie gebaut ist.

Stand: Dezember 2026 · **gebaut**

## Die fünf Tabs

| Tab | Pfad | Inhalt |
|---|---|---|
| 🛡️ **Übersicht** | `/system` | globale Ampel, Integrität, Betrieb, System, Netzwerk, Backups |
| ⚡️ **Leistung** | `/system/performance` | CPU-Temp, Auslastung, Last, Frequenz, Kühlung, Kennlinie |
| 💾 **Speicher** | `/system/storage` | RAM, zram-Swap, SD-Karte, Inodes, Journal, Disk-I/O |
| ⚙️ **Dienste** | `/system/services` | Kopf-Karte + alle Dienste, mit RAM und Uptime |
| 🩺 **Diagnose** | `/system/diagnostics` | Befunde, Zustandswechsel, Log-Abfragen |

## Die zwei Darstellungsformen

| Form | Wo | Warum |
|---|---|---|
| **Karten mit Zeilen** | Übersicht, Leistung, Speicher | Temp, Load, RAM sind Zeilen mit Balken und Markern |
| **Kacheln** | Dienste | ein Dienst = eine Kachel mit Lampe, RAM, Uptime |

Die Karten folgen `status.cgi`: Balken mit Markern an den Schwellen,
Lampen mit Animationen (`pulse-warn`, `pulse-critical`).

## Die Parser — 20

**Dateien und `/proc`:**

| # | Parser | Quelle |
|---|---|---|
| 1 | `_system()` | `/proc/uptime`, `/etc/os-release`, `/proc/sys/kernel/osrelease`, `/proc/device-tree/model`, `/proc/stat` (`btime`) |
| 2 | `_temperature()` | `/sys/class/thermal/thermal_zone0/temp` |
| 3 | `_load()` | `/proc/loadavg` |
| 4 | `_cpu()` | `/proc/stat`, zwei Messungen |
| 5 | `_ram()` | `/proc/meminfo` |
| 6 | `_swap()` | `/proc/meminfo`, `/proc/swaps` |
| 7 | `_diskio()` | `/proc/diskstats`, Rate mit `state` |
| 8 | `_netdev()` | `/proc/net/dev`, Rate mit `state` |
| 9 | `_frequency()` | `/sys/.../cpufreq/`, Ø aus `time_in_state` über alle Kerne |

**Subprozesse:**

| # | Parser | Quelle |
|---|---|---|
| 10 | `_disk()` | `df`, `findmnt`, `readlink`, `df -i`, `lsblk`, `/sys/class/block/.../device/` |
| 11 | `_network()` | `hostname -I`, `ip route`, `ip -6 addr`, `/sys/class/net/` |
| 12 | `_fan()` | `/sys/class/pwm/...`, `/run/otterpi/fan-rpm`, Import aus `fan_control.py` |
| 13 | `_hardware()` | `vcgencmd get_throttled`, Bitmasken |
| 14 | `_time_sync()` | `timedatectl show -p NTPSynchronized` |
| 15 | `_failed_units()` | `systemctl --failed --no-legend` |
| 16 | `_kernel_errors()` | `dmesg --level=err`, gefiltert über `KERNEL_IGNORE` |
| 17 | `_mmc_errors()` | `dmesg`, gefiltert auf `mmc` und `error` |
| 18 | `_journal()` | `journalctl --disk-usage`, `journalctl --list-boots`, TTL 15 min |
| 19 | `_backups()` | `find` auf die NAS-Dateien, TTL 12 h |
| 20 | `service_memory()` / `service_uptime()` | `systemctl show -p MemoryCurrent …` / `-p ActiveEnterTimestamp` |

**Bewusst weggelassen:** `_certificates()` — `certbot` braucht
Schreibzugriff auf `/etc/letsencrypt/`, der Nutzen rechtfertigt keinen
Timer und keinen Rechte-Eingriff.

**Entfernt:** `_processes()` — die Zahl sagte niemandem etwas und
kostete alle 30 s einen `iterdir()` über `/proc`.

## Die Struktur

`machine.py` hat **eine** Funktion nach außen:

```python
def collect(thresholds, state=None, units=None):
    return {...}
```

Innen sind die Parser einzeln — jeder testbar, jeder mit einem eigenen
Test. Die Schwellen kommen als Parameter; `machine.py` liest das Register
nicht selbst.

`state` trägt die Werte zwischen zwei Zyklen: `_cpu`, `_diskio`,
`_netdev` und `_frequency` brauchen zwei Messungen für eine Rate.

Die Kennlinie kommt per Import aus `fan_control.py`:

```python
from fan_control import STEPS, INTERVAL, HYSTERESIS
```

Kein Parsen, keine doppelte Quelle. `fan_control.py` bleibt
self-contained.

## Die Karten

| Tab | Karte | Zeigt |
|---|---|---|
| Übersicht | 🛡️ Systemstatus | globale Ampel, 12 Zeilen Integrität, 10 Zeilen Betrieb |
| Übersicht | 🖥️ System | Hostname, Hardware, OS, Kernel, Kernel-Fehler, Boot, Uptime |
| Übersicht | 🌐 Netzwerk | IPv4, Gateway, IPv6, MAC, Interfaces, Traffic |
| Übersicht | 💾 Backups | drei Ziele mit Datei, Alter, Größe |
| Leistung | ⚡️ Leistung | Temp, Auslastung, Last, Frequenz |
| Leistung | ❄️ Kühlung | RPM, Kennlinie, Regelung |
| Speicher | 🧠 RAM | RAM-Balken, zram-Swap |
| Speicher | 💾 SD-Karte | Modell, Belegung, Inodes, MMC-Fehler, Journal, Disk-I/O |
| Dienste | ⚙️ Dienste | Zustandsverteilung, Failed Units, Kacheln |
| Diagnose | 🩺 Befunde | was nicht grün ist, mit Log-Link pro Befund |
| Diagnose | 🕘 Zustandswechsel | die letzten 100 Wechsel im RAM |
| Diagnose | 📜 Logs | Dropdown aller Units, Zeitraum, Priorität, Zeilen |

## Die Schwellen

Aus `[thresholds]` in `system.toml`:

| Maß | warn | crit |
|---|---|---|
| RAM | 70 | 85 |
| CPU-Temp | 65 | 80 |
| SD-Karte | 75 | 90 |
| Load | 50 | 87.5 |
| CPU-Auslastung | 80 | 95 |
| Swap | 50 | 80 |
| Inodes | 80 | 90 |
| Journal | 7 Tage | — |

## Der Zugang

`status.makki.route64.de` zeigt auf `127.0.0.1:8020/system`. Der Vhost ist
LAN-only (`allow`/`deny`). Zusätzlich hat der `makki`-Vhost einen
`/system`-Block mit derselben Grenze.

`status.cgi` ist abgelöst, `fcgiwrap` deinstalliert. Siehe
`plattform/statusseite.md`.

## Was Etage 2 nicht zeigt

- **Historie** — keine Verläufe, keine Datenbank (ADR-013)
- **Aktionen** — kein Neustart, kein sudo (ADR-004)
- **Anwendungsinterna** — Queue, Jobs, Batches gehören in die Projekte
- **Zertifikate** — bewusst weggelassen, siehe oben