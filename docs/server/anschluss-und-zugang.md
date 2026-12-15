# Anschluss und Zugang

Warum es nicht selbstverständlich ist, von außen auf den OtterPi zu kommen –
und welche Umwege dafür gebaut wurden.

Stand: Dezember 2026 · alle Angaben gemessen oder aus der Inventur

## Kurzfassung

Der Anschluss hat **keine öffentliche IPv4** (DS-Lite). IPv4-Clients können
den OtterPi deshalb nicht direkt erreichen. Für sie steht ein CDN-Frontend
bei ipv64.net dazwischen, das TLS terminiert und an die IPv6-Adresse
weiterleitet. IPv6-Clients erreichen ihn direkt.

## Der Anschluss

| | |
|---|---|
| Router | FRITZ!Box 6690 Cable |
| Adresse | `192.168.178.1` |
| Anschlussart | **DS-Lite** |
| Öffentliche IPv4 | **keine** – IPv4 läuft über CGNAT des Providers |
| IPv6-Präfix | `2a02:908:1a66:ecc0::/64` |
| ULA | `fdb7:145b:1d9f:0::/64` |
| NAS | `//192.168.178.1/Otterbox` → `/mnt/otterbox` |

DS-Lite heißt: IPv4 wird über einen Tunnel zum Provider geführt und dort
durch ein Carrier-Grade-NAT geschickt. Eingehende Verbindungen sind damit
unmöglich – es gibt keine Adresse, die man erreichen könnte.

## Der OtterPi

| | |
|---|---|
| IPv4 (LAN) | `192.168.178.100` |
| IPv6 (global) | `2a02:908:1a66:ecc0:da3a:ddff:fe91:f971` |
| IPv6 (ULA) | `fdb7:145b:1d9f:0:da3a:ddff:fe91:f971` |
| Öffentlich | **nur TCP 80 und 443** |

Alle anderen Ports sind nicht veröffentlicht. nginx ist der einzige
öffentliche Einstiegspunkt.

## Die Brücke

`ipv64.net` betreibt ein CDN-Frontend, das IPv4-Verbindungen auf Port 443
annimmt und an die IPv6-Adresse des OtterPi weiterleitet.

```
IPv4-Client ──TLS──► CDN ──TLS──► otter
```

Das ist keine Entscheidung pro Dienst, sondern eine **strukturelle Folge**
des Anschlusses:

- Alle öffentlichen Namen zeigen per Wildcard-DNS auf den CDN
- Der Anschluss hat keine öffentliche IPv4
- Also geht **jeder** IPv4-Client über den CDN – für **jeden** Namen

Ein IPv4-Client kann BLAST, Foodster oder MeshCentral gar nicht anders
erreichen. IPv6-Clients gehen direkt am CDN vorbei.

Das CDN wird deshalb bewusst beibehalten, obwohl direkter IPv6-Zugriff
funktioniert: IPv4-only-Netze, öffentliche WLANs, Universitätsnetze und
ältere Providerzugänge brauchen diesen Weg.

Die IP des CDN wechselt. Maßgeblich ist der Name, nicht die Adresse.

## Wer erreicht wen

| Von | Nach | Weg | Warum |
|---|---|---|---|
| LAN (Tablet, PC) | otter | direkt, `192.168.178.100` | kein Umweg nötig |
| LAN → `mesh.makki…` | otter | direkt, per **Split-DNS** | Pi-hole löst lokal auf |
| Mobilfunk | otter | direkt über IPv6 | Mobilfunk hat IPv6 |
| Uni-Netz (observer) | otter | **über CDN** | Uni kann nur IPv4 raus |
| Extern, IPv4-only | Portal | über CDN | kein IPv6 vorhanden |
| otter → observer | – | **nur über MeshCentral** | der Agent baut die Verbindung ausgehend auf |

## Split-DNS

Für `mesh.makki.route64.de` existiert ein lokaler DNS-Eintrag im Pi-hole.
Innerhalb des LAN wird der Name direkt auf den Otter aufgelöst, nicht auf
das CDN. Lokale Geräte gehen damit nicht unnötig über das Internet.

## DynDNS

Die IPv6-Adresse des Anschlusses wird über `ipv64.net` aktuell gehalten:

```
0 */2 * * * curl -sSL "https://ipv64.net/nic/update?key=…&domain=makki.route64.de"
```

Alle zwei Stunden.

Die Ausgabe wird vollständig verworfen – keine Logdatei, keine zusätzliche
Schreiblast auf der SD-Karte. Der API-Key gehört nicht in dieses Repository.

## DNS: zwei Wege, ein Name

Jeder öffentliche Name hat **zwei** Adressen:

| Typ | Ziel | Für wen |
|---|---|---|
| `AAAA` | Otter-IPv6 (`2a02:908:…`) | IPv6-Clients – direkt |
| `A` | CDN (`91.99.98.96`) | IPv4-Clients – über den CDN |

Ein IPv6-Client landet direkt am Otter, ein IPv4-Client am CDN. Das ist
der eigentliche Mechanismus hinter „IPv4 über CDN" – keine Umleitung,
sondern eine Auflösung nach Adressfamilie.

Die AAAA folgt dem dynamischen Präfix des Anschlusses und muss per DynDNS
aktuell gehalten werden. Nach einem Präfixwechsel ohne Update zeigt der
Name ins Leere.

## TLS: was der CDN sieht

Gemessen im Dezember 2026 von einem IPv4-only-Client (Uni-Netz) aus:

| Name | Zertifikat von außen | Zertifikat auf dem Otter |
|---|---|---|
| `blast.makki.route64.de` | `CN=makki.route64.de` · `50:7D:D2:…` | `CN=blast.makki.route64.de` · `76:48:CF:…` |
| `mesh.makki.route64.de` | `CN=makki.route64.de` · `50:7D:D2:…` | `CN=mesh.makki.route64.de` · `48:01:DC:…` |
| `cert.makki.route64.de` | `CN=makki.route64.de` · `50:7D:D2:…` | – liegt auf dem CDN |

Das CDN-Zertifikat ist ein Wildcard:

```
DNS:*.makki.route64.de, DNS:makki.route64.de
```

Daraus folgt:

- Der CDN **terminiert TLS** für alle **IPv4**-Zugriffe.
- Ein IPv4-Client sieht das Wildcard-Zertifikat des CDN, nie das des Otters.
- **Der CDN sieht den Klartext** – aber nur von IPv4-Clients.
- Ein Zertifikatswechsel am CDN betrifft alle IPv4-Zugriffe gleichzeitig.

IPv6-Clients gehen direkt zum Otter und sehen dessen eigenes Zertifikat
(`CN=blast.makki.route64.de`). Für sie ist der CDN nicht im Weg.

Die Vertrauensfrage betrifft also nur den IPv4-Weg.

## Warum der Logger die Brücke braucht

Der `observer` steht im Uni-Netz und hat dort eine öffentliche IPv4
(`141.51.190.103`), aber **kein globales IPv6**. Der OtterPi hat kein
öffentliches IPv4. Ohne die Brücke gäbe es keinen Weg zwischen beiden.

Geprüft im Dezember 2026: Der Pi nimmt Router Advertisements an
(`accept_ra = 1`), empfängt aber keine – es gibt weder eine globale
Adresse noch eine IPv6-Default-Route. Das Segment führt kein IPv6.
Eine Änderung wäre eine Entscheidung der Uni-IT, nicht des Systems.

Deshalb liefert der Logger seine Batches an:

```
https://loggerpi.makki.route64.de/api/v1/batches
```

Dieser Name zeigt auf den CDN, der CDN auf den Otter, nginx auf
`127.0.0.1:8090`.

## MeshCentral

MeshCentral läuft auf dem Otter hinter nginx (`mesh.makki.route64.de`).
Der Agent auf dem `observer` baut die Verbindung **ausgehend** auf – über
den CDN. Deshalb ist der Logger auch dann erreichbar, wenn eingehend
alles blockiert ist.

Das ist der Grund, warum eine Host-Firewall auf dem Logger keinen
Aussperr-Effekt hat: Der Zugang ist ausgehend.

MeshCentral lädt sein Zertifikat über `certUrl` von
`https://cert.makki.route64.de` – also vom CDN. Bei einem Wechsel wird
MeshCentral automatisch neu gestartet.

## Geplant: VPN

Ein VPN soll den Zugang von außen vereinfachen:

- Das Portal bleibt öffentlich
- Alles dahinter nur über VPN
- `.htpasswd` und Rate-Limits entfallen für interne Dienste

Offen ist der Weg: WireGuard braucht einen erreichbaren Endpunkt. Bei
DS-Lite wäre das entweder IPv6 (funktioniert im Mobilfunk, nicht überall)
oder ein Relay. `ipv64.net` bietet möglicherweise einen passenden Dienst –
das ist noch nicht geprüft.

## Offene Fragen

- **Warum braucht MeshCentral `certUrl`, wenn der CDN ohnehin terminiert?**
  Die Mechanik funktioniert und ist dokumentiert, die Notwendigkeit ist
  von außen nicht erkennbar. Möglicherweise dient sie einem direkten
  TLS-Weg zu MeshCentral, der hier nicht sichtbar ist.
- **Welche Rolle spielt Pi-hole DNSSEC?** Derzeit deaktiviert. Grund
  nicht festgehalten.