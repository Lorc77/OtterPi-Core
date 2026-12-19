# TODO

Der Fahrplan. Zum Abkreuzen.

**Legende:**  dringlich/nützlich, 🔴 hoch · 🟡 mittel · 🟢 niedrig

Stand: 2026-12-16

---

## Dokumentation

### Struktur

- [x] `docs/` neu gliedern: `server/`, `plattform/`, `betrieb/`, `entscheidungen/`, `vorfaelle/`, `archiv/`
- [x] 26 Archivdateien nach `docs/archiv/` verschieben, unverändert
- [x] `docs/00-index.md` → `docs/README.md`
- [x] Root-`README.md` neu schreiben (war Stand September 2026)
- [x] `docs/README.md` mit den sieben Grundsätzen
- [x] `docs/README.md` Index-Beschreibungen korrigieren
- [x] `docs/README.md` um `ideen/` und `TODO.md` ergänzen

### Seiten

- [x] `architektur.md` – das Gesamtbild
- [x] `server/hardware.md`
- [x] `server/betriebssystem.md`
- [x] `server/netzwerk.md`
- [x] `server/anschluss-und-zugang.md`
- [x] `server/ram.md` – die RAM-Inventur
- [x] `plattform/lueftersteuerung.md`
- [x] `plattform/statusseite.md`
- [x] `plattform/zertifikate.md`
- [x] `plattform/gateway.md` (inkl. `zoology`)
- [x] `plattform/meshcentral.md`
- [x] `plattform/pruefungen.md`
- [x] `betrieb/backup.md`
- [x] `betrieb/deployment.md`
- [x] `betrieb/recovery-clone.md`
- [x] `betrieb/sicherheit.md`
- [x] `betrieb/wartung.md`
- [x] `betrieb/alarmierung.md`
- [x] `vorfaelle/2026-11-08-dns-und-zertifikat.md`
- [x] `ideen/inbox.md`
- [x] `TODO.md`

### Entscheidungen

- [x] ADR-001 bis ADR-015 – die Grundlagen
- [x] ADR-016 – GUI bleibt auf beiden Knoten
- [x] ADR-017 – Journal persistent statt volatile
- [x] ADR-018 – System-Node bleibt installiert
- [x] ADR-019 – Memory-Controller aktiviert

### Korrekturen

