# Statusseite

Das Systemstatus-Dashboard – was es leistet, wie es gebaut ist und wo seine
Grenzen liegen.

Stand: Dezember 2026

## Zweck

Die Statusseite ist **kein Monitoring-System**. Sie speichert nichts, sie
zeigt nichts aus der Vergangenheit. Sie beantwortet eine Frage:

> Ist gerade etwas kaputt – und wenn ja, was?

Dafür braucht sie keine Datenbank, keinen Daemon und keine Historie.
Sie liest beim Aufruf, bewertet und rendert.

## Was sie zeigt

Acht Karten:

| Karte | Inhalt |
|---|---|
| 🛡 Systemstatus | Globale Ampel + Integritätsgitter (Unterspannung, Drosselung, Temperatur-Limit, Lüfter, Root-FS, Dienste) |
| 🖥 System | Hostname, Hardware, OS, Kernel, Boot, Uptime |
| 🌐 Netzwerk | IPv4, Gateway, IPv6, MAC, LAN/WLAN-Lampen |
| 🔧 Dienste | Zwölf Dienste in zwei Spalten, je mit Lampe und Zweck |
| ⚡ Leistung | CPU-Temperatur, Load 1/5/15, Frequenz, Prozesse |
| ❄️ Kühlung | RPM, Kennlinie mit neun Stützpunkten, Hysterese, Intervall |
| 🧠 RAM | RAM-Balken, zram-Swap |
| 💾 SD-Karte | Modell, Typ, Herstellungsdatum, Belegung, Inodes |

## Wie sie funktioniert

```
Browser → nginx → fcgiwrap → status.cgi → HTML
                                  │
                                  ├── /proc
                                  ├── /sys
                                  ├── systemd
                                  ├── Netzwerkbefehle
                                  └── /run/otterpi/fan-rpm
```

Ein Shell-Skript, ein Aufruf, eine HTML-Seite. Der Prozess startet, liest,
rendert, stirbt. Kein Dauer-RAM, kein Hintergrunddienst.

Ausgeliefert wird mit `Cache-Control: no-store` – ein zwischengespeicherter
Zustand wäre ein falscher Zustand.

Die RPM-Erfassung ist **ausgelagert**: `fan-rpm.service` schreibt den
letzten Wert nach `/run/otterpi/fan-rpm`, das CGI liest ihn nur. Dadurch
blockiert eine fehlende Messung nie die Seite.

## Die Bewertung

Das ist der eigentliche Wert der Seite: **Jedes Maß hat ein Urteil.**

| Maß | Gelb | Rot |
|---|---|---|
| CPU-Temperatur | 65 °C | 80 °C |
| RAM | 70 % | 85 % |
| SD-Karte | 75 % | 90 % |
| Load (1 min) | 50 % | 87,5 % |

Dazu die globale Ampel, die alle Einzelurteile zusammenfasst, und das
Integritätsgitter für die Pi-spezifischen Hardware-Warnungen
(Unterspannung, Drosselung, Temperatur-Limit).

Vier Zustände, nicht drei:

| | Bedeutung |
|---|---|
| 🟢 grün | in Ordnung |
| 🟡 gelb | Warnung |
| 🔴 rot | kritisch |
| ⚪ grau | nicht aktiv, deaktiviert oder nicht verfügbar |

## Was gut ist

- **Keine Infrastruktur.** Keine Datenbank, kein Daemon, keine Historie.
- **Schnell.** Ein Prozessstart, ein paar Dateizugriffe.
- **Ehrlich.** Die Seite zeigt, was sie messen kann, und bewertet es.
- **Entkoppelt.** Die RPM-Messung läuft unabhängig; ihr Ausfall blockiert nichts.

## Was nicht gut ist

**Die Datei ist 2.856 Zeilen lang.** Sie ist gewachsen, weil jeder Dienst
ein Sonderfall war: eine Variable, ein `systemctl is-active`, eine Zeile
im HTML. Ein neuer Dienst heißt: das CGI anfassen.

**Die Schwellen stehen im Code.** 65/80, 70/85, 75/90 – hart verdrahtet.
Ändern heißt: Shell editieren.

**Die Dienstliste ist veraltet.** Sie nennt noch `ZOOLOGY-Observer` und
`ZOOLOGY-Blast` und kennt weder SmartHome noch LoggerPi, Foodster oder OFB.

**Es lag eine zweite Fassung im Repo.** `status-on-demand.cgi` (2.804 Zeilen)
war eine ältere Variante ohne Observer, BLAST und Zertifikatsprüfung.
Sie wurde im Dezember 2026 entfernt.

Die produktive Datei ist `status.cgi` – per MD5 gegen
`/var/www/status/cgi-bin/status.cgi` verifiziert:

```
c83bf026d35ba4a363d4828521d27258
```

## Der Plan

Die Seite wird durch eine **register-getriebene** Fassung ersetzt:

- Die Dienste kommen aus `registry/services.toml`, nicht aus dem Code
- Die Schwellen kommen aus `registry/system.toml`
- Die Prüfungen sind generisch: Unit aktiv, Port offen, HTTP antwortet,
  Version, Heartbeat, Journal
- Ein neuer Dienst ist eine Zeile im Register, kein CGI-Eingriff

Damit wird die Seite vom **Sonderfall-Sammler** zum **Prüfer des Registers**.

Bis dahin bleibt die alte Fassung produktiv – sie funktioniert, und ein
bewährtes Werkzeug tauscht man nicht gegen ein unerprobtes.

## Bezug

- Register: `registry/services.toml`, `registry/system.toml`
- Lüfter: `plattform/lueftersteuerung.md`
- Audit: `src/utilities/audit_registry.py`