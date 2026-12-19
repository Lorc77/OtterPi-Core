# Wiedereinstieg

Der Stand nach v1.0.0. Was gebaut ist, was fehlt, wie gearbeitet wird.

Stand: 19. Dezember 2026 · v1.0.0 · 101 Tests grün · ruff sauber

---

## 1. Was fertig ist

### Etage 1 — Gateway

| | |
|---|---|
| Dienst | `otterpi-gateway.service`, Port 8020, `127.0.0.1` |
| Code | `/opt/otterpi-gateway/src/gateway/` |
| Register | `/opt/otterpi-gateway/registry/` |
| Version | `1.0.0` |
| Update | `sudo otterpi-core-update` |
| Vhosts | `makki.route64.de`, `status.makki.route64.de` |

Kacheln aus dem Register, vier Zustände, Ringpuffer im RAM.
Details: `plattform/gateway.md`.

### Etage 2 — System

Vier Tabs, alle Karten gebaut:

| Tab | Karten |
|---|---|
| 🛡️ Übersicht | Systemstatus (Ampel), System, Netzwerk, Backups |
| ⚡️ Leistung | Leistung, Kühlung |
| 💾 Speicher | RAM, SD-Karte |
| ⚙️ Dienste | Kopf-Karte, Kacheln |

Details: `plattform/system-etage.md`.

### Die Parser — 20

`machine.py` liefert 20 Werte: System, Temperatur, Load, CPU, RAM, Swap,
Disk-I/O, Netdev, Frequenz, Disk, Netzwerk, Lüfter, Hardware, Zeit,
Failed Units, Kernel-Fehler, MMC-Fehler, Journal, Backups,
Service-Memory/Uptime.

**Bewusst weggelassen:** `_certificates()` — `certbot` braucht
Schreibzugriff auf `/etc/letsencrypt/`.
**Entfernt:** `_processes()` — ohne Urteil, kostete einen `iterdir()`.

### Ablösung

`status.cgi` und `fcgiwrap` sind weg. `/var/www/status` enthält nur noch
den ACME-Webroot. Die alte Seite liegt als Zeitdokument unter
`src/dashboard/status.cgi` (MD5 `c83bf026…`).

Details: `plattform/statusseite.md`.

### Qualität

| | |
|---|---|
| Tests | 101, alle grün |
| Ruff | `py313`, `UP031` ignoriert |
| pytest | `testpaths = ["tests"]` |
| venv | `.venv/` in `.gitignore` |

---

## 2. Was noch fehlt

### Etage 3 — Diagnose (fertig)

Der fünfte Tab. Ziel: **nur zeigen, was nicht grün ist.**

| Bereich | Inhalt |
|---|---|
| Befunde | eine Zeile pro nicht-grünem Check, mit Log-Link |
| Zustandswechsel | die letzten 100 Wechsel im RAM |
| Logs | Dropdown aller Units, Zeitraum, Priorität, Zeilen |

**Leitplanken für Log-Abfragen:**

| | |
|---|---|
| Unit | aus dem Register, nicht frei |
| Zeitraum | `1h`, `6h`, `24h`, `3d`, `7d`, `14d`, `30d` |
| Priorität | `err`, `warning`, `info` |
| Zeilen | `200`, `500`, `1000` |
| Timeout | 5 s |
| Aufruf | `subprocess.run([...])`, nie `shell=True` |

**Sonderfälle:** `__system__` (alle Units) und `__kernel__` (`-k`).

**Der Ringpuffer:** `State.history = deque(maxlen=100)` in `gateway.py`.
Er wird bei jedem Zustandswechsel gefüllt und in der Karte gerendert.

**Die Log-Seite** zeigt über dem `<pre>` die Journal-Reichweite und die
Zeilenzahl: „Journal reicht 4 Tage zurück · 1 Zeile angezeigt".

### H — Aufräumen

| Was | Wohin |
|---|---|
| `src/index/index.html` | `src/archiv/` |
| `src/index/otter1.png` | löschen (unreferenziert) |
| `src/index/*-favicon.png` | `src/archiv/` |
| `src/dashboard/status.cgi` | `src/archiv/` |
| `src/archiv/README.md` | neu, mit Begründung |

**Tests erweitern:**

| Was | Warum |
|---|---|
| `gateway.py` mit Test-Client | HTTP 200, 404, Static, Path-Traversal |
| `checks.py` mit gemocktem `run` | `check_unit`, `check_port`, `check_bind` |
| `render.py` mit allen Tabs | jede Karte ein Test |