- [x] Widerspruch in `zertifikate.md` (Neustart-Zeitpunkt)
- [x] Platzhalter in `meshcentral.md` („Zeitpunkt zu verifizieren")
- [x] „sechs Regeln" → „sieben"
- [x] `load_crit` 87 → 87.5
- [x] `journal_min_days` dokumentieren
- [x] npm-Falle (PATH, nicht nur voller Pfad)
- [x] `mesherrors.txt`-Lehre in `backup.md`
- [x] Kernel-Parameter-Quellen in `betriebssystem.md`
- [x] Heartbeat-Ausnahme in `pruefungen.md`

---

## Register und Werkzeuge

- [x] `registry/services.toml` – 25 Dienste
- [x] `registry/system.toml` – 2 Knoten, 8 Geräte, Schwellen, Gruppen
- [x] `src/utilities/inventory.py` – Bestandsaufnahme
- [x] Cronjobs erfassen
- [x] Pi-hole-Blocklisten und lokale DNS-Einträge erfassen
- [x] Token-Redaktion in Cron-Dateien
- [x] `cron.user` über `SUDO_USER` (war root's Crontab)
- [x] `src/utilities/validate_registry.py`
- [x] `src/utilities/audit_registry.py`
- [x] `pyrightconfig.json` für den Import aus `src/utilities`
- [ ] `.cache`-Filter in `inventory.py` (49 Mesa-Treffer) 🟢/🟢
- [ ] `src/README.md` → „Unklar": `otter1.png`, `dashboard/otter2.png` 🟢/🟢

---

## Betrieb

### MeshCentral

- [x] Changelog 1.3.2 lesen
- [x] Update auf 1.3.2
- [x] Node 24.22.1 bestätigt (beide Prozesse)
- [x] Audit: 13 → 11 Lücken
- [x] Sicherheitsstand dokumentieren
- [x] npm-Falle dokumentieren
- [x] Node-Update-Verfahren dokumentieren
- [ ] MeshCentral-Backup aufs NAS spiegeln 🟢/🟡

### Journal

- [x] Ursache finden (`cgroup_disable=memory` in der DTB)
- [x] Persistent machen (`zz-otterpi.conf`)
- [x] Auf 300 MB erhöhen
- [x] `ForwardToSyslog=no`
- [x] Dokumentieren (ADR-017)

### cgroup

- [x] Ursache finden (`cgroup_disable=memory` in der DTB)
- [x] `cgroup_enable=memory` in `cmdline.txt`
- [x] Reboot und Test
- [x] Echte Pro-Dienst-Zahlen
- [x] Dokumentieren (ADR-019)

### Zertifikate

- [x] `cert-check`: „nicht prüfbar" ist kein Fehler mehr
- [x] Deploy und Test
- [x] Gelb/rot im neuen Gateway (nicht in der alten `status.cgi`)

### Sicherheit

- [x] `passwd`/`login.defs` eingespielt
- [ ] SSH härten (Passwort raus, nach Schlüsseltest) 🟡/🟡
- [ ] Firewall einrichten (`nftables` ist da, keine Regeln) 🟢/🟡
- [ ] OFB auf `127.0.0.1` binden 🟡/🟡
- [ ] MeshCentral binden oder per Firewall schließen (1024/4430/4433) 🟡/🟡
- [ ] `rpcbind` und `nfs-common` entfernen 🟢/🟢

### Aufräumen

- [x] 5 nginx-Backups nach `sites-available/backups/`
- [x] 3 Fassungen von `check-mesh-cert.sh` (waren schon weg)
- [x] Boot-Partition: 28 MB Backups gelöscht
- [ ] Namens-/Besitz-Inkonsistenzen (`backup.service`, `/opt`, `/usr/local/sbin`) 🟢/🟡
- [ ] Wrapper als Symlinks statt Kopien 🟢/🟡
- [ ] Foodster `VERSION`-Datei 🟢/🟡

---

## Gateway

- [x] Check-Engine (`src/gateway/checks.py`)
- [x] 23 Dienste, vier Zustände
- [x] Jobs prüfen `Result` statt `is-active`
- [x] Nur den eigenen Knoten prüfen
- [x] Heartbeat optional
- [x] Vierter Zustand `grau` (ADR-006)
- [x] Bind-Check (`bind` gegen `ss`)
- [x] Renderer (`src/gateway/render.py`)
- [x] CSS aus `index.html` übernehmen
- [x] Test: `python3 render.py > /tmp/gateway.html`
- [x] Etagen-spezifische Gruppen (`tier`)
- [x] Portkonvention (8000–8019, 8020–8029, 8090–8099)
- [x] Deploy: Dienst unter `/opt/otterpi-gateway`
- [x] nginx-Vhost zum Testen
- [x] `makki.route64.de` umbiegen
- [x] nginx-Vhost Zoology auf `static/` zeigen lassen
- [x] Certbot: ACME-Block in `makki`, `renew --dry-run` 11× success
- [x] Statics ins Repo (`src/gateway/static/`)
- [x] Zoology als statische Datei im Repo
- [x] Versionierung (`VERSION`, Wrapper, `otterpi-core-update`)
- [x] Tests und Ruff (`tests/`, `pyproject.toml`)
- [x] Aufräumen: `/var/www/makki/backups/`, alte Dateien
- [x] `/var/www/makki/` auf ACME-Pfad reduziert (bleibt als Webroot)
- [x] Etage 2: Ampel, System, Netzwerk, Backups, Leistung, Kühlung, RAM, SD
- [x] Vier stille Fehler: Zeit, Failed Units, Kernel, MMC
- [x] Journal-Alter (`--list-boots`, gelb unter 7 Tagen)
- [x] Tab-Leiste auf Etage 2
- [x] LAN-Buttons (Renderer prüft `X-Real-IP`)
- [x] `status.cgi` abgelöst, `fcgiwrap` deinstalliert
- [ ] Kernel-Ignore ins Register heben (`[filters]`), `KERNEL_IGNORE` aus `machine.py` entfernen 🟢/🟡

---

## Statusseite

- [x] Register-getriebene Fassung
- [x] System-Karten aus dem alten CGI
- [ ] Diagnose-Etage 🟢/🔴
- [x] Gelb/rot aus `last_status`
- [x] `journal_min_days` prüfen
- [x] `MemoryCurrent`/`MemoryPeak`/`MemorySwapCurrent` pro Dienst
- [x] `status.cgi` ablösen

---

## Deployment

- [ ] `deploy/update.sh` für Core 🟡/🟡
- [ ] BLAST `install.sh` (einziger Dienst ohne) 🟡/🟡
- [ ] `/etc/otterpi-ofb/` anlegen (OFB hat keine env-Datei) 🟡/🟡
- [ ] Health-Checks für SmartHome und LoggerPi (nur `is-active`) 🟢/🟡

---

## Langfristig

- [ ] VPN (ipv64 recherchieren: Relay zu IPv6? UDP?) 🟢/🔴
- [ ] Neue Clones + Log (beide Stände von November) 🟡/🟡
- [ ] NAS-Retention prüfen 🟢/🟡
- [ ] Monatlicher `PRAGMA integrity_check` 🟢/🟡
- [ ] Konfigurationen vollständig ins Repo 🟢/🟡
- [ ] `observer`-Backup: die `.env`-Frage klären 🔴/🔴

---

## Verworfen

Siehe `ideen/inbox.md` – fünf Ansätze mit Grund.