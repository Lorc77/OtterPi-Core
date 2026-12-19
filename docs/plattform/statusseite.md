# Statusseite (abgelöst)

Die alte `status.cgi` – was sie leistete, wie sie gebaut war und warum sie
am 19. Dezember 2026 durch den Gateway ersetzt wurde.

**Status: abgelöst.** Die Seite existiert nicht mehr. `fcgiwrap` ist
deinstalliert, `/var/www/status` enthält nur noch den ACME-Webroot.
Der Nachfolger steht in `plattform/gateway.md` und
`plattform/system-etage.md`.

## Zweck

Die Statusseite war **kein Monitoring-System**. Sie speicherte nichts, sie
zeigte nichts aus der Vergangenheit. Sie beantwortete eine Frage:

> Ist gerade etwas kaputt – und wenn ja, was?

Dafür brauchte sie keine Datenbank, keinen Daemon und keine Historie.
Sie las beim Aufruf, bewertete und rendert.

## Was sie zeigte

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

## Wie sie funktionierte

```
Browser → nginx → fcgiwrap → status.cgi → HTML
                                  │
                                  ├── /proc
                                  ├── /sys
                                  ├── systemd
                                  ├── Netzwerkbefehle
                                  └── /run/otterpi/fan-rpm
```

Ein Shell-Skript, ein Aufruf, eine HTML-Seite. Der Prozess startete, las,
rendert, starb. Kein Dauer-RAM, kein Hintergrunddienst.

Ausgeliefert wurde mit `Cache-Control: no-store` – ein zwischengespeicherter
Zustand wäre ein falscher Zustand.

Die RPM-Erfassung war **ausgelagert**: `fan-rpm.service` schreibt den
letzten Wert nach `/run/otterpi/fan-rpm`, das CGI las ihn nur. Dadurch
blockierte eine fehlende Messung nie die Seite.

## Die Bewertung

Das war der eigentliche Wert der Seite: **Jedes Maß hatte ein Urteil.**

| Maß | Gelb | Rot |
|---|---|---|
| CPU-Temperatur | 65 °C | 80 °C |
| RAM | 70 % | 85 % |
| SD-Karte | 75 % | 90 % |
| Load (1 min) | 50 % | 87,5 % |

Dazu die globale Ampel, die alle Einzelurteile zusammenfasste, und das
Integritätsgitter für die Pi-spezifischen Hardware-Warnungen
(Unterspannung, Drosselung, Temperatur-Limit).

Vier Zustände, nicht drei:

| | Bedeutung |
|---|---|
| 🟢 grün | in Ordnung |
| 🟡 gelb | Warnung |
| 🔴 rot | kritisch |
| ⚪ grau | nicht aktiv, deaktiviert oder nicht verfügbar |

## Warum sie abgelöst wurde

**Die Datei war 2.856 Zeilen lang.** Sie war gewachsen, weil jeder Dienst
ein Sonderfall war: eine Variable, ein `systemctl is-active`, eine Zeile
im HTML. Ein neuer Dienst hieß: das CGI anfassen.

**Die Schwellen standen im Code.** 65/80, 70/85, 75/90 – hart verdrahtet.
Ändern hieß: Shell editieren.

**Die Dienstliste war veraltet.** Sie nannte noch `ZOOLOGY-Observer` und
`ZOOLOGY-Blast` und kannte weder SmartHome noch LoggerPi, Foodster oder OFB.

**Sie lief als `www-data`.** Deshalb konnte sie die SQLite-Datenbanken
nicht lesen (die gehören `makki`) – Heartbeats waren nicht prüfbar.

**Sie prüfte bei jedem Aufruf.** Jeder Seitenaufruf startete alle
`systemctl`- und `journalctl`-Abfragen neu. Die Startseite ist öffentlich,
und `makki.route64.de` hat kein Rate-Limit: Ein Bot konnte die Prüfung
beliebig oft auslösen.

Die produktive Datei war per MD5 gegen
`/var/www/status/cgi-bin/status.cgi` verifiziert:

```
c83bf026d35ba4a363d4828521d27258
```

Sie liegt unverändert im Repo unter `src/dashboard/status.cgi` – als
Zeitdokument, nicht als Betriebsmittel.

## Was daraus wurde

Der Gateway ist ein **eigener Dienst** auf `127.0.0.1:8020`, nginx proxied
davor. Er prüft im Hintergrund und hält das Ergebnis im Speicher; der
Seitenaufruf liest nur.

| | `status.cgi` | Gateway |
|---|---|---|
| Form | CGI, ein Prozess pro Aufruf | Dauerprozess, Prüfung alle 30 s |
| Dienste | im Code | im Register |
| Schwellen | im Code | in `system.toml` |
| Benutzer | `www-data` | `makki` |
| Heartbeats | nicht prüfbar | prüfbar |
| Karten | acht, fest | acht, register-getrieben |

Die Karten sind nachgebaut: Systemstatus, System, Netzwerk, Dienste,
Leistung, Kühlung, RAM, SD-Karte. Dazu kamen Werte, die `status.cgi`
nicht hatte: Zeit-Synchronisation, Failed Units, Kernel-Fehler,
MMC-Fehler, Journal-Alter, Backups.

Siehe `plattform/system-etage.md` und `plattform/gateway.md`.

## Bezug

- Nachfolger: `plattform/gateway.md`, `plattform/system-etage.md`
- Register: `registry/services.toml`, `registry/system.toml`
- Lüfter: `plattform/lueftersteuerung.md`
- Entscheidung: `entscheidungen/DECISIONS.md`, ADR-002 und ADR-020