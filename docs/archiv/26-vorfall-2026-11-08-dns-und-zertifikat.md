# 🦦 OtterPi – Vorfall 2026-11-08: DNS-Blocking und Zertifikatsrotation

**Dokument:** 26-vorfall-2026-11-08-dns-und-zertifikat.md
**Projekt:** OtterPi-Core
**System:** otterpi
**Stand:** 2026-11-08
**Status:** behoben / dokumentiert

---

## 1. Zweck

Dieses Dokument beschreibt einen Vorfall vom 08.11.2026, bei dem lokal
keine der eigenen Domains mehr erreichbar war, während der externe
Zugriff weiterhin funktionierte.

Der Vorfall hatte zwei Ursachen, die zeitlich zusammenfielen:

1. Ein False Positive einer Pi-hole-Blockliste auf die eigene DynDNS-Domain.
2. Eine CDN-Zertifikatsrotation mit temporär inkonsistenten Zertifikaten.

Beide Ursachen wurden behoben. Der OtterPi ist wieder im dokumentierten
Sollzustand.

---

## 2. Symptom

- Lokal: „Server nicht gefunden" für alle `*.makki.route64.de`-Domains.
- Extern: alle Dienste erreichbar.
- `dig @127.0.0.1 makki.route64.de +short` lieferte `0.0.0.0`.
- `dig @127.0.0.1 mesh.makki.route64.de +short` lieferte `0.0.0.0`.

Die `0.0.0.0`-Antwort ist die klassische Pi-hole-Blockierungsantwort.

---

## 3. Diagnose

### 3.1 Pi-hole-Status

`pihole-FTL` lief stabil. `example.com` wurde korrekt aufgelöst.
Pi-hole selbst war gesund.

### 3.2 Local DNS Records

```bash
sudo pihole-FTL --config dns.hosts
```

Ergebnis:

```text
[ 192.168.178.100 mesh.makki.route64.de,
  192.168.178.100 status.makki.route64.de,
  192.168.178.100 pihole.makki.route64.de,
  192.168.178.100 blast.makki.route64.de,
  192.168.178.100 observer.makki.route64.de ]
```

Die Split-DNS-Records waren intakt. `makki.route64.de` selbst fehlte
allerdings – das wurde im Rahmen der Behebung nachgetragen.

### 3.3 Blocklist-Treffer

```bash
pihole -q makki.route64.de
```

Ergebnis:

```text
Found 1 lists exactly matching 'makki.route64.de'.

  - https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/pro.txt (block)

    - ||route64.de^
```

Die Regel `||route64.de^` blockt die gesamte Domain `route64.de`
inklusive aller Subdomains.

### 3.4 Zertifikats-Hashes

Drei verschiedene Hashes für dieselbe Domain `cert.makki.route64.de`:

| Quelle | Hash |
|---|---|
| Monitor (root) | `d1cdd07a…` |
| `meshcentral`-Benutzer (openssl) | `62041685…` |
| MeshCentral (Node.js) | `7793335c…` |
| Agenten | `62041685…` |

Das deutete auf eine CDN-Zertifikatsrotation mit temporär
inkonsistenten Zertifikaten hin.

---

## 4. Ursache 1: DNS-Blocking durch HaGeZi

Die Blockliste **HaGeZi Multi Pro** hat per Gravity-Update die
Wildcard-Regel `||route64.de^` aufgenommen.

`route64.de` ist eine DynDNS-Domain (ipv64.net). Solche Domains
werden von Threat-Intelligence-Blocklisten regelmäßig aufgenommen,
weil DynDNS auch für Malware-C2 missbraucht wird. Für den OtterPi
ist das ein **False Positive**.

Folge: Pi-hole antwortete für alle `*.route64.de`-Domains mit
`0.0.0.0`. Lokale Clients konnten die Dienste nicht erreichen.

---

## 5. Ursache 2: CDN-Zertifikatsrotation

Während der Blocking-Phase lieferte das CDN `cert.makki.route64.de`
temporär unterschiedliche Zertifikate aus:

- Monitor um 12:31:43: `d1cdd07a…`
- MeshCentral um 12:31:59: `7793335c…`
- Agenten kannten: `62041685…`

Der Zertifikatsmonitor erkannte den Mismatch korrekt und startete
MeshCentral neu. MeshCentral lud beim Neustart jedoch jeweils ein
anderes temporäres Rotations-Zertifikat.

Nach Abschluss der Rotation lieferte das CDN wieder konsistent
`62041685…`. MeshCentral heilte sich um 14:12:20 über eine
Agent-Meldung selbst:

```text
Agent bad web cert hash (Agent:62041685bb != Server:7793335c02)
Loaded web certificate from "https://cert.makki.route64.de"
SHA384 cert hash: 62041685bba50191780ffdfaa4bffd2185095e8f7b00e5ea5df074c698cb47b34e782191eb325e591c10b04394caa1fb
```

---

## 6. Lösung

### 6.1 Regex-Whitelist für den eigenen Namensraum

Statt die gesamte Domain `route64.de` freizugeben, wurde eine
Regex-Whitelist gesetzt, die nur die `makki.route64.de`-Suffix-Kette
erlaubt:

```text
(\.|^)makki\.route64\.de\$
```

Eingetragen im Pi-hole-Webinterface unter *Domains → Allow* mit
Typ **Regex**.

Wirkung:

| Domain | Ergebnis |
|---|---|
| `makki.route64.de` | erlaubt |
| `mesh.makki.route64.de` | erlaubt |
| `status.makki.route64.de` | erlaubt |
| `cert.makki.route64.de` | erlaubt |
| `andere.route64.de` | weiterhin geblockt |
| `route64.de` | weiterhin geblockt |

Wichtig: `pihole allow route64.de` reicht **nicht** für die
Subdomains. Eine exakte Whitelist deckt nur die exakte Domain ab.
Nur die Regex deckt die Suffix-Kette ab.

### 6.2 Local DNS Record für `makki.route64.de`

Der Basis-Record fehlte bisher. Nachgetragen in
`/etc/pihole/hosts/custom.list`:

```text
192.168.178.100 makki.route64.de
```

Damit löst das Portal intern direkt auf `192.168.178.100` auf,
statt über das CDN zu laufen (Fritz!Box-Hairpin-Problem).

### 6.3 Optional: `zoology.makki.route64.de`

Ebenfalls nachgetragen:

```text
192.168.178.100 zoology.makki.route64.de
```

`loggerpi.makki.route64.de` wurde bewusst **nicht** eingetragen.
Der vhost ist ein reiner API-Endpunkt für den LoggerPi
(`location /api/v1/batches` → `proxy_pass http://127.0.0.1:8090`,
`location /` → `return 404`). Kein Browser-Dienst.

---

## 7. Verifikation

### 7.1 DNS

```bash
dig @127.0.0.1 makki.route64.de +short
dig @127.0.0.1 mesh.makki.route64.de +short
dig @127.0.0.1 status.makki.route64.de +short
dig @127.0.0.1 cert.makki.route64.de +short
dig @127.0.0.1 andere.route64.de +short
dig @127.0.0.1 route64.de +short
```

Ergebnis:

```text
192.168.178.100
192.168.178.100
192.168.178.100
49.13.166.255
0.0.0.0
0.0.0.0
```

### 7.2 Zertifikatsmonitor

```bash
sudo systemctl start meshcentral-cert-check.service
journalctl -u meshcentral-cert-check.service -n 30 --no-pager
```

Ergebnis:

```text
OK: CDN und MeshCentral Zertifikat identisch
Hash: 62041685bba50191780ffdfaa4bffd2185095e8f7b00e5ea5df074c698cb47b34e782191eb325e591c10b04394caa1fb
```

### 7.3 Agenten

Letzte `Agent bad web cert hash`-Meldung: 14:12:20.
Danach keine neuen Meldungen. Agenten wieder online.

### 7.4 Let's-Encrypt-Erneuerung

```bash
sudo certbot renew --dry-run
```

Ergebnis:

```text
Congratulations, all simulated renewals succeeded:
  blast.makki.route64.de      (success)
  loggerpi.makki.route64.de   (success)
  makki.route64.de            (success)
  mesh.makki.route64.de       (success)
  observer.makki.route64.de   (success)
  status.makki.route64.de     (success)
  zoology.makki.route64.de    (success)
```

`certbot.timer` ist aktiv und läuft zweimal täglich.

---

## 8. Erkenntnisse

1. **HaGeZi blockt DynDNS-Domains.** `route64.de` ist als DynDNS-Domain
   ein regelmäßiger Kandidat für Threat-Intelligence-Blocklisten.
   Die Regex-Whitelist schützt den eigenen Namensraum dauerhaft.

2. **`pihole allow <domain>` reicht nicht für Subdomains.** Nur eine
   Regex-Whitelist deckt die Suffix-Kette ab. Eine exakte Whitelist
   erlaubt nur die exakte Domain.

3. **CDN-Rotationen können temporär inkonsistente Zertifikate liefern.**
   Der Monitor erkennt das korrekt, kann aber erst nach Abschluss der
   Rotation synchronisieren. Das ist kein Defekt.

4. **MeshCentral heilt sich über Agent-Meldungen selbst.** Ein Agent,
   der einen abweichenden Hash meldet, löst einen Reload über die
   konfigurierte `certUrl` aus.

5. **Der Zertifikatsmonitor arbeitet korrekt.** Er hat den Mismatch
   erkannt und MeshCentral neu gestartet. Während der DNS-Downtime
   konnte er nur nicht sauber synchronisieren.

---

## 9. Querverweise

- DNS-Architektur: `docs/16-netzwerk-und-zugang.md` (Pi-hole, Split-DNS, Upstream)
- Zertifikate und TLS:
  - `docs/03-meshcentral-zertifikate.md` (MeshCentral, CDN, certUrl)
  - `docs/11-zertifikate.md` (TLS, Zertifikatsprüfung)
  - `docs/21-zertifikatskonzept.md` (Gesamtkonzept, Monitor, Recovery)
- Backup und Recovery: `docs/20-backup-und-recovery.md`
- Backup-Clone-Prozedur: `docs/25-BACKUP_CLONE.md`

---

## 10. Status

```text
DNS lokal (Split-DNS)          OK
DNS extern (CDN)               OK
Blocklist (HaGeZi)             OK, Regex-Whitelist aktiv
MeshCentral-Zertifikat         OK, synchron mit CDN
Agenten                        OK, online
Zertifikatsmonitor             OK
Let's-Encrypt-Erneuerung       OK, Dry-Run erfolgreich
certbot.timer                  OK, aktiv
meshcentral-cert-check.timer   OK, aktiv
```

---

**Grundsatz:** Kleine Angriffsfläche, klare Grenzen, nachvollziehbare
Konfiguration. 🦦
