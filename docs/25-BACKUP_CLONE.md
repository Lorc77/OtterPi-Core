# BACKUP_CLONE.md

**Zweck:** 1:1-Klon der produktiven OtterPi-SD auf eine identische Backup-SD – bootbar, getestet, mit Rückkehr zur produktiven Karte.

**Scope:** OtterPi (Raspberry Pi). Nicht LoggerPi.

**Letzte Aktualisierung:** 2026-11-05

---

## Voraussetzungen

- Zwei identische SD-Karten (Quelle + Ziel).
- Windows-Rechner mit Rufus und ≥ 60 GB freiem Speicher für das `.img`.
- USB-3.0-Kartenleser (empfohlen; billige Leser können bei 60 GB hängen).
- SSH-Zugang zum OtterPi.
- Der LoggerPi läuft und pusht alle 15 Minuten.

---

## Überblick

| Phase | Was | Dauer |
|---|---|---|
| 0 | Vorbereitung | 5 min |
| 1 | Inventar + Baseline | 10 min |
| 2 | Shutdown | 2 min |
| 3 | Clone (Rufus) | 30–60 min |
| 4 | Klon-Test (Idle Window) | 10 min |
| 5 | Rückkehr zur produktiven Karte | 5 min |
| 6 | Aufräumen | 5 min |

---

## Phase 0 – Vorbereitung

- [ ] Beide SD-Karten beschriften: `OTTERPI-PROD YYYY-MM-DD` und `OTTERPI-BACKUP YYYY-MM-DD`.
- [ ] Windows: ≥ 60 GB frei für das `.img`.
- [ ] Rufus als Admin startbar.
- [ ] Kartenleser bereit (USB 3.0 empfohlen).
- [ ] SSH-Zugang zum OtterPi.

---

## Phase 1 – Inventar + Baseline

### 1a. Inventar-Skript

Auf dem OtterPi (per SSH):

```bash
mkdir -p ~/inventory
cat > ~/inventory.sh <<'EOF'
#!/bin/bash
# inventory.sh <label>
set -euo pipefail
LABEL="${1:-inventory}"
OUT="$HOME/inventory/${LABEL}-$(date +%Y%m%d-%H%M).txt"
mkdir -p "$HOME/inventory"
{
  echo "=== DATE ==="; date -Iseconds; echo
  echo "=== HOST / OS ==="; hostname; cat /etc/os-release; uname -a; echo
  echo "=== UPTIME / LOAD ==="; uptime; echo
  echo "=== MEMORY ==="; free -h; echo
  echo "=== DISK ==="; lsblk; echo; df -h; echo
  echo "=== RUNNING SERVICES ==="; systemctl list-units --type=service --state=running --no-pager; echo
  echo "=== ENABLED SERVICES ==="; systemctl list-unit-files --type=service --state=enabled --no-pager; echo
  echo "=== FAILED UNITS ==="; systemctl --failed --no-pager; echo
  echo "=== TIMERS ==="; systemctl list-timers --all --no-pager; echo
  echo "=== LISTENING PORTS ==="; sudo ss -tulpn; echo
  echo "=== PROCESSES (top by mem) ==="; ps aux --sort=-%mem | head -40; echo
  echo "=== DOCKER ==="; docker ps 2>/dev/null || echo "no docker"; echo
  echo "=== CRON ==="; crontab -l 2>/dev/null || echo "no user crontab"; ls -la /etc/cron.d/ /etc/cron.daily/ /etc/cron.hourly/ 2>/dev/null; echo
  echo "=== MOUNTS ==="; mount | grep -v -E 'proc|sys|dev|tmpfs|cgroup|run'; echo
  echo "=== NETWORK ==="; ip -brief a; echo
} | tee "$OUT"
echo
echo "Saved to: \$OUT"
EOF
chmod +x ~/inventory.sh
```

Dann:

```bash
~/inventory.sh pre-clone
```

### 1b. Baseline-Batches

