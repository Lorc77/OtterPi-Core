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

## Wie erneuert wird

Zehn der elf Zertifikate erneuern über **webroot**, eines über das
**nginx-Plugin**:

| Authenticator | Zertifikate | Webroot |
|---|---|---|
| `webroot` | blast, decalendar, foodster, hopfgarten, loggerpi, makki, observer, smarthome, zoology | `/var/www/makki` |
| `webroot` | status | `/var/www/status` |
| `nginx` | mesh | — |

Die Quelle der Wahrheit sind die Renewal-Configs in
`/etc/letsencrypt/renewal/*.conf`. Sie enthalten `authenticator`,
`webroot_path` und `webroot_map` — unabhängig davon, was im Vhost steht.

### `/var/www/makki` ist ACME-Infrastruktur

Neun Zertifikate legen ihre Challenge-Datei in
`/var/www/makki/.well-known/acme-challenge/` ab. Das Verzeichnis ist
nicht das Portal — es ist der zentrale Webroot für fast alle
Erneuerungen.

**Konsequenz:** `/var/www/makki` kann nicht aufgelöst werden, solange
Certbot `webroot` mit diesem Pfad nutzt. Wer das Verzeichnis umziehen
will, muss zuerst neun Renewal-Configs umstellen, dann
`certbot renew --dry-run`, dann das Verzeichnis anfassen. Das ist ein
eigener Vorgang mit eigenem Risiko.

### Der ACME-Block in den Vhosts

Fast jeder Vhost hat einen expliziten Block:

```nginx
location /.well-known/acme-challenge/ {
    root /var/www/makki;
}
```

**`makki` nicht.** Dort deckt `root /var/www/makki` den Pfad
automatisch ab — die Challenge-Datei liegt im Dokumentenwurzel. Sobald
der `root` wegfällt (Gateway-Umbau), muss der Block explizit hinein,
sonst schlägt die nächste Erneuerung fehl. Nicht sofort, sondern in 30
Tagen, wenn das Zertifikat abläuft.

**`hopfgarten`** hat zusätzlich `auth_basic off; allow all;` im
ACME-Block, weil der Vhost sonst Basic Auth verlangt — und Let's Encrypt
keine Zugangsdaten schickt.

**`mesh`** hat keinen Block, weil es das nginx-Plugin nutzt: Certbot
trägt die Challenge direkt in die laufende Konfiguration ein. Deshalb die
`# managed by Certbot`-Kommentare im Vhost.

**`status`** nutzt einen eigenen Webroot (`/var/www/status`) mit
`try_files $uri =404;` statt `root`.

**`pihole`** hat kein Zertifikat — der Vhost läuft nur auf Port 80.

### Das Muster ist gewachsen

`makki` ist der älteste Vhost (5. August) und der einzige ohne
ACME-Block. Als später die anderen Vhosts dazukamen, wurde der Block
explizit eingetragen — nicht weil er nötig war, sondern weil man
sichergehen wollte. Bei `zoology` ist er deshalb redundant, aber
harmlos.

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

**Timeout:** Der Zertifikatsabruf bricht nach 10 Sekunden ab. Danach wird
geprüft, ob das Ergebnis genau 96 Hexadezimalzeichen hat (SHA384). Ist
das nicht der Fall, gilt das Zertifikat als „nicht abrufbar" – und der
Check endet mit `exit 1`, obwohl nichts kaputt ist. Das ist der
Designfehler, der am 13.12. zum Fehlalarm führte.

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

## Der Fehler vom 13. Dezember 2026

Am **Sonntag, 13. Dezember 2026, 05:00:01** schlug die Prüfung fehl:

```
WARN: kein MeshCentral Zertifikat gefunden
Failed to start meshcentral-cert-check.service
```

Der Grund war eine **Kollision**: Neustart und Prüfung liefen zur selben
Minute. Die Prüfung las den Hash, bevor MeshCentral ihn geschrieben hatte.

**Behoben:** Der Neustart wurde auf 04:00 vorverlegt, die Prüfung wird
zusätzlich um 05:05 per Cron erneut angestoßen. Damit liegen eine Stunde
zwischen Neustart und Prüfung.

Der Fehlschlag war trotzdem ein **Designfehler**: „nicht prüfbar" wird
als `exit 1` gemeldet und sieht aus wie „Zertifikat falsch". Siehe
`entscheidungen/DECISIONS.md`, offene Fragen.

## Das Journal-Problem

Der Monitor liest den MeshCentral-Hash aus dem Journal. Damit hängt er
davon ab, dass das Journal den letzten MeshCentral-Start noch enthält.

**Gefunden im Dezember 2026:** Das Journal lag im RAM
(`Storage=volatile`, gesetzt von
`/usr/lib/systemd/journald.conf.d/40-rpi-volatile-storage.conf`). Es
deckte nur den aktuellen Boot ab und war nach jedem Reboot weg. Die
Angabe `SystemMaxUse=100M` galt nur für persistente Journale und war
wirkungslos.

**Behoben:** Override in `/etc/systemd/journald.conf.d/zz-otterpi.conf`
mit `Storage=persistent`. Siehe `entscheidungen/DECISIONS.md`, ADR-017.

**Was bleibt:** Der Monitor hängt weiterhin am Journal. Bei 300 MB und
gemessenen 11–30 MB/Tag sind das 10–27 Tage. MeshCentral startet Sonntag
und Mittwoch neu – der Abstand ist also höchstens vier Tage. Mit 100 MB
wäre das knapp geworden (3–9 Tage), deshalb 300 MB.

**Die eigentliche Lösung** wäre, den Hash direkt aus MeshCentrals
Zertifikatsdatei zu lesen statt aus dem Journal. Das ist ein
Skript-Umbau und steht noch aus.

## Offene Fragen

- **Warum liest der Monitor den Hash aus dem Journal?** Das ist fragil:
  Es hängt an der Journal-Größe, an einem wöchentlichen Neustart und an
  der Reihenfolge der Ereignisse. Ein direkter Blick in MeshCentrals
  Konfiguration oder Zertifikatsdatei wäre robuster.