### I — Offene Punkte (unabhängig)

| Was | Warum |
|---|---|
| **MeshCentral binden** oder Firewall | die gelbe Lampe, Ports 1024/4430/4433 auf `*` |
| **BLAST und Foodster: `VERSION`** | die zwei Lücken im Register |
| **OFB auf `127.0.0.1`** | die dokumentierte Ausnahme |
| **VPN** | macht die Tiefe zugänglich |
| **Firewall** | Defense-in-Depth |
| **SSH härten** | Passwort raus, nach Schlüsseltest |
| **Neue Clones** | beide Stände von November |
| **NAS-Retention + `integrity_check`** | stille Korruption finden |
| **Pi-hole DNSSEC** | Grund nicht festgehalten |
| **ipv64 recherchieren** | entscheidet den VPN-Weg |

### Schulden, die mitlaufen

| Was | Wann |
|---|---|
| `card()` in `_card_buttons()` und `_card_meta()` teilen (72 Zeilen) | bei Etage 3 |
| `gateway.py` bekommt Tests | bei Etage 3 |
| Kernel-Ignore ins Register (`[filters]`), `KERNEL_IGNORE` raus | „B später" |
| Feinschliff Abstände und Schriften | laufend |

---

## 3. Die Regeln

### 3.1 Vor jedem Block

1. **Die echte Datei lesen.** `ruff format` hat schon mehrfach Blöcke
   umformatiert, die aus dem Gedächtnis geliefert wurden. Ein Block, der
   nicht trifft, kostet mehr Zeit als das Lesen.
2. **Die genaue Zeile nennen.** Datei, Zeilennummer, alt, neu.
3. **Prüfen, ob der neue Code etwas bricht.** Besonders: `%` in
   HTML-Strings, `l` als Variable, `THRESHOLDS` in Tests.

### 3.2 Nach jedem Block

1. `ruff check .`
2. `ruff format --check .`
3. `pytest`
4. Commit, Push
5. `sudo otterpi-core-update`
6. Prüfen

**Nie deployen, ohne vorher gepusht zu haben.** `otterpi-core-update`
klont von GitHub.

**Nur beim Bump:** Wenn die Version steigt, kommt ein Tag dazu:

```
git tag -a vX.Y.Z -m "vX.Y.Z: ..."
git push --tags
```

Ein Tag ohne Bump ist Ballast. Ein Bump ohne Tag ist ein Release, das
niemand findet. Beides gehört zusammen.

### 3.3 Tests

| Regel | Warum |
|---|---|
| Jeder neue Parser bekommt einen Test | die Logik ist sonst nur durch Zufall richtig |
| State-basierte Parser direkt aufrufen | sonst teilen sich die Parser den Mock-Zustand |
| `THRESHOLDS` in `test_machine.py` enthält **alle** Schwellen | `collect()` ruft alle Parser auf |
| Neue Schwelle → gleichzeitig in `THRESHOLDS` | sonst `KeyError` |
| Emoji-Asserts vermeiden | `⚡ Leistung` bricht bei jedem Variation Selector |

### 3.4 Fallen, die wir getroffen haben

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
| `systemctl show` mit mehreren Units | Properties kommen je nach Aufruf in anderer Reihenfolge — an der Leerzeile trennen |
| Emoji ohne `U+FE0F` | `⚙️`, `⚡️`, `🛡️`, `🖥️`, `⛪️` — sonst monochrom |
| CSS-Spezifität | `.card p` (0,1,1) schlägt `.integrity-subline` (0,1,0) — `.card .integrity-subline` nutzen |

### 3.5 Die Lehre vom 16. Dezember

> **Messen, ändern, prüfen.** Nicht ändern, dann messen.

Der Gateway-Dienst läuft als `makki`, weil alle Prozesse, die die
Datenbanken öffnen, als `makki` laufen. Ein eigener User mit ACLs hat
zwei Observer lahmgelegt. SQLite legt `-shm` und `-wal` mit den Rechten
des öffnenden Prozesses an.

**Keine Rechte-Eingriffe an fremden Dateien.** Wenn ein Dienst mehr
Rechte braucht, ist die Frage falsch gestellt.

### 3.6 Die Lehre vom 18. Dezember

> **Der Beobachter verändert das Bild.**

Die Frequenz zeigte immer 1800 MHz, weil der Checker selbst die Last
erzeugte. Die Prozesszahl war im Gateway höher als in `status.cgi`, weil
das Shell-Skript seine eigenen Subprozesse mitzählte.