```bash
sqlite3 /var/lib/loggerpi-otterpi/batches.sqlite3 "SELECT COUNT(*) FROM batches;"
sqlite3 /var/lib/loggerpi-otterpi/batches.sqlite3 "SELECT payload FROM batches ORDER BY rowid DESC LIMIT 1;" | python3 -c "import sys,json; print(json.load(sys.stdin)['created_at'])"
```

Notiere Count und Timestamp.

Optional: Snapshot exportieren (ohne Löschen):

```bash
python3 /opt/loggerpi-otterpi/archive_batches.py --output /tmp/baseline.json.gz --force
```

### 1c. Inventar-Datei sichern

Auf dem Windows-Rechner:

```bash
scp pi@otterpi:~/inventory/pre-clone-*.txt .
```

---

## Phase 2 – Shutdown

```bash
sudo shutdown -h now
```

Warten, bis die grüne LED aufhört zu blinken. Strom weg. Quell-SD entnehmen.

---

## Phase 3 – Clone mit Rufus

### 3a. Quell-SD → Image

- [ ] Quell-SD in den Kartenleser, an Windows.
- [ ] **Alle Windows-Popups wegklicken** – nicht formatieren, nicht initialisieren, nicht „reparieren".
- [ ] Rufus als Admin starten.
- [ ] **Device** = Quell-SD (Laufwerksbuchstabe + Größe prüfen!).
- [ ] Auf das **Save-Icon** klicken (neben START).
- [ ] Speichern als `otterpi-YYYY-MM-DD.img` auf der Platte mit ≥ 60 GB frei.
- [ ] Warten. Quell-SD danach entfernen.

### 3b. Image → Ziel-SD

- [ ] Ziel-SD einstecken, Popups wegklicken.
- [ ] **Device** = Ziel-SD (nochmal prüfen!).
- [ ] **Boot selection** → **SELECT** → das `.img` wählen.
- [ ] **START** → Warnung bestätigen.
- [ ] Warten (inkl. Verify-Phase).
- [ ] Ziel-SD entfernen.

---

## Phase 4 – Klon-Test (Idle Window)

**Wichtig:** Der LoggerPi pusht alle 15 Minuten. Der Klon empfängt nur, wenn er zum Tick online ist. Ziel: Klon zwischen zwei Ticks booten, testen, vor dem nächsten Tick wieder aus.

### 4a. Booten

- [ ] Ziel-SD in den Pi, Strom dran, booten.
- [ ] **Sofort** per SSH einloggen und Observer stoppen (Absicherung):

```bash
sudo systemctl stop otterpi.observer
```

### 4b. Inventar

```bash
~/inventory.sh post-clone
```

### 4c. Services prüfen

```bash
systemctl status nginx
systemctl status pihole-FTL
systemctl status blast
systemctl status otterpi.observer
```

### 4d. Dashboard prüfen

Im Browser: `http://<otterpi-ip>/`

- [ ] Übersicht lädt.
- [ ] Raum-Detailseite lädt.
- [ ] Geräte-Detailseite lädt.
- [ ] Landing-Pages erreichbar.
- [ ] Pi-hole-Admin erreichbar.
- [ ] BLAST-Admin erreichbar.

### 4e. Diff der Inventar-Dateien

Auf dem OtterPi:

```bash
cat > ~/diff_inventory.sh <<'EOF'
#!/bin/bash
# diff_inventory.sh <pre-file> <post-file>
set -euo pipefail
PRE="\$1"
POST="\$2"
SECTIONS=(
  "RUNNING SERVICES"
  "ENABLED SERVICES"
  "FAILED UNITS"
  "TIMERS"
  "LISTENING PORTS"
)
extract() {
  local file="\$1"
  local section="\$2"
  awk -v sec="=== \$section ===" '
    $0 == sec { flag=1; next }
    /^=== / && flag { flag=0 }
    flag
  ' "$file"
}
normalize() {
  local section="\$1"
  local content="$2"
  case "$section" in
    "LISTENING PORTS")
      echo "$content" | sed -E 's/pid=[0-9]+,?//g'
      ;;
    "TIMERS")
      echo "$content" | awk 'NR>1 && NF>0 {print $NF}'
      ;;
    *)
      echo "$content"
      ;;
  esac
}
for sec in "\${SECTIONS[@]}"; do
  echo "### $sec"
  diff \
    <(normalize "$sec" "$(extract "$PRE" "$sec")") \
    <(normalize "$sec" "$(extract "$POST" "\$sec")") \
    || true
  echo
done
EOF
chmod +x ~/diff_inventory.sh
```

