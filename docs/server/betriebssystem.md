# Betriebssystem

Welches System läuft, wie es eingestellt ist – und warum.

## Otter

| | |
|---|---|
| Distribution | Debian 13 (trixie) |
| Architektur | arm64 |
| Dateisystem | ext4 auf microSD |
| Swap | zram, im RAM |

## Dateisystem: ext4 mit `noatime`

`noatime` verhindert, dass bei jedem Lesezugriff die Zugriffszeit
aktualisiert wird. Auf einer SD-Karte ist das der Unterschied zwischen
„ein paar Schreibvorgänge pro Minute" und „keine".

Prüfen: `findmnt /`

## Swap: zram statt SD

Der Swap liegt im RAM (`/dev/zram0`), nicht auf der Karte. Ein SD-Swap
würde bei Speicherdruck die Karte malträtieren – und wäre ohnehin
langsamer als das, was er retten soll.

## Das Schreiblast-Prinzip

> So wenig dauerhafte Schreiblast wie sinnvoll.

Umgesetzt:

- `noatime`
- zram statt SD-Swap
- Pi-hole Query Logging aus
- Journal persistent, aber begrenzt (300 MB)
- `logrotate`
- `fstrim`
- DynDNS ohne Logdatei
- keine Monitoring-Datenbank
- keine Dashboard-Historie

Details und Konsequenzen: `betrieb/wartung.md`.

## Der Unterschied zum Logger

| | Otter | Logger |
|---|---|---|
| Distribution | Debian 13 (trixie) | Raspbian 11 (bullseye) |
| Architektur | arm64 | armv7l (32-Bit) |
| Python | 3.13 | **3.9** |
| Swap | zram | keiner |
| Support | aktuell | **abgelaufen seit 08/2026** |

Der Logger ist technisch zwei Generationen zurück. Das ist der Grund,
warum Skripte für beide Knoten mit Python 3.9 laufen müssen – und warum
ein Distributionswechsel irgendwann fällig ist.

## Was hier bewusst nicht steht

Die aktuelle Kernel-Version, der Belegungsstand, die Paketliste. Das
steht im Register und in der Inventur.