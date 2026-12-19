# Deployment

Wie Dienste auf den OtterPi kommen – und warum es drei Muster gibt.

Stand: Dezember 2026

## Vier Muster

### Muster A – Clone und installieren

Foodster, Decalendar, SmartHome, LoggerPi-OtterPi

```bash
git clone --depth 1 <repo> /tmp/<name>-update.XXXXXX/repo
cd /tmp/<name>-update.XXXXXX/repo
bash ./deploy/install.sh
systemctl restart <service>
```

Das `update.sh` klont immer frisch nach `/tmp`, ruft `install.sh` auf,
prüft den Health-Endpunkt und räumt am Ende auf. `install.sh` kopiert die
Anwendungsdateien nach `/opt`, legt die venv an, installiert Unit und
Timer und schreibt die Wrapper.

### Muster B – Git-Clone in /opt

BLAST

```bash
cd /opt/otterpi-blast/app
sudo -u makki git pull
systemctl restart otterpi-blast.service
```

Das Repo liegt dauerhaft in `/opt`. Das `deploy/`-Verzeichnis ist Teil
davon, und die Wrapper in `/usr/local/sbin` sind **Symlinks** darauf.

### Muster C – Clone, Build, rsync

OFB

```bash
cd /opt/otterpi-ofb
git pull
.venv/bin/pip install -e ".[admin]"
cd web && npm run build
sudo rsync -a --delete web/dist/ /var/www/hopfgarten/
systemctl restart otterpi-ofb-admin
```

Ein Svelte-Frontend, das gebaut und als statische Seite ausgeliefert
wird. Dazu eine Admin-API auf Port 8001.

### Muster D – Core deployt sich selbst

Das Gateway ist der erste Teil von Core, der einen eigenen Dienst hat.

```bash
git clone --depth 1 https://github.com/Lorc77/OtterPi-Core.git /tmp/core-update
sudo bash /tmp/core-update/deploy/install.sh
rm -rf /tmp/core-update
```

Oder, wenn das Repo schon irgendwo liegt:

```bash
sudo bash deploy/update.sh
```

Im Betrieb ist der Weg kürzer — `install.sh` legt einen Symlink an:

```bash
sudo otterpi-core-update
```

`/usr/local/sbin/otterpi-core-update` → `/opt/otterpi-gateway/deploy/update.sh`.
Derselbe Wrapper-Mechanismus wie bei Foodster und Decalendar, nur als
Symlink statt Kopie.

`install.sh` ist **idempotent**: Es kopiert `src/gateway/` und `registry/`
nach `/opt/otterpi-gateway/`, installiert die Unit und startet den Dienst.
Ein zweiter Lauf ändert nichts außer den Dateien.

`update.sh` klont frisch nach `/tmp`, ruft `install.sh` auf und räumt auf —
dasselbe Muster wie bei Foodster und Decalendar, nur ohne venv, weil das
Gateway ausschließlich die Standardbibliothek nutzt.

**Warum der Dienst als `makki` läuft:** Er liest zwei SQLite-Datenbanken
für die Heartbeats, und alle Prozesse, die diese Datenbanken öffnen,
laufen als `makki`. Ein eigener Benutzer mit ACLs hat am 16. Dezember
zwei Observer lahmgelegt — SQLite legt `-shm` und `-wal` mit den Rechten
des öffnenden Prozesses an, und die eigentlichen Dienste konnten danach
nicht mehr schreiben. Details: `src/README.md`, Abschnitt „Warum der
Dienst als makki läuft".

## Die Skripte

| Projekt | install | update | uninstall | Wrapper |
|---|---|---|---|---|
| Foodster | ✅ | ✅ | ✅ | Kopie |
| Decalendar | ✅ | ✅ | ✅ | Kopie |
| SmartHome | ✅ | ✅ (Rolle `uninstall`) | im `update.sh` | Kopie |
| LoggerPi-OtterPi | ✅ ×2 | ✅ (Rolle `loggerpi`/`otterpi`) | **fehlt** | Kopie |
| BLAST | **fehlt** | ✅ | ✅ | **Symlink** |
| OFB | – | `deploy.sh` | ✅ | – |
| **Core (Gateway)** | ✅ | ✅ | ✅ | Symlink |

## Die Dateien

