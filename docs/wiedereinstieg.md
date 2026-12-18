# Wiedereinstieg — Etage 2, Etage 3 und der Rest

Stand: 17. Dezember 2026, 23:59
Letzter Commit: `machine: service uptime` · 64 Tests grün · ruff sauber

---

## 1. Was fertig ist

### Gateway (Etage 1)

| | |
|---|---|
| Dienst | `otterpi-gateway.service`, Port 8020, `127.0.0.1`, User `makki` |
| Code | `/opt/otterpi-gateway/src/gateway/` |
| Register | `/opt/otterpi-gateway/registry/` |
| Statics | `/opt/otterpi-gateway/src/gateway/static/` |
| Version | `0.1.0` |
| Update | `sudo otterpi-core-update` |
| Vhost | `makki.route64.de` → `proxy_pass http://127.0.0.1:8020` |
| Zoology | `zoology.makki.route64.de` → `root .../static`, `zoology.html` |
| ACME | Block in `makki`, `certbot renew --dry-run` 11× success |

### Etage 2 — Daten (machine.py, komplett)

| Parser | Quelle |
|---|---|
| `_temperature()` | `/sys/class/thermal/thermal_zone0/temp` |
| `_load()` | `/proc/loadavg` |
| `_cpu()` | `/proc/stat`, zwei Messungen, `state` |
| `_ram()` | `/proc/meminfo` |
| `_swap()` | `/proc/meminfo`, `/proc/swaps` |
| `_system()` | `/proc/uptime`, `/etc/os-release`, `/proc/sys/kernel/osrelease`, `/proc/device-tree/model`, `os.cpu_count()`, `/proc/stat` (`btime`) |
| `_hardware()` | `vcgencmd get_throttled`, Bitmasken |
| `_network()` | `hostname -I`, `ip route`, `ip -6 addr`, `/sys/class/net/` |
| `_fan()` | `/sys/class/pwm/...`, `/run/otterpi/fan-rpm`, Import aus `fan_control.py` |
| `_disk()` | `df`, `findmnt`, `readlink`, `df -i`, `lsblk`, `/sys/class/block/.../device/` |
| `_frequency()` | `/sys/.../cpufreq/` (current, max, governor) |
| `_processes()` | `/proc` zählen |
| `_diskio()` | `/proc/diskstats`, Rate mit `state` |
| `_netdev()` | `/proc/net/dev`, Rate mit `state` |
| `_journal()` | `journalctl --disk-usage`, TTL 15 min |
| `_backups()` | `find` auf NAS, TTL 12 h, Muster pro Ziel |
| `service_memory()` | `systemctl show -p MemoryCurrent -p MemoryPeak -p MemorySwapCurrent` |
| `service_uptime()` | `systemctl show -p ActiveEnterTimestampMonotonic` |

**Bewusst weggelassen:** `_certificates()` — `certbot` braucht Schreibzugriff auf `/etc/letsencrypt/`, der Nutzen rechtfertigt keinen Timer und keinen Rechte-Eingriff.

### Etage 2 — Karten (fertig)

| Tab | Karte | Status |
|---|---|---|
| `/system` (overview) | 🖥 System | ✅ |
| `/system` (overview) | 🌐 Netzwerk | ✅ |
| `/system/performance` | ⚡ Leistung | ✅ |
| `/system/storage` | 🧠 RAM, 💾 SD-Karte | ✅ |
| `/system/services` | 15 Dienste mit Lampen | ✅ |

### Qualität

| | |
|---|---|
| Tests | 64, alle grün |
| Ruff | `py313`, `UP031` ignoriert, `inventory.py` mit `UP`-Ausnahme |
| pytest | `testpaths = ["tests"]` |
| venv | `.venv/` in `.gitignore` |

---

## 2. Etage 2 — was noch fehlt

### 2.1 `service_memory` in der Kachel

**Datei:** `src/gateway/render.py`

`card()` bekommt einen `memory`-Parameter:

```python
def card(name, svc, state, memory=None):
```

Nach `buttons`:

```python
    memory_html = ""
    if memory:
        parts = []
        if memory.get("current_mb") is not None:
            parts.append("%.1f MB" % memory["current_mb"])
        if memory.get("peak_mb") is not None:
            parts.append("Peak %.1f MB" % memory["peak_mb"])
        if memory.get("swap_mb"):
            parts.append("Swap %.1f MB" % memory["swap_mb"])
        if parts:
            memory_html = '<div class="card-memory">%s</div>' % " · ".join(parts)
```

