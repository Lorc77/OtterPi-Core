# src/

Was hier liegt – und wohin es gehört.

## Deployt

Diese Dateien werden von Hand an ihren produktiven Ort kopiert.
Es gibt (noch) kein automatisches Deployment für sie.

| Repo | Produktion |
|---|---|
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

`src/index/` und `src/dashboard/` werden nicht mehr deployt. `index.html`
und `status.cgi` sind abgelöst (Dezember 2026). `/var/www/makki/` und
`/var/www/status/` enthalten nur noch den ACME-Pfad
(`.well-known/acme-challenge/`) — sie sind die Certbot-Webroots, nicht
mehr Portal und Statusseite.

## Werkzeuge

Diese Dateien werden **nicht** deployt. Sie laufen aus dem Repo heraus.

| Datei | Zweck |
|---|---|
| `utilities/inventory.py` | Bestandsaufnahme eines Knotens (JSON) |
| `utilities/inventory.sh` | Baseline für den Clone-Vergleich |
| `utilities/diff_inventory.sh` | zwei Baselines vergleichen |
| `utilities/validate_registry.py` | Register auf Fehler prüfen |
| `utilities/audit_registry.py` | Register gegen Inventur halten |

## Archiv

Diese Dateien werden nicht mehr deployt und nicht mehr verwendet. Sie
bleiben als Zeitdokument im Repo, bis sie nach `src/archiv/` wandern.

| Datei | Warum |
|---|---|
| `index/index.html` | alte Portal-Fassung, abgelöst durch den Gateway |
| `index/otter1.png` | wird nirgends referenziert |
| `index/*-favicon.png` | nur von der alten `index.html` referenziert |
| `dashboard/status.cgi` | abgelöst, liegt hier als Zeitdokument |
| `dashboard/otter2.png` | wurde vom CGI verwendet, der Gateway hat sein eigenes |

## Prüfen, ob Repo und Produktion übereinstimmen

Für den Gateway zeigt der Footer die Version:

```bash
curl -s http://127.0.0.1:8020/ | grep -o 'OtterPi-Core v[0-9.]*'
```

Für die Dateien, die von Hand kopiert werden (Lüftersteuerung,
Zertifikatscheck), bleibt der Hash-Vergleich:

```bash
# auf dem Pi
md5sum /usr/local/lib/otterpi/fan_control.py
```

```powershell
# auf Windows
Get-FileHash src\utilities\fan_control.py -Algorithm MD5
```