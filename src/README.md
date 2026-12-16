# src/

Was hier liegt – und wohin es gehört.

## Deployt

Diese Dateien werden von Hand an ihren produktiven Ort kopiert.
Es gibt (noch) kein automatisches Deployment für sie.

| Repo | Produktion |
|---|---|
| `dashboard/status.cgi` | `/var/www/status/cgi-bin/status.cgi` |
| `systemd/pi-fan.service` | `/etc/systemd/system/pi-fan.service` |
| `systemd/fan-rpm.service` | `/etc/systemd/system/fan-rpm.service` |
| `utilities/check-mesh-cert.sh` | `/usr/local/sbin/check-mesh-cert.sh` |
| `utilities/fan_control.py` | `/usr/local/lib/otterpi/fan_control.py` |
| `utilities/fan_rpm.py` | `/usr/local/lib/otterpi/fan_rpm.py` |

## Gateway

`src/gateway/` wird als Ganzes deployt — nach `/opt/otterpi-gateway/`.
Der Dienst liest das Register aus `/opt/otterpi-gateway/registry/` und
liefert `otter2.png` und `favicon.svg` selbst aus `static/` aus.

| Repo | Produktion |
|---|---|
| `gateway/` | `/opt/otterpi-gateway/src/gateway/` |
| `registry/` | `/opt/otterpi-gateway/registry/` |

### ACLs

Der Dienst liest zwei SQLite-Datenbanken für die Heartbeats. Die
Verzeichnisse gehören `makki` mit `drwxr-x---`, der Dienst läuft als
`otterpi-gateway`. `install.sh` setzt deshalb ACLs:

```bash
setfacl -m u:otterpi-gateway:rwx /var/lib/loggerpi-otterpi/
setfacl -m u:otterpi-gateway:rwx /var/lib/otterpi-smarthome/
```

`rwx` auf dem **Verzeichnis**, nicht auf der Datei: Die Datenbanken sind
im WAL-Modus, und SQLite legt beim Öffnen die `-shm`-Datei an — auch beim
reinen Lesen. Ohne Schreibrecht auf das Verzeichnis scheitert der
Heartbeat mit `attempt to write a readonly database`.

Die `.sqlite3`-Dateien selbst bleiben für den Dienst nur lesbar.

**Wichtig:** ACLs überleben kein Neu-Anlegen der Dateien. Ein
Backup-Restore, der `batches.sqlite3` ersetzt, löscht die ACL mit — dann
wird der Heartbeat still gelb. Nach einem Restore `install.sh` erneut
laufen lassen.

Zoology (`static/zoology.html`) wird von **nginx** ausgeliefert, nicht
vom Dienst. Der Vhost zeigt auf
`/opt/otterpi-gateway/src/gateway/static/`.

`src/index/` wird nicht mehr deployt. Die alte `index.html` bleibt als
Referenz im Repo, bis das Gateway live ist.

## Werkzeuge

Diese Dateien werden **nicht** deployt. Sie laufen aus dem Repo heraus.

| Datei | Zweck |
|---|---|
| `utilities/inventory.py` | Bestandsaufnahme eines Knotens (JSON) |
| `utilities/inventory.sh` | Baseline für den Clone-Vergleich |
| `utilities/diff_inventory.sh` | zwei Baselines vergleichen |
| `utilities/validate_registry.py` | Register auf Fehler prüfen |
| `utilities/audit_registry.py` | Register gegen Inventur halten |

## Unklar

| Datei | Frage |
|---|---|
| `index/index.html` | alte Portal-Fassung – bleibt als Referenz, bis das Gateway live ist |
| `index/otter1.png` | wird nirgends referenziert |
| `index/*-favicon.png` | nur von der alten `index.html` referenziert |
| `dashboard/otter2.png` | wird vom CGI verwendet? |

## Prüfen, ob Repo und Produktion übereinstimmen

Der billigste Weg ist ein Hash-Vergleich:

```bash
# auf dem Pi
md5sum /var/www/status/cgi-bin/status.cgi
```

```powershell
# auf Windows
Get-FileHash src\dashboard\status.cgi -Algorithm MD5
```

Gleiche Hashes = gleicher Stand. Das ist bisher der einzige Weg,
Abweichungen zu erkennen.