Im `return` zwischen `card-subtitle` und `card-actions` einfügen:

```python
'<div class="card-subtitle">%s</div>'

"%s"
'<div class="card-actions">%s</div>'
```

Und `memory_html` in die Parameter-Liste (nach `subtitle`, vor `buttons`).

Der Aufruf in `render()`:

```python
        cards = "\n".join(
            card(
                name,
                svc,
                results.get(name, {}).get("state", "grey"),
                (machine or {}).get("service_memory", {}).get(svc.get("unit")),
            )
            for name, svc in by_group[gname]
        )
```

**CSS** (`static/gateway.css`):

```css
.card-memory {
    font-size: .75rem;
    color: #9ca3af;
    opacity: .85;
}
```

**Test** (`tests/test_render.py`):

```python
def test_render_card_memory():
    data = {
        "groups": {"dienstlich": {"title": "D", "order": 1, "tier": "gateway"}},
        "services": {
            "app": {
                "name": "Test-App",
                "group": "dienstlich",
                "kind": "app",
                "node": "otterpi",
                "unit": "test.service",
            },
        },
    }
    machine = {
        "service_memory": {
            "test.service": {
                "current_mb": 17.2,
                "peak_mb": 71.8,
                "swap_mb": 18.8,
            },
        },
    }
    html = render(data=data, results={}, machine=machine)
    assert "17.2 MB" in html
    assert "Peak 71.8 MB" in html
    assert "Swap 18.8 MB" in html
```

### 2.2 `service_uptime` in der Kachel

**Datei:** `src/gateway/render.py`

`card()` bekommt einen zweiten Parameter `uptime=None`:

```python
def card(name, svc, state, memory=None, uptime=None):
```

Nach `memory_html`:

```python
    uptime_html = ""
    if uptime and uptime.get("hours") is not None:
        uptime_html = '<div class="card-uptime">seit %.1f h</div>' % uptime["hours"]
```

Im `return` nach `memory_html`:

```python
"%s"

"%s"
```

Und `uptime_html` in die Parameter-Liste.

Der Aufruf:

```python
            card(
                name,
                svc,
                results.get(name, {}).get("state", "grey"),
                (machine or {}).get("service_memory", {}).get(svc.get("unit")),
                (machine or {}).get("service_uptime", {}).get(svc.get("unit")),
            )
```

**CSS:**

```css
.card-uptime {
    font-size: .75rem;
    color: #9ca3af;
    opacity: .75;
}
```

**Test:** analog zu 2.1, mit `service_uptime` und `hours: 12.5`.

### 2.3 Journal und Disk-I/O in die Speicher-Karte

**Datei:** `src/gateway/render.py`, `_card_storage()`

Zwei Zeilen am Ende der SD-Karte-Karte, vor `</div>`:

```python
'<div class="inode-info"><b>Journal:</b> %s MB ·'

"<b>Disk-I/O:</b> %s MB gelesen / %s MB geschrieben</div>\n"
```

Mit `machine.get("journal", {}).get("size_mb")` und `machine.get("diskio", {})`.

**Test:** `test_render_storage_card` erweitern um `journal` und `diskio` im `MACHINE_STORAGE`-Dict.

### 2.4 Netdev in die Netzwerk-Karte

**Datei:** `src/gateway/render.py`, `_card_network()`

Eine Zeile nach den Interfaces:

```python
        '<p class="small">Traffic seit Boot: %s MB empfangen / %s MB gesendet</p>\n'
```

Mit `machine.get("netdev", {})`.

### 2.5 Backups in die Übersicht

**Datei:** `src/gateway/render.py`, neue Funktion `_card_backups(machine)`

Drei Zeilen, eine pro Ziel:

```
Backup LoggerPi:   batches_2026-12-17.sql · 23,5 h · 66,4 MB
Backup SmartHome:  smarthome_2026-12-17.sql · 23,4 h · 15,5 MB
Backup Foodster:   foodster_2026-12-17.sql · 23,3 h · 0,0 MB
```

Im `overview`-Tab nach `_card_network()` einfügen.

### 2.6 Stufe 5 — die vier stillen Fehler

Vier Werte, die `status.cgi` nicht hatte und die man sonst erst merkt, wenn etwas kaputt ist. Alle billig: zwei Kommandos, zwei `dmesg`-Aufrufe, zusammen ~50 ms.

