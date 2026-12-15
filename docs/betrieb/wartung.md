# Wartung

Was regelmäßig getan wird – und was bewusst nicht.

## Grundsatz

> Lieber wenige zuverlässige Prüfungen als ein komplexes
> Monitoring-System. Lieber nachvollziehbare manuelle Wartung als
> aggressive Automatisierung.

## Update-Politik

Nicht jedes Update sofort. Reihenfolge:

1. Sicherheitsupdates
2. Fehlerkorrekturen
3. Abhängigkeiten
4. Funktionsupdates
5. optional

**Vor jedem Versionssprung** bei MeshCentral, Node, nginx oder Pi-hole:
Konfigurationsänderungen und Kompatibilität prüfen.

## Die vier kritischen Dienste

| Dienst | Besonderheit |
|---|---|
| MeshCentral | Update-Verfahren in `plattform/meshcentral.md` |
| Node.js | nicht unabhängig von MeshCentral betrachten |
| nginx | `nginx -t` vor jedem Reload |
| Pi-hole | DNS ist zentral – nicht parallel zu anderen Änderungen |

## Automatik

Was ohne Zutun läuft – systemd-Timer und Cronjobs, beide Knoten.

### Otter

| Zeit | Was | Art |
|---|---|---|
| alle 2 h | DynDNS-Update (`ipv64.net`) | Cron, `makki` |
| alle 10 min | Healthcheck → `ipv64.net/health.php` | Cron, `makki` |
| So + Mi 04:00 | `meshcentral.service` neu starten | Cron, root |
| So + Mi 05:05 | `meshcentral-cert-check.service` neu starten | Cron, root |
| täglich 00:00 | Pi-hole Log-Flush | Cron, root |
| täglich 14:04 | Pi-hole Update-Checker | Cron, `pihole` |
| So 04:52 | Pi-hole `updateGravity` | Cron, `pihole` |
| täglich 03:30 | Backup LoggerPi | Timer |
| täglich 03:35 | Backup SmartHome | Timer |
| täglich 03:45 | Backup Foodster | Timer |
| 1. des Monats 03:00 | Archiv LoggerPi | Timer |
| 1. des Monats 03:15 | Archiv SmartHome | Timer |
| alle 6 h | Zertifikatsprüfung | Timer |
| 2× täglich | certbot | Timer |
| wöchentlich | fstrim | Timer |

### Logger

| Zeit | Was | Art |
|---|---|---|
| alle 10 min | Healthcheck → `ipv64.net/health.php` | Cron, `ZOOLOGY-observ` |
| stündlich | `fake-hwclock` (kein RTC) | Cron |

**Kein Backup-Timer.** Die User-Crontab enthält nur auskommentierte
Zeilen (`backup_log.sh`, `reboot`). Siehe `betrieb/recovery-clone.md`.

### Der Healthcheck

Beide Knoten melden alle 10 Minuten an `ipv64.net/health.php`:

- Dienst läuft → normaler Ping
- Dienst läuft nicht → `status=down` mit Meldung

Das ist ein **Dead-Man's-Switch über einen Fremddienst**: Bleibt der Ping
aus, meldet ipv64.net den Ausfall. Die Tokens stehen in den Cron-Dateien
und gehören nicht in dieses Repo.

### Was nicht per Cron läuft

Die Debian-Standards (`/etc/crontab`: `run-parts` für hourly/daily/
weekly/monthly) sind unverändert. `certbot` und `e2scrub_all` haben
zusätzlich Cron-Einträge, die unter systemd **nicht greifen** – dort
gelten die Timer.

## Schreiblast

| Maßnahme | Wirkung |
|---|---|
| `noatime` | keine Zugriffszeit-Updates |
| zram-Swap | kein Swap auf der Karte |
| Pi-hole Query Logging aus | keine DNS-Historie |
| `logrotate` | Logs wachsen nicht unbegrenzt |
| `fstrim` | freie Blöcke werden zurückgemeldet |
| DynDNS ohne Log | kein Cron-Log |

## Journal

Das Journal liegt **persistent** in `/var/log/journal/`. Die Größe kostet
keine zusätzliche Schreiblast – sie entscheidet nur, wie lange aufbewahrt
wird.

| | Otter | Logger |
|---|---|---|
| Grenze | 300 MB | 100 MB |
| Lograte | 11–30 MB/Tag | ~3 MB/Tag |
| Historie | 10–27 Tage | ~31 Tage |

Der Otter loggt deutlich mehr – mehr Dienste, mehr Aktivität, der
Desktop. Die 300 MB sind kein Luxus: Der Zertifikatsmonitor liest den
MeshCentral-Hash aus dem Journal und braucht mindestens vier Tage
Reichweite. Siehe `plattform/zertifikate.md`.

## Nach einem Neustart

```
systemctl status nginx meshcentral pihole-FTL fcgiwrap \
                 NetworkManager systemd-timesyncd
systemctl list-timers
```

Danach: Dashboard öffnen, DNS testen, MeshCentral testen,
Agent-Verbindung prüfen.

## Aufräumen

**`sites-available/` sauber halten.** Alte Fassungen gehören nach
`sites-available/backups/`, nicht neben die aktiven Vhosts. Sie werden
zwar nicht geladen, machen die Liste aber unlesbar.

Dasselbe gilt für Skripte in `/usr/local/sbin/`: eine Fassung, keine
`.bak`-Dateien daneben.

## Änderungsprinzip

1. Ausgangszustand dokumentieren
2. Backup
3. **eine** Änderung
4. Syntax prüfen
5. Dienst neu starten
6. Funktion testen
7. Ergebnis dokumentieren

Eine Änderung nach der anderen – sonst ist die Ursache eines Problems
nicht mehr nachvollziehbar.

## Was bewusst nicht passiert

Keine automatischen Reparaturmechanismen, die bei unklaren Fehlern
mehrere Komponenten verändern. Automatisiert sind nur Dinge mit klarem
Nutzen: Zertifikatsprüfung, AutoBackup, `fstrim`, DynDNS, Dienststart.