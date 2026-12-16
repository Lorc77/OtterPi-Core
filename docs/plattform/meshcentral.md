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
| 4430 | HTTP (nginx proxied hierhin) | **`*`** |
| 4433 | Intel AMT | **`*`** |
| 1024 | HTTP-Redirect | **`*`** |
| 16989 | Agent-Kommunikation | lauscht nicht (ausgehend) |

Öffentlich ist nur 443 über nginx. **Im LAN sind 1024, 4430 und 4433
direkt erreichbar** – an nginx vorbei. Gemessen im Dezember 2026 mit
`ss -ltnp`. Details: `betrieb/sicherheit.md`.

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
geladen wird. In der Root-Crontab:

```
0 4 * * 0,3 systemctl restart meshcentral.service
5 5 * * 0,3 systemctl restart meshcentral-cert-check.service
```

**Sonntag und Mittwoch, 04:00** – der Cert-Check wird um 05:05
nachgezogen. Details: `plattform/zertifikate.md`.

## Update

```
1. Changelog lesen
2. Daten sichern:
   tar czf /opt/meshcentral/meshcentral-backups/pre-update-$(date +%Y%m%d-%H%M%S).tar.gz \
       -C /opt/meshcentral meshcentral-data
3. sudo systemctl stop meshcentral
4. sudo -u meshcentral env PATH=/opt/node-current/bin:$PATH \
       npm install meshcentral@X.Y.Z --save-exact
5. sudo systemctl start meshcentral
6. Prüfen: status, journalctl, Webzugriff, Agent, Zertifikatscheck
```

**Der volle Pfad reicht nicht.** `/opt/node-current/bin/npm` ist ein
Symlink auf `npm-cli.js`, und dessen Shebang lautet `#!/usr/bin/env node`.
Ohne `PATH=/opt/node-current/bin:$PATH` läuft npm mit dem System-Node
(20.19.2) statt mit 24.22.1 – sichtbar an einer `EBADENGINE`-Warnung.

**Rollback:** `npm install meshcentral@<alte Version>`, Neustart.

**Node-Abhängigkeit:** Ab 1.3.2 gilt „letzte Version für Node ≤ 22.21.0".
Der Otter läuft auf 24.22.1 – unkritisch, aber Node gehört ab jetzt auf
die Wartungsliste.

## Node.js aktualisieren

MeshCentral läuft auf Node – die Version ist Teil des Dienstes, nicht ein
Nebenprodukt. Der Service zeigt auf einen **Symlink**, nicht auf eine
feste Version:

```
/opt/node-current  →  /opt/node-v24.22.1
```

Das macht Update und Rollback zu einem einzigen Befehl.

### Das System-Node

Debian Trixie liefert Node **20.19.2** als Paket (`/usr/bin/node`). Das
bleibt so: Debian macht in einer Stable-Release keine Major-Sprünge.
Node 22 oder 24 kommen erst mit Debian 14.

Deshalb liegt Node 24 parallel unter `/opt` – und deshalb bleibt das
System-Node installiert: **154 Pakete** hängen daran (Stand Dezember
2026), darunter `npm`, `handlebars`, `terser` und der ganze
`node-*`-Baum. Entfernen würde sie alle mitnehmen. Siehe
`entscheidungen/DECISIONS.md`, ADR-018.

**Die Falle:** In der Shell zeigen `node` und `npm` auf `/usr/bin/…`,
also auf **Node 20**. Für MeshCentral immer den PATH setzen:

```
PATH=/opt/node-current/bin:\$PATH npm install …
```

Sonst läuft das Kommando mit der falschen Version – ohne Fehlermeldung,
nur mit einer `EBADENGINE`-Warnung.

**Ablauf:**

```
1. Neue Version laden und Prüfsumme verifizieren
2. Parallel entpacken nach /opt/node-vXX.Y.Z
3. Symlink umhängen
4. MeshCentral neu starten
5. Prüfen: status, journalctl, Webzugriff, Agent, Zertifikatscheck
```

```
cd /tmp
curl -O https://nodejs.org/dist/vXX.Y.Z/node-vXX.Y.Z-linux-arm64.tar.xz
curl -O https://nodejs.org/dist/vXX.Y.Z/SHASUMS256.txt
sha256sum -c SHASUMS256.txt --ignore-missing

sudo tar -xJf node-vXX.Y.Z-linux-arm64.tar.xz -C /opt
sudo ln -sfn /opt/node-vXX.Y.Z /opt/node-current
sudo systemctl restart meshcentral
```

**Rollback:** Symlink zurück auf die alte Version, Neustart. Die alte
Version bleibt unter `/opt` liegen, bis man sie löscht – das ist die
Versicherung.

**Die Service-Datei muss nicht angefasst werden.** Sie zeigt auf
`/opt/node-current/bin/node`, nicht auf eine Versionsnummer.

**Prüfen:**

```
/opt/node-current/bin/node --version
```

## Sicherheitsstand

Nach dem Update auf 1.3.2 (Dezember 2026): **11 Vulnerabilities**
(8 moderate, 2 high, 1 critical).

| Paket | Schwere | Bewertung |
|---|---|---|
| `cross-spawn` | critical | Windows-only – auf Linux nicht angreifbar |
| `ws` | high | DoS über WebSocket-Pongs; gedämpft durch Auth und Rate-Limits |
| `node-forge` | moderate | TLS/X.509, überwiegend beim Start relevant |
| `qs` | moderate | Query-DoS, gedämpft durch Rate-Limits |
| `glob`, `minimatch` | moderate | interne Muster, keine Nutzereingabe |

**`npm audit fix --force` ist tabu:** Es würde entweder MeshCentral auf
1.1.12 zurückstufen oder `archiver-zip-encrypted` auf 1.0.11 – und damit
die verschlüsselten Backups brechen.

Behoben durch 1.3.2: `compression` (CVE-2026-87776) und die
Herabstufung von `node-forge` von high auf moderate.

## Was hier bewusst nicht steht

Die aktuell installierte Version. Die steht im Register.