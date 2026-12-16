# Architektur

Das Gesamtbild: was wo läuft und wie es zusammenhängt. Diese Seite ist der
Einstieg – die Details stehen auf den verlinkten Seiten.

## Die drei Schichten

| Schicht | Frage | Wo |
|---|---|---|
| **Anschluss** | Wie komme ich von außen rein? | `server/anschluss-und-zugang.md` |
| **Knoten** | Welche Maschinen gibt es? | `registry/system.toml` |
| **Dienste** | Was läuft darauf? | `registry/services.toml` |

## Der Weg von außen

```
Internet
   │
   ├── IPv6 ─────────────────────────────┐
   │                                     │
   └── IPv4 ──► CDN (ipv64.net) ─────────┤
                                         │
                                    FRITZ!Box 6690
                                    DS-Lite · 80/443
                                         │
                                 otterpi 192.168.178.100
                                         │
                                     nginx :80/:443
                                         │
        ┌──────────┬──────────┬──────────┼──────────┐
        │          │          │          │          │
     Gateway     Status    MeshCentral  BLAST    Foodster
     :8020        CGI       :4430      :8000     :8002
```

Der Anschluss hat **keine öffentliche IPv4** (DS-Lite). IPv4-Clients
erreichen den Otter nur über das CDN, IPv6-Clients direkt. Details:
`server/anschluss-und-zugang.md`.

## Der zweite Knoten

```
Uni-Netz (nur IPv4 nach außen)
   │
 observer 141.51.190.103
   │  alle 15 min, POST /api/v1/batches
   ▼
 CDN ──► otterpi :443 ──► nginx ──► :8090
```

Der `observer` steht im Uni-Netz und kann den Otter nicht direkt
erreichen. Er liefert über dieselbe Brücke wie MeshCentral.

## Die Knoten

| Knoten | Rolle | Zugang |
|---|---|---|
| `otterpi` | Hauptserver | LAN, SSH |
| `observer` | Datensammler | nur über MeshCentral |

## Was Core nicht beschreibt

Anwendungsinterna. Wie der Planner rechnet, wie der GEDCOM-Import
funktioniert, welche API ein Dienst hat – das steht in den Projekt-Repos.
Siehe `README.md`, Abschnitt „Nicht zuständig".

## Leitgedanke

> Der OtterPi soll Probleme erkennen und verständlich erklären – nicht
> selbst zum Problem werden.

## Querverweise

- Anschluss und Zugang: `server/anschluss-und-zugang.md`
- Netzwerk im LAN: `server/netzwerk.md`
- Sicherheit: `betrieb/sicherheit.md`
- Register: `registry/services.toml`, `registry/system.toml`