| Parser | Quelle | Tab | Karte |
|---|---|---|---|
| `_time_sync()` | `timedatectl show -p NTPSynchronized` | Übersicht | System |
| `_failed_units()` | `systemctl --failed --no-legend` | Übersicht | Dienste |
| `_kernel_errors()` | `dmesg --level=err` | Übersicht | System |
| `_mmc_errors()` | `dmesg`, gefiltert auf `mmc` | Speicher | SD-Karte |

#### `_time_sync()`

```python
def _time_sync():
    rc, out = _run(["timedatectl", "show", "-p", "NTPSynchronized"])
    if rc != 0:
        return {"synced": None}
    return {"synced": out.strip().endswith("yes")}
```

Anzeige in der System-Karte: `Zeit: synchronisiert` (grün) oder `Zeit: nicht synchronisiert` (gelb).

#### `_failed_units()`

```python
def _failed_units():
    rc, out = _run(["systemctl", "--failed", "--no-legend", "--no-pager"])
    if rc != 0:
        return {"count": None, "units": []}
    units = [line.split()[0] for line in out.splitlines() if line.strip()]
    return {"count": len(units), "units": units}
```

Anzeige in der Dienste-Karte: `Failed Units: 0` (grün) oder die Liste (rot).

#### `_kernel_errors()`

```python
def _kernel_errors():
    rc, out = _run(["dmesg", "--level=err"])
    if rc != 0:
        return {"count": None, "last": None}
    lines = [line for line in out.splitlines() if line.strip()]
    return {"count": len(lines), "last": lines[-1] if lines else None}
```

Anzeige in der System-Karte: `Kernel-Fehler: 0` (grün) oder die letzte Zeile (gelb).

#### `_mmc_errors()`

```python
def _mmc_errors():
    rc, out = _run(["dmesg"])
    if rc != 0:
        return {"count": None, "last": None}
    lines = [
        line for line in out.splitlines() if "mmc" in line and "error" in line.lower()
    ]
    return {"count": len(lines), "last": lines[-1] if lines else None}
```

Anzeige in der SD-Karte-Karte: `MMC-Fehler: 0` (grün) oder die letzte Zeile (rot).

#### Warum diese vier

| Wert | Was er verhindert |
|---|---|
| Zeit | Logs mit falschem Zeitstempel, Zertifikate, die „abgelaufen" wirken |
| Failed Units | ein Dienst, der beim Boot gescheitert ist und nirgends auftaucht |
| Kernel-Fehler | USB-Abbrüche, OOM, MMC-Fehler — nur im Kernel-Log |
| MMC-Fehler | die SD-Karte ist der einzige Speicher; ein `error -110` ist ein Vorzeichen |

#### Tests

Vier Tests, alle mit `monkeypatch` auf `_run`:

```python
def test_time_sync(monkeypatch):
    monkeypatch.setattr(
        machine,
        "_run",
        lambda cmd, timeout=5: (0, "NTPSynchronized=yes\n"),
    )
    assert machine._time_sync()["synced"] is True


def test_failed_units(monkeypatch):
    monkeypatch.setattr(
        machine,
        "_run",
        lambda cmd, timeout=5: (0, "foo.service loaded failed failed\n"),
    )
    result = machine._failed_units()
    assert result["count"] == 1
    assert result["units"] == ["foo.service"]


def test_kernel_errors(monkeypatch):
    monkeypatch.setattr(
        machine,
        "_run",
        lambda cmd, timeout=5: (0, "[123.456] usb 1-1: error -110\n"),
    )
    result = machine._kernel_errors()
    assert result["count"] == 1


def test_mmc_errors(monkeypatch):
    monkeypatch.setattr(
        machine,
        "_run",
        lambda cmd, timeout=5: (0, "[123.456] mmc0: error -110\n"),
    )
    result = machine._mmc_errors()
    assert result["count"] == 1
```

#### Der Ablauf

1. `machine.py`: vier Parser, `collect()` erweitern
2. `render.py`: vier Zeilen in die Karten
3. Tests
4. ruff, pytest, commit, push, deploy

### 2.7 Übersicht-Karte (globale Ampel, Integrität)

**Datei:** `src/gateway/render.py`, neue Funktion `_card_overview(machine, results)`

Die wichtigste Karte. Inhalt aus `status.cgi`:

