# 🦦 OtterPi – Status Dashboard v3.4

Stand: 06.09.2026

System: `otterpi`

## 1. Produktiver Zustand

Das Status-Dashboard v3.4 ist produktiv.

Produktive Datei:

`/var/www/status/cgi-bin/status.cgi`

Das Dashboard läuft als Shell-CGI über nginx und fcgiwrap.

Die v3.4-Oberfläche bleibt bewusst leichtgewichtig und verwendet weiterhin keine Datenbank und keine historische Messwertspeicherung.

## 2. RPM-Erfassung

Die RPM-Erfassung wurde in v3.4 aus dem CGI herausgelöst.

Das CGI startet keinen Python-RPM-Messprozess mehr.

Stattdessen läuft ein separater systemd-Dienst:

`fan-rpm.service`

Dieser überwacht dauerhaft den Tacho-Eingang:

`GPIO17`

Die Erfassung erfolgt ereignisbasiert über die Linux GPIO Event API / libgpiod.

Es findet kein hochfrequentes GPIO-Polling statt.

## 3. RPM-Datenfluss

```text
GPIO17 / Tacho
      │
      ▼
fan-rpm.service
      │
      │ Rising Edge Events
      ▼
RPM-Berechnung
      │
      ▼
/run/otterpi/fan-rpm
      │
      │ RAM / tmpfs
      ▼
status.cgi
      │
      ▼
HTML
```

Die Datei `/run/otterpi/fan-rpm` enthält ausschließlich den zuletzt berechneten RPM-Wert.

Da `/run` als RAM-basiertes tmpfs betrieben wird, entstehen durch diese Runtime-Datei keine permanenten Schreibzugriffe auf die SD-Karte.

## 4. RPM-Messung

Verwendete GPIO-Schnittstelle:

`/dev/gpiochip0`

Tacho-Eingang:

`GPIO17`

Physischer Pin:

`Pin 11`

Flanke:

`Rising Edge`

Tachoauflösung:

`2 Impulse pro Umdrehung`

Messintervall:

`5 Sekunden`

Die RPM werden aus der Anzahl der innerhalb des Messfensters erkannten Tachoimpulse berechnet.

Beispiel:

```text
135 Pulse
5 Sekunden
≈ 810 RPM
```

Der zuletzt berechnete Wert wird im RAM bereitgestellt.

## 5. Verhalten bei fehlender RPM-Erfassung

Die RPM-Erfassung darf das Status-Dashboard nicht blockieren.

Wenn:

- `fan-rpm.service` nicht läuft,
- GPIO17 nicht verfügbar ist,
- keine Tachoimpulse vorhanden sind,
- die RPM-Datei nicht vorhanden ist,
- die RPM-Daten ungültig sind,

liefert `status.cgi` trotzdem unmittelbar eine vollständige HTML-Seite.

In diesem Fall wird RPM als nicht verfügbar beziehungsweise `0 RPM` behandelt.

Es erfolgt kein Python-Aufruf aus dem CGI und keine Wartezeit auf eine RPM-Messung.

## 6. CGI-Implementierung

Die produktive CGI-Anwendung liest ausschließlich:

`/run/otterpi/fan-rpm`

Der bisherige direkte Aufruf von:

`/usr/local/bin/fan_rpm.py`

wurde vollständig entfernt.

Damit besteht beim Dashboard-Aufruf keine Abhängigkeit mehr von der GPIO-Erfassung.

Dies verhindert insbesondere, dass ein hängender RPM-Prozess das CGI blockiert oder GPIO17 dauerhaft belegt.

## 7. Lüftersteuerung

Die eigentliche temperaturabhängige Lüfterregelung bleibt vollständig von der RPM-Erfassung getrennt.

Dienst:

`pi-fan.service`

Software:

`/usr/local/lib/otterpi/fan_control.py`

Führungsgröße:

CPU-Temperatur

PWM-GPIO:

`GPIO18`

PWM-Kanal:

`pwmchip0 / pwm0`

PWM-Frequenz:

`25 kHz`

Die RPM werden nicht als Regelgröße verwendet.

## 8. Aktuelle Temperaturkennlinie

Die produktiv verwendete Kennlinie lautet:

| CPU-Temperatur | PWM |
|---:|---:|
| < 45 °C | 0 % |
| ab 45 °C | 20 % |
| ab 50 °C | 30 % |
| ab 55 °C | 40 % |
| ab 60 °C | 50 % |
| ab 65 °C | 60 % |
| ab 70 °C | 70 % |
| ab 75 °C | 80 % |
| ab 80 °C | 90 % |
| ab 85 °C | 100 % |

Hysterese:

`3 °C`

Temperaturprüfung:

`alle 5 Sekunden`

## 9. Produktive Utility-Dateien

Systemweite OtterPi-Utilities befinden sich unter:

`/usr/local/lib/otterpi/`

Aktuell:

```text
/usr/local/lib/otterpi/
├── fan_control.py
└── fan_rpm.py
```

Beide Dateien gehören `root:root` und sind für den normalen Betrieb nicht aus dem Benutzer-Home-Verzeichnis erforderlich.

## 10. systemd

### pi-fan.service

```text
/etc/systemd/system/pi-fan.service
```

Produktive Anwendung:

```text
/usr/bin/python3 /usr/local/lib/otterpi/fan_control.py
```

Der Dienst ist aktiviert und startet automatisch.

### fan-rpm.service

```text
/etc/systemd/system/fan-rpm.service
```

Produktive Anwendung:

