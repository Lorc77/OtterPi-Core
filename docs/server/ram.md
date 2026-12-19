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

Gemessen per cgroup (`MemoryCurrent`), seit Dezember 2026:

| Dienst | Speicher |
|---|---|
| `meshcentral` | 143,7 MB |
| `pihole-FTL` | 68,8 MB |
| `smarthome.observer` | 34,9 MB |
| `otterpi-blast` | 26,9 MB |
| `otterpi-ofb-admin` | 24,1 MB |
| `otterpi.observer` | 20,3 MB |
| `otterpi-foodster` | 14,3 MB |
| `otterpi-decalendar` | 14,1 MB |
| `otterpi-gateway` | 17,1 MB |
| `nginx` | 5,6 MB |

Summe: **369,8 MB**. Bei 582 MB benutzt bleiben 212 MB für Desktop,
Kernel, systemd und Journald.

**cgroup zählt anders als RSS:** Jede Seite wird einmal gezählt, nicht
pro Prozess. Dafür enthält der Wert auch den Page-Cache, den der Dienst
gefüllt hat. Deshalb steht Pi-hole bei 68,8 MB statt 25 – die
`gravity.db` mit 1,15 Mio. Domains liegt im Cache.

Drei Blöcke:

- **MeshCentral**: 143,7 MB – der größte Einzelposten.
- **Pi-hole**: 68,8 MB – fast alles Page-Cache der Blockliste.
- **Die vier Python-Dienste** (Observer, SmartHome, BLAST, OFB):
  zusammen 106 MB. Foodster und Decalendar sind mit 14 MB die
  sparsamsten.

## Was MeshCentral kostet

| | ohne | mit | Differenz |
|---|---|---|---|
| Benutzt | 330 Mi | 497 Mi | **+167 Mi** |
| Verfügbar | 575 Mi | 408 Mi | **−167 Mi** |
| Swap | 323 Mi | 316 Mi | −7 Mi |

Zwei Prozesse: der Launcher (57 MB) und der eigentliche Server (195 MB).
RSS zählt Shared Memory doppelt – der echte Preis ist die Delta-Zahl:
**167 MB**.

Per cgroup sind es **143,7 MB**. Die Differenz zur Delta-Zahl ist der
Page-Cache und die Kernel-Zurechnung.

Das ist der größte Einzelposten auf dem System. Zum Vergleich: alle
sechs Python-Dienste zusammen kosten 134,6 MB.

## Eine Messlücke

**PSI fehlt.** `/proc/pressure/memory` existiert nicht; der
Raspberry-Pi-Kernel hat `CONFIG_PSI` nicht gesetzt. Es gibt also keinen
Speicherdruck-Messwert, nur Momentaufnahmen.

**`MemoryCurrent` funktioniert seit Dezember 2026.** Der Memory-Controller
war per `cgroup_disable=memory` abgeschaltet – der Parameter steckt im
`chosen/bootargs` der Device-Tree-Dateien, nicht in einer
Konfigurationsdatei. Behoben durch `cgroup_enable=memory` in
`/boot/firmware/cmdline.txt`. Siehe `entscheidungen/DECISIONS.md`,
ADR-019.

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