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
| `deploy/` | `/opt/otterpi-gateway/deploy/` |
| `VERSION` | `/opt/otterpi-gateway/VERSION` |

Update: `sudo otterpi-core-update` — ein Symlink auf
`/opt/otterpi-gateway/deploy/update.sh`, angelegt von `install.sh`.

### Warum der Dienst als `makki` läuft

Der Gateway liest zwei SQLite-Datenbanken für die Heartbeats. Diese
Datenbanken werden von Prozessen geöffnet, die **alle als `makki`
laufen**: `otterpi.observer`, `smarthome.observer`, die Backup-Timer und
die Archiv-Timer.

SQLite legt im WAL-Modus beim Öffnen `-shm` und `-wal` an — mit den
Rechten des Prozesses, der sie erstellt. Öffnet ein Prozess als anderer
User dieselbe Datenbank, gehören ihm diese Dateien, und die anderen
Prozesse können nicht mehr schreiben. Das Ergebnis ist
`attempt to write a readonly database` — und zwar bei den Diensten, die
vorher liefen.

Deshalb läuft der Gateway als `makki`. Keine ACLs, keine
Rechte-Änderungen an fremden Dateien, kein `chown`. Der Dienst ist
read-only, lauscht auf `127.0.0.1` und schreibt nichts außer den
`-shm`/`-wal`, die SQLite ohnehin anlegt.

**Die Regel:** Ein Prüfdienst läuft als derselbe User wie die Dienste,
deren Daten er liest. Rechte werden nicht verbogen, damit ein fremder
User darf.

Zoology (`static/zoology.html`) wird von **nginx** ausgeliefert, nicht
vom Dienst. Der Vhost zeigt auf
`/opt/otterpi-gateway/src/gateway/static/`.

`src/index/` wird nicht mehr deployt. Die alte `index.html` bleibt als
Referenz im Repo. `/var/www/makki/` enthält nur noch den ACME-Pfad
(`.well-known/acme-challenge/`) — es ist der Certbot-Webroot für neun
Zertifikate, nicht mehr das Portal.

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