| Was | Wo |
|---|---|
| Anwendung | `/opt/<name>` |
| Umgebungsdatei | `/etc/<name>/<name>.env` |
| systemd-Unit | `/etc/systemd/system/<name>.service` |
| Daten | `/var/lib/<name>` |
| Update-Skript | `/usr/local/sbin/<name>-update` |

## Was gut ist

**`DEPLOYED_COMMIT` und `DEPLOYED_VERSION`** schreibt jedes Skript.
Damit ist belegbar, welcher Stand läuft – ohne im Repo nachzusehen.

**Health-Checks mit Retry.** BLAST, Foodster, Decalendar und OFB prüfen
nach dem Neustart, ob der Dienst wirklich antwortet – nicht nur, ob
systemd ihn gestartet hat.

**Ein Repo, zwei Dienste.** LoggerPi-OtterPi deployt über einen
Rollen-Parameter entweder den Sammler (`loggerpi`) oder die
Sammelstelle (`otterpi`).

## Was nicht gut ist

**Feste Dateilisten.** Jedes `install.sh` zählt die Dateien einzeln auf.
Eine neue Datei im Repo wird nicht deployt, bis jemand die Liste ergänzt.
Im LoggerPi-Skript steht sogar ein Kommentar dazu
(`queue.py → batch_queue.py`).

**Wrapper sind Kopien.** Nur BLAST verlinkt. Bei den anderen liegt eine
Kopie in `/usr/local/sbin`, die vom Repo abweichen kann.

**Uninstall ist dreifach gelöst.** Eigenes Skript, Rolle im `update.sh`,
oder gar nicht (LoggerPi).

**Zwei Dienste ohne Health-Check.** SmartHome und LoggerPi prüfen nur
`systemctl is-active` – ein Dienst, der läuft aber nicht antwortet, gilt
als erfolgreich.

**Besitzer gemischt.** `/opt/otterpi-blast` und `/opt/otterpi-ofb` gehören
`makki`, alle anderen `root`. Bei den Skripten dasselbe.

**Keine Umgebungsdatei für OFB.** `/etc/otterpi-ofb/` existiert nicht.

## Was fehlt

**Core deployt bisher nur das Gateway.** Die übrigen Dateien in `src/`
gehören nicht zum Gateway und werden weiterhin von Hand kopiert:

```bash
scp src/utilities/fan_control.py makki@192.168.178.100:/tmp/
ssh makki@192.168.178.100 "sudo cp /tmp/fan_control.py /usr/local/lib/otterpi/"
```

`status.cgi` ist im Dezember 2026 abgelöst worden und wird nicht mehr
deployt. Die Lüftersteuerung und der Zertifikatscheck bleiben
eigenständige Dienste — sie brauchen ein eigenes Deployment oder ein
allgemeines Core-`install.sh`, das alle Dateien kennt. Das ist ein
eigener Schritt, nicht Teil des Gateways.

Das ist fehleranfällig und hinterlässt keine Spur. Die Zuordnung
Repo → Produktion steht in `src/README.md`. Ein Deployment für die
restlichen Dateien ist noch nicht gebaut.

**BLAST hat keine `install.sh`.** Das Repo liegt als Git-Clone in
`/opt/otterpi-blast/app`, die Symlinks in `/usr/local/sbin` wurden von
Hand angelegt. Damit ist der Aufbau **nicht reproduzierbar**: Geht
`/opt/otterpi-blast` verloren, weiß niemand mehr, wie es aufgebaut war.

Das ist der einzige Dienst ohne Installationsskript – und ausgerechnet
der, dessen Muster (Symlinks statt Kopien) das sauberste wäre.

**nginx-Konfigurationen liegen in keinem Repo.** Sie werden von Hand
gepflegt. Das ist bewusst – aber es heißt, dass ein Neuaufbau sie nicht
aus Git holen kann.

## Empfehlung

Ein viertes Muster wäre das beste: **Muster B für alle**.

- Repo bleibt in `/opt` (Git-Clone)
- `deploy/` ist Teil des Repos
- Wrapper sind Symlinks
- `update.sh` macht `git pull` und restartet

Dann gibt es keine Kopien, keine Dateilisten und keine Drift. Der Preis:
`/opt` enthält `.git`-Verzeichnisse und ist größer.

Das ist eine Entscheidung für später – nicht für heute.