| Zeile | Quelle | Lampe |
|---|---|---|
| Hardware | `machine["hardware"]["status"]` | ja |
| Unterspannung | `machine["hardware"]["undervoltage"]` | ja |
| Frequenzbegrenzung | `machine["hardware"]["freq_limit"]` | ja |
| Drosselung | `machine["hardware"]["throttle"]` | ja |
| Temperatur-Limit | `machine["hardware"]["temp_limit"]` | ja |
| Lüfter | `machine["fan"]["status"]` | ja |
| Root-Dateisystem | `machine["disk"]["mount_mode"]` (rw → ok, ro → critical) | ja |
| Dienste | `results` zählen (ok/warn/critical) | ja |
| CPU-Temperatur | `machine["temperature"]` | ja |
| CPU-Last | `machine["load"]` | ja |
| RAM | `machine["ram"]` | ja |
| zram-Swap | `machine["swap"]` | ja |
| SD-Karte | `machine["disk"]` | ja |
| Inodes | `machine["disk"]["inode_status"]` | ja |

**Globale Ampel:** `critical` gewinnt, sonst `warn`, sonst `ok`. Zusätzlich Warnungen und Fehler zählen (wie `add_finding` in `status.cgi`).

**CSS:** `.integrity-line` (190px + 1fr), `.integrity-subline` (172px + 1fr), `.integrity-grid` (2 Spalten).

### 2.8 Layout

**Datei:** `src/gateway/static/gateway.css`

Die Karten liegen heute in `.section`-Blöcken untereinander. Ziel: zwei Spalten.

```css
.card-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(320px, 1fr));
    gap: 20px;
}

@media(max-width:700px) {
    .card-grid { grid-template-columns: 1fr; }
}
```

Und in `render.py`: Die Karten eines Tabs in `<div class="card-grid">` wrappen.

**Reihenfolge im overview-Tab:**

1. Übersicht (volle Breite)
2. System | Netzwerk
3. Backups (volle Breite)

### 2.9 nginx

**Datei:** `/etc/nginx/sites-available/status` (auf dem Otter, nicht im Repo)

Heute zeigt der Vhost auf `/var/www/status` mit `fcgiwrap`. Ziel:

```nginx
location / {
    proxy_pass http://127.0.0.1:8020/system;
    proxy_set_header Host \$host;
    proxy_set_header X-Real-IP \$remote_addr;
}
```

Der `allow`/`deny`-Block bleibt. `status.cgi` bleibt vorerst unter einem anderen Pfad erreichbar (z.B. `/legacy/`), bis Etage 3 steht.

**Ablauf:** sichern, zeigen, `nginx -t`, reload, prüfen, `certbot renew --dry-run`.

---

## 3. Etage 3 — Diagnose

### 3.1 Zweck

Nur zeigen, was **nicht grün** ist. Wenn alles läuft, ist die Seite leer. Das ist das Ziel.

### 3.2 Aufbau

| Bereich | Inhalt |
|---|---|
| Befunde | eine Zeile pro nicht-grünem Check, mit Dienst, Check, Wert |
| Log-Abfragen | pro Befund ein Knopf „Log" |
| Ringpuffer | die letzten 100 Zustandswechsel |

### 3.3 Die Befunde

Quelle: `results` aus `checks.py`. Jeder Dienst mit `state != "green"`:

```
🔴 otterpi-blast      unit: inactive
🟡 meshcentral        bind: lauscht auf *, erwartet 127.0.0.1
⚪ zoology            keine prüfbaren Checks
```

Sortierung: rot vor gelb vor grau.

### 3.4 Log-Abfragen

**Datei:** `src/gateway/gateway.py` — ein neuer Pfad `/system/diagnose/log?unit=...`

**Leitplanken:**

| | |
|---|---|
| Unit | aus dem Register, nicht frei |
| Zeitraum | feste Liste (`1h`, `6h`, `24h`) |
| Priorität | feste Liste (`err`, `warning`, `info`) |
| Zeilen | max. 200 |
| Timeout | 5 s |
| Aufruf | `subprocess.run(["journalctl", ...])`, nie `shell=True` |

**Ausgabe:** ein `<pre>`-Block mit den Zeilen, plus „Zurück".

### 3.5 Der Ringpuffer

**Datei:** `src/gateway/gateway.py`, `State`

Existiert schon: `self.history = deque(maxlen=100)`. Wird bei jedem Zustandswechsel gefüllt.

**Anzeige:** in der Diagnose, als Liste:

```
17.12. 03:30  otterpi-blast   green → red
17.12. 03:35  otterpi-blast   red → green
```

### 3.6 Etagen-Buttons nur im LAN

**Datei:** `src/gateway/render.py` + nginx

Der Renderer prüft `X-Real-IP` (von nginx gesetzt). Wenn die IP im LAN liegt (`192.168.178.0/24`, `2a02:908:1a66:ecc0::/64`, `fdb7:145b:1d9f:0::/64`, `127.0.0.1`), werden die Buttons gerendert.