Dann:

```bash
~/diff_inventory.sh ~/inventory/pre-clone-*.txt ~/inventory/post-clone-*.txt
```

**Erwartung:** Keine Unterschiede bei Services, Timers, Ports. Rauschen (PIDs, Timestamps) ist normalisiert.

### 4f. Shutdown

```bash
sudo shutdown -h now
```

---

## Phase 5 – Rückkehr zur produktiven Karte

- [ ] Original-SD in den Pi, booten.
- [ ] Inventar prüfen:

```bash
~/inventory.sh post-restore
```

- [ ] Services prüfen (wie 4c).
- [ ] Dashboard prüfen (wie 4d).
- [ ] Nächster LoggerPi-Tick holt die gespoolten Batches nach:

```bash
sqlite3 /var/lib/loggerpi-otterpi/batches.sqlite3 "SELECT COUNT(*) FROM batches;"
```

Count sollte steigen.

---

## Phase 6 – Aufräumen

- [ ] Backup-SD als „funktionierend" beschriften und weglegen.
- [ ] `.img` gezippt auf die Otterbox legen (optional).
- [ ] Inventar-Dateien archivieren.

---

## Appendix A – Skripte

### inventory.sh

Siehe Phase 1a.

### diff_inventory.sh

Siehe Phase 4e.

---

## Appendix B – Troubleshooting

### Windows will die Karte formatieren

**Nicht formatieren.** Abbrechen. Die Karte ist in Ordnung, Windows versteht nur das ext4-Root-Filesystem nicht.

### Rufus: „Image is larger than device"

Sollte bei identischen Karten nicht passieren. Wenn doch: abbrechen, Karten prüfen. Möglicherweise sind sie doch nicht identisch.

### Klon bootet nicht

- Karte richtig eingesteckt?
- Bootloader beschädigt? → Nochmal klonen.
- Stromversorgung ausreichend?

### Klon bootet, aber Services fehlen

- Inventar-Diff prüfen.
- `systemctl --failed` prüfen.
- Logs: `journalctl -xe`.

### Klon empfängt keine Batches

- Ist der Klon zum Tick online? (Idle Window)
- Ist die IP statisch? (`ip -brief a`)
- LoggerPi-Logs prüfen.

### Nach Rückkehr zur Original-Karte: Batches fehlen

- Nächster Tick abwarten.
- LoggerPi-Logs prüfen: Queue-Replay?
- `sqlite3 ... "SELECT COUNT(*) FROM batches;"` erneut.

---

## Appendix C – Verhalten von LoggerPi und OtterPi

### LoggerPi

- Sendet alle 15 Minuten (`LOGGERPI_INTERVAL_SECONDS`).
- Sendet einmal sofort beim Service-Start (`run_once()` vor dem ersten `wait()`).
- Queue-Replay am Anfang jedes Zyklus.
- Keine Reconnect-Erkennung.
- Bei fehlgeschlagenem Send: Batch wird gequeued.

### OtterPi

- Rein passiv: HTTP-Server, wartet auf POSTs.
- Kein Send-on-Start, kein Pull, kein Catch-up.
- Empfängt nur, wenn der LoggerPi pusht.

### Konsequenz für den Klon-Test

- Klon zwischen zwei Ticks booten → empfängt nichts.
- Klon zum Tick online → empfängt Queue + neuen Batch.
- Absicherung: Observer sofort nach Boot stoppen.

---

## Appendix D – Die 5 wichtigsten Checks

1. Karten beschriften vor dem Einstecken.
2. Windows nicht formatieren/initialisieren lassen.
3. Device in Rufus doppelt prüfen.
4. Boot-Test ist Pflicht.
5. Observer sofort stoppen beim Klon-Test.