**Wenn eine Messung verdächtig konstant ist, prüfe, ob sie sich selbst
misst.**

---

## 4. Die Dateien

### Repo

| Datei | Inhalt |
|---|---|
| `src/gateway/machine.py` | 20 Parser, `collect()`, TTL-Cache |
| `src/gateway/render.py` | Kacheln, Karten, Tabs, Etagen-Buttons |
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
| `registry/services.toml` | 22 Dienste |
| `registry/system.toml` | 2 Knoten, 8 Geräte, Schwellen, Gruppen |
| `deploy/install.sh` | Installation |
| `deploy/update.sh` | Update (klont nach `/tmp`) |
| `deploy/uninstall.sh` | Entfernen |
| `deploy/otterpi-gateway.service` | Unit |
| `VERSION` | `1.0.0` |
| `CHANGELOG.md` | Keep a Changelog |
| `tests/test_checks.py` | 14 Tests |
| `tests/test_machine.py` | 47 Tests |
| `tests/test_render.py` | 40 Tests |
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
| `/var/www/status/.well-known/acme-challenge/` | ACME-Webroot, **bleibt** |
| `/etc/nginx/sites-available/makki` | Vhost, Proxy auf 8020, `/system` LAN-only |
| `/etc/nginx/sites-available/status` | Vhost, Proxy auf 8020/system, LAN-only |
| `/etc/nginx/sites-available/zoology` | Vhost, `root …/static` |

### Doku

| Datei | Inhalt |
|---|---|
| `docs/plattform/gateway.md` | Etage 1, Dienst, Vhosts, Tabs |
| `docs/plattform/system-etage.md` | Etage 2, 20 Parser, Karten |
| `docs/plattform/statusseite.md` | die abgelöste `status.cgi` |
| `docs/plattform/pruefungen.md` | zwei Ebenen, was gebaut ist und was nicht |
| `docs/plattform/zertifikate.md` | ACME-Muster, Webroot |
| `docs/plattform/pihole.md` | Update-How-to |
| `docs/plattform/meshcentral.md` | Node, Update, Sicherheitsstand |
| `docs/plattform/lueftersteuerung.md` | Kennlinie, RPM, Dienste |
| `docs/betrieb/deployment.md` | Muster D, Wrapper |
| `docs/betrieb/backup.md` | Backup-Pfade, Timer |
| `docs/betrieb/recovery-clone.md` | Clone-Verfahren |
| `docs/betrieb/sicherheit.md` | Listener, Firewall, offene Punkte |
| `docs/betrieb/wartung.md` | Journal, Neustart, Aufräumen |
| `docs/betrieb/alarmierung.md` | Alarm-Engine |
| `docs/entscheidungen/DECISIONS.md` | ADR-001 bis ADR-020 |
| `docs/TODO.md` | der Fahrplan |
| `docs/architektur.md` | das Gesamtbild |
| `docs/CHANGELOG.md` | siehe Root |

---

## 5. Der erste Schritt im neuen Chat

**Etage 3 — Diagnose.** Der fünfte Tab, die Befunde, die Log-Abfragen,
der Ringpuffer.

Vorher prüfen:

1. `git pull` — ist der Workspace aktuell?
2. `pytest` — sind es 101?
3. `curl -s http://127.0.0.1:8020/system/services | grep -o 'Gesamt <b>[^<]*'`
   — steht dort 22?

Dann: `gateway.py` lesen (den `State` und die `ROUTES`), `render.py`
lesen (die `_tabs`-Funktion), und den fünften Tab anlegen.

**Was dabei zu beachten ist:**

- Der Ringpuffer existiert schon (`State.history`), er muss nur gerendert
  werden.
- Die Log-Abfragen brauchen einen neuen Pfad in `gateway.py`
  (`/system/diagnose/log?unit=…`), mit den Leitplanken aus Abschnitt 2.
- Die Etagen-Buttons sind schon da (`_etage_buttons`), der Diagnose-Tab
  kommt in `_tabs` dazu.
- `card()` ist auf 72 Zeilen gewachsen — bei Etage 3 teilen.

**Und: Die Doku-Runde ist noch nicht eingefügt.** 18 Korrektur-Blöcke
liegen bereit (statusseite, gateway, system-etage, pruefungen,
zertifikate, deployment, wartung, sicherheit, architektur, ram,
lueftersteuerung, alarmierung, inbox, DECISIONS, TODO, src/README,
docs/README, CHANGELOG). Wenn sie noch nicht drin sind: zuerst einfügen,
dann Etage 3.