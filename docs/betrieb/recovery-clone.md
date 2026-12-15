# Recovery und Clone

Wie der OtterPi wiederhergestellt wird – und was dabei fehlt.

Stand: Dezember 2026

## Warum

Die SD-Karte ist der einzige Speicher des Systems. Stirbt sie, ist alles weg:
Betriebssystem, Konfiguration, Dienste, Datenbanken.

Es gibt drei Ebenen der Absicherung, und sie schützen **verschiedene Dinge**:

| Ebene | Sichert | Rhythmus | Ziel |
|---|---|---|---|
| **Datenbank-Backups** | Die Messdaten | täglich 03:30 / 03:35 / 03:45 | NAS |
| **Archivierung** | Alte Batches | monatlich, 1. | NAS |
| **Clone** | Das **System** | unregelmäßig | SD-Karte + Image |

Die Backups retten die **Daten**. Der Clone rettet das **System** – Pakete,
Units, Konfigurationen, Zertifikate, udev-Regeln. Ohne Clone dauert ein
Neuaufbau Tage; mit Clone Minuten.

## Clone-Log

| Datum | Knoten | Image | MD5 | getestet |
|---|---|---|---|---|
| 2026-11-05 | otterpi | `otterpi_2026_11_05.img` | `ec573f858ea6d550f0b8eb08c5dc2d7e` | ? |
| 2026-11-10 | observer | `loggerpi_10_11_2026.img` | `69390d48ab452eb8a27fae31f54005a6` | ? |

Ablage: `D:\Misc\_Makki_Heimserver\__backup_images\`

Beide Stände sind von **November 2026** und damit veraltet. Seitdem sind
Dienste hinzugekommen (Decalendar, Foodster-Updates) und das System hat
sich verändert.

Nach jedem Clone hier eintragen. Die Frage „wann war der letzte?" ist die,
die man sonst nie beantworten kann.

### Zwei Schwachstellen

**Die Dateinamen folgen keiner Konvention.** `otterpi_2026_11_05` ist
ISO-Reihenfolge, `loggerpi_10_11_2026` ist deutsch. Beim nächsten Clone
einheitlich: `<knoten>_<YYYY-MM-DD>.img`.

**Die Images liegen auf `D:`** – also auf demselben Rechner, auf dem auch
die Repos liegen. Fällt die Platte aus, sind System **und** Abbild weg.
Eine Kopie auf der Otterbox wäre der eigentliche Rückfallpunkt.

## Wann ist ein neuer Clone fällig?

Ein Clone ist fällig, wenn sich das **System** verändert hat – nicht die
Daten. Die werden ohnehin täglich gesichert.

| Auslöser | Beispiel |
|---|---|
| Neuer Dienst | Decalendar im Dezember |
| OS- oder Kernel-Update | Trixie-Punktupdates |
| Konfigurationsänderung | nginx-Vhost, systemd-Unit, udev-Regel |
| Größerer Umbau | neue Struktur, neue Dienste |
| Spätestens alle 6 Monate | – |

**Aktueller Stand:** Beide Knoten sind überfällig.

Und der richtige Moment ist genau dann, wenn **Core aktuell ist**: Ein
Clone ohne Dokumentation ist eine Blackbox, eine Dokumentation ohne Clone
ist ein Plan. Beides zusammen ergibt einen Rückfallpunkt.

## Voraussetzungen

- Zwei **identische** SD-Karten (Quelle + Ziel)
- Windows-Rechner mit Rufus und **≥ 60 GB** freiem Speicher für das `.img`
- USB-3.0-Kartenleser (billige Leser hängen bei 60 GB)
- SSH-Zugang zum OtterPi

## Ablauf

| Phase | Was | Dauer |
|---|---|---|
| 0 | Vorbereitung | 5 min |
| 1 | Inventar + Baseline | 10 min |
| 2 | Shutdown | 2 min |
| 3 | Clone mit Rufus | 30–60 min |
| 4 | Klon-Test im Idle Window | 10 min |
| 5 | Rückkehr zur produktiven Karte | 5 min |
| 6 | Aufräumen und Log | 5 min |

### Phase 0 – Vorbereitung

- [ ] Karten beschriften: `OTTERPI-PROD YYYY-MM-DD` und `OTTERPI-BACKUP YYYY-MM-DD`
- [ ] Windows: ≥ 60 GB frei
- [ ] Rufus als Admin startbar
- [ ] Kartenleser bereit
- [ ] SSH-Zugang zum OtterPi

### Phase 1 – Inventar und Baseline

**Inventar** (Skript liegt im Repo unter `src/utilities/inventory.sh`):

```bash
scp src/utilities/inventory.sh makki@192.168.178.100:~/
ssh makki@192.168.178.100
~/inventory.sh pre-clone
```

**Baseline der Datenbank:**

```bash
sqlite3 /var/lib/loggerpi-otterpi/batches.sqlite3 "SELECT COUNT(*) FROM batches;"
sqlite3 /var/lib/loggerpi-otterpi/batches.sqlite3 \
  "SELECT payload FROM batches ORDER BY rowid DESC LIMIT 1;" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['created_at'])"
