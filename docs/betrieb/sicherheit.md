# Sicherheit

Was von außen erreichbar ist, was intern lauscht – und was noch offen ist.

Stand: Dezember 2026

## Ziel

Keine große Sicherheitsplattform, sondern:

```
kleine Angriffsfläche
      +
wenige Dienste
      +
klare Netzwerkgrenzen
      +
regelmäßige Selbstprüfung
```

## Was öffentlich ist

Nur zwei Ports, freigegeben in der FRITZ!Box:

| Port | Dienst |
|---|---|
| **80/tcp** | nginx (leitet auf 443) |
| **443/tcp** | nginx |

Alles andere ist von außen nicht erreichbar. Die FRITZ!Box ist die
Edge-Firewall; der OtterPi sitzt dahinter im LAN.

## Was intern lauscht

| Port | Dienst | Bind |
|---|---|---|
| 22 | SSH | `0.0.0.0` |
| 53 | Pi-hole DNS | `0.0.0.0` |
| 80, 443 | nginx | `0.0.0.0` |
| 111 | rpcbind | `0.0.0.0` |
| 3779 | SmartHome Gateway | `0.0.0.0` |
| 4430 | MeshCentral | **`*`** |
| 4433 | MeshCentral AMT | `*` |
| 8000 | BLAST | `127.0.0.1` |
| **8001** | **OFB Admin** | **`0.0.0.0`** |
| 8002 | Foodster | `127.0.0.1` |
| 8003 | Decalendar | `127.0.0.1` |
| **8020** | **Gateway** | **`127.0.0.1`** |
| 8080 | Pi-hole Web | `0.0.0.0` |
| 8090 | LoggerPi | `127.0.0.1` |
| 8091 | SmartHome | `127.0.0.1` |
| 5353 | avahi (mDNS) | `0.0.0.0` |
| 546 | NetworkManager (DHCPv6) | link-local |

**Ein Listener ist nicht dasselbe wie ein offener Port.** Diese Liste
beschreibt, was auf dem Pi lauscht – nicht, was von außen erreichbar ist.

## Die Ausnahmen: OFB Admin und MeshCentral

`otterpi-ofb-admin` bindet auf **`0.0.0.0:8001`** – im LAN direkt
erreichbar, an nginx vorbei. Alle anderen **Anwendungen** binden auf
`127.0.0.1` und sind nur über nginx erreichbar.

Das ist bewusst (Admin ohne Login im LAN), aber es ist die einzige
Anwendung, die das Netzwerk direkt sieht.

**MeshCentral ist der zweite Fall – aber kein bewusster.** Er lauscht
auf `*:1024`, `*:4430` und `*:4433`, also auf allen Interfaces. Das
steht so in der Tabelle oben und wurde im Dezember 2026 mit `ss -ltnp`
gemessen. Die Doku behauptete bis dahin `127.0.0.1`.

## SSH

```
PermitRootLogin without-password
PasswordAuthentication yes
PubkeyAuthentication yes
MaxAuthTries 6
```

Geprüft im Dezember 2026 auf **beiden** Knoten – identisch.

**Nicht gehärtet.** Passwortanmeldung ist möglich. Für den Betrieb im
LAN vertretbar, für später nicht.

**Wenn gehärtet wird:** erst einen Schlüsselzugang testen, dann
`PasswordAuthentication no` setzen. Nie andersherum.

## Firewall

Es gibt **keine Host-Firewall** – auf keinem der beiden Knoten.

| | otterpi | observer |
|---|---|---|
| `ufw` installiert | **nein** | **nein** |
| `nftables` installiert | ja | ja |
| `/etc/ufw` | Altlast (Juni) | Altlast (Februar 2023) |

`ufw` ist auf beiden Systemen nicht installiert (`dpkg -l ufw` → `un`).
Das Verzeichnis `/etc/ufw` stammt aus dem ursprünglichen Image und
enthält Anwendungsprofile (nginx, OpenSSH, …). Die werden ausschließlich
von `ufw` gelesen – ohne das Paket sind sie wirkungslos, aber harmlos.

`nftables` ist auf beiden vorhanden – aber ohne Regeln.

Die alte Doku sagt „keine lokale Firewall" – das stimmt weiterhin.

**Der eigentliche Wert einer Host-Firewall** ist nicht der Schutz vor
dem Internet (das macht die FRITZ!Box), sondern der Schutz vor
versehentlich offenen Diensten im LAN – wie OFB auf `0.0.0.0`.

Beim `observer` kommt etwas dazu: Er steht im Uni-Netz mit einer
öffentlichen IPv4 und hat ebenfalls keine Firewall.

## rpcbind

Auf dem Otter läuft `rpcbind` (Port 111) und ist `enabled`. Auf dem
Observer ist er `inactive` und `disabled`.

**Gebraucht wird er nicht.** Der NAS ist per CIFS eingebunden:

```
//192.168.178.1/Otterbox on /mnt/otterbox type cifs
```

CIFS braucht kein RPC. `rpcbind` gehört zu NFS – und `nfs-common` ist
offenbar mitinstalliert (`nfs-blkmap.service` läuft ebenfalls).

Zwei Dienste für einen Dienst, der nicht genutzt wird.

## MeshCentral

`npm audit` im Dezember 2026: **13 Vulnerabilities** (8 moderate, 4 high,
1 critical). Im Oktober 2026 waren es 5.

