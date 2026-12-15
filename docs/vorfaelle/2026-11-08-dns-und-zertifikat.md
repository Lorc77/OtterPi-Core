# Vorfall 2026-11-08: DNS-Blocking und Zertifikatsrotation

**Status:** behoben
**System:** otterpi
**Dauer:** ca. 2 Stunden

## Symptom

Lokal war keine der eigenen Domains mehr erreichbar – „Server nicht
gefunden" für alle `*.makki.route64.de`. Extern funktionierte alles.

```
dig @127.0.0.1 makki.route64.de +short      → 0.0.0.0
dig @127.0.0.1 mesh.makki.route64.de +short → 0.0.0.0
```

`0.0.0.0` ist die klassische Pi-hole-Blockierungsantwort.

## Zwei Ursachen, die zusammenfielen

### 1. Die Blockliste hat die eigene Domain gesperrt

Die Liste **HaGeZi Multi Pro** hatte per Gravity-Update die Regel
`||route64.de^` aufgenommen – eine Wildcard-Sperre für die gesamte
Domain inklusive aller Subdomains.

```
pihole -q makki.route64.de
→ Found 1 lists exactly matching 'makki.route64.de'
  - hagezi/dns-blocklists/.../pro.txt (block)
    - ||route64.de^
```

`route64.de` ist eine DynDNS-Domain. Solche Domains landen regelmäßig
auf Threat-Intelligence-Listen, weil DynDNS auch für Malware-Steuerung
missbraucht wird. Für den OtterPi war das ein **False Positive**.

### 2. Das CDN rotierte sein Zertifikat

Während der Blocking-Phase lieferte `cert.makki.route64.de` zeitweise
drei verschiedene Zertifikate:

| Quelle | Hash |
|---|---|
| Monitor | `d1cdd07a…` |
| MeshCentral | `7793335c…` |
| Agenten | `62041685…` |

Der Monitor erkannte den Mismatch korrekt und startete MeshCentral neu –
aber MeshCentral lud beim Neustart jeweils ein anderes temporäres
Rotations-Zertifikat.

## Die Lösung

### Regex-Whitelist statt Domain-Freigabe

```
(\.|^)makki\.route64\.de\$
```

Eingetragen in Pi-hole unter *Domains → Allow*, Typ **Regex**.

| Domain | Ergebnis |
|---|---|
| `makki.route64.de` | erlaubt |
| `mesh.makki.route64.de` | erlaubt |
| `cert.makki.route64.de` | erlaubt |
| `andere.route64.de` | weiterhin geblockt |
| `route64.de` | weiterhin geblockt |

**Wichtig:** `pihole allow route64.de` hätte nicht gereicht. Eine exakte
Whitelist deckt nur die exakte Domain ab – nur die Regex deckt die
Suffix-Kette.

### Fehlender Local-DNS-Record

Der Basis-Record für `makki.route64.de` fehlte. Nachgetragen in
`/etc/pihole/hosts/custom.list`:

```
192.168.178.100 makki.route64.de
192.168.178.100 zoology.makki.route64.de
```

Damit löst das Portal intern direkt auf, statt über das CDN zu laufen
(Fritzbox-Hairpin-Problem).

`loggerpi.makki.route64.de` wurde bewusst **nicht** eingetragen: Der
Vhost ist ein reiner API-Endpunkt (`/api/v1/batches` → `127.0.0.1:8090`,
alles andere 404). Kein Browser-Dienst.

## Verifikation

```
dig @127.0.0.1 makki.route64.de +short      → 192.168.178.100
dig @127.0.0.1 cert.makki.route64.de +short → <CDN>
dig @127.0.0.1 route64.de +short            → 0.0.0.0
```

```
OK: CDN und MeshCentral Zertifikat identisch
```

Letzte `Agent bad web cert hash`-Meldung: 14:12:20. Danach keine neuen.

`certbot renew --dry-run`: alle Erneuerungen erfolgreich.

## Was daraus folgt

1. **DynDNS-Domains sind Blocklist-Kandidaten.** Die Regex-Whitelist
   schützt den eigenen Namensraum dauerhaft – auch bei künftigen
   Gravity-Updates.
2. **`pihole allow <domain>` reicht nicht für Subdomains.** Nur Regex.
3. **CDN-Rotationen sind temporär inkonsistent.** Der Monitor erkennt
   das korrekt, kann aber erst nach Abschluss synchronisieren. Kein Defekt.
4. **MeshCentral heilt sich über Agent-Meldungen selbst.** Ein Agent mit
   abweichendem Hash löst einen Reload über `certUrl` aus.
5. **Der Monitor arbeitet.** Er hat den Mismatch erkannt und gehandelt.

## Was sich seither geändert hat

- **Der Zertifikats-Hash ist erneut rotiert** (`77f843e5…`). Die
  Rotation funktioniert also im Alltag – der Vorfall war die Ausnahme,
  nicht die Regel.
- **Die CDN-IP hat gewechselt.** Sie steht bewusst in keiner Doku –
  maßgeblich ist der Name.
- **Die Prüfzeiten wurden geändert.** Der Monitor läuft jetzt um 05:00,
  11:00, 17:00 und 23:00; der MeshCentral-Neustart um 04:00. Vorher
  kollidierten beide um 05:00 und erzeugten zweimal pro Woche einen
  garantierten Fehlschlag.
- **Die certbot-Liste ist gewachsen** (Foodster, Decalendar).

## Querverweise

- Anschluss und Zugang: `server/anschluss-und-zugang.md`
- Zertifikate: `plattform/zertifikate.md`
- Backup: `betrieb/backup.md`