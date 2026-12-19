# Gateway

Die Einstiegsseite und die System-Etage. Was sie sind, wie sie gebaut sind
– und was noch fehlt.

## Zweck

Zentrale Übersicht: „Hier komme ich hin – und es läuft." Kacheln mit
Lampen, register-getrieben. Keine Diagnose, keine Zahlen (ADR-005).

## Die drei Etagen

| Etage | Inhalt | Zugang | Status |
|---|---|---|---|
| **1 · Gateway** | Kacheln mit Lampen | öffentlich | gebaut |
| **2 · System** | Maschine + Infrastruktur, vier Tabs | LAN | gebaut |
| **3 · Diagnose** | nur Befunde | LAN | geplant |

Etage 1 ist `/`, Etage 2 ist `/system`, Etage 3 ist `/system/diagnostics`.

## Dateien

| | |
|---|---|
| Dienst | `otterpi-gateway.service`, Port 8020, `127.0.0.1` |
| Code | `/opt/otterpi-gateway/src/gateway/` |
| Register | `/opt/otterpi-gateway/registry/` |
| Statics | `/opt/otterpi-gateway/src/gateway/static/` |
| Version | `/opt/otterpi-gateway/VERSION` |
| Vhosts | `makki.route64.de`, `status.makki.route64.de` |
| Quelle | `src/gateway/` im Repo |

## Aufbau

Die Kacheln kommen aus dem Register, gruppiert nach `[groups]`:

| Gruppe | Etage | Inhalt |
|---|---|---|
| 🏢 Dienstlich | 1 | Zoology, LoggerPi, BLAST |
| 🏠 Privat | 1 | SmartHome, Foodster, Decalendar, OFB, Genealogie |
| 🌐 Netzwerk | 2 | nginx, Pi-hole, MeshCentral |
| ⏱️ Timer | 2 | certbot, Backups, Archive |
| 🔧 Hardware | 2 | pi-fan, fan-rpm |
| ⚙️ Dienste | 2 | Gateway, LoggerPi-Observer |

Etage 1 zeigt nur die Gruppen mit `tier = "gateway"`. Etage 2 zeigt alle
Gruppen — auf `/system/services` erscheinen auch die Anwendungen, mit
RAM und Laufzeit.

**Lampen:** vier Zustände (ADR-006):

| | Bedeutung |
|---|---|
| 🟢 grün | läuft und arbeitet |
| 🟡 gelb | läuft, aber auffällig (Heartbeat alt, Bind weicht ab) |
| 🔴 rot | läuft nicht |
| ⚪ grau | nicht prüfbar |

**Buttons:** `style = "admin"` wird gelb, `style = "external"` wird
klein und rechtsbündig gestapelt. Auf Etage 2 werden die Buttons
ausgeblendet — dort zählt der Betrieb, nicht die Navigation.

## Die fünf Tabs auf Etage 2

| Tab | Pfad | Inhalt |
|---|---|---|
| 🛡️ Übersicht | `/system` | Ampel, System, Netzwerk, Backups |
| ⚡️ Leistung | `/system/performance` | Temp, Auslastung, Last, Frequenz, Kühlung |
| 💾 Speicher | `/system/storage` | RAM, zram-Swap, SD-Karte, Journal, Disk-I/O |
| ⚙️ Dienste | `/system/services` | Kopf-Karte + Kacheln |
| 🩺 Diagnose | `/system/diagnostics` | Befunde, Zustandswechsel, Logs |

Die Tab-Leiste erscheint nur auf Etage 2. Etage 1 ist streng die
Anwendungsübersicht.

## Der Dienst

Ein eigener Prozess, kein CGI (ADR-020). Er prüft im Hintergrund alle
30 Sekunden, `journalctl` alle 5 Minuten, und hält das Ergebnis im
Speicher. Der Seitenaufruf liest nur.

- **Ringpuffer:** 100 Zustandswechsel im RAM, rund 15 KB
- **Benutzer:** `makki` — derselbe User wie die Observer, die die
  Datenbanken schreiben
- **Update:** `sudo otterpi-core-update`
- **Deployment:** `deploy/install.sh`, `deploy/update.sh`

## Die drei Vhosts

| Vhost | Zeigt auf | Zugang |
|---|---|---|
| `makki.route64.de` | `proxy_pass http://127.0.0.1:8020` | öffentlich |
| `makki.route64.de/system` | `proxy_pass http://127.0.0.1:8020/system` | LAN |
| `status.makki.route64.de` | `proxy_pass http://127.0.0.1:8020/system` | LAN |
| `zoology.makki.route64.de` | `root …/static` | öffentlich |

Der `/system`-Block im `makki`-Vhost und der ganze `status`-Vhost haben
`allow`/`deny` für `192.168.178.0/24`, `2a02:908:1a66:ecc0::/64` und
`fdb7:145b:1d9f:0::/64`. Von außen: 403.

Der ACME-Block im `makki`-Vhost nutzt `root /var/www/makki` — das ist der
zentrale Certbot-Webroot für zehn Zertifikate. Der `status`-Vhost nutzt
`/var/www/status`. Details: `plattform/zertifikate.md`.

## Die Etagen-Buttons

Der Renderer prüft `X-Real-IP` (von nginx gesetzt). Liegt die IP im LAN,
erscheint unten ein Button: auf Etage 1 „System →", auf Etage 2
„← Gateway". Von außen fehlt er.

Das ist die **weiche** Grenze. Die harte ist `allow`/`deny` in nginx —
wer die URL kennt, kommt trotzdem nicht durch.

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

- **Zoology:** ThingSpeak und WeatherHub als Buttons in der
  LoggerPi-Kachel
- **Feinschliff:** Abstände und Schriftgrößen in den Karten

## Ablösung

`index.html` und `status.cgi` sind abgelöst. `fcgiwrap` ist deinstalliert,
`/var/www/status` enthält nur noch den ACME-Webroot. Die alte Seite ist
in `plattform/statusseite.md` dokumentiert.

Siehe `entscheidungen/DECISIONS.md`, ADR-002, ADR-003, ADR-020.