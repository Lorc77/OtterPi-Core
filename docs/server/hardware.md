# Hardware

Was physisch da steht – und was man kaufen müsste, um es nachzubauen.
Aktuelle Messwerte stehen nicht hier, sondern im Register und in der
Inventur.

## Der Otter

| | |
|---|---|
| Modell | Raspberry Pi 4 Model B Rev 1.5 |
| CPU | 4 Kerne, arm64 |
| RAM | 1 GB |
| Speicher | microSD, 58 GB (Root) |
| Boot-Partition | `/dev/mmcblk0p1`, 505 MB, `/boot/firmware` |
| Netzwerk | Ethernet (WLAN vorhanden, ungenutzt) |

**Warum 1 GB reicht:** Die Dienste sind klein, es gibt keine Datenbank
im Hintergrund, keinen Container, kein Monitoring-System. Der Engpass ist
nicht der RAM, sondern die SD-Karte.

## Kühlung

| | |
|---|---|
| Lüfter | Noctua NF-A4x10 5V PWM |
| Versorgung | 5-V-Schiene des Pi |
| PWM | GPIO18, Hardware-PWM, 25 kHz |
| Tacho | GPIO17, Pull-up |

Die Regelung ist temperaturabhängig, der Tacho wird separat ausgewertet.
Details: `plattform/lueftersteuerung.md`.

## Der Logger

| | |
|---|---|
| Modell | Raspberry Pi 3 Model B Rev 1.2 |
| CPU | 4 Kerne, armv7l (32-Bit) |
| RAM | 944 MB |
| Swap | keiner |
| Kühlung | Lüfter fest an 5 V, keine Regelung |

Der Logger ist die schwächere Maschine – und die einzige ohne
Backup-Timer. Siehe `betrieb/recovery-clone.md`.

## Nachbau

Wer das Gerät nachbauen will, braucht: Pi 4B (1 GB genügt), microSD,
Noctua NF-A4x10 5V PWM, 4-Pin-auf-GPIO-Verkabelung, Gehäuse, Netzteil.

## Was hier bewusst nicht steht

Aktuelle Werte – RAM-Auslastung, Kernel, IP-Adressen, Speicherbelegung.
Die stehen im Register (`registry/system.toml`) und in der Inventur.