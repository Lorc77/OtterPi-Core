# Lüftersteuerung

Temperaturgeregelter PWM-Lüfter mit Tacho-Auswertung – selbst gebaut,
bewusst klein gehalten.

Stand: Dezember 2026

## Zweck

Der Raspberry Pi 4 wird im Gehäuse warm. Ein Lüfter, der nur ein- und
ausgeschaltet wird, springt ständig an und ist hörbar. Stattdessen wird
die Drehzahl über den separaten PWM-Eingang stufenweise an die
CPU-Temperatur angepasst.

Zusätzlich wird das Tacho-Signal ausgewertet, damit man sieht, ob der
Lüfter überhaupt dreht.

## Hardware

| | |
|---|---|
| Lüfter | Noctua NF-A4x10 5V PWM |
| Größe | 40 × 40 × 10 mm |
| Versorgung | 5 V, max. ca. 70 mA |
| Anschluss | 4-polig (GND, +5 V, Tacho, PWM) |

Der Motor wird direkt über die 5-V-Schiene des Pi versorgt. Der GPIO
liefert **nur** das PWM-Steuersignal – kein MOSFET nötig.

## Verkabelung

| Raspberry Pi | Physischer Pin | Lüfter |
|---|---:|---|
| +5 V | 4 | Pin 2 (gelb) |
| GND | 6 | Pin 1 (schwarz) |
| GPIO18 | 12 | Pin 4 (blau) – PWM |
| GPIO17 | 11 | Pin 3 (grün) – Tacho |

GPIO17 braucht einen **Pull-up**, sonst bleibt das Tacho-Signal offen.
Das erledigt `pi-fan.service` beim Start:

```
ExecStartPre=/usr/bin/pinctrl set 17 pu
```

## Regelung

Hardware-PWM über `pwmchip0/pwm0` mit **25 kHz** (Periode 40 000 ns).
Keine Software-PWM, kein Bit-Banging.

| CPU-Temperatur | PWM |
|---|---|
| unter 50 °C | **0 %** (aus) |
| 50 °C | 20 % |
| 55 °C | 30 % |
| 60 °C | 40 % |
| 65 °C | 50 % |
| 70 °C | 60 % |
| 75 °C | 70 % |
| 80 °C | 80 % |
| 85 °C | 90 % |
| 90 °C | 100 % |

**Hochregeln sofort, herunterregeln mit 3 °C Hysterese.** Der Lüfter
springt bei 50 °C an und geht erst unter 47 °C wieder aus. Ohne Hysterese
würde er bei 50 °C dauernd takten.

Abfrageintervall: **5 Sekunden**. Die PWM wird nur geschrieben, wenn sich
die Stufe tatsächlich ändert.

## RPM-Messung

| | |
|---|---|
| GPIO | 17 (`gpiochip0`, Line 17) |
| Schnittstelle | libgpiod, Flankenerkennung (steigend) |
| Impulse pro Umdrehung | 2 |
| Messfenster | **5 Sekunden** |
| Ausgabe | `/run/otterpi/fan-rpm` |

Die Datei liegt in `/run` – also im RAM. Kein Schreiben auf die SD-Karte,
und nach einem Reboot ist sie ohnehin weg.

Geschrieben wird atomar (`.tmp` + `os.replace`), damit das Dashboard nie
eine halb geschriebene Datei liest.

## Software

Zwei getrennte Dienste – bewusst:

| Dienst | Aufgabe | Logging |
|---|---|---|
| `pi-fan.service` | Temperatur lesen, PWM setzen | **aus** (`StandardOutput=null`) |
| `fan-rpm.service` | Tacho zählen, RPM schreiben | ins Journal |

Die Trennung hat einen Grund: Die Regelung soll **nichts** tun, was nicht
nötig ist. Kein Log, kein Netzwerk, kein Dateizugriff außer dem PWM-Wert.
Die RPM-Messung ist Diagnose und darf reden.

Dateien:

```
/usr/local/lib/otterpi/fan_control.py
/usr/local/lib/otterpi/fan_rpm.py
```

## Was bewusst nicht gemacht wurde

- **Kein RPM-Regelkreis.** Die Temperatur ist die einzige Führungsgröße.
  Der Lüfter dreht, was die Kennlinie sagt – nicht, was das Tacho meldet.
- **Keine Interpolation.** Feste Stufen statt Gerade. Einfacher zu
  verstehen, einfacher zu prüfen.
- **Keine Software-PWM.** Hardware-PWM kostet keine CPU.
- **Kein Polling des Tachos.** Flankenerkennung im Kernel, nicht in Python.
- **Kein Dauer-Logging.** Die Regelung schreibt nichts.

## Bekannte Abweichung

Die Entwicklungsdoku nennt ein RPM-Messfenster von **2 Sekunden**.
Der Code verwendet **5 Sekunden** (`MEASURE_SECONDS = 5.0`). Der Code ist
maßgeblich; die Doku ist an dieser Stelle veraltet.

## Bezug zum Dashboard

Die Statusseite zeigt Temperatur, RPM und die Kennlinie mit den neun
Stützpunkten. Sie liest `/run/otterpi/fan-rpm` und
`/sys/class/thermal/thermal_zone0/temp` – dieselben Quellen wie die
Dienste selbst.

## Der Logger hat auch einen Lüfter

Der `observer` (Pi 3) hat ebenfalls einen Lüfter – aber **ungeregelt**:
Er hängt fest an 5 V und läuft permanent.

Kein Dienst, kein PWM, keine Tacho-Auswertung. Das ist bewusst: Der Pi 3
wird nicht so heiß wie der Pi 4, und ein Dauerläufer reicht dort.

**Konsequenz für die Statusseite:** Für den Logger gibt es keine
Drehzahl. Was dort fehlt, ist nicht kaputt – es ist nicht vorhanden.

Der Unterschied steht im Register unter `nodes.*.cooling`.