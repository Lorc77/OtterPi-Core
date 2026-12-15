# src/

Was hier liegt – und wohin es gehört.

## Deployt

Diese Dateien werden von Hand an ihren produktiven Ort kopiert.
Es gibt (noch) kein automatisches Deployment für sie.

| Repo | Produktion |
|---|---|
| `dashboard/status.cgi` | `/var/www/status/cgi-bin/status.cgi` |
| `index/index.html` | `/var/www/makki/index.html` |
| `index/favicon.svg` | `/var/www/makki/favicon.svg` |
| `index/otter2.png` | `/var/www/makki/otter2.png` |
| `index/meshcentral-favicon.png` | `/var/www/makki/` |
| `index/pihole-favicon.png` | `/var/www/makki/` |
| `index/thingspeak-favicon.png` | `/var/www/makki/` |
| `index/weatherhub-favicon.png` | `/var/www/makki/` |
| `systemd/pi-fan.service` | `/etc/systemd/system/pi-fan.service` |
| `systemd/fan-rpm.service` | `/etc/systemd/system/fan-rpm.service` |
| `utilities/check-mesh-cert.sh` | `/usr/local/sbin/check-mesh-cert.sh` |
| `utilities/fan_control.py` | `/usr/local/lib/otterpi/fan_control.py` |
| `utilities/fan_rpm.py` | `/usr/local/lib/otterpi/fan_rpm.py` |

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
| `index/index_old.html` | alte Portal-Fassung – wird sie noch gebraucht? |
| `index/zoology-index.html` | liefert der `zoology`-Vhost diese Datei? |
| `index/otter1.png` | wird nirgends referenziert |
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