**Zusätzlich:** nginx `allow`/`deny` auf `/system` — die harte Grenze.

### 3.7 `status.cgi` ablösen

Erst wenn Etage 2 und 3 nachweislich dasselbe können:

1. Beide Seiten nebeneinander vergleichen (eine Woche)
2. `status.cgi` abschalten
3. `fcgiwrap` abschalten
4. `services.status` aus dem Register entfernen
5. `fcgiwrap` deinstallieren

---

## 4. Der Rest des Fahrplans

### 4.1 Zoology

**Datei:** `src/gateway/static/zoology.html`

Die zwei externen Links in die Observer-Kachel (wie im Gateway):

```html
<div class="card-external">
    <a class="btn-external" href="https://thingspeak.mathworks.com/channels/2068639" target="_blank" rel="noopener">ThingSpeak ↗</a>
    <a class="btn-external" href="https://www.wh-observer.de/Account/LogOn" target="_blank" rel="noopener">WeatherHub ↗</a>
</div>
```

CSS für `.card-external` und `.btn-external` ist in `zoology.html` noch nicht vorhanden — aus `gateway.css` übernehmen.

### 4.2 Repo aufräumen

| Was | Wohin |
|---|---|
| `src/index/index.html` | `src/archiv/` |
| `src/index/otter1.png` | löschen (unreferenziert) |
| `src/index/*-favicon.png` | `src/archiv/` |
| `src/archiv/README.md` | neu, mit Begründung |

### 4.3 Tests erweitern

| Was | Warum |
|---|---|
| `gateway.py` mit Test-Client | HTTP 200, 404, Static, Path-Traversal |
| `checks.py` mit gemocktem `run` | `check_unit`, `check_port`, `check_bind` |
| `render.py` mit allen Tabs | jede Karte ein Test |

### 4.4 Offene Punkte (unabhängig)

| Was | Warum |
|---|---|
| **MeshCentral binden** oder Firewall | die gelbe Lampe |
| **BLAST und Foodster: `VERSION`** | die zwei Lücken im Register |
| **OFB auf `127.0.0.1`** | die dokumentierte Ausnahme |
| **VPN** | macht die Tiefe zugänglich |
| **Firewall** | Defense-in-Depth |
| **SSH härten** | Passwort raus, nach Schlüsseltest |
| **Neue Clones** | beide Stände von November |
| **NAS-Retention + `integrity_check`** | stille Korruption finden |
| **Pi-hole DNSSEC** | Grund nicht festgehalten |
| **ipv64 recherchieren** | entscheidet den VPN-Weg |

---

## 5. Die Regeln

Diese Regeln haben sich in den letzten zwei Tagen bewährt. Sie gelten weiter.

### 5.1 Vor jedem Block

1. **Die echte Datei lesen.** `ruff format` hat schon mehrfach Blöcke umformatiert, die ich aus dem Gedächtnis geliefert habe.
2. **Die genaue Zeile nennen.** Datei, Zeilennummer, alt, neu.
3. **Prüfen, ob der neue Code etwas bricht.** Besonders: `%` in HTML-Strings, `l` als Variable, `THRESHOLDS` in Tests.

### 5.2 Nach jedem Block

1. `ruff check .`
2. `ruff format --check .`
3. `pytest`
4. Commit, Push
5. `sudo otterpi-core-update`
6. Prüfen

**Nie deployen, ohne vorher gepusht zu haben.** `otterpi-core-update` klont von GitHub.

### 5.3 Tests

| Regel | Warum |
|---|---|
| Jeder neue Parser bekommt einen Test | die Logik ist sonst nur durch Zufall richtig |
| Parser-Tests rufen den **Parser** auf, nicht `collect()` | sonst teilen sich die Parser den Mock-Zustand |
| `THRESHOLDS` in `test_machine.py` enthält **alle** Schwellen | `collect()` ruft alle Parser auf |
| Neue Schwelle → gleichzeitig in `THRESHOLDS` | sonst `KeyError` |

### 5.4 Fallen, die wir getroffen haben

| Falle | Lösung |
|---|---|
| `%` in HTML-Strings | `%%` |
| `l` als Variable | `line` |
| `partition(":")` bei Windows-Pfaden | `rsplit(":", 2)` |
| `//` bei GB-Rundung | `round(x / 1024)` |
| `time.monotonic()` in Tests | Parser direkt aufrufen, nicht `collect()` |
| `max-age=3600` | Hard-Reload (Ctrl+F5) |
| `certbot` als `makki` | braucht Schreibzugriff auf `/etc/letsencrypt/` — nicht machen |
| Rechte-Eingriffe | nie. Der Dienst läuft als `makki`, wie die Observer |