```text
/usr/bin/python3 /usr/local/lib/otterpi/fan_rpm.py
```

Der Dienst ist aktiviert und startet automatisch.

## 11. Runtime-Datei

Verzeichnis:

`/run/otterpi/`

RPM-Datei:

`/run/otterpi/fan-rpm`

Aktuelle Rechte:

```text
/run/otterpi/
    root:root
    0755

/run/otterpi/fan-rpm
    root:root
    0644
```

Damit kann `www-data` den RPM-Wert lesen, aber nicht verändern.

Beim Beenden von `fan-rpm.service` wird die Runtime-Datei entfernt.

Dadurch bleibt kein veralteter RPM-Wert zurück.

## 12. Berechtigungen der Utilities

```text
/usr/local/lib/otterpi/
    root:root
    0755

fan_control.py
    root:root
    0755

fan_rpm.py
    root:root
    0755
```

Die Dateien sind damit systemweit ausführbar, aber nur root kann sie verändern.

## 13. SD-Karten-Schreiblast

Die RPM-Erfassung erzeugt keine dauerhaften Messdateien.

Insbesondere wird nicht geschrieben nach:

- `/home`
- `/var`
- `/opt`
- einer Datenbank
- einer CSV-Datei
- einer History-Datei

Der aktuelle RPM-Wert liegt ausschließlich unter:

`/run/otterpi/fan-rpm`

Damit verbleibt die RPM-Runtime im RAM.

Das Dashboard speichert weiterhin keine historische Messwertsammlung.

## 14. CPU-Verhalten

`fan-rpm.service` verwendet GPIO-Edge-Events.

Der Prozess pollt GPIO17 nicht permanent.

Der Dienst wartet überwiegend blockierend auf Tacho-Flanken und wertet diese innerhalb eines fünfsekündigen Messfensters aus.

Damit bleibt die CPU-Belastung gering.

Auch `status.cgi` startet keinen zusätzlichen Python-Prozess für die RPM-Ermittlung.

## 15. Verifizierte Tests

Folgende Tests wurden erfolgreich durchgeführt:

```text
Python-Syntaxprüfung
    fan_rpm.py              OK

systemd
    fan-rpm.service         active
    pi-fan.service          active

Autostart
    fan-rpm.service         enabled
    pi-fan.service          enabled

GPIO17
    exklusiver Zugriff      OK
    Edge Events             OK
    Freigabe beim Stop      OK

RPM
    Berechnung              OK
    Runtime-Datei            OK

CGI
    Syntaxprüfung            OK
    manueller Aufruf         OK
    HTML-Ausgabe             OK
    RPM-Anzeige              OK

Reboot
    pi-fan.service           OK
    fan-rpm.service          OK
    RPM-Erfassung            OK
    Dashboard                OK
```

## 16. Bekannter Ausgangszustand

Der v3.4-Stand wurde nach einem Reboot erfolgreich verifiziert.

Beispiel eines verifizierten Betriebszustands:

```text
CPU-Temperatur:       ca. 43–44 °C
PWM:                  30 %
RPM:                  ca. 1500–1600 RPM
GPIO17:               fan-rpm.service
GPIO18:               PWM
```

Die tatsächliche RPM hängt vom aktuellen PWM-Sollwert und vom Betriebszustand des Lüfters ab.

## 17. Architekturentscheidung

Die RPM-Erfassung bleibt bewusst von der eigentlichen Temperaturregelung getrennt.

```text
                 OTTERPI v3.4

        ┌───────────────────────────┐
        │       pi-fan.service      │
        │                           │
        │ CPU-Temperatur            │
        │       ↓                   │
        │ Temperaturkennlinie       │
        │       ↓                   │
        │ PWM GPIO18 / 25 kHz       │
        └───────────────────────────┘


GPIO17 ───────► ┌───────────────────────────┐
 Tacho          │      fan-rpm.service      │
                │                           │
                │ GPIO Edge Events          │
                │       ↓                   │
                │ RPM-Berechnung             │
                └─────────────┬─────────────┘
                              │
                              ▼
                     /run/otterpi/fan-rpm
                              │
                              ▼
                         status.cgi
                              │
                              ▼
                            HTML
```

Die RPM sind Diagnose-/Statusdaten.

Es gibt keinen RPM-Regelkreis.

## 18. Grundprinzip

Die v3.4-RPM-Integration folgt weiterhin der OtterPi-Projektphilosophie:

- möglichst wenig CPU
- möglichst wenig dauerhafte Schreiblast
- keine unnötigen Prozesse
- keine Datenbank
- keine historische RPM-Speicherung
- keine RPM-Messung innerhalb des CGI
- keine GPIO-Konflikte zwischen CGI und RPM-Dienst
- Fehler der RPM-Erfassung dürfen das Dashboard nicht blockieren
- Regelung und Diagnose bleiben getrennt

## 19. Backup

Vor der produktiven Umstellung wurde das Dashboard gesichert:

`/var/www/status/backups/status.cgi.v3.4-before-rpm-20260906-130207`

Das Backup bleibt als Rückkehrpunkt erhalten.

## 20. Aktueller Abschlussstand

Status Dashboard v3.4:

`PRODUKTIV`

RPM-Integration:

`PRODUKTIV`

Temperaturregelung:

`PRODUKTIV`

RPM-Dienst:

`PRODUKTIV`

Reboot-Test:

`BESTANDEN`

Die nächste Änderung soll erst nach erneuter Prüfung und Sicherung des funktionierenden Zustands erfolgen.
