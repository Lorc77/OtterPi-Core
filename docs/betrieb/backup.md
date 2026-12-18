# Backup

Was gesichert wird, wohin – und was nicht.

Stand: Dezember 2026

## Die drei Ebenen

| Ebene | Sichert | Rhythmus | Ziel |
|---|---|---|---|
| **Datenbank-Backups** | Messdaten und Anwendungsdaten | täglich | NAS |
| **Archivierung** | alte Batches aus den Datenbanken | monatlich | NAS |
| **Clone** | das ganze System | unregelmäßig | SD-Karte |

Die Backups retten die **Daten**. Der Clone rettet das **System**.
Siehe `recovery-clone.md`.

## Die Timer

| Zeit | Dienst | Was |
|---|---|---|
| **03:30** | `backup.timer` | LoggerPi-Datenbanken |
| **03:35** | `smarthome-backup.timer` | SmartHome-Datenbanken |
| **03:45** | `otterpi-foodster-backup.timer` | Foodster-Datenbank |
| **1. des Monats, 03:00** | `archive-batches.timer` | LoggerPi-Archiv |
| **1. des Monats, 03:15** | `smarthome-archive-batches.timer` | SmartHome-Archiv |

Die Zeiten sind bewusst gestaffelt – kein Timer blockiert einen anderen.

## Das Ziel

```
//192.168.178.1/Otterbox  →  /mnt/otterbox
```

Eine Freigabe auf der FRITZ!Box, per CIFS eingebunden. 11 GB, davon
rund 510 MB belegt.

Die Backups liegen unter `/mnt/otterbox/OtterPi/backups_<projekt>/` und
sind nach Datum benannt (`<projekt>_YYYY-MM-DD.sql`). Die Verzeichnisse
heißen nach dem Projekt, nicht nach dem Dienst:

| Dienst | Verzeichnis |
|---|---|
| `backup-loggerpi` | `backups_loggerpi-otterpi` |
| `backup-smarthome` | `backups_otterpi-smarthome` |
| `backup-foodster` | `backups_otterpi-foodster` |

## Was gesichert wird

| Datenbank | Größe | Dienst |
|---|---|---|
| `batches.sqlite3` | 72 MB | LoggerPi |
| `smarthome.sqlite3` | 21 MB | SmartHome |
| `foodster.sqlite3` | 90 KB | Foodster |
| `alerts.sqlite3` (×2) | 155 KB / 82 KB | LoggerPi, SmartHome |

## MeshCentral – der Sonderfall

MeshCentral hat ein eigenes AutoBackup:

| | |
|---|---|
| Intervall | 24 Stunden |
| Aufbewahrung | 10 Tage |
| Verschlüsselung | ZIP-Passwort gesetzt |
| Ziel | `/opt/meshcentral/meshcentral-backups/` |

**Das Ziel liegt auf derselben SD-Karte.** Stirbt die Karte, sind
Produktivdaten und Backup gleichzeitig weg.

Das ist die größte Lücke im Backup-Konzept: Der komplexeste Dienst hat
als einziger kein externes Ziel.

**Alles in `meshcentral-data/` muss für `meshcentral` lesbar sein.** Ein
manuell abgelegtes Backup mit falschen Rechten lässt den AutoBackup
scheitern – am 5. August 2026 passiert (`config.json.backup-2026-08-04`,
EACCES). Der Fehler landet in `mesherrors.txt`, nicht im Journal. Wer
dort nicht nachsieht, merkt es nie.

## Was nicht gesichert wird

- **Konfigurationen** – `/etc/nginx/`, `/etc/systemd/system/`,
  `/usr/local/sbin/`, die `.env`-Dateien. Sie liegen teilweise im Repo,
  aber nicht vollständig.
- **Der Logger** – kein Backup-Timer, nur der Clone von November 2026.
- **Die Integrität der NAS-Backups** – es gibt keinen automatischen Test,
  ob die Dateien lesbar sind.

## Wiederherstellung

**Datenbanken:** Datei vom NAS zurückkopieren, Dienst neu starten.
Die Datenbanken sind eigenständige SQLite-Dateien ohne Abhängigkeiten.

**MeshCentral:** Archiv aus `meshcentral-backups/` entpacken, nach
`meshcentral-data/` legen, Dienst starten. Das ZIP-Passwort steht in der
MeshCentral-Konfiguration.

**Prüfen:** Ein Backup lässt sich testen, ohne es zu entpacken:

```
7z t meshcentral-autobackup-YYYY-MM-DD-HH-MM.zip
```

Das Passwort wird abgefragt. „Everything is Ok" heißt: lesbar und
vollständig.

**System:** Clone einspielen – siehe `recovery-clone.md`.

## Offene Punkte

- **MeshCentral-Backup auf das NAS spiegeln.** Ein `rsync` nach jedem
  AutoBackup würde reichen.
- **Konfigurationen vollständig ins Repo.** Was in Git liegt, braucht
  kein Backup.
- **Retention der NAS-Backups prüfen.** Wie viele Tage bleiben liegen?
  Bei 11 GB und täglichen Dateien ist das nicht unbegrenzt.
- **Integritätstest.** Ein monatlicher `PRAGMA integrity_check` auf den
  gesicherten Datenbanken wäre billig und würde stille Korruption finden.