### 5.5 Die Lehre vom 16. Dezember

> **Messen, ändern, prüfen.** Nicht ändern, dann messen.

Der Gateway-Dienst läuft als `makki`, weil alle Prozesse, die die Datenbanken öffnen, als `makki` laufen. Ein eigener User mit ACLs hat zwei Observer lahmgelegt. SQLite legt `-shm` und `-wal` mit den Rechten des öffnenden Prozesses an.

**Keine Rechte-Eingriffe an fremden Dateien.** Wenn ein Dienst mehr Rechte braucht, ist die Frage falsch gestellt.

---

## 6. Die Dateien

### Repo

| Datei | Inhalt |
|---|---|
| `src/gateway/machine.py` | 18 Parser, `collect()`, TTL-Cache |
| `src/gateway/render.py` | Kacheln, Karten, Tabs |
| `src/gateway/gateway.py` | HTTP, `State`, `ROUTES`, `checker` |
| `src/gateway/checks.py` | Check-Engine, vier Zustände |
| `src/gateway/static/gateway.css` | alle Stile |
| `src/gateway/static/zoology.html` | die zweite Einstiegsseite |
| `src/gateway/static/otter2.png` | Hintergrund |
| `src/gateway/static/favicon.svg` | Favicon |
| `src/utilities/fan_control.py` | Lüfterregelung, importierbar |
| `src/utilities/fan_rpm.py` | Tacho, schreibt `/run/otterpi/fan-rpm` |
| `src/utilities/validate_registry.py` | Register-Validierung |
| `src/utilities/audit_registry.py` | Register gegen Inventur |
| `src/utilities/inventory.py` | Bestandsaufnahme |
| `registry/services.toml` | 23 Dienste |
| `registry/system.toml` | 2 Knoten, 8 Geräte, Schwellen, Gruppen |
| `deploy/install.sh` | Installation |
| `deploy/update.sh` | Update (klont nach `/tmp`) |
| `deploy/uninstall.sh` | Entfernen |
| `deploy/otterpi-gateway.service` | Unit |
| `VERSION` | `0.1.0` |
| `tests/test_checks.py` | 14 Tests |
| `tests/test_machine.py` | 26 Tests |
| `tests/test_render.py` | 24 Tests |
| `pyproject.toml` | Ruff + pytest |
| `pyrightconfig.json` | `extraPaths` für Pylance |

### Otter

| Pfad | Inhalt |
|---|---|
| `/opt/otterpi-gateway/` | Dienst |
| `/etc/systemd/system/otterpi-gateway.service` | Unit |
| `/usr/local/sbin/otterpi-core-update` | Symlink auf `deploy/update.sh` |
| `/usr/local/lib/otterpi/fan_control.py` | Lüfterregelung (manuell deployt) |
| `/var/www/makki/.well-known/acme-challenge/` | ACME-Webroot, **bleibt** |
| `/etc/nginx/sites-available/makki` | Vhost, Proxy auf 8020 |
| `/etc/nginx/sites-available/zoology` | Vhost, `root .../static` |
| `/etc/nginx/sites-available/status` | Vhost, noch `fcgiwrap` |

### Doku

| Datei | Inhalt |
|---|---|
| `docs/plattform/gateway.md` | Etage 1, Dienst, Vhosts |
| `docs/plattform/system-etage.md` | **fehlt noch** — der Plan für Etage 2 |
| `docs/plattform/zertifikate.md` | ACME-Muster, Webroot |
| `docs/plattform/pihole.md` | Update-How-to |
| `docs/plattform/pruefungen.md` | vier Zustände, „Wer prüft, läuft als derselbe User" |
| `docs/betrieb/deployment.md` | Muster D, Wrapper |
| `docs/betrieb/backup.md` | Backup-Pfade (korrigiert) |
| `docs/entscheidungen/DECISIONS.md` | ADR-001 bis ADR-020 |
| `docs/TODO.md` | der Fahrplan |

---

## 7. Der erste Schritt im neuen Chat

**`service_memory` in die Kachel.** Abschnitt 2.1. Ein Block in `render.py`, ein Test, dann commit.

Danach: 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8 — in dieser Reihenfolge.

Und dann: Etage 3.