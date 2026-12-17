# Gateway

Die Einstiegsseite. Was sie ist, wie sie gebaut ist – und was noch fehlt.

## Zweck

Zentrale Übersicht: „Hier komme ich hin – und es läuft." Kacheln mit
Lampen, register-getrieben. Keine Diagnose, keine Zahlen (ADR-005).

## Die drei Etagen

| Etage | Inhalt | Zugang |
|---|---|---|
| **1 · Gateway** | Kacheln mit Lampen | öffentlich |
| **2 · System** | Maschine (RAM, Temp, SD) + Infrastruktur | LAN |
| **3 · Diagnose** | nur Befunde | LAN |

Das Gateway ist Etage 1. Etage 2 und 3 sind noch nicht gebaut –
`status.cgi` liefert sie bis dahin.

## Dateien

| | |
|---|---|
| Dienst | `otterpi-gateway.service`, Port 8020, `127.0.0.1` |
| Code | `/opt/otterpi-gateway/src/gateway/` |
| Register | `/opt/otterpi-gateway/registry/` |
| Statics | `/opt/otterpi-gateway/src/gateway/static/` |
| Version | `/opt/otterpi-gateway/VERSION` |
| Vhost | `makki.route64.de` |
| Quelle | `src/gateway/` im Repo |

## Aufbau

Die Kacheln kommen aus dem Register, gruppiert nach `[groups]`:

| Gruppe | Etage | Inhalt |
|---|---|---|
| 🏢 Dienstlich · Zoology | 1 | Zoology, LoggerPi, BLAST |
| 🏠 Privat | 1 | SmartHome, Foodster, Decalendar, OFB, Genealogie |
| 🌐 Netzwerk | 2 | nginx, Pi-hole, MeshCentral |
| ⏱ Timer | 2 | certbot, Backups, Archive |
| 🔧 Hardware | 2 | pi-fan, fan-rpm |
| ⚙ Dienste | 2 | Gateway, Status, LoggerPi-Observer |

Etage 1 zeigt nur die Gruppen mit `tier = "gateway"`. Etage 2 ist im
Register, aber noch nicht gerendert.

**Lampen:** vier Zustände (ADR-006):

| | Bedeutung |
|---|---|
| 🟢 grün | läuft und arbeitet |
| 🟡 gelb | läuft, aber auffällig (Heartbeat alt, Bind weicht ab) |
| 🔴 rot | läuft nicht |
| ⚪ grau | nicht prüfbar |

**Buttons:** `style = "admin"` wird gelb, `style = "external"` wird
klein und rechtsbündig gestapelt.

## Der Dienst

Ein eigener Prozess, kein CGI (ADR-020). Er prüft im Hintergrund alle
30 Sekunden, `journalctl` alle 5 Minuten, und hält das Ergebnis im
Speicher. Der Seitenaufruf liest nur.

- **Ringpuffer:** 100 Zustandswechsel im RAM, rund 15 KB
- **Benutzer:** `makki` — derselbe User wie die Observer, die die
  Datenbanken schreiben
- **Update:** `sudo otterpi-core-update`
- **Deployment:** `deploy/install.sh`, `deploy/update.sh`

## Die zwei Vhosts

| Vhost | Zeigt auf |
|---|---|
| `makki.route64.de` | `proxy_pass http://127.0.0.1:8020` |
| `zoology.makki.route64.de` | `root /opt/otterpi-gateway/src/gateway/static` |

Beide haben einen ACME-Block mit `root /var/www/makki` — das ist der
zentrale Certbot-Webroot für neun Zertifikate. Details:
`plattform/zertifikate.md`.

## Die zweite Einstiegsseite

`zoology.makki.route64.de` ist die dienstliche Einstiegsseite der
Arbeitsgruppe. Sie zeigt nur Observer und BLAST, nicht das private
Portal.

**Der Cookie-Mechanismus:** Der Link zum privaten Portal steht im Footer,
aber versteckt. Er erscheint erst, wenn das Cookie `zoology_me=1` gesetzt
ist – einmal `https://zoology.makki.route64.de/?me=1` aufrufen, dann
bleibt es ein Jahr.

**Sie wird nicht abgelöst.** Andere Zielgruppe, andere Inhalte, kein
Monitoring. Das Gateway ersetzt nur den privaten Eingang.

Quelle: `src/gateway/static/zoology.html`.

## Was noch fehlt

- **Etage 2:** Maschine (RAM, Temp, SD, Load, Netz, Lüfter) und die
  fünfzehn Infrastruktur-Dienste
- **Etage 3:** Diagnose, nur Befunde
- **Log-Abfragen:** in der Diagnose, feste Parameter
- **Etagen-Buttons:** nur im LAN sichtbar
- **Zoology:** ThingSpeak und WeatherHub als Buttons in der
  LoggerPi-Kachel

## Ablösung

`index.html` ist abgelöst. `status.cgi` bleibt produktiv, bis Etage 2
und 3 im Gateway leben (ADR-002). Dann fällt `fcgiwrap` mit weg.

Siehe `entscheidungen/DECISIONS.md`, ADR-002, ADR-003, ADR-020.