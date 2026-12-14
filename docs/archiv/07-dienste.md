# OtterPi Core – Dienste und Ports

Stand: August 2026

## Aktive Dienste

### nginx

Zweck:

Zentraler Webserver und Reverse Proxy.

Aufgaben:

- HTTP
- HTTPS
- Service-Portal
- Status-Dashboard
- Reverse Proxy für MeshCentral
- zukünftige Virtual Hosts

Ports:

- TCP 80
- TCP 443

Öffentliche Erreichbarkeit:

- 80: öffentlich
- 443: öffentlich

## MeshCentral

Version:

MeshCentral v1.3.1

Zweck:

Fernwartung und Geräteverwaltung.

Betriebsmodus:

Hybrid LAN + WAN

Interne Ports:

- TCP 4430
- TCP 4433
- TCP 1024
- TCP 16989

Extern:

MeshCentral wird ausschließlich über Nginx veröffentlicht.

Backend:

https://127.0.0.1:4430

Hostname:

mesh.makki.route64.de

Zertifikatsquelle:

https://cert.makki.route64.de

### Node.js

Version:

```text
Node.js v24.22.1
```

Pfad:

```text
/opt/node-current/bin/node
```

## Pi-hole

Zweck:

DNS-Auflösung und DNS-Filterung im LAN.

Dienst:

`pihole-FTL`

Aktueller Versionsstand:

* Core: `v6.4.3`
* Web: `v6.6`
* FTL: `v6.7`

Ports:

* TCP/UDP 53 – DNS
* TCP 8080 – Webinterface

DNS:

* IPv4 und IPv6 aktiv
* Upstream: Quad9
* DNSSEC in Pi-hole: deaktiviert
* EDNS0 ECS: deaktiviert
* Query Logging: deaktiviert

Upstream-Resolver:

* `9.9.9.9`
* `149.112.112.112`
* `2620:fe::fe`
* `2620:fe::9`

Blocklisten:

* StevenBlack Hosts
* HaGeZi Multi Pro
* HaGeZi Threat Intelligence

Die Gravity-Datenbank enthält aktuell rund 2,48 Millionen Einträge.

Das Query Logging ist deaktiviert, um unnötige dauerhafte Schreiblast auf der SD-Karte zu vermeiden.

Unbound ist derzeit nicht installiert und nicht Bestandteil der produktiven DNS-Architektur.

## fcgiwrap

Zweck:

Ausführung der CGI-Anwendung des Status-Dashboards.

Das Dashboard wird als klassische Shell-CGI-Anwendung betrieben.

Produktive Dashboard-Datei:

/var/www/status/cgi-bin/status.cgi

## otterpi.observer.service

Zweck:

Betrieb des ZOOLOGY-Observer-Dienstes für Monitoring und Messwerte.

Dashboard-Anzeige:

Der Dienst wird im Status-Dashboard als `ZOOLOGY-Observer` geführt.

## pi-fan.service

Zweck:

Temperaturabhängige PWM-Lüftersteuerung.

Produktive Software:

`/usr/local/lib/otterpi/fan_control.py`

GPIO:

`GPIO18` – PWM

PWM:

`25 kHz`

Führungsgröße:

CPU-Temperatur

Der Dienst verwendet keine RPM-Rückkopplung.

Der Dienst ist aktiviert und startet automatisch beim Systemstart.

## fan-rpm.service

Zweck:

Permanente, ereignisbasierte Erfassung der Lüfterdrehzahl für Diagnose und Statusanzeige.

Produktive Software:

`/usr/local/lib/otterpi/fan_rpm.py`

GPIO:

`GPIO17` – Tacho

Schnittstelle:

Linux GPIO Event API / libgpiod

Tachoauflösung:

`2 Impulse pro Umdrehung`

Messintervall:

`5 Sekunden`

Runtime-Ausgabe:

`/run/otterpi/fan-rpm`

Die Runtime-Datei liegt auf `/run` und damit im RAM.

Der Dienst ist aktiviert und startet automatisch beim Systemstart.

Die RPM-Erfassung ist vollständig vom `pi-fan.service` getrennt.

## SSH

Zweck:

Administration des Raspberry Pi.

Port:

TCP 22

Der SSH-Dienst ist aktuell aktiv.

Die SSH-Konfiguration ist noch nicht vollständig gehärtet und soll zu
einem späteren Zeitpunkt überprüft werden.

Aktueller Stand:

- PermitRootLogin without-password
- PasswordAuthentication yes
- PubkeyAuthentication yes
- MaxAuthTries 6

SSH ist nicht öffentlich über das Internet erreichbar.

## NetworkManager

Zweck:

Verwaltung der Netzwerkverbindungen.

Dienst:

NetworkManager

## systemd-timesyncd

Zweck:

Zeitsynchronisation.

Dienst:

systemd-timesyncd

## Zertifikatsmonitor

Dienst:

meshcentral-cert-check.service

Timer:

meshcentral-cert-check.timer

Intervall:

ca. 10 Minuten

Aufgabe:

- CDN-Zertifikat prüfen
- MeshCentral-Zertifikat vergleichen
- bei Mismatch MeshCentral neu starten
- Ergebnis kontrollieren

Der Service ist als Type=oneshot ausgeführt.

Nach einem erfolgreichen Lauf ist der Service:

inactive (dead)

Das ist erwartetes Verhalten.

Der Timer bleibt:

active (waiting)

## rpcbind

Installiert:

rpcbind 1.2.7-1

Port:

TCP/UDP 111

Aktueller Zustand:

active

Aktuell ist außer dem Portmapper kein weiterer registrierter RPC-Dienst
bekannt.

Eine spätere Prüfung und gegebenenfalls Deaktivierung ist vorgesehen.

## Öffentliche Ports

Aktuell öffentlich:

- TCP 80 – nginx
- TCP 443 – nginx

## Nicht öffentlich erreichbare Ports

Unter anderem:

- TCP 22 – SSH
- TCP 53 – Pi-hole DNS
- TCP 1024 – MeshCentral Redirect
- TCP 4430 – MeshCentral
- TCP 4433 – Intel AMT

Die öffentliche Angriffsfläche soll damit bewusst klein bleiben.

## Grundsatz

Neue Dienste und Ports werden nicht automatisch als Bestandteil der
öffentlichen Infrastruktur betrachtet.

Vor jeder Veröffentlichung muss geprüft werden:

- benötigt der Dienst externe Erreichbarkeit?
- kann er hinter Nginx betrieben werden?
- kann der Port intern bleiben?
- entsteht dadurch unnötige Angriffsfläche?
