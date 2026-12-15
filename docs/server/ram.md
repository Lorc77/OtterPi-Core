# Arbeitsspeicher

Wieviel RAM der Otter hat, wer ihn verbraucht – und was ein einzelner
Dienst kostet. Gemessen am 15. Dezember 2026.

## Die Basis

| | |
|---|---|
| Gesamt | 905 Mi |
| Verfügbar (ohne MeshCentral) | 575 Mi |
| Swap | 904 Mi, davon 323 Mi belegt |
| zram | 310,9 MB Daten → 75,4 MB komprimiert (4:1) |

Der Swap sieht hoch aus, ist aber billig: 323 MB ausgelagert kosten nur
75 MB echtes RAM. Effektiv stehen 905 + 75 = **980 MB** zur Verfügung.

## Wer den Speicher hält

| Prozess | RSS |
|---|---|
| `otterpi_observer` | 26 MB |
| `pihole-FTL` | 25 MB |
| `smarthome_observer` | 20 MB |
| `wf-panel-pi` | 15 MB |
| `blast` | 12 MB |
| `systemd-journald` | 12 MB |
| `ofb-admin` | 12 MB |
| `foodster` | 11 MB |
| `labwc` | 11 MB |
| `decalendar` | 11 MB |
| `wireplumber` | 11 MB |
| `NetworkManager` | 11 MB |

Drei Blöcke:

- **Python-Dienste** (Observer, SmartHome, BLAST, OFB, Foodster,
  Decalendar): ~90 MB. Sechs venvs mit eigenem Interpreter.
- **Desktop** (`wf-panel-pi`, `labwc`, `wireplumber`,
  `xdg-desktop-portal`): ~50 MB. Der Preis für ADR-016.
- **Pi-hole**: 25 MB.

## Was MeshCentral kostet

| | ohne | mit | Differenz |
|---|---|---|---|
| Benutzt | 330 Mi | 497 Mi | **+167 Mi** |
| Verfügbar | 575 Mi | 408 Mi | **−167 Mi** |
| Swap | 323 Mi | 316 Mi | −7 Mi |

Zwei Prozesse: der Launcher (57 MB) und der eigentliche Server (195 MB).
RSS zählt Shared Memory doppelt – der echte Preis ist die Delta-Zahl:
**167 MB**.

Das ist der größte Einzelposten auf dem System. Zum Vergleich: alle
sechs Python-Dienste zusammen kosten 90 MB.

## Zwei Messlücken

**`MemoryCurrent` ist nicht verfügbar.** Obwohl `MemoryAccounting=yes`
gesetzt ist, liefert `systemctl show -p MemoryCurrent` für alle Dienste
`[not set]`. Deshalb die RSS-Zahlen – die zählen Shared Memory doppelt.

Die Ursache steht in der Kernel-Kommandozeile:

```
cgroup_disable=memory
```

Der Memory-Controller ist beim Boot abgeschaltet – vermutlich eine
Voreinstellung des Raspberry-Pi-OS-Images. `cgroup.controllers` zeigt
nur `cpuset cpu io pids`, und `MemoryAccounting=yes` läuft ins Leere.

**Behebbar** durch Entfernen des Parameters in
`/boot/firmware/cmdline.txt` und einen Reboot. Danach liefert
`MemoryCurrent` echte Pro-Dienst-Werte. Der Preis: ein Reboot und ein
paar Prozent CPU für die Seiten-Buchhaltung. Noch nicht entschieden.

**PSI fehlt.** `/proc/pressure/memory` existiert nicht; der
Raspberry-Pi-Kernel hat `CONFIG_PSI` nicht gesetzt. Es gibt also keinen
Speicherdruck-Messwert, nur Momentaufnahmen.

## Was daraus folgt

- **Der Puffer ist kleiner geworden.** 408 Mi verfügbar sind okay, aber
  nicht mehr viel.
- **Der Desktop ist der zweitgrößte Posten** nach MeshCentral.
- **Die Python-Dienste sind einzeln klein, in Summe groß.** Sechs venvs
  mit eigenem Interpreter kosten mehr als ein gemeinsamer.
- **zram trägt.** Ohne die 4:1-Kompression läge der Swap auf der Karte
  und das System wäre deutlich langsamer.

## Messen

````bash
free -h
ps aux --sort=-%mem | head -16
zramctl
grep -E "^(MemTotal|MemAvailable|SwapTotal|SwapFree)" /proc/meminfo