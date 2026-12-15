# Alarmierung

Wie der OtterPi meldet, dass etwas nicht stimmt.

Stand: Dezember 2026

## Kurz

Es gibt eine Alarm-Engine. Sie läuft im `otterpi.observer.service` und
prüft regelmäßig, ob Messwerte und Gerätezustände im erlaubten Bereich
liegen. Ist etwas außerhalb, geht eine Meldung raus.

**Dieselbe Engine läuft ein zweites Mal im `smarthome.observer.service`.**
Beide Instanzen sind unabhängig konfiguriert – jede hat ihr eigenes
Konfigurationsverzeichnis (`OTTERPI_CONFIG_DIR` bzw.
`SMARTHOME_CONFIG_DIR`).

## Kanäle

E-Mail, ntfy oder Webhook – je nach Konfiguration, auch mehrere
gleichzeitig.

## Konfiguration

Pro Instanz ein eigenes Verzeichnis:

| Dienst | Variable |
|---|---|
| `otterpi.observer` | `OTTERPI_CONFIG_DIR` |
| `smarthome.observer` | `SMARTHOME_CONFIG_DIR` |

Darin liegen Schwellen, Empfänger und Kanäle. Das SMTP-Passwort steht
jeweils in der `.env`.

**Diese Schwellen betreffen Messwerte** – Freezer-Temperatur,
Klimaschrank-Grenzen, Sensorbereiche. Sie gehören zum jeweiligen Projekt.

Die Schwellen für **Systemmaße** (RAM, CPU-Temperatur, SD-Karte, Load)
stehen dagegen in `registry/system.toml` und betreffen nur die Bewertung
auf der Statusseite.

## Details

Die Implementierung gehört ins **LoggerPi-OtterPi-Projekt**. Hier steht
nur, dass es die Alarmierung gibt und wo sie eingestellt wird.