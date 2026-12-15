# Zertifikate

Warum MeshCentral sein Zertifikat vom CDN lädt – und was dabei schiefgehen kann.

Stand: Dezember 2026

## Das Problem

Das CDN terminiert TLS für alle öffentlichen Namen und verwendet dabei ein
Wildcard-Zertifikat (`*.makki.route64.de`). Wechselt das CDN sein
Zertifikat, sehen Clients sofort das neue.

MeshCentral läuft dahinter und hat sein eigenes Zertifikat. Verwendet es
weiterhin das alte, bekommen Agenten Verbindungsprobleme – sie erwarten
das Zertifikat, das sie von außen sehen.

## Die Zertifikate auf dem Otter

Elf einzelne Zertifikate, alle ECDSA, alle mit genau einem Namen:

| Zertifikat | Ablauf |
|---|---|
| `status.makki.route64.de` | 2027-01-30 |
| `loggerpi.makki.route64.de` | 2027-02-15 |
| `zoology.makki.route64.de` | 2027-02-15 |
| `smarthome.makki.route64.de` | 2027-02-21 |
| `blast.makki.route64.de` | 2027-02-24 |
| `mesh.makki.route64.de` | 2027-02-25 |
| `observer.makki.route64.de` | 2027-02-25 |
| `hopfgarten.makki.route64.de` | 2027-03-01 |
| `makki.route64.de` | 2027-03-04 |
| `foodster.makki.route64.de` | 2027-03-08 |
| `decalendar.makki.route64.de` | 2027-03-14 |

Stand: Dezember 2026. `certbot renew --dry-run`: 11× success.

**Kein Zertifikat für `pihole`** – der Vhost läuft nur auf Port 80.
**Kein Zertifikat für `cert.makki.route64.de`** – der Endpunkt liegt auf
dem CDN.

### Ein Zertifikat pro Name

Elf einzelne Zertifikate statt einem mit elf Namen:

- **Vorteil:** Ein Fehler bei der Erneuerung betrifft nur einen Dienst.
- **Vorteil:** Gestaffelte Ablaufdaten – keine Erneuerungswelle.
- **Nachteil:** Elf Konfigurationen, elf Renewals, elf Fehlerquellen.

Ein Wildcard auf dem Otter wäre einfacher, bräuchte aber
DNS-01-Validierung – also API-Zugriff auf die DNS-Zone. Bewusst nicht
der Weg.

### Asymmetrie zum CDN

| | Zertifikate |
|---|---|
| CDN | **1** Wildcard (`*.makki.route64.de`) |
| Otter | **11** Einzelzertifikate |

Der Client sieht das eine Wildcard des CDN. Die elf Zertifikate auf dem
Otter gelten für die Strecke CDN → Otter und für direkte IPv6-Zugriffe.

## Die Lösung: certUrl

MeshCentral lädt sein Web-Zertifikat beim Start von einem externen Endpunkt:

```
certUrl=https://cert.makki.route64.de
```

Im Journal erscheint danach:

```
Loaded web certificate from "https://cert.makki.route64.de"
```

Ziel: **CDN-Zertifikat = MeshCentral-Zertifikat.** Ein Wechsel am CDN wird
nicht mehr manuell nachgezogen.

## Der Monitor

`/usr/local/sbin/check-mesh-cert.sh`, gestartet über systemd:

| | |
|---|---|
| Service | `meshcentral-cert-check.service` (oneshot) |
| Timer | `meshcentral-cert-check.timer` |
| Laufzeit | 05:00, 11:00, 17:00, 23:00 |
| Statusdateien | `/var/lib/meshcentral-cert-check/` |

Ablauf:

1. Zertifikat von `cert.makki.route64.de` abrufen
2. SHA384-Hash bestimmen
3. Zuletzt von MeshCentral geladenen Hash aus dem **Journal** lesen
4. Vergleichen
5. Bei Unterschied: MeshCentral neu starten
6. Nach dem Neustart erneut prüfen

Statusdateien: `external_hash`, `meshcentral_hash`, `last_status`.

## Der wöchentliche Neustart

Weil der Hash **nur beim Start** von MeshCentral ins Journal geschrieben
wird, muss er regelmäßig neu entstehen. Sonst rotiert er irgendwann heraus
und der Monitor findet nichts mehr.

Deshalb, in der Root-Crontab:

```
0 4 * * 0,3 systemctl restart meshcentral.service
```

Jeden **Sonntag und Mittwoch um 04:00**.

Ursprünglich stand hier 05:00 – dieselbe Minute wie die Zertifikatsprüfung.
Das führte zweimal pro Woche zu einem garantierten Fehlschlag.

## Der Fehler, der daraus folgt

Am **Sonntag, 13. Dezember 2026, 05:00:01** schlug die Prüfung fehl:

```
WARN: kein MeshCentral Zertifikat gefunden
Failed to start meshcentral-cert-check.service
```

Der Grund ist eine **Kollision**: Neustart und Prüfung laufen zur selben
Minute. Die Prüfung liest den Hash, bevor MeshCentral ihn geschrieben hat.

Das passiert **jeden Sonntag**.

**Lösung:** eine der beiden Zeiten verschieben. Die Prüfung auf 05:15,
oder den Neustart auf 04:00.

## Das Journal-Problem

Die Doku nennt `SystemMaxUse=100M` für das Journal – begründet damit, dass
der Hash sonst zu schnell rotiert.

Gemessen im Dezember 2026:

| | |
|---|---|
| Journal-Belegung | **15,8 MB** |
| Abgedeckter Zeitraum | **2,5 Tage** |
| Uptime | 3,7 Tage |

Das passt nicht zusammen. Bei 100 MB Grenze und 15,8 MB Belegung müsste
das Journal den ganzen Boot abdecken – es fehlen aber 28 Stunden.

Entweder ist die Einstellung nicht aktiv, oder es wurde manuell
aufgeräumt. **Offene Frage.**

## Offene Fragen

- **Warum liest der Monitor den Hash aus dem Journal?** Das ist fragil:
  Es hängt an der Journal-Größe, an einem wöchentlichen Neustart und an
  der Reihenfolge der Ereignisse. Ein direkter Blick in MeshCentrals
  Konfiguration oder Zertifikatsdatei wäre robuster.
- **Ist `SystemMaxUse=100M` aktiv?** Die Messung spricht dagegen.
- **Warum gibt es drei Fassungen des Skripts** (`.sh`, `.backup`,
  `.bak-v2.0`)? Welche läuft?