### Die kritische ist nicht anwendbar

```
cross-spawn 7.0.0 - 7.1.0
Severity: critical
Command injection on Windows when spawning batch files
```

**Windows-spezifisch.** Auf Linux existiert dieser Pfad nicht. Die
kritische Lücke betrifft den Otter nicht.

### Was übrig bleibt

| Paket | Schwere | Art |
|---|---|---|
| `compression` | high | DoS (Speicherleck) |
| `node-forge` | high | ASN.1-OID-Truncation |
| `ws` | high | DoS (Speicherechöpfung) |
| `glob`, `minimatch` | moderate | DoS |
| `qs` | moderate | DoS |

**Keine Remote-Code-Ausführung.** Alles ist DoS oder Parsing.

Die Gefährdung ist begrenzt, aber nicht so stark wie zunächst
angenommen: MeshCentral läuft zwar hinter nginx für den öffentlichen
Zugriff, ist aber im LAN **direkt auf Port 4430** erreichbar – und sein
Vhost hat **kein Rate-Limit**.

### Was die Fixes täten

- `npm audit fix` behebt `compression`, `cross-spawn`, `node-forge`,
  `qs` und `ws` – ohne Breaking Change.
- `npm audit fix --force` würde zusätzlich `glob` und `minimatch`
  beheben, aber `archiver-zip-encrypted` auf 1.0.11 **zurückstufen**.
  Breaking Change – **nicht auszuführen**.

### Warum trotzdem Vorsicht

`ws` ist die WebSocket-Bibliothek – MeshCentral-Agenten sprechen
WebSockets. Und das AutoBackup sichert `meshcentral-data`, nicht
`node_modules`. Ein kaputtes Abhängigkeitsverzeichnis wäre nicht
wiederherstellbar.

**Empfehlung:** Nicht jetzt. Beim nächsten MeshCentral-Update werden die
Abhängigkeiten ohnehin mitgezogen. Bis dahin: dokumentiert und
beobachtet.

### Warum MeshCentral anders ist

MeshCentral war der **erste Dienst** auf dem Otter. Die
Sicherheitsmaßnahmen – Rate-Limits, Bindung auf `127.0.0.1`,
`.htpasswd` – kamen erst mit den späteren Diensten dazu und wurden auf
MeshCentral nicht nachgezogen.

Das ist kein Versehen, sondern die normale Folge davon, dass man beim
Bauen lernt. Es erklärt auch, warum die neueren Dienste einheitlicher
aussehen als der älteste.

Die Gefährdung ist durch die Architektur begrenzt: MeshCentral läuft
hinter nginx, nicht direkt exponiert.

## Rate-Limits

nginx begrenzt Anfragen pro IP in zehn Zonen
(`/etc/nginx/conf.d/ratelimit.conf`):

| Zone | Rate |
|---|---|
| `*_login` | 3 pro Minute |
| `*_api` | 60 pro Minute |
| `*_dashboard` | 120 pro Minute |

Login-Endpunkte sind am strengsten begrenzt. Zusätzlich existieren
`.htpasswd`-Dateien für einzelne Vhosts (root-only, für `makki` nicht
lesbar).

**Nicht abgedeckt:** `meshcentral`, `makki`, `status`, `pihole`,
`zoology` und `loggerpi` haben kein Rate-Limit.

Das ist bemerkenswert, weil MeshCentral der exponierteste Dienst ist –
öffentlich erreichbar, mit Agenten-Anbindung, und ohne Begrenzung.

## Der Observer

Der `observer` hat ein anderes Risikoprofil: Er steht im Uni-Netz mit
einer **öffentlichen IPv4** (`141.51.190.103`).

Was dort lauscht:

| Port | Dienst | Bind |
|---|---|---|
| 22 | SSH | `0.0.0.0` |
| 3778 | WeatherHub-Gateway | `141.51.190.103` |
| 68 | dhcpcd | `0.0.0.0` |
| 5353 | avahi | `0.0.0.0` |

SSH ist wie auf dem Otter nicht gehärtet. Port 3778 ist durch eine
IP-Allowlist geschützt. Eine Firewall gibt es auch dort nicht.

## Offene Punkte

| Punkt | Warum |
|---|---|
| **SSH härten** | Passwortanmeldung abschalten, nach Schlüsseltest |
| **MeshCentral-Abhängigkeiten beobachten** | 13 offene, aber keine RCE und die kritische ist Windows-only |
| **`rpcbind` und `nfs-common` entfernen** | Werden nicht gebraucht, der NAS ist CIFS |
| **OFB auf `127.0.0.1`** | Oder bewusst dokumentieren, warum nicht |
| **Firewall einrichten** | `nftables` ist da, hat aber keine Regeln |
| **VPN** | Siehe `server/anschluss-und-zugang.md` |

## Was bewusst so bleibt

- **Pi-hole nicht öffentlich** – nur im LAN
- **Statusseite nur im LAN** – sie zeigt Systeminterna
- **MeshCentral über nginx** – öffentlich nur 443. Die internen Ports
  (1024, 4430, 4433) lauschen auf `*` und sind im LAN direkt erreichbar.
  Offen: binden oder per Firewall schließen.
- **Keine Sicherheitsplattform** – kleine, überprüfbare Schritte