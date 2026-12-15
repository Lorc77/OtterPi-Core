# MeshCentral

Der wichtigste Dienst – und der einzige, über den der Logger erreichbar
ist.

## Warum er kritisch ist

Der `observer` steht im Uni-Netz und ist von außen nicht direkt
erreichbar. Sein MeshCentral-Agent baut eine **ausgehende** Verbindung
zum Otter auf. Fällt MeshCentral aus, ist der Logger unerreichbar, bis es
wieder läuft.

## Installation

| | |
|---|---|
| Pfad | `/opt/meshcentral` |
| Art | npm-Projekt |
| Node | `/opt/node-current/bin/node` (v24.22.1) |
| Service | `meshcentral.service` |
| Benutzer | `meshcentral` |
| Daten | `/opt/meshcentral/meshcentral-data/` |
| Config | `…/meshcentral-data/config.json` |

## Ports

| Port | Zweck | Bind |
|---|---|---|
| 4430 | HTTP (nginx proxied hierhin) | 127.0.0.1 |
| 4433 | Intel AMT | – |
| 1024 | HTTP-Redirect | – |
| 16989 | Agent-Kommunikation | – |

Öffentlich ist nur 443 über nginx. Details: `betrieb/sicherheit.md`.

## Datenbanken

Vier SQLite-Dateien in `meshcentral-data/`: `meshcentral.db`,
`-events.db`, `-power.db`, `-stats.db`.

## Zertifikat

MeshCentral lädt sein Web-Zertifikat beim Start von
`https://cert.makki.route64.de` (`certUrl`). Ein Timer prüft den Hash
gegen das CDN. Details: `plattform/zertifikate.md`.

## Backup

AutoBackup über `config.json`: 24 Stunden, 10 Tage Aufbewahrung,
verschlüsselte ZIPs in `/opt/meshcentral/meshcentral-backups/`.
Details: `betrieb/backup.md`.

## Wöchentlicher Neustart

MeshCentral wird regelmäßig neu gestartet, damit ein rotiertes Zertifikat
geladen wird. **Zeitpunkt zu verifizieren** – das Archiv nennt Sonntag
05:00, der letzte Stand Sonntag und Mittwoch 04:00.

## Update

```
1. Changelog lesen
2. Daten sichern:
   tar czf /tmp/meshcentral-data-\$(date +%F).tar.gz \
       -C /opt/meshcentral meshcentral-data
3. sudo -u meshcentral /opt/node-current/bin/npm install meshcentral@X.Y.Z
4. sudo systemctl restart meshcentral
5. Prüfen: status, journalctl, Webzugriff, Agent, Zertifikatscheck
```

**Rollback:** `npm install meshcentral@<alte Version>`, Neustart.

**Node-Abhängigkeit:** Ab 1.3.2 gilt „letzte Version für Node ≤ 22.21.0".
Der Otter läuft auf 24.22.1 – unkritisch, aber Node gehört ab jetzt auf
die Wartungsliste.

## Was hier bewusst nicht steht

Die aktuell installierte Version. Die steht im Register.