```

Count und Timestamp notieren.

**Inventar-Datei sichern:**

```powershell
scp makki@192.168.178.100:~/inventory/pre-clone-*.txt .
```

### Phase 2 – Shutdown

```bash
sudo shutdown -h now
```

Warten, bis die grüne LED aufhört zu blinken. Strom weg. Quell-SD entnehmen.

### Phase 3 – Clone mit Rufus

**Quell-SD → Image:**

- [ ] Quell-SD einstecken
- [ ] **Alle Windows-Popups wegklicken** – nicht formatieren, nicht initialisieren
- [ ] Rufus als Admin starten
- [ ] **Device** = Quell-SD (Laufwerksbuchstabe **und** Größe prüfen)
- [ ] Auf das **Save-Icon** klicken (neben START)
- [ ] Speichern als `otterpi-YYYY-MM-DD.img`
- [ ] Warten, Quell-SD entfernen

**Image → Ziel-SD:**

- [ ] Ziel-SD einstecken, Popups wegklicken
- [ ] **Device** = Ziel-SD (nochmal prüfen)
- [ ] **Boot selection** → **SELECT** → das `.img` wählen
- [ ] **START** → Warnung bestätigen
- [ ] Warten (inkl. Verify), Ziel-SD entfernen

### Phase 4 – Klon-Test im Idle Window

Der Logger pusht alle 15 Minuten. Der Klon empfängt nur, wenn er zum Tick
online ist. Ziel: zwischen zwei Ticks booten, testen, vor dem nächsten
Tick wieder aus.

- [ ] Ziel-SD in den Pi, booten
- [ ] **Sofort** per SSH einloggen und den Observer stoppen:

```bash
sudo systemctl stop otterpi.observer
```

- [ ] Inventar erstellen: `~/inventory.sh post-clone`
- [ ] Dienste prüfen:

```bash
systemctl status nginx
systemctl status pihole-FTL
systemctl status otterpi-blast
systemctl status otterpi.observer
```

- [ ] Portal prüfen: `https://makki.route64.de/`
- [ ] Pi-hole-Admin prüfen: `http://pihole.makki.route64.de`
- [ ] BLAST-Admin prüfen: `https://blast.makki.route64.de/admin`
- [ ] Inventar vergleichen:

```bash
~/diff_inventory.sh ~/inventory/pre-clone-*.txt ~/inventory/post-clone-*.txt
```

**Erwartung:** Keine Unterschiede bei Diensten, Timern, Ports. PIDs und
Timestamps sind normalisiert.

- [ ] Shutdown: `sudo shutdown -h now`

### Phase 5 – Rückkehr zur produktiven Karte

- [ ] Original-SD einstecken, booten
- [ ] `~/inventory.sh post-restore`
- [ ] Dienste prüfen (wie Phase 4)
- [ ] Portal prüfen
- [ ] Nächster Logger-Tick holt gespoolte Batches nach:

```bash
sqlite3 /var/lib/loggerpi-otterpi/batches.sqlite3 "SELECT COUNT(*) FROM batches;"
```

Der Count sollte steigen.

### Phase 6 – Aufräumen und Log

- [ ] Backup-SD als „funktionierend" beschriften und weglegen
- [ ] `.img` gezippt auf die Otterbox legen
- [ ] Inventar-Dateien archivieren
- [ ] **Clone-Log oben eintragen**

## Die fünf wichtigsten Regeln

1. Karten **vor** dem Einstecken beschriften
2. Windows **nicht** formatieren oder initialisieren lassen
3. Device in Rufus **doppelt** prüfen
4. Boot-Test ist **Pflicht** – ein ungetesteter Clone ist kein Backup
5. Observer beim Klon-Test **sofort** stoppen

## Was nicht abgedeckt ist

**Der `observer` hat einen Clone, aber kein laufendes Backup.**

- Clone auf SD: vorhanden, Stand November 2026
- Backup-Timer: **keiner**
- Dokumentierte Wiederherstellung: keine

Fällt die SD dort aus, kommt man mit dem November-Clone zurück – aber
alles seitdem ist weg: Konfiguration, udev-Regeln, env-Datei, Reader-Setup.
Die Messdaten liegen auf dem Otter und sind gesichert; das **System** des
Loggers ist nur so aktuell wie sein letzter Clone.

Das ist die größte offene Lücke im Betrieb. Sie steht auch im Register
unter `nodes.observer`.

## Troubleshooting

**Windows will die Karte formatieren**
Nicht formatieren. Abbrechen. Windows versteht ext4 nicht – die Karte ist
in Ordnung.

**Rufus: „Image is larger than device"**
Bei identischen Karten sollte das nicht passieren. Abbrechen, Karten prüfen.

**Klon bootet nicht**
Karte richtig eingesteckt? Bootloader beschädigt? Stromversorgung?
Nochmal klonen.

**Klon bootet, aber Dienste fehlen**
Inventar-Diff prüfen, `systemctl --failed`, `journalctl -xe`.

**Klon empfängt keine Batches**
War er zum Tick online? Ist die IP statisch? Logger-Logs prüfen.

**Nach Rückkehr fehlen Batches**
Nächsten Tick abwarten. Der Logger queued und replayt beim nächsten Zyklus.