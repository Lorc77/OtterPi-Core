# Netzwerk

Das LAN. Wie der Otter von innen aussieht – der Weg von außen steht in
`server/anschluss-und-zugang.md`.

## Das LAN

| | |
|---|---|
| Netz | 192.168.178.0/24 |
| Otter | 192.168.178.100 (statisch) |
| Gateway | 192.168.178.1 (FRITZ!Box 6690 Cable) |
| Interface | eth0 |
| WLAN | wlan0 vorhanden, **DOWN** |

Die Adresse ist statisch, nicht per DHCP. Ein Server, dessen Adresse sich
ändert, ist kein Server.

## Dual-Stack

IPv6 ist aktiv, mit zwei Adressen:

- **global** (`2a02:908:…`) – für den direkten Zugriff aus IPv6-Netzen
- **ULA** (`fdb7:145b:…`) – für das interne Netz

IPv6 ersetzt IPv4 nicht: DS-Lite, IPv4-only-Netze und das Uni-Netz
bleiben auf die Brücke angewiesen.

## DNS

Pi-hole ist der einzige Resolver im LAN.

```
LAN-Client → Pi-hole (192.168.178.100:53) → Quad9
```

| Einstellung | Wert | Warum |
|---|---|---|
| Upstream | Quad9 (9.9.9.9, 149.112.112.112, IPv6) | gefiltert, DNSSEC, ohne ECS |
| DNSSEC | **aus** | Quad9 validiert bereits |
| ECS | aus | Quad9-Endpunkte arbeiten ohne |
| Query Logging | **aus** | Schreiblast |

**Warum kein Unbound:** Ein rekursiver Resolver wäre ein weiterer
Dauerprozess auf einem 1-GB-System. Der Nutzen rechtfertigt das nicht.
Siehe `entscheidungen/DECISIONS.md`, ADR-012.

## Lokale DNS-Einträge

Elf Namen zeigen im LAN direkt auf den Otter:

```
blast · decalendar · foodster · hopfgarten · makki · mesh
observer · pihole · smarthome · status · zoology
```

Alle → `192.168.178.100`.

**Bewusst nicht eingetragen:**

| Name | Warum |
|---|---|
| `cert.makki.route64.de` | muss von außen kommen – MeshCentral lädt dort sein Zertifikat |
| `loggerpi.makki.route64.de` | reiner API-Endpunkt (`/api/v1/batches` → `:8090`, alles andere 404), kein Browser-Dienst |

## Split-DNS

`mesh.makki.route64.de` löst im LAN direkt auf den Otter auf, nicht über
das CDN. Das spart den Umweg und funktioniert auch bei DS-Lite.

## Bekannte Kernel-Meldungen

Der NAS hängt per CIFS an `/mnt/otterbox`. Die FRITZ!Box liefert beim
`stat` einen Link-Count von 0, was ungültig ist:

```
CIFS: VFS: bogus file nlink value 0
```

Kein Datenverlust, kein Ausfall – aber die Meldung steht dauerhaft im
Kernel-Log und würde die Ampel der Statusseite dauerhaft auf „Warnung"
setzen. Sie wird deshalb in `machine.py` über `KERNEL_IGNORE` gefiltert.

**Offen:** Die Ignore-Liste gehört ins Register (`[filters]` in
`system.toml`), nicht in den Code. Siehe `TODO.md`.

## Bluetooth

`hci0` ist per `rfkill` blockiert, wie `wlan0`. Der Zustand liegt in
`/var/lib/systemd/rfkill/` und wird von `systemd-rfkill.service` beim
Boot wiederhergestellt.

**Der Dienst ist aus.** `bluetooth.service` lief, obwohl das Gerät
blockiert war, und loggte bei jedem Start:

```
bluetoothd: Failed to set mode: Failed (0x03)
```

Seit dem 19. Dezember 2026 ist er deaktiviert.

**Wieder aktivieren:**

```
sudo rfkill unblock bluetooth
sudo systemctl enable --now bluetooth.service
```

Dann verschwindet auch die Meldung — sie entsteht nur, wenn der Daemon
läuft und das Gerät blockiert ist.

## Firewall

Es gibt keine Host-Firewall. Die FRITZ!Box ist die Grenze; nach außen
sind nur 80 und 443 offen. Bewertung und offene Punkte:
`betrieb/sicherheit.md`.

## Was hier bewusst nicht steht

Die aktuelle Liste der Listener. Die steht in der Inventur – und ändert
sich mit jedem Dienst.