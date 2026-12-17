# Pi-hole

DNS und Filter. Was läuft, wie es aktualisiert wird – und was dabei
schiefgehen kann.

## Zweck

Pi-hole ist der einzige Resolver im LAN. Alle Geräte fragen ihn, er
filtert und leitet an Quad9 weiter. Details: `server/netzwerk.md`.

## Die drei Update-Ebenen

| Ebene | Befehl | Was |
|---|---|---|
| Pi-hole | `sudo pihole -up` | Core, Web, FTL |
| Gravity | `sudo pihole -g` | Blocklisten neu bauen |
| System | `sudo apt upgrade` | Debian-Pakete |

`pihole -up` baut Gravity mit, wenn sich an den Listen etwas geändert
hat. Im Zweifel: `pihole -g` separat.

## Vor dem Update

```bash
sudo cp -r /etc/pihole /etc/pihole.bak-$(date +%F)
```

Die Sicherung ist groß (rund 400 MB), weil sie die Query-Datenbank
(`pihole-FTL.db`, 271 MB) und die Gravity (`gravity.db`, 71 MB) enthält.
Für den Rollback ist das richtig, für die SD-Karte teuer. Nach einem
erfolgreichen Update kann sie weg.

**Wer nur die Konfiguration braucht**, lässt die Datenbanken weg:

```bash
sudo cp -r /etc/pihole /etc/pihole.bak-$(date +%F)
sudo rm /etc/pihole.bak-$(date +%F)/pihole-FTL.db*
sudo rm /etc/pihole.bak-$(date +%F)/gravity*.db
```

Dann sind es rund 5 MB statt 415. Die Konfiguration (`pihole.toml`,
`hosts/`, `adlists.list`, `dnsmasq.conf`) reicht für einen Rollback —
die Query-Historie und die Gravity baut Pi-hole neu.

## Der Ablauf

```bash
sudo pihole -v                    # was läuft, was ist verfügbar
sudo cp -r /etc/pihole /etc/pihole.bak-$(date +%F)
sudo pihole -up                   # Core, Web, FTL
sudo pihole -g                    # Gravity
sudo pihole status                # läuft FTL
```

## Nach dem Update — die zwei Tests

```bash
dig @127.0.0.1 makki.route64.de +short
dig @127.0.0.1 route64.de +short
```

| Test | Erwartung | Warum |
|---|---|---|
| `makki.route64.de` | `192.168.178.100` | die eigene Domain muss auflösen |
| `route64.de` | hängt von der Blockliste ab | siehe unten |

Der zweite Test ist kein fester Wert. Am 8. November blockte HaGeZi Pro
`||route64.de^` — die ganze Domain inklusive aller Subdomains. Heute
steht die Regel nicht mehr in der Liste, also löst `route64.de` normal
auf. Das ist kein Fehler: Die eigene Domain ist durch die
Regex-Whitelist geschützt, unabhängig davon, was die Blockliste tut.

## Die Regex-Whitelist

```
(\.|^)makki\.route64\.de\$
```

Typ 2 (Regex-Whitelist), enabled. Sie schützt den eigenen Namensraum
gegen Wildcard-Sperren in den Blocklisten.

**Prüfen:**

```bash
sudo sqlite3 /etc/pihole/gravity.db \
  "SELECT id, type, domain, enabled FROM domainlist;"
```

Erwartung: `1|2|(\.|^)makki\.route64\.de$|1`.

**Nach jedem Gravity-Update** steht in der Ausgabe von `pihole -g`:

```
Number of regex allowed filters: 1
```

Steht dort `0`, ist die Whitelist weg — dann sofort wieder eintragen.

## Der Vorfall vom 8. November

HaGeZi Pro hatte `||route64.de^` aufgenommen. `route64.de` ist eine
Dyndns-Domain, und solche landen regelmäßig auf Threat-Listen. Für den
Otter war das ein False Positive: Alle `*.makki.route64.de` lösten auf
`0.0.0.0` auf.

`pihole allow route64.de` hätte nicht gereicht — eine exakte Whitelist
deckt nur die exakte Domain ab. Nur die Regex deckt die Suffix-Kette.
Details: `vorfaelle/2026-11-08-dns-und-zertifikat.md`.

## Was nicht gesichert wird

Die Query-Historie (`pihole-FTL.db`) ist kein Backup-Ziel. Sie ist
Diagnose, nicht Daten. Wenn sie weg